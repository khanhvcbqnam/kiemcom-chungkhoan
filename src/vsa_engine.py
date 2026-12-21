from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd

from config import (
    CLOSE_HIGH,
    CLOSE_LOW,
    CLOSE_SOS,
    CLOSE_STOPPING,
    SPREAD_NARROW,
    SPREAD_WIDE,
    VOL_DRYUP,
    VOL_HIGH,
    VOL_ULTRA,
    VCP_CONTRACTION_TOLERANCE,
    VCP_FINAL_VOL_RATIO,
    VCP_LOOKBACK,
    VCP_MIN_CONTRACTIONS,
    VCP_SWING_WINDOW,
    VCP_VOL_MA_PERIOD,
    VSA_LOOKBACK,
    VSA_SIGNAL_CONFIG,
)


def _calc_volume_linear_slope(vols: np.ndarray) -> float:
    """
    Tính hệ số góc hồi quy tuyến tính chuẩn hóa (Normalized Linear Trend Slope)
    của chuỗi khối lượng theo thời gian:
      slope = Cov(t, V) / (Var(t) * Mean(V))
    Giá trị âm (< 0) xác nhận khối lượng đang có xu hướng dốc xuống (cạn cung dần).
    """
    n = len(vols)
    if n < 2:
        return 0.0
    v = np.asarray(vols, dtype=float)
    mean_v = float(np.mean(v))
    if mean_v <= 1e-9:
        return 0.0
    t = np.arange(n, dtype=float)
    t_centered = t - (n - 1) / 2.0
    denom = float(np.sum(t_centered ** 2))
    if denom <= 1e-12:
        return 0.0
    slope_raw = float(np.sum(t_centered * (v - mean_v)) / denom)
    return slope_raw / mean_v


def analyze_vsa(df: pd.DataFrame, lookback: int = VSA_LOOKBACK) -> pd.DataFrame:
    """
    Tính toán các chỉ số nền tảng VSA (Volume Spread Analysis) và gắn nhãn tín hiệu nến:
    - spread = high - low
    - spread_ma = rolling_mean(spread, 20)
    - spread_ratio = spread / spread_ma
    - close_pos = (close - low) / spread
    - vol_ma20 = rolling_mean(volume, 20)
    - vol_ma50 = rolling_mean(volume, 50)
    - vol_ratio = volume / vol_ma20
    - rolling_high_60 = rolling_max(high, 60)
    - vol_slope_5 = Độ dốc tuyến tính chuẩn hóa của Volume 5 phiên gần nhất
    - vsa_signal, vsa_short, vsa_color, vsa_type
    """
    if df is None or df.empty:
        return pd.DataFrame()

    out = df.copy()

    # 1. Tính Spread & Spread Ratio
    out["spread"] = (out["high"] - out["low"]).clip(lower=0.0)
    out["spread_ma"] = out["spread"].rolling(window=lookback, min_periods=5).mean()
    out["spread_ratio"] = np.where(
        out["spread_ma"] > 1e-9,
        out["spread"] / out["spread_ma"],
        1.0,
    )

    # 2. Tính vị trí đóng cửa (Close Position: 0.0 -> đóng ở đáy, 1.0 -> đóng ở đỉnh)
    out["close_pos"] = np.where(
        out["spread"] > 1e-9,
        (out["close"] - out["low"]) / out["spread"],
        0.5,
    )

    # 3. Tính Volume Ratio, MA Khối lượng & Độ dốc tuyến tính Khối lượng 5 phiên (Volume Linear Slope)
    out["vol_ma20"] = out["volume"].rolling(window=lookback, min_periods=5).mean()
    out["vol_ma50"] = out["volume"].rolling(window=VCP_VOL_MA_PERIOD, min_periods=10).mean()
    out["vol_ratio"] = np.where(
        out["vol_ma20"] > 1e-9,
        out["volume"] / out["vol_ma20"],
        1.0,
    )

    # Tính nhanh bằng vector công thức OLS Slope 5 phiên: weights = [-2, -1, 0, 1, 2] / 10
    v_s = out["volume"].astype(float)
    cov_5 = (-2.0 * v_s.shift(4) - 1.0 * v_s.shift(3) + 1.0 * v_s.shift(1) + 2.0 * v_s) / 10.0
    mean_v5 = v_s.rolling(window=5, min_periods=2).mean()
    out["vol_slope_5"] = np.where(mean_v5 > 1e-9, cov_5 / mean_v5, 0.0)

    # Các biến phụ trợ xác định bối cảnh giá & vị trí (Location Context)
    prev_close = out["close"].shift(1)
    prev_low = out["low"].shift(1)
    prev_vol = out["volume"].shift(1)
    prev_vol_2 = out["volume"].shift(2)
    recent_high_10 = out["high"].shift(1).rolling(window=10, min_periods=3).max()
    recent_low_10 = out["low"].shift(1).rolling(window=10, min_periods=3).min()
    rolling_high_60 = out["high"].rolling(window=60, min_periods=10).max()
    out["rolling_high_60"] = rolling_high_60

    # 4. Tính toán Đỉnh/Đáy Tháng (20P), Quý (60P), 52 Tuần (250P) & Range Position 52W
    high_20 = out["high"].rolling(window=20, min_periods=5).max()
    high_60 = rolling_high_60
    high_250 = out["high"].rolling(window=250, min_periods=30).max()
    low_250 = out["low"].rolling(window=250, min_periods=30).min()

    out["high_20"] = high_20
    out["high_60"] = high_60
    out["high_250"] = high_250
    out["low_250"] = low_250

    safe_h20 = np.maximum(high_20.to_numpy(dtype=float), 1e-4)
    safe_h60 = np.maximum(high_60.to_numpy(dtype=float), 1e-4)
    safe_h250 = np.maximum(high_250.to_numpy(dtype=float), 1e-4)
    safe_l250 = np.maximum(low_250.to_numpy(dtype=float), 1e-4)
    c_arr = out["close"].to_numpy(dtype=float)

    out["dist_high_20_pct"] = ((c_arr - safe_h20) / safe_h20) * 100.0
    out["dist_high_60_pct"] = ((c_arr - safe_h60) / safe_h60) * 100.0
    out["dist_high_52w_pct"] = ((c_arr - safe_h250) / safe_h250) * 100.0
    out["dist_low_52w_pct"] = ((c_arr - safe_l250) / safe_l250) * 100.0
    out["range_pos_52w"] = np.clip(
        ((c_arr - safe_l250) / np.maximum(safe_h250 - safe_l250, 1e-6)) * 100.0,
        0.0,
        100.0,
    )

    # Gắn cờ logic Vượt Đỉnh
    out["is_breakout_20"] = (c_arr >= safe_h20) | (out["dist_high_20_pct"] >= -1.0)
    out["is_breakout_60"] = (c_arr >= safe_h60)
    out["is_breakout_52w"] = (c_arr >= safe_h250) & (c_arr >= safe_h60)

    ma20_price = out["close"].rolling(window=20, min_periods=5).mean()
    out["ma20"] = ma20_price
    out["ma50"] = out["close"].rolling(window=50, min_periods=15).mean()
    out["ma100"] = out["close"].rolling(window=100, min_periods=30).mean()
    out["ma200"] = out["close"].rolling(window=200, min_periods=60).mean()
    out["ma200_slope"] = out["ma200"] - out["ma200"].shift(5)
    out["above_ma100"] = out["close"] > out["ma100"]
    out["above_ma200"] = out["close"] > out["ma200"]
    out["above_ma100_and_200"] = out["above_ma100"] & out["above_ma200"]

    # Gắn cờ 52W Breakdown Veto
    has_low_250 = low_250.notna().to_numpy(dtype=bool)
    has_ma200 = out["ma200"].notna().to_numpy(dtype=bool) & out["ma200_slope"].notna().to_numpy(dtype=bool)
    below_low_250 = has_low_250 & (c_arr < safe_l250)
    near_low_downtrend = (
        has_low_250
        & has_ma200
        & (out["dist_low_52w_pct"].fillna(99.0).to_numpy(dtype=float) < 3.0)
        & (c_arr < out["ma200"].fillna(np.inf).to_numpy(dtype=float))
        & (out["ma200_slope"].fillna(0.0).to_numpy(dtype=float) < 0.0)
    )
    out["is_breakdown_52w"] = (below_low_250 | near_low_downtrend) & (out["vol_ratio"].fillna(0.0).to_numpy(dtype=float) >= 1.1)

    # --------------------------------------------------------------------------
    # ĐIỀU KIỆN GẮN NHÃN NẾN VSA (TOM WILLIAMS & WYCKOFF CONTEXT)
    # --------------------------------------------------------------------------
    # a) No Supply (NS): Nến giảm nhẹ hoặc chỉnh (close < open hoặc close < prev_close),
    #    biên độ hẹp (<= SPREAD_NARROW), Vol cạn kiệt (< VOL_DRYUP), đóng cửa >= 0.35 (tránh đóng sát đáy), Vol < prev_vol
    cond_no_supply = (
        ((out["close"] < out["open"]) | (out["close"] < prev_close))
        & (out["spread_ratio"] <= SPREAD_NARROW)
        & (out["vol_ratio"] < VOL_DRYUP)
        & (out["close_pos"] >= 0.35)
        & (out["close_pos"] <= 0.65)
        & (out["volume"] < prev_vol)
    )
    cond_low_close_weak_demand = (
        ((out["close"] < out["open"]) | (out["close"] < prev_close))
        & (out["spread_ratio"] <= SPREAD_NARROW)
        & (out["vol_ratio"] < VOL_DRYUP)
        & (out["close_pos"] <= 0.30)
        & (out["volume"] < prev_vol)
        & (out["volume_delta"] < 0 if "volume_delta" in out.columns else True)
    )

    # b) Test Cung (Test for Supply): Nến hẹp (hoặc vừa), Vol cạn kiệt (< 0.75),
    #    Vol thấp hơn phiên trước (hoặc thấp nhất 3 phiên), nhúng xuống và rút chân đóng cửa >= 0.45
    cond_test_supply = (
        (out["spread_ratio"] <= 1.05)
        & (out["vol_ratio"] < VOL_DRYUP)
        & (out["volume"] < prev_vol)
        & (
            ((out["low"] <= prev_low) & (out["close_pos"] >= 0.45))
            | ((out["close"] >= ma20_price * 0.97) & (out["close_pos"] > 0.65) & (out["volume"] < prev_vol_2) & (out["low"] <= out["open"]))
        )
    )

    # c) No Demand (ND - Tăng thiếu cầu theo chuẩn Tom Williams):
    #    1. Là nến tăng hoặc giằng co giữ giá: close >= open và close >= close[t-1]
    #    2. Biên độ nến nén hẹp: spread_ratio < 0.85 (hoặc <= SPREAD_NARROW)
    #    3. Khối lượng cạn kiệt rõ rệt: vol_ratio < VOL_DRYUP (0.75) và volume < volume[t-1]
    #    4. Không thỏa mãn các điều kiện nến Test Cung
    cond_no_demand = (
        (out["close"] >= out["open"])
        & (out["close"] >= prev_close)
        & (out["spread_ratio"] < 0.85)
        & (out["vol_ratio"] < VOL_DRYUP)
        & (out["volume"] < prev_vol)
        & (~cond_test_supply)
    )

    # d) Stopping Volume (SV): Nến giảm mạnh (đóng cửa thấp hơn phiên trước), Vol cực đại (> 1.8), rút chân > 0.4
    cond_stopping_vol = (
        (out["close"] < prev_close)
        & (out["vol_ratio"] > VOL_ULTRA)
        & (out["close_pos"] > CLOSE_STOPPING)
        & (out["spread_ratio"] >= 0.9)
    )

    # e) Upthrust / Climax (UT): Vượt đỉnh ngắn hạn trong phiên nhưng đóng cửa sát đáy (< 0.35), Vol lớn
    cond_upthrust = (
        (out["high"] >= recent_high_10)
        & (out["close_pos"] < CLOSE_LOW)
        & (out["vol_ratio"] >= VOL_HIGH)
    )

    # f) Sign of Strength (SOS / Breakout): Nến tăng thân dài (> 1.3), đóng cửa sát đỉnh (> 0.75), Vol bùng nổ
    cond_sos = (
        (out["close"] > out["open"])
        & (out["close"] > prev_close)
        & (out["spread_ratio"] > SPREAD_WIDE)
        & (out["close_pos"] >= CLOSE_SOS)
        & (out["vol_ratio"] >= VOL_HIGH)
    )

    # g) Effort vs Result (EVR) phân loại theo Bối cảnh Vị trí (Location Context):
    #    Khi vol_ratio >= VOL_HIGH (1.5) nhưng spread_ratio <= SPREAD_NARROW (0.8):
    #    - Trường hợp 1 (Vùng đỉnh / Kháng cự): close >= rolling_high_60 * 0.95 hoặc close > ma50 * 1.15
    #      -> "EVR - Phân phối ngầm (Dumping)" (EVR-D)
    #    - Trường hợp 2 (Vùng nền / Chân cản / Sau nhịp rũ):
    #      -> "EVR - Hấp thụ cung (Absorption)" (EVR-A)
    cond_evr_base = (
        (out["vol_ratio"] >= VOL_HIGH)
        & (out["spread_ratio"] <= SPREAD_NARROW)
    )
    is_top_evr_context = (
        (out["close"] >= rolling_high_60 * 0.95)
        | (out["ma50"].notna() & (out["close"] > out["ma50"] * 1.15))
    )
    cond_evr_dumping = cond_evr_base & is_top_evr_context
    cond_evr_absorption = cond_evr_base & (~is_top_evr_context)

    # h) Spring (Rũ bỏ đáy): Thủng đáy 10 phiên trước nhưng rút chân đóng cửa trở lại trên đáy cũ, Close Pos >= 0.50
    cond_spring = (
        (out["low"] < recent_low_10)
        & (out["close"] >= recent_low_10)
        & (out["close_pos"] >= 0.50)
    )

    # i) Buying Climax (BC - Mua cao trào): Tăng dốc (>= 12%/5P), Vol cực đại (>= 2.2x), xuất hiện râu trên (>= 25%) hoặc tụt khỏi đỉnh (Close Pos <= 0.80)
    c_shift_5 = out["close"].shift(5)
    pct_gain_5 = (out["close"] - c_shift_5) / np.maximum(c_shift_5, 1e-4)
    candle_rng = np.maximum(out["high"] - out["low"], 1e-4)
    upper_wick = (out["high"] - np.maximum(out["close"], out["open"])) / candle_rng
    cond_bc = (
        (pct_gain_5 >= 0.12)
        & (out["vol_ratio"] >= 2.2)
        & (out["spread_ratio"] >= 1.0)
        & ((upper_wick >= 0.25) | (out["close_pos"] <= 0.80))
    )

    # Ưu tiên gán nhãn theo mức độ quan trọng của hành động giá
    signals = np.full(len(out), "", dtype=object)
    signals = np.where(cond_no_demand, "No Demand (Tăng thiếu cầu)", signals)
    signals = np.where(cond_low_close_weak_demand, "No Demand / Giằng co thiếu cầu", signals)
    signals = np.where(cond_no_supply, "No Supply", signals)
    signals = np.where(cond_test_supply, "Test Cung", signals)
    signals = np.where(cond_evr_absorption, "EVR - Hấp thụ cung (Absorption)", signals)
    signals = np.where(cond_evr_dumping, "EVR - Phân phối ngầm (Dumping)", signals)
    signals = np.where(cond_stopping_vol, "Stopping Volume", signals)
    signals = np.where(cond_upthrust, "Upthrust / Climax", signals)
    signals = np.where(cond_bc, "Buying Climax (Mua cao trào)", signals)
    signals = np.where(cond_spring, "Spring (Rũ bỏ đáy)", signals)
    signals = np.where(cond_sos, "SOS / Breakout", signals)

    out["vsa_signal"] = signals

    # Quét nâng cấp các điểm No Supply / Test Cung sau phiên SOS (trong 1-8 phiên) thành "LPS (Sau SOS)"
    # kết hợp điều kiện Khối lượng dốc xuống (Volume Slope / Linear Trend < 0)
    n_bars = len(out)
    if n_bars >= 5:
        closes_arr = out["close"].to_numpy(dtype=float)
        opens_arr = out["open"].to_numpy(dtype=float)
        highs_arr = out["high"].to_numpy(dtype=float)
        lows_arr = out["low"].to_numpy(dtype=float)
        vols_arr = out["volume"].to_numpy(dtype=float)
        vol_ratios_arr = out["vol_ratio"].to_numpy(dtype=float)
        spread_ratios_arr = out["spread_ratio"].to_numpy(dtype=float)
        close_pos_arr = out["close_pos"].to_numpy(dtype=float)
        ma20_arr = out["ma20"].fillna(0.0).to_numpy(dtype=float)
        upper_wick_arr = upper_wick.to_numpy(dtype=float)
        vol_delta_arr = (
            out["volume_delta"].fillna(0.0).to_numpy(dtype=float)
            if "volume_delta" in out.columns
            else None
        )

        # Quét nhận diện "Test Spring (Kiểm định)" trong 1-3 phiên sau cây nến Spring
        for t in range(1, n_bars):
            if signals[t] in ("Spring (Rũ bỏ đáy)", "SOS / Breakout", "Buying Climax (Mua cao trào)"):
                continue
            spring_idx = None
            for k in range(t - 1, max(-1, t - 4), -1):
                if signals[k] == "Spring (Rũ bỏ đáy)":
                    spring_idx = k
                    break
            if spring_idx is not None:
                is_near_spring = (lows_arr[t] <= closes_arr[spring_idx] * 1.03) and (lows_arr[t] >= lows_arr[spring_idx] * 0.985)
                if is_near_spring and (spread_ratios_arr[t] <= 0.85) and (vol_ratios_arr[t] <= 0.70):
                    signals[t] = "Test Spring (Kiểm định)"

        pct_gain_arr = np.zeros(n_bars, dtype=float)
        pct_gain_arr[1:] = (closes_arr[1:] - closes_arr[:-1]) / np.maximum(closes_arr[:-1], 1e-6)

        is_sos_candidate = (signals == "SOS / Breakout") | (
            (closes_arr > opens_arr)
            & (close_pos_arr >= 0.70)
            & (vol_ratios_arr >= 1.25)
            & ((spread_ratios_arr >= 1.10) | (pct_gain_arr >= 0.025))
        )

        for t in range(2, n_bars):
            # Phiên t phải là nến kiểm định cạn cung (No Supply / Test Cung hoặc nến hẹp cạn Vol rút chân,
            # không nâng cấp nếu là nến tăng rướn thiếu cầu ở đỉnh xa)
            is_test_bar = (signals[t] in ("No Supply", "Test Cung")) or (
                spread_ratios_arr[t] <= 0.90
                and vol_ratios_arr[t] < 0.75
                and (close_pos_arr[t] >= 0.40 or vols_arr[t] < vols_arr[t - 1])
                and (closes_arr[t] <= closes_arr[t - 1] * 1.015 or lows_arr[t] <= lows_arr[t - 1])
            )
            if not is_test_bar or signals[t] == "SOS / Breakout":
                continue

            # Tìm phiên SOS gần nhất trong khoảng [t - 8, t - 1] (1 đến 8 phiên trước đó)
            sos_idx = None
            for k in range(t - 1, max(-1, t - 9), -1):
                if is_sos_candidate[k]:
                    sos_idx = k
                    break

            if sos_idx is None:
                continue

            sos_low_eff = min(lows_arr[sos_idx], closes_arr[sos_idx - 1]) if sos_idx > 0 else lows_arr[sos_idx]
            sos_range = closes_arr[sos_idx] - sos_low_eff
            if sos_range <= 0:
                continue

            pb_lows = lows_arr[sos_idx + 1 : t + 1]
            pb_closes = closes_arr[sos_idx + 1 : t + 1]
            pb_opens = opens_arr[sos_idx + 1 : t + 1]
            pb_vols = vols_arr[sos_idx + 1 : t + 1]
            pb_vol_ratios = vol_ratios_arr[sos_idx + 1 : t + 1]
            pb_close_pos = close_pos_arr[sos_idx + 1 : t + 1]

            # 1. Giữ hỗ trợ thân nến SOS:
            # - Cho phép râu nến (low) nhúng xuống kiểm định đáy cây SOS (Test Cung rút chân >= sos_low_eff * 0.99)
            # - Giá đóng cửa của toàn bộ nhịp chỉnh giữ trên mốc 25% thân SOS và phiên LPS đóng cửa >= 35% thân SOS
            support_close_min = sos_low_eff + 0.25 * sos_range
            support_close_lps = sos_low_eff + 0.35 * sos_range
            if (
                np.min(pb_lows) < sos_low_eff * 0.99
                or np.min(pb_closes) < support_close_min
                or closes_arr[t] < support_close_lps
            ):
                continue

            # 2. Không có nến phân phối khối lượng lớn trong nhịp chỉnh
            red_mask = pb_closes < pb_opens
            if np.any(red_mask & (pb_vol_ratios > 1.40) & (pb_close_pos < 0.30)):
                continue

            # 3. Điều kiện Khối lượng dốc xuống (Volume Slope / Linear Trend < 0) & Cạn cung:
            # - Hệ số góc tuyến tính của khối lượng tính từ phiên SOS đến phiên LPS phải dốc xuống (< -0.04)
            # - Hoặc hệ số góc nội tại của các phiên trong nhịp Pullback dốc xuống (<= 0.02) kèm 3 phiên cuối < 0.85x MA20
            seq_vol_slope = _calc_volume_linear_slope(vols_arr[sos_idx : t + 1])
            pb_vol_slope = _calc_volume_linear_slope(pb_vols) if len(pb_vols) >= 2 else seq_vol_slope
            vol_trend_down_ok = (seq_vol_slope < -0.04) and (pb_vol_slope <= 0.02 or vols_arr[t] < np.mean(pb_vols))

            tail_vr = pb_vol_ratios[-min(3, len(pb_vol_ratios)) :]
            # Siết chặt chất lượng nến LPS (Sau SOS):
            # - close_pos >= 0.50 và upper_wick_pct < 0.40
            # - Không gắn cho nến đóng sát đáy hoặc râu trên >= 50% kèm volume_delta < 0
            # - Giá đóng cửa bắt buộc giữ trục MA20 (close >= ma20)
            candle_quality_ok = (close_pos_arr[t] >= 0.50) and (upper_wick_arr[t] < 0.40)
            if vol_delta_arr is not None and upper_wick_arr[t] >= 0.50 and vol_delta_arr[t] < 0:
                candle_quality_ok = False
            holds_ma20_or_upper_sos = (
                (ma20_arr[t] > 0 and closes_arr[t] >= ma20_arr[t])
                or (ma20_arr[t] <= 0 and closes_arr[t] >= sos_low_eff + 0.50 * sos_range)
            )
            if (
                candle_quality_ok
                and holds_ma20_or_upper_sos
                and vol_trend_down_ok
                and float(np.mean(tail_vr)) < 0.85
                and vol_ratios_arr[t] < 0.78
            ):
                signals[t] = "LPS (Sau SOS)"

        out["vsa_signal"] = signals

    # Quét nhận diện Vùng Hấp Thụ Nền Giá Đa Phiên (Multi-Bar Absorption Cluster)
    if len(out) >= 3:
        signals_arr = out["vsa_signal"].to_numpy(dtype=object)
        for t in range(2, len(out)):
            if signals_arr[t] in ("", "No Demand (Tăng thiếu cầu)"):
                cluster_info = detect_multi_bar_absorption_cluster(out, target_idx=t)
                if cluster_info.get("is_abs_cluster", False):
                    signals_arr[t] = "ABS-CLUSTER (Hấp thụ nền đa phiên)"
        out["vsa_signal"] = signals_arr

    base_signals = out["vsa_signal"].tolist()
    # Intraday Guard: Nếu vol_ratio < 0.25 (dữ liệu giữa phiên sáng), gắn hậu tố [Chờ chốt phiên]
    # cho các nhãn cần xác nhận cạn cung (LPS, No Supply, Test Cung)
    intraday_pending_targets = ("LPS (Sau SOS)", "No Supply", "Test Cung")
    vr_series = out["vol_ratio"].fillna(1.0).to_numpy(dtype=float)
    final_signals = []
    for idx_s, sig_s in enumerate(base_signals):
        if sig_s in intraday_pending_targets and vr_series[idx_s] < 0.25:
            final_signals.append(f"{sig_s} [Chờ chốt phiên]")
        else:
            final_signals.append(sig_s)
    out["vsa_signal"] = final_signals

    out["vsa_short"] = [
        VSA_SIGNAL_CONFIG[s]["short"] if s in VSA_SIGNAL_CONFIG else ""
        for s in base_signals
    ]
    out["vsa_color"] = [
        VSA_SIGNAL_CONFIG[s]["color"] if s in VSA_SIGNAL_CONFIG else "#9E9E9E"
        for s in base_signals
    ]
    out["vsa_type"] = [
        VSA_SIGNAL_CONFIG[s]["type"] if s in VSA_SIGNAL_CONFIG else "none"
        for s in base_signals
    ]

    return out


def detect_multi_bar_absorption_cluster(
    df: pd.DataFrame,
    target_idx: int = -1,
) -> Dict[str, Any]:
    """
    Thuật toán phát hiện Vùng Hấp Thụ Nền Giá Đa Phiên (Multi-Bar Absorption Cluster) sau Bán Tháo:
    - Tìm phiên bán tháo mạnh gần nhất (Panic Bar T_0: pct_change <= -2.0% và vol_ratio >= 1.2x)
      trong 5 phiên gần đây.
    - Xác định cửa sổ hấp thụ từ T_0 + 1 đến phiên hiện tại (tối đa 4 phiên).
    - Kiểm tra Cấu trúc giữ nền: min(low của các phiên hồi) >= low(T_0) * 0.995.
    - Tính Lũy kế Cầu Chủ Động ròng (cum_cvd_delta) và absorption_ratio.
    - Nếu phiên hiện tại tăng điểm đóng cửa cao (pct_change > 0, close_pos >= 0.60)
      nhưng vol_ratio < 0.85x MA20 -> Trả về is_abs_cluster = True.
    """
    empty_res: Dict[str, Any] = {
        "is_abs_cluster": False,
        "panic_idx": -1,
        "panic_date": "",
        "post_panic_bars_count": 0,
        "cum_cvd_delta": 0.0,
        "panic_volume_delta": 0.0,
        "absorption_ratio": 0.0,
        "holds_base": False,
    }
    if df is None or len(df) < 3:
        return empty_res

    n_bars = len(df)
    actual_idx = n_bars + target_idx if target_idx < 0 else target_idx
    if actual_idx < 2 or actual_idx >= n_bars:
        return empty_res

    closes = df["close"].to_numpy(dtype=float)
    opens = df["open"].to_numpy(dtype=float)
    highs = df["high"].to_numpy(dtype=float)
    lows = df["low"].to_numpy(dtype=float)
    vols = df["volume"].to_numpy(dtype=float)

    if "vol_ratio" in df.columns:
        vol_ratios = df["vol_ratio"].fillna(1.0).to_numpy(dtype=float)
    else:
        ma20_vol = pd.Series(vols).rolling(20, min_periods=1).mean().to_numpy(dtype=float)
        vol_ratios = vols / np.maximum(ma20_vol, 1e-4)

    if "close_pos" in df.columns:
        c_pos_arr = df["close_pos"].fillna(0.5).to_numpy(dtype=float)
        c_pos_arr = np.where(c_pos_arr > 1.0, c_pos_arr / 100.0, c_pos_arr)
    else:
        spreads = np.maximum(highs - lows, 1e-4)
        c_pos_arr = np.clip((closes - lows) / spreads, 0.0, 1.0)

    if "volume_delta" in df.columns:
        vol_deltas = df["volume_delta"].fillna(0.0).to_numpy(dtype=float)
    else:
        vol_deltas = vols * (2.0 * c_pos_arr - 1.0)

    # Kiểm tra phiên hiện tại: tăng điểm, đóng cửa cao và thanh khoản < 0.85x MA20
    prev_c = closes[actual_idx - 1]
    curr_pct = ((closes[actual_idx] - prev_c) / max(prev_c, 1e-4)) * 100.0
    curr_cpos = float(c_pos_arr[actual_idx])
    curr_vratio = float(vol_ratios[actual_idx])

    if not (curr_pct > 0.0 and closes[actual_idx] >= opens[actual_idx] and curr_cpos >= 0.60 and curr_vratio < 0.85):
        return empty_res

    # Tìm Panic Bar T_0 gần nhất trong 5 phiên trước phiên hiện tại
    # Đảm bảo cửa sổ hồi từ T_0 + 1 đến actual_idx tối đa 4 phiên (actual_idx - 4 <= t0 <= actual_idx - 1)
    search_start = max(1, actual_idx - 4)
    panic_idx = -1
    for k in range(actual_idx - 1, search_start - 1, -1):
        k_prev_c = closes[k - 1]
        k_pct = ((closes[k] - k_prev_c) / max(k_prev_c, 1e-4)) * 100.0
        k_vratio = float(vol_ratios[k])
        if k_pct <= -2.0 and k_vratio >= 1.2:
            panic_idx = k
            break

    if panic_idx == -1:
        return empty_res

    post_slice = slice(panic_idx + 1, actual_idx + 1)
    post_count = actual_idx - panic_idx
    if post_count < 1 or post_count > 4:
        return empty_res

    # Cấu trúc giữ nền: min(low của các phiên hồi) >= low(T_0) * 0.995
    min_post_low = float(np.min(lows[post_slice]))
    panic_low = float(lows[panic_idx])
    holds_base = bool(min_post_low >= panic_low * 0.995)

    cum_cvd_delta = float(np.sum(vol_deltas[post_slice]))
    panic_volume_delta = float(vol_deltas[panic_idx])
    absorption_ratio = abs(cum_cvd_delta) / max(abs(panic_volume_delta), 1e-4)

    is_abs_cluster = bool(holds_base and cum_cvd_delta > 0.0)
    panic_date = ""
    if "date" in df.columns:
        try:
            panic_date = pd.to_datetime(df["date"].iloc[panic_idx]).strftime("%Y-%m-%d")
        except Exception:
            panic_date = str(df["date"].iloc[panic_idx])

    return {
        "is_abs_cluster": is_abs_cluster,
        "panic_idx": int(panic_idx),
        "panic_date": panic_date,
        "post_panic_bars_count": int(post_count),
        "cum_cvd_delta": round(cum_cvd_delta, 0),
        "panic_volume_delta": round(panic_volume_delta, 0),
        "absorption_ratio": round(absorption_ratio, 2),
        "holds_base": holds_base,
    }


def evaluate_supply_exhaustion_3check(
    df: pd.DataFrame,
    lookback: int = 15,
) -> Dict[str, Any]:
    """
    Bộ Quy Tắc 3-Check Cạn Cung & Phiếu Phủ Quyết (Veto Rule):
    1. vol_decay_ok: Khối lượng qua các nhịp ép xuống giảm dần và nhịp gần nhất <= 0.70x MA20 (hoặc vol_slope_5 < -0.05).
    2. support_hold_ok: Giá đóng cửa giữ trên đáy Selling Climax (P_base) và đáy nhịp ép sau >= đáy nhịp ép trước.
    3. has_absorption_trace: Có ít nhất 1 dấu vết hấp thụ (SV / ABS-CLUSTER / SPRING) trong `lookback` phiên trước đó.
    4. veto_triggered: Xuất hiện bất kỳ 1 phiên nào sau P_base thỏa mãn pct_change <= -2.5% VÀ close_pos <= 0.25 VÀ vol_ratio > 1.0.
    """
    empty_res: Dict[str, Any] = {
        "vol_decay_ok": False,
        "support_hold_ok": False,
        "has_absorption_trace": False,
        "veto_triggered": False,
        "p_base_low": 0.0,
        "p_base_date": "",
        "veto_dates": [],
    }
    if df is None or len(df) < 5:
        return empty_res

    work_df = df if ("vol_ratio" in df.columns and "close_pos" in df.columns) else analyze_vsa(df)
    sub = work_df.tail(lookback).reset_index(drop=True)
    n = len(sub)
    if n < 3:
        return empty_res

    closes = sub["close"].to_numpy(dtype=float)
    lows = sub["low"].to_numpy(dtype=float)
    v_ratios = sub["vol_ratio"].fillna(1.0).to_numpy(dtype=float)
    c_pos = sub["close_pos"].fillna(0.5).to_numpy(dtype=float)
    c_pos = np.where(c_pos > 1.0, c_pos / 100.0, c_pos)

    pct_changes = np.zeros(n, dtype=float)
    pct_changes[1:] = ((closes[1:] - closes[:-1]) / np.maximum(closes[:-1], 1e-4)) * 100.0

    # Tìm P_base (đáy Selling Climax gần nhất: ưu tiên SV, fallback phiên giảm mạnh Vol lớn hoặc đáy thấp nhất)
    p_base_idx = 0
    sv_indices = [
        i for i in range(n - 1)
        if str(sub.loc[i, "vsa_short"]).upper() == "SV"
        or "STOPPING VOLUME" in str(sub.loc[i, "vsa_signal"]).upper()
    ]
    if sv_indices:
        p_base_idx = sv_indices[-1]
    else:
        panic_indices = [
            i for i in range(1, n - 1)
            if pct_changes[i] <= -2.0 and v_ratios[i] >= 1.2
        ]
        if panic_indices:
            p_base_idx = panic_indices[0]
        else:
            p_base_idx = int(np.argmin(lows[:-1])) if n > 1 else 0

    p_base_low = float(lows[p_base_idx])
    p_base_date = ""
    if "date" in sub.columns:
        try:
            p_base_date = pd.to_datetime(sub.loc[p_base_idx, "date"]).strftime("%Y-%m-%d")
        except Exception:
            p_base_date = str(sub.loc[p_base_idx, "date"])

    # 1. vol_decay_ok
    latest_v_slope5 = float(sub["vol_slope_5"].iloc[-1]) if "vol_slope_5" in sub.columns and pd.notna(sub["vol_slope_5"].iloc[-1]) else 0.0
    vol_decay_ok = bool((v_ratios[-1] <= 0.70) or (latest_v_slope5 < -0.05))

    # 2. support_hold_ok
    holds_p_base = bool(closes[-1] >= p_base_low)
    if n >= 8:
        half = n // 2
        prev_trough = float(np.min(lows[:half]))
        curr_trough = float(np.min(lows[half:]))
        higher_trough = curr_trough >= (prev_trough * 0.995)
    else:
        higher_trough = True
    support_hold_ok = bool(holds_p_base and higher_trough)

    # 3. has_absorption_trace
    has_absorption_trace = False
    for i in range(n):
        sc = str(sub.loc[i, "vsa_short"] or "").upper()
        sn = str(sub.loc[i, "vsa_signal"] or "").upper()
        if sc in ("SV", "ABS-CLUSTER", "SPRING") or any(k in sn for k in ("STOPPING VOLUME", "ABS-CLUSTER", "SPRING")):
            has_absorption_trace = True
            break

    # 4. veto_triggered: bất kỳ phiên nào sau P_base có pct_change <= -2.5% VÀ close_pos <= 0.25 VÀ vol_ratio > 1.0
    veto_dates: List[str] = []
    start_veto = min(p_base_idx + 1, n - 1) if p_base_idx < n - 1 else 0
    for i in range(start_veto, n):
        if pct_changes[i] <= -2.5 and c_pos[i] <= 0.25 and v_ratios[i] > 1.0:
            d_str = ""
            if "date" in sub.columns:
                try:
                    d_str = pd.to_datetime(sub.loc[i, "date"]).strftime("%Y-%m-%d")
                except Exception:
                    d_str = str(sub.loc[i, "date"])
            veto_dates.append(d_str or f"bar_{i}")

    veto_triggered = bool(len(veto_dates) > 0)

    return {
        "vol_decay_ok": vol_decay_ok,
        "support_hold_ok": support_hold_ok,
        "has_absorption_trace": has_absorption_trace,
        "veto_triggered": veto_triggered,
        "p_base_low": round(p_base_low, 2),
        "p_base_date": p_base_date,
        "veto_dates": veto_dates,
    }


def detect_sos_lps_sequence(
    df: pd.DataFrame,
    lookback: int = 10,
    min_pullback_bars: int = 1,
    max_pullback_bars: int = 8,
    return_details: bool = False,
) -> Union[bool, Dict[str, Any]]:
    """
    Kiểm tra xem sau 1 phiên SOS gần đây (trong vòng 1-8 phiên trước),
    cổ phiếu có đang hình thành nhịp LPS (Last Point of Support) cạn cung chuẩn Wyckoff
    với đường xu hướng khối lượng dốc xuống (Volume Slope < 0) hay không.
    """
    empty_detail = {
        "is_lps": False,
        "sos_date": None,
        "sos_close": np.nan,
        "days_since_sos": 0,
        "support_level": np.nan,
        "pullback_vol_ratio": np.nan,
        "latest_vol_ratio": np.nan,
        "vol_slope": np.nan,
        "vol_trend_down": False,
    }

    if df is None or len(df) < max(5, min_pullback_bars + 2):
        return empty_detail if return_details else False

    work_df = df if "vol_ratio" in df.columns and "close_pos" in df.columns else analyze_vsa(df)
    recent = work_df.tail(lookback + 1).reset_index(drop=True)
    n = len(recent)
    if n < min_pullback_bars + 2:
        return empty_detail if return_details else False

    # 1. Duyệt NGƯỢC từ (n - 1 - min_pullback_bars) về đầu cửa sổ để tìm phiên SOS gần nhất
    sos_idx: Optional[int] = None
    start_search = n - 1 - min_pullback_bars
    end_search = max(0, n - 1 - max_pullback_bars)

    for i in range(start_search, end_search - 1, -1):
        row = recent.loc[i]
        prev_c = float(recent.loc[i - 1, "close"]) if i > 0 else float(row["open"])
        pct_gain = (float(row["close"]) - prev_c) / max(prev_c, 1e-6)
        is_sos_bar = (
            str(row.get("vsa_signal", "")) in ("SOS / Breakout", "Sign of Strength (SOS)")
            or (
                float(row["close"]) > float(row["open"])
                and float(row["close"]) > prev_c
                and float(row["close_pos"]) >= 0.70
                and float(row["vol_ratio"]) >= 1.25
                and (float(row["spread_ratio"]) >= 1.10 or pct_gain >= 0.025)
            )
        )
        if is_sos_bar:
            sos_idx = i
            break

    if sos_idx is None:
        return empty_detail if return_details else False

    sos_bar = recent.loc[sos_idx]
    prev_sos_close = float(recent.loc[sos_idx - 1, "close"]) if sos_idx > 0 else float(sos_bar["low"])
    effective_sos_low = min(float(sos_bar["low"]), prev_sos_close)
    sos_close = float(sos_bar["close"])
    sos_range = sos_close - effective_sos_low

    if sos_range <= 0:
        return empty_detail if return_details else False

    pullback_bars = recent.loc[sos_idx + 1 :].copy()
    latest_bar = recent.iloc[-1]
    prev_bar = recent.iloc[-2]

    # 2. Điều kiện giữ hỗ trợ thân nến SOS (Holds Support):
    support_25 = effective_sos_low + 0.25 * sos_range
    support_35 = effective_sos_low + 0.35 * sos_range
    holds_support = (
        float(pullback_bars["low"].min()) >= effective_sos_low * 0.99
        and float(pullback_bars["close"].min()) >= support_25
        and float(latest_bar["close"]) >= support_35
    )

    # 3. Kiểm tra không có nến bán tháo khối lượng lớn trong nhịp chỉnh
    red_bars = pullback_bars[pullback_bars["close"] < pullback_bars["open"]]
    has_heavy_selling = bool(
        ((red_bars["vol_ratio"] > 1.40) & (red_bars["close_pos"] < 0.30)).any()
    ) if not red_bars.empty else False

    # 4. Thanh khoản cạn kiệt & Độ dốc khối lượng dốc xuống (Volume Slope / Linear Trend < 0)
    seq_vols = recent.loc[sos_idx:, "volume"].to_numpy(dtype=float)
    pb_vols = pullback_bars["volume"].to_numpy(dtype=float)
    seq_vol_slope = _calc_volume_linear_slope(seq_vols)
    pb_vol_slope = _calc_volume_linear_slope(pb_vols) if len(pb_vols) >= 2 else seq_vol_slope
    vol_trend_down = bool(
        (seq_vol_slope < -0.04)
        and (pb_vol_slope <= 0.02 or float(latest_bar["volume"]) < float(np.mean(pb_vols)))
    )

    tail_pullback = pullback_bars.tail(min(3, len(pullback_bars)))
    avg_tail_vol = float(tail_pullback["vol_ratio"].mean())
    is_dryup = (avg_tail_vol < 0.85) and (not has_heavy_selling) and vol_trend_down

    # 5. Phiên hiện tại xuất hiện nến No Supply hoặc Test Cung rút chân cạn Vol
    latest_vr = float(latest_bar["vol_ratio"])
    latest_sr = float(latest_bar["spread_ratio"])
    latest_cp = float(latest_bar["close_pos"])
    latest_high = float(latest_bar["high"])
    latest_low = float(latest_bar["low"])
    latest_open = float(latest_bar["open"])
    latest_close = float(latest_bar["close"])
    latest_upper_wick = max(0.0, latest_high - max(latest_open, latest_close)) / max(latest_high - latest_low, 1e-4)
    latest_ma20 = float(latest_bar.get("ma20", 0.0) or 0.0)
    vol_lower_than_prev = float(latest_bar["volume"]) < float(prev_bar["volume"])

    candle_quality_ok = (latest_cp >= 0.45) and (latest_upper_wick < 0.40)
    if "volume_delta" in recent.columns:
        latest_vd = float(latest_bar.get("volume_delta", 0.0) or 0.0)
        if latest_upper_wick >= 0.50 and latest_vd < 0:
            candle_quality_ok = False
    holds_ma20_or_upper_sos = (
        (latest_ma20 > 0 and latest_close >= latest_ma20 * 0.99)
        or (latest_close >= effective_sos_low + 0.50 * sos_range)
    )

    is_testing = (
        (latest_sr < 0.85 and latest_vr < 0.75)
        or (latest_sr <= 1.05 and latest_vr < 0.78 and latest_cp >= 0.45 and vol_lower_than_prev)
        or (str(latest_bar.get("vsa_signal", "")).startswith("LPS (Sau SOS)"))
    )

    is_lps = bool(holds_support and is_dryup and is_testing and candle_quality_ok and holds_ma20_or_upper_sos)

    if not return_details:
        return is_lps

    return {
        "is_lps": is_lps,
        "intraday_pending": bool(latest_vr < 0.25),
        "sos_date": pd.to_datetime(sos_bar["date"]).strftime("%Y-%m-%d") if "date" in sos_bar else None,
        "sos_close": round(sos_close, 2),
        "days_since_sos": int(n - 1 - sos_idx),
        "support_level": round(support_35, 2),
        "stop_loss_level": round(support_25, 2),
        "pullback_vol_ratio": round(avg_tail_vol, 2),
        "latest_vol_ratio": round(latest_vr, 2),
        "vol_slope": round(pb_vol_slope, 4),
        "vol_trend_down": vol_trend_down,
    }


def _find_swing_points(
    highs: np.ndarray,
    lows: np.ndarray,
    window: int = VCP_SWING_WINDOW,
) -> Tuple[List[int], List[int]]:
    """
    Tìm các chỉ số đỉnh cục bộ (Swing Highs) và đáy cục bộ (Swing Lows)
    trong chuỗi giá bằng cửa sổ trượt [-window, +window].
    """
    n = len(highs)
    swing_highs: List[int] = []
    swing_lows: List[int] = []

    if n < 2 * window + 1:
        return swing_highs, swing_lows

    for i in range(window, n - window):
        h_slice = highs[i - window : i + window + 1]
        l_slice = lows[i - window : i + window + 1]

        if highs[i] == np.max(h_slice) and np.argmax(h_slice) == window:
            swing_highs.append(i)
        if lows[i] == np.min(l_slice) and np.argmin(l_slice) == window:
            swing_lows.append(i)

    return swing_highs, swing_lows


def _extract_contraction_waves(
    dates: np.ndarray,
    highs: np.ndarray,
    lows: np.ndarray,
    volumes: np.ndarray,
    swing_highs: List[int],
    swing_lows: List[int],
) -> List[Dict[str, Any]]:
    """
    Ghép các cặp Đỉnh (Swing High) -> Đáy kế tiếp (Swing Low) để tạo thành
    các nhịp điều chỉnh thu hẹp biên độ (Contractions: V1, V2, V3...).
    """
    n = len(highs)
    waves: List[Dict[str, Any]] = []

    # Nếu chưa có swing high đầu tiên, lấy đỉnh cao nhất đầu chu kỳ làm mốc khởi đầu
    candidate_highs = sorted(set(swing_highs))
    if not candidate_highs:
        candidate_highs = [int(np.argmax(highs[: max(10, n // 2)]))]

    last_low_idx = -1
    for h_idx in candidate_highs:
        if h_idx <= last_low_idx:
            continue

        # Tìm đáy Swing Low sau đỉnh h_idx trước khi giá vượt lại đỉnh h_idx
        subsequent_lows = [l_idx for l_idx in swing_lows if l_idx > h_idx]
        if not subsequent_lows:
            # Kiểm tra đáy thấp nhất từ h_idx đến cuối chuỗi nếu đủ số phiên
            if n - 1 - h_idx >= 2:
                l_idx = h_idx + int(np.argmin(lows[h_idx:]))
                if l_idx > h_idx:
                    subsequent_lows = [l_idx]

        if not subsequent_lows:
            continue

        # Tìm đỉnh kế tiếp để giới hạn phạm vi tìm đáy của nhịp hiện tại
        next_highs = [nh for nh in candidate_highs if nh > h_idx + 2 and highs[nh] >= highs[h_idx] * 0.94]
        bound_idx = next_highs[0] if next_highs else n - 1

        lows_in_range = [l_idx for l_idx in subsequent_lows if l_idx <= bound_idx]
        if not lows_in_range:
            lows_in_range = [subsequent_lows[0]]

        # Chọn đáy sâu nhất trong nhịp điều chỉnh này
        best_low_idx = min(lows_in_range, key=lambda idx: lows[idx])
        peak_price = float(highs[h_idx])
        trough_price = float(lows[best_low_idx])

        if peak_price <= 0:
            continue

        depth_pct = ((peak_price - trough_price) / peak_price) * 100.0
        # Bỏ qua nhiễu quá nhỏ (< 1.2%)
        if depth_pct < 1.2:
            continue

        wave_vols = volumes[h_idx : best_low_idx + 1]
        wave_vol_mean = float(np.mean(wave_vols))
        wave_vol_slope = _calc_volume_linear_slope(wave_vols)
        waves.append({
            "high_idx": h_idx,
            "low_idx": best_low_idx,
            "high_date": pd.to_datetime(dates[h_idx]),
            "low_date": pd.to_datetime(dates[best_low_idx]),
            "high_price": peak_price,
            "low_price": trough_price,
            "depth_pct": round(depth_pct, 2),
            "avg_volume": wave_vol_mean,
            "vol_slope": round(wave_vol_slope, 4),
        })
        last_low_idx = best_low_idx

    return waves


def detect_vcp_multi_stage(
    df: pd.DataFrame,
    lookback: int = VCP_LOOKBACK,
    swing_window: int = VCP_SWING_WINDOW,
) -> Dict[str, Any]:
    """
    Thuật toán VCP đa nhịp (detect_vcp_multi_stage):
    - Tìm các điểm Swing High / Swing Low trong 60 phiên gần nhất.
    - Xác định các nhịp điều chỉnh giảm liên tiếp (V1, V2, V3...).
    - Kiểm tra tính chất thu hẹp biên độ (%) (Depth_1 > Depth_2 > Depth_3),
      độ dốc khối lượng dốc xuống (Volume Slope < 0) và sự cạn kiệt thanh khoản
      (< 0.6 lần trung bình 50 phiên ở nhịp cuối / 5 phiên cuối).
    - Trả về trạng thái VCP (Đạt chuẩn / Chưa đạt), số vòng co hẹp (V1, V2, V3)
      và mức giá Pivot kích hoạt bứt phá.
    """
    default_result: Dict[str, Any] = {
        "is_vcp": False,
        "is_tightening": False,
        "status": "Chưa đạt",
        "num_contractions": 0,
        "stage_label": "Chưa hình thành",
        "contractions": [],
        "depths": [],
        "depths_str": "N/A",
        "pivot_price": np.nan,
        "distance_to_pivot_pct": np.nan,
        "final_vol_ratio": np.nan,
        "final_vol_slope": np.nan,
        "vol_dryup_ok": False,
        "swing_highs": [],
        "swing_lows": [],
    }

    if df is None or len(df) < 30:
        return default_result

    sub = df.iloc[-lookback:].copy().reset_index(drop=True)
    highs = sub["high"].to_numpy(dtype=float)
    lows = sub["low"].to_numpy(dtype=float)
    closes = sub["close"].to_numpy(dtype=float)
    volumes = sub["volume"].to_numpy(dtype=float)
    dates = sub["date"].to_numpy()

    # Trung bình khối lượng 50 phiên
    vol_ma50_series = df["volume"].rolling(window=VCP_VOL_MA_PERIOD, min_periods=15).mean()
    vol_ma50 = float(vol_ma50_series.iloc[-1]) if not np.isnan(vol_ma50_series.iloc[-1]) else float(np.mean(volumes))

    swing_highs, swing_lows = _find_swing_points(highs, lows, window=swing_window)
    all_waves = _extract_contraction_waves(dates, highs, lows, volumes, swing_highs, swing_lows)

    if len(all_waves) < 2:
        # Thử giảm bán kính swing_window = 2 nếu cổ phiếu co hẹp ngắn ngày
        sh2, sl2 = _find_swing_points(highs, lows, window=2)
        all_waves = _extract_contraction_waves(dates, highs, lows, volumes, sh2, sl2)
        swing_highs, swing_lows = sh2, sl2

    if not all_waves:
        return default_result

    # Tìm chuỗi con các nhịp điều chỉnh gần nhất có biên độ thu hẹp dần (Depth_1 > Depth_2 > Depth_3)
    best_chain: List[Dict[str, Any]] = []
    # Duyệt từ các nhịp gần cuối ngược về trước để lấy chuỗi co hẹp mới nhất
    for start_i in range(len(all_waves)):
        chain = [all_waves[start_i]]
        for j in range(start_i + 1, len(all_waves)):
            prev_depth = chain[-1]["depth_pct"]
            curr_depth = all_waves[j]["depth_pct"]
            # Nhịp sau phải thu hẹp hơn nhịp trước và đỉnh nhịp sau không thấp hơn quá sâu (> 82% đỉnh trước)
            if (
                curr_depth < prev_depth * VCP_CONTRACTION_TOLERANCE
                and all_waves[j]["high_price"] >= chain[0]["high_price"] * 0.82
            ):
                chain.append(all_waves[j])
        if len(chain) >= len(best_chain):
            best_chain = chain

    # Nếu chưa có chuỗi >= 2 nhịp co hẹp, lấy tối đa 3 nhịp cuối để hiển thị thông số thực tế
    active_waves = best_chain if len(best_chain) >= 2 else all_waves[-3:]
    # Giới hạn tối đa 4 vòng (V1..V4)
    if len(active_waves) > 4:
        active_waves = active_waves[-4:]

    depths = [w["depth_pct"] for w in active_waves]
    num_c = len(active_waves)
    stage_names = [f"V{i + 1}" for i in range(num_c)]
    stage_label = " -> ".join(f"V{i + 1} ({d:.1f}%)" for i, d in enumerate(depths))
    depths_str = " / ".join(f"-{d:.1f}%" for d in depths)

    # Kiểm tra điều kiện Depth_1 > Depth_2 (> Depth_3 nếu có >= 3 nhịp)
    is_strictly_contracting = (
        num_c >= VCP_MIN_CONTRACTIONS
        and all(depths[k + 1] < depths[k] * VCP_CONTRACTION_TOLERANCE for k in range(num_c - 1))
    )

    # Tính tỷ lệ khối lượng nhịp cuối (hoặc trung bình 3-5 phiên gần nhất ở đáy nhịp cuối) so với MA50 Vol
    # và độ dốc tuyến tính của khối lượng (Volume Slope / Linear Trend)
    last_wave_low_idx = active_waves[-1]["low_idx"]
    recent_tail_vols = volumes[max(0, len(volumes) - 5) :]
    min_recent_3d_vol = float(pd.Series(volumes[-10:]).rolling(3, min_periods=1).mean().min())
    last_wave_vol = min(active_waves[-1]["avg_volume"], float(np.mean(recent_tail_vols)), min_recent_3d_vol)

    final_vol_slope = min(
        float(active_waves[-1].get("vol_slope", 0.0)),
        _calc_volume_linear_slope(volumes[max(0, len(volumes) - 8) :]),
    )
    final_vol_ratio = (last_wave_vol / vol_ma50) if vol_ma50 > 0 else 1.0
    vol_dryup_ok = bool(
        (final_vol_ratio < VCP_FINAL_VOL_RATIO)
        or (final_vol_ratio < 0.72 and final_vol_slope < -0.05)
    )

    # Mức giá Pivot kích hoạt bứt phá: đỉnh Swing High gần nhất của cấu trúc VCP (hoặc kháng cự 20 phiên)
    pivot_candidates = [active_waves[-1]["high_price"]]
    if len(active_waves) >= 2:
        pivot_candidates.append(active_waves[-2]["high_price"])
    recent_20_high = float(np.max(highs[-20:]))
    pivot_price = float(max(active_waves[-1]["high_price"], min(max(pivot_candidates), recent_20_high)))

    current_close = float(closes[-1])
    distance_to_pivot_pct = ((current_close - pivot_price) / pivot_price) * 100.0 if pivot_price > 0 else 0.0

    # Giá hiện tại không bị gãy nền (nằm trên đáy nhịp cuối và trong vùng 85%..108% quanh Pivot)
    price_structure_intact = (
        current_close >= active_waves[-1]["low_price"] * 0.98
        and current_close >= pivot_price * 0.85
    )

    is_vcp = bool(is_strictly_contracting and vol_dryup_ok and price_structure_intact)
    is_tightening = bool(
        is_strictly_contracting
        and (final_vol_ratio < 0.85 or final_vol_slope < -0.04)
        and price_structure_intact
    )

    if is_vcp:
        status = f"Đạt chuẩn ({', '.join(stage_names)})"
    elif is_tightening:
        status = f"Đang co hẹp ({', '.join(stage_names)})"
    else:
        status = "Chưa đạt"

    return {
        "is_vcp": is_vcp,
        "is_tightening": is_tightening,
        "status": status,
        "num_contractions": num_c,
        "stage_label": ", ".join(stage_names),
        "stage_detail": stage_label,
        "contractions": active_waves,
        "depths": depths,
        "depths_str": depths_str,
        "pivot_price": round(pivot_price, 2),
        "distance_to_pivot_pct": round(distance_to_pivot_pct, 2),
        "final_vol_ratio": round(final_vol_ratio, 2),
        "final_vol_slope": round(final_vol_slope, 4),
        "vol_dryup_ok": vol_dryup_ok,
        "swing_highs": [
            {"date": pd.to_datetime(dates[idx]), "price": float(highs[idx])}
            for idx in swing_highs
        ],
        "swing_lows": [
            {"date": pd.to_datetime(dates[idx]), "price": float(lows[idx])}
            for idx in swing_lows
        ],
    }

