"""
Module src/resilient_scanner.py:
Hệ thống Tầm Soát Cổ Phiếu Kháng Thị Trường & Dẫn Sóng (Dynamic Resilient Leaders).
Định lượng mức độ giữ nhịp, phân kỳ sức mạnh giá (Alpha) và cấu trúc nâng đáy (Higher Low)
trong các nhịp điều chỉnh của VN-Index.
"""

import json
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd

from config import DATA_DIR, DEFAULT_BENCHMARK
from src.data_loader import load_stock_data, scan_available_symbols
from src.relative_strength import calculate_mansfield_rs, load_benchmark_data
from src.vsa_engine import analyze_vsa

WATCHLIST_FILE = Path("data/resilient_watchlist.json")


class ResilientMarketScanner:
    """
    Bộ đo lường và xếp hạng Cổ Phiếu Kháng Thị Trường & Siêu Dẫn Sóng (Resilient Leaders).
    """

    @staticmethod
    def detect_recent_market_swings(
        index_df: pd.DataFrame,
        window: int = 40,
        as_of_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Tự động xác định đỉnh Swing High gần nhất và đáy Swing Low sâu nhất của VN-Index
        trong khung quan sát gần đây (ví dụ đỉnh 2026-10-23 quanh 1,774 điểm, đáy 2026-11-03 quanh 1,699 điểm).

        Trả về:
          dict chứa thông tin đỉnh, đáy, ngày điều chỉnh, danh sách phiên đỏ, % giảm ròng.
        """
        if index_df is None or index_df.empty:
            return {}

        df = index_df.copy()
        df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
        df = df.sort_values("date").reset_index(drop=True)

        if as_of_date:
            df = df[df["date"] <= str(as_of_date)].reset_index(drop=True)

        if df.empty:
            return {}

        if "pct_change" not in df.columns:
            df["pct_change"] = df["close"].pct_change() * 100

        # Giới hạn khung nhìn window gần nhất
        sub_len = min(window, len(df))
        recent = df.tail(sub_len).copy().reset_index(drop=True)

        # Tìm Swing High trong vòng 22 phiên gần nhất (đỉnh tạo ra nhịp chỉnh hiện tại)
        search_peak_len = min(22, len(recent))
        recent_peak_window = recent.tail(search_peak_len)
        peak_rel_idx = recent_peak_window["close"].idxmax()
        swing_high_row = recent.loc[peak_rel_idx]

        # Từ đỉnh Swing High đến hiện tại, tìm đáy Swing Low sâu nhất
        sub_after_peak = recent.loc[peak_rel_idx:].copy().reset_index(drop=True)
        trough_rel_idx = sub_after_peak["close"].idxmin()
        swing_low_row = sub_after_peak.loc[trough_rel_idx]

        trading_dates = sub_after_peak["date"].tolist()
        down_dates = sub_after_peak[sub_after_peak["pct_change"] < 0]["date"].tolist()

        current_row = sub_after_peak.iloc[-1]
        vni_cum_return = (
            (float(current_row["close"]) / float(swing_high_row["close"]) - 1.0) * 100.0
        )
        max_drawdown = (
            (float(swing_low_row["close"]) / float(swing_high_row["close"]) - 1.0) * 100.0
        )

        return {
            "swing_high_date": str(swing_high_row["date"]),
            "swing_high_price": round(float(swing_high_row["close"]), 2),
            "swing_low_date": str(swing_low_row["date"]),
            "swing_low_price": round(float(swing_low_row["close"]), 2),
            "current_date": str(current_row["date"]),
            "current_price": round(float(current_row["close"]), 2),
            "trading_dates": trading_dates,
            "down_dates": down_dates,
            "down_sessions_count": len(down_dates),
            "total_sessions": len(trading_dates),
            "vni_cumulative_return": round(float(vni_cum_return), 2),
            "max_drawdown": round(float(max_drawdown), 2),
        }

    @staticmethod
    def detect_higher_low_divergence(
        stock_df: pd.DataFrame,
        benchmark_df: pd.DataFrame,
        lookback: int = 20,
    ) -> Tuple[bool, bool, bool]:
        """
        Nhận diện Phân kỳ Đáy (Higher Low Divergence) so với VN-Index trong 10-20 phiên gần nhất:
        - Đáy gần nhất (Low_t) và đáy swing trước đó (Low_{t-k}) của Cổ phiếu và VN-Index:
          * is_stock_higher_low = low_now >= (swing_low_prev * 0.99) (giữ được đáy cũ hoặc nâng đáy)
          * is_vni_lower_low = vni_low_now < (vni_swing_low_prev * 0.995) (VN-Index thủng đáy cũ)
        - Trả về: (is_hl_divergence, is_stock_higher_low, is_vni_lower_low)
        """
        if stock_df is None or stock_df.empty or benchmark_df is None or benchmark_df.empty:
            return False, False, False

        lookback_bars = min(max(lookback, 10), len(stock_df), len(benchmark_df))
        if lookback_bars < 5:
            return False, False, False

        s_tail = stock_df.tail(lookback_bars)
        b_tail = benchmark_df.tail(lookback_bars)

        # Phân chia 2 nhịp đáy: nhịp gần nhất (t) gồm 3-5 phiên cuối, nhịp trước (t-k) gồm các phiên còn lại
        k = max(3, min(5, lookback_bars // 3))

        s_prev = s_tail.iloc[:-k]
        s_curr = s_tail.iloc[-k:]
        swing_low_prev = float(s_prev["low"].min() if "low" in s_prev.columns else s_prev["close"].min())
        low_now = float(s_curr["low"].min() if "low" in s_curr.columns else s_curr["close"].min())

        b_prev = b_tail.iloc[:-k]
        b_curr = b_tail.iloc[-k:]
        vni_swing_low_prev = float(b_prev["low"].min() if "low" in b_prev.columns else b_prev["close"].min())
        vni_low_now = float(b_curr["low"].min() if "low" in b_curr.columns else b_curr["close"].min())

        is_stock_higher_low = bool(low_now >= (swing_low_prev * 0.99))
        is_vni_lower_low = bool(vni_low_now < (vni_swing_low_prev * 0.995))

        is_hl_divergence = bool(is_stock_higher_low and is_vni_lower_low)
        return is_hl_divergence, is_stock_higher_low, is_vni_lower_low

    @staticmethod
    def check_higher_low(df: pd.DataFrame, lookback: int = 40) -> bool:
        """
        Kiểm tra cấu trúc 2 đáy gần nhất của cổ phiếu có nâng đáy không (Swing Low 2 > Swing Low 1).
        """
        if df is None or len(df) < 5:
            return False

        closes = df["close"].tail(lookback).values
        n = len(closes)
        troughs = []
        # Tìm local troughs với order 2 hoặc 1
        for i in range(1, n - 1):
            if closes[i] <= closes[i - 1] and closes[i] <= closes[i + 1]:
                troughs.append(closes[i])

        if len(troughs) >= 2:
            return bool(troughs[-1] > troughs[-2])

        # Fallback: kiểm tra đáy 10 phiên gần nhất so với đáy 40 phiên
        min_10 = float(np.min(closes[-min(10, n) :]))
        min_all = float(np.min(closes))
        return bool(min_10 > min_all * 1.005)

    @staticmethod
    def check_vol_dryup_on_pullback(
        stock_df: pd.DataFrame, down_dates: List[str]
    ) -> bool:
        """
        Kiểm tra thanh khoản ở các phiên VN-Index giảm có cạn kiệt (vol_ratio < 0.85x MA20 hoặc vol_slope < 0).
        """
        if stock_df is None or stock_df.empty or not down_dates:
            return False

        df = stock_df.copy()
        df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
        df["vol_ma20"] = df["volume"].rolling(20, min_periods=5).mean()

        down_sub = df[df["date"].isin(down_dates)]
        if down_sub.empty:
            return False

        avg_down_vol = float(down_sub["volume"].mean())
        latest_vol_ma20 = float(df["vol_ma20"].iloc[-1]) if not pd.isna(df["vol_ma20"].iloc[-1]) else avg_down_vol

        vol_ratio = avg_down_vol / (latest_vol_ma20 + 1e-9)

        # Hệ số góc khối lượng trong các phiên chỉnh
        vols = down_sub["volume"].values
        slope_negative = False
        if len(vols) >= 2:
            x = np.arange(len(vols))
            slope = np.polyfit(x, vols, 1)[0]
            slope_negative = bool(slope < 0)

        return bool(vol_ratio < 0.85 or slope_negative)

    def scan_resilient_stocks(
        self,
        data_dir: Union[str, Path] = DATA_DIR,
        benchmark_symbol: str = DEFAULT_BENCHMARK,
        mode: str = "auto_swing",
        custom_start_date: Optional[str] = None,
        as_of_date: Optional[str] = None,
        min_resilience_ratio: float = 0.60,
        min_avg_volume: float = 150_000.0,
        exchange_filter: str = "Tất cả",
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
    ) -> pd.DataFrame:
        """
        Tầm soát toàn thị trường để tìm các cổ phiếu giữ giá vững vàng, kháng đà giảm VN-Index.

        Parameters:
          data_dir: Thư mục chứa dữ liệu .dat / .csv
          benchmark_symbol: Mã chỉ số chung (VNINDEX)
          mode: 'auto_swing' (tự động nhận diện đỉnh gần nhất) hoặc 'custom' (chọn ngày đỉnh)
          custom_start_date: Ngày bắt đầu nhịp chỉnh (YYYY-MM-DD) nếu mode == 'custom'
          as_of_date: Mốc ngày chốt phân tích
          min_resilience_ratio: Ngưỡng tỷ lệ giữ nhịp tối thiểu (0.60 = 60%)
          min_avg_volume: Khối lượng giao dịch TB 20 phiên tối thiểu (mặc định 150,000 CP/phiên)
          exchange_filter: 'Tất cả', 'Chỉ HOSE & HNX', hoặc 'Loại bỏ UPCoM'
          progress_callback: Hàm callback(current, total, symbol) hiển thị tiến độ
        """
        p_dir = Path(data_dir)
        benchmark_df = load_benchmark_data(
            data_dir=p_dir, benchmark_symbol=benchmark_symbol
        )

        if benchmark_df is None or benchmark_df.empty:
            return pd.DataFrame()

        benchmark_df["date"] = pd.to_datetime(benchmark_df["date"]).dt.strftime(
            "%Y-%m-%d"
        )
        benchmark_df = benchmark_df.sort_values("date").reset_index(drop=True)

        if as_of_date:
            benchmark_df = benchmark_df[
                benchmark_df["date"] <= str(as_of_date)
            ].reset_index(drop=True)

        if benchmark_df.empty:
            return pd.DataFrame()

        if "pct_change" not in benchmark_df.columns:
            benchmark_df["pct_change"] = benchmark_df["close"].pct_change() * 100

        # Xác định Swing High & Down Sessions
        if mode == "custom" and custom_start_date:
            start_date_str = str(custom_start_date)
            sub_b = benchmark_df[benchmark_df["date"] >= start_date_str].copy()
            if sub_b.empty:
                sub_b = benchmark_df.tail(15).copy()
            swing_high_date = sub_b["date"].iloc[0]
            swing_high_price = float(sub_b["close"].iloc[0])
            trading_dates = sub_b["date"].tolist()
            down_dates = sub_b[sub_b["pct_change"] < 0]["date"].tolist()
            current_close = float(sub_b["close"].iloc[-1])
            vni_cum_ret = ((current_close / swing_high_price) - 1.0) * 100.0
            down_sessions_count = len(down_dates)
        else:
            swing_info = self.detect_recent_market_swings(
                benchmark_df, window=40, as_of_date=as_of_date
            )
            swing_high_date = swing_info.get("swing_high_date")
            trading_dates = swing_info.get("trading_dates", [])
            down_dates = swing_info.get("down_dates", [])
            vni_cum_ret = swing_info.get("vni_cumulative_return", 0.0)
            down_sessions_count = len(down_dates)

        if down_sessions_count == 0 or len(trading_dates) == 0:
            return pd.DataFrame()

        # Tải bản đồ sàn niêm yết (HOSE, HNX, UPCOM)
        exchange_map = _load_exchange_map(p_dir)

        # Tạo mapping % thay đổi từng phiên của VNI
        vni_pct_map = (
            benchmark_df[benchmark_df["date"].isin(trading_dates)]
            .set_index("date")["pct_change"]
            .to_dict()
        )

        # Lấy danh sách các mã cổ phiếu phổ thông (loại bỏ phái sinh, chứng quyền, chỉ số)
        avail = scan_available_symbols(p_dir)
        stock_symbols = []
        for sym in sorted(avail.keys()):
            sym_clean = sym.strip().upper()
            if (
                len(sym_clean) == 3
                and sym_clean.isalpha()
                and "INDEX" not in sym_clean
                and sym_clean not in ("VN30", "HNX30", "UPCOM")
            ):
                stock_symbols.append(sym_clean)

        total_syms = len(stock_symbols)
        results = []

        for idx, sym in enumerate(stock_symbols):
            if progress_callback and (idx % 15 == 0 or idx == total_syms - 1):
                progress_callback(idx + 1, total_syms, sym)

            try:
                # 1. Lọc theo sàn giao dịch
                sym_ex = exchange_map.get(sym, "UNKNOWN")
                if exchange_filter == "Chỉ HOSE & HNX":
                    if sym_ex not in ("HOSE", "HNX"):
                        continue
                elif exchange_filter == "Loại bỏ UPCoM":
                    if sym_ex in ("UPCOM", "OTC"):
                        continue

                sdf = load_stock_data(sym, data_dir=p_dir)
                if sdf is None or len(sdf) < 25:
                    continue

                sdf["date"] = pd.to_datetime(sdf["date"]).dt.strftime("%Y-%m-%d")
                sdf = sdf.sort_values("date").reset_index(drop=True)

                if as_of_date:
                    sdf = sdf[sdf["date"] <= str(as_of_date)].reset_index(drop=True)

                if len(sdf) < 25:
                    continue

                # 2. Kiểm tra thanh khoản bình quân 20 phiên tối thiểu
                avg_vol_20 = float(sdf["volume"].tail(20).mean())
                if avg_vol_20 < min_avg_volume:
                    continue

                if "pct_change" not in sdf.columns:
                    sdf["pct_change"] = sdf["close"].pct_change() * 100

                # 3. Lọc dữ liệu trong nhịp điều chỉnh
                sub_s = sdf[sdf["date"].isin(trading_dates)].copy()

                # LOẠI BỎ MÃ TẮT THANH KHOẢN (INACTIVE STOCKS):
                # Yêu cầu số phiên có lệnh (volume > 0) trong nhịp >= 80% tổng số phiên của nhịp
                active_swing_sessions = int((sub_s["volume"] > 0).sum()) if "volume" in sub_s.columns else len(sub_s)
                min_active_required = int(len(trading_dates) * 0.8)
                if active_swing_sessions < min_active_required:
                    continue

                # Đếm số phiên kháng cự trên tập các phiên VNI giảm
                down_sub_s = sub_s[sub_s["date"].isin(down_dates)]
                valid_down_count = len(down_sub_s)
                if valid_down_count == 0:
                    continue

                active_down_sessions = int((down_sub_s["volume"] > 0).sum()) if "volume" in down_sub_s.columns else valid_down_count
                if active_down_sessions < int(len(down_dates) * 0.8):
                    continue

                # % biến động ròng của cổ phiếu trong toàn nhịp
                start_p = float(sub_s["close"].iloc[0])
                end_p = float(sub_s["close"].iloc[-1])
                cur_vol = float(sub_s["volume"].iloc[-1])
                vol_ratio = cur_vol / (avg_vol_20 + 1e-9)
                stock_cum_ret = ((end_p / start_p) - 1.0) * 100.0
                alpha = stock_cum_ret - vni_cum_ret

                # Tính Giá trị Giao dịch Trung bình 20 Phiên (Tỷ VNĐ)
                price_vnd = end_p * 1000.0 if end_p < 1000.0 else end_p
                gtgd_tb_20p = round((avg_vol_20 * price_vnd) / 1e9, 2)

                resilient_sessions = 0
                outperform_green_sessions = 0

                for _, r in down_sub_s.iterrows():
                    d_str = r["date"]
                    s_pct = float(r["pct_change"])
                    v_pct = float(vni_pct_map.get(d_str, -0.01))

                    # Kháng cự: giảm ít hơn VNI, giữ tham chiếu hoặc tăng ngược dòng
                    if s_pct >= v_pct or s_pct >= 0.0:
                        resilient_sessions += 1
                    if s_pct > 0.0:
                        outperform_green_sessions += 1

                resilience_ratio = (resilient_sessions / valid_down_count) * 100.0

                # Lọc theo tỷ lệ tối thiểu
                if resilience_ratio < (min_resilience_ratio * 100.0):
                    continue

                is_hl = self.check_higher_low(sdf, lookback=40)
                is_hl_divergence, is_stock_hl, is_vni_ll = self.detect_higher_low_divergence(sdf, benchmark_df, lookback=20)
                is_higher_low = bool(is_hl_divergence or is_hl)
                hl_badge = "🌟 Đáy 2 Cao Hơn VNI" if is_hl_divergence else ("✅ Nâng Đáy" if is_hl else "❌ Thủng Đáy")

                vol_dryup = self.check_vol_dryup_on_pullback(sdf, down_dates)

                # Mansfield RS
                try:
                    m_df = calculate_mansfield_rs(
                        sdf, benchmark_df=benchmark_df, data_dir=p_dir
                    )
                    mansfield_val = (
                        float(m_df["mansfield_rs"].iloc[-1])
                        if "mansfield_rs" in m_df.columns
                        else 0.0
                    )
                except Exception:
                    mansfield_val = 0.0

                # Tín hiệu VSA phiên gần nhất
                try:
                    vsa_df = analyze_vsa(sdf)
                    latest_vsa = (
                        str(vsa_df["vsa_signal"].iloc[-1])
                        if "vsa_signal" in vsa_df.columns
                        else "Neutral"
                    )
                except Exception:
                    latest_vsa = "Neutral"

                is_vsa_buy = any(
                    k in latest_vsa.upper()
                    for k in ["SOS", "LPS", "TEST", "SPRING", "SHAKE", "ABSORPTION", "NO SUPPLY"]
                )

                # Đảm bảo chỉ những mã có thanh khoản thực tế và dòng tiền thật mới được phân loại là Siêu Dẫn Sóng
                has_real_liquidity = bool(avg_vol_20 >= 150_000.0 and gtgd_tb_20p >= 2.0)

                # Phân loại trạng thái Dòng Tiền & Điểm ưu tiên dẫn sóng
                if (
                    resilience_ratio >= 75.0
                    and stock_cum_ret > 0.0
                    and is_higher_low
                    and is_vsa_buy
                    and has_real_liquidity
                ):
                    tracking_status = "🔥 Siêu Dẫn Sóng (Leader)"
                    priority = 1
                elif is_hl_divergence and has_real_liquidity:
                    tracking_status = "🌟 TẠO ĐÁY 2 SỚM (HIGHER LOW)"
                    priority = 1
                elif resilience_ratio >= 60.0 and stock_cum_ret >= 0.0:
                    tracking_status = "💪 Khỏe Hơn Thị Trường"
                    priority = 2
                elif stock_cum_ret < vni_cum_ret or (not is_hl and not is_hl_divergence):
                    tracking_status = "⚠️ Yếu / Bán Bù (Eliminated)"
                    priority = 4
                else:
                    tracking_status = "👀 Theo Dõi Thêm"
                    priority = 3

                results.append(
                    {
                        "Mã CP": sym,
                        "Sàn": sym_ex if sym_ex != "UNKNOWN" else "",
                        "Phân Loại Dòng Tiền": tracking_status,
                        "🌟 Đáy 2 Sớm": hl_badge,
                        "is_higher_low": is_higher_low,
                        "Giá Hiện Tại": round(end_p, 2),
                        "Khối Lượng (CP)": int(cur_vol),
                        "Tỷ Lệ Vol": round(vol_ratio, 2),
                        "GTGD TB 20P (Tỷ)": gtgd_tb_20p,
                        "Tỷ Lệ Giữ Nhịp (%)": f"{resilience_ratio:.1f}%",
                        "Số Phiên Kháng / Phiên VNI Đỏ": f"{resilient_sessions}/{valid_down_count} ({outperform_green_sessions} xanh)",
                        "% Biến Động Nhịp": f"{stock_cum_ret:+.2f}%",
                        "Hiệu Suất Vượt VNI (Alpha)": f"{alpha:+.2f}%",
                        "Đáy Sau Cao Hơn": hl_badge,
                        "Mansfield RS": round(mansfield_val, 2),
                        "Tín Hiệu Nến VSA": latest_vsa,
                        "Cạn Cung Khi Chỉnh": "✅ Cạn" if vol_dryup else "⚡ Bình thường",
                        "_priority": priority,
                        "_res_ratio": resilience_ratio,
                        "_cum_ret": stock_cum_ret,
                        "_alpha": alpha,
                    }
                )

            except Exception:
                continue

        if not results:
            return pd.DataFrame()

        res_df = pd.DataFrame(results)
        # Sắp xếp ưu tiên: Siêu Dẫn Sóng -> Tỷ Lệ Giữ Nhịp -> % Biến Động Nhịp -> Alpha
        res_df = res_df.sort_values(
            by=["_priority", "_res_ratio", "_cum_ret", "_alpha"],
            ascending=[True, False, False, False],
        ).reset_index(drop=True)

        res_df = res_df.drop(
            columns=["_priority", "_res_ratio", "_cum_ret", "_alpha"]
        )
        return res_df


# ==============================================================================
# HỆ THỐNG QUẢN LÝ RADAR THEO DÕI ĐỘNG T+5 (data/resilient_watchlist.json)
# ==============================================================================


def _ensure_watchlist_dir():
    WATCHLIST_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not WATCHLIST_FILE.exists():
        WATCHLIST_FILE.write_text("[]", encoding="utf-8")


def _load_exchange_map(data_dir: Path) -> Dict[str, str]:
    """
    Đọc mapping mã cổ phiếu sang sàn giao dịch (HOSE, HNX, UPCOM) từ file symbols.json của FireAnt.
    """
    map_ex: Dict[str, str] = {}
    candidates = [
        data_dir / "Extra" / "symbols.json",
        data_dir / "Extra" / "symbolInfo.json",
        Path("D:/Du lieu FireAnt/Extra/symbols.json"),
    ]
    for p in candidates:
        if p.exists():
            try:
                content = json.loads(p.read_text(encoding="utf-8", errors="ignore"))
                items = content.get("Items", []) if isinstance(content, dict) else content
                for it in items:
                    sym = str(it.get("Symbol", "")).strip().upper()
                    ex = str(it.get("Exchange", "")).strip().upper()
                    if ex == "HSX":
                        ex = "HOSE"
                    if sym and ex:
                        map_ex[sym] = ex
                if map_ex:
                    break
            except Exception:
                pass
    return map_ex


def get_resilient_watchlist() -> List[Dict[str, Any]]:
    """Đọc danh sách cổ phiếu trong Radar T+5."""
    _ensure_watchlist_dir()
    try:
        with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def add_to_resilient_watchlist(
    symbol: str,
    anchor_date: Optional[str] = None,
    entry_ref_price: Optional[float] = None,
    mode: Optional[str] = None,
    notes: str = "",
    data_dir: Union[str, Path] = DATA_DIR,
    latest_market_date: Optional[str] = None,
    added_date: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Lưu mã cổ phiếu vào Radar Thử Lửa với mốc T+0 là anchor_date.
    Tự động tính anchor_price, anchor_ma20 và swing_low_support tại mốc anchor_date.
    Tự động fallback nếu thiếu anchor_date.
    Nếu symbol đã có trong danh sách, cập nhật lại giá và ngày neo mới thay vì báo lỗi.
    Trả về dict: {"success": True, "message": ..., **record} hoặc {"success": False, "message": str(e)}.
    """
    try:
        radar_file = Path("data/resilient_watchlist.json")
        radar_file.parent.mkdir(parents=True, exist_ok=True)
        if not radar_file.exists():
            radar_file.write_text("[]", encoding="utf-8")

        sym_upper = symbol.strip().upper()
        p_dir = Path(data_dir)
        wl = get_resilient_watchlist()

        # Đọc dữ liệu cổ phiếu để xác định ngày và tính tham số kỹ thuật
        sdf = None
        try:
            sdf = load_stock_data(sym_upper, data_dir=p_dir)
            if sdf is not None and not sdf.empty:
                sdf["date_str"] = pd.to_datetime(sdf["date"]).dt.strftime("%Y-%m-%d")
                sdf = sdf.sort_values("date").reset_index(drop=True)
                sdf["ma20"] = sdf["close"].rolling(20, min_periods=5).mean()
        except Exception:
            sdf = None

        # Fallback an toàn nếu thiếu anchor_date
        raw_anchor = anchor_date or added_date
        target_anchor_date = str(raw_anchor).strip() if raw_anchor is not None else ""
        if not target_anchor_date or target_anchor_date.lower() == "none":
            if sdf is not None and not sdf.empty:
                target_anchor_date = str(sdf["date_str"].iloc[-1])
            elif latest_market_date and str(latest_market_date).strip().lower() != "none":
                target_anchor_date = str(latest_market_date).strip()
            else:
                target_anchor_date = pd.to_datetime("today").strftime("%Y-%m-%d")

        # Đọc dữ liệu để tính toán các tham số neo chuẩn xác tại ngày T+0
        anchor_price = 0.0
        anchor_ma20 = 0.0
        swing_low_support = 0.0

        if sdf is not None and not sdf.empty:
            target_row = sdf[sdf["date_str"] == target_anchor_date]
            if not target_row.empty:
                anchor_price = float(target_row["close"].values[0])
                anchor_ma20 = (
                    float(target_row["ma20"].values[0])
                    if not pd.isna(target_row["ma20"].values[0])
                    else anchor_price
                )
                past_df = sdf[sdf["date_str"] <= target_anchor_date]
                swing_low_support = float(past_df["low"].tail(20).min())
            else:
                # Fallback tìm ngày giao dịch gần nhất trước hoặc bằng target_anchor_date
                past_df = sdf[sdf["date_str"] <= target_anchor_date]
                if not past_df.empty:
                    anchor_price = float(past_df["close"].iloc[-1])
                    anchor_ma20 = (
                        float(past_df["ma20"].iloc[-1])
                        if not pd.isna(past_df["ma20"].iloc[-1])
                        else anchor_price
                    )
                    swing_low_support = float(past_df["low"].tail(20).min())
                else:
                    anchor_price = float(sdf["close"].iloc[-1])
                    anchor_ma20 = (
                        float(sdf["ma20"].iloc[-1])
                        if "ma20" in sdf and not pd.isna(sdf["ma20"].iloc[-1])
                        else anchor_price
                    )
                    swing_low_support = float(sdf["low"].tail(20).min())

        if anchor_price <= 0:
            anchor_price = (
                float(entry_ref_price)
                if entry_ref_price is not None and float(entry_ref_price) > 0
                else 10.0
            )
        if anchor_ma20 <= 0:
            anchor_ma20 = anchor_price
        if swing_low_support <= 0:
            swing_low_support = round(anchor_price * 0.95, 2)

        # Chuẩn hóa định dạng so sánh ngày để xác định Mode: LIVE vs REPLAY
        target_mode = "LIVE"
        if latest_market_date:
            try:
                anchor_dt = pd.to_datetime(target_anchor_date)
                latest_dt = pd.to_datetime(latest_market_date)
                if anchor_dt < latest_dt:
                    target_mode = "REPLAY"
                else:
                    target_mode = "LIVE"
            except Exception:
                target_mode = "REPLAY" if target_anchor_date < str(latest_market_date) else "LIVE"
        elif mode in ["LIVE", "REPLAY"]:
            target_mode = mode

        record = {
            "symbol": sym_upper,
            "mode": target_mode,
            "anchor_date": target_anchor_date,
            "anchor_price": round(float(anchor_price), 2),
            "anchor_ma20": round(float(anchor_ma20), 2),
            "swing_low_support": round(float(swing_low_support), 2),
            "entry_ref_price": round(float(anchor_price), 2),
            "added_date": target_anchor_date,
            "status": "⏳ ĐANG THỬ LỬA (T+0)",
            "notes": notes,
        }

        # Cập nhật nếu mã đã tồn tại trong Radar (cho phép cập nhật lại giá và ngày neo mới), hoặc thêm mới
        found = False
        for i, it in enumerate(wl):
            if it.get("symbol") == sym_upper:
                wl[i] = {**it, **record}
                found = True
                break

        if not found:
            wl.append(record)

        with open(WATCHLIST_FILE, "w", encoding="utf-8") as f:
            json.dump(wl, f, ensure_ascii=False, indent=2)

        return {
            "success": True,
            "message": f"Đã lưu {sym_upper} vào Radar Thử Lửa!",
            **record,
        }
    except Exception as e:
        return {
            "success": False,
            "message": str(e),
        }


def remove_from_resilient_watchlist(
    symbol: str, anchor_date: Optional[str] = None
) -> bool:
    """Xóa mã khỏi Radar T+5 (có thể chọn xóa theo cả mốc anchor_date)."""
    _ensure_watchlist_dir()
    wl = get_resilient_watchlist()
    sym_upper = symbol.strip().upper()
    if anchor_date:
        new_wl = [
            item
            for item in wl
            if not (
                item.get("symbol") == sym_upper
                and (
                    item.get("anchor_date") == str(anchor_date)
                    or item.get("added_date") == str(anchor_date)
                )
            )
        ]
    else:
        new_wl = [item for item in wl if item.get("symbol") != sym_upper]

    with open(WATCHLIST_FILE, "w", encoding="utf-8") as f:
        json.dump(new_wl, f, ensure_ascii=False, indent=2)
    return True


def sanitize_radar_records_mode(
    data_dir: Union[str, Path] = DATA_DIR,
    latest_market_date: Optional[str] = None,
) -> int:
    """
    Rà soát toàn bộ các bản ghi trong data/resilient_watchlist.json:
    - Nếu anchor_date < latest_market_date: chuyển mode thành "REPLAY".
    - Nếu anchor_date >= latest_market_date: chuyển mode thành "LIVE".
    Trả về số lượng bản ghi đã được dọn dẹp và chuẩn hóa mode.
    """
    _ensure_watchlist_dir()
    wl = get_resilient_watchlist()
    if not wl:
        return 0

    p_dir = Path(data_dir)
    target_latest_dt = None

    if latest_market_date:
        try:
            target_latest_dt = pd.to_datetime(latest_market_date)
        except Exception:
            target_latest_dt = None

    if target_latest_dt is None:
        try:
            bm_df = load_benchmark_data(p_dir, DEFAULT_BENCHMARK)
            if bm_df is not None and not bm_df.empty:
                target_latest_dt = pd.to_datetime(bm_df["date"]).max()
        except Exception:
            pass

    if target_latest_dt is None:
        return 0

    changed_count = 0
    for it in wl:
        anc_date_str = it.get("anchor_date") or it.get("added_date")
        if not anc_date_str:
            continue
        try:
            anc_dt = pd.to_datetime(anc_date_str)
            expected_mode = "REPLAY" if anc_dt < target_latest_dt else "LIVE"
            if it.get("mode") != expected_mode:
                it["mode"] = expected_mode
                changed_count += 1
        except Exception:
            pass

    if changed_count > 0:
        with open(WATCHLIST_FILE, "w", encoding="utf-8") as f:
            json.dump(wl, f, ensure_ascii=False, indent=2)

    return changed_count


def recalibrate_radar_anchor_prices(
    data_dir: Union[str, Path] = DATA_DIR,
) -> int:
    """
    Tự động quét lại toàn bộ các bản ghi trong data/resilient_watchlist.json:
    - Đối với các bản ghi mode == "REPLAY": Đọc lại file dữ liệu của mã đó, tìm đúng giá đóng cửa tại anchor_date
      để ghi đè lại anchor_price chuẩn xác (ví dụ CTD ngày 2026-11-03 phải là 65.50 thay vì 71.00).
    - Tính lại % Lãi/Lỗ: pnl_pct = ((current_price - anchor_price) / anchor_price) * 100.
    Trả về số lượng bản ghi đã được hiệu chỉnh.
    """
    _ensure_watchlist_dir()
    wl = get_resilient_watchlist()
    if not wl:
        return 0

    p_dir = Path(data_dir)
    changed_count = 0

    for it in wl:
        mode = it.get("mode", "LIVE")
        anc_date = it.get("anchor_date") or it.get("added_date")
        sym = it.get("symbol")
        if not sym or not anc_date:
            continue

        if mode == "REPLAY":
            try:
                sdf = load_stock_data(sym, data_dir=p_dir)
                if sdf is None or sdf.empty:
                    continue

                sdf["date_str"] = pd.to_datetime(sdf["date"]).dt.strftime("%Y-%m-%d")
                sdf = sdf.sort_values("date").reset_index(drop=True)
                sdf["ma20"] = sdf["close"].rolling(20, min_periods=5).mean()

                target_row = sdf[sdf["date_str"] == str(anc_date)]
                if not target_row.empty:
                    correct_price = float(target_row["close"].values[0])
                    correct_ma20 = (
                        float(target_row["ma20"].values[0])
                        if not pd.isna(target_row["ma20"].values[0])
                        else correct_price
                    )
                    past_df = sdf[sdf["date_str"] <= str(anc_date)]
                    correct_sup = float(past_df["low"].tail(20).min())
                else:
                    past_df = sdf[sdf["date_str"] <= str(anc_date)]
                    if not past_df.empty:
                        correct_price = float(past_df["close"].iloc[-1])
                        correct_ma20 = (
                            float(past_df["ma20"].iloc[-1])
                            if not pd.isna(past_df["ma20"].iloc[-1])
                            else correct_price
                        )
                        correct_sup = float(past_df["low"].tail(20).min())
                    else:
                        continue

                old_price = float(it.get("anchor_price", 0.0))
                if abs(correct_price - old_price) > 0.001:
                    it["anchor_price"] = round(correct_price, 2)
                    it["entry_ref_price"] = round(correct_price, 2)
                    it["anchor_ma20"] = round(correct_ma20, 2)
                    it["swing_low_support"] = round(correct_sup, 2)
                    changed_count += 1

                # Tính lại % Lãi/Lỗ: pnl_pct = ((current_price - anchor_price) / anchor_price) * 100
                cur_p = float(it.get("current_price", 0.0))
                if cur_p > 0 and correct_price > 0:
                    it["pct_gain"] = round(((cur_p - correct_price) / correct_price) * 100.0, 2)

            except Exception:
                continue

    if changed_count > 0:
        with open(WATCHLIST_FILE, "w", encoding="utf-8") as f:
            json.dump(wl, f, ensure_ascii=False, indent=2)

    return changed_count


def audit_radar_records(
    data_dir: Union[str, Path] = DATA_DIR,
    current_view_date: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Thuật toán kiểm chứng chuỗi đường đi giá từ anchor_date đến current_view_date:
    1. KÍCH HOẠT MUA BỨT PHÁ (SOS BREAKOUT): Giá tăng >= +5% hoặc có nến SOS (Vol >= 1.4x MA20, Close Pos >= 70%)
       -> Gắn nhãn: 🚀 BỨT PHÁ DẪN SÓNG (T+{elapsed_bars})
    2. LOẠI BỎ VI PHẠM (BÁN BÙ): Giá đóng cửa thủng swing_low_support hoặc gãy MA20 kèm Vol >= 1.2x
       -> Gắn nhãn: ❌ BÁN BÙ / LOẠI BỎ (T+{elapsed_bars})
    3. ĐANG KIỂM ĐỊNH NỀN GIÁ: Vẫn giữ trên MA20 và hỗ trợ, dao động an toàn
       -> Gắn nhãn: ⏳ ĐANG THỬ LỬA (T+{elapsed_bars})
    """
    _ensure_watchlist_dir()
    p_dir = Path(data_dir)
    # Tự động chuẩn hóa mode LIVE vs REPLAY và hiệu chỉnh anchor_price trước khi audit
    sanitize_radar_records_mode(data_dir=p_dir)
    recalibrate_radar_anchor_prices(data_dir=p_dir)
    wl = get_resilient_watchlist()
    if not wl:
        return []

    updated_wl = []

    for item in wl:
        sym = item.get("symbol")
        anchor_date = item.get("anchor_date") or item.get("added_date")
        anchor_price = float(
            item.get("anchor_price") or item.get("entry_ref_price", 0.0)
        )

        try:
            sdf = load_stock_data(sym, data_dir=p_dir)
            if sdf is None or sdf.empty:
                updated_wl.append(item)
                continue

            sdf["date"] = pd.to_datetime(sdf["date"]).dt.strftime("%Y-%m-%d")
            sdf = sdf.sort_values("date").reset_index(drop=True)
            sdf["ma20"] = sdf["close"].rolling(20, min_periods=5).mean()
            sdf["vol_ma20"] = sdf["volume"].rolling(20, min_periods=5).mean()
            sdf["spread"] = sdf["high"] - sdf["low"]
            sdf["close_pos"] = (sdf["close"] - sdf["low"]) / (
                sdf["spread"] + 1e-9
            )

            # Lấy anchor_price, anchor_ma20 và swing_low_support chuẩn xác tại mốc anchor_date
            sub_anchor = sdf[sdf["date"] <= anchor_date]
            if not sub_anchor.empty:
                correct_anc_price = float(sub_anchor["close"].iloc[-1])
                if item.get("mode") == "REPLAY" or anchor_price <= 0:
                    anchor_price = correct_anc_price
                anchor_ma20 = float(
                    sub_anchor["ma20"].iloc[-1]
                    if not pd.isna(sub_anchor["ma20"].iloc[-1])
                    else anchor_price
                )
                swing_low_support = float(sub_anchor["low"].tail(20).min())
            else:
                anchor_ma20 = float(item.get("anchor_ma20") or anchor_price)
                swing_low_support = float(
                    item.get("swing_low_support") or (anchor_price * 0.95)
                )

            if current_view_date:
                sdf_view = sdf[sdf["date"] <= str(current_view_date)].copy()
            else:
                sdf_view = sdf.copy()

            if sdf_view.empty:
                updated_wl.append(item)
                continue

            # Chuỗi ngày giao dịch thực tế từ anchor_date đến current_view_date
            trading_bars = sdf_view[sdf_view["date"] >= anchor_date].copy()
            elapsed_bars = max(0, len(trading_bars) - 1)

            cur_row = sdf_view.iloc[-1]
            cur_price = float(cur_row["close"])
            cur_ma20 = (
                float(cur_row["ma20"])
                if not pd.isna(cur_row["ma20"])
                else cur_price
            )
            cur_vol = float(cur_row["volume"])
            cur_vol_ma20 = (
                float(cur_row["vol_ma20"])
                if not pd.isna(cur_row["vol_ma20"])
                else cur_vol
            )
            cur_vol_ratio = cur_vol / (cur_vol_ma20 + 1e-9)

            cur_pnl_pct = (
                ((cur_price / anchor_price) - 1.0) * 100.0
                if anchor_price > 0
                else 0.0
            )
            max_gain_pct = (
                ((trading_bars["high"].max() / anchor_price) - 1.0) * 100.0
                if anchor_price > 0 and not trading_bars.empty
                else cur_pnl_pct
            )
            max_drawdown_pct = (
                ((trading_bars["low"].min() / anchor_price) - 1.0) * 100.0
                if anchor_price > 0 and not trading_bars.empty
                else cur_pnl_pct
            )

            # Kiểm tra nến SOS Breakout trong các phiên sau anchor_date
            has_sos_breakout = False
            if len(trading_bars) > 1:
                after_bars = trading_bars.iloc[1:]
                for _, b in after_bars.iterrows():
                    b_vol_ratio = float(b["volume"]) / (
                        float(b["vol_ma20"]) + 1e-9
                    )
                    b_close_pos = float(b["close_pos"])
                    b_pct = (
                        float((b["close"] / b["open"] - 1.0) * 100.0)
                        if b["open"] > 0
                        else 0.0
                    )
                    if b_vol_ratio >= 1.4 and b_close_pos >= 0.70 and b_pct > 0:
                        has_sos_breakout = True
                        break

            # 1. KÍCH HOẠT MUA BỨT PHÁ (SOS BREAKOUT)
            if cur_pnl_pct >= 5.0 or has_sos_breakout:
                status_label = f"🚀 BỨT PHÁ DẪN SÓNG (T+{elapsed_bars})"
                status_type = "BREAKOUT"
                recommendation = "Xác nhận dẫn sóng bùng nổ vượt trội, duy trì vị thế hoặc canh nhịp pullback LPS gia tăng."

            # 2. LOẠI BỎ VI PHẠM (BÁN BÙ)
            elif cur_price < swing_low_support or (
                cur_price < cur_ma20 and cur_vol_ratio >= 1.2
            ):
                status_label = f"❌ BÁN BÙ / LOẠI BỎ (T+{elapsed_bars})"
                status_type = "VIOLATED"
                recommendation = "Bị áp lực bán bù gãy hỗ trợ / gãy MA20 với thanh khoản lớn, kiên quyết loại bỏ."

            # 3. ĐANG KIỂM ĐỊNH NỀN GIÁ
            else:
                status_label = f"⏳ ĐANG THỬ LỬA (T+{elapsed_bars})"
                status_type = "TESTING"
                recommendation = "Giữ vững nền giá trên MA20 và hỗ trợ, biên độ dao động an toàn. Tiếp tục theo dõi."

            item_res = {
                **item,
                "anchor_date": str(anchor_date),
                "anchor_price": round(anchor_price, 2),
                "anchor_ma20": round(anchor_ma20, 2),
                "swing_low_support": round(swing_low_support, 2),
                "entry_ref_price": round(anchor_price, 2),
                "mode": item.get("mode", "LIVE"),
                "current_price": round(cur_price, 2),
                "current_ma20": round(cur_ma20, 2),
                "current_date": str(cur_row["date"]),
                "pct_gain": round(cur_pnl_pct, 2),
                "max_gain_pct": round(max_gain_pct, 2),
                "max_drawdown_pct": round(max_drawdown_pct, 2),
                "days_elapsed": elapsed_bars,
                "status": status_label,
                "status_type": status_type,
                "recommendation": recommendation,
                "as_of_checked": str(cur_row["date"]),
            }
            updated_wl.append(item_res)

        except Exception:
            updated_wl.append(item)

    # Lưu lại kết quả kiểm chứng
    with open(WATCHLIST_FILE, "w", encoding="utf-8") as f:
        json.dump(updated_wl, f, ensure_ascii=False, indent=2)

    return updated_wl


def clean_violated_radar_records(
    data_dir: Union[str, Path] = DATA_DIR,
    current_view_date: Optional[str] = None,
) -> int:
    """
    Dọn dẹp và xóa bỏ toàn bộ các mã đã vi phạm áp lực bán bù khỏi Radar.
    Trả về số lượng mã đã được dọn dẹp.
    """
    _ensure_watchlist_dir()
    audited = audit_radar_records(
        data_dir=data_dir, current_view_date=current_view_date
    )
    kept = []
    removed_count = 0
    for it in audited:
        if it.get("status_type") == "VIOLATED" or "BÁN BÙ" in it.get(
            "status", ""
        ):
            removed_count += 1
        else:
            kept.append(it)

    with open(WATCHLIST_FILE, "w", encoding="utf-8") as f:
        json.dump(kept, f, ensure_ascii=False, indent=2)
    return removed_count


def update_and_audit_resilient_watchlist(
    data_dir: Union[str, Path] = DATA_DIR,
    as_of_date: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Backward-compatible wrapper for audit_radar_records."""
    return audit_radar_records(data_dir=data_dir, current_view_date=as_of_date)

