"""
Module src/batch_exporter.py:
Hệ thống Chạy Tự Động Phân Tích Đa Tầng Hàng Loạt (Batch Multi-Agent & Fact Sheet Exporter).
Tái sử dụng 100% pipeline chuẩn (data_loader -> vsa_engine -> relative_strength -> orderflow ->
QuantDiagnostician -> WyckoffStrategist -> ExecutiveReporter -> get_recent_candles_table)
và đóng gói thành cặp file đối soát (.md + .csv UTF-8-SIG) kèm file nén Batch_Audit_{YYYY-MM-DD}.zip.
"""

from datetime import datetime
import io
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Union
import zipfile

import pandas as pd

from config import DATA_DIR, DEFAULT_BENCHMARK
from src.agents.agent_executive_reporter import ExecutiveReporter
from src.agents.agent_quant_diagnostician import QuantDiagnostician
from src.agents.agent_wyckoff_strategist import WyckoffStrategist
from src.candle_reader import get_recent_candles_table
from src.data_loader import load_stock_data
from src.orderflow import analyze_orderflow
from src.relative_strength import calculate_mansfield_rs, load_benchmark_data
from src.vsa_engine import analyze_vsa, detect_vcp_multi_stage


def parse_symbol_list(raw_text: str) -> List[str]:
    """Chuẩn hóa chuỗi danh sách mã cổ phiếu phân cách bằng dấu phẩy / khoảng trắng / xuống dòng."""
    if not raw_text:
        return []
    tokens = str(raw_text).replace(";", ",").replace("\n", ",").split(",")
    cleaned: List[str] = []
    seen = set()
    for tok in tokens:
        for sub in tok.strip().split():
            sym = sub.strip().upper()
            if sym and sym not in seen:
                seen.add(sym)
                cleaned.append(sym)
    return cleaned


def run_batch_multi_agent_export(
    symbols: List[str],
    data_dir: Union[str, Path] = DATA_DIR,
    benchmark_symbol: str = DEFAULT_BENCHMARK,
    as_of_date: Optional[str] = None,
    lookback_bars: int = 20,
    candle_bars: int = 30,
    export_root: Union[str, Path] = Path("exports"),
    api_key: Optional[str] = None,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
) -> Dict[str, Any]:
    """
    Chạy tuần tự hệ thống Đa Tác Nhân (lookback=20) và trích xuất bảng Nhật ký nến 30 phiên
    cho toàn bộ danh sách `symbols`, đồng bộ theo mốc `as_of_date`.
    - Cô lập lỗi từng mã bằng try/except để không làm gián đoạn cả danh mục.
    - Lưu file vào `exports/batch_{YYYY-MM-DD}/` và tạo file nén `Batch_Audit_{YYYY-MM-DD}.zip`.
    """
    p_dir = Path(data_dir)
    as_of_clean = str(as_of_date or "").strip()

    bm_df = load_benchmark_data(data_dir=p_dir, benchmark_symbol=benchmark_symbol)
    if bm_df is not None and not bm_df.empty and as_of_clean:
        cutoff_ts = pd.to_datetime(as_of_clean)
        bm_df = bm_df[bm_df["date"] <= cutoff_ts].reset_index(drop=True)

    # Xác định date_tag chuẩn YYYY-MM-DD cho thư mục xuất bản và tên file đối soát
    if as_of_clean:
        date_tag = as_of_clean
    elif bm_df is not None and not bm_df.empty and "date" in bm_df.columns:
        date_tag = pd.to_datetime(bm_df["date"].max()).strftime("%Y-%m-%d")
    else:
        date_tag = datetime.now().strftime("%Y-%m-%d")

    export_dir = Path(export_root) / f"batch_{date_tag}"
    export_dir.mkdir(parents=True, exist_ok=True)

    diagnostician = QuantDiagnostician()
    strategist = WyckoffStrategist()
    reporter = ExecutiveReporter()

    clean_symbols = [str(s).strip().upper() for s in symbols if str(s).strip()]
    total = len(clean_symbols)

    summary_rows: List[Dict[str, Any]] = []
    per_symbol_results: List[Dict[str, Any]] = []
    errors: List[Dict[str, str]] = []
    exported_files: List[Path] = []

    for idx, sym in enumerate(clean_symbols, start=1):
        if progress_callback:
            try:
                progress_callback(idx, total, sym)
            except Exception:
                pass

        try:
            max_bars_to_load = 1500 if as_of_clean else None
            is_index = sym in ("VNINDEX", "VN-INDEX", "^VNINDEX", "VN30", "HNXINDEX")

            df = load_stock_data(sym, data_dir=p_dir, max_bars=max_bars_to_load)
            if (df is None or df.empty) and is_index:
                df = load_benchmark_data(data_dir=p_dir, benchmark_symbol=sym)

            if df is None or df.empty:
                errors.append({"symbol": sym, "reason": "Không tìm thấy dữ liệu lịch sử."})
                continue

            if as_of_clean:
                cutoff_ts = pd.to_datetime(as_of_clean)
                df = df[df["date"] <= cutoff_ts].reset_index(drop=True)

            if len(df) < 15:
                errors.append({"symbol": sym, "reason": f"Không đủ dữ liệu ({len(df)} phiên < 15 phiên)."})
                continue

            # 1. Pipeline định lượng D1 chuẩn hóa
            d1 = analyze_vsa(df)
            d1 = calculate_mansfield_rs(d1, benchmark_df=bm_df, data_dir=p_dir)
            d1 = analyze_orderflow(d1)
            detect_vcp_multi_stage(d1)

            # 2. Khởi chạy Hệ thống Đa Tác Nhân (lookback=20)
            diag_out = diagnostician.run({
                "df": d1,
                "symbol": sym,
                "lookback_bars": lookback_bars,
                "as_of_date": as_of_clean if as_of_clean else None,
            })
            fact_sheet = diag_out.get("fact_sheet", {})
            if "error" in fact_sheet:
                errors.append({"symbol": sym, "reason": str(fact_sheet["error"])})
                continue

            strat_out = strategist.run({
                "fact_sheet": fact_sheet,
                "api_key": api_key,
            })
            exec_out = reporter.run({
                "fact_sheet": fact_sheet,
                "strategist_output": strat_out,
            })

            plan = exec_out.get("plan", {})
            md_report = exec_out.get("markdown_report", "")

            md_filename = f"Bao_Cao_Wyckoff_{sym}_{date_tag}.md"
            md_path = export_dir / md_filename
            md_path.write_text(md_report, encoding="utf-8")
            exported_files.append(md_path)

            # 3. Trích xuất Bảng Nhật Ký Nến 30 Phiên (18 cột chuẩn UTF-8-SIG)
            candles_df = get_recent_candles_table(d1, num_bars=candle_bars)
            display_tbl_cols = [
                "Ngày", "Đóng Cửa", "% Thay Đổi", "Biên Độ (Spread)", "Tỷ Lệ Spread",
                "Khối Lượng (CP)", "Tỷ Lệ Vol", "Vị Trí Đóng", "Râu Trên", "Râu Dưới",
                "Ký Hiệu VSA", "Tín Hiệu VSA", "NN Mua Ròng (Tỷ)", "Cầu Chủ Động (CVD Delta)",
                "Mansfield RS", "Cảnh Báo CVD", "Vị Thế MA", "Diễn Giải Hành Vi",
            ]
            valid_cols = [c for c in display_tbl_cols if c in candles_df.columns]
            export_candles_df = candles_df[valid_cols] if valid_cols else candles_df

            csv_filename = f"{date_tag}_export_{sym}.csv"
            csv_path = export_dir / csv_filename
            csv_bytes = export_candles_df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
            csv_path.write_bytes(csv_bytes)
            exported_files.append(csv_path)

            # 4. Tổng hợp bảng tóm tắt
            trend_m = fact_sheet.get("trend_metrics", {})
            last_bar = fact_sheet.get("last_bar", {})
            close_now = float(trend_m.get("current_price", d1["close"].iloc[-1]))
            ma20_val = float(trend_m.get("ma20", 0.0) or 0.0)
            above_ma20 = close_now >= ma20_val if ma20_val > 0 else True
            ma20_status = f"Trên MA20 ({ma20_val:,.2f})" if above_ma20 else f"Dưới MA20 ({ma20_val:,.2f})"
            latest_vsa = str(last_bar.get("vsa_signal", "") or last_bar.get("vsa_short", "") or "—")
            rec_str = str(plan.get("recommendation", "THEO DÕI"))
            conf_score = int(fact_sheet.get("confluence_score", 50))

            summary_rows.append({
                "Mã CK": sym,
                "Giá Hiện Tại": round(close_now, 2),
                "Khuyến Nghị": rec_str,
                "Điểm Confluence": conf_score,
                "Vị Thế MA20": ma20_status,
                "Tín Hiệu VSA Mới Nhất": latest_vsa,
            })

            per_symbol_results.append({
                "symbol": sym,
                "close_now": round(close_now, 2),
                "recommendation": rec_str,
                "confluence_score": conf_score,
                "ma20_status": ma20_status,
                "latest_vsa": latest_vsa,
                "md_filename": md_filename,
                "md_text": md_report,
                "csv_filename": csv_filename,
                "csv_bytes": csv_bytes,
            })

        except Exception as exc:
            errors.append({"symbol": sym, "reason": str(exc)})
            continue

    # 5. Đóng gói file nén Batch_Audit_{YYYY-MM-DD}.zip
    zip_filename = f"Batch_Audit_{date_tag}.zip"
    zip_path = export_dir / zip_filename
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fpath in exported_files:
            if fpath.exists():
                zf.write(fpath, arcname=fpath.name)
    zip_bytes = zip_buffer.getvalue()
    zip_path.write_bytes(zip_bytes)

    return {
        "date_tag": date_tag,
        "export_dir": str(export_dir),
        "zip_path": str(zip_path),
        "zip_filename": zip_filename,
        "zip_bytes": zip_bytes,
        "summary_df": pd.DataFrame(summary_rows),
        "results": per_symbol_results,
        "errors": errors,
    }
