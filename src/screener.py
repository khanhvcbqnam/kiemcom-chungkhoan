from pathlib import Path
from typing import Callable, List, Optional, Tuple, Union

import numpy as np
import pandas as pd

from config import BENCHMARK_CANDIDATES, DATA_DIR
from src.data_loader import load_stock_data, scan_available_symbols
from src.orderflow import analyze_orderflow
from src.relative_strength import (
    analyze_stock_lead_bottom,
    calculate_mansfield_rs,
    find_market_bottom,
    load_benchmark_data,
)
from src.vsa_engine import analyze_vsa, detect_vcp_multi_stage

TARGET_VSA_SIGNALS = {
    "LPS (Sau SOS)",
    "SOS / Breakout",
    "Test Spring (Kiểm định)",
    "Spring (Rũ bỏ đáy)",
    "Test Cung",
    "No Supply",
    "EVR - Hấp thụ cung (Absorption)",
}

SIGNAL_PRIORITY_MAP = {
    "LPS (Sau SOS)": 1,
    "SOS / Breakout": 2,
    "Test Spring (Kiểm định)": 3,
    "Spring (Rũ bỏ đáy)": 4,
    "Test Cung": 5,
    "No Supply": 6,
    "EVR - Hấp thụ cung (Absorption)": 7,
    "Stopping Volume": 8,
    "Buying Climax (Mua cao trào)": 9,
    "Upthrust / Climax": 10,
    "EVR - Phân phối ngầm (Dumping)": 11,
    "No Demand (Tăng thiếu cầu)": 12,
    "Absorption / Effort vs Result": 13,
}


def _matches_breakout_filter(
    breakout_filter: str,
    dist_high_20: float,
    dist_high_60: float,
    dist_high_52w: float,
    is_bo_20: bool,
    is_bo_60: bool,
    is_bo_52w: bool,
) -> bool:
    """
    Kiểm tra điều kiện lọc Vị thế Đỉnh:
    - Vượt Đỉnh 52 Tuần (New 52W High / ATH)
    - Vượt Đỉnh Quý (New 60-Bar High)
    - Vượt Đỉnh Tháng (New 20-Bar High)
    - Tiệm cận Đỉnh 52W (Cách đỉnh <= 5% hoặc <= 10%)
    - Tiệm cận Đỉnh Quý (Cách đỉnh <= 5%)
    - Tiệm cận Đỉnh Tháng (Cách đỉnh <= 3%)
    """
    if not breakout_filter or str(breakout_filter).strip() in ("Tất cả", "None", ""):
        return True
    bf = str(breakout_filter).lower().strip()
    if "52" in bf and ("vượt" in bf or "new" in bf or "high" in bf) and "tiệm cận" not in bf and "cách" not in bf:
        return bool(is_bo_52w or dist_high_52w >= 0.0)
    if ("quý" in bf or "60" in bf) and ("vượt" in bf or "new" in bf) and "tiệm cận" not in bf and "cách" not in bf:
        return bool(is_bo_60 or dist_high_60 >= 0.0)
    if ("tháng" in bf or "20" in bf) and ("vượt" in bf or "new" in bf) and "tiệm cận" not in bf and "cách" not in bf:
        return bool(is_bo_20 or dist_high_20 >= -1.0)
    if "52" in bf and "5%" in bf:
        return dist_high_52w >= -5.0
    if "52" in bf and "10%" in bf:
        return dist_high_52w >= -10.0
    if ("quý" in bf or "60" in bf) and "5%" in bf:
        return dist_high_60 >= -5.0
    if ("tháng" in bf or "20" in bf) and "3%" in bf:
        return dist_high_20 >= -3.0
    return True


def _get_peak_tag(
    dist_high_20: float,
    dist_high_60: float,
    dist_high_52w: float,
    is_bo_20: bool,
    is_bo_60: bool,
    is_bo_52w: bool,
) -> str:
    """Trả về nhãn hiển thị trực quan vị thế đỉnh của cổ phiếu."""
    if is_bo_52w or dist_high_52w >= 0.0:
        return "🔥 Vượt Đỉnh 52W"
    if is_bo_60 or dist_high_60 >= 0.0:
        return "🚀 Vượt Đỉnh Quý"
    if is_bo_20 or dist_high_20 >= -1.0:
        return "⚡ Vượt Đỉnh Tháng"
    if dist_high_52w >= -5.0:
        return "🎯 Tiệm cận 52W (<=5%)"
    if dist_high_52w >= -10.0:
        return "🎯 Tiệm cận 52W (<=10%)"
    if dist_high_60 >= -5.0:
        return "Tiệm cận Đỉnh Quý (<=5%)"
    if dist_high_20 >= -3.0:
        return "Tiệm cận Đỉnh Tháng (<=3%)"
    return "Dưới Đỉnh"


def _resolve_as_of_window(
    benchmark_df: Optional[pd.DataFrame],
    as_of_date: Optional[Union[str, pd.Timestamp]],
    base_bars: int,
) -> Tuple[Optional[pd.Timestamp], int, Optional[pd.DataFrame]]:
    """
    Tính toán mốc cắt thời gian `cutoff_ts` và số phiên cần đọc từ cuối file `.dat` (`load_bars`)
    để khi người dùng chọn một ngày bất kỳ trong quá khứ (`as_of_date`), hệ thống vẫn tải đủ
    `base_bars` phiên tính ngược từ ngày `as_of_date` đó với tốc độ cao.
    """
    if as_of_date is None or str(as_of_date).strip() == "":
        sliced_bm = (
            benchmark_df.iloc[-base_bars:].reset_index(drop=True)
            if benchmark_df is not None and len(benchmark_df) > base_bars
            else benchmark_df
        )
        return None, base_bars, sliced_bm

    cutoff_ts = pd.to_datetime(as_of_date).replace(hour=23, minute=59, second=59)
    if benchmark_df is None or benchmark_df.empty:
        return cutoff_ts, base_bars + 500, None

    max_bm_dt = pd.to_datetime(benchmark_df["date"].iloc[-1])
    if cutoff_ts >= max_bm_dt:
        sliced_bm = (
            benchmark_df.iloc[-base_bars:].reset_index(drop=True)
            if len(benchmark_df) > base_bars
            else benchmark_df
        )
        return None, base_bars, sliced_bm

    bars_after = int((benchmark_df["date"] > cutoff_ts).sum())
    load_bars = base_bars + bars_after + 15
    bm_cut = benchmark_df[benchmark_df["date"] <= cutoff_ts]
    if len(bm_cut) > base_bars:
        bm_cut = bm_cut.iloc[-base_bars:]
    return cutoff_ts, load_bars, bm_cut.reset_index(drop=True)


def _slice_df_as_of(
    df: Optional[pd.DataFrame],
    cutoff_ts: Optional[pd.Timestamp],
    base_bars: int,
) -> Optional[pd.DataFrame]:
    """Cắt DataFrame cổ phiếu tính đến ngày `cutoff_ts` (nếu có) và giữ tối đa `base_bars` phiên."""
    if df is None or df.empty:
        return None
    if cutoff_ts is not None:
        df = df[df["date"] <= cutoff_ts]
        if df.empty:
            return None
    if len(df) > base_bars:
        df = df.iloc[-base_bars:]
    return df.reset_index(drop=True)


def run_market_screener(
    data_dir: Path = DATA_DIR,
    lookback_signal_bars: int = 3,
    min_mansfield_rs: float = 0.0,
    require_vcp: bool = True,
    allow_vcp_tightening: bool = True,
    min_avg_volume: float = 50_000.0,
    sort_mode: str = "signal_and_vol",
    signal_filter: Optional[str] = None,
    breakout_filter: str = "Tất cả",
    require_above_ma100_ma200: bool = False,
    as_of_date: Optional[Union[str, pd.Timestamp]] = None,
    max_symbols: Optional[int] = None,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
    **kwargs,
) -> pd.DataFrame:
    """
    Quét toàn bộ cổ phiếu trong thư mục D:\\Du lieu FireAnt và trả về bảng tổng hợp các mã thỏa mãn:
    1. Xuất hiện nến LPS (Sau SOS), No Supply, Test Cung hoặc SOS / Breakout trong 1-3 phiên gần nhất.
    2. Điểm số Mansfield RS nằm trong vùng tích cực (> 0).
    3. Xuất hiện cấu trúc co hẹp VCP với thanh khoản cạn kiệt.
    4. Vị thế vượt đỉnh / tiệm cận đỉnh tháng (20P), đỉnh quý (60P), đỉnh 52 tuần (250P).
    5. Tùy chọn lọc cổ phiếu có giá đóng cửa nằm trên cả đường MA100 và MA200 (`require_above_ma100_ma200`).
    6. Hỗ trợ chọn ngày khai thác quá khứ (`as_of_date`).
    """
    symbols_map = scan_available_symbols(data_dir)
    if not symbols_map:
        return pd.DataFrame()

    # Loại bỏ các mã chỉ số thị trường hoặc chứng quyền/trái phiếu khỏi danh sách lọc cổ phiếu
    excluded = {c.upper() for c in BENCHMARK_CANDIDATES} | {"VNINDEX", "VN30", "HNXINDEX", "UPCOMINDEX"}
    stock_items = [
        (sym, path)
        for sym, path in symbols_map.items()
        if sym not in excluded and len(sym) == 3 and sym.isalpha()
    ]
    # Nếu thư mục chỉ chứa các file CSV tên tùy ý (không phải mã 3 ký tự), quét toàn bộ trừ chỉ số
    if not stock_items:
        stock_items = [(sym, path) for sym, path in symbols_map.items() if sym not in excluded]

    if max_symbols is not None and max_symbols > 0:
        stock_items = stock_items[:max_symbols]

    # Tải dữ liệu chỉ số thị trường chung (VNINDEX) 1 lần duy nhất và tính cửa sổ cắt theo `as_of_date`
    raw_bm = load_benchmark_data(data_dir=data_dir)
    cutoff_ts, load_bars, benchmark_df = _resolve_as_of_window(raw_bm, as_of_date, base_bars=270)

    results = []
    total = len(stock_items)

    for idx, (sym, path) in enumerate(stock_items, start=1):
        if progress_callback is not None and (idx % 25 == 0 or idx == total or idx == 1):
            progress_callback(idx, total, sym)

        df_raw = load_stock_data(path, data_dir=data_dir, max_bars=load_bars, include_orderflow=False)
        df = _slice_df_as_of(df_raw, cutoff_ts, base_bars=270)
        if df is None or len(df) < 55:
            continue

        # Lọc nhanh thanh khoản tối thiểu (MA20 Volume) để loại bỏ cổ phiếu không có giao dịch
        avg_vol_20 = float(df["volume"].iloc[-20:].mean())
        if avg_vol_20 < min_avg_volume:
            continue

        # 0. Kiểm tra nhanh điều kiện Giá đóng cửa > MA100 & MA200 (nếu bật)
        close_now = float(df["close"].iloc[-1])
        ma100_val = float(df["close"].iloc[-100:].mean()) if len(df) >= 100 else float(df["close"].mean())
        ma200_val = float(df["close"].iloc[-200:].mean()) if len(df) >= 200 else float(df["close"].mean())
        is_above_ma100_200 = (close_now > ma100_val) and (close_now > ma200_val)
        if require_above_ma100_ma200 and not is_above_ma100_200:
            continue

        # 1. Tính VSA
        df_vsa = analyze_vsa(df)

        # Lọc theo Vị thế Vượt Đỉnh / Cách Đỉnh Tháng (20P), Quý (60P), 52 Tuần (250P)
        dist_high_20 = float(df_vsa["dist_high_20_pct"].iloc[-1]) if "dist_high_20_pct" in df_vsa.columns else -99.0
        dist_high_60 = float(df_vsa["dist_high_60_pct"].iloc[-1]) if "dist_high_60_pct" in df_vsa.columns else -99.0
        dist_high_52w = float(df_vsa["dist_high_52w_pct"].iloc[-1]) if "dist_high_52w_pct" in df_vsa.columns else -99.0
        is_bo_20 = bool(df_vsa["is_breakout_20"].iloc[-1]) if "is_breakout_20" in df_vsa.columns else False
        is_bo_60 = bool(df_vsa["is_breakout_60"].iloc[-1]) if "is_breakout_60" in df_vsa.columns else False
        is_bo_52w = bool(df_vsa["is_breakout_52w"].iloc[-1]) if "is_breakout_52w" in df_vsa.columns else False

        if not _matches_breakout_filter(
            breakout_filter, dist_high_20, dist_high_60, dist_high_52w, is_bo_20, is_bo_60, is_bo_52w
        ):
            continue

        recent_slice = df_vsa.iloc[-lookback_signal_bars:]
        if signal_filter and signal_filter not in ("Tất cả", ""):
            matched_rows = recent_slice[recent_slice["vsa_signal"] == signal_filter]
            if matched_rows.empty:
                continue
        else:
            matched_rows = recent_slice[recent_slice["vsa_signal"].isin(TARGET_VSA_SIGNALS)]
            if matched_rows.empty and (not breakout_filter or breakout_filter in ("Tất cả", "")):
                continue

        # Lấy tín hiệu VSA gần nhất trong chu kỳ
        if not matched_rows.empty:
            latest_sig_row = matched_rows.iloc[-1]
            vsa_sig_name = str(latest_sig_row["vsa_signal"])
            vsa_sig_date = pd.to_datetime(latest_sig_row["date"]).strftime("%Y-%m-%d")
            bars_ago = int(len(df_vsa) - 1 - df_vsa.index.get_loc(matched_rows.index[-1]))
            sig_priority = SIGNAL_PRIORITY_MAP.get(vsa_sig_name, 99)
            vsa_label = f"{vsa_sig_name} ({'Hôm nay' if bars_ago == 0 else f'T-{bars_ago}'})"
        else:
            last_sig_curr = str(df_vsa["vsa_signal"].iloc[-1])
            vsa_sig_name = last_sig_curr if last_sig_curr != "" else "—"
            vsa_sig_date = pd.to_datetime(df_vsa["date"].iloc[-1]).strftime("%Y-%m-%d")
            bars_ago = 99
            sig_priority = SIGNAL_PRIORITY_MAP.get(vsa_sig_name, 99)
            vsa_label = vsa_sig_name

        # 2. Tính Mansfield RS
        df_rs = calculate_mansfield_rs(df_vsa, benchmark_df=benchmark_df, data_dir=data_dir)
        current_rs = float(df_rs["mansfield_rs"].iloc[-1])
        rs_status = str(df_rs["rs_status"].iloc[-1])

        if current_rs <= min_mansfield_rs:
            continue

        # 3. Kiểm tra cấu trúc co hẹp VCP
        vcp_info = detect_vcp_multi_stage(df_rs)
        vcp_ok = vcp_info["is_vcp"] or (allow_vcp_tightening and vcp_info["is_tightening"])
        if require_vcp and not vcp_ok:
            continue

        # 4. Chỉ tải dữ liệu Orderflow (_NN, _CC) cho các mã đã vượt qua bộ lọc VSA + RS + VCP
        df_of_raw = load_stock_data(path, data_dir=data_dir, max_bars=load_bars, include_orderflow=True)
        df_with_of = _slice_df_as_of(df_of_raw, cutoff_ts, base_bars=140)
        df_full = analyze_orderflow(df_with_of if df_with_of is not None else df_rs)
        last_row = df_full.iloc[-1]
        last_vsa_row = df_rs.iloc[-1]
        prev_close = float(df_full["close"].iloc[-2]) if len(df_full) >= 2 else float(last_row["close"])
        pct_change = ((float(last_row["close"]) - prev_close) / max(prev_close, 1e-6)) * 100.0
        current_vol = round(float(last_row["volume"]), 0)

        # Chấm điểm hội tụ (0 - 100) giúp xếp hạng cổ phiếu mạnh nhất lên đầu
        score = 50.0
        score += min(20.0, max(0.0, current_rs * 1.5))
        if vcp_info["is_vcp"]:
            score += 20.0
        elif vcp_info["is_tightening"]:
            score += 10.0
        if vsa_sig_name == "LPS (Sau SOS)":
            score += 12.0
        elif vsa_sig_name == "SOS / Breakout":
            score += 10.0
        elif vsa_sig_name in ("Test Spring (Kiểm định)", "Spring (Rũ bỏ đáy)"):
            score += 11.0
        elif vsa_sig_name in ("Test Cung", "No Supply"):
            score += 8.0
        if is_above_ma100_200:
            score += 5.0
        if bool(last_row.get("cvd_bullish_div", False)):
            score += 5.0

        # Thưởng điểm cho vị thế vượt đỉnh / tiệm cận đỉnh
        if dist_high_52w >= -5.0 or is_bo_52w:
            score += 5.0
        elif dist_high_60 >= -3.0 or is_bo_60:
            score += 3.0

        peak_tag = _get_peak_tag(
            dist_high_20, dist_high_60, dist_high_52w, is_bo_20, is_bo_60, is_bo_52w
        )

        # 5. Đánh dấu 3 cột chất lượng nền giá (không lọc ẩn mã)
        # 5a. MA200 Dốc Lên
        ma200_slope_label = "—"
        if "ma200_slope" in df_vsa.columns and pd.notna(df_vsa["ma200_slope"].iloc[-1]):
            ma200_slope_label = "✅ Dốc lên" if float(df_vsa["ma200_slope"].iloc[-1]) > 0 else "⚠️ Ngang/Giảm"
        elif "ma200" in df_vsa.columns and len(df_vsa) >= 21 and pd.notna(df_vsa["ma200"].iloc[-1]) and pd.notna(df_vsa["ma200"].iloc[-21]):
            ma200_slope_label = "✅ Dốc lên" if float(df_vsa["ma200"].iloc[-1]) > float(df_vsa["ma200"].iloc[-21]) else "⚠️ Ngang/Giảm"

        # 5b. VCP Chuẩn Sách (>= 3 nhịp thu hẹp VÀ độ sâu nhịp cuối <= 5.0%)
        vcp_contractions = vcp_info.get("contractions", [])
        vcp_depths = vcp_info.get("depths", [])
        num_c = len(vcp_contractions)
        last_depth = float(vcp_depths[-1]) if vcp_depths else None
        if num_c >= 3 and last_depth is not None and last_depth <= 5.0:
            vcp_book_label = "⭐ Đạt (>=3V & <=5%)"
        elif num_c == 0:
            vcp_book_label = "—"
        elif num_c < 3 and last_depth is not None and last_depth > 5.0:
            vcp_book_label = f"{num_c} nhịp & Cuối >5%"
        elif num_c < 3:
            vcp_book_label = f"{num_c} nhịp"
        else:
            vcp_book_label = "Cuối >5%"

        # 5c. Nền Phẳng (Flat Base): 30 phiên gần nhất biên độ <= 15%, cách đỉnh 52W >= -10%, close >= MA50
        flat_base_label = "—"
        if len(df_vsa) >= 30:
            recent_30 = df_vsa.iloc[-30:]
            high_30 = float(recent_30["high"].max())
            low_30 = float(recent_30["low"].min())
            range_30 = (high_30 - low_30) / max(low_30, 1e-6)
            ma50_val = (
                float(df_vsa["ma50"].iloc[-1])
                if "ma50" in df_vsa.columns and pd.notna(df_vsa["ma50"].iloc[-1])
                else float(df_vsa["close"].iloc[-50:].mean())
            )
            if range_30 <= 0.15 and dist_high_52w >= -10.0 and close_now >= ma50_val:
                flat_base_label = "✅ Nền phẳng"

        # 5d. Định lượng trạng thái dao động lỏng (Wide & Loose) trên 20 phiên gần nhất
        tightness_label = "—"
        loose_detail = "—"
        if len(df_vsa) >= 20:
            r20 = df_vsa.iloc[-20:]
            h20 = pd.to_numeric(r20["high"], errors="coerce")
            l20 = pd.to_numeric(r20["low"], errors="coerce")
            c20 = pd.to_numeric(r20["close"], errors="coerce")
            v20 = pd.to_numeric(r20["volume"], errors="coerce")
            prev_c20 = pd.to_numeric(df_vsa["close"].shift(1).iloc[-20:], errors="coerce")
            if "vol_ma20" in df_vsa.columns:
                vma20 = pd.to_numeric(df_vsa["vol_ma20"].iloc[-20:], errors="coerce")
            else:
                vma20 = pd.to_numeric(df_vsa["volume"], errors="coerce").rolling(20, min_periods=5).mean().iloc[-20:]

            min_l20 = float(l20.min()) if l20.notna().any() else 0.0
            max_h20 = float(h20.max()) if h20.notna().any() else 0.0
            if min_l20 > 0 and max_h20 > 0:
                range_20p = (max_h20 - min_l20) / min_l20
                valid_c20 = c20 > 0
                spread_pct_series = ((h20 - l20) / c20.where(valid_c20)).dropna()
                avg_spread_20p = float(spread_pct_series.mean()) if not spread_pct_series.empty else 0.0

                hl_diff = h20 - l20
                wick_mask = (
                    (hl_diff > 0)
                    & valid_c20
                    & (((c20 - l20) / hl_diff.where(hl_diff > 0)) < 0.4)
                    & ((hl_diff / c20.where(valid_c20)) >= 0.03)
                )
                wick_fail_cnt = int(wick_mask.fillna(False).sum())

                valid_prev = prev_c20 > 0
                valid_vma = vma20 > 0
                pct_20 = (c20 - prev_c20) / prev_c20.where(valid_prev)
                heavy_mask = (
                    valid_prev
                    & valid_vma
                    & (c20 < prev_c20)
                    & (pct_20 <= -0.02)
                    & (v20 >= 1.2 * vma20)
                )
                heavy_sell_cnt = int(heavy_mask.fillna(False).sum())

                flag_range = range_20p > 0.18
                flag_spread = avg_spread_20p > 0.04
                flag_wick = wick_fail_cnt >= 5
                flag_heavy = heavy_sell_cnt >= 3
                s_flags = int(flag_range) + int(flag_spread) + int(flag_wick) + int(flag_heavy)

                loose_reasons: List[str] = []
                if flag_range:
                    loose_reasons.append(f"biên {range_20p * 100:.0f}%")
                if flag_spread:
                    loose_reasons.append(f"nến TB {avg_spread_20p * 100:.1f}%")
                if flag_wick:
                    loose_reasons.append(f"{wick_fail_cnt} phiên cụt đầu")
                if flag_heavy:
                    loose_reasons.append(f"{heavy_sell_cnt} phiên bán lớn")

                if s_flags >= 3 or (range_20p > 0.22 and heavy_sell_cnt >= 2):
                    tightness_label = f"⚠️ Lỏng ({s_flags}/4)"
                    if not flag_heavy and heavy_sell_cnt >= 2:
                        loose_reasons.append(f"{heavy_sell_cnt} phiên bán lớn")
                    loose_detail = ", ".join(loose_reasons) if loose_reasons else "—"
                elif s_flags == 2:
                    tightness_label = f"➖ Trung bình ({s_flags}/4)"
                    loose_detail = ", ".join(loose_reasons) if loose_reasons else "—"
                else:
                    tightness_label = "✅ Chặt"
                    loose_detail = "—"

        gtgd_20p = round((avg_vol_20 * close_now * 1000.0) / 1e9, 2)
        results.append({
            "Mã CK": sym,
            "Ngày GD": pd.to_datetime(last_row["date"]).strftime("%Y-%m-%d"),
            "Giá Đóng Cửa": round(float(last_row["close"]), 2),
            "% Thay Đổi": round(pct_change, 2),
            "GTGD TB 20P (Tỷ)": gtgd_20p,
            "Vị Thế Đỉnh": peak_tag,
            "% Cách Đỉnh 52W": round(dist_high_52w, 2),
            "% Cách Đỉnh Quý (60P)": round(dist_high_60, 2),
            "% Cách Đỉnh Tháng (20P)": round(dist_high_20, 2),
            "MA100": round(ma100_val, 2),
            "MA200": round(ma200_val, 2),
            "Trên MA100 & MA200": "✅ Có" if is_above_ma100_200 else "❌ Không",
            "Loại Tín Hiệu": vsa_sig_name,
            "Tín Hiệu VSA (1-3P)": vsa_label,
            "Ngày Tín Hiệu": vsa_sig_date,
            "Khối Lượng GD (CP)": current_vol,
            "Vol Ratio (D1)": round(float(last_vsa_row["vol_ratio"]), 2),
            "Mansfield RS": round(current_rs, 2),
            "Xếp Hạng RS": rs_status,
            "Trạng Thái VCP": vcp_info["status"],
            "Biên Độ Co Hẹp": vcp_info["depths_str"],
            "VCP Chuẩn Sách": vcp_book_label,
            "Nền Phẳng (Flat Base)": flat_base_label,
            "Độ Chặt Nền": tightness_label,
            "Chi Tiết Lỏng": loose_detail,
            "MA200 Dốc Lên": ma200_slope_label,
            "Giá Pivot": vcp_info["pivot_price"],
            "Cách Pivot (%)": vcp_info["distance_to_pivot_pct"],
            "Vol Nhịp Cuối / MA50": vcp_info["final_vol_ratio"],
            "Tương Quan Mua/Bán": round(float(last_row["bid_ask_ratio"]), 2),
            "Phân Kỳ CVD": str(last_row["cvd_divergence"]),
            "NN Mua Ròng": round(float(last_row["foreign_net"]), 0),
            "Điểm Hội Tụ": round(min(100.0, score), 1),
            "_sig_priority": sig_priority,
            "_bars_ago": bars_ago,
        })

    if not results:
        return pd.DataFrame()

    res_df = pd.DataFrame(results)

    # Sắp xếp kết quả theo yêu cầu
    if sort_mode == "signal_and_vol":
        res_df = res_df.sort_values(
            by=["_sig_priority", "_bars_ago", "Khối Lượng GD (CP)", "Vol Ratio (D1)"],
            ascending=[True, True, False, False],
        )
    elif sort_mode in ("dist_52w_desc", "Theo % Cách Đỉnh 52W Giảm Dần (Gần đỉnh nhất)"):
        res_df = res_df.sort_values(
            by=["% Cách Đỉnh 52W", "Khối Lượng GD (CP)"],
            ascending=[False, False],
        )
    elif sort_mode in ("dist_60_desc", "Theo % Cách Đỉnh Quý Giảm Dần"):
        res_df = res_df.sort_values(
            by=["% Cách Đỉnh Quý (60P)", "Khối Lượng GD (CP)"],
            ascending=[False, False],
        )
    elif sort_mode in ("dist_20_desc", "Theo % Cách Đỉnh Tháng Giảm Dần"):
        res_df = res_df.sort_values(
            by=["% Cách Đỉnh Tháng (20P)", "Khối Lượng GD (CP)"],
            ascending=[False, False],
        )
    elif sort_mode == "volume_desc":
        res_df = res_df.sort_values(
            by=["Khối Lượng GD (CP)", "_sig_priority"],
            ascending=[False, True],
        )
    elif sort_mode == "vol_ratio_desc":
        res_df = res_df.sort_values(
            by=["Vol Ratio (D1)", "Khối Lượng GD (CP)"],
            ascending=[False, False],
        )
    else:
        res_df = res_df.sort_values(
            by=["Điểm Hội Tụ", "Khối Lượng GD (CP)"],
            ascending=[False, False],
        )

    res_df = res_df.drop(columns=["_sig_priority", "_bars_ago"]).reset_index(drop=True)
    res_df.index = res_df.index + 1
    res_df.index.name = "Hạng"
    return res_df.reset_index()


def run_weekly_foreign_and_demand_screener(
    data_dir: Path = DATA_DIR,
    window_mode: str = "5_sessions",
    filter_mode: str = "both",
    sort_by: str = "NN Mua Ròng Tuần (Tỷ VNĐ)",
    min_avg_volume: float = 50_000.0,
    min_foreign_net_billion: float = 0.0,
    min_demand_ratio: float = 1.0,
    as_of_date: Optional[Union[str, pd.Timestamp]] = None,
    max_scan_stocks: Optional[int] = None,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
    **kwargs,
) -> pd.DataFrame:
    """
    Bộ lọc chuyên biệt: Cổ phiếu Nước Ngoài Mua Ròng trong tuần & Cầu Chủ Động (Dư Mua - Dư Bán)
    sắp xếp từ trên xuống dưới.

    Tham số:
    - window_mode:
        + '5_sessions': 5 phiên giao dịch gần nhất (1 tuần chuẩn)
        + 'current_week': Các phiên trong tuần lịch hiện tại (Thứ 2 -> Thứ 6)
        + '10_sessions': 10 phiên giao dịch gần nhất (2 tuần)
    - filter_mode:
        + 'both': Kết hợp Nước Ngoài Mua Ròng > 0 VÀ Cầu Chủ Động Ròng > 0
        + 'foreign_only': Nước Ngoài Mua Ròng trong tuần (> 0)
        + 'demand_only': Cầu Chủ Động Ròng trong tuần (> 0 & Tỷ lệ Cầu/Cung >= min_demand_ratio)
        + 'all': Hiển thị toàn bộ mã đạt chuẩn thanh khoản, sắp xếp từ trên xuống dưới
    - sort_by: Cột ưu tiên sắp xếp giảm dần (từ trên xuống dưới).
    - as_of_date: Ngày khai thác dữ liệu lịch sử (nếu truyền vào sẽ cắt dữ liệu đến hết ngày này).
    """
    symbols_map = scan_available_symbols(data_dir)
    if not symbols_map:
        return pd.DataFrame()

    excluded = {c.upper() for c in BENCHMARK_CANDIDATES} | {"VNINDEX", "VN30", "HNXINDEX", "UPCOMINDEX"}
    stock_items = [
        (sym, path)
        for sym, path in symbols_map.items()
        if sym not in excluded and len(sym) == 3 and sym.isalpha()
    ]
    if not stock_items:
        stock_items = [(sym, path) for sym, path in symbols_map.items() if sym not in excluded]

    benchmark_df = load_benchmark_data(data_dir=data_dir) if as_of_date is not None else None
    cutoff_ts, load_bars, _ = _resolve_as_of_window(benchmark_df, as_of_date=as_of_date, base_bars=30)

    results = []
    total = len(stock_items)

    for idx, (sym, path) in enumerate(stock_items, start=1):
        if progress_callback is not None and (idx % 40 == 0 or idx == total or idx == 1):
            progress_callback(idx, total, sym)

        df_fast = load_stock_data(path, data_dir=data_dir, max_bars=load_bars, include_orderflow=False)
        df_fast = _slice_df_as_of(df_fast, cutoff_ts=cutoff_ts, base_bars=30)
        if df_fast is None or len(df_fast) < 10:
            continue

        avg_vol_20 = float(df_fast["volume"].iloc[-20:].mean())
        if avg_vol_20 < min_avg_volume:
            continue

        df = load_stock_data(path, data_dir=data_dir, max_bars=load_bars, include_orderflow=True)
        df = _slice_df_as_of(df, cutoff_ts=cutoff_ts, base_bars=30)
        if df is None or len(df) < 10:
            continue

        df_vsa = analyze_vsa(df)
        df_of = analyze_orderflow(df_vsa, divergence_window=10)

        # Kiểm tra tín hiệu VSA trong 3 phiên gần nhất
        recent_3 = df_of.iloc[-3:]
        sig_rows = recent_3[recent_3["vsa_signal"] != ""]
        if not sig_rows.empty:
            last_sig = str(sig_rows.iloc[-1]["vsa_signal"])
            b_ago = int(len(df_of) - 1 - df_of.index.get_loc(sig_rows.index[-1]))
            vsa_label = f"{last_sig} ({'Hôm nay' if b_ago == 0 else f'T-{b_ago}'})"
            sig_prio = SIGNAL_PRIORITY_MAP.get(last_sig, 90)
        else:
            vsa_label = "—"
            sig_prio = 99
            b_ago = 99

        # Xác định lát cắt dữ liệu tuần theo window_mode
        if window_mode == "current_week":
            last_dt = pd.to_datetime(df_of["date"].iloc[-1])
            week_start = last_dt - pd.Timedelta(days=last_dt.weekday())
            w_slice = df_of[df_of["date"] >= week_start]
            if w_slice.empty:
                w_slice = df_of.iloc[-5:]
        elif window_mode == "10_sessions":
            w_slice = df_of.iloc[-10:]
        else:
            w_slice = df_of.iloc[-5:]

        n_sessions = len(w_slice)
        if n_sessions == 0:
            continue

        # 1. Tính toán chỉ số Nước Ngoài Mua Ròng trong tuần
        fn_buy_vol_w = float(w_slice["foreign_buy"].sum())
        fn_sell_vol_w = float(w_slice["foreign_sell"].sum())
        fn_net_vol_w = float(w_slice["foreign_net"].sum())

        if "foreign_net_val" in w_slice.columns:
            fn_net_val_bn = float(w_slice["foreign_net_val"].sum()) / 1e9
        else:
            avg_p_vnd = float(w_slice["close"].mean()) * (1000.0 if float(w_slice["close"].iloc[-1]) < 1000 else 1.0)
            fn_net_val_bn = (fn_net_vol_w * avg_p_vnd) / 1e9

        fn_buy_days = int((w_slice["foreign_net"] > 0).sum())
        total_vol_w = float(w_slice["volume"].sum())
        fn_net_pct_vol = (fn_net_vol_w / total_vol_w * 100.0) if total_vol_w > 0 else 0.0

        # 2. Tính toán chỉ số Cầu Chủ Động (Active Demand / Cung Cầu) trong tuần
        bid_vol_w = float(w_slice["bid_vol"].sum())
        ask_vol_w = float(w_slice["ask_vol"].sum())
        active_demand_net_vol = float(w_slice["volume_delta"].sum())

        last_close = float(w_slice["close"].iloc[-1])
        price_unit_vnd = last_close * 1000.0 if last_close < 1000 else last_close
        active_demand_val_bn = (active_demand_net_vol * price_unit_vnd) / 1e9

        if ask_vol_w > 0:
            demand_supply_ratio_w = bid_vol_w / ask_vol_w
        else:
            demand_supply_ratio_w = float(w_slice["bid_ask_ratio"].mean())

        demand_win_days = int((w_slice["volume_delta"] > 0).sum())

        # Áp dụng bộ lọc theo chế độ filter_mode
        if filter_mode == "both":
            if fn_net_vol_w <= 0 or fn_net_val_bn < min_foreign_net_billion:
                continue
            if active_demand_net_vol <= 0 or demand_supply_ratio_w < min_demand_ratio:
                continue
        elif filter_mode == "foreign_only":
            if fn_net_vol_w <= 0 or fn_net_val_bn < min_foreign_net_billion:
                continue
        elif filter_mode == "foreign_sell_only":
            if fn_net_vol_w >= 0:
                continue
        elif filter_mode == "demand_only":
            if active_demand_net_vol <= 0 or demand_supply_ratio_w < min_demand_ratio:
                continue

        # Biến động giá trong tuần (%)
        first_open_or_prev = (
            float(df_of["close"].iloc[-(n_sessions + 1)])
            if len(df_of) > n_sessions
            else float(w_slice["open"].iloc[0])
        )
        weekly_return_pct = ((last_close - first_open_or_prev) / max(first_open_or_prev, 1e-6)) * 100.0

        # Đánh giá trạng thái dòng tiền kết hợp
        if fn_net_vol_w > 0 and active_demand_net_vol > 0 and demand_supply_ratio_w >= 1.15:
            flow_status = "🔥 NN Gom + Cầu Chủ Động Áp Đảo"
        elif fn_net_vol_w > 0 and active_demand_net_vol > 0:
            flow_status = "✅ Đồng Thuận NN Mua & Cầu Chủ Động"
        elif fn_net_vol_w > 0 and active_demand_net_vol <= 0:
            flow_status = "🌐 NN Mua Ròng (Nội Đang Bán)"
        elif fn_net_vol_w <= 0 and active_demand_net_vol > 0:
            flow_status = "⚡ Cầu Chủ Động Hấp Thụ NN Bán"
        else:
            flow_status = "⚠️ Áp Lực Cung Ngắn Hạn"

        # Điểm Sức Mạnh Dòng Tiền Tuần (0 - 100)
        flow_score = 40.0
        if fn_net_val_bn > 0:
            flow_score += min(30.0, np.log1p(fn_net_val_bn) * 8.5)
        if active_demand_net_vol > 0:
            flow_score += min(20.0, (demand_supply_ratio_w - 1.0) * 45.0)
        flow_score += (fn_buy_days / max(n_sessions, 1)) * 5.0
        flow_score += (demand_win_days / max(n_sessions, 1)) * 5.0

        gtgd_20p_w = round((float(df["volume"].iloc[-20:].mean()) * last_close * 1000.0) / 1e9, 2)
        vol_ratio_w = round(float(df_vsa["vol_ratio"].iloc[-1]), 2) if "vol_ratio" in df_vsa.columns else 1.0
        dist_52w_w = round(float(df_vsa["dist_high_52w_pct"].iloc[-1]), 2) if "dist_high_52w_pct" in df_vsa.columns else None
        cvd_div_w = str(df_of["cvd_divergence"].iloc[-1]) if "cvd_divergence" in df_of.columns else "—"

        results.append({
            "Mã CK": sym,
            "Ngày GD": pd.to_datetime(w_slice["date"].iloc[-1]).strftime("%Y-%m-%d"),
            "Giá Đóng Cửa": round(last_close, 2),
            "% Giá Tuần": round(weekly_return_pct, 2),
            "GTGD TB 20P (Tỷ)": gtgd_20p_w,
            "Vol Ratio (D1)": vol_ratio_w,
            "% Cách Đỉnh 52W": dist_52w_w,
            "Phân Kỳ CVD": cvd_div_w,
            "Tín Hiệu VSA (1-3P)": vsa_label,
            "Tổng KLGD Tuần (CP)": round(total_vol_w, 0),
            "NN Mua Ròng Tuần (Tỷ VNĐ)": round(fn_net_val_bn, 2),
            "NN Mua Ròng Tuần (CP)": round(fn_net_vol_w, 0),
            "Số Phiên NN Mua": f"{fn_buy_days}/{n_sessions}",
            "% NN Mua / KL Tuần": round(fn_net_pct_vol, 2),
            "Cầu Chủ Động Ròng Tuần (CP)": round(active_demand_net_vol, 0),
            "GT Cầu Chủ Động Ròng (Tỷ)": round(active_demand_val_bn, 2),
            "Tỷ Lệ Cầu/Cung Tuần": round(demand_supply_ratio_w, 2),
            "Số Phiên Cầu Thắng": f"{demand_win_days}/{n_sessions}",
            "Tổng Cầu Đặt Mua (CP)": round(bid_vol_w, 0),
            "Tổng Cung Đặt Bán (CP)": round(ask_vol_w, 0),
            "Trạng Thái Dòng Tiền": flow_status,
            "Điểm Dòng Tiền Tuần": round(min(100.0, max(0.0, flow_score)), 1),
            "_sig_prio": sig_prio,
            "_b_ago": b_ago,
        })

    if not results:
        return pd.DataFrame()

    res_df = pd.DataFrame(results)
    if sort_by == "Tín Hiệu & Khối Lượng Giảm Dần":
        res_df = res_df.sort_values(
            by=["_sig_prio", "_b_ago", "Tổng KLGD Tuần (CP)"],
            ascending=[True, True, False],
        )
    elif filter_mode == "foreign_sell_only" and sort_by in ("NN Mua Ròng Tuần (Tỷ VNĐ)", "NN Mua Ròng Tuần (CP)"):
        # Khi lọc Top NN Bán Ròng: xếp mã bị bán ròng mạnh nhất (âm lớn nhất) lên đầu
        res_df = res_df.sort_values(
            by=[sort_by, "Tổng KLGD Tuần (CP)"],
            ascending=[True, False],
        )
    else:
        sort_col = sort_by if sort_by in res_df.columns else "NN Mua Ròng Tuần (Tỷ VNĐ)"
        res_df = res_df.sort_values(
            by=[sort_col, "Tổng KLGD Tuần (CP)"],
            ascending=[False, False],
        )

    res_df = res_df.drop(columns=["_sig_prio", "_b_ago"]).reset_index(drop=True)
    res_df.index = res_df.index + 1
    res_df.index.name = "Hạng"
    return res_df.reset_index()


def run_early_reversal_screener(
    data_dir: Path = DATA_DIR,
    window: int = 30,
    min_lead_sessions: int = 1,
    require_holds_bottom: bool = True,
    min_avg_volume: float = 100_000.0,
    sort_by: str = "Tạo đáy trước & Khối lượng giảm dần",
    as_of_date: Optional[Union[str, pd.Timestamp]] = None,
    max_scan_stocks: Optional[int] = None,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
    **kwargs,
) -> pd.DataFrame:
    """
    Quét toàn bộ thư mục dữ liệu FireAnt (.csv, .xlsx và AmiBroker .dat) để tìm và xếp hạng
    các cổ phiếu Tạo Đáy Trước VN-Index (Early Reversal Leaders):
    - Tự động xác định ngày VN-Index tạo đáy thấp nhất trong `window` phiên gần nhất.
    - So sánh ngày tạo đáy của từng cổ phiếu với ngày tạo đáy của VN-Index.
    - Kiểm tra điều kiện giữ vững đáy (không thủng lại đáy sau khi VNI chạm đáy).
    - Tích hợp kèm Tín hiệu VSA (LPS, SOS, Test Cung, No Supply) và Khối lượng GD (CP).
    - Hỗ trợ `as_of_date` để tìm cổ phiếu tạo đáy trước tại bất kỳ thời điểm lịch sử nào.
    """
    benchmark_df = load_benchmark_data(data_dir=data_dir)
    if benchmark_df is None or benchmark_df.empty:
        return pd.DataFrame()

    base_bars = max(window + 25, 65)
    cutoff_ts, max_load, benchmark_df = _resolve_as_of_window(
        benchmark_df, as_of_date=as_of_date, base_bars=base_bars
    )
    if benchmark_df is None or benchmark_df.empty:
        return pd.DataFrame()

    idx_bottom_date = find_market_bottom(benchmark_df, window=window)

    symbols_map = scan_available_symbols(data_dir)
    if not symbols_map:
        return pd.DataFrame()

    excluded = {c.upper() for c in BENCHMARK_CANDIDATES} | {"VNINDEX", "VN30", "HNXINDEX", "UPCOMINDEX"}
    stock_items = [
        (sym, path)
        for sym, path in symbols_map.items()
        if sym not in excluded and len(sym) == 3 and sym.isalpha()
    ]
    if not stock_items:
        stock_items = [(sym, path) for sym, path in symbols_map.items() if sym not in excluded]

    if max_scan_stocks is not None and max_scan_stocks > 0:
        stock_items = stock_items[:max_scan_stocks]

    results = []
    total = len(stock_items)

    for idx, (sym, path) in enumerate(stock_items, start=1):
        if progress_callback is not None and (idx % 40 == 0 or idx == total or idx == 1):
            progress_callback(idx, total, sym)

        df = load_stock_data(path, data_dir=data_dir, max_bars=max_load, include_orderflow=False)
        df = _slice_df_as_of(df, cutoff_ts=cutoff_ts, base_bars=base_bars)
        if df is None or len(df) < max(window, 20):
            continue

        avg_vol_10 = float(df["volume"].iloc[-10:].mean())
        if avg_vol_10 < min_avg_volume:
            continue

        metrics = analyze_stock_lead_bottom(df, idx_bottom_date, window=window)

        if metrics["lead_sessions"] < min_lead_sessions:
            continue
        if require_holds_bottom and not metrics["holds_bottom"]:
            continue

        # Bổ sung thông tin Tín hiệu VSA 1-3 phiên gần nhất & Khối lượng giao dịch
        df_vsa = analyze_vsa(df)
        last_row = df_vsa.iloc[-1]
        current_vol = round(float(last_row["volume"]), 0)
        vol_ratio_d1 = round(float(last_row["vol_ratio"]), 2)

        recent_3 = df_vsa.iloc[-3:]
        sig_rows = recent_3[recent_3["vsa_signal"] != ""]
        if not sig_rows.empty:
            last_sig = str(sig_rows.iloc[-1]["vsa_signal"])
            b_ago = int(len(df_vsa) - 1 - df_vsa.index.get_loc(sig_rows.index[-1]))
            vsa_label = f"{last_sig} ({'Hôm nay' if b_ago == 0 else f'T-{b_ago}'})"
            sig_prio = SIGNAL_PRIORITY_MAP.get(last_sig, 90)
        else:
            vsa_label = "—"
            sig_prio = 99
            b_ago = 99

        gtgd_20p_er = round((float(df["volume"].iloc[-20:].mean()) * float(last_row["close"]) * 1000.0) / 1e9, 2)
        dist_52w_er = round(float(last_row["dist_high_52w_pct"]), 2) if "dist_high_52w_pct" in df_vsa.columns else None
        results.append({
            "Mã CP": sym,
            "Ngày GD": pd.to_datetime(last_row["date"]).strftime("%Y-%m-%d"),
            "Giá Đóng Cửa": round(float(last_row["close"]), 2),
            "GTGD TB 20P (Tỷ)": gtgd_20p_er,
            "% Cách Đỉnh 52W": dist_52w_er,
            "Ngày tạo đáy": metrics["stock_bottom_date"],
            "Ngày Đáy VNI": metrics["index_bottom_date"],
            "Tạo đáy trước (Phiên)": metrics["lead_sessions"],
            "% Bật tăng tại đáy VNI": metrics["resilience_pct"],
            "% Tăng Từ Đáy Đến Nay": metrics["gain_to_now_pct"],
            "Tín Hiệu VSA (1-3P)": vsa_label,
            "Khối Lượng GD (CP)": current_vol,
            "Vol Ratio (D1)": vol_ratio_d1,
            "Đánh giá Dòng tiền": metrics["signal_level"],
            "_sig_prio": sig_prio,
            "_b_ago": b_ago,
        })

    if not results:
        return pd.DataFrame()

    res_df = pd.DataFrame(results)
    if sort_by == "Tín Hiệu VSA & Khối Lượng Giảm Dần":
        res_df = res_df.sort_values(
            by=["_sig_prio", "_b_ago", "Khối Lượng GD (CP)", "Tạo đáy trước (Phiên)"],
            ascending=[True, True, False, False],
        )
    elif sort_by == "Khối Lượng GD Giảm Dần":
        res_df = res_df.sort_values(
            by=["Khối Lượng GD (CP)", "Tạo đáy trước (Phiên)"],
            ascending=[False, False],
        )
    elif sort_by == "% Tăng Từ Đáy Đến Nay Giảm Dần":
        res_df = res_df.sort_values(
            by=["% Tăng Từ Đáy Đến Nay", "Khối Lượng GD (CP)"],
            ascending=[False, False],
        )
    else:
        # Mặc định: Con nào tạo đáy trước nhiều phiên nhất xếp lên đầu;
        # nếu bằng phiên thì con nào tăng giá ngược dòng mạnh hơn và KLGD lớn hơn xếp trên
        res_df = res_df.sort_values(
            by=["Tạo đáy trước (Phiên)", "% Bật tăng tại đáy VNI", "Khối Lượng GD (CP)"],
            ascending=[False, False, False],
        )

    res_df = res_df.drop(columns=["_sig_prio", "_b_ago"]).reset_index(drop=True)
    res_df.index = res_df.index + 1
    res_df.index.name = "Hạng"
    return res_df.reset_index()


def run_ma100_ma200_screener(
    data_dir: Path = DATA_DIR,
    filter_condition: str = "both",
    require_rs_positive: bool = False,
    vsa_filter: str = "Tất cả",
    breakout_filter: str = "Tất cả",
    min_avg_volume: float = 100_000.0,
    sort_by: str = "Tín Hiệu VSA & Khối Lượng Giảm Dần",
    as_of_date: Optional[Union[str, pd.Timestamp]] = None,
    max_scan_stocks: Optional[int] = None,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
    **kwargs,
) -> pd.DataFrame:
    """
    Bộ lọc chuyên biệt tìm kiếm các cổ phiếu có Giá Đóng Cửa nằm trên đường MA100 và đường MA200:
    - filter_condition:
        + 'both': Giá đóng cửa > MA100 VÀ Giá đóng cửa > MA200 (Mặc định)
        + 'stage2_alignment': Cấu trúc Xu hướng Tăng chuẩn (Giá > MA50 > MA100 > MA200)
        + 'fresh_breakout': Vừa cắt lên trên MA100 hoặc MA200 trong 1-5 phiên gần nhất (hiện nằm trên cả 2 đường)
    - breakout_filter:
        + 'Tất cả'
        + '🔥 Vượt Đỉnh 52 Tuần (New 52W High)'
        + '🚀 Vượt Đỉnh Quý (New 60-Bar High)'
        + 'Tiệm Cận Đỉnh 52 Tuần (Cách đỉnh <= 10%)'
    - Kết hợp phân tích Tín hiệu VSA (LPS, SOS, Test Cung, No Supply), Mansfield RS và VCP.
    - Sắp xếp mặc định theo Tín Hiệu VSA & Khối Lượng Giảm Dần.
    - Hỗ trợ `as_of_date` để lọc tại bất kỳ ngày giao dịch nào trong quá khứ.
    """
    symbols_map = scan_available_symbols(data_dir)
    if not symbols_map:
        return pd.DataFrame()

    excluded = {c.upper() for c in BENCHMARK_CANDIDATES} | {"VNINDEX", "VN30", "HNXINDEX", "UPCOMINDEX"}
    stock_items = [
        (sym, path)
        for sym, path in symbols_map.items()
        if sym not in excluded and len(sym) == 3 and sym.isalpha()
    ]
    if not stock_items:
        stock_items = [(sym, path) for sym, path in symbols_map.items() if sym not in excluded]

    if max_scan_stocks is not None and max_scan_stocks > 0:
        stock_items = stock_items[:max_scan_stocks]

    benchmark_df = load_benchmark_data(data_dir=data_dir)
    cutoff_ts, load_bars, benchmark_df = _resolve_as_of_window(
        benchmark_df, as_of_date=as_of_date, base_bars=280
    )

    results = []
    total = len(stock_items)

    for idx, (sym, path) in enumerate(stock_items, start=1):
        if progress_callback is not None and (idx % 40 == 0 or idx == total or idx == 1):
            progress_callback(idx, total, sym)

        df = load_stock_data(path, data_dir=data_dir, max_bars=load_bars, include_orderflow=False)
        df = _slice_df_as_of(df, cutoff_ts=cutoff_ts, base_bars=280)
        if df is None or len(df) < 100:
            continue

        avg_vol_20 = float(df["volume"].iloc[-20:].mean())
        if avg_vol_20 < min_avg_volume:
            continue

        closes = df["close"].to_numpy(dtype=float)
        close_now = float(closes[-1])
        prev_close = float(closes[-2]) if len(closes) >= 2 else close_now

        ma20_val = float(np.mean(closes[-20:]))
        ma50_val = float(np.mean(closes[-50:]))
        ma100_val = float(np.mean(closes[-100:]))
        ma200_val = float(np.mean(closes[-200:])) if len(closes) >= 200 else float(np.mean(closes))

        # Điều kiện cốt lõi: Giá đóng cửa > MA100 VÀ Giá đóng cửa > MA200
        if not (close_now > ma100_val and close_now > ma200_val):
            continue

        if filter_condition == "stage2_alignment":
            if not (close_now > ma50_val > ma100_val > ma200_val):
                continue
        elif filter_condition == "fresh_breakout":
            # Trong 5 phiên trước đó có ít nhất 1 phiên đóng cửa nằm dưới MA100 hoặc MA200
            recent_6_closes = closes[-6:-1]
            was_below = np.any((recent_6_closes <= ma100_val) | (recent_6_closes <= ma200_val))
            if not was_below:
                continue

        # Tính VSA & Mansfield RS cho các cổ phiếu vượt qua điều kiện MA100 & MA200
        df_vsa = analyze_vsa(df)
        df_rs = calculate_mansfield_rs(df_vsa, benchmark_df=benchmark_df, data_dir=data_dir)
        current_rs = float(df_rs["mansfield_rs"].iloc[-1])

        if require_rs_positive and current_rs <= 0.0:
            continue

        last_vsa_row = df_rs.iloc[-1]
        dist_high_52w = float(last_vsa_row.get("dist_high_52w_pct", -99.0))
        dist_high_60 = float(last_vsa_row.get("dist_high_60_pct", -99.0))
        dist_high_20 = float(last_vsa_row.get("dist_high_20_pct", -99.0))
        is_bo_52w = bool(last_vsa_row.get("is_breakout_52w", False))
        is_bo_60 = bool(last_vsa_row.get("is_breakout_60", False))
        is_bo_20 = bool(last_vsa_row.get("is_breakout_20", False))

        if not _matches_breakout_filter(
            breakout_filter, dist_high_20, dist_high_60, dist_high_52w, is_bo_20, is_bo_60, is_bo_52w
        ):
            continue

        peak_tag = _get_peak_tag(
            dist_high_20, dist_high_60, dist_high_52w, is_bo_20, is_bo_60, is_bo_52w
        )

        current_vol = round(float(last_vsa_row["volume"]), 0)
        vol_ratio_d1 = round(float(last_vsa_row["vol_ratio"]), 2)
        pct_change = ((close_now - prev_close) / max(prev_close, 1e-6)) * 100.0

        dist_ma100_pct = ((close_now - ma100_val) / max(ma100_val, 1e-6)) * 100.0
        dist_ma200_pct = ((close_now - ma200_val) / max(ma200_val, 1e-6)) * 100.0

        # Kiểm tra tín hiệu VSA trong 3 phiên gần nhất
        recent_3 = df_rs.iloc[-3:]
        sig_rows = recent_3[recent_3["vsa_signal"] != ""]
        if not sig_rows.empty:
            last_sig = str(sig_rows.iloc[-1]["vsa_signal"])
            b_ago = int(len(df_rs) - 1 - df_rs.index.get_loc(sig_rows.index[-1]))
            vsa_label = f"{last_sig} ({'Hôm nay' if b_ago == 0 else f'T-{b_ago}'})"
            sig_prio = SIGNAL_PRIORITY_MAP.get(last_sig, 90)
        else:
            last_sig = ""
            vsa_label = "—"
            sig_prio = 99
            b_ago = 99

        if vsa_filter == "Chỉ mã có Tín hiệu Mua VSA (1-3P)":
            if last_sig not in TARGET_VSA_SIGNALS:
                continue
        elif vsa_filter not in ("Tất cả", "", None):
            if last_sig != vsa_filter:
                continue

        if close_now > ma50_val > ma100_val > ma200_val:
            trend_structure = "🔥 Uptrend Chuẩn (Giá > MA50 > MA100 > MA200)"
        elif ma100_val > ma200_val:
            trend_structure = "🟢 Giá > MA100 > MA200"
        else:
            trend_structure = "🔵 Vượt MA100 & MA200 (MA100 đang hướng lên)"

        gtgd_20p_ma = round((float(df["volume"].iloc[-20:].mean()) * close_now * 1000.0) / 1e9, 2)
        results.append({
            "Mã CK": sym,
            "Ngày GD": pd.to_datetime(last_vsa_row["date"]).strftime("%Y-%m-%d"),
            "Giá Đóng Cửa": round(close_now, 2),
            "% Thay Đổi": round(pct_change, 2),
            "GTGD TB 20P (Tỷ)": gtgd_20p_ma,
            "MA20": round(ma20_val, 2),
            "MA50": round(ma50_val, 2),
            "MA100": round(ma100_val, 2),
            "MA200": round(ma200_val, 2),
            "% Trên MA100": round(dist_ma100_pct, 2),
            "% Trên MA200": round(dist_ma200_pct, 2),
            "Vị Thế Đỉnh": peak_tag,
            "% Cách Đỉnh 52W": round(dist_high_52w, 2),
            "% Cách Đỉnh Quý (60P)": round(dist_high_60, 2),
            "% Cách Đỉnh Tháng (20P)": round(dist_high_20, 2),
            "Cấu Trúc Xu Hướng MA": trend_structure,
            "Tín Hiệu VSA (1-3P)": vsa_label,
            "Khối Lượng GD (CP)": current_vol,
            "Vol Ratio (D1)": vol_ratio_d1,
            "Mansfield RS": round(current_rs, 2),
            "_sig_prio": sig_prio,
            "_b_ago": b_ago,
        })

    if not results:
        return pd.DataFrame()

    res_df = pd.DataFrame(results)
    if sort_by == "Tín Hiệu VSA & Khối Lượng Giảm Dần":
        res_df = res_df.sort_values(
            by=["_sig_prio", "_b_ago", "Khối Lượng GD (CP)", "% Trên MA200"],
            ascending=[True, True, False, False],
        )
    elif sort_by == "Khối Lượng GD Giảm Dần":
        res_df = res_df.sort_values(
            by=["Khối Lượng GD (CP)", "_sig_prio"],
            ascending=[False, True],
        )
    elif sort_by == "% Trên MA200 Giảm Dần":
        res_df = res_df.sort_values(
            by=["% Trên MA200", "Khối Lượng GD (CP)"],
            ascending=[False, False],
        )
    elif sort_by == "% Cách Đỉnh 52W Giảm Dần":
        res_df = res_df.sort_values(
            by=["% Cách Đỉnh 52W", "Khối Lượng GD (CP)"],
            ascending=[False, False],
        )
    elif sort_by == "% Cách Đỉnh Quý Giảm Dần":
        res_df = res_df.sort_values(
            by=["% Cách Đỉnh Quý (60P)", "Khối Lượng GD (CP)"],
            ascending=[False, False],
        )
    elif sort_by == "% Cách Đỉnh Tháng Giảm Dần":
        res_df = res_df.sort_values(
            by=["% Cách Đỉnh Tháng (20P)", "Khối Lượng GD (CP)"],
            ascending=[False, False],
        )
    elif sort_by == "Mansfield RS Giảm Dần":
        res_df = res_df.sort_values(
            by=["Mansfield RS", "Khối Lượng GD (CP)"],
            ascending=[False, False],
        )
    else:
        res_df = res_df.sort_values(
            by=["_sig_prio", "Khối Lượng GD (CP)"],
            ascending=[True, False],
        )

    res_df = res_df.drop(columns=["_sig_prio", "_b_ago"]).reset_index(drop=True)
    res_df.index = res_df.index + 1
    res_df.index.name = "Hạng"
    return res_df.reset_index()



