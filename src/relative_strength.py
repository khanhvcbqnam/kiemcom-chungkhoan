from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

from config import (
    BENCHMARK_CANDIDATES,
    DATA_DIR,
    DEFAULT_BENCHMARK,
    RS_SLOPE_LOOKBACK,
    RS_SMA_PERIOD,
)
from src.data_loader import load_stock_data, scan_available_symbols


def load_benchmark_data(
    data_dir: Path = DATA_DIR,
    preferred_symbol: str = DEFAULT_BENCHMARK,
    benchmark_symbol: Optional[str] = None,
) -> Optional[pd.DataFrame]:
    """
    Tìm và đọc file đại diện cho thị trường chung (mặc định tìm VNINDEX.csv / VNINDEX.dat
    hoặc các mã chỉ số chung trong DATA_DIR).
    """
    target_sym = (benchmark_symbol or preferred_symbol or DEFAULT_BENCHMARK).upper()
    candidates = [target_sym] + [
        c.upper() for c in BENCHMARK_CANDIDATES if c.upper() != target_sym
    ]

    # 1. Thử load trực tiếp theo tên các chỉ số ưu tiên
    for sym in candidates:
        df = load_stock_data(sym, data_dir=data_dir)
        if df is not None and not df.empty:
            return df

    # 2. Quét danh sách mã trong DATA_DIR để tìm mã có chứa chữ INDEX hoặc VN30
    available = scan_available_symbols(data_dir)
    for sym, path in available.items():
        if "INDEX" in sym or sym in ("VN30", "HNX30"):
            df = load_stock_data(path, data_dir=data_dir)
            if df is not None and not df.empty:
                return df

    return None


def calculate_mansfield_rs(
    stock_df: pd.DataFrame,
    benchmark_df: Optional[pd.DataFrame] = None,
    sma_period: int = RS_SMA_PERIOD,
    slope_lookback: int = RS_SLOPE_LOOKBACK,
    data_dir: Path = DATA_DIR,
) -> pd.DataFrame:
    """
    Tính Sức mạnh Tương đối Mansfield (Mansfield Relative Strength):
    - RS_raw = Price_Stock / Price_Benchmark
    - Mansfield_RS = ((RS_raw / SMA(RS_raw, 50)) - 1) * 100
    - Phân loại trạng thái cổ phiếu:
      + Leader   (Mansfield RS > 0 và dốc lên, hoặc duy trì sức mạnh vượt trội > 0)
      + Improver (Mansfield RS <= 0 nhưng đang dốc lên cải thiện sức mạnh)
      + Laggard  (Mansfield RS <= 0 và dốc xuống yếu hơn thị trường)
    """
    if stock_df is None or stock_df.empty:
        return pd.DataFrame()

    out = stock_df.copy()

    if benchmark_df is None or benchmark_df.empty:
        benchmark_df = load_benchmark_data(data_dir=data_dir)

    if benchmark_df is not None and not benchmark_df.empty:
        bm = benchmark_df[["date", "close"]].copy()
        bm = bm.rename(columns={"close": "benchmark_close"})
        bm["date"] = pd.to_datetime(bm["date"])
        bm = bm.sort_values("date").drop_duplicates(subset=["date"], keep="last")

        out["date"] = pd.to_datetime(out["date"])
        out = pd.merge_asof(
            out.sort_values("date"),
            bm,
            on="date",
            direction="backward",
        )
        out["benchmark_close"] = out["benchmark_close"].ffill().bfill()
    else:
        # Fallback an toàn nếu không tìm thấy file chỉ số: dùng SMA50 của chính cổ phiếu làm chuẩn
        out["benchmark_close"] = out["close"].rolling(window=sma_period, min_periods=10).mean()

    # 1. Tính RS = Price_Stock / Price_Benchmark
    out["rs_raw"] = np.where(
        out["benchmark_close"] > 1e-9,
        out["close"] / out["benchmark_close"],
        np.nan,
    )

    # 2. Tính Mansfield RS = ((RS / SMA(RS, sma_period)) - 1) * 100
    min_p = max(5, sma_period // 3)
    out["rs_sma"] = out["rs_raw"].rolling(window=sma_period, min_periods=min_p).mean()
    out["mansfield_rs"] = np.where(
        out["rs_sma"] > 1e-9,
        ((out["rs_raw"] / out["rs_sma"]) - 1.0) * 100.0,
        0.0,
    )

    # 3. Tính độ dốc (Slope) của Mansfield RS
    out["rs_slope"] = out["mansfield_rs"].diff(periods=slope_lookback).fillna(0.0)

    # 4. Phân loại trạng thái RS: Leader, Improver, Laggard
    rs_val = out["mansfield_rs"]
    rs_slp = out["rs_slope"]

    conditions = [
        (rs_val > 0) & (rs_slp >= 0),
        (rs_val > 0) & (rs_slp < 0),
        (rs_val <= 0) & (rs_slp > 0),
    ]
    choices = [
        "Leader",
        "Leader (Hạ nhiệt)",
        "Improver",
    ]
    out["rs_status"] = np.select(conditions, choices, default="Laggard")

    # Nhóm phân loại gọn (Leader / Improver / Laggard)
    out["rs_category"] = np.where(
        rs_val > 0,
        "Leader",
        np.where(rs_slp > 0, "Improver", "Laggard"),
    )

    return out


# ==============================================================================
# PHÂN TÍCH CỔ PHIẾU TẠO ĐÁY TRƯỚC THỊ TRƯỜNG CHUNG (EARLY REVERSAL / LEAD BOTTOM)
# ==============================================================================
def find_market_bottom(index_df: pd.DataFrame, window: int = 30) -> pd.Timestamp:
    """
    Xác định ngày tạo đáy thấp nhất gần đây của VN-Index trong khung thời gian quan sát (window phiên).
    """
    sub_df = index_df.tail(window).copy()
    min_idx = sub_df["low"].idxmin()
    return pd.to_datetime(sub_df.loc[min_idx, "date"])


def analyze_stock_lead_bottom(
    stock_df: pd.DataFrame,
    index_bottom_date: pd.Timestamp,
    window: int = 30,
) -> Dict[str, Any]:
    """
    So sánh ngày tạo đáy của cổ phiếu so với ngày tạo đáy của VN-Index (đã nâng cấp chống nhiễu):
    1. Đồng bộ theo danh sách ngày giao dịch thực tế.
    2. Chỉ xét vùng tạo đáy quanh nhịp chỉnh của thị trường (tối đa 15 phiên trước đáy VNI đến hiện tại)
       để tránh lỗi lấy nhầm phiên đầu tiên của cửa sổ ở các cổ phiếu đang Uptrend dài hạn.
    3. Kiểm tra điều kiện giữ đáy (Post-Bottom Integrity): Sau ngày VN-Index tạo đáy, cổ phiếu
       không được thủng lại đáy cũ; nếu thủng đáy sau ngày VNI tạo đáy sẽ bị hạ xuống 'Yếu (Dò đáy sau)'.
    4. Tính cả '% Bật tăng tại đáy VNI' và '% Tăng từ đáy CP đến nay'.
    """
    sub = stock_df.tail(window).copy().reset_index(drop=True)
    sub["date"] = pd.to_datetime(sub["date"])
    target_dt = pd.to_datetime(index_bottom_date)

    if sub.empty:
        return {
            "stock_bottom_date": "N/A",
            "index_bottom_date": target_dt.strftime("%Y-%m-%d"),
            "lead_sessions": 0,
            "resilience_pct": 0.0,
            "gain_to_now_pct": 0.0,
            "holds_bottom": False,
            "signal_level": "Không đủ dữ liệu",
        }

    # Tìm vị trí phiên tương ứng với ngày VN-Index tạo đáy (hoặc phiên gần nhất trước đó nếu cổ phiếu nghỉ GD)
    le_mask = sub["date"] <= target_dt
    if le_mask.any():
        idx_pos = int(sub[le_mask].index[-1])
    else:
        idx_pos = 0

    # Để tránh lấy nhầm phiên đầu tiên của cửa sổ ở các cổ phiếu đang Uptrend từ trước,
    # ưu tiên tìm đáy cục bộ (local trough: low[i] <= low[i-1] và low[i] <= low[i+1])
    # trong khoảng từ max(1, idx_pos - 12) đến cuối cửa sổ
    search_start = max(1, idx_pos - 12)
    search_slice = sub.loc[search_start:]

    lows_all = sub["low"].to_numpy(dtype=float)
    local_troughs = [
        i
        for i in range(search_start, len(sub))
        if (i == 0 or lows_all[i] <= lows_all[i - 1])
        and (i == len(sub) - 1 or lows_all[i] <= lows_all[i + 1])
    ]
    if local_troughs:
        stock_min_idx = min(local_troughs, key=lambda i: lows_all[i])
    else:
        stock_min_idx = int(search_slice["low"].idxmin())

    stock_bottom_date = pd.to_datetime(sub.loc[stock_min_idx, "date"])
    stock_bottom_low = float(sub.loc[stock_min_idx, "low"])

    # Số phiên tạo đáy trước VN-Index (Dương = tạo đáy trước VNI, Âm = tạo đáy sau VNI)
    lead_sessions = int(idx_pos - stock_min_idx)

    # Mức giá đóng cửa của cổ phiếu ngay tại ngày VN-Index chạm đáy & ngày hiện tại
    price_at_index_bottom = float(sub.loc[idx_pos, "close"])
    current_close = float(sub["close"].iloc[-1])

    if stock_bottom_low > 0:
        resilience_pct = round(((price_at_index_bottom - stock_bottom_low) / stock_bottom_low) * 100.0, 2)
        gain_to_now_pct = round(((current_close - stock_bottom_low) / stock_bottom_low) * 100.0, 2)
    else:
        resilience_pct = 0.0
        gain_to_now_pct = 0.0

    # Kiểm tra sau ngày VNI chạm đáy, cổ phiếu có giữ vững trên đáy và không bị suy yếu gãy nền hay không
    post_vni_slice = sub.loc[idx_pos:]
    min_after_vni = float(post_vni_slice["low"].min()) if not post_vni_slice.empty else stock_bottom_low
    holds_bottom = bool(
        (lead_sessions >= 0)
        and (min_after_vni >= stock_bottom_low * 0.995)
        and (current_close >= price_at_index_bottom * 0.97)
    )

    # Phân loại sức mạnh dòng tiền chuẩn O'Neil / Wyckoff
    if lead_sessions >= 3 and holds_bottom and resilience_pct >= 2.0:
        signal_level = "🔥 Siêu Cổ Phiếu (Tạo đáy trước >= 3P)"
    elif lead_sessions >= 1 and holds_bottom:
        signal_level = "💪 Khỏe hơn thị trường (Tạo đáy trước)"
    elif lead_sessions == 0 and current_close >= stock_bottom_low * 1.02:
        signal_level = "✅ Đồng pha VN-Index (Đã bật lên)"
    elif lead_sessions > 0 and not holds_bottom:
        signal_level = "⚠️ Tạo đáy sớm nhưng Suy yếu sau đó"
    else:
        signal_level = "🔻 Yếu (Dò đáy sau VN-Index)"

    return {
        "stock_bottom_date": stock_bottom_date.strftime("%Y-%m-%d"),
        "index_bottom_date": pd.to_datetime(sub.loc[idx_pos, "date"]).strftime("%Y-%m-%d"),
        "lead_sessions": lead_sessions,
        "resilience_pct": resilience_pct,
        "gain_to_now_pct": gain_to_now_pct,
        "holds_bottom": holds_bottom,
        "signal_level": signal_level,
    }

