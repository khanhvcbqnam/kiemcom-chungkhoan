"""
==============================================================================
AGENT 2 & 3: WYCKOFF STRATEGIST & RISK CRITIC (GEMINI COGNITIVE ENGINE)
Dự án: Kiemcom_chungkhoan
Vai trò: Tiếp nhận Fact Sheet từ Agent 1, phân tích đa chiều gồm:
         - Góc nhìn 1: Phân tích Cung Cầu Thuận (Wyckoff Strategist)
         - Góc nhìn 2: Phản biện Rủi ro (Risk Critic / Devil's Advocate)
==============================================================================
"""

import os
import re
import json
import warnings
from typing import Any, Dict, List, Optional
from src.agents.base_agent import BaseAgent
from src.knowledge_base.auto_playbook_auditor import AutoPlaybookAuditor

# Tắt warning deprecation của google.generativeai
warnings.filterwarnings("ignore", category=FutureWarning)

try:
    import google.generativeai as genai
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False


DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"


def _get_gemini_model_name() -> str:
    m = os.environ.get("GEMINI_MODEL", "").strip()
    if m:
        return m
    try:
        import streamlit as st
        if hasattr(st, "secrets") and "GEMINI_MODEL" in st.secrets:
            val = str(st.secrets["GEMINI_MODEL"]).strip()
            if val:
                return val
    except Exception:
        pass
    return DEFAULT_GEMINI_MODEL


def _sanitize_api_key(raw_key: Any) -> str:
    """Chuẩn hóa API key: loại bỏ khoảng trắng và dấu ngoặc kép/đơn thừa."""
    if not raw_key:
        return ""
    return str(raw_key).strip().strip('"').strip("'").strip()


def _is_valid_gemini_key_format(key: str) -> bool:
    """Kiểm tra định dạng cơ bản của Google AI Studio API Key (không chứa khoảng trắng, không phải Bearer token)."""
    clean = _sanitize_api_key(key)
    if not clean or len(clean) < 20 or any(c.isspace() for c in clean):
        return False
    if clean.lower().startswith("bearer "):
        return False
    return True


def _get_api_key_from_env() -> str:
    key = _sanitize_api_key(os.environ.get("GEMINI_API_KEY", ""))
    if key:
        return key
    try:
        import streamlit as st
        if hasattr(st, "secrets") and "GEMINI_API_KEY" in st.secrets:
            val = _sanitize_api_key(st.secrets["GEMINI_API_KEY"])
            if val:
                return val
    except Exception:
        pass
    for env_path in [".env", "../.env"]:
        if os.path.exists(env_path):
            try:
                with open(env_path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith("GEMINI_API_KEY=") and not line.startswith("#"):
                            val = line.split("=", 1)[1].strip().strip('"').strip("'")
                            if val:
                                return val
            except Exception:
                pass
    return ""


class WyckoffStrategist(BaseAgent):
    """
    Agent 2 & 3: Tích hợp Trí tuệ Phân tích Cung Cầu Thuận (Wyckoff Strategist)
    và Phản biện Rủi ro Đa chiều (Risk Critic / Devil's Advocate).
    """

    def __init__(self) -> None:
        super().__init__(
            name="WyckoffStrategist",
            role="Chiến Lược Gia Wyckoff & Phản Biện Rủi Ro (Dual-View Cognitive Engine)",
        )

    def _format_facts_for_prompt(self, facts: Dict[str, Any]) -> str:
        """Định dạng Fact Sheet JSON thành prompt có cấu trúc sắc sảo."""
        return json.dumps(facts, ensure_ascii=False, indent=2)

    def _generate_deterministic_analysis(self, facts: Dict[str, Any]) -> Dict[str, str]:
        """
        Lõi suy luận định lượng độc lập (Deterministic Engine) chạy offline
        hoặc khi chưa có API Key, trích dẫn chuẩn xác 100% từng phiên từ Fact Sheet.
        """
        symbol = facts.get("symbol", "CP")
        struct = facts.get("structure_metrics", {})
        trend = facts.get("trend_metrics", {})
        shocks = facts.get("shock_vol_bars", [])
        dryups = facts.get("dryup_vol_bars", [])
        vsa_sigs = facts.get("key_vsa_signals", [])

        c_price = trend.get("current_price", 0.0)
        ma20 = trend.get("ma20", 0.0)
        ma50 = trend.get("ma50", 0.0)
        ma200 = trend.get("ma200", 0.0)
        rs_val = trend.get("mansfield_rs", 0.0)
        rs_cat = trend.get("rs_category", "N/A")
        net_pct = struct.get("net_pct_change", 0.0)
        foreign_billion = float(trend.get("foreign_net_val_billion", 0.0))
        fn_shares = float(trend.get("foreign_net_vol_shares", 0.0))
        foreign_str = trend.get("foreign_net_val_str", "")

        # Kiểm tra nhận diện dòng tiền ngoại đảo chiều ngắn hạn:
        # Nếu lũy kế 20 phiên Khối ngoại bán ròng, NHƯNG 2-3 phiên gần nhất mua ròng > 10 tỷ/phiên
        is_foreign_recent_buy = bool(trend.get("foreign_recent_buy_reversal", False))
        daily_timeline = facts.get("daily_flow_timeline", [])
        if not is_foreign_recent_buy and foreign_billion < 0 and daily_timeline:
            recent_f = [float(b.get("foreign_net_val_ty", 0.0) or 0.0) for b in daily_timeline[-3:]]
            if len(recent_f) >= 2:
                last_2 = recent_f[-2:]
                if (all(x > 0 for x in last_2) and any(x >= 10.0 for x in last_2)) or all(x >= 10.0 for x in last_2) or (len(recent_f) == 3 and all(x > 0 for x in recent_f) and any(x >= 10.0 for x in recent_f)):
                    is_foreign_recent_buy = True

        # Làm sạch chuỗi foreign_str (loại bỏ hoàn toàn bất kỳ ghi chú lồng cũ nếu có)
        foreign_str = re.sub(r"\s*\*?\(Lưu ý:.*?\)\*?", "", foreign_str).strip()

        if not foreign_str:
            if abs(foreign_billion) < 2.0:
                foreign_str = f"Dòng tiền Khối ngoại giao dịch trung tính / không đáng kể ({foreign_billion:+.2f} tỷ VNĐ), tác động không lớn đến xu hướng giá."
            elif foreign_billion <= -5.0:
                foreign_str = f"Khối ngoại bán ròng gây sức ép: {abs(foreign_billion):.2f} tỷ VNĐ ({abs(fn_shares):,.0f} CP)"
            elif foreign_billion >= 5.0:
                foreign_str = f"Khối ngoại mua ròng tích cực: +{foreign_billion:.2f} tỷ VNĐ (+{fn_shares:,.0f} CP)"
            elif foreign_billion < 0:
                foreign_str = f"Khối ngoại bán ròng nhẹ: {abs(foreign_billion):.2f} tỷ VNĐ ({abs(fn_shares):,.0f} CP)"
            else:
                foreign_str = f"Khối ngoại mua ròng nhẹ: +{foreign_billion:.2f} tỷ VNĐ (+{fn_shares:,.0f} CP)"
        cvd_div = trend.get("cvd_divergence", "Không")
        dist_h60 = trend.get("distance_to_high_60_pct", 0.0)

        # ---------------------------------------------------------------------
        # GÓC NHÌN 1: CHIẾN LƯỢC GIA WYCKOFF (THUẬN CUNG CẦU)
        # ---------------------------------------------------------------------
        bullish_points = []
        bullish_points.append(
            f"**Động lực giá chu kỳ:** Cổ phiếu ghi nhận biến động ròng **{net_pct:+.2f}%** "
            f"(Biên độ co giãn: **{struct.get('amplitude_pct', 0.0):.2f}%** từ đáy {struct.get('low_min', 0):,.2f} đến đỉnh {struct.get('high_max', 0):,.2f}). "
            f"Sức mạnh giá tương đối Mansfield RS đạt **{rs_val:+.2f}** thuộc nhóm **{rs_cat}**."
        )

        # Phân loại các phiên nổ Vol (shock_vol_bars)
        bull_shocks = [
            s for s in shocks
            if float(s.get("pct_change", 0.0)) > 0 and float(s.get("close_pos", 0.0)) >= 0.55
        ]
        dump_shocks = [
            s for s in shocks
            if float(s.get("pct_change", 0.0)) < 0
            and (float(s.get("pct_change", 0.0)) <= -3.0 or float(s.get("close_pos", 0.0)) <= 0.30)
        ]
        other_shocks = [s for s in shocks if s not in bull_shocks and s not in dump_shocks]

        if bull_shocks:
            shock_desc = []
            for s in bull_shocks[-3:]:
                tag = f" [{s['vsa_short']}]" if s.get("vsa_short") else ""
                s_vol = int(s.get("volume", 0) or 0)
                s_cls = float(s.get("close", 0.0) or 0.0)
                s_pct = float(s.get("pct_change", 0.0) or 0.0)
                s_cpos = float(s.get("close_pos", 0.5) or 0.5)
                s_vrat = float(s.get("vol_ratio", 1.0) or 1.0)
                shock_desc.append(
                    f"ngày **{s.get('date', 'N/A')}** (Khối lượng: **{s_vol:,} CP**, gấp **{s_vrat:.2f}x MA20**, đóng cửa {s_cls:,.2f} {s_pct:+.2f}%, vị trí {s_cpos*100:.0f}%{tag})"
                )
            bullish_points.append(
                f"**Dòng tiền lớn chủ động hấp thụ và kéo giá (Smart Money Drive):** Xuất hiện {len(bull_shocks)} phiên bùng nổ thanh khoản đẩy giá quyết đoán: "
                f"{'; '.join(shock_desc)}. Phe Mua hoàn toàn làm chủ cuộc chơi và sẵn sàng hấp thụ lượng hàng bán ra ở vùng giá cao."
            )
        elif not shocks:
            pass
        else:
            # Có phiên nổ Vol nhưng không phải phiên đẩy giá
            bullish_points.append(
                "**Lưu ý dòng tiền chu kỳ:** Chu kỳ chưa ghi nhận phiên bùng nổ đẩy giá quyết đoán (thiếu vắng xung lực SOS bứt phá rõ nét từ dòng tiền lớn)."
            )

        if dryups or any(v["code"] in ("TEST", "NS") for v in vsa_sigs):
            dry_desc = []
            for d in dryups[-2:]:
                dry_desc.append(f"ngày **{d['date']}** (Vol cạn kiệt chỉ **{d['vol_ratio']:.2f}x MA20**, Spread nén hẹp {d['spread_ratio']:.2f}x)")
            test_sigs = [v for v in vsa_sigs if v["code"] in ("TEST", "NS")]
            sig_notes = ", ".join(f"[{t['code']} ngày {t['date']}]" for t in test_sigs)
            bullish_points.append(
                f"**Kiểm định cạn cung (Test for Supply):** Chu kỳ ghi nhận các nhịp rũ bỏ cạn kiệt thanh khoản tại {', '.join(dry_desc)}"
                + (f" với các tín hiệu xác nhận: {sig_notes}." if sig_notes else ".")
                + " Lượng cung trôi nổi giá thấp đã được thu gom chặt chẽ."
            )

        # Xu hướng MA & Cấu trúc kỹ thuật
        close_now = c_price
        if close_now < ma20 and close_now < ma50:
            structure_desc = (
                f"⚠️ **Cấu trúc kỹ thuật suy yếu (Kênh dưới MA):** Giá hiện tại ({close_now:.2f}) "
                f"đang nằm dưới các đường trung bình ngắn và trung hạn MA20 ({ma20:.2f}) và MA50 ({ma50:.2f}), "
                f"tiềm ẩn rủi ro giảm quán tính hoặc chỉ là các nhịp hồi phục kỹ thuật ngắn hạn."
            )
        elif close_now >= ma20 and close_now >= ma50:
            structure_desc = (
                f"✅ **Cấu trúc kỹ thuật vững chắc:** Giá hiện tại ({close_now:.2f}) "
                f"đang giữ vững trên MA20 ({ma20:.2f}) và MA50 ({ma50:.2f}), duy trì kênh tăng trưởng tích cực."
            )
        else:
            structure_desc = (
                f"🔄 **Cấu trúc kỹ thuật giằng co (Kiểm định MA):** Giá hiện tại ({close_now:.2f}) "
                f"đang đan xen giữa MA20 ({ma20:.2f}) và MA50 ({ma50:.2f}), cần thêm phiên xác nhận bứt phá rõ nét."
            )

        if foreign_billion >= 5.0:
            foreign_bull_desc = f" {foreign_str} trong chu kỳ, tạo xung lực tích lũy vững chắc."
        elif 2.0 <= foreign_billion < 5.0:
            foreign_bull_desc = f" {foreign_str} trong chu kỳ."
        elif abs(foreign_billion) < 2.0:
            foreign_bull_desc = f" {foreign_str}"
        elif foreign_billion <= -5.0:
            foreign_bull_desc = f" ({foreign_str} trong chu kỳ)."
        else:
            foreign_bull_desc = f" ({foreign_str} trong chu kỳ)."

        bullish_points.append(
            f"{structure_desc}{foreign_bull_desc}".strip()
        )

        if is_foreign_recent_buy:
            bullish_points.append(
                "⭐ **Dòng tiền Khối ngoại đảo chiều mua gom ngắn hạn:** Dù chu kỳ bán ròng, "
                "Khối ngoại đã có tín hiệu đảo chiều mua gom tích cực trở lại trong các phiên gần nhất (> 10 tỷ/phiên)."
            )

        dist_h52w = float(trend.get("dist_high_52w_pct", -99.0))
        is_bo52w = bool(trend.get("is_breakout_52w", False))
        if is_bo52w or dist_h52w >= -3.0:
            bullish_points.append(
                "🌟 **Cổ Phiếu Vượt Đỉnh 52 Tuần / Vùng Bầu Trời Xanh (Blue Sky Expansion):** "
                "Giá chính thức vượt đỉnh cao nhất 1 năm qua. Cổ phiếu không còn nguồn cung kẹp hàng lơ lửng, "
                "xác nhận bước vào pha dẫn sóng mạnh nhất theo quy chuẩn O'Neil & Minervini."
            )

        # Dấu ấn Tạo Đáy 2 Sớm hơn VN-Index (Higher Low Divergence)
        is_higher_low = bool(trend.get("is_higher_low", False) or facts.get("is_higher_low", False))
        if is_higher_low:
            bullish_points.append(
                "💎 **Dấu ấn dòng tiền đỡ giá sớm (Higher Low Divergence):** "
                "Trong khi chỉ số VN-Index tiếp tục thủng đáy thiết lập mức thấp mới, "
                "cổ phiếu đã giữ vững thành công vùng hỗ trợ đáy cũ và hình thành đáy sau cao hơn (Higher Low). "
                "Đây là đặc trưng điển hình của nhóm Cổ phiếu Dẫn dắt (Leader) sẵn sàng bứt phá đầu tiên khi thị trường chung chững lại đà giảm."
            )

        # Định vị mắt xích trong Chu trình Sức Mạnh Wyckoff (Bullish Lifecycle)
        # Chuỗi: Hấp thụ (EVR-A) -> Rũ cung (Spring/Shakeout) -> Test cung -> Cạn cung (NS) -> Cầu thắng (SOS) -> Bứt phá (JAC) -> Giữ hỗ trợ (LPS)
        sos_signals = [
            v for v in vsa_sigs
            if v.get("code") in ("SOS", "ABS-EXP") or "SOS" in str(v.get("signal_name", "")).upper()
        ]

        latest_sos = sos_signals[-1] if sos_signals else None
        sos_bars_ago = -1
        sos_mid = 0.0

        if latest_sos:
            if "bars_ago" in latest_sos and latest_sos["bars_ago"] is not None:
                sos_bars_ago = int(latest_sos["bars_ago"])
            elif daily_timeline:
                t_dates = [b.get("date") for b in daily_timeline]
                if latest_sos.get("date") in t_dates:
                    sos_bars_ago = len(t_dates) - 1 - t_dates.index(latest_sos.get("date"))
                elif latest_sos.get("date") == struct.get("end_date"):
                    sos_bars_ago = 0

            # Fallback xác định bars_ago
            if sos_bars_ago == -1:
                shocks_sos = [
                    s for s in shocks
                    if s.get("vsa_short") in ("SOS", "ABS-EXP") or s.get("date") == latest_sos.get("date")
                ]
                if shocks_sos and "bars_ago" in shocks_sos[-1]:
                    sos_bars_ago = int(shocks_sos[-1]["bars_ago"])
                elif latest_sos.get("date") == struct.get("end_date"):
                    sos_bars_ago = 0
                else:
                    try:
                        d_sos = pd.to_datetime(latest_sos.get("date"))
                        d_end = pd.to_datetime(struct.get("end_date", d_sos))
                        sos_bars_ago = max(int(np.busday_count(d_sos.strftime("%Y-%m-%d"), d_end.strftime("%Y-%m-%d"))), 0)
                    except Exception:
                        sos_bars_ago = 10

            # Tính điểm 50% thân nến SOS
            sos_c = float(latest_sos.get("close", c_price))
            sos_o = float(latest_sos.get("open", sos_c * 0.96))
            if sos_o == sos_c:
                for s in shocks:
                    if s.get("date") == latest_sos.get("date"):
                        s_c = float(s.get("close", sos_c))
                        s_pct = float(s.get("pct_change", 4.0))
                        sos_o = s_c / (1.0 + s_pct / 100.0)
                        sos_c = s_c
                        break
            sos_mid = (sos_o + sos_c) / 2.0 if sos_c > sos_o else sos_c * 0.98

        recent_codes_3 = [v.get("code", "") for v in vsa_sigs[-3:]] if vsa_sigs else []
        recent_sigs_3 = [v.get("signal", "") for v in vsa_sigs[-3:]] if vsa_sigs else []

        # Tìm nến Spring / Test Spring gần nhất trong chu kỳ
        spring_signals = [
            v for v in vsa_sigs
            if v.get("code") in ("SPRING", "TEST-SP") or "SPRING" in str(v.get("signal_name", "")).upper()
        ]
        latest_spring = spring_signals[-1] if spring_signals else None
        spring_low = 0.0
        spring_bars_ago = -1
        if latest_spring:
            spring_low = float(latest_spring.get("low", 0.0))
            if spring_low <= 0:
                spring_low = float(latest_spring.get("close", c_price) * 0.97)
            if "bars_ago" in latest_spring and latest_spring["bars_ago"] is not None:
                spring_bars_ago = int(latest_spring["bars_ago"])
            elif daily_timeline:
                t_dates = [b.get("date") for b in daily_timeline]
                if latest_spring.get("date") in t_dates:
                    spring_bars_ago = len(t_dates) - 1 - t_dates.index(latest_spring.get("date"))

        # Kiểm tra nến nổ SOS / ABS-EXP hoặc nến tăng quyết đoán trong 2 phiên gần nhất
        last_bar = facts.get("last_bar", {})
        lb_code = str(last_bar.get("vsa_short", "") or "")
        lb_pct = float(last_bar.get("pct_change", 0.0) or 0.0)
        lb_vol = float(last_bar.get("vol_ratio", 1.0) or 1.0)

        recent_shocks_sos_exp = [
            s for s in shocks
            if int(s.get("bars_ago", 99)) <= 2
            and (
                s.get("vsa_short") in ("SOS", "ABS-EXP")
                or (float(s.get("pct_change", 0.0)) >= 3.5 and float(s.get("vol_ratio", 0.0)) >= 1.3)
            )
        ]
        recent_vsa_sos_exp = [
            v for v in vsa_sigs
            if int(v.get("bars_ago", 99)) <= 2
            and (
                v.get("code") in ("SOS", "ABS-EXP")
                or any(k in str(v.get("signal_name", "")).upper() for k in ["SOS", "ABSORPTION", "BÙNG NỔ", "EXPANSION"])
                or (float(v.get("spread_ratio", 1.0)) >= 1.3 and float(v.get("vol_ratio", 1.0)) >= 1.3)
            )
        ]
        has_recent_sos_or_exp = bool(
            (lb_code in ("SOS", "ABS-EXP") or (lb_pct >= 3.5 and lb_vol >= 1.3))
            or recent_shocks_sos_exp
            or recent_vsa_sos_exp
            or (latest_sos and 0 <= sos_bars_ago <= 2)
        )

        # RÀNG BUỘC ĐỊNH VỊ CHU TRÌNH WYCKOFF CHUẨN XÁC:
        supply_3check = facts.get("supply_exhaustion_3check", {}) or {}
        p_base_low = float(supply_3check.get("p_base_low", 0.0) or 0.0)
        veto_dates_set = set(str(d) for d in (supply_3check.get("veto_dates", []) or []) if d)
        if shocks:
            for s in shocks:
                s_cpos = float(s.get("close_pos", 0.5) or 0.5)
                if s_cpos > 1.0:
                    s_cpos = s_cpos / 100.0
                if (
                    float(s.get("pct_change", 0.0) or 0.0) <= -2.5
                    and s_cpos <= 0.25
                    and float(s.get("vol_ratio", 0.0) or 0.0) > 1.0
                ):
                    if s.get("date"):
                        veto_dates_set.add(str(s["date"]))
        all_veto_dates = sorted(veto_dates_set)
        veto_triggered = bool(supply_3check.get("veto_triggered", False) or len(all_veto_dates) > 0)

        rs_slope_val = float(trend.get("rs_slope", 0.0) or 0.0)
        recent_3_flow = flow[-3:] if len(flow) >= 3 else []
        foreign_3d_sell = bool(
            len(recent_3_flow) == 3
            and all(float(f.get("foreign_net", 0.0) or 0.0) < 0 for f in recent_3_flow)
        )
        rs_foreign_veto = bool(rs_slope_val < -5.0 and foreign_3d_sell)

        is_failed_spring = bool(
            latest_spring
            and spring_low > 0
            and close_now < spring_low
            and (p_base_low <= 0 or close_now < p_base_low)
        )

        # 1. Cảnh báo Bẫy Rũ Bỏ Thất Bại (Failed Spring / Structural Breakdown)
        # CHỈ kích hoạt khi close_now < spring_low VÀ close_now < P_base (tuyệt đối không chỉ vì dưới MA20)
        if is_failed_spring:
            bullish_points.append(
                "⚠️ **Cảnh báo Bẫy Rũ Bỏ Thất Bại (Failed Spring / Structural Breakdown):** "
                "Cổ phiếu xuất hiện nhịp nhúng Spring nhưng lực cầu đỡ giá không duy trì được, "
                "giá đã bị bán xuyên thủng cả đáy Spring lẫn đáy Selling Climax (P_base). "
                "Cấu trúc tích lũy bị phá vỡ, chuyển sang pha thoái lui tìm đáy cân bằng mới."
            )
        # 2. VETO RULE OVERRIDE: Ép trạng thái về Bước 3 (Tái kiểm định cung • VETO = True)
        elif veto_triggered or rs_foreign_veto:
            veto_dates_str = ", ".join(all_veto_dates)
            veto_dt_note = f" (các phiên: {veto_dates_str})" if veto_dates_str else ""
            rs_note = (
                f" Kết hợp RS dốc âm mạnh ({rs_slope_val:.2f}) và Khối ngoại bán ròng 3 phiên liên tiếp."
                if rs_foreign_veto
                else ""
            )
            bullish_points.append(
                f"⚠️ **Bước 3 (Tái kiểm định cung • VETO = True):** Xuất hiện phiên bán tháo mạnh{veto_dt_note} "
                f"(giảm <= -2.5%, đóng cửa sát đáy <= 25%, Vol > 1.0x MA20) phủ quyết trạng thái cạn cung.{rs_note} "
                f"Không gắn định vị Cầu thắng / SOS / JAC; cổ phiếu buộc phải tái kiểm định nguồn cung trước khi xem xét bứt phá."
            )
        # 3. Cảnh báo Nhịp thoái lui kiểm định thất bại (Post-SOS Breakdown)
        elif latest_sos and sos_bars_ago > 5 and close_now < ma20:
            bullish_points.append(
                "🎯 **Định vị Chu trình:** Nhịp thoái lui kiểm định thất bại / Gãy kênh hỗ trợ ngắn hạn (Post-SOS Breakdown). "
                "Cổ phiếu đã đánh mất xung lực của nến SOS trước đó và cần tái tích lũy lại nền giá mới."
            )
        # 3. ƯU TIÊN CAO: VỪA NỔ NẾN SOS / ABS-EXP HOẶC TĂNG QUYẾT ĐOÁN TRONG 2 PHIÊN GẦN NHẤT VÀ VƯỢT MA20:
        elif has_recent_sos_or_exp and close_now >= ma20:
            bullish_points.append(
                "🎯 **Định vị Chu trình Sức Mạnh Wyckoff: Cầu thắng / Bứt phá khỏi nền rũ (SOS / Jump Across the Creek - JAC):** "
                "Sau chuỗi rũ bỏ và kiểm định cạn cung, dòng tiền lớn đã chính thức nhập cuộc đẩy giá quyết đoán vượt qua đường trung bình ngắn hạn MA20. "
                "Cổ phiếu chuyển sang pha tăng tốc ngắn hạn, canh các nhịp thoái lui kiểm định (LPS) để tối ưu điểm vào lệnh."
            )
        elif "LPS" in recent_codes_3 or any("LPS" in s for s in recent_sigs_3):
            if close_now >= ma20:
                bullish_points.append(
                    "🎯 **Định vị Chu trình Sức Mạnh Wyckoff:** Cổ phiếu đang ở mắt xích then chốt **Giữ hỗ trợ (LPS sau SOS)** "
                    "- nhịp rũ bỏ cạn cung cuối cùng kiểm định thân nến SOS thành công, chuẩn bị kích hoạt sóng đẩy giá Markup mạnh nhất."
                )
            else:
                bullish_points.append(
                    "🎯 **Định vị Chu trình:** Nhịp thoái lui kiểm định thất bại / Gãy kênh hỗ trợ ngắn hạn (Post-SOS Breakdown). "
                    "Cổ phiếu đã đánh mất xung lực của nến SOS trước đó và cần tái tích lũy lại nền giá mới."
                )
        elif latest_sos and (0 <= sos_bars_ago <= 3) and close_now >= ma20 and close_now >= sos_mid:
            bullish_points.append(
                "🎯 **Định vị Chu trình Sức Mạnh Wyckoff:** Cổ phiếu đang ở mắt xích **Cầu thắng / Bứt phá (SOS / JAC)** "
                "- nến tăng bùng nổ biên độ rộng đi kèm khối lượng vượt trội, xác nhận Smart Money chính thức làm chủ trận địa."
            )
        elif latest_sos and close_now < ma20:
            bullish_points.append(
                "🎯 **Định vị Chu trình:** Nhịp thoái lui kiểm định thất bại / Gãy kênh hỗ trợ ngắn hạn (Post-SOS Breakdown). "
                "Cổ phiếu đã đánh mất xung lực của nến SOS trước đó và cần tái tích lũy lại nền giá mới."
            )
        elif "TEST-SP" in recent_codes_3 or any("Test Spring" in s for s in recent_sigs_3):
            if not is_failed_spring:
                bullish_points.append(
                    "🎯 **Định vị Chu trình Sức Mạnh Wyckoff:** Cổ phiếu đang ở mắt xích **Kiểm định sau Spring (Test Spring)** "
                    "- nến nén biên độ hẹp với thanh khoản cạn kiệt kiểm tra lại vùng rũ đáy, xác nhận áp lực cung trôi nổi đã được triệt tiêu hoàn toàn."
                )
            else:
                bullish_points.append(
                    "⚠️ **Cảnh báo Bẫy Rũ Bỏ Thất Bại (Failed Spring / Structural Breakdown):** "
                    "Cổ phiếu xuất hiện nhịp nhúng Spring nhưng lực cầu đỡ giá không duy trì được, "
                    "giá đã bị bán xuyên thủng cả đáy Spring lẫn đáy Selling Climax (P_base). "
                    "Cấu trúc tích lũy bị phá vỡ, chuyển sang pha thoái lui tìm đáy cân bằng mới."
                )
        elif "SPRING" in recent_codes_3 or any("Spring" in s for s in recent_sigs_3):
            if not is_failed_spring:
                bullish_points.append(
                    "🎯 **Định vị Chu trình Sức Mạnh Wyckoff:** Cổ phiếu đang ở mắt xích **Rũ cung đáy (Spring / Shakeout)** "
                    "- hành động nhúng thủng hỗ trợ bẫy phe bán rồi rút chân quyết liệt, báo hiệu giai đoạn gom hàng cuối cùng của Smart Money."
                )
            else:
                bullish_points.append(
                    "⚠️ **Cảnh báo Bẫy Rũ Bỏ Thất Bại (Failed Spring / Structural Breakdown):** "
                    "Cổ phiếu xuất hiện nhịp nhúng Spring nhưng lực cầu đỡ giá không duy trì được, "
                    "giá đã bị bán xuyên thủng cả đáy Spring lẫn đáy Selling Climax (P_base). "
                    "Cấu trúc tích lũy bị phá vỡ, chuyển sang pha thoái lui tìm đáy cân bằng mới."
                )
        elif any(c in ("TEST", "NS") for c in recent_codes_3):
            bullish_points.append(
                "🎯 **Định vị Chu trình Sức Mạnh Wyckoff:** Cổ phiếu đang ở mắt xích **Cạn cung (No Supply / Test Cung)** "
                "- lực bán suy kiệt hoàn toàn sau các nhịp rung lắc, chỉ cần một lực cầu kích hoạt nhẹ là giá sẵn sàng bứt phá."
            )
        elif "EVR-A" in recent_codes_3 or any("Hấp thụ" in s for s in recent_sigs_3):
            bullish_points.append(
                "🎯 **Định vị Chu trình Sức Mạnh Wyckoff:** Cổ phiếu đang ở mắt xích **Hấp thụ cung nền giá (EVR-A)** "
                "- dòng tiền lớn âm thầm gom hàng hấp thụ toàn bộ áp lực bán tại vùng cản/nền tích lũy."
            )

        # STATE OVERRIDE BẮT BUỘC KHI VETO RULE KÍCH HOẠT:
        # Loại bỏ hoàn toàn các câu nhận định "Cạn cung / Sẵn sàng bứt phá / Thu gom chặt chẽ"
        if veto_triggered:
            override_blockers = ("cạn cung", "sẵn sàng bứt phá", "thu gom chặt chẽ", "kiệt cung", "lực bán suy kiệt")
            cleaned_bullish = []
            for bp in bullish_points:
                bp_low = bp.lower()
                if "veto rule triggered" not in bp_low and any(b in bp_low for b in override_blockers):
                    continue
                cleaned_bullish.append(bp)
            bullish_points = cleaned_bullish

        bullish_text = "\n".join(f"- {p}" for p in bullish_points)

        # ---------------------------------------------------------------------
        # GÓC NHÌN 2: PHẢN BIỆN RỦI RO (RISK CRITIC / DEVIL'S ADVOCATE)
        # ---------------------------------------------------------------------
        risk_points = []

        # 1. Phiên nổ Vol bán tháo quyết liệt (Panic Selling / Heavy Dumping)
        if dump_shocks:
            dump_desc = []
            for s in dump_shocks[-3:]:
                if (
                    s.get("vsa_short") == "EVR-A"
                    or s.get("signal_code") == "EVR-A"
                    or abs(float(s.get("pct_change", 0.0) or 0.0)) < 1.0
                ):
                    continue
                tag = f" [{s['vsa_short']}]" if s.get("vsa_short") else ""
                dump_desc.append(
                    f"phiên ngày **{s['date']}** (Khối lượng gấp **{s['vol_ratio']:.2f}x MA20**, giá sụt giảm sâu **{s['pct_change']:+.2f}%**, đóng cửa sát đáy {s['close_pos']*100:.0f}%{tag})"
                )
            if dump_desc:
                risk_points.append(
                    f"**Áp lực Bán tháo quyết liệt (Panic Selling / Heavy Dumping):** Ghi nhận {len(dump_desc)} phiên nổ thanh khoản xả hàng ồ ạt: "
                    f"{'; '.join(dump_desc)}. Phe Bán hoàn toàn áp đảo đẩy giá rơi tự do, dòng tiền lớn thoát vị thế quyết liệt."
                )
        elif other_shocks:
            other_bear = [s for s in other_shocks if float(s.get("pct_change", 0.0)) < 0]
            if other_bear:
                bear_desc = [f"ngày {s['date']} ({s['pct_change']:+.2f}%, Vol {s['vol_ratio']:.2f}x)" for s in other_bear[-2:]]
                risk_points.append(
                    f"**Áp lực Cung điều chỉnh khối lượng lớn:** Các phiên nổ Vol nhưng giá giảm: {', '.join(bear_desc)} cho thấy lượng cung vẫn liên tục tuôn ra ở các nhịp rung lắc."
                )

        # Cảnh báo áp lực thoái vốn của khối ngoại nếu bán ròng gây sức ép
        if foreign_billion <= -5.0:
            risk_points.append(
                f"**Áp lực thoái vốn của khối ngoại:** {foreign_str} trong chu kỳ, tạo thêm nguồn cung bán ròng gây sức ép cản trở đà tăng."
            )
        elif -5.0 < foreign_billion <= -2.0:
            risk_points.append(
                f"**Khối ngoại bán ròng:** {foreign_str} trong chu kỳ."
            )

        # 2. Râu trên dài ở phiên nổ vol (Áp lực bán dội ngược)
        high_wick_bars = [s for s in shocks if s.get("upper_wick_pct", 0) >= 35.0]
        if high_wick_bars:
            wick_details = [f"phiên {b['date']} (Râu trên {b['upper_wick_pct']:.1f}%, Vol {b['vol_ratio']:.2f}x)" for b in high_wick_bars]
            risk_points.append(
                f"**Áp lực bán dội ngược tại vùng giá cao:** Ghi nhận râu nến trên dài ở các phiên nổ khối lượng: {', '.join(wick_details)}. "
                f"Điều này chứng tỏ lượng hàng chốt lời hoặc cung cản đối ứng trên vùng giá cao vẫn còn hiện hữu, chưa được hấp thụ triệt để một lượt."
            )

        # 3. Áp lực đỉnh cũ 60 phiên
        if dist_h60 < 0 and dist_h60 >= -8.0:
            risk_points.append(
                f"**Cản tâm lý đỉnh 60 phiên:** Giá đang áp sát đỉnh 60 phiên ({trend.get('rolling_high_60', 0):,.2f}, cách {dist_h60:.2f}%). "
                f"Vùng này thường tích tụ lượng nhà đầu tư kẹp hàng cũ sẵn sàng bán hòa vốn khi giá kéo lên."
            )
        elif dist_h60 < -12.0:
            risk_points.append(
                f"**Kháng cự phía trên dày đặc:** Cổ phiếu vẫn đang cách đỉnh 60 phiên khá xa ({dist_h60:.2f}%), "
                f"quá trình đi lên sẽ gặp nhiều cản kỹ thuật rung lắc mạnh."
            )

        # 4. Phân kỳ CVD hoặc MA200 & Bóc tách Orderflow CVD ngắn hạn
        # Đối chiếu cvd_delta của 2 phiên gần nhất so với phiên tăng trước đó:
        # Nếu tổng bán chủ động (CVD âm) của các phiên chỉnh >= 50% lực mua phiên tăng:
        daily_timeline = facts.get("daily_flow_timeline", [])
        if len(daily_timeline) >= 3:
            # 2 phiên gần nhất
            bar_last = daily_timeline[-1]
            bar_prev = daily_timeline[-2]
            delta_2p = float(bar_last.get("volume_delta", 0.0)) + float(bar_prev.get("volume_delta", 0.0))
            
            # Tìm phiên tăng nổ Vol gần nhất trước 2 phiên này
            prior_bars = daily_timeline[:-2]
            bull_delta = 0.0
            for pb in reversed(prior_bars):
                p_delta = float(pb.get("volume_delta", 0.0))
                p_pct = float(pb.get("close", 0.0)) - float(pb.get("open", pb.get("close", 0.0)))
                if p_delta > 0:
                    bull_delta = p_delta
                    break

            if delta_2p < 0 and bull_delta > 0 and abs(delta_2p) >= 0.5 * bull_delta:
                risk_points.append(
                    f"⚠️ **Áp lực bán chủ động ngắn hạn dâng cao (CVD âm lớn sau phiên nổ Vol):** "
                    f"Tổng Volume Delta 2 phiên gần nhất ghi nhận mức bán ròng ({delta_2p:+,.0f} CP) "
                    f"chiếm tới {abs(delta_2p)/bull_delta * 100:.0f}% lực mua chủ động của phiên tăng trước đó (+{bull_delta:,.0f} CP). "
                    f"Điều này chứng tỏ một bộ phận dòng tiền lớn đang chốt lời T+. Cần chờ lực bán suy kiệt trước khi mở vị thế."
                )

        # Phân tách bối cảnh Phân kỳ Âm CVD vs Khối Ngoại Mua Ròng (Hấp Thụ Cung Thụ Động - Passive Absorption)
        foreign_cum_val = float(trend.get("foreign_net_val_cum", 0.0) or 0.0)
        # Chuẩn hóa giá trị lũy kế nếu theo đơn vị VNĐ hay Tỷ VNĐ
        foreign_cum_ty = foreign_cum_val / 1e9 if abs(foreign_cum_val) > 1e6 else foreign_cum_val
        is_neg_cvd = ("Phân kỳ Âm" in cvd_div or "Áp lực Cung" in cvd_div)

        if is_neg_cvd and foreign_cum_ty > 50.0:
            risk_points.append(
                f"⚡ **Cân Bằng Cung Cầu Thụ Động (Passive Absorption):** Áp lực bán chủ động dâng cao (CVD âm), "
                f"tuy nhiên dòng tiền Khối Ngoại đang tích cực kê lệnh mua đối ứng hấp thụ toàn bộ (+{foreign_cum_ty:.2f} tỷ). "
                f"Giá không bị gãy sâu mà giữ vững nền MA20 ({ma20:,.2f}), cho thấy Smart Money đang âm thầm gom hàng thụ động."
            )
        elif "Phân kỳ Âm" in cvd_div:
            risk_points.append(
                f"**Cảnh báo phân kỳ âm CVD:** Chỉ báo Orderflow ghi nhận `{cvd_div}`, phản ánh áp lực bán chủ động của phe Bán đang đối ứng mạnh khi giá tiến vào vùng cản."
            )

        if not trend.get("above_ma200") and ma200 > 0:
            risk_points.append(
                f"**Rào cản xu hướng dài hạn:** Giá hiện tại ({c_price:,.2f}) vẫn nằm dưới đường trung bình MA200 ({ma200:,.2f}), đòi hỏi thêm thời gian tích lũy để đảo chiều xu hướng trung dài hạn."
            )

        # Đối chiếu với Bộ Não Playbook Bẫy Giá Thất Bại (Inherited Knowledge)
        if high_wick_bars and "Phân kỳ Âm" in cvd_div:
            risk_points.append(
                "🚨 **Đối chiếu Playbook Bẫy Giá (CASE_BULLTRAP_FAILED_BREAKOUT):** Cổ phiếu có đặc điểm tương đồng với ca bẫy giá kinh điển: Nổ Vol lớn nhưng râu trên dài kèm CVD phân kỳ âm. Bài học cảnh báo: Tuyệt đối không mua đuổi khi gặp phân kỳ âm CVD và râu nến dài tại kháng cự đỉnh cũ."
            )
        has_false_test = any(d.get("close_pos", 1.0) <= 0.45 for d in dryups)
        if has_false_test:
            risk_points.append(
                "⚠️ **Cảnh giác bẫy cạn cung ảo (CASE_FALSE_TEST_BREAKDOWN):** Xuất hiện phiên nén thanh khoản nhưng giá đóng cửa ở nửa dưới thân nến. Đây là dạng 'No Demand' (Tăng thiếu cầu) thay vì Test Cung chuẩn (vốn bắt buộc phải rút chân đóng cửa nửa trên)."
            )

        # Đối soát Chu trình Phân Phối Wyckoff (Bearish Lifecycle):
        # Chuỗi: Hưng phấn (BC) -> Không tiến (EVR-D) -> Phân phối ngầm -> Vượt đỉnh thất bại (UT) -> Cạn cầu (ND) -> Gãy hỗ trợ -> Đảo chiều đỉnh
        has_bc = any(v.get("code") == "BC" or "Buying Climax" in v.get("signal", "") for v in vsa_sigs[-5:])
        has_ut = any(v.get("code") == "UT" or "Upthrust" in v.get("signal", "") for v in vsa_sigs[-5:])
        has_evrd = any(v.get("code") == "EVR-D" or "Phân phối ngầm" in v.get("signal", "") for v in vsa_sigs[-5:])
        has_nd = any(v.get("code") == "ND" or "No Demand" in v.get("signal", "") for v in vsa_sigs[-3:])

        if has_bc:
            risk_points.append(
                "🚨 **Đối soát Chu trình Phân Phối (Cảnh báo Cao trào Mua - BC):** Xuất hiện mắt xích **Buying Climax (Mua cao trào)** "
                "sau nhịp tăng dốc với khối lượng khớp lệnh cực đại nhưng xuất hiện râu nến trên dài hoặc đóng cửa tụt đỉnh. "
                "Cảnh báo Smart Money đang lợi dụng sự hưng phấn của đám đông để phân phối lượng hàng lớn ra thị trường."
            )
        elif has_ut:
            risk_points.append(
                "🚨 **Đối soát Chu trình Phân Phối (Bẫy tăng giá - UT):** Xuất hiện mắt xích **Vượt đỉnh thất bại (Upthrust / Climax)**, "
                "giá vượt đỉnh ngắn hạn nhưng bị lực bán dội ngược ép đóng cửa sát đáy nến với Vol lớn."
            )
        elif has_evrd:
            risk_points.append(
                "🚨 **Đối soát Chu trình Phân Phối (Phân phối ngầm - EVR-D):** Xuất hiện mắt xích **Nỗ lực không kết quả (EVR-D)** "
                "tại vùng giá cao, khối lượng khớp rất lớn nhưng giá không thể bứt phá, cho thấy cung xả ngầm chặn đứng đà tăng."
            )
        elif has_nd:
            risk_points.append(
                "⚠️ **Đối soát Chu trình Phân Phối (Tăng thiếu cầu - ND):** Xuất hiện mắt xích **No Demand (Tăng thiếu cầu)**, "
                "giá tăng thân hẹp với thanh khoản cạn kiệt cho thấy dòng tiền lớn từ chối mua đẩy giá ở vùng cao, tiềm ẩn bẫy hồi phục kỹ thuật."
            )

        # 4. Điểm vi phạm kịch bản (Invalidation Trigger) - Đồng bộ 100% với Fact Sheet và Risk Manager
        default_sl = round(c_price * 0.95, 2)
        rm = facts.get("risk_metrics", {})
        invalidation_price = float(
            facts.get("sl_price")
            or rm.get("suggested_sl", 0.0)
            or default_sl
        )
        sl_pct = float(
            rm.get("sl_pct", 0.0)
            or round(abs((c_price - invalidation_price) / max(c_price, 1e-4)) * 100.0, 1)
        )
        lowest_swing_low = float(
            rm.get("reference_low", 0.0)
            or struct.get("low_min", invalidation_price)
        )
        stop_loss = invalidation_price

        risk_points.append(
            f"**ĐIỂM VI PHẠM KỊCH BẢN (STRUCTURAL INVALIDATION):** Ngưỡng kích hoạt Stop Loss: **{stop_loss:,.2f}** (-{sl_pct:.1f}%). "
            f"Điểm gãy hoàn toàn cấu trúc tích lũy (Structural Invalidation): **{lowest_swing_low:,.2f}**. "
            f"Nếu giá bị bán xuyên thủng mốc này kèm thanh khoản lớn (> 1.2x MA20), vị thế phải được kích hoạt thanh lý kỷ luật ngay để bảo toàn vốn."
        )

        risk_text = "\n".join(f"- {p}" for p in risk_points)

        return {
            "bullish_analysis": bullish_text,
            "risk_critique": risk_text,
        }

    def _call_gemini_cognitive(
        self,
        facts: Dict[str, Any],
        api_key: str,
    ) -> Optional[Dict[str, str]]:
        """Gọi Google Gemini để xử lý nhận thức sâu sắc."""
        clean_key = _sanitize_api_key(api_key)
        if not clean_key:
            return None

        if not _is_valid_gemini_key_format(clean_key):
            self._last_api_error = (
                "❌ Lỗi 401 / Sai định dạng API Key: Kiểm tra lại `GEMINI_API_KEY` trong Secrets/.env "
                "(không chứa ngoặc kép, khoảng trắng hay `Bearer `). Đã chuyển sang Lõi Định Lượng."
            )
            return None

        facts_json = self._format_facts_for_prompt(facts)
        symbol = facts.get("symbol", "CP")

        auditor = AutoPlaybookAuditor()
        playbook_ctx = auditor.get_playbook_prompt_context()

        system_instruction = (
            "Bạn là Chiến Lược Gia Trưởng Wyckoff & Phản Biện Rủi Ro Định Lượng (Chief Wyckoff Strategist & Risk Critic). "
            "Nhiệm vụ của bạn là tiếp nhận Fact Sheet JSON định lượng chính xác 100% từ Agent 1 và đối chiếu với "
            "BỘ NÃO PLAYBOOK ĐÃ KIỂM CHỨNG TỰ ĐỘNG để xuất bản bài phân tích gồm 2 phần bắt buộc:\n\n"
            "### GÓC NHÌN 1: PHÂN TÍCH CUNG CẦU THUẬN (WYCKOFF STRATEGIST)\n"
            "- Trích dẫn đích danh từng phiên bùng nổ Vol (nêu rõ ngày YYYY-MM-DD, khối lượng cổ phiếu, tỷ lệ gấp mấy lần MA20, biến động giá).\n"
            "  * QUY TẮC CHIỀU NỔ VOL: Chỉ khi pct_change > 0 và close_pos >= 0.55 mới được diễn giải là 'Dòng tiền lớn chủ động hấp thụ và kéo giá'.\n"
            "- Trích dẫn đích danh phiên rũ cạn cung (Test Cung, No Supply) và bối cảnh tích lũy/tái hấp thụ của Smart Money.\n"
            "- Đánh giá cấu trúc giá so với MA20, MA50, MA200 và Mansfield RS.\n"
            "- ĐỊNH VỊ CHU TRÌNH SỨC MẠNH (BULLISH LIFECYCLE): Chuỗi mắt xích chuẩn: Hấp thụ (EVR-A) -> Rũ cung (Spring/Shakeout) -> Test cung (Test Cung / Test-SP) -> Cạn cung (NS) -> Cầu thắng (SOS) -> Bứt phá (JAC) -> Giữ hỗ trợ (LPS). BẮT BUỘC xác định rõ: Cổ phiếu hiện tại đang nằm ở mắt xích nào trong chu trình sức mạnh này?\n"
            "  * NẾU VỪA NỔ NẾN SOS / ABS-EXP: Nếu cổ phiếu vừa nổ nến SOS hoặc ABS-EXP trong 2 phiên gần nhất (hoặc tăng >= +3.5% kèm Vol >= 1.3x MA20) và giá vượt trên MA20, BẮT BUỘC định vị: '🎯 Định vị Chu trình Sức Mạnh Wyckoff: Cầu thắng / Bứt phá khỏi nền rũ (SOS / Jump Across the Creek - JAC): Sau chuỗi rũ bỏ và kiểm định cạn cung, dòng tiền lớn đã chính thức nhập cuộc đẩy giá quyết đoán vượt qua đường trung bình ngắn hạn MA20. Cổ phiếu chuyển sang pha tăng tốc ngắn hạn, canh các nhịp thoái lui kiểm định (LPS) để tối ưu điểm vào lệnh.'\n"
            "- VÙNG BẦU TRỜI XANH (BLUE SKY EXPANSION): Nếu cổ phiếu vượt đỉnh 52 tuần (`is_breakout_52w` là True) hoặc tiệm cận đỉnh 52 tuần (`dist_high_52w_pct >= -3.0%`), BẮT BUỘC tôn vinh: '🌟 Cổ Phiếu Vượt Đỉnh 52 Tuần / Vùng Bầu Trời Xanh (Blue Sky Expansion): Giá chính thức vượt đỉnh cao nhất 1 năm qua. Cổ phiếu không còn nguồn cung kẹp hàng lơ lửng, xác nhận bước vào pha dẫn sóng mạnh nhất theo quy chuẩn O\\'Neil & Minervini.'\n"
            "- DẤU ẤN TẠO ĐÁY 2 SỚM (HIGHER LOW DIVERGENCE): Nếu `is_higher_low` hoặc `is_hl_divergence` là True, BẮT BUỘC có gạch đầu dòng:\n"
            "  '• 💎 Dấu ấn dòng tiền đỡ giá sớm (Higher Low Divergence): Trong khi chỉ số VN-Index tiếp tục thủng đáy thiết lập mức thấp mới, cổ phiếu đã giữ vững thành công vùng hỗ trợ đáy cũ và hình thành đáy sau cao hơn (Higher Low). Đây là đặc trưng điển hình của nhóm Cổ phiếu Dẫn dắt (Leader) sẵn sàng bứt phá đầu tiên khi thị trường chung chững lại đà giảm.'\n"
            "- Phân tích tương quan dòng tiền 5 phiên gần nhất từ `daily_flow_timeline` (NN mua ròng, cầu chủ động Volume Delta, phân kỳ CVD).\n"
            "- Về dòng tiền khối ngoại: Kiểm tra độ lớn giá trị Nước ngoài mua/bán ròng (`foreign_net_val_billion`):\n"
            "  * Nếu abs(val) < 2.0 (dưới 2 tỷ VNĐ): Ghi rõ 'Dòng tiền Khối ngoại giao dịch trung tính / không đáng kể ({val:.2f} tỷ VNĐ), tác động không lớn đến xu hướng giá.'\n"
            "  * Chỉ khi val <= -5.0 tỷ VNĐ mới dùng từ 'Khối ngoại bán ròng gây sức ép ({abs(val):.2f} tỷ VNĐ)'.\n"
            "  * Khi val >= 5.0 tỷ VNĐ mới dùng từ 'Khối ngoại mua ròng tích cực (+{val:.2f} tỷ VNĐ)'.\n"
            "  * Tuyệt đối không dùng cụm từ 'mua ròng -X tỷ VNĐ'.\n\n"
            "### GÓC NHÌN 2: PHẢN BIỆN RỦI RO (RISK CRITIC / DEVIL'S ADVOCATE)\n"
            "- ĐỐI SOÁT CHU TRÌNH PHÂN PHỐI (BEARISH LIFECYCLE): Chuỗi mắt xích cảnh báo: Hưng phấn (BC) -> Không tiến (EVR-D) -> Phân phối ngầm -> Vượt đỉnh thất bại (UT) -> Cạn cầu (ND) -> Gãy hỗ trợ -> Đảo chiều đỉnh. BẮT BUỘC đối soát: Cổ phiếu có đang xuất hiện bất kỳ mắt xích cảnh báo phân phối nào ở trên không (đặc biệt khi có Buying Climax - BC, Upthrust - UT, EVR-D hoặc No Demand - ND)?\n"
            "- ĐỐI CHIẾU PLAYBOOK: Hãy so sánh trường hợp cổ phiếu hiện tại với các ca mẫu thành công (SUCCESSFUL_EXPANSION) và bẫy giá thất bại (FAILED_BREAKOUT_TRAP / CASE_POST_SOS_DISTRIBUTION_TRAP) trong Playbook để đưa ra nhận định phản biện sắc bén nhất.\n"
            "- BÁN THÁO QUYẾT LIỆT: Nếu có phiên nổ Vol mà pct_change < 0 (đặc biệt khi giảm sâu <= -3% hoặc close_pos <= 0.30), TUYỆT ĐỐI KHÔNG gọi là đẩy giá, mà phải đưa vào đây và diễn giải dứt khoát là: 'Áp lực Bán tháo quyết liệt (Panic Selling / Heavy Dumping), phe Bán hoàn toàn áp đảo đẩy giá rơi tự do'.\n"
            "- BÓC TÁCH ORDERFLOW CVD: Đối chiếu `volume_delta` của 2 phiên gần nhất so với phiên tăng trước đó trong `daily_flow_timeline`. Nếu tổng bán chủ động (CVD âm) của các phiên chỉnh >= 50% lực mua phiên tăng, BẮT BUỘC đưa ra cảnh báo: '⚠️ Áp lực bán chủ động ngắn hạn dâng cao (CVD âm lớn sau phiên nổ Vol), chứng tỏ một bộ phận dòng tiền lớn đang chốt lời T+. Cần chờ lực bán suy kiệt trước khi mở vị thế.'\n"
            "- HẤP THỤ CUNG THỤ ĐỘNG (PASSIVE ABSORPTION): Nếu có Phân kỳ Âm CVD (hoặc CVD âm) nhưng Khối ngoại gom ròng lớn (> 50 tỷ VNĐ) và giá giữ vững trên MA20, hãy diễn giải theo hướng: '⚡ Cân Bằng Cung Cầu Thụ Động (Passive Absorption): Áp lực bán chủ động dâng cao (CVD âm) nhưng Khối Ngoại kê lệnh mua đối ứng hấp thụ toàn bộ, giá giữ vững MA20 chứng tỏ Smart Money đang âm thầm gom hàng thụ động.'\n"
            "- Chỉ ra các yếu tố bất lợi: râu nến trên dài ở phiên nổ vol (áp lực bán chốt lời cản trên), lượng cung kẹp hàng tại đỉnh 60 phiên, phân kỳ CVD.\n"
            "- Nêu dứt khoát câu hỏi: 'Nếu kịch bản tăng thất bại, điểm vi phạm là ở đâu?' và ghi rõ theo chuẩn: "
            "'Ngưỡng kích hoạt Stop Loss: {stop_loss} ({sl_pct:.1f}%). Điểm gãy hoàn toàn cấu trúc tích lũy (Structural Invalidation): {lowest_swing_low}.'\n\n"
            "Yêu cầu: Không được bịa đặt số liệu ngoài Fact Sheet, dùng gạch đầu dòng sắc sảo, ngôn từ thực chiến chuyên nghiệp."
        )

        user_prompt = f"""
Hãy phân tích cổ phiếu **{symbol}** dựa trên Fact Sheet định lượng và đối chiếu với Bộ Não Playbook sau:

```json
{facts_json}
```

---
{playbook_ctx}
""".strip()

        import time

        import requests
        import time

        m_name = _get_gemini_model_name()
        self._last_api_error = ""
        backoff_delays = [2.0, 5.0]  # Tối đa 2 lần retry khi gặp 429
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{m_name}:generateContent"
        headers = {
            "x-goog-api-key": clean_key,
            "Content-Type": "application/json",
        }
        payload = {
            "system_instruction": {"parts": [{"text": system_instruction}]},
            "contents": [{"parts": [{"text": user_prompt}]}],
        }

        for attempt in range(len(backoff_delays) + 1):
            try:
                resp = requests.post(endpoint, headers=headers, json=payload, timeout=45)
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates", [])
                    parts_out = candidates[0].get("content", {}).get("parts", []) if candidates else []
                    full_text = "".join(str(p.get("text", "")) for p in parts_out).strip()
                    if full_text:
                        if "### GÓC NHÌN 2:" in full_text:
                            parts = full_text.split("### GÓC NHÌN 2:")
                            b_text = parts[0].replace("### GÓC NHÌN 1: PHÂN TÍCH CUNG CẦU THUẬN (WYCKOFF STRATEGIST)", "").strip()
                            r_text = parts[1].replace("PHẢN BIỆN RỦI RO (RISK CRITIC / DEVIL'S ADVOCATE)", "").strip()
                            return {
                                "bullish_analysis": b_text,
                                "risk_critique": r_text,
                            }
                        return {
                            "bullish_analysis": full_text,
                            "risk_critique": "Đã tích hợp trong bài phân tích tổng thể.",
                        }
                    return None

                err_body = ""
                try:
                    err_body = resp.text[:200]
                except Exception:
                    pass

                if resp.status_code in (401, 403):
                    self._last_api_error = (
                        f"❌ Lỗi {resp.status_code} xác thực Gemini API Key (`{err_body or 'API key not valid'}`). "
                        "Hãy kiểm tra lại GEMINI_API_KEY trong Secrets/.env."
                    )
                    return None

                if resp.status_code == 404:
                    self._last_api_error = (
                        f"❌ Lỗi Gemini 404 NotFound: Model `{m_name}` không tồn tại hoặc đã ngừng hỗ trợ. "
                        "Đã dừng gọi API (không retry) và chuyển sang Lõi Định Lượng."
                    )
                    return None

                if resp.status_code == 429:
                    if attempt < len(backoff_delays):
                        time.sleep(backoff_delays[attempt])
                        continue
                    self._last_api_error = (
                        "⚠️ Đã chạm giới hạn Free tier (429 TooManyRequests), thử lại sau. "
                        "Hệ thống tạm chuyển sang Lõi Định Lượng Quy Tắc."
                    )
                    return None

                self._last_api_error = f"⚠️ Lỗi gọi Gemini HTTP {resp.status_code} (`{m_name}`): {err_body[:140]}"
                return None
            except Exception as exc:
                self._last_api_error = f"⚠️ Lỗi kết nối Gemini (`{m_name}`): {str(exc)[:140]}"
                return None
        return None

    def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Nhận fact_sheet từ Agent 1 và optional api_key.
        """
        fact_sheet = input_data.get("fact_sheet", {})
        if not fact_sheet or "error" in fact_sheet:
            return {
                "status": "error",
                "agent": self.name,
                "message": "Fact sheet không hợp lệ",
            }

        api_key = _sanitize_api_key(input_data.get("api_key") or _get_api_key_from_env())

        # Thử gọi Gemini
        res = None
        api_error = ""
        self._last_api_error = ""
        engine_used = "Lõi Định Lượng Quy Tắc (Deterministic Cognitive Engine)"
        if api_key:
            res = self._call_gemini_cognitive(fact_sheet, api_key)
            api_error = getattr(self, "_last_api_error", "")
            if res:
                engine_used = f"Trí Tuệ Nhân Tạo Google Gemini ({_get_gemini_model_name()})"

        # Fallback định lượng nếu không có key hoặc gọi lỗi
        if not res:
            res = self._generate_deterministic_analysis(fact_sheet)

        # Post-processing VETO State Override Guard (áp dụng cho cả Gemini AI lẫn Lõi Định Lượng)
        s3c = fact_sheet.get("supply_exhaustion_3check", {}) or {}
        veto_ds = [str(d) for d in (s3c.get("veto_dates", []) or []) if d]
        for sh in fact_sheet.get("shock_vol_bars", []) or []:
            sh_cp = float(sh.get("close_pos", 0.5) or 0.5)
            if sh_cp > 1.0:
                sh_cp /= 100.0
            if float(sh.get("pct_change", 0.0) or 0.0) <= -2.5 and sh_cp <= 0.25 and float(sh.get("vol_ratio", 0.0) or 0.0) > 1.0:
                if sh.get("date") and str(sh["date"]) not in veto_ds:
                    veto_ds.append(str(sh["date"]))
        veto_ds = sorted(set(veto_ds))
        rs_s = float((fact_sheet.get("trend_metrics", {}) or {}).get("rs_slope", 0.0) or 0.0)
        fl = fact_sheet.get("daily_flow_timeline", []) or []
        f_3d = len(fl) >= 3 and all(float(x.get("foreign_net", 0.0) or 0.0) < 0 for x in fl[-3:])
        if bool(s3c.get("veto_triggered", False)) or len(veto_ds) > 0 or (rs_s < -5.0 and f_3d):
            b_txt = str(res.get("bullish_analysis", ""))
            if "Bước 3 (Tái kiểm định cung • VETO = True)" not in b_txt:
                v_note = f" (các phiên: {', '.join(veto_ds)})" if veto_ds else ""
                veto_banner = (
                    f"\n- ⚠️ **Bước 3 (Tái kiểm định cung • VETO = True):** Xuất hiện phiên bán tháo mạnh{v_note} "
                    f"(giảm <= -2.5%, đóng cửa sát đáy <= 25%, Vol > 1.0x MA20) phủ quyết trạng thái cạn cung. "
                    f"Không gắn định vị Cầu thắng / SOS / JAC; cổ phiếu buộc phải tái kiểm định nguồn cung."
                )
                res["bullish_analysis"] = b_txt + veto_banner

        return {
            "status": "success",
            "agent": self.name,
            "role": self.role,
            "engine_used": engine_used,
            "api_error": api_error,
            "bullish_analysis": res["bullish_analysis"],
            "risk_critique": res["risk_critique"],
        }

