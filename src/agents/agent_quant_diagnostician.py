"""
==============================================================================
AGENT 1: QUANTITATIVE DIAGNOSTICIAN (LÕI CHẨN ĐOÁN THUẦN SỐ HỌC)
Dự án: Kiemcom_chungkhoan
Vai trò: Bóc tách, tính toán và trích xuất Fact Sheet định lượng sạch 100%,
         tuyệt đối không chứa câu từ cảm tính hay nhận định chủ quan.
==============================================================================
"""

from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd
from src.agents.base_agent import BaseAgent
from src.risk_manager import suggest_sl_from_vsa


class QuantDiagnostician(BaseAgent):
    """
    Agent 1: Động cơ Chẩn đoán Định lượng thuần túy (Pure Quantitative Engine).
    Nhiệm vụ:
    - Quét vi mô dữ liệu giá và khối lượng trên chu kỳ lookback_bars (5 hoặc 20 phiên).
    - Trích xuất toàn bộ phiên nổ Vol dị biệt (Shock Vol), phiên cạn cung (Dry-up Vol).
    - Thống kê các nhãn VSA, chỉ số xu hướng, MA20/MA50/MA200, Mansfield RS, CVD,
      và dòng tiền Nước ngoài.
    - Xuất Fact Sheet định dạng Dict/JSON cấu trúc chuẩn.
    """

    def __init__(self) -> None:
        super().__init__(
            name="QuantDiagnostician",
            role="Chẩn đoán Số liệu & Trích xuất Fact Sheet Định Lượng",
        )

    def extract_fact_sheet(
        self,
        df: pd.DataFrame,
        symbol: str,
        lookback_bars: int = 20,
        as_of_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Trích xuất Fact Sheet định lượng hoàn toàn động theo symbol, mốc as_of_date và lookback_bars.
        """
        if df is None or df.empty:
            return {"error": "DataFrame rỗng hoặc không hợp lệ"}

        work_df = df.copy()

        # Lọc theo as_of_date nếu có (hỗ trợ Replay quá khứ)
        if as_of_date:
            try:
                target_dt = pd.to_datetime(as_of_date)
                work_df["_dt_temp"] = pd.to_datetime(work_df["date"])
                work_df = work_df[work_df["_dt_temp"] <= target_dt].drop(columns=["_dt_temp"])
            except Exception:
                pass

        if work_df.empty:
            return {"error": f"Không có dữ liệu trước mốc {as_of_date}"}

        n_bars = len(work_df)
        actual_lookback = min(n_bars, max(2, lookback_bars))
        sub_df = work_df.tail(actual_lookback).copy()

        # Tính toán các cột nếu chưa có sẵn
        if "spread" not in sub_df.columns:
            sub_df["spread"] = (sub_df["high"] - sub_df["low"]).abs()
        if "close_pos" not in sub_df.columns:
            sub_spread = (sub_df["high"] - sub_df["low"]).abs().replace(0, 1e-4)
            sub_df["close_pos"] = (sub_df["close"] - sub_df["low"]) / sub_spread

        # ---------------------------------------------------------------------
        # 1. SỰ KIỆN DỊ BIỆT: SHOCK VOL BARS (vol_ratio >= 1.5x)
        # ---------------------------------------------------------------------
        shock_vol_bars: List[Dict[str, Any]] = []
        for idx in range(len(sub_df)):
            row = sub_df.iloc[idx]
            v_ratio = float(row.get("vol_ratio", 1.0))
            if v_ratio >= 1.5:
                # Tính toán hình học nến
                c_val = float(row["close"])
                o_val = float(row["open"])
                h_val = float(row["high"])
                l_val = float(row["low"])
                spread = max(h_val - l_val, 1e-4)
                
                # Tính % thay đổi so với phiên trước
                if idx > 0:
                    prev_c = float(sub_df.iloc[idx - 1]["close"])
                    pct_chg = ((c_val - prev_c) / max(prev_c, 1e-4)) * 100.0
                elif len(work_df) > actual_lookback:
                    prev_c = float(work_df.iloc[-(actual_lookback + 1)]["close"])
                    pct_chg = ((c_val - prev_c) / max(prev_c, 1e-4)) * 100.0
                else:
                    pct_chg = ((c_val - o_val) / max(o_val, 1e-4)) * 100.0

                upper_wick = max(0.0, h_val - max(c_val, o_val))
                lower_wick = max(0.0, min(c_val, o_val) - l_val)
                u_wick_pct = (upper_wick / spread) * 100.0
                l_wick_pct = (lower_wick / spread) * 100.0
                c_pos = float(row.get("close_pos", (c_val - l_val) / spread))
                if c_pos > 1.0:
                    c_pos = c_pos / 100.0

                shock_vol_bars.append({
                    "date": pd.to_datetime(row["date"]).strftime("%Y-%m-%d"),
                    "open": round(o_val, 2),
                    "close": round(c_val, 2),
                    "pct_change": round(pct_chg, 2),
                    "volume": int(row["volume"]),
                    "vol_ratio": round(v_ratio, 2),
                    "spread_ratio": round(float(row.get("spread_ratio", 1.0)), 2),
                    "close_pos": round(c_pos, 2),
                    "upper_wick_pct": round(u_wick_pct, 1),
                    "lower_wick_pct": round(l_wick_pct, 1),
                    "vsa_short": str(row.get("vsa_short", "")),
                    "bars_ago": len(sub_df) - 1 - idx,
                })

        # ---------------------------------------------------------------------
        # 2. SỰ KIỆN DỊ BIỆT: DRY-UP VOL BARS (vol_ratio <= 0.75x & spread_ratio <= 0.85x)
        # ---------------------------------------------------------------------
        dryup_vol_bars: List[Dict[str, Any]] = []
        for idx in range(len(sub_df)):
            row = sub_df.iloc[idx]
            v_ratio = float(row.get("vol_ratio", 1.0))
            s_ratio = float(row.get("spread_ratio", 1.0))
            if v_ratio <= 0.75 and s_ratio <= 0.85:
                c_val = float(row["close"])
                o_val = float(row["open"])
                h_val = float(row["high"])
                l_val = float(row["low"])
                spread = max(h_val - l_val, 1e-4)

                if idx > 0:
                    prev_c = float(sub_df.iloc[idx - 1]["close"])
                    pct_chg = ((c_val - prev_c) / max(prev_c, 1e-4)) * 100.0
                else:
                    pct_chg = ((c_val - o_val) / max(o_val, 1e-4)) * 100.0

                c_pos = float(row.get("close_pos", (c_val - l_val) / spread))
                if c_pos > 1.0:
                    c_pos = c_pos / 100.0

                dryup_vol_bars.append({
                    "date": pd.to_datetime(row["date"]).strftime("%Y-%m-%d"),
                    "close": round(c_val, 2),
                    "pct_change": round(pct_chg, 2),
                    "volume": int(row["volume"]),
                    "vol_ratio": round(v_ratio, 2),
                    "spread_ratio": round(s_ratio, 2),
                    "close_pos": round(c_pos, 2),
                    "vsa_short": str(row.get("vsa_short", "")),
                })

        # ---------------------------------------------------------------------
        # 3. DANH MỤC TÍN HIỆU VSA ĐÃ KÍCH HOẠT (KEY VSA SIGNALS)
        # ---------------------------------------------------------------------
        key_vsa_signals: List[Dict[str, Any]] = []
        n_sub = len(sub_df)
        for b_idx, (_, row) in enumerate(sub_df.iterrows()):
            sig_name = str(row.get("vsa_signal", "")).strip()
            sig_code = str(row.get("vsa_short", "")).strip()
            if sig_name or sig_code:
                key_vsa_signals.append({
                    "date": pd.to_datetime(row["date"]).strftime("%Y-%m-%d"),
                    "code": sig_code if sig_code else "VSA",
                    "signal_name": sig_name if sig_name else sig_code,
                    "open": round(float(row.get("open", row["close"])), 2),
                    "high": round(float(row.get("high", row["close"])), 2),
                    "low": round(float(row.get("low", row["close"])), 2),
                    "close": round(float(row["close"]), 2),
                    "vol_ratio": round(float(row.get("vol_ratio", 1.0)), 2),
                    "spread_ratio": round(float(row.get("spread_ratio", 1.0)), 2),
                    "bars_ago": n_sub - 1 - b_idx,
                })

        # ---------------------------------------------------------------------
        # 4. CHỈ SỐ XU HƯỚNG & KỸ THUẬT (TREND METRICS) & NẾN MỚI NHẤT (LAST BAR)
        # ---------------------------------------------------------------------
        last_row = sub_df.iloc[-1]
        current_price = round(float(last_row["close"]), 2)
        ma20 = round(float(last_row.get("ma20", 0.0)), 2)
        ma50 = round(float(last_row.get("ma50", 0.0)), 2)
        ma200 = round(float(last_row.get("ma200", 0.0)), 2)
        rolling_high_60 = round(float(last_row.get("rolling_high_60", current_price)), 2)

        # Trích xuất chi tiết hình học nến mới nhất (last_bar)
        lb_close = current_price
        lb_open = round(float(last_row["open"]), 2)
        lb_high = round(float(last_row["high"]), 2)
        lb_low = round(float(last_row["low"]), 2)
        lb_spread = max(lb_high - lb_low, 1e-4)

        if len(sub_df) > 1:
            lb_prev_c = float(sub_df.iloc[-2]["close"])
            lb_pct_chg = ((lb_close - lb_prev_c) / max(lb_prev_c, 1e-4)) * 100.0
        else:
            lb_pct_chg = ((lb_close - lb_open) / max(lb_open, 1e-4)) * 100.0

        lb_u_wick = max(0.0, lb_high - max(lb_close, lb_open))
        lb_l_wick = max(0.0, min(lb_close, lb_open) - lb_low)
        lb_u_wick_pct = (lb_u_wick / lb_spread) * 100.0
        lb_l_wick_pct = (lb_l_wick / lb_spread) * 100.0
        lb_c_pos = float(last_row.get("close_pos", (lb_close - lb_low) / lb_spread))
        if lb_c_pos > 1.0:
            lb_c_pos = lb_c_pos / 100.0

        last_bar = {
            "date": pd.to_datetime(last_row["date"]).strftime("%Y-%m-%d"),
            "open": lb_open,
            "high": lb_high,
            "low": lb_low,
            "close": lb_close,
            "pct_change": round(lb_pct_chg, 2),
            "volume": int(last_row["volume"]),
            "vol_ratio": round(float(last_row.get("vol_ratio", 1.0) or 1.0), 2),
            "spread_ratio": round(float(last_row.get("spread_ratio", 1.0) or 1.0), 2),
            "close_pos": round(lb_c_pos, 2),
            "upper_wick_pct": round(lb_u_wick_pct, 1),
            "lower_wick_pct": round(lb_l_wick_pct, 1),
            "vsa_short": str(last_row.get("vsa_short", "") or "").strip(),
            "vsa_signal": str(last_row.get("vsa_signal", "") or "").strip(),
        }

        dist_to_h60_pct = round(((current_price - rolling_high_60) / max(rolling_high_60, 1e-4)) * 100.0, 2)
        mansfield_rs = round(float(last_row.get("mansfield_rs", 0.0)), 2)
        rs_status = str(last_row.get("rs_status", "N/A"))
        rs_category = str(last_row.get("rs_category", "N/A"))
        rs_slope = round(float(last_row.get("rs_slope", 0.0)), 2)

        # Tính tổng khối ngoại mua ròng trong chu kỳ
        foreign_net_val_period = 0.0
        if "foreign_net_val" in sub_df.columns:
            foreign_net_val_period = float(sub_df["foreign_net_val"].fillna(0).sum())
        elif "foreign_buy_val" in sub_df.columns and "foreign_sell_val" in sub_df.columns:
            foreign_net_val_period = float((sub_df["foreign_buy_val"].fillna(0) - sub_df["foreign_sell_val"].fillna(0)).sum())

        foreign_net_vol_period = 0.0
        if "foreign_net" in sub_df.columns:
            foreign_net_vol_period = float(sub_df["foreign_net"].fillna(0).sum())
        elif "foreign_buy" in sub_df.columns and "foreign_sell" in sub_df.columns:
            foreign_net_vol_period = float((sub_df["foreign_buy"].fillna(0) - sub_df["foreign_sell"].fillna(0)).sum())

        # Chuẩn hóa biến foreign_net_val_billion và câu chữ khối ngoại theo các ngưỡng
        foreign_val_billion = round(foreign_net_val_period / 1e9, 2)
        fn_shares = foreign_net_vol_period

        # Nhận diện dòng tiền ngoại đảo chiều ngắn hạn:
        # Nếu lũy kế 20 phiên Khối ngoại bán ròng, NHƯNG 2-3 phiên gần nhất mua ròng > 10 tỷ/phiên
        foreign_recent_buy_reversal = False
        if foreign_val_billion < 0 and len(sub_df) >= 2:
            recent_sub = sub_df.tail(3)
            recent_vals_ty = []
            for _, r in recent_sub.iterrows():
                v = 0.0
                if "foreign_net_val" in r and pd.notna(r["foreign_net_val"]):
                    v = float(r["foreign_net_val"])
                elif "foreign_buy_val" in r and "foreign_sell_val" in r:
                    v = float(r.get("foreign_buy_val", 0.0) or 0.0) - float(r.get("foreign_sell_val", 0.0) or 0.0)
                recent_vals_ty.append(v / 1e9)

            if len(recent_vals_ty) >= 2:
                last_2 = recent_vals_ty[-2:]
                if (all(x > 0 for x in last_2) and any(x >= 10.0 for x in last_2)) or all(x >= 10.0 for x in last_2) or (len(recent_vals_ty) == 3 and all(x > 0 for x in recent_vals_ty) and any(x >= 10.0 for x in recent_vals_ty)):
                    foreign_recent_buy_reversal = True

        if abs(foreign_val_billion) < 2.0:
            foreign_val_str = f"Dòng tiền Khối ngoại giao dịch trung tính / không đáng kể ({foreign_val_billion:+.2f} tỷ VNĐ), tác động không lớn đến xu hướng giá."
        elif foreign_val_billion <= -5.0:
            foreign_val_str = f"Khối ngoại bán ròng gây sức ép: {abs(foreign_val_billion):.2f} tỷ VNĐ ({abs(fn_shares):,.0f} CP)"
        elif foreign_val_billion >= 5.0:
            foreign_val_str = f"Khối ngoại mua ròng tích cực: +{foreign_val_billion:.2f} tỷ VNĐ (+{fn_shares:,.0f} CP)"
        elif foreign_val_billion < 0:
            foreign_val_str = f"Khối ngoại bán ròng nhẹ: {abs(foreign_val_billion):.2f} tỷ VNĐ ({abs(fn_shares):,.0f} CP)"
        else:
            foreign_val_str = f"Khối ngoại mua ròng nhẹ: +{foreign_val_billion:.2f} tỷ VNĐ (+{fn_shares:,.0f} CP)"

        high_20 = float(last_row.get("high_20", 0.0) or 0.0)
        high_60 = float(last_row.get("high_60", rolling_high_60) or 0.0)
        high_250 = float(last_row.get("high_250", 0.0) or 0.0)
        low_250 = float(last_row.get("low_250", 0.0) or 0.0)
        dist_high_20_pct = float(last_row.get("dist_high_20_pct", 0.0) or 0.0)
        dist_high_60_pct = float(last_row.get("dist_high_60_pct", dist_to_h60_pct) or 0.0)
        dist_high_52w_pct = float(last_row.get("dist_high_52w_pct", 0.0) or 0.0)
        dist_low_52w_pct = float(last_row.get("dist_low_52w_pct", 0.0) or 0.0)
        range_pos_52w = float(last_row.get("range_pos_52w", 50.0) or 50.0)
        is_breakout_20 = bool(last_row.get("is_breakout_20", False))
        is_breakout_60 = bool(last_row.get("is_breakout_60", False))
        is_breakout_52w = bool(last_row.get("is_breakout_52w", False))
        is_breakdown_52w = bool(last_row.get("is_breakdown_52w", False))

        # Bộ quy tắc 3-Check Cạn Cung & Phiếu Phủ Quyết (Veto Rule)
        supply_3check: Dict[str, Any] = {}
        try:
            from src.vsa_engine import evaluate_supply_exhaustion_3check
            supply_3check = evaluate_supply_exhaustion_3check(work_df, lookback=15)
        except Exception:
            supply_3check = {}

        # Định lượng cấu trúc Tạo Đáy 2 Sớm (Higher Low Divergence vs VN-Index)
        is_higher_low = False
        is_hl_divergence = False
        try:
            from config import DATA_DIR, DEFAULT_BENCHMARK
            from src.data_loader import load_benchmark_data
            from src.resilient_scanner import ResilientMarketScanner
            b_df = load_benchmark_data(data_dir=DATA_DIR, benchmark_symbol=DEFAULT_BENCHMARK)
            if b_df is not None and not b_df.empty:
                if as_of_date:
                    b_df = b_df[b_df["date"] <= str(as_of_date)].copy()
                is_hl_divergence, is_s_hl, is_v_ll = ResilientMarketScanner.detect_higher_low_divergence(work_df, b_df, lookback=20)
                is_internal_hl = ResilientMarketScanner.check_higher_low(work_df, lookback=40)
                is_higher_low = bool(is_hl_divergence or is_internal_hl)
            else:
                from src.resilient_scanner import ResilientMarketScanner
                is_higher_low = ResilientMarketScanner.check_higher_low(work_df, lookback=40)
        except Exception:
            is_higher_low = False

        trend_metrics = {
            "current_price": current_price,
            "ma20": ma20,
            "ma50": ma50,
            "ma200": ma200,
            "above_ma20": bool(current_price >= ma20 if ma20 > 0 else True),
            "above_ma50": bool(current_price >= ma50 if ma50 > 0 else True),
            "above_ma200": bool(current_price >= ma200 if ma200 > 0 else True),
            "is_higher_low": is_higher_low,
            "is_hl_divergence": is_hl_divergence,
            "mansfield_rs": mansfield_rs,
            "rs_status": rs_status,
            "rs_category": rs_category,
            "rs_slope": rs_slope,
            "rolling_high_60": rolling_high_60,
            "distance_to_high_60_pct": dist_to_h60_pct,
            "high_20": round(high_20, 2),
            "high_60": round(high_60, 2),
            "high_52w": round(high_250, 2),
            "low_52w": round(low_250, 2),
            "dist_high_20_pct": round(dist_high_20_pct, 2),
            "dist_high_60_pct": round(dist_high_60_pct, 2),
            "dist_high_52w_pct": round(dist_high_52w_pct, 2),
            "dist_low_52w_pct": round(dist_low_52w_pct, 2),
            "range_pos_52w": round(range_pos_52w, 1),
            "is_breakout_20": is_breakout_20,
            "is_breakout_60": is_breakout_60,
            "is_breakout_52w": is_breakout_52w,
            "is_breakdown_52w": is_breakdown_52w,
            "foreign_net_val_cum_period": round(foreign_net_val_period, 0),
            "foreign_net_val_billion": foreign_val_billion,
            "foreign_net_vol_shares": fn_shares,
            "foreign_recent_buy_reversal": foreign_recent_buy_reversal,
            "foreign_net_val_str": foreign_val_str,
            "foreign_net_vol_str": f"{fn_shares:+,.0f} CP",
            "cvd_divergence": str(last_row.get("cvd_divergence", "Không có")),
        }

        # ---------------------------------------------------------------------
        # 5. CẤU TRÚC BIẾN ĐỘNG CHU KỲ (STRUCTURE METRICS)
        # ---------------------------------------------------------------------
        start_row = sub_df.iloc[0]
        start_date = pd.to_datetime(start_row["date"]).strftime("%Y-%m-%d")
        end_date = pd.to_datetime(last_row["date"]).strftime("%Y-%m-%d")
        start_price = round(float(start_row["open"]), 2)
        end_price = current_price
        net_pct_change = round(((end_price - start_price) / max(start_price, 1e-4)) * 100.0, 2)

        high_max = round(float(sub_df["high"].max()), 2)
        low_min = round(float(sub_df["low"].min()), 2)
        amp_pct = round(((high_max - low_min) / max(low_min, 1e-4)) * 100.0, 2)

        prev_close_series = sub_df["close"].shift(1)
        if len(work_df) > actual_lookback:
            prev_close_series.iloc[0] = float(work_df.iloc[-(actual_lookback + 1)]["close"])
        else:
            prev_close_series.iloc[0] = float(sub_df.iloc[0]["open"])
        daily_diff = sub_df["close"] - prev_close_series
        up_bars = int((daily_diff > 1e-6).sum())
        down_bars = int((daily_diff < -1e-6).sum())
        flat_bars = int((daily_diff.abs() <= 1e-6).sum())
        avg_vol_ratio = round(float(sub_df.get("vol_ratio", pd.Series([1.0])).mean()), 2)

        structure_metrics = {
            "symbol": symbol,
            "lookback_bars": actual_lookback,
            "start_date": start_date,
            "end_date": end_date,
            "start_price": start_price,
            "end_price": end_price,
            "net_pct_change": net_pct_change,
            "high_max": high_max,
            "low_min": low_min,
            "amplitude_pct": amp_pct,
            "up_bars_count": up_bars,
            "down_bars_count": down_bars,
            "flat_bars_count": flat_bars,
            "avg_vol_ratio": avg_vol_ratio,
        }

        # ---------------------------------------------------------------------
        # 6. DÒNG TIỀN 5 PHIÊN GẦN NHẤT (DAILY FLOW TIMELINE)
        # ---------------------------------------------------------------------
        flow_sub = sub_df.tail(min(len(sub_df), 5))
        daily_flow_timeline: List[Dict[str, Any]] = []
        for _, r in flow_sub.iterrows():
            if "foreign_net_val" in r and pd.notna(r.get("foreign_net_val")):
                f_val = float(r.get("foreign_net_val", 0.0) or 0.0)
            elif "foreign_buy_val" in r and "foreign_sell_val" in r:
                f_val = float(r.get("foreign_buy_val", 0.0) or 0.0) - float(r.get("foreign_sell_val", 0.0) or 0.0)
            else:
                f_val = 0.0

            vol_delta = int(round(float(r.get("volume_delta", 0.0) or 0.0), 0))
            cvd_div = str(r.get("cvd_divergence", "Bình thường") or "Bình thường").strip()
            if not cvd_div or cvd_div.lower() in ("nan", "none", "không có", ""):
                cvd_div = "Bình thường"

            daily_flow_timeline.append({
                "date": pd.to_datetime(r["date"]).strftime("%Y-%m-%d"),
                "close": round(float(r["close"]), 2),
                "vol_ratio": round(float(r.get("vol_ratio", 1.0) or 1.0), 2),
                "foreign_net_val_ty": round(f_val / 1e9, 2),
                "volume_delta": vol_delta,
                "cvd_divergence": cvd_div,
                "mansfield_rs": round(float(r.get("mansfield_rs", 0.0) or 0.0), 2),
            })

        # ---------------------------------------------------------------------
        # 7. RISK METRICS & THAM SỐ GIAO DỊCH ĐỒNG BỘ VỚI RISK MANAGER & UI
        # ---------------------------------------------------------------------
        sl_dict = suggest_sl_from_vsa(work_df, entry_price=current_price, max_sl_pct=8.0)
        # Unified Parameter Protocol: Khóa cứng R:R theo entry_price
        suggested_sl = round(float(sl_dict.get("suggested_sl", current_price * 0.95)), 2)
        sl_pct = round(float(sl_dict.get("sl_pct", 5.0)), 2)
        risk = max(current_price - suggested_sl, 0.01)
        tp1_price = round(current_price + 2.0 * risk, 2)
        tp1_pct = round(((tp1_price - current_price) / max(current_price, 1e-4)) * 100.0, 2)
        tp2_price = round(current_price + 3.0 * risk, 2)
        tp2_pct = round(((tp2_price - current_price) / max(current_price, 1e-4)) * 100.0, 2)
        rr_tp1 = round(abs(tp1_price - current_price) / risk, 1)
        rr_tp2 = round(abs(tp2_price - current_price) / risk, 1)
        rr_ratio = rr_tp1

        buy_zone_high = round(current_price * 0.995, 2)
        buy_zone_low = max(round(suggested_sl + 0.1, 2), round(current_price * 0.985, 2))
        if buy_zone_low > buy_zone_high:
            buy_zone_low = round(min(buy_zone_high, suggested_sl + max(0.01, (buy_zone_high - suggested_sl) * 0.5)), 2)

        risk_metrics = {
            "entry_price": current_price,
            "buy_zone_low": buy_zone_low,
            "buy_zone_high": buy_zone_high,
            "buy_zone": f"{buy_zone_low:,.2f} – {buy_zone_high:,.2f}",
            "suggested_sl": suggested_sl,
            "sl_pct": sl_pct,
            "risk_unit": round(risk, 2),
            "tp1_price": tp1_price,
            "tp1_pct": tp1_pct,
            "tp2_price": tp2_price,
            "tp2_pct": tp2_pct,
            "rr_tp1": rr_tp1,
            "rr_tp2": rr_tp2,
            "rr_ratio": rr_ratio,
            "rr_str": f"{rr_tp1} : 1",
            "reference_type": sl_dict.get("reference_type", "Đáy kỹ thuật"),
            "reference_date": sl_dict.get("reference_date", "—"),
            "reference_low": sl_dict.get("reference_low", suggested_sl),
            "capped_at_max": sl_dict.get("capped_at_max", False),
        }

        # Confluence Score & Khuyến nghị đồng bộ từ signal_generator
        confluence_score = 50
        ui_action = ""
        next_session_triggers: Dict[str, Any] = {}
        try:
            from src.signal_generator import (
                generate_stock_recommendation,
                generate_next_session_triggers,
            )
            rec_sig = generate_stock_recommendation(work_df, symbol)
            confluence_score = int(rec_sig.get("score", 50))
            ui_action = str(rec_sig.get("action", ""))
            next_session_triggers = generate_next_session_triggers(
                work_df,
                symbol,
                current_rec=ui_action,
                risk_metrics=risk_metrics,
            )
            # Đồng bộ Buy Zone với Next-Session Action Triggers (không chạm ngay close_now khi chờ xác nhận)
            pb_t = next_session_triggers.get("pullback_trigger", {})
            bo_t = next_session_triggers.get("breakout_trigger", {})
            if not next_session_triggers.get("is_defensive", False):
                z_lo = pb_t.get("zone_low")
                z_hi = pb_t.get("zone_high")
                if z_lo is not None and z_hi is not None and float(z_hi) < current_price:
                    bz_lo = max(round(suggested_sl + 0.1, 2), round(float(z_lo), 2))
                    bz_hi = round(float(z_hi), 2)
                    if bz_lo <= bz_hi < current_price:
                        risk_metrics["buy_zone_low"] = bz_lo
                        risk_metrics["buy_zone_high"] = bz_hi
                        risk_metrics["buy_zone"] = f"{bz_lo:,.2f} – {bz_hi:,.2f}"
                elif bo_t.get("price") and float(bo_t["price"]) > current_price:
                    risk_metrics["breakout_trigger_price"] = round(float(bo_t["price"]), 2)
        except Exception:
            pass

        return {
            "symbol": symbol,
            "lookback_bars": actual_lookback,
            "as_of_date": as_of_date if as_of_date else end_date,
            "last_bar": last_bar,
            "structure_metrics": structure_metrics,
            "shock_vol_bars": shock_vol_bars,
            "dryup_vol_bars": dryup_vol_bars,
            "key_vsa_signals": key_vsa_signals,
            "trend_metrics": trend_metrics,
            "daily_flow_timeline": daily_flow_timeline,
            "risk_metrics": risk_metrics,
            "confluence_score": confluence_score,
            "ui_action": ui_action,
            "is_higher_low": is_higher_low,
            "is_hl_divergence": is_hl_divergence,
            "supply_exhaustion_3check": supply_3check,
            "next_session_triggers": next_session_triggers,
        }

    def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Giao tiếp chuẩn hóa: nhận df, symbol, lookback_bars, as_of_date.
        """
        df = input_data.get("df")
        symbol = input_data.get("symbol", "CP")
        lookback = int(input_data.get("lookback_bars", 20))
        as_of_date = input_data.get("as_of_date")

        fact_sheet = self.extract_fact_sheet(
            df=df,
            symbol=symbol,
            lookback_bars=lookback,
            as_of_date=as_of_date,
        )

        return {
            "status": "success" if "error" not in fact_sheet else "error",
            "agent": self.name,
            "role": self.role,
            "fact_sheet": fact_sheet,
        }

