from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd

from src.risk_manager import suggest_sl_from_vsa
from src.vsa_engine import detect_vcp_multi_stage

try:
    from config_rules import DRY_VOL_RATIO, SOS_VOL_RATIO, MORNING_VOL_FACTOR_MIN
except ImportError:
    DRY_VOL_RATIO = 0.70
    SOS_VOL_RATIO = 1.35
    MORNING_VOL_FACTOR_MIN = 0.50


def generate_stock_recommendation(
    df: pd.DataFrame,
    symbol: str,
    vcp_info: Optional[Dict[str, Any]] = None,
    market_regime: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Tổng hợp toàn bộ dữ liệu đa chiều (MA Trend, VSA Signals, Mansfield RS, Khối Ngoại, CVD,
    Vol Slope, VCP Contraction, Market Regime) để:
    1. Chấm điểm Confluence Score (0 - 100 điểm) theo 5 tiêu chuẩn định lượng khắt khe.
    2. Đưa ra Kết luận Khuyến nghị dứt khoát:
       - MUA MẠNH
       - MUA THĂM DÒ
       - THEO DÕI
       - CẢNH BÁO HẠ TỶ TRỌNG
       - BÁN
    3. Tính toán sẵn 3 mức giá hành động: Entry, Stop Loss (theo đáy LPS), Take Profit (TP1 tỷ lệ 1:2).
    4. Tự động sinh đoạn nhận định tóm tắt tiếng Việt ngắn gọn, súc tích (kèm cảnh báo Đèn Thị Trường).
    """
    if df is None or df.empty or len(df) < 5:
        return {
            "symbol": symbol,
            "action": "THEO DÕI",
            "action_color": "#94A3B8",
            "action_badge": "⚪ THEO DÕI",
            "score": 0,
            "score_pct": 0.0,
            "summary_text": f"Mã {symbol} chưa có đủ dữ liệu lịch sử để phân tích định lượng.",
            "entry_price": 0.0,
            "sl_price": 0.0,
            "sl_pct": 0.0,
            "tp1_price": 0.0,
            "tp1_pct": 0.0,
            "rr_ratio": 2.0,
            "sl_ref_type": "Mặc định",
            "criteria_checklist": [],
        }

    last_row = df.iloc[-1]
    curr_close = float(last_row["close"])
    prev_close = float(df["close"].iloc[-2]) if len(df) > 1 else curr_close

    # Tính toán các đường MA nếu chưa có trong df
    close_s = df["close"]
    ma20 = float(close_s.rolling(20, min_periods=5).mean().iloc[-1])
    ma50 = float(close_s.rolling(50, min_periods=10).mean().iloc[-1])
    ma100 = float(close_s.rolling(100, min_periods=20).mean().iloc[-1]) if len(df) >= 20 else ma50
    ma200 = float(close_s.rolling(200, min_periods=30).mean().iloc[-1]) if len(df) >= 30 else ma100

    # Lấy thông tin VCP
    if vcp_info is None:
        vcp_info = detect_vcp_multi_stage(df)

    is_vcp = bool(vcp_info.get("is_vcp", False))
    num_contractions = int(vcp_info.get("num_contractions", 0))
    pivot_price = float(vcp_info.get("pivot_price", 0.0))
    dist_to_pivot = float(vcp_info.get("distance_to_pivot_pct", 0.0))
    final_vol_slope = float(vcp_info.get("final_vol_slope", 0.0)) if vcp_info.get("final_vol_slope") is not None else 0.0

    # Lấy tín hiệu VSA trong 3 phiên gần nhất
    recent_3 = df.tail(3)
    recent_vsa_signals = [s for s in recent_3["vsa_signal"].tolist() if s]
    latest_vsa = str(last_row.get("vsa_signal", ""))
    latest_vsa_short = str(last_row.get("vsa_short", ""))

    # Lấy thông tin Mansfield RS
    current_rs = float(last_row.get("mansfield_rs", 0.0))

    # Lấy thông tin Orderflow / CVD / Khối ngoại
    cvd_bull_div = bool(last_row.get("cvd_bullish_div", False))
    cvd_bear_div = bool(last_row.get("cvd_bearish_div", False))

    foreign_net_5 = float(df["foreign_net"].tail(5).sum()) if "foreign_net" in df.columns else 0.0
    foreign_val_5 = float(df["foreign_net_val"].tail(5).sum()) if "foreign_net_val" in df.columns else 0.0
    vol_slope_5 = float(last_row.get("vol_slope_5", 0.0))

    # =========================================================================
    # 5 TIÊU CHUẨN ĐỊNH LƯỢNG CHẤM ĐIỂM CONFLUENCE SCORE (MAX 100 ĐIỂM)
    # =========================================================================
    checklist: List[Dict[str, Any]] = []

    # Tiêu chuẩn 1: Xu hướng Giá & Cấu trúc Đường MA (Tối đa 25 điểm)
    c1_score = 0
    c1_details = []
    if curr_close > ma20 and curr_close > ma50:
        c1_score += 15
        c1_details.append("Giá trên MA20 & MA50")
    elif curr_close > ma20:
        c1_score += 8
        c1_details.append("Giá trên MA20")

    if curr_close > ma100 and curr_close > ma200:
        c1_score += 10
        c1_details.append("Trên MA100 & MA200 (Stage 2 Uptrend)")
    elif curr_close > ma200:
        c1_score += 5
        c1_details.append("Trên MA200")

    c1_pass = c1_score >= 15
    checklist.append({
        "id": "c1_trend",
        "name": "1. Xu Hướng Giá & Cấu Trúc MA",
        "score": min(c1_score, 25),
        "max_score": 25,
        "pass": c1_pass,
        "detail": ", ".join(c1_details) if c1_details else "Giá dưới các đường MA quan trọng",
    })

    # Tiêu chuẩn 2: Tín Hiệu Nến VSA & Độ Dốc Khối Lượng (Tối đa 25 điểm)
    c2_score = 0
    c2_details = []
    has_buy_vsa = any(
        s in [
            "LPS (Sau SOS)",
            "Test Spring (Kiểm định)",
            "Spring (Rũ bỏ đáy)",
            "SOS / Breakout",
            "Test Cung",
            "No Supply",
            "EVR - Hấp thụ cung (Absorption)",
        ]
        for s in recent_vsa_signals
    )
    has_warning_vsa = any(
        s in [
            "Buying Climax (Mua cao trào)",
            "Upthrust / Climax",
            "EVR - Phân phối ngầm (Dumping)",
            "No Demand (Tăng thiếu cầu)",
        ]
        for s in recent_vsa_signals
    )

    if "LPS (Sau SOS)" in recent_vsa_signals:
        c2_score += 20
        c2_details.append("Xuất hiện LPS (Sau SOS) chuẩn điểm tựa")
    elif "Test Spring (Kiểm định)" in recent_vsa_signals:
        c2_score += 18
        c2_details.append("Xuất hiện Test Spring (Kiểm định rũ bỏ cạn cung)")
    elif "Spring (Rũ bỏ đáy)" in recent_vsa_signals:
        c2_score += 16
        c2_details.append("Nến Spring (Rũ bỏ đáy bẫy phe bán)")
    elif "Test Cung" in recent_vsa_signals or "No Supply" in recent_vsa_signals:
        c2_score += 15
        c2_details.append("Nến Test Cung / No Supply cạn kiệt")
    elif "SOS / Breakout" in recent_vsa_signals:
        c2_score += 15
        c2_details.append("Nến SOS / Breakout bùng nổ")
    elif "EVR - Hấp thụ cung (Absorption)" in recent_vsa_signals:
        c2_score += 12
        c2_details.append("Nến EVR-A hấp thụ cung tại nền")

    if vol_slope_5 < 0:
        c2_score += 5
        c2_details.append("Khối lượng điều chỉnh dốc xuống (Vol Slope < 0)")

    if has_warning_vsa:
        c2_score = max(0, c2_score - 15)
        warn_tags = [
            s
            for s in recent_vsa_signals
            if s in [
                "Buying Climax (Mua cao trào)",
                "Upthrust / Climax",
                "EVR - Phân phối ngầm (Dumping)",
                "No Demand (Tăng thiếu cầu)",
            ]
        ]
        c2_details.append(f"Cảnh báo: Có {', '.join(warn_tags)}")

    c2_pass = c2_score >= 15
    checklist.append({
        "id": "c2_vsa",
        "name": "2. Tín Hiệu VSA & Độ Dốc Khối Lượng",
        "score": min(c2_score, 25),
        "max_score": 25,
        "pass": c2_pass,
        "detail": ", ".join(c2_details) if c2_details else "Không có tín hiệu VSA đặc biệt",
    })

    # Tiêu chuẩn 3: Sức Mạnh Tương Đối Mansfield RS (Tối đa 20 điểm)
    c3_score = 0
    c3_details = []
    if current_rs > 3.0:
        c3_score = 20
        c3_details.append(f"Mansfield RS cực mạnh (+{current_rs:.2f}%)")
    elif current_rs > 0.0:
        c3_score = 15
        c3_details.append(f"Mansfield RS dương (+{current_rs:.2f}% > VN-Index)")
    elif current_rs > -2.0:
        c3_score = 6
        c3_details.append(f"Mansfield RS tiệm cận 0 ({current_rs:.2f}%)")
    else:
        c3_details.append(f"Mansfield RS âm ({current_rs:.2f}% < VN-Index)")

    c3_pass = c3_score >= 12
    checklist.append({
        "id": "c3_rs",
        "name": "3. Sức Mạnh Mansfield RS vs VN-Index",
        "score": min(c3_score, 20),
        "max_score": 20,
        "pass": c3_pass,
        "detail": ", ".join(c3_details),
    })

    # Tiêu chuẩn 4: Mẫu Hình VCP Co Hẹp Biên Độ (Tối đa 15 điểm)
    c4_score = 0
    c4_details = []
    if is_vcp and num_contractions >= 2:
        c4_score = 15
        c4_details.append(f"Mẫu hình VCP hoàn chỉnh ({num_contractions} vòng co hẹp, cách Pivot {dist_to_pivot:+.1f}%)")
    elif num_contractions >= 2:
        c4_score = 10
        c4_details.append(f"Đang thu hẹp biên độ ({num_contractions} vòng co hẹp)")
    elif is_vcp:
        c4_score = 8
        c4_details.append("Co hẹp biến động tại nền")
    else:
        c4_details.append("Chưa hình thành cấu trúc co hẹp rõ nét")

    c4_pass = c4_score >= 8
    checklist.append({
        "id": "c4_vcp",
        "name": "4. Cấu Trúc Co Hẹp Biến Động VCP",
        "score": min(c4_score, 15),
        "max_score": 15,
        "pass": c4_pass,
        "detail": ", ".join(c4_details),
    })

    # Tiêu chuẩn 5: Dòng Tiền Orderflow, Phân Kỳ CVD & Khối Ngoại (Tối đa 15 điểm)
    c5_score = 0
    c5_details = []
    if cvd_bull_div:
        c5_score += 8
        c5_details.append("Phân kỳ Dương CVD (Hấp thụ ngầm)")

    if foreign_net_5 > 0:
        c5_score += 7
        val_ty = foreign_val_5 / 1e9 if abs(foreign_val_5) > 1000 else foreign_net_5 * curr_close * 1000 / 1e9
        c5_details.append(f"Khối ngoại gom ròng 5 phiên ({val_ty:+.1f} tỷ)")
    elif cvd_bear_div:
        c5_score = max(0, c5_score - 8)
        c5_details.append("Cảnh báo Phân kỳ Âm CVD")
    else:
        c5_details.append("Dòng tiền bình ổn")

    c5_pass = c5_score >= 7
    checklist.append({
        "id": "c5_orderflow",
        "name": "5. Dòng Tiền CVD & Khối Ngoại (5P)",
        "score": min(c5_score, 15),
        "max_score": 15,
        "pass": c5_pass,
        "detail": ", ".join(c5_details) if c5_details else "Không có đột biến",
    })

    # Tiêu chuẩn 6 (Điểm Thưởng): Vị Thế Đỉnh 52 Tuần & Vùng Bầu Trời Xanh (Tối đa 5 điểm thưởng)
    if "dist_high_52w_pct" not in df.columns:
        high_250_s = df["high"].rolling(250, min_periods=30).max()
        safe_h250_val = max(float(high_250_s.iloc[-1]), 1e-4)
        dist_high_52w = float(((curr_close - safe_h250_val) / safe_h250_val) * 100.0)
        is_bo_52w = bool(curr_close >= safe_h250_val)
    else:
        dist_high_52w = float(last_row.get("dist_high_52w_pct", -99.0))
        is_bo_52w = bool(last_row.get("is_breakout_52w", False))

    c6_score = 0
    c6_details = []
    if is_bo_52w and dist_high_52w >= 0.0 and bool(last_row.get("is_breakout_60", True)):
        c6_score = 5
        c6_details.append("🔥 Vượt đỉnh 52 tuần / Vùng Bầu Trời Xanh (Blue Sky Expansion)")
    elif dist_high_52w >= -5.0:
        c6_score = int(round(3 + (5.0 + dist_high_52w) / 5.0 * 2))
        c6_details.append(f"Tiệm cận đỉnh 52 tuần ({dist_high_52w:+.1f}%)")
    else:
        c6_details.append(f"Cách đỉnh 52 tuần {dist_high_52w:+.1f}%")

    c6_pass = c6_score > 0
    checklist.append({
        "id": "c6_breakout_52w",
        "name": "6. Vị Thế Đỉnh 52W (Blue Sky)",
        "score": min(c6_score, 5),
        "max_score": 5,
        "pass": c6_pass,
        "detail": ", ".join(c6_details),
    })

    # Tổng điểm Confluence
    total_score = sum(c["score"] for c in checklist)
    total_score = max(0, min(100, int(round(total_score))))

    # =========================================================================
    # KẾT LUẬN KHUYẾN NGHỊ DỨT KHOÁT
    # =========================================================================
    # Phân loại: MUA MẠNH, MUA THĂM DÒ, THEO DÕI, CẢNH BÁO HẠ TỶ TRỌNG, BÁN
    regime_status = market_regime.get("status", "GREEN") if market_regime else "GREEN"
    has_nd = ("No Demand (Tăng thiếu cầu)" in recent_vsa_signals) or (latest_vsa == "No Demand (Tăng thiếu cầu)")

    is_breakdown_52w = bool(last_row.get("is_breakdown_52w", False))
    range_pos_52w = float(last_row.get("range_pos_52w", 50.0) or 50.0)

    if is_breakdown_52w:
        action = "BÁN"
        action_badge = "🔴 BÁN / ĐỨNG NGOÀI (GÃY ĐÁY 52W)"
        action_color = "#EF4444"
    elif curr_close < ma200 * 0.92 and current_rs < -4.0:
        action = "BÁN"
        action_badge = "🔴 BÁN / ĐỨNG NGOÀI"
        action_color = "#EF4444"
    elif total_score <= 40 or (regime_status == "RED" and has_nd):
        action = "CẢNH BÁO HẠ TỶ TRỌNG"
        action_badge = "⚠️ CẢNH BÁO HẠ TỶ TRỌNG / PHÒNG THỦ"
        action_color = "#F59E0B"
    elif has_warning_vsa or (curr_close < ma50 and cvd_bear_div):
        action = "CẢNH BÁO HẠ TỶ TRỌNG"
        action_badge = "⚠️ CẢNH BÁO HẠ TỶ TRỌNG"
        action_color = "#F59E0B"
    elif total_score >= 75 and has_buy_vsa and current_rs > 0:
        if regime_status == "RED":
            action = "MUA THĂM DÒ"
            action_badge = "🔵 MUA THĂM DÒ (Hạ từ Mua Mạnh vì Đèn Đỏ)"
            action_color = "#3B82F6"
        else:
            action = "MUA MẠNH"
            action_badge = "🚀 MUA MẠNH"
            action_color = "#10B981"
    elif total_score >= 55 and (has_buy_vsa or current_rs >= 0 or is_vcp):
        if regime_status == "RED":
            action = "THEO DÕI"
            action_badge = "⚪ THEO DÕI (Thị trường Đèn Đỏ)"
            action_color = "#94A3B8"
        else:
            action = "MUA THĂM DÒ"
            action_badge = "🔵 MUA THĂM DÒ"
            action_color = "#3B82F6"
    else:
        action = "THEO DÕI"
        action_badge = "⚪ THEO DÕI"
        action_color = "#94A3B8"

    # =========================================================================
    # TÍNH TOÁN 3 MỨC GIÁ HÀNH ĐỘNG (ENTRY, STOP LOSS, TAKE PROFIT)
    # =========================================================================
    entry_price = round(curr_close, 2)
    sl_dict = suggest_sl_from_vsa(df, entry_price=entry_price, max_sl_pct=8.0)
    sl_price = round(float(sl_dict.get("suggested_sl", entry_price * 0.95)), 2)
    sl_pct = round(float(sl_dict.get("sl_pct", 5.0)), 2)
    sl_ref_type = str(sl_dict.get("reference_type", "Đáy kỹ thuật"))

    # TP1 theo tỷ lệ Risk/Reward 1:2 tính trực tiếp trên entry_price
    risk_unit = max(entry_price - sl_price, 0.01)
    tp1_price = round(entry_price + 2.0 * risk_unit, 2)
    tp1_pct = round(((tp1_price - entry_price) / max(entry_price, 1e-4)) * 100.0, 2)
    rr_ratio = round(abs(tp1_price - entry_price) / risk_unit, 1)

    # =========================================================================
    # TỰ ĐỘNG SINH ĐOẠN VĂN BẢN TÓM TẮT NHẬN ĐỊNH BẰNG TIẾNG VIỆT
    # Tách bạch rõ rệt nhóm nến tích cực vs nhóm nến cảnh báo suy yếu
    # =========================================================================
    positive_vsa = [
        s for s in recent_vsa_signals
        if s in [
            "LPS (Sau SOS)",
            "SOS / Breakout",
            "Test Spring (Kiểm định)",
            "Spring (Rũ bỏ đáy)",
            "Test Cung",
            "No Supply",
            "EVR - Hấp thụ cung (Absorption)",
        ]
    ]
    warning_vsa = [
        s for s in recent_vsa_signals
        if s in [
            "Buying Climax (Mua cao trào)",
            "Upthrust / Climax",
            "EVR - Phân phối ngầm (Dumping)",
            "No Demand (Tăng thiếu cầu)",
        ]
    ]

    summary_parts = []
    if action == "MUA MẠNH":
        pos_txt = f"({', '.join(positive_vsa)})" if positive_vsa else "cạn cung"
        summary_parts.append(
            f"**{symbol} đạt trạng thái MUA MẠNH (Confluence Score: {total_score}/100)**: Cổ phiếu hội tụ đầy đủ "
            f"cấu trúc Uptrend vững chắc, dòng tiền dẫn dắt (Mansfield RS = +{current_rs:.2f}%) "
            f"và xuất hiện tín hiệu kích hoạt VSA {pos_txt}."
        )
        if is_vcp:
            summary_parts.append(f"Mẫu hình VCP co hẹp {num_contractions} nhịp với Vol cạn kiệt mở ra dư địa bứt phá lớn.")
        summary_parts.append(f"👉 **Hành động:** Giải ngân vị thế chuẩn tại vùng giá quanh **{entry_price:.2f}**, chặn cắt lỗ tại **{sl_price:.2f}** (-{sl_pct}%), kỳ vọng chốt lời TP1 tại **{tp1_price:.2f}** (+{tp1_pct}%).")

    elif action == "MUA THĂM DÒ":
        pos_txt = f"({', '.join(positive_vsa)})" if positive_vsa else "Tích lũy cạn cung"
        summary_parts.append(
            f"**{symbol} đạt trạng thái MUA THĂM DÒ (Confluence Score: {total_score}/100)**: Nền giá đang có sự tích lũy tốt "
            f"với tín hiệu VSA tích cực {pos_txt}."
        )
        if current_rs < 0:
            summary_parts.append("Lưu ý Mansfield RS vẫn ở mức âm nhẹ so với VN-Index, cần chia tỷ trọng đi tiền hợp lý.")
        summary_parts.append(f"👉 **Hành động:** Mở vị thế thăm dò 30% - 50% quanh **{entry_price:.2f}**, dừng lỗ nghiêm ngặt tại **{sl_price:.2f}** (-{sl_pct}%), chốt lời TP1 tại **{tp1_price:.2f}** (+{tp1_pct}%).")

    elif "CẢNH BÁO HẠ TỶ TRỌNG" in action:
        warn_txt = f" ({', '.join(warning_vsa)})" if warning_vsa else " (Cung xả lớn / gãy hỗ trợ)"
        summary_parts.append(
            f"**⚠️ CẢNH BÁO HẠ TỶ TRỌNG đối với {symbol} (Confluence Score: {total_score}/100)**: "
            f"Xuất hiện tín hiệu rủi ro cao{warn_txt} hoặc phân kỳ áp lực bán."
        )
        summary_parts.append(f"👉 **Hành động:** Ưu tiên hiện thực hóa lợi nhuận hoặc hạ tỷ trọng margin về mức an toàn. Ngưỡng hỗ trợ then chốt bảo toàn vốn là **{sl_price:.2f}**.")

    elif action == "BÁN":
        warn_txt = f" ({', '.join(warning_vsa)})" if warning_vsa else ""
        summary_parts.append(
            f"**🔴 KHUYẾN NGHỊ BÁN / ĐỨNG NGOÀI đối với {symbol} (Confluence Score: {total_score}/100)**: "
            f"Cổ phiếu đang gãy kênh xu hướng dài hạn dưới MA200{warn_txt} và có sức mạnh tương đối yếu hơn rõ rệt so với thị trường chung (RS = {current_rs:.2f}%)."
        )
        summary_parts.append("👉 **Hành động:** Không bắt đáy, kiên quyết bán cắt lỗ hoặc cơ cấu toàn bộ danh mục sang nhóm cổ phiếu dẫn dắt.")

    else:
        summary_parts.append(
            f"**{symbol} đang ở trạng thái THEO DÕI (Confluence Score: {total_score}/100)**: "
            f"Cổ phiếu đang vận động tích lũy hoặc chưa xuất hiện điểm kích hoạt dòng tiền rõ nét."
        )
        summary_parts.append(f"👉 **Hành động:** Đưa vào danh sách theo dõi (Watchlist), kiên nhẫn chờ đợi điểm bứt phá SOS hoặc phiên Test Cung cạn kiệt.")

    if is_bo_52w and dist_high_52w >= 0.0 and bool(last_row.get("is_breakout_60", True)):
        summary_parts.append("🌟 **Vùng Bầu Trời Xanh (Blue Sky Expansion):** Giá chính thức vượt đỉnh 52 tuần, triệt tiêu hoàn toàn lượng cung kẹp hàng lơ lửng, xác nhận bước vào pha siêu dẫn sóng O'Neil & Minervini.")
    elif dist_high_52w >= -5.0:
        summary_parts.append(f"🌟 **Áp Sát Đỉnh 52 Tuần ({dist_high_52w:+.1f}%):** Cổ phiếu đang tích lũy kiểm định ngay dưới đỉnh 52 tuần, dư địa bứt phá bước vào vùng Bầu Trời Xanh rất lớn.")

    if regime_status == "RED":
        summary_parts.append("🚨 **Cảnh Báo Thị Trường:** VN-Index đang ở trạng thái **ĐÈN ĐỎ (Rủi ro cao)** với nhiều ngày phân phối, cần tuyệt đối thận trọng khi mở vị thế mới!")

    summary_text = " ".join(summary_parts)

    return {
        "symbol": symbol,
        "action": action,
        "action_color": action_color,
        "action_badge": action_badge,
        "score": total_score,
        "score_pct": total_score / 100.0,
        "summary_text": summary_text,
        "entry_price": entry_price,
        "sl_price": sl_price,
        "sl_pct": sl_pct,
        "tp1_price": tp1_price,
        "tp1_pct": tp1_pct,
        "rr_ratio": rr_ratio,
        "sl_ref_type": sl_ref_type,
        "criteria_checklist": checklist,
    }


def generate_next_session_triggers(
    df: pd.DataFrame,
    symbol: str,
    current_rec: str = "THEO DÕI",
    risk_metrics: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Tính toán Kịch Bản Hành Động Phiên Kế Tiếp (Next-Session Forward Triggers):
    - breakout_trigger: Mốc giá vượt đỉnh và ngưỡng khối lượng nổ (cả ngày & trước 11h30 trưa).
    - pullback_trigger: Vùng giá kiểm định nền (Pullback Buy Zone) và ngưỡng thanh khoản cạn kiệt tối đa.
    - cancel_trigger: Điều kiện vi phạm khiến kế hoạch mua bị hủy bỏ / phải cắt lỗ.
    """
    if df is None or df.empty:
        return {}

    last = df.iloc[-1]
    close_now = float(last["close"])
    high_now = float(last["high"])
    low_now = float(last["low"])

    if "ma20" in df.columns and pd.notna(last.get("ma20")) and float(last.get("ma20", 0.0)) > 0:
        ma20 = float(last["ma20"])
    else:
        ma20 = float(df["close"].tail(20).mean())

    vol_now = float(last.get("volume", 0.0) or 0.0)
    if "vol_ma20" in df.columns and pd.notna(last.get("vol_ma20")) and float(last.get("vol_ma20", 0.0)) > 0:
        vol_ma20 = float(last["vol_ma20"])
    else:
        vol_ma20 = float(df["volume"].tail(20).mean()) if len(df) > 0 else vol_now

    # Các mốc số học định lượng
    breakout_price = round(high_now * 1.002, 2)
    # Nếu giá hiện tại < MA20 (cổ phiếu đang nằm dưới cản MA20):
    if close_now < ma20:
        # Vùng nhúng kiểm định phải lùi từ giá hiện tại về đáy gần nhất hoặc vùng hỗ trợ dưới
        pullback_high = round(close_now * 0.995, 2)
        pullback_low = round(min(low_now, close_now * 0.975), 2)
    else:
        # Nếu giá đang trên MA20: Vùng nhúng kiểm định là quanh MA20 hoặc đỉnh cũ vừa vượt
        pullback_high = round(close_now * 0.985, 2)
        pullback_low = round(max(low_now, ma20 * 0.995), 2)

    rm = risk_metrics or {}
    sl_price = round(
        float(rm.get("suggested_sl") or rm.get("sl_price") or (close_now * 0.95)),
        2,
    )

    pb_low = min(pullback_low, pullback_high)
    pb_high = min(max(pullback_low, pullback_high), round(close_now, 2))
    if pb_high > sl_price:
        pb_low = max(pb_low, round(sl_price + 0.1, 2))
    if pb_low > pb_high:
        pb_low = round(min(pb_high, sl_price + max(0.01, (pb_high - sl_price) * 0.5)), 2) if pb_high > sl_price else pb_high

    sos_vol_threshold = int(round(vol_ma20 * SOS_VOL_RATIO, 0))
    sos_vol_morning = int(round(sos_vol_threshold * MORNING_VOL_FACTOR_MIN, 0))
    dryup_vol_threshold = int(round(vol_ma20 * DRY_VOL_RATIO, 0))
    vol_ma20_75 = int(round(vol_ma20 * 0.75, 0))
    vol_ma20_100 = int(round(vol_ma20 * 1.00, 0))

    sym_upper = str(symbol or "").strip().upper()
    is_index_symbol = sym_upper in ("VNINDEX", "VN-INDEX", "VN30", "^VNINDEX", "HNXINDEX")

    rec_upper = str(current_rec or "").upper()
    is_defensive = any(
        k in rec_upper
        for k in ["PHÒNG THỦ", "HẠ TỶ TRỌNG", "BÁN", "ĐỨNG NGOÀI", "TẠM NGỪNG"]
    )

    if is_index_symbol:
        if len(df) >= 3:
            pivot_swing_low = round(float(df["low"].iloc[-min(10, len(df)):-1].min()), 2)
        else:
            pivot_swing_low = round(low_now, 2)
        recent_swing_high = round(float(df["high"].iloc[-min(10, len(df)):].max()), 2)

        if close_now >= ma20:
            breakout_trigger = {
                "title": "1. Kịch Bản Hồi Phục / Bứt Phá (Index Continuation)",
                "price": recent_swing_high,
                "vol_full_day": sos_vol_threshold,
                "vol_morning": sos_vol_morning,
                "desc": (
                    f"Giữ vững trên MA20 (**{ma20:,.2f}**) và bứt phá qua mốc cản gần nhất **{recent_swing_high:,.2f}** "
                    f"kèm thanh khoản cải thiện (**>= {sos_vol_threshold:,} CP**, tối thiểu **{sos_vol_morning:,} CP** trước 11h30) "
                    f"và rổ VN30 đồng thuận $\\rightarrow$ Xác nhận tiếp diễn xu hướng hồi phục."
                ),
            }
        else:
            near_res = round(min(recent_swing_high, ma20), 2)
            far_res = round(max(recent_swing_high, ma20), 2)
            if recent_swing_high > ma20:
                res_phrase = f"Vượt trục MA20 (**{near_res:,.2f}**) để hướng về kiểm định cản đỉnh gần (**{far_res:,.2f}**)"
            else:
                res_phrase = f"Vượt cản ngắn hạn (**{near_res:,.2f}**) để hướng về kiểm định trục MA20 (**{far_res:,.2f}**)"
            breakout_trigger = {
                "title": "1. Kịch Bản Hồi Phục / Vượt Cản Ngắn Hạn",
                "price": near_res,
                "vol_full_day": sos_vol_threshold,
                "vol_morning": sos_vol_morning,
                "desc": (
                    f"{res_phrase} "
                    f"kèm thanh khoản cải thiện (**>= {sos_vol_threshold:,} CP**, tối thiểu **{sos_vol_morning:,} CP** trước 11h30) "
                    f"và rổ VN30 đồng thuận $\\rightarrow$ Xác nhận nhịp hồi phục kỹ thuật."
                ),
            }

        c2_low = round(max(pivot_swing_low + 1.0, close_now * 0.99), 2)
        c2_high = round(max(close_now * 1.005, c2_low + (close_now * 0.01)), 2)

        pullback_trigger = {
            "title": "2. Kịch Bản Cân Bằng Cạn Cung Giằng Co",
            "zone_low": c2_low,
            "zone_high": c2_high,
            "vol_max": vol_ma20_75,
            "desc": (
                f"Chỉ số dao động cân bằng giằng co trong vùng **{c2_low:,.2f} – {c2_high:,.2f}** "
                f"(giữ vững trên mốc đáy Swing **{pivot_swing_low:,.2f}**) với thanh khoản cạn kiệt dưới **{vol_ma20_75:,} CP** "
                f"(< 0.75x MA20 Vol) kèm điều kiện rổ VN30 không xuất hiện bán tháo lan rộng $\\rightarrow$ Hấp thụ cung an toàn."
            ),
        }
        cancel_trigger = {
            "title": "3. Kịch Bản Hủy Nhịp Hồi (Xác Nhận Gãy Nền)",
            "invalidation_price": pivot_swing_low,
            "vol_dump": vol_ma20_100,
            "desc": (
                f"Hủy bỏ nhịp hồi nếu chỉ số thủng mốc Pivot **{pivot_swing_low:,.2f}** (hoặc **{sl_price:,.2f}**) "
                f"kèm khối lượng vượt MA20 Vol (**>= {vol_ma20_100:,} CP**, >= 1.0x MA20) $\\rightarrow$ "
                f"Xác nhận gãy nền, chuyển sang trạng thái phòng thủ danh mục."
            ),
        }
    elif is_defensive:
        if close_now < ma20:
            near_res = round(min(breakout_price, ma20), 2)
            far_res = round(max(breakout_price, ma20), 2)
            if breakout_price > ma20:
                res_phrase = f"Giá vượt trục MA20 (**{near_res:,.2f}**) để hướng về kiểm định cản ngắn hạn (**{far_res:,.2f}**)"
            else:
                res_phrase = f"Giá vượt dứt khoát mốc cản ngắn hạn (**{near_res:,.2f}**) để hướng về kiểm định trục MA20 (**{far_res:,.2f}**)"
            breakout_trigger = {
                "title": "1. Điều Kiện Xem Xét Lại Vị Thế (Reversal SOS)",
                "price": near_res,
                "vol_full_day": sos_vol_threshold,
                "vol_morning": sos_vol_morning,
                "desc": (
                    f"{res_phrase} "
                    f"kèm thanh khoản bùng nổ tối thiểu **{sos_vol_threshold:,.0f} CP** (đạt tối thiểu **{sos_vol_morning:,.0f} CP** trước 11h30 trưa). "
                    f"Nếu không đạt tiêu chí Vol này, mọi nhịp tăng đều tiềm ẩn rủi ro dội râu nến."
                ),
            }
        else:
            breakout_trigger = {
                "title": "1. Điều Kiện Xem Xét Lại Vị Thế (Reversal SOS)",
                "price": breakout_price,
                "vol_full_day": sos_vol_threshold,
                "vol_morning": sos_vol_morning,
                "desc": (
                    f"Chỉ xem xét lại khi giá giữ vững trên MA20 (**{ma20:,.2f}**) và vượt dứt khoát mốc **{breakout_price:,.2f}** "
                    f"kèm thanh khoản bùng nổ tối thiểu **{sos_vol_threshold:,.0f} CP** (đạt tối thiểu **{sos_vol_morning:,.0f} CP** trước 11h30 trưa)."
                ),
            }
        if close_now < ma20:
            rebound_high = round(min(ma20, close_now * 1.035), 2)
            rebound_low = round(min(rebound_high, close_now * 1.01), 2)
            pullback_trigger = {
                "title": "2. Kịch Bản Hồi Phục Để Bán / Hạ Tỷ Trọng",
                "zone_low": rebound_low,
                "zone_high": rebound_high,
                "vol_max": dryup_vol_threshold,
                "desc": (
                    f"Nếu giá hồi kỹ thuật về vùng **{rebound_low:,.2f} – {rebound_high:,.2f}** "
                    f"(hướng về cản MA20: {ma20:,.2f}) với thanh khoản yếu (< **{dryup_vol_threshold:,.0f} CP**) "
                    f"$\\rightarrow$ Tận dụng nhịp hồi để bán hạ tỷ trọng, đưa margin về 0%."
                ),
            }
        else:
            pullback_trigger = {
                "title": "2. Kịch Bản Hồi Phục Để Bán / Hạ Tỷ Trọng",
                "zone_low": pb_low,
                "zone_high": pb_high,
                "vol_max": dryup_vol_threshold,
                "desc": (
                    f"Nếu giá hồi kỹ thuật về vùng **{pb_low:,.2f} – {pb_high:,.2f}** (hoặc tiệm cận MA20: {ma20:,.2f}) "
                    f"với thanh khoản yếu (< **{dryup_vol_threshold:,} CP**) $\\rightarrow$ Tận dụng nhịp hồi để bán hạ tỷ trọng, đưa margin về 0%."
                ),
            }
        cancel_trigger = {
            "title": "3. Kịch Bản Vi Phạm Ngưỡng Phòng Thủ (Thoát Vị Thế)",
            "invalidation_price": sl_price,
            "vol_dump": sos_vol_threshold,
            "desc": (
                f"Nếu giá xuyên thủng mốc phòng thủ **{sl_price:,.2f}** kèm khối lượng bán tháo (> **{sos_vol_threshold:,} CP**) "
                f"$\\rightarrow$ Kiên quyết tất toán vị thế bảo toàn vốn, tuyệt đối không bắt đáy."
            ),
        }
    else:
        if close_now < ma20:
            near_res = round(min(breakout_price, ma20), 2)
            far_res = round(max(breakout_price, ma20), 2)
            if breakout_price > ma20:
                res_phrase = f"Giá vượt trục MA20 (**{near_res:,.2f}**) để hướng về kiểm định cản ngắn hạn (**{far_res:,.2f}**)"
            else:
                res_phrase = f"Giá vượt dứt khoát mốc cản ngắn hạn (**{near_res:,.2f}**) để hướng về kiểm định trục MA20 (**{far_res:,.2f}**)"
            breakout_trigger = {
                "title": "1. Điều Kiện Xem Xét Lại Vị Thế (Reversal SOS)",
                "price": near_res,
                "vol_full_day": sos_vol_threshold,
                "vol_morning": sos_vol_morning,
                "desc": (
                    f"{res_phrase} "
                    f"kèm thanh khoản bùng nổ tối thiểu **{sos_vol_threshold:,.0f} CP** (đạt tối thiểu **{sos_vol_morning:,.0f} CP** trước 11h30 trưa). "
                    f"Nếu không đạt tiêu chí Vol này, mọi nhịp tăng đều tiềm ẩn rủi ro dội râu nến."
                ),
            }
        else:
            breakout_trigger = {
                "title": "1. Kịch Bản Mua Bứt Phá (SOS Continuation)",
                "price": breakout_price,
                "vol_full_day": sos_vol_threshold,
                "vol_morning": sos_vol_morning,
                "desc": (
                    f"Giá vượt dứt khoát mốc **{breakout_price:,.2f}** kèm thanh khoản bùng nổ tối thiểu **{sos_vol_threshold:,.0f} CP** "
                    f"(tối thiểu **{sos_vol_morning:,.0f} CP** trước 11h30 trưa) $\\rightarrow$ Giải ngân gia tăng theo xung lực bứt phá."
                ),
            }
        pullback_trigger = {
            "title": "2. Kịch Bản Mua Kiểm Định (Pullback Test)",
            "zone_low": pb_low,
            "zone_high": pb_high,
            "vol_max": dryup_vol_threshold,
            "desc": (
                f"Giá nhúng về vùng kiểm định nền **{pb_low:,.2f} – {pb_high:,.2f}** với thanh khoản cạn kiệt dưới **{dryup_vol_threshold:,} CP** "
                f"(<= 0.70x MA20) và rút chân giữ nền $\\rightarrow$ Giải ngân đón mua vùng giá tối ưu."
            ),
        }
        ma20_cancel_clause = (
            f"hoặc đánh mất MA20 ({ma20:,.2f}) "
            if close_now >= ma20
            else f"hoặc đánh mất đáy nền gần nhất ({round(min(low_now, sl_price), 2):,.2f}) "
        )
        cancel_trigger = {
            "title": "3. Kịch Bản Hủy Lệnh / Đứng Ngoài",
            "invalidation_price": sl_price,
            "vol_dump": sos_vol_threshold,
            "desc": (
                f"Giá bị bán xuyên thủng mốc hỗ trợ/cắt lỗ **{sl_price:,.2f}** kèm khối lượng xả lớn (> **{sos_vol_threshold:,} CP**) "
                f"{ma20_cancel_clause}$\\rightarrow$ Hủy bỏ toàn bộ kế hoạch mua, đứng ngoài bảo toàn vốn."
            ),
        }

    return {
        "symbol": symbol,
        "is_defensive": is_defensive,
        "close_now": round(close_now, 2),
        "high_now": round(high_now, 2),
        "low_now": round(low_now, 2),
        "ma20": round(ma20, 2),
        "vol_now": int(round(vol_now, 0)),
        "vol_ma20": int(round(vol_ma20, 0)),
        "breakout_trigger": breakout_trigger,
        "pullback_trigger": pullback_trigger,
        "cancel_trigger": cancel_trigger,
    }


