"""
Module src/daily_autopilot.py:
Hệ thống Tự Động Hóa Khép Kín Cuối Ngày (Daily End-of-Day Auto-Pilot):
1. Bộ Lọc Phễu Tự Động Đa Tầng (`auto_select_top_candidates`):
   - Tầng 1 (Ngành & Thanh khoản): Ngành Leading/Improving, Vol MA20 >= 150,000 CP, GTGD TB 20P >= 3.0 tỷ.
   - Tầng 2 (Sức mạnh & Cấu trúc): Mansfield RS > 0 VÀ (Higher Low == True hoặc Close > MA50).
   - Tầng 3 (VSA & Veto Rule): Tín hiệu VSA tích cực trong 3P gần nhất, loại bỏ mã có phiên xả <= -2.5%,
     Close Pos <= 25% kèm Vol > 1.0x MA20 trong 5P gần nhất.
   - Xếp hạng theo Confluence Score giảm dần và lấy Top 5 mã tinh hoa.
2. Gom Danh Sách Hợp Nhất (VNINDEX + Vị thế OPEN + Watchlist + Top 5 Phễu) -> Chạy Batch Multi-Agent.
3. Xuất Bản "Tờ Trình Kế Hoạch Hành Động Ngày Mai" (`Ke_Hoach_Hanh_Dong_{YYYY-MM-DD}.md`)
   và đồng bộ sang thư mục Google Drive `Du_Lieu_Chung_Khoan_Hang_Ngay/` (nếu có).
"""

from datetime import datetime
import logging
import os
from pathlib import Path
import shutil
from typing import Any, Callable, Dict, List, Optional, Union

import pandas as pd

from config import DATA_DIR, DEFAULT_BENCHMARK
from src.batch_exporter import run_batch_multi_agent_export
from src.data_loader import load_stock_data
from src.market_regime import analyze_market_regime
from src.orderflow import analyze_orderflow
from src.portfolio_tracker import get_open_positions, update_portfolio_pnl
from src.relative_strength import calculate_mansfield_rs, load_benchmark_data
from src.resilient_scanner import ResilientMarketScanner
from src.sector_rotation import SECTOR_MAPPING, calculate_sector_breadth_and_rs
from src.signal_generator import (
    generate_next_session_triggers,
    generate_stock_recommendation,
)
from src.vsa_engine import analyze_vsa, detect_vcp_multi_stage, evaluate_supply_exhaustion_3check
from src.watchlist_manager import get_watchlist

logger = logging.getLogger(__name__)

POSITIVE_VSA_KEYWORDS = (
    "LPS",
    "SOS",
    "TEST CUNG",
    "NO SUPPLY",
    "SPRING",
    "TEST-SP",
    "EVR-A",
    "HẤP THỤ CUNG",
    "ABS-EXP",
    "ABS-CLUSTER",
)


def _has_veto_bar(df_vsa: pd.DataFrame, lookback: int = 5) -> bool:
    """
    Veto Rule (Single Source of Truth từ vsa_engine.evaluate_supply_exhaustion_3check):
    Loại bỏ ngay nếu có phiên giảm mạnh (<= -2.5%), đóng cửa sát đáy (<= 25%) kèm Vol > 1.0x MA20.
    """
    if df_vsa is None or len(df_vsa) < 2:
        return False
    res_3check = evaluate_supply_exhaustion_3check(df_vsa, lookback=max(lookback, 15))
    if res_3check.get("veto_triggered", False):
        return True
    # Fallback kiểm tra trực tiếp 5 phiên gần nhất nếu chuỗi ngắn
    work = df_vsa.copy()
    work["_pct"] = work["close"].pct_change() * 100.0
    for _, r in work.tail(lookback).iterrows():
        pct = float(r.get("_pct", 0.0) or 0.0)
        c_pos = float(r.get("close_pos", 0.5) or 0.5)
        if c_pos > 1.0:
            c_pos = c_pos / 100.0
        v_ratio = float(r.get("vol_ratio", 1.0) or 1.0)
        if pct <= -2.5 and c_pos <= 0.25 and v_ratio > 1.0:
            return True
    return False


def _detect_local_gdrive_root() -> Optional[Path]:
    """Tự động tìm thư mục đồng bộ Google Drive cục bộ nếu người dùng đã cài đặt."""
    env_dir = os.environ.get("GOOGLE_DRIVE_DIR", "").strip()
    candidates: List[Path] = []
    if env_dir:
        candidates.append(Path(env_dir))

    candidates.extend([
        Path(r"G:\My Drive"),
        Path(r"G:\Drive của tôi"),
        Path(r"Z:\My Drive"),
        Path(r"Z:\Drive của tôi"),
        Path.home() / "Google Drive",
        Path.home() / "My Drive",
    ])

    for p in candidates:
        try:
            if p.exists() and p.is_dir():
                return p
        except Exception:
            continue

    for drv in (Path("Z:\\"), Path("G:\\")):
        try:
            if (drv / "Du_Lieu_Chung_Khoan_Hang_Ngay").is_dir():
                return drv
        except Exception:
            continue
    return None


def sync_to_google_drive(
    batch_res: Dict[str, Any],
    action_plan_path: Path,
    drive_root: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """
    Đồng bộ kết quả Batch (.md, .csv) vào `Du_Lieu_Chung_Khoan_Hang_Ngay/{MÃ_CP}/`
    và `Ke_Hoach_Hanh_Dong_{YYYY-MM-DD}.md` vào thư mục gốc `Du_Lieu_Chung_Khoan_Hang_Ngay/`
    trên Google Drive (Graceful Fallback nếu chưa gắn ổ Google Drive).
    """
    resolved_root = Path(drive_root) if drive_root else _detect_local_gdrive_root()
    if resolved_root is None or not resolved_root.exists():
        logger.info("Chưa phát hiện thư mục Google Drive cục bộ (GOOGLE_DRIVE_DIR). Bỏ qua bước đồng bộ Drive.")
        return {"synced": False, "drive_dir": None, "files_copied": 0}

    target_base = resolved_root / "Du_Lieu_Chung_Khoan_Hang_Ngay"
    target_base.mkdir(parents=True, exist_ok=True)
    copied = 0

    try:
        if action_plan_path.exists():
            shutil.copy2(action_plan_path, target_base / action_plan_path.name)
            copied += 1

        export_dir = Path(batch_res.get("export_dir", ""))
        for item in batch_res.get("results", []):
            sym = item["symbol"]
            sym_dir = target_base / sym
            sym_dir.mkdir(parents=True, exist_ok=True)
            for fname_key in ("md_filename", "csv_filename"):
                src_file = export_dir / item[fname_key]
                if src_file.exists():
                    shutil.copy2(src_file, sym_dir / src_file.name)
                    copied += 1

        return {"synced": True, "drive_dir": str(target_base), "files_copied": copied}
    except Exception as exc:
        logger.warning("Lỗi đồng bộ Google Drive (bỏ qua an toàn): %s", exc)
        return {"synced": False, "drive_dir": str(target_base), "files_copied": copied, "error": str(exc)}


def auto_select_top_candidates(
    data_dir: Union[str, Path] = DATA_DIR,
    benchmark_symbol: str = DEFAULT_BENCHMARK,
    as_of_date: Optional[str] = None,
    top_n: int = 10,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
) -> pd.DataFrame:
    """
    Bộ Lọc Phễu Tự Động Đa Tầng chọn Top 5-8 cổ phiếu tinh hoa nhất toàn thị trường.
    """
    p_dir = Path(data_dir)
    as_of_clean = str(as_of_date or "").strip() or None

    bm_df = load_benchmark_data(data_dir=p_dir, benchmark_symbol=benchmark_symbol)
    if bm_df is not None and not bm_df.empty and as_of_clean:
        cutoff_ts = pd.to_datetime(as_of_clean)
        bm_df = bm_df[bm_df["date"] <= cutoff_ts].reset_index(drop=True)

    # TẦNG 1A: Xác định các nhóm ngành ở pha Leading hoặc Improving
    sec_df = calculate_sector_breadth_and_rs(
        data_dir=p_dir,
        benchmark_symbol=benchmark_symbol,
        as_of_date=as_of_clean,
    )
    sector_phase_map: Dict[str, str] = {}
    candidate_symbols: List[str] = []
    symbol_sector_map: Dict[str, str] = {}

    if sec_df is not None and not sec_df.empty:
        strong_secs = sec_df[sec_df["Pha RRG"].isin(["Dẫn Dắt (Leading)", "Cải Thiện (Improving)"])]
        if strong_secs.empty:
            strong_secs = sec_df.head(3)

        for _, srow in strong_secs.iterrows():
            sec_name = str(srow["Nhóm Ngành"])
            sec_phase = str(srow["Pha RRG"])
            sector_phase_map[sec_name] = sec_phase
            for sym in SECTOR_MAPPING.get(sec_name, []):
                sym_u = sym.strip().upper()
                if sym_u not in symbol_sector_map:
                    symbol_sector_map[sym_u] = sec_name
                    candidate_symbols.append(sym_u)

    total = len(candidate_symbols)
    passed_rows: List[Dict[str, Any]] = []

    for idx, sym in enumerate(candidate_symbols, start=1):
        if progress_callback:
            try:
                progress_callback(idx, total, sym)
            except Exception:
                pass

        try:
            max_bars = 1500 if as_of_clean else 260
            df = load_stock_data(sym, data_dir=p_dir, max_bars=max_bars, include_orderflow=True)
            if df is None or df.empty:
                continue

            if as_of_clean:
                cutoff_ts = pd.to_datetime(as_of_clean)
                df = df[df["date"] <= cutoff_ts].reset_index(drop=True)
            if len(df) < 55:
                continue

            # TẦNG 1B: Thanh khoản Vol MA20 >= 150,000 CP & GTGD TB 20P >= 3.0 tỷ VNĐ
            vol_ma20 = float(df["volume"].tail(20).mean())
            if vol_ma20 < 150_000.0:
                continue

            close_now = float(df["close"].iloc[-1])
            price_vnd = close_now * 1000.0 if close_now < 1000.0 else close_now
            gtgd_tb_20p = round((vol_ma20 * price_vnd) / 1e9, 2)
            if gtgd_tb_20p < 3.0:
                continue

            # Pipeline VSA & Mansfield RS
            d1 = analyze_vsa(df)
            d1 = calculate_mansfield_rs(d1, benchmark_df=bm_df, data_dir=p_dir)
            d1 = analyze_orderflow(d1)
            vcp_info = detect_vcp_multi_stage(d1)

            # TẦNG 1C: Chặn cứng 52W Breakdown Veto
            is_bd_52w = bool(d1["is_breakdown_52w"].iloc[-1]) if "is_breakdown_52w" in d1.columns else False
            if is_bd_52w:
                continue

            # TẦNG 2: Mansfield RS > 0 VÀ (Higher Low == True hoặc Close > MA50)
            rs_now = float(d1["mansfield_rs"].iloc[-1]) if "mansfield_rs" in d1.columns else 0.0
            if rs_now <= 0.0:
                continue

            ma50_now = float(d1["ma50"].iloc[-1]) if "ma50" in d1.columns and pd.notna(d1["ma50"].iloc[-1]) else 0.0
            is_above_ma50 = bool(ma50_now > 0 and close_now > ma50_now)
            is_hl_div = False
            if bm_df is not None and not bm_df.empty:
                is_hl_div = ResilientMarketScanner.detect_higher_low_divergence(d1, bm_df, lookback=20)[0]
            is_hl = bool(is_hl_div or ResilientMarketScanner.check_higher_low(d1, lookback=40))

            if not (is_hl or is_above_ma50):
                continue

            # Range Position 52W [0%, 25%]: Siết chặt điều kiện (bắt buộc Higher Low + SOS + Close > MA50)
            range_pos_52w = float(d1["range_pos_52w"].iloc[-1]) if "range_pos_52w" in d1.columns else 50.0
            has_recent_sos = any(
                "SOS" in str(r.get("vsa_short", "") or "").upper() or "SOS" in str(r.get("vsa_signal", "") or "").upper()
                for _, r in d1.tail(5).iterrows()
            )
            if range_pos_52w <= 25.0 and not (is_hl and has_recent_sos and is_above_ma50):
                continue

            # TẦNG 3A: Tín hiệu VSA tích cực trong 3 phiên gần nhất
            recent_3 = d1.tail(3)
            pos_signals: List[str] = []
            for _, r in recent_3.iterrows():
                s_code = str(r.get("vsa_short", "") or "").upper()
                s_name = str(r.get("vsa_signal", "") or "").upper()
                if any(kw in s_code or kw in s_name for kw in POSITIVE_VSA_KEYWORDS):
                    label = str(r.get("vsa_signal", "") or r.get("vsa_short", "")).strip()
                    if label and label not in pos_signals:
                        pos_signals.append(label)

            if not pos_signals:
                continue

            # TẦNG 3B: Veto Rule (5 phiên gần nhất không có phiên giảm <= -2.5%, đóng đáy <= 25%, Vol > 1.0x)
            if _has_veto_bar(d1, lookback=5):
                continue

            # Chấm điểm hội tụ & sinh kịch bản mua
            rec = generate_stock_recommendation(d1, sym, vcp_info=vcp_info)
            triggers = generate_next_session_triggers(
                d1,
                symbol=sym,
                current_rec=rec.get("action", "THEO DÕI"),
                risk_metrics=rec,
            )

            bo = triggers.get("breakout_trigger", {})
            pb = triggers.get("pullback_trigger", {})
            buy_zone = f"{pb.get('zone_low', close_now):,.2f} – {pb.get('zone_high', close_now):,.2f}"
            vol_morning = int(bo.get("vol_morning", int(round(vol_ma20 * 0.60, 0))))

            sec_name = symbol_sector_map.get(sym, "Khác")
            passed_rows.append({
                "Mã CK": sym,
                "Ngành": sec_name,
                "Pha RRG": sector_phase_map.get(sec_name, "—"),
                "Giá Hiện Tại": round(close_now, 2),
                "Điểm Confluence": int(rec.get("score", 50)),
                "Mansfield RS": round(rs_now, 2),
                "GTGD TB 20P (Tỷ)": gtgd_tb_20p,
                "Tín Hiệu VSA (3P)": ", ".join(pos_signals),
                "Higher Low": "✅ Có" if is_hl else "—",
                "Khuyến Nghị": str(rec.get("action", "THEO DÕI")),
                "Buy Zone": buy_zone,
                "Stop Loss": round(float(rec.get("sl_price", close_now * 0.95)), 2),
                "Vol Sáng <11h30": vol_morning,
            })
        except Exception:
            continue

    if not passed_rows:
        return pd.DataFrame()

    out_df = pd.DataFrame(passed_rows)
    out_df = out_df.sort_values(
        by=["Điểm Confluence", "Mansfield RS", "GTGD TB 20P (Tỷ)"],
        ascending=[False, False, False],
    ).head(top_n).reset_index(drop=True)
    return out_df


def _determine_max_nav_exposure(regime_info: Dict[str, Any]) -> str:
    """Xác định tỷ trọng cổ phiếu tối đa được phép nắm giữ dựa trên Đèn Giao Thông."""
    status = str(regime_info.get("status", "YELLOW")).upper()
    if status == "GREEN":
        return "80% – 100% NAV (Thuận lợi giải ngân theo dòng dẫn)"
    elif status == "RED":
        return "0% – 20% NAV (TẠM DỪNG MUA MỚI, ưu tiên bảo toàn vốn & tiền mặt)"
    return "30% – 50% NAV (Giải ngân thăm dò chọn lọc, không dùng Margin)"


def _build_portfolio_action_rows(
    data_dir: Path,
    as_of_date: Optional[str],
    batch_results_map: Dict[str, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Tổng hợp hành động cụ thể cho từng vị thế đang mở (OPEN) trong portfolio_positions.csv."""
    pnl_data = update_portfolio_pnl(data_dir=data_dir, as_of_date=as_of_date)
    pos_df = pnl_data.get("positions", pd.DataFrame())
    if pos_df is None or pos_df.empty:
        return []

    rows: List[Dict[str, Any]] = []
    for _, r in pos_df.iterrows():
        sym = str(r.get("Mã CK", r.get("symbol", ""))).strip().upper()
        if not sym:
            continue
        entry_p = float(r.get("Giá Vốn", r.get("entry_price", 0.0)) or 0.0)
        cur_p = float(r.get("Giá Hiện Tại", r.get("current_price", entry_p)) or entry_p)
        pnl_pct = float(r.get("Lãi / Lỗ (%)", r.get("pnl_pct", 0.0)) or 0.0)
        sl_p = float(r.get("Stop Loss", r.get("stop_loss", 0.0)) or 0.0)
        tp1_p = float(r.get("TP1 (1:2)", r.get("tp1", 0.0)) or 0.0)

        # Kiểm tra Veto Rule & khuyến nghị Multi-Agent
        b_item = batch_results_map.get(sym, {})
        agent_rec = str(b_item.get("recommendation", "")).upper()

        has_veto = False
        is_52w_broken = False
        try:
            sdf = load_stock_data(sym, data_dir=data_dir, max_bars=260, include_orderflow=False)
            if sdf is not None and not sdf.empty:
                if as_of_date:
                    sdf = sdf[sdf["date"] <= pd.to_datetime(as_of_date)]
                if len(sdf) >= 5:
                    sdf_vsa = analyze_vsa(sdf)
                    has_veto = _has_veto_bar(sdf_vsa, lookback=5)
                    is_bd_col = bool(sdf_vsa["is_breakdown_52w"].iloc[-1]) if "is_breakdown_52w" in sdf_vsa.columns else False
                    ma200_v = float(sdf_vsa["ma200"].iloc[-1]) if "ma200" in sdf_vsa.columns and pd.notna(sdf_vsa["ma200"].iloc[-1]) else 0.0
                    dist_l52 = float(sdf_vsa["dist_low_52w_pct"].iloc[-1]) if "dist_low_52w_pct" in sdf_vsa.columns else 99.0
                    is_52w_broken = bool(is_bd_col or (ma200_v > 0 and cur_p < ma200_v and dist_l52 < 3.0))
        except Exception:
            has_veto = False

        if sl_p > 0 and cur_p <= sl_p:
            action_cmd = "🔴 CẮT LỖ KỶ LUẬT (Vi phạm Stop Loss)"
        elif tp1_p > 0 and cur_p >= tp1_p:
            action_cmd = "🟢 CHỐT LỜI 50% (Đạt mục tiêu TP1)"
        elif has_veto or any(k in agent_rec for k in ("BÁN", "HẠ TỶ TRỌNG", "PHÒNG THỦ")):
            action_cmd = "⚠️ CẢNH BÁO KHÔNG MUA THÊM / HẠ TỶ TRỌNG"
        else:
            action_cmd = "🟡 NẮM GIỮ & THEO DÕI (Chặn lỗ tại SL)"

        if is_52w_broken:
            action_cmd = f"{action_cmd} [CẢNH BÁO GÃY KÊNH 52W/MA200 - KHÔNG TRUNG BÌNH GIÁ XUỐNG]"

        rows.append({
            "symbol": sym,
            "entry_price": entry_p,
            "current_price": cur_p,
            "pnl_pct": pnl_pct,
            "stop_loss": sl_p,
            "tp1": tp1_p,
            "action_cmd": action_cmd,
        })
    return rows


def generate_action_plan_markdown(
    date_tag: str,
    regime_info: Dict[str, Any],
    vni_triggers: Dict[str, Any],
    portfolio_rows: List[Dict[str, Any]],
    top_candidates_df: pd.DataFrame,
) -> str:
    """Biên soạn Tờ Trình Kế Hoạch Hành Động Ngày Mai gồm 3 phần A, B, C."""
    vni_close = float(regime_info.get("vni_close", 0.0) or 0.0)
    vni_chg = float(regime_info.get("vni_change_pct", 0.0) or 0.0)
    dist_cnt = int(regime_info.get("dist_days_count", regime_info.get("dist_days", 0)) or 0)
    ma50_pct = float(regime_info.get("pct_above_ma50", regime_info.get("above_ma50_pct", 0.0)) or 0.0)
    max_nav = _determine_max_nav_exposure(regime_info)

    bo_vni = vni_triggers.get("breakout_trigger", {})
    pb_vni = vni_triggers.get("pullback_trigger", {})
    cn_vni = vni_triggers.get("cancel_trigger", {})
    res_zone = bo_vni.get("price", vni_close)
    sup_zone = cn_vni.get("invalidation_price", vni_close * 0.97)
    bal_zone = f"{pb_vni.get('zone_low', vni_close):,.2f} – {pb_vni.get('zone_high', vni_close):,.2f}"

    lines: List[str] = [
        f"# 📋 TỜ TRÌNH KẾ HOẠCH HÀNH ĐỘNG NGÀY MAI (AUTO-PILOT {date_tag})",
        f"*Thời điểm khởi tạo: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Hệ thống Định lượng VSA - Wyckoff*",
        "",
        "---",
        "",
        "## PHẦN A — BỐI CẢNH THỊ TRƯỜNG CHUNG (VN-INDEX)",
        f"- **Trạng thái Đèn Giao Thông:** `{regime_info.get('label', 'N/A')}`",
        f"- **VN-Index đóng cửa:** **{vni_close:,.2f}** ({vni_chg:+.2f}%) | **Số ngày phân phối (25P):** **{dist_cnt} ngày** | **Độ rộng (> MA50):** **{ma50_pct:.1f}%**",
        f"- **Vùng cân bằng phiên kế tiếp:** `{bal_zone}` | **Kháng cự cần vượt:** `{res_zone:,.2f}` | **Hỗ trợ phòng thủ:** `{sup_zone:,.2f}`",
        f"- **Tỷ trọng cổ phiếu tối đa được phép nắm giữ ngày mai:** **`{max_nav}`**",
        f"- **Chỉ dẫn chiến lược:** {regime_info.get('action_advice', '')}",
        "",
        "---",
        "",
        "## PHẦN B — HÀNH ĐỘNG CỤ THỂ CHO DANH MỤC ĐANG CẦM (`portfolio_positions.csv`)",
    ]

    if portfolio_rows:
        lines.extend([
            "| Mã CK | Giá Vốn | Giá Hiện Tại | % Lãi/Lỗ | Ngưỡng Stop Loss | Mục Tiêu TP1 | Mệnh Lệnh Hành Động Ngày Mai |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
        ])
        for pr in portfolio_rows:
            lines.append(
                f"| **{pr['symbol']}** | {pr['entry_price']:,.2f} | {pr['current_price']:,.2f} | "
                f"**{pr['pnl_pct']:+.2f}%** | {pr['stop_loss']:,.2f} | {pr['tp1']:,.2f} | {pr['action_cmd']} |"
            )
    else:
        lines.append("- *Hiện chưa có vị thế nào đang mở (`OPEN`) trong Sổ Giao Dịch (`data/portfolio_positions.csv`).*")

    lines.extend([
        "",
        "---",
        "",
        "## PHẦN C — TOP CƠ HỘI GIẢI NGÂN MỚI (TỪ PHỄU LỌC TỰ ĐỘNG 3 TẦNG)",
    ])

    if top_candidates_df is not None and not top_candidates_df.empty:
        lines.extend([
            "| Mã CK | Ngành (Pha RRG) | Điểm Confluence | Vùng Mua An Toàn (Buy Zone) | Điểm Cắt Lỗ (Stop Loss) | Điều Kiện Vol Sáng (< 11h30) |",
            "| :--- | :--- | :---: | :---: | :---: | :---: |",
        ])
        for _, row in top_candidates_df.iterrows():
            lines.append(
                f"| **{row['Mã CK']}** | {row['Ngành']} ({row['Pha RRG']}) | **{row['Điểm Confluence']}/100** | "
                f"`{row['Buy Zone']}` | `{row['Stop Loss']:,.2f}` | >= **{int(row['Vol Sáng <11h30']):,} CP** |"
            )
    else:
        lines.append("- *Không có mã nào vượt qua đồng thời cả 3 tầng lọc Phễu Tự Động (hoặc bị loại bởi quy tắc Veto).*")

    return "\n".join(lines) + "\n"


def run_daily_autopilot(
    data_dir: Union[str, Path] = DATA_DIR,
    benchmark_symbol: str = DEFAULT_BENCHMARK,
    as_of_date: Optional[str] = None,
    top_n: int = 10,
    export_root: Union[str, Path] = Path("exports"),
    drive_root: Optional[Union[str, Path]] = None,
    api_key: Optional[str] = None,
    progress_callback: Optional[Callable[[str, int, int, str], None]] = None,
) -> Dict[str, Any]:
    """
    Thực thi quy trình Auto-Pilot cuối ngày khép kín:
    1. Quét Phễu 3 Tầng chọn Top 5 cơ hội.
    2. Hợp nhất VNINDEX + Vị thế OPEN + Watchlist + Top 5 -> Chạy Batch Multi-Agent.
    3. Xuất bản Tờ Trình Kế Hoạch Hành Động Ngày Mai (`Ke_Hoach_Hanh_Dong_{YYYY-MM-DD}.md`).
    4. Đồng bộ Google Drive (`Du_Lieu_Chung_Khoan_Hang_Ngay/`).
    """
    p_dir = Path(data_dir)
    as_of_clean = str(as_of_date or "").strip() or None

    # Bước 1: Quét Phễu 3 Tầng
    def _funnel_cb(cur: int, tot: int, sym: str) -> None:
        if progress_callback:
            progress_callback("funnel", cur, tot, sym)

    top_df = auto_select_top_candidates(
        data_dir=p_dir,
        benchmark_symbol=benchmark_symbol,
        as_of_date=as_of_clean,
        top_n=top_n,
        progress_callback=_funnel_cb,
    )

    # Bước 2: Gom danh sách hợp nhất
    merged_symbols: List[str] = [benchmark_symbol.upper()]
    open_df = get_open_positions()
    open_syms = [str(s).strip().upper() for s in open_df["symbol"].tolist()] if not open_df.empty else []
    wl_syms = [str(s).strip().upper() for s in get_watchlist()]
    top_syms = [str(s).strip().upper() for s in top_df["Mã CK"].tolist()] if not top_df.empty else []

    for s in open_syms + wl_syms + top_syms:
        if s and s not in merged_symbols:
            merged_symbols.append(s)

    def _batch_cb(cur: int, tot: int, sym: str) -> None:
        if progress_callback:
            progress_callback("batch", cur, tot, sym)

    batch_res = run_batch_multi_agent_export(
        symbols=merged_symbols,
        data_dir=p_dir,
        benchmark_symbol=benchmark_symbol,
        as_of_date=as_of_clean,
        lookback_bars=20,
        candle_bars=30,
        export_root=export_root,
        api_key=api_key,
        progress_callback=_batch_cb,
    )

    date_tag = batch_res["date_tag"]
    batch_results_map = {item["symbol"]: item for item in batch_res.get("results", [])}

    # Bước 3: Phân tích bối cảnh VNINDEX & Danh mục đang cầm -> Xuất Tờ Trình
    regime_info = analyze_market_regime(
        data_dir=p_dir,
        benchmark_symbol=benchmark_symbol,
        as_of_date=as_of_clean,
    )
    bm_df = load_benchmark_data(data_dir=p_dir, benchmark_symbol=benchmark_symbol)
    if bm_df is not None and not bm_df.empty and as_of_clean:
        bm_df = bm_df[bm_df["date"] <= pd.to_datetime(as_of_clean)].reset_index(drop=True)
    vni_triggers: Dict[str, Any] = {}
    if bm_df is not None and not bm_df.empty:
        bm_vsa = analyze_vsa(bm_df)
        vni_rec = generate_stock_recommendation(bm_vsa, benchmark_symbol, market_regime=regime_info)
        vni_triggers = generate_next_session_triggers(
            bm_vsa,
            symbol=benchmark_symbol,
            current_rec=vni_rec.get("action", "THEO DÕI"),
            risk_metrics=vni_rec,
        )

    portfolio_rows = _build_portfolio_action_rows(
        data_dir=p_dir,
        as_of_date=as_of_clean,
        batch_results_map=batch_results_map,
    )

    action_plan_md = generate_action_plan_markdown(
        date_tag=date_tag,
        regime_info=regime_info,
        vni_triggers=vni_triggers,
        portfolio_rows=portfolio_rows,
        top_candidates_df=top_df,
    )

    export_root_path = Path(export_root)
    export_root_path.mkdir(parents=True, exist_ok=True)
    action_plan_filename = f"Ke_Hoach_Hanh_Dong_{date_tag}.md"
    action_plan_path = export_root_path / action_plan_filename
    action_plan_path.write_text(action_plan_md, encoding="utf-8")

    # Lưu thêm một bản vào thư mục batch_{date_tag}
    batch_plan_path = Path(batch_res["export_dir"]) / action_plan_filename
    batch_plan_path.write_text(action_plan_md, encoding="utf-8")

    # Bước 4: Đồng bộ Google Drive
    drive_sync = sync_to_google_drive(
        batch_res=batch_res,
        action_plan_path=action_plan_path,
        drive_root=drive_root,
    )

    return {
        "date_tag": date_tag,
        "merged_symbols": merged_symbols,
        "top_candidates_df": top_df,
        "portfolio_rows": portfolio_rows,
        "regime_info": regime_info,
        "action_plan_filename": action_plan_filename,
        "action_plan_path": str(action_plan_path),
        "action_plan_md": action_plan_md,
        "batch_result": batch_res,
        "drive_sync": drive_sync,
    }
