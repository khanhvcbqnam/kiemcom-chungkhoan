from typing import Any, Dict

import numpy as np
import pandas as pd

from config import CVD_DIVERGENCE_WINDOW


def analyze_orderflow(
    df: pd.DataFrame,
    divergence_window: int = CVD_DIVERGENCE_WINDOW,
) -> pd.DataFrame:
    """
    Phân tích Orderflow & Cumulative Volume Delta (CVD):
    - Tính Volume Delta: ΔV = Dư Mua (bid_vol) - Dư Bán (ask_vol).
      Nếu phiên nào thiếu dữ liệu Dư Mua / Dư Bán (bằng 0), tự động nội suy từ
      áp lực đóng cửa nội phiên: ΔV_est = Volume * (2 * close_pos - 1).
    - Tính lũy kế CVD (Cumulative Volume Delta).
    - Tính tỷ lệ Tương quan Dư Mua / Dư Bán (bid_ask_ratio).
    - Phát hiện hiện tượng Phân kỳ Cung - Cầu (Giá đi ngang/giảm nhưng CVD tạo đáy sau cao hơn).
    """
    if df is None or df.empty:
        return pd.DataFrame()

    out = df.copy()

    has_bid_ask = (
        "bid_vol" in out.columns
        and "ask_vol" in out.columns
        and ((out["bid_vol"] > 0) | (out["ask_vol"] > 0))
    )

    spread = (out["high"] - out["low"]).replace(0, np.nan)
    close_pos = ((out["close"] - out["low"]) / spread).fillna(0.5)
    estimated_delta = out["volume"] * (2.0 * close_pos - 1.0)

    if isinstance(has_bid_ask, pd.Series):
        raw_delta = out["bid_vol"] - out["ask_vol"]
        out["volume_delta"] = np.where(has_bid_ask, raw_delta, estimated_delta)
        out["bid_ask_ratio"] = np.where(
            out["ask_vol"] > 0,
            out["bid_vol"] / out["ask_vol"],
            np.where(out["bid_vol"] > 0, 2.0, 1.0 + (close_pos - 0.5)),
        )
    else:
        out["volume_delta"] = estimated_delta
        out["bid_ask_ratio"] = 1.0 + (close_pos - 0.5)

    # Lũy kế CVD (Cumulative Volume Delta)
    out["cvd"] = out["volume_delta"].cumsum()
    out["cvd_ma20"] = out["cvd"].rolling(window=20, min_periods=5).mean()

    # --------------------------------------------------------------------------
    # PHÁT HIỆN PHÂN KỲ CUNG - CẦU (PRICE vs CVD DIVERGENCE)
    # --------------------------------------------------------------------------
    n = len(out)
    div_labels = np.full(n, "Đồng thuận", dtype=object)
    div_bullish = np.zeros(n, dtype=bool)
    div_bearish = np.zeros(n, dtype=bool)

    if n >= divergence_window:
        half_w = max(5, divergence_window // 2)
        prices = out["close"].to_numpy(dtype=float)
        lows = out["low"].to_numpy(dtype=float)
        highs = out["high"].to_numpy(dtype=float)
        cvds = out["cvd"].to_numpy(dtype=float)

        for i in range(divergence_window, n):
            # Chia cửa sổ [i - divergence_window : i + 1] thành nửa trước và nửa sau
            p1_low = np.min(lows[i - divergence_window : i - half_w + 1])
            p2_low = np.min(lows[i - half_w + 1 : i + 1])

            c1_low = np.min(cvds[i - divergence_window : i - half_w + 1])
            c2_low = np.min(cvds[i - half_w + 1 : i + 1])

            # Chiều hướng giá và CVD trong N phiên gần nhất
            price_chg_pct = (prices[i] - prices[i - half_w]) / max(prices[i - half_w], 1e-6) * 100.0
            cvd_chg = cvds[i] - cvds[i - half_w]

            # 1. Phân kỳ Dương (Bullish Absorption):
            #    Giá đi ngang hoặc giảm (p2_low <= p1_low * 1.015 hoặc price_chg_pct <= 1.0%)
            #    nhưng CVD tạo đáy sau cao hơn đáy trước (c2_low > c1_low) và CVD đang dốc lên
            #    VÀ nến hiện tại phải có lực đỡ (Close Pos >= 50% hoặc Lower Wick >= 50%)
            bar_open = float(out["open"].iloc[i]) if "open" in out.columns else prices[i]
            bar_spread = max(highs[i] - lows[i], 1e-6)
            bar_cpos = (prices[i] - lows[i]) / bar_spread
            bar_lwick = (min(prices[i], bar_open) - lows[i]) / bar_spread
            if (
                ((p2_low <= p1_low * 1.015) or (price_chg_pct <= 1.0))
                and (c2_low > c1_low)
                and (cvd_chg > 0)
                and (bar_cpos >= 0.50 or bar_lwick >= 0.50)
            ):
                div_bullish[i] = True
                div_labels[i] = "Phân kỳ Dương (Hấp thụ Cầu)"

            # 2. Phân kỳ Âm (Bearish Distribution):
            #    Giá vượt đỉnh/tăng nhưng CVD tạo đỉnh sau thấp hơn và dốc xuống
            p1_high = np.max(highs[i - divergence_window : i - half_w + 1])
            p2_high = np.max(highs[i - half_w + 1 : i + 1])
            c1_high = np.max(cvds[i - divergence_window : i - half_w + 1])
            c2_high = np.max(cvds[i - half_w + 1 : i + 1])

            if (
                not div_bullish[i]
                and (p2_high >= p1_high * 0.995)
                and (c2_high < c1_high)
                and (cvd_chg < 0)
            ):
                div_bearish[i] = True
                div_labels[i] = "Phân kỳ Âm (Áp lực Cung)"

    out["cvd_bullish_div"] = div_bullish
    out["cvd_bearish_div"] = div_bearish
    out["cvd_divergence"] = div_labels

    return out


def get_latest_orderflow_summary(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Trích xuất nhanh các chỉ số Orderflow & Khối ngoại ở phiên giao dịch gần nhất
    để hiển thị lên bảng đồng hồ Metric trên Dashboard.
    """
    if df is None or df.empty:
        return {
            "bid_vol": 0.0,
            "ask_vol": 0.0,
            "volume_delta": 0.0,
            "bid_ask_ratio": 1.0,
            "cvd": 0.0,
            "cvd_divergence": "N/A",
            "foreign_net": 0.0,
            "foreign_net_cum": 0.0,
        }

    last = df.iloc[-1]
    # Kiểm tra trong 3 phiên gần nhất có xuất hiện Phân kỳ Dương hay không
    recent_divs = df["cvd_divergence"].iloc[-3:].tolist() if "cvd_divergence" in df.columns else []
    active_div = str(last.get("cvd_divergence", "Đồng thuận"))
    if active_div == "Đồng thuận":
        for d in reversed(recent_divs):
            if "Phân kỳ" in str(d):
                active_div = f"{d} (3 phiên)"
                break

    return {
        "bid_vol": float(last.get("bid_vol", 0.0)),
        "ask_vol": float(last.get("ask_vol", 0.0)),
        "volume_delta": float(last.get("volume_delta", 0.0)),
        "bid_ask_ratio": float(last.get("bid_ask_ratio", 1.0)),
        "cvd": float(last.get("cvd", 0.0)),
        "cvd_divergence": active_div,
        "foreign_net": float(last.get("foreign_net", 0.0)),
        "foreign_net_cum": float(last.get("foreign_net_cum", 0.0)),
    }

