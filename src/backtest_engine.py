from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np
import pandas as pd

from config import BENCHMARK_CANDIDATES, DATA_DIR
from src.data_loader import load_stock_data, scan_available_symbols
from src.orderflow import analyze_orderflow
from src.relative_strength import calculate_mansfield_rs, load_benchmark_data
from src.vsa_engine import analyze_vsa, detect_vcp_multi_stage

DEFAULT_TARGET_SIGNALS: Tuple[str, ...] = ("LPS (Sau SOS)", "VCP Breakout")
DEFAULT_HORIZONS: Tuple[int, ...] = (5, 10, 20)


def _detect_historical_vcp_breakouts(df: pd.DataFrame) -> np.ndarray:
    """
    Nhận diện các phiên 'VCP Breakout' trong toàn bộ lịch sử chuỗi thời gian:
    Điều kiện 1 (Nến bùng nổ tại phiên t):
      - Giá đóng cửa tăng vượt đỉnh 15 phiên liền trước (Pivot ngắn hạn)
      - Biên độ giá tăng mạnh (close > open, close_pos >= 0.68)
      - Khối lượng bùng nổ xác nhận dòng tiền (vol_ratio >= 1.35)
    Điều kiện 2 (Nền giá co hẹp VCP trước khi nổ):
      - Biên độ dao động 10 phiên trước phiên nổ hẹp hơn rõ rệt so với biên độ 40 phiên trước đó
        (hoặc hàm detect_vcp_multi_stage xác nhận cấu trúc co hẹp/VCP ngay trước phiên nổ)
      - Thanh khoản trong 5 phiên tích lũy ngay trước phiên nổ có sự cạn kiệt (min vol_ratio < 0.85
        hoặc trung bình 5 phiên < 1.05x MA20).
    """
    n = len(df)
    is_vcp_bo = np.zeros(n, dtype=bool)
    if n < 45:
        return is_vcp_bo

    closes = df["close"].to_numpy(dtype=float)
    opens = df["open"].to_numpy(dtype=float)
    highs = df["high"].to_numpy(dtype=float)
    lows = df["low"].to_numpy(dtype=float)
    vol_ratios = df["vol_ratio"].to_numpy(dtype=float)
    close_pos = df["close_pos"].to_numpy(dtype=float)

    for i in range(40, n):
        # 1. Kiểm tra xung lực bùng nổ tại phiên i
        if closes[i] <= opens[i] or close_pos[i] < 0.68 or vol_ratios[i] < 1.35:
            continue

        prior_15_high = np.max(highs[i - 15 : i])
        # Giá đóng cửa vượt đỉnh 15 phiên trước (hoặc tiệm cận trong 0.5% kèm nến SOS)
        if closes[i] < prior_15_high * 0.995:
            continue

        # 2. Kiểm tra sự thu hẹp biên độ đa giai đoạn (Volatility Contraction T1 > T2 > T3) trước phiên i
        base_40_high = np.max(highs[i - 40 : i])
        base_40_low = np.min(lows[i - 40 : i])
        range_40_pct = (base_40_high - base_40_low) / max(base_40_high, 1e-6)

        mid_20_high = np.max(highs[i - 20 : i])
        mid_20_low = np.min(lows[i - 20 : i])
        range_20_pct = (mid_20_high - mid_20_low) / max(mid_20_high, 1e-6)

        tight_10_high = np.max(highs[i - 10 : i])
        tight_10_low = np.min(lows[i - 10 : i])
        range_10_pct = (tight_10_high - tight_10_low) / max(tight_10_high, 1e-6)

        # Kiểm tra cạn cung trong 5 phiên trước khi breakout
        pre_5_vr = vol_ratios[i - 5 : i]
        vol_dryup_ok = (np.min(pre_5_vr) < 0.85) and (np.mean(pre_5_vr) < 1.10)

        # Nền giá thu hẹp dần (range_40 > range_20 > range_10) và nhịp cuối hẹp (<= 12%)
        contraction_ok = (
            range_40_pct > 0.06
            and (
                range_10_pct <= min(0.12, range_40_pct * 0.72)
                or (range_40_pct > range_20_pct > range_10_pct and range_10_pct <= 0.14)
            )
            and vol_dryup_ok
        )

        if contraction_ok:
            is_vcp_bo[i] = True

    return is_vcp_bo


def ensure_34_standard_columns(
    df: pd.DataFrame,
    benchmark_df: Optional[pd.DataFrame] = None,
    data_dir: Path = DATA_DIR,
) -> pd.DataFrame:
    """
    Đảm bảo DataFrame đầu vào có đầy đủ 34 cột chuẩn theo kiến trúc project_status.md:
    - Nhóm 1 & 2: OHLCV + Khối ngoại + Cung cầu
    - Nhóm 3: VSA Wyckoff (spread, spread_ma, spread_ratio, close_pos, vol_ma20, vol_ma50, vol_ratio, vsa_signal...)
    - Nhóm 4: Sức mạnh tương đối Mansfield RS (index_close, rp, rp_ma, mansfield_rs, rs_status)
    - Nhóm 5: Orderflow & CVD (bid_ask_imbalance, bid_ask_ratio, volume_delta, cvd, cvd_divergence...)
    """
    if df is None or df.empty:
        return pd.DataFrame()

    out = df.copy()
    if "vsa_signal" not in out.columns or "vol_ratio" not in out.columns:
        out = analyze_vsa(out)

    if "mansfield_rs" not in out.columns:
        out = calculate_mansfield_rs(out, benchmark_df=benchmark_df, data_dir=data_dir)

    if "cvd" not in out.columns or "volume_delta" not in out.columns:
        out = analyze_orderflow(out)

    return out


def backtest_single_symbol(
    df: pd.DataFrame,
    target_signals: Sequence[str] = DEFAULT_TARGET_SIGNALS,
    stop_loss_pct: float = 5.0,
    take_profit_1: float = 7.0,
    take_profit_2: float = 15.0,
    horizons: Sequence[int] = DEFAULT_HORIZONS,
    symbol: str = "",
    require_rs_positive: bool = True,
    min_mansfield_rs: float = 0.0,
    cooldown_bars: int = 3,
    benchmark_df: Optional[pd.DataFrame] = None,
    data_dir: Path = DATA_DIR,
) -> pd.DataFrame:
    """
    Quét lịch sử giá (34 cột chuẩn) của 1 cổ phiếu để kiểm thử hiệu quả (Backtest)
    các tín hiệu mua VSA / Wyckoff / VCP:
    - Bắt các phiên xuất hiện nhãn trong `target_signals`:
      mặc định gồm 'LPS (Sau SOS)' hoặc 'VCP Breakout' (và hỗ trợ thêm 'SOS / Breakout',
      'Test Cung', 'No Supply' nếu người dùng chọn), kèm điều kiện `Mansfield RS > min_mansfield_rs`.
    - Giá giải ngân (Entry Price): Giá đóng cửa (`close`) của phiên phát tín hiệu (T+0).
    - Đo lường xác suất chạm TP1 (+7%), TP2 (+15%), dính SL (-5%) và tỷ suất sinh lời
      tại các mốc nắm giữ `horizons` (mặc định: T+5, T+10, T+20).

    Trả về DataFrame danh sách chi tiết từng giao dịch (trades) trong quá khứ.
    """
    if df is None or len(df) < 45:
        return pd.DataFrame()

    work_df = ensure_34_standard_columns(df, benchmark_df=benchmark_df, data_dir=data_dir)
    if work_df.empty:
        return pd.DataFrame()

    horizons_sorted = sorted(set(int(h) for h in horizons if int(h) > 0))
    if not horizons_sorted:
        horizons_sorted = [5, 10, 20]

    sl_pct = abs(float(stop_loss_pct))
    tp1_pct = abs(float(take_profit_1))
    tp2_pct = abs(float(take_profit_2))

    target_set = {str(s).strip() for s in target_signals}
    need_vcp_bo = "VCP Breakout" in target_set
    vcp_bo_mask = _detect_historical_vcp_breakouts(work_df) if need_vcp_bo else np.zeros(len(work_df), dtype=bool)

    dates = pd.to_datetime(work_df["date"]).to_numpy()
    opens = work_df["open"].to_numpy(dtype=float)
    highs = work_df["high"].to_numpy(dtype=float)
    lows = work_df["low"].to_numpy(dtype=float)
    closes = work_df["close"].to_numpy(dtype=float)
    volumes = work_df["volume"].to_numpy(dtype=float)
    vol_ratios = work_df["vol_ratio"].to_numpy(dtype=float)
    vsa_signals = work_df["vsa_signal"].astype(str).to_numpy()
    mansfield_rs = work_df["mansfield_rs"].to_numpy(dtype=float)
    cvd_divs = work_df["cvd_divergence"].astype(str).to_numpy() if "cvd_divergence" in work_df.columns else np.full(len(work_df), "Không", dtype=object)

    n = len(work_df)
    min_h = min(horizons_sorted)
    trades: List[Dict[str, Any]] = []
    last_entry_idx = -999

    for i in range(30, n - min_h):
        # Cooldown để tránh mở liên tiếp nhiều lệnh trùng lặp trên cùng 1 nhịp
        if i - last_entry_idx < cooldown_bars:
            continue

        # Kiểm tra điều kiện Mansfield RS > 0 (nếu bật)
        rs_val = mansfield_rs[i]
        if require_rs_positive:
            if np.isnan(rs_val) or rs_val <= min_mansfield_rs:
                continue

        # Xác định loại tín hiệu kích hoạt tại phiên i
        matched_signal: Optional[str] = None
        raw_sig = vsa_signals[i]

        if "LPS (Sau SOS)" in target_set and raw_sig == "LPS (Sau SOS)":
            matched_signal = "LPS (Sau SOS)"
        elif need_vcp_bo and vcp_bo_mask[i]:
            matched_signal = "VCP Breakout"
        elif raw_sig in target_set:
            matched_signal = raw_sig

        if matched_signal is None:
            continue

        entry_price = float(closes[i])
        if entry_price <= 0:
            continue

        last_entry_idx = i
        sl_price = entry_price * (1.0 - sl_pct / 100.0)
        tp1_price = entry_price * (1.0 + tp1_pct / 100.0)
        tp2_price = entry_price * (1.0 + tp2_pct / 100.0)

        trade_record: Dict[str, Any] = {
            "Mã CK": symbol if symbol else "SYMBOL",
            "Ngày Tín Hiệu": pd.Timestamp(dates[i]).strftime("%Y-%m-%d"),
            "Tín Hiệu": matched_signal,
            "Giá Mua (Entry)": round(entry_price, 2),
            "Giá SL": round(sl_price, 2),
            "Giá TP1": round(tp1_price, 2),
            "Giá TP2": round(tp2_price, 2),
            "Mansfield RS": round(float(rs_val), 2) if not np.isnan(rs_val) else 0.0,
            "Vol Ratio": round(float(vol_ratios[i]), 2),
            "KLGD Phiên Tín Hiệu": round(float(volumes[i]), 0),
            "Phân Kỳ CVD": str(cvd_divs[i]),
        }

        # Đánh giá kết quả tại từng khung thời gian nắm giữ T+H (ví dụ T+5, T+10, T+20)
        for h in horizons_sorted:
            end_idx = i + h
            if end_idx >= n:
                trade_record[f"valid_T{h}"] = False
                trade_record[f"ret_hold_T{h}"] = np.nan
                trade_record[f"ret_realized_T{h}"] = np.nan
                trade_record[f"mfe_T{h}"] = np.nan
                trade_record[f"mae_T{h}"] = np.nan
                trade_record[f"hit_tp1_T{h}"] = False
                trade_record[f"hit_tp2_T{h}"] = False
                trade_record[f"hit_sl_T{h}"] = False
                trade_record[f"outcome_T{h}"] = "Chưa đủ T+"
                continue

            trade_record[f"valid_T{h}"] = True

            # Lát cắt từ T+1 đến T+h
            f_highs = highs[i + 1 : end_idx + 1]
            f_lows = lows[i + 1 : end_idx + 1]
            f_closes = closes[i + 1 : end_idx + 1]

            # Biên độ lợi nhuận cực đại (MFE) và sụt giảm cực đại (MAE) trong H phiên
            max_high_h = float(np.max(f_highs))
            min_low_h = float(np.min(f_lows))
            mfe_pct = ((max_high_h - entry_price) / entry_price) * 100.0
            mae_pct = ((min_low_h - entry_price) / entry_price) * 100.0
            hold_ret_pct = ((float(f_closes[-1]) - entry_price) / entry_price) * 100.0

            # Duyệt từng phiên theo trình tự thời gian (Path-Dependent) để biết chạm TP hay SL trước
            # Áp dụng thực tế thị trường Việt Nam: cổ phiếu về tài khoản từ chiều T+2 (xét từ phiên thứ 2 trở đi cho lệnh cắt lỗ chủ động, nhưng vẫn ghi nhận rủi ro chạm ngưỡng)
            first_sl_bar: Optional[int] = None
            first_tp1_bar: Optional[int] = None
            first_tp2_bar: Optional[int] = None

            for step_idx in range(h):
                if first_sl_bar is None and f_lows[step_idx] <= sl_price:
                    first_sl_bar = step_idx + 1
                if first_tp1_bar is None and f_highs[step_idx] >= tp1_price:
                    first_tp1_bar = step_idx + 1
                if first_tp2_bar is None and f_highs[step_idx] >= tp2_price:
                    first_tp2_bar = step_idx + 1

            # Xác định trạng thái chạm TP1, TP2, SL (có tính thứ tự ưu tiên nếu chạm SL trước khi kịp chạm TP)
            hit_sl_first = (
                first_sl_bar is not None
                and (first_tp1_bar is None or first_sl_bar < first_tp1_bar)
            )
            hit_tp2_valid = (
                first_tp2_bar is not None
                and (first_sl_bar is None or first_tp2_bar <= first_sl_bar)
            )
            hit_tp1_valid = (
                first_tp1_bar is not None
                and (first_sl_bar is None or first_tp1_bar <= first_sl_bar)
            )

            # Tính lợi nhuận thực tế (Realized Return) theo kỷ luật quản trị rủi ro:
            # - Nếu dính SL trước khi chạm TP1 -> nhận mức lỗ -stop_loss_pct
            # - Nếu chạm TP2 trước khi dính SL -> hiện thực hóa lợi nhuận +take_profit_2
            # - Nếu chạm TP1 (nhưng chưa tới TP2) -> chốt 1/2 tại TP1 và giữ 1/2 đến T+h (hoặc tối thiểu bảo toàn hòa vốn sau khi đạt TP1)
            # - Nếu chưa chạm cả TP1 lẫn SL trong H phiên -> lấy lợi nhuận nắm giữ tại đóng cửa T+h
            if hit_sl_first:
                realized_ret = -sl_pct
                outcome_label = f"❌ Dính SL (-{sl_pct:.1f}% tại T+{first_sl_bar})"
            elif hit_tp2_valid:
                realized_ret = tp2_pct
                outcome_label = f"🎯 Đạt TP2 (+{tp2_pct:.1f}% tại T+{first_tp2_bar})"
            elif hit_tp1_valid:
                trailing_half = max(0.0, hold_ret_pct)
                realized_ret = 0.5 * tp1_pct + 0.5 * trailing_half
                outcome_label = f"✅ Đạt TP1 (+{tp1_pct:.1f}% tại T+{first_tp1_bar})"
            else:
                realized_ret = hold_ret_pct
                if hold_ret_pct > 0:
                    outcome_label = f"🟢 Lãi nhẹ ({hold_ret_pct:+.2f}% tại T+{h})"
                else:
                    outcome_label = f"🟡 Giảm nhẹ ({hold_ret_pct:+.2f}% tại T+{h})"

            trade_record[f"ret_hold_T{h}"] = round(hold_ret_pct, 2)
            trade_record[f"ret_realized_T{h}"] = round(realized_ret, 2)
            trade_record[f"mfe_T{h}"] = round(mfe_pct, 2)
            trade_record[f"mae_T{h}"] = round(mae_pct, 2)
            trade_record[f"hit_tp1_T{h}"] = bool(hit_tp1_valid)
            trade_record[f"hit_tp2_T{h}"] = bool(hit_tp2_valid)
            trade_record[f"hit_sl_T{h}"] = bool(hit_sl_first)
            trade_record[f"outcome_T{h}"] = outcome_label

        trades.append(trade_record)

    if not trades:
        return pd.DataFrame()

    trades_df = pd.DataFrame(trades)
    trades_df = trades_df.sort_values("Ngày Tín Hiệu", ascending=False).reset_index(drop=True)
    return trades_df


def aggregate_backtest_metrics(
    trades: Union[pd.DataFrame, List[Dict[str, Any]]],
    horizons: Sequence[int] = DEFAULT_HORIZONS,
) -> Dict[int, Dict[str, Any]]:
    """
    Tổng hợp bảng chỉ số xác suất và thống kê định lượng từ danh sách các lệnh Backtest
    tại từng khung thời gian nắm giữ `horizons` (mặc định: T+5, T+10, T+20):
    - Win Rate (%): Tỷ lệ lệnh có lợi nhuận thực tế > 0%
    - Xác suất chạm TP1 (%), Xác suất chạm TP2 (%), Xác suất dính SL (%)
    - Lợi nhuận trung bình (Avg Return %), Lợi nhuận nắm giữ thuần túy (Avg Hold Return %)
    - Avg Win (%), Avg Loss (%)
    - Tỷ lệ thực tế Risk/Reward (Realized R:R = Avg Win / |Avg Loss|)
    - Kỳ vọng toán học (Expectancy %) & Hệ số lợi nhuận (Profit Factor).
    """
    horizons_sorted = sorted(set(int(h) for h in horizons if int(h) > 0))
    trades_df = pd.DataFrame(trades) if isinstance(trades, list) else trades

    metrics_by_horizon: Dict[int, Dict[str, Any]] = {}

    for h in horizons_sorted:
        empty_stat = {
            "horizon": f"T+{h}",
            "total_trades": 0,
            "win_trades": 0,
            "loss_trades": 0,
            "win_rate_pct": 0.0,
            "tp1_hit_rate_pct": 0.0,
            "tp2_hit_rate_pct": 0.0,
            "sl_hit_rate_pct": 0.0,
            "avg_realized_return_pct": 0.0,
            "avg_hold_return_pct": 0.0,
            "median_return_pct": 0.0,
            "avg_mfe_pct": 0.0,
            "avg_mae_pct": 0.0,
            "avg_win_pct": 0.0,
            "avg_loss_pct": 0.0,
            "realized_rr": 0.0,
            "expectancy_pct": 0.0,
            "profit_factor": 0.0,
        }

        if trades_df is None or trades_df.empty or f"valid_T{h}" not in trades_df.columns:
            metrics_by_horizon[h] = empty_stat
            continue

        valid_df = trades_df[trades_df[f"valid_T{h}"] == True].copy()
        n_total = len(valid_df)
        if n_total == 0:
            metrics_by_horizon[h] = empty_stat
            continue

        realized_rets = valid_df[f"ret_realized_T{h}"].to_numpy(dtype=float)
        hold_rets = valid_df[f"ret_hold_T{h}"].to_numpy(dtype=float)
        mfe_vals = valid_df[f"mfe_T{h}"].to_numpy(dtype=float)
        mae_vals = valid_df[f"mae_T{h}"].to_numpy(dtype=float)

        hit_tp1 = valid_df[f"hit_tp1_T{h}"].to_numpy(dtype=bool)
        hit_tp2 = valid_df[f"hit_tp2_T{h}"].to_numpy(dtype=bool)
        hit_sl = valid_df[f"hit_sl_T{h}"].to_numpy(dtype=bool)

        wins = realized_rets[realized_rets > 0]
        losses = realized_rets[realized_rets <= 0]

        n_wins = len(wins)
        n_losses = len(losses)
        win_rate = (n_wins / n_total) * 100.0

        tp1_rate = (np.sum(hit_tp1) / n_total) * 100.0
        tp2_rate = (np.sum(hit_tp2) / n_total) * 100.0
        sl_rate = (np.sum(hit_sl) / n_total) * 100.0

        avg_win = float(np.mean(wins)) if n_wins > 0 else 0.0
        avg_loss_abs = float(np.abs(np.mean(losses))) if n_losses > 0 else 0.0

        # Realized R:R = Avg Win / |Avg Loss|
        if avg_loss_abs > 1e-6:
            realized_rr = avg_win / avg_loss_abs
        else:
            realized_rr = avg_win if avg_win > 0 else 0.0

        # Expectancy (%) = (Win% * AvgWin) - (Loss% * |AvgLoss|)
        win_prob = n_wins / n_total
        loss_prob = n_losses / n_total
        expectancy = (win_prob * avg_win) - (loss_prob * avg_loss_abs)

        gross_profit = float(np.sum(wins)) if n_wins > 0 else 0.0
        gross_loss_abs = float(np.abs(np.sum(losses))) if n_losses > 0 else 0.0
        profit_factor = (gross_profit / gross_loss_abs) if gross_loss_abs > 1e-6 else (99.9 if gross_profit > 0 else 0.0)

        metrics_by_horizon[h] = {
            "horizon": f"T+{h}",
            "total_trades": int(n_total),
            "win_trades": int(n_wins),
            "loss_trades": int(n_losses),
            "win_rate_pct": round(float(win_rate), 2),
            "tp1_hit_rate_pct": round(float(tp1_rate), 2),
            "tp2_hit_rate_pct": round(float(tp2_rate), 2),
            "sl_hit_rate_pct": round(float(sl_rate), 2),
            "avg_realized_return_pct": round(float(np.mean(realized_rets)), 2),
            "avg_hold_return_pct": round(float(np.mean(hold_rets)), 2),
            "median_return_pct": round(float(np.median(realized_rets)), 2),
            "avg_mfe_pct": round(float(np.mean(mfe_vals)), 2),
            "avg_mae_pct": round(float(np.mean(mae_vals)), 2),
            "avg_win_pct": round(float(avg_win), 2),
            "avg_loss_pct": round(float(-avg_loss_abs), 2),
            "realized_rr": round(float(realized_rr), 2),
            "expectancy_pct": round(float(expectancy), 2),
            "profit_factor": round(float(profit_factor), 2),
        }

    return metrics_by_horizon


def run_portfolio_backtest(
    data_dir: Path = DATA_DIR,
    symbols: Optional[Sequence[str]] = None,
    target_signals: Sequence[str] = DEFAULT_TARGET_SIGNALS,
    stop_loss_pct: float = 5.0,
    take_profit_1: float = 7.0,
    take_profit_2: float = 15.0,
    horizons: Sequence[int] = DEFAULT_HORIZONS,
    require_rs_positive: bool = True,
    min_avg_volume: float = 150_000.0,
    max_bars_per_symbol: int = 300,
    max_symbols: int = 200,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
) -> pd.DataFrame:
    """
    Chạy Backtest trên danh mục nhiều cổ phiếu (hoặc toàn thị trường lọc thanh khoản)
    để thống kê xác suất mẫu lớn (Law of Large Numbers).
    """
    benchmark_df = load_benchmark_data(data_dir=data_dir)
    if benchmark_df is not None and len(benchmark_df) > max_bars_per_symbol + 260:
        benchmark_df = benchmark_df.iloc[-(max_bars_per_symbol + 260) :].reset_index(drop=True)

    symbols_map = scan_available_symbols(data_dir)
    if not symbols_map:
        return pd.DataFrame()

    excluded = {c.upper() for c in BENCHMARK_CANDIDATES} | {"VNINDEX", "VN30", "HNXINDEX", "UPCOMINDEX"}

    if symbols:
        target_syms = [s.upper().strip() for s in symbols if s.upper().strip() in symbols_map]
        stock_items = [(s, symbols_map[s]) for s in target_syms]
    else:
        stock_items = [
            (sym, path)
            for sym, path in symbols_map.items()
            if sym not in excluded and len(sym) == 3 and sym.isalpha()
        ]

    all_trades: List[pd.DataFrame] = []
    total = len(stock_items)
    evaluated_liquid = 0

    for idx, (sym, path) in enumerate(stock_items, start=1):
        if progress_callback is not None and (idx % 30 == 0 or idx == total or idx == 1):
            progress_callback(idx, total, sym)

        df = load_stock_data(path, data_dir=data_dir, max_bars=max_bars_per_symbol, include_orderflow=False)
        if df is None or len(df) < 60:
            continue

        avg_vol_20 = float(df["volume"].iloc[-20:].mean())
        if avg_vol_20 < min_avg_volume:
            continue

        trades_sym = backtest_single_symbol(
            df=df,
            target_signals=target_signals,
            stop_loss_pct=stop_loss_pct,
            take_profit_1=take_profit_1,
            take_profit_2=take_profit_2,
            horizons=horizons,
            symbol=sym,
            require_rs_positive=require_rs_positive,
            benchmark_df=benchmark_df,
            data_dir=data_dir,
        )
        if not trades_sym.empty:
            all_trades.append(trades_sym)

        evaluated_liquid += 1
        if max_symbols > 0 and evaluated_liquid >= max_symbols:
            break

    if not all_trades:
        return pd.DataFrame()

    combined = pd.concat(all_trades, ignore_index=True)
    combined = combined.sort_values(["Ngày Tín Hiệu", "Mansfield RS"], ascending=[False, False]).reset_index(drop=True)
    return combined
