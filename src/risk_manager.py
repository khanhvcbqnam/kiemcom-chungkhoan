from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd


def suggest_sl_from_vsa(
    df: pd.DataFrame,
    entry_price: Optional[float] = None,
    max_sl_pct: float = 8.0,
    min_sl_pct: float = 1.5,
    buffer_pct: float = 0.4,
) -> Dict[str, Any]:
    """
    Tự động dò đáy cây nến 'LPS (Sau SOS)' gần nhất (hoặc nến SOS / Test Cung / đáy Swing 5 phiên)
    để gợi ý mức giá cắt lỗ kỹ thuật (Stop Loss) hợp lý, khống chế tối đa không quá -8.0%.

    Trả về dict gồm:
    - suggested_sl: Giá cắt lỗ gợi ý (cùng đơn vị với cột close trong df, thường là nghìn VNĐ)
    - sl_pct: Khoảng cách cắt lỗ (%) so với entry_price
    - reference_type: Nguồn tham chiếu kỹ thuật ('Đáy nến LPS (Sau SOS)', 'Đáy Swing 5 phiên'...)
    - reference_date: Ngày của nến tham chiếu
    - reference_low: Giá thấp nhất của nến tham chiếu
    - capped_at_max: True nếu đáy kỹ thuật sâu hơn -8% và đã được khống chế về trần -8%
    """
    if df is None or df.empty:
        fallback_entry = float(entry_price) if entry_price and entry_price > 0 else 20.0
        sl_val = round(fallback_entry * 0.95, 2)
        return {
            "suggested_sl": sl_val,
            "sl_pct": 5.0,
            "reference_type": "Mặc định (-5.0%)",
            "reference_date": "—",
            "reference_low": sl_val,
            "capped_at_max": False,
        }

    last_close = float(df["close"].iloc[-1])
    eff_entry = float(entry_price) if (entry_price is not None and entry_price > 0) else last_close

    recent_10 = df.tail(10).copy()
    recent_5 = df.tail(5).copy()

    ref_low: Optional[float] = None
    ref_date: str = "—"
    ref_type: str = ""

    # 1. Ưu tiên tìm cây nến 'LPS (Sau SOS)' gần nhất trong 10 phiên gần đây
    if "vsa_signal" in recent_10.columns:
        lps_rows = recent_10[recent_10["vsa_signal"] == "LPS (Sau SOS)"]
        if not lps_rows.empty:
            target_row = lps_rows.iloc[-1]
            candidate_low = float(target_row["low"])
            if candidate_low < eff_entry:
                ref_low = candidate_low
                ref_date = pd.to_datetime(target_row["date"]).strftime("%Y-%m-%d")
                ref_type = f"Đáy nến LPS (Sau SOS) ngày {ref_date}"

        # 2. Nếu không có LPS, kiểm tra nến 'Test Cung' hoặc 'SOS / Breakout' gần nhất trong 6 phiên
        if ref_low is None:
             recent_6 = recent_10.tail(6)
             tc_sos_rows = recent_6[recent_6["vsa_signal"].isin(["Test Cung", "SOS / Breakout"])]
             if not tc_sos_rows.empty:
                 target_row = tc_sos_rows.iloc[-1]
                 candidate_low = float(target_row["low"])
                 if candidate_low < eff_entry:
                     sig_name = str(target_row["vsa_signal"])
                     ref_low = candidate_low
                     ref_date = pd.to_datetime(target_row["date"]).strftime("%Y-%m-%d")
                     ref_type = f"Đáy nến {sig_name} ngày {ref_date}"

    # 3. Nếu chưa có hoặc đáy nến VSA cao hơn giá mua, dùng đáy Swing 5 phiên gần nhất
    if ref_low is None or ref_low >= eff_entry:
        min_idx = recent_5["low"].idxmin()
        swing_row = recent_5.loc[min_idx]
        ref_low = float(swing_row["low"])
        ref_date = pd.to_datetime(swing_row["date"]).strftime("%Y-%m-%d")
        ref_type = f"Đáy Swing 5 phiên ({ref_date})"

    # Trừ thêm biên độ đệm an toàn (buffer_pct, mặc định 0.4%) dưới đáy nến tham chiếu
    raw_sl = ref_low * (1.0 - buffer_pct / 100.0)

    # Nếu giá mua đúng ngay tại đáy (khoảng cách SL quá hẹp < min_sl_pct), đặt tối thiểu min_sl_pct (hoặc 4.0%)
    raw_dist_pct = ((eff_entry - raw_sl) / max(eff_entry, 1e-6)) * 100.0
    if raw_dist_pct < min_sl_pct:
        raw_sl = eff_entry * (1.0 - max(3.5, min_sl_pct) / 100.0)
        raw_dist_pct = ((eff_entry - raw_sl) / max(eff_entry, 1e-6)) * 100.0
        ref_type = f"{ref_type} + Đệm tối thiểu"

    # Khống chế khoảng cách cắt lỗ tối đa không vượt quá max_sl_pct (mặc định -8.0%)
    max_allowed_sl_floor = eff_entry * (1.0 - abs(max_sl_pct) / 100.0)
    capped_at_max = False
    if raw_sl < max_allowed_sl_floor:
        final_sl = max_allowed_sl_floor
        final_sl_pct = abs(max_sl_pct)
        capped_at_max = True
        ref_type = f"Trần cắt lỗ tối đa -{abs(max_sl_pct):.1f}% (Đáy kỹ thuật quá xa)"
    else:
        final_sl = raw_sl
        final_sl_pct = raw_dist_pct

    return {
        "suggested_sl": round(float(final_sl), 2),
        "sl_pct": round(float(final_sl_pct), 2),
        "reference_type": ref_type,
        "reference_date": ref_date,
        "reference_low": round(float(ref_low), 2),
        "capped_at_max": capped_at_max,
    }


def calculate_position_size(
    nav: float,
    risk_per_trade_pct: float = 1.5,
    entry_price: float = 0.0,
    stop_loss_price: float = 0.0,
    max_portfolio_alloc_pct: float = 25.0,
    lot_size: int = 100,
    rr_tp1: float = 2.0,
    rr_tp2: float = 3.0,
) -> Dict[str, Any]:
    """
    Tính toán quy mô vị thế giải ngân (Position Sizing) và kế hoạch quản trị rủi ro:
    - Tính khối lượng cổ phiếu lô chẵn `lot_size` (mặc định 100 CP) theo công thức Fixed Fractional Risk:
      Khối lượng tối ưu = (NAV * % Rủi ro) / (Giá Mua - Giá Cắt Lỗ).
    - Khống chế trần phân bổ danh mục tối đa cho 1 mã (`max_portfolio_alloc_pct`, mặc định 25% NAV).
    - Tự động chuẩn hóa đơn vị giá (nếu `entry_price < 1000` hiểu là đơn vị nghìn VNĐ/CP chuẩn FireAnt;
      nếu `>= 1000` hiểu là VNĐ/CP).
    - Tự động tính các mốc chốt lời theo tỷ lệ Risk:Reward chuẩn:
      + TP1 (R:R = 1:2) và số tiền lãi kỳ vọng (VNĐ)
      + TP2 (R:R = 1:3) và số tiền lãi kỳ vọng (VNĐ)
    - Trả về kèm Bảng kế hoạch giải ngân & chốt lời 4 bước (`execution_plan`).
    """
    if nav <= 0 or entry_price <= 0 or stop_loss_price <= 0 or stop_loss_price >= entry_price:
        return {
            "is_valid": False,
            "error_msg": "Giá cắt lỗ (Stop Loss) phải nhỏ hơn Giá vào lệnh (Entry Price) và lớn hơn 0.",
            "recommended_shares": 0,
            "position_value_vnd": 0.0,
            "portfolio_alloc_pct": 0.0,
            "max_risk_allowed_vnd": 0.0,
            "actual_risk_vnd": 0.0,
            "actual_risk_nav_pct": 0.0,
            "sl_pct": 0.0,
            "rr_tp1": rr_tp1,
            "rr_tp2": rr_tp2,
            "tp1_price": 0.0,
            "tp1_pct": 0.0,
            "tp1_profit_vnd": 0.0,
            "tp2_price": 0.0,
            "tp2_pct": 0.0,
            "tp2_profit_vnd": 0.0,
            "blended_profit_vnd": 0.0,
            "is_capped_by_alloc": False,
            "execution_plan": [],
        }

    # Hệ số quy đổi sang VNĐ: Dữ liệu FireAnt lưu giá theo đơn vị Nghìn VNĐ (ví dụ 28.5 = 28,500 VNĐ)
    price_multiplier = 1000.0 if entry_price < 1000.0 else 1.0
    entry_vnd = entry_price * price_multiplier
    sl_vnd = stop_loss_price * price_multiplier

    risk_per_share_unit = entry_price - stop_loss_price
    risk_per_share_vnd = entry_vnd - sl_vnd
    sl_pct = (risk_per_share_unit / entry_price) * 100.0

    # 1. Số tiền rủi ro tối đa cho phép trên toàn tài khoản (VNĐ)
    max_risk_allowed_vnd = nav * (risk_per_trade_pct / 100.0)
    raw_shares_by_risk = max_risk_allowed_vnd / max(risk_per_share_vnd, 1.0)

    # 2. Trần phân bổ vốn tối đa cho 1 cổ phiếu (Position Cap, mặc định 25% NAV)
    max_alloc_vnd = nav * (max_portfolio_alloc_pct / 100.0)
    raw_shares_by_cap = max_alloc_vnd / max(entry_vnd, 1.0)

    is_capped_by_alloc = raw_shares_by_cap < raw_shares_by_risk
    raw_optimal_shares = min(raw_shares_by_risk, raw_shares_by_cap)

    # Làm tròn xuống theo lô giao dịch chuẩn HOSE/HNX (lot_size = 100 CP)
    lot = max(1, int(lot_size))
    recommended_shares = int(np.floor(raw_optimal_shares / lot) * lot)

    position_value_vnd = recommended_shares * entry_vnd
    portfolio_alloc_pct = (position_value_vnd / nav) * 100.0
    actual_risk_vnd = recommended_shares * risk_per_share_vnd
    actual_risk_nav_pct = (actual_risk_vnd / nav) * 100.0

    # 3. Tính các mốc Take Profit theo tỷ lệ Risk:Reward chuẩn (TP1 = 1:2, TP2 = 1:3)
    tp1_price = entry_price + rr_tp1 * risk_per_share_unit
    tp2_price = entry_price + rr_tp2 * risk_per_share_unit

    tp1_pct = ((tp1_price - entry_price) / entry_price) * 100.0
    tp2_pct = ((tp2_price - entry_price) / entry_price) * 100.0

    tp1_profit_vnd = recommended_shares * (tp1_price - entry_price) * price_multiplier
    tp2_profit_vnd = recommended_shares * (tp2_price - entry_price) * price_multiplier

    # Chia lô cho Kế hoạch Giải ngân 2 nhịp & Chốt lời 2 nhịp (đảm bảo bội số của 100 CP)
    half_lots = (recommended_shares // lot) // 2
    step1_shares = half_lots * lot if half_lots > 0 else recommended_shares
    step2_shares = recommended_shares - step1_shares

    tp1_sell_shares = step1_shares
    tp2_sell_shares = step2_shares

    tp1_realized_vnd = tp1_sell_shares * (tp1_price - entry_price) * price_multiplier
    tp2_realized_vnd = tp2_sell_shares * (tp2_price - entry_price) * price_multiplier
    blended_profit_vnd = tp1_realized_vnd + tp2_realized_vnd

    execution_plan: List[Dict[str, Any]] = [
        {
            "Bước Thực Hiện": "Bước 1: Mua Thăm Dò Tại Nền / Điểm LPS - Test Cung (50%)",
            "Mức Giá Thực Hiện": f"{entry_price:,.2f}",
            "Khối Lượng (CP)": f"{step1_shares:,}",
            "Giá Trị Giao Dịch (VNĐ)": f"{step1_shares * entry_vnd:,.0f} đ",
            "Lãi / Lỗ Dự Kiến (VNĐ)": f"Rủi ro tối đa: -{step1_shares * risk_per_share_vnd:,.0f} đ",
            "Kỷ Luật & Hành Động": (
                f"Giải ngân {step1_shares:,} CP khi xuất hiện nến cạn cung (LPS / Test Cung / No Supply). "
                f"Đặt sẵn lệnh dừng lỗ tại {stop_loss_price:,.2f} (-{sl_pct:.2f}%)."
            ),
        },
        {
            "Bước Thực Hiện": "Bước 2: Gia Tăng Đủ Vị Thế Khi Xác Nhận Dòng Tiền (50%)",
            "Mức Giá Thực Hiện": f"{entry_price:,.2f} – {entry_price * 1.015:,.2f}",
            "Khối Lượng (CP)": f"{step2_shares:,}",
            "Giá Trị Giao Dịch (VNĐ)": f"{step2_shares * entry_vnd:,.0f} đ",
            "Lãi / Lỗ Dự Kiến (VNĐ)": f"Tổng rủi ro: -{actual_risk_vnd:,.0f} đ ({actual_risk_nav_pct:.2f}% NAV)",
            "Kỷ Luật & Hành Động": (
                f"Mua đủ {recommended_shares:,} CP (chiếm {portfolio_alloc_pct:.1f}% NAV) khi giá vượt High phiên tín hiệu "
                f"hoặc bứt phá VCP Pivot với thanh khoản nổ."
            ),
        },
        {
            "Bước Thực Hiện": f"Bước 3: Chốt Lời 1/2 Vị Thế Tại TP1 (R:R = 1:{rr_tp1:.0f}) & Dời SL Hòa Vốn",
            "Mức Giá Thực Hiện": f"{tp1_price:,.2f} (+{tp1_pct:.2f}%)",
            "Khối Lượng (CP)": f"Bán {tp1_sell_shares:,}",
            "Giá Trị Giao Dịch (VNĐ)": f"{tp1_sell_shares * tp1_price * price_multiplier:,.0f} đ",
            "Lãi / Lỗ Dự Kiến (VNĐ)": f"+{tp1_realized_vnd:,.0f} đ (Nếu bán 100%: +{tp1_profit_vnd:,.0f} đ)",
            "Kỷ Luật & Hành Động": (
                f"Hiện thực hóa lợi nhuận {tp1_sell_shares:,} CP tại {tp1_price:,.2f}. "
                f"Nâng điểm dừng lỗ của {tp2_sell_shares:,} CP còn lại lên giá vốn {entry_price:,.2f} (Bất bại)."
            ),
        },
        {
            "Bước Thực Hiện": f"Bước 4: Chốt Lời Phần Còn Lại Tại TP2 (R:R = 1:{rr_tp2:.0f}) / Trailing MA20",
            "Mức Giá Thực Hiện": f"{tp2_price:,.2f} (+{tp2_pct:.2f}%)",
            "Khối Lượng (CP)": f"Bán {tp2_sell_shares:,}",
            "Giá Trị Giao Dịch (VNĐ)": f"{tp2_sell_shares * tp2_price * price_multiplier:,.0f} đ",
            "Lãi / Lỗ Dự Kiến (VNĐ)": f"+{tp2_realized_vnd:,.0f} đ (Tổng lãi gộp: +{blended_profit_vnd:,.0f} đ)",
            "Kỷ Luật & Hành Động": (
                f"Bán nốt {tp2_sell_shares:,} CP khi đạt {tp2_price:,.2f} (hoặc nắm giữ theo đường MA20 nếu cổ phiếu vào sóng thần)."
            ),
        },
    ]

    return {
        "is_valid": True,
        "error_msg": "",
        "recommended_shares": recommended_shares,
        "position_value_vnd": round(position_value_vnd, 0),
        "portfolio_alloc_pct": round(portfolio_alloc_pct, 2),
        "max_risk_allowed_vnd": round(max_risk_allowed_vnd, 0),
        "actual_risk_vnd": round(actual_risk_vnd, 0),
        "actual_risk_nav_pct": round(actual_risk_nav_pct, 2),
        "sl_pct": round(sl_pct, 2),
        "rr_tp1": rr_tp1,
        "rr_tp2": rr_tp2,
        "tp1_price": round(tp1_price, 2),
        "tp1_pct": round(tp1_pct, 2),
        "tp1_profit_vnd": round(tp1_profit_vnd, 0),
        "tp2_price": round(tp2_price, 2),
        "tp2_pct": round(tp2_pct, 2),
        "tp2_profit_vnd": round(tp2_profit_vnd, 0),
        "blended_profit_vnd": round(blended_profit_vnd, 0),
        "is_capped_by_alloc": is_capped_by_alloc,
        "raw_shares_by_risk": int(raw_shares_by_risk),
        "raw_shares_by_cap": int(raw_shares_by_cap),
        "execution_plan": execution_plan,
    }


def generate_defensive_plan(
    entry_price: float,
    stop_loss_price: float,
    tp1_price: float,
    reference_type: str = "Đáy kỹ thuật",
) -> List[Dict[str, Any]]:
    """
    Sinh Bảng Kế Hoạch Quản Trị Phòng Thủ & Hạ Tỷ Trọng 4 Bước Chuẩn Kỷ Luật:
    - Bước 1: Ngừng mua mới / Giữ tối đa tiền mặt
    - Bước 2: Bán hạ tỷ trọng margin về 0%
    - Bước 3: Đặt chặn lãi bảo toàn vốn tại ngưỡng stop_loss_price
    - Bước 4: Tất toán vị thế nếu giá vi phạm ngưỡng phòng thủ
    """
    sl_pct = abs((entry_price - stop_loss_price) / max(entry_price, 1e-4)) * 100.0
    return [
        {
            "Bước Thực Hiện": "Bước 1: Ngừng Mua Mới & Giữ Tối Đa Tiền Mặt",
            "Mức Giá Thực Hiện": f"{entry_price:,.2f}",
            "Tỷ Trọng / Khối Lượng": "0% Mua mới (Khóa chiều mua)",
            "Lãi / Lỗ / Trạng Thái": "Bảo toàn sức mua",
            "Kỷ Luật & Hành Động": "Khóa chiều mua mới, giữ tối đa tỷ trọng tiền mặt. Tuyệt đối không bắt đáy khi chưa có tín hiệu dòng tiền lớn xác nhận cân bằng.",
        },
        {
            "Bước Thực Hiện": "Bước 2: Hạ Đòn Bẩy Margin Về 0%",
            "Mức Giá Thực Hiện": f"{entry_price:,.2f} – {tp1_price:,.2f}",
            "Tỷ Trọng / Khối Lượng": "Hạ toàn bộ phần Margin",
            "Lãi / Lỗ / Trạng Thái": "Triệt tiêu rủi ro đòn bẩy",
            "Kỷ Luật & Hành Động": "Chủ động bán hạ phần vay margin trong các nhịp giật hồi kỹ thuật, giải tỏa áp lực tâm lý và tránh nguy cơ Call Margin.",
        },
        {
            "Bước Thực Hiện": "Bước 3: Đặt Chặn Lãi / Bảo Toàn Vốn Kỷ Luật",
            "Mức Giá Thực Hiện": f"{stop_loss_price:,.2f} (-{sl_pct:.2f}%)",
            "Tỷ Trọng / Khối Lượng": "Bán 50% vị thế nếu vi phạm",
            "Lãi / Lỗ / Trạng Thái": "Chặn lỗ / Bảo toàn lãi",
            "Kỷ Luật & Hành Động": f"Thiết lập lệnh điều kiện dừng lỗ / chặn lãi tại {stop_loss_price:,.2f} (theo {reference_type}).",
        },
        {
            "Bước Thực Hiện": "Bước 4: Tất Toán Vị Thế Khi Vi Phạm Ngưỡng Phòng Thủ",
            "Mức Giá Thực Hiện": f"< {stop_loss_price:,.2f}",
            "Tỷ Trọng / Khối Lượng": "Tất toán 100% vị thế",
            "Lãi / Lỗ / Trạng Thái": "Cắt lỗ dứt khoát",
            "Kỷ Luật & Hành Động": "Kiên quyết bán hết nếu giá đóng cửa gãy hoàn toàn mốc hỗ trợ then chốt, chuyển 100% về tiền mặt bảo vệ NAV.",
        },
    ]
