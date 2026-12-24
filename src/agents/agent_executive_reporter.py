"""
==============================================================================
AGENT 4: EXECUTIVE REPORTER (GIÁM ĐỐC ĐIỀU HÀNH & XUẤT BẢN BÁO CÁO)
Dự án: Kiemcom_chungkhoan
Vai trò: Tổng hợp toàn bộ dữ kiện từ Agent 1 và Agent 2-3, chốt khuyến nghị hành động,
         khóa 4 tham số giao dịch chuẩn xác và xuất báo cáo đa định dạng (MD & DOCX).
==============================================================================
"""

import io
import re
from typing import Any, Dict, List, Optional
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from src.agents.base_agent import BaseAgent
from src.knowledge_base.auto_playbook_auditor import AutoPlaybookAuditor


class ExecutiveReporter(BaseAgent):
    """
    Agent 4: Giám Đốc Điều Hành Chiến Lược & Xuất Bản Báo Cáo Thực Chiến.
    Nhiệm vụ:
    - Chốt 1 trong 4 khuyến nghị: MUA GOM TÍCH LŨY, MUA BỨT PHÁ (SOS), THEO DÕI NỀN GIÁ, ĐỨNG NGOÀI PHÒNG THỦ.
    - Khóa 4 thông số giao dịch: Vùng Mua, Cắt Lỗ (% rủi ro), Mục Tiêu (TP1, TP2), Tỷ lệ R:R chuẩn dạng 'X.X : 1'.
    - Tạo văn bản tổng kết Markdown hoàn chỉnh.
    - Hỗ trợ xuất file tải về: Markdown (.md) và Microsoft Word (.docx).
    """

    def __init__(self) -> None:
        super().__init__(
            name="ExecutiveReporter",
            role="Giám Đốc Điều Hành & Chốt Kế Hoạch Tác Chiến (Executive Reporter)",
        )

    def determine_action_plan(
        self,
        fact_sheet: Dict[str, Any],
        strategist_output: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Khóa 4 thông số giao dịch và xác định Khuyến nghị hành động tối ưu.
        """
        struct = fact_sheet.get("structure_metrics", {})
        trend = fact_sheet.get("trend_metrics", {})
        vsa_sigs = fact_sheet.get("key_vsa_signals", [])

        c_price = float(trend.get("current_price", 10.0))
        ma20 = float(trend.get("ma20", 0.0))
        ma50 = float(trend.get("ma50", 0.0))
        rs_val = float(trend.get("mansfield_rs", 0.0))
        net_pct = float(struct.get("net_pct_change", 0.0))
        low_min = float(struct.get("low_min", c_price * 0.95))

        has_sos = any(v.get("code") == "SOS" for v in vsa_sigs)
        has_test = any(v.get("code") in ("TEST", "NS", "LPS") for v in vsa_sigs)

        # Trích xuất cây nến mới nhất (last_bar)
        last_bar = fact_sheet.get("last_bar", {})
        last_date = last_bar.get("date") or struct.get("end_date", "")
        if not last_bar:
            shocks = fact_sheet.get("shock_vol_bars", [])
            for s in shocks:
                if s.get("date") == last_date:
                    last_bar = s
                    break

        lb_vsa_short = str(last_bar.get("vsa_short", "") or "").strip().upper()
        lb_vsa_sig = str(last_bar.get("vsa_signal", "") or "").strip().upper()
        lb_u_wick = float(last_bar.get("upper_wick_pct", 0.0) or 0.0)
        lb_u_wick_ratio = lb_u_wick / 100.0 if lb_u_wick > 1.0 else lb_u_wick
        lb_vol_ratio = float(last_bar.get("vol_ratio", 1.0) or 1.0)
        t0_pct = float(last_bar.get("pct_change", 0.0) or 0.0)
        t0_cpos_raw = float(last_bar.get("close_pos", 0.5) or 0.5)
        t0_cpos = t0_cpos_raw / 100.0 if t0_cpos_raw > 1.0 else t0_cpos_raw

        s3c = fact_sheet.get("supply_exhaustion_3check", {}) or {}
        is_t0_veto = bool(
            (t0_pct <= -2.5 and t0_cpos <= 0.25 and lb_vol_ratio > 1.0)
            or (s3c.get("veto_triggered") and last_date and last_date in s3c.get("veto_dates", []))
        )
        rs_slope_val = float(trend.get("rs_slope", 0.0) or 0.0)
        flow_timeline_chk = fact_sheet.get("daily_flow_timeline", []) or []
        recent_3_flow_chk = flow_timeline_chk[-3:] if len(flow_timeline_chk) >= 3 else []
        foreign_3d_sell_chk = bool(
            len(recent_3_flow_chk) == 3
            and all(float(f.get("foreign_net", 0.0) or 0.0) < 0 for f in recent_3_flow_chk)
        )
        is_cycle_veto = bool(s3c.get("veto_triggered", False)) or (rs_slope_val < -5.0 and foreign_3d_sell_chk)
        is_t0_clean_sos = bool(
            (lb_vsa_short in ("SOS", "ABS-EXP") or "SOS" in lb_vsa_sig or (t0_pct >= 3.0 and lb_vol_ratio >= 1.2))
            and t0_cpos >= 0.90
            and lb_u_wick_ratio <= 0.10
        )

        is_latest_ut_or_rejection = bool(
            not is_t0_clean_sos
            and (
                lb_vsa_short == "UT"
                or "UPTHRUST" in lb_vsa_sig
                or "UT" in lb_vsa_sig
                or (lb_u_wick_ratio >= 0.50 and lb_vol_ratio >= 1.5)
            )
        )

        # Kiểm tra chi tiết phiên xuất hiện SOS gần nhất (vị trí bar index và diễn biến các phiên sau đó)
        flow_timeline = fact_sheet.get("daily_flow_timeline", [])
        sos_bar_idx = -1  # 0: phiên mới nhất, 1: 1 phiên trước, ...
        is_sos_recent_pullback = False

        if flow_timeline:
            n_flow = len(flow_timeline)
            for i, item in enumerate(reversed(flow_timeline)):
                dt_str = item.get("date")
                for s in vsa_sigs:
                    if s.get("code") == "SOS" and s.get("date") == dt_str:
                        sos_bar_idx = i
                        break
                if sos_bar_idx != -1:
                    break

            # Nếu không tìm thấy trong timeline 5 phiên, duyệt qua key_vsa_signals
            if sos_bar_idx == -1:
                last_dt_str = struct.get("end_date")
                for s in vsa_sigs:
                    if s.get("code") == "SOS":
                        if s.get("date") == last_dt_str:
                            sos_bar_idx = 0
                        else:
                            sos_bar_idx = 2  # Mặc định trong quá khứ gần

            # Nếu SOS xuất hiện cách đây 1-3 phiên và các phiên gần nhất đang giảm đỏ điều chỉnh
            if 1 <= sos_bar_idx <= 3:
                # Kiểm tra các phiên từ sau SOS đến nay có xu hướng điều chỉnh giảm
                recent_sub = flow_timeline[-(sos_bar_idx):] if sos_bar_idx < len(flow_timeline) else flow_timeline[1:]
                down_bars_after_sos = sum(1 for b in recent_sub if float(b.get("close", 0.0)) <= float(flow_timeline[-(sos_bar_idx+1)].get("close", 0.0)) or float(b.get("vol_ratio", 1.0)) < 1.3)
                if down_bars_after_sos >= 1 or float(last_bar.get("pct_change", 0.0)) <= 0.5:
                    is_sos_recent_pullback = True

        # Đọc trực tiếp mức Stop Loss và TP1 đã được tính toán từ risk_manager (hoặc fact_sheet.risk_metrics)
        rm = fact_sheet.get("risk_metrics", {})
        synced_entry = float(rm.get("entry_price", c_price))
        default_sl = round(c_price * 0.95, 2)
        invalidation_price = float(
            fact_sheet.get("sl_price")
            or rm.get("suggested_sl", 0.0)
            or default_sl
        )
        synced_sl = invalidation_price
        synced_sl_pct = float(
            rm.get("sl_pct", 0.0)
            or round(abs((c_price - invalidation_price) / max(c_price, 1e-4)) * 100.0, 1)
        )
        synced_tp1 = float(rm.get("tp1_price", 0.0))
        synced_tp1_pct = float(rm.get("tp1_pct", 0.0))
        synced_tp2 = float(rm.get("tp2_price", 0.0))
        synced_tp2_pct = float(rm.get("tp2_pct", 0.0))
        sl_ref_type = str(rm.get("reference_type", "Đáy kỹ thuật"))

        conf_score = int(fact_sheet.get("confluence_score", 50))
        ui_action = str(fact_sheet.get("ui_action", "")).upper()
        market_regime = fact_sheet.get("market_regime", {})
        regime_status = str(market_regime.get("status", "")).upper()
        if not regime_status:
            regime_status = str(trend.get("market_regime_status", "")).upper()

        has_nd_sig = any(
            v.get("code") == "ND" or "NO DEMAND" in str(v.get("signal_name", "")).upper()
            for v in vsa_sigs
        ) or (lb_vsa_short == "ND" or "NO DEMAND" in lb_vsa_sig)

        # 1. Chốt Khuyến Nghị
        # Ưu tiên cao nhất: Veto ở phiên T0 -> khóa cứng Cảnh báo Hạ Tỷ Trọng / Thoát Vị Thế
        if is_t0_veto:
            recommendation = "CẢNH BÁO HẠ TỶ TRỌNG / THOÁT VỊ THẾ"
            rec_badge_color = "#EF4444"  # Đỏ
            rec_sub = (
                "Phiên hiện tại (T0) xuất hiện lực bán tháo phủ quyết (Veto Rule: giảm mạnh, đóng cửa sát đáy kèm thanh khoản lớn). "
                "Vô hiệu hóa toàn bộ nhãn No Supply / Test Cung trước đó và reset chu trình về Bước 3 tái kiểm định cung."
            )
        # Đồng bộ hóa bắt buộc: Nếu Confluence Score <= 40 hoặc thị trường Đèn Đỏ + có nến No Demand
        elif conf_score <= 40 or (regime_status == "RED" and has_nd_sig) or "CẢNH BÁO HẠ TỶ TRỌNG" in ui_action:
            recommendation = "CẢNH BÁO HẠ TỶ TRỌNG / PHÒNG THỦ NỀN GIÁ"
            rec_badge_color = "#F59E0B"  # Vàng cam
            rec_sub = "Điểm hội tụ định lượng suy yếu (Confluence <= 40) hoặc thị trường Đèn Đỏ xuất hiện nến No Demand. Tạm dừng mở vị thế mua mới, ưu tiên quản trị rủi ro và hạ tỷ trọng bảo toàn vốn."
        elif (c_price < ma20 and c_price < ma50 and rs_val < -5.0) or c_price < low_min or "BÁN" in ui_action:
            recommendation = "ĐỨNG NGOÀI PHÒNG THỦ"
            rec_badge_color = "#EF4444"  # Đỏ
            rec_sub = "Cổ phiếu suy yếu nằm dưới các đường trung bình trọng yếu, bảo toàn vốn là ưu tiên hàng đầu."
        elif is_cycle_veto:
            veto_ds = ", ".join(s3c.get("veto_dates", []) or [])
            recommendation = "CẢNH BÁO HẠ TỶ TRỌNG / BƯỚC 3 (TÁI KIỂM ĐỊNH CUNG • VETO = TRUE)"
            rec_badge_color = "#F59E0B"
            rec_sub = (
                f"Chu kỳ xuất hiện phiên bán tháo phủ quyết (VETO = True{': ' + veto_ds if veto_ds else ''}) "
                "hoặc RS dốc âm kèm khối ngoại bán ròng 3 phiên. Hạ trạng thái về Bước 3 tái kiểm định cung, tạm ngừng mua mới."
            )
        elif is_latest_ut_or_rejection and (has_sos or net_pct >= 5.0 or c_price >= ma20):
            # CỔ PHIẾU NỔ VOL CÓ RÂU TRÊN DÀI HOẶC UPTHRUST PHIÊN GẦN NHẤT -> CHẶN FOMO
            recommendation = "THEO DÕI NỀN GIÁ / CHỜ NHỊP PULLBACK (LPS)"
            rec_badge_color = "#F59E0B"  # Vàng cam
            rec_sub = "Cổ phiếu vừa xuất hiện nến râu trên dài / Upthrust áp lực bán dội ngược. Cấm mua đuổi (FOMO), kiên nhẫn chờ nhịp chỉnh test cạn cung quanh vùng hỗ trợ thân nến SOS."
        elif is_sos_recent_pullback and c_price >= ma20:
            # SOS XUẤT HIỆN CÁCH ĐÂY 1-3 PHIÊN VÀ ĐANG CÓ NHỊP THOÁI LUI RŨ BỎ
            recommendation = "CHỜ NHỊP KIỂM ĐỊNH (LPS SAU SOS)"
            rec_badge_color = "#F59E0B"  # Vàng cam
            rec_sub = (
                "Cổ phiếu sau phiên bùng nổ SOS đang có nhịp thoái lui kiểm tra cung cầu. Tạm dừng mua đuổi. "
                "Kích hoạt mở vị thế: Mua thăm dò 30% khi phiên tới xuất hiện nến Test Cung rút chân giữ trên MA20 "
                "với thanh khoản duy trì ở mức cạn kiệt (< 0.75x MA20)."
            )
        elif c_price >= ma20 and rs_val > 0 and (sos_bar_idx == 0 or (has_sos and sos_bar_idx == -1 and net_pct >= 5.0)):
            recommendation = "MUA BỨT PHÁ (SOS)"
            rec_badge_color = "#10B981"  # Xanh ngọc
            rec_sub = "Cổ phiếu bùng nổ sức mạnh, dòng tiền lớn gia nhập mạnh mẽ vượt qua nền giá."
        elif c_price >= ma20 and rs_val >= -2.0 and has_test:
            recommendation = "MUA GOM TÍCH LŨY"
            rec_badge_color = "#3B82F6"  # Xanh dương
            rec_sub = "Cổ phiếu giữ vững hỗ trợ và cạn cung thành công, phù hợp giải ngân từng phần."
        else:
            recommendation = "THEO DÕI NỀN GIÁ"
            rec_badge_color = "#F59E0B"  # Vàng cam
            rec_sub = "Cổ phiếu đang nén tích lũy giằng co, cần kiên nhẫn chờ đợi tín hiệu cạn cung hoặc SOS rõ rệt."

        is_defensive = bool(
            "ĐỨNG NGOÀI" in recommendation.upper()
            or "BÁN" in recommendation.upper()
            or "PHÒNG THỦ" in recommendation.upper()
            or "HẠ TỶ TRỌNG" in recommendation.upper()
        )
        is_pullback_lps = bool(
            recommendation in ("THEO DÕI NỀN GIÁ / CHỜ NHỊP PULLBACK (LPS)", "CHỜ NHỊP KIỂM ĐỊNH (LPS SAU SOS)")
        )
        structural_invalidation = round(low_min, 2)
        if 0 < structural_invalidation < c_price and synced_sl > 0 and synced_sl < structural_invalidation:
            synced_sl = structural_invalidation
            synced_sl_pct = round(abs((c_price - synced_sl) / max(c_price, 1e-4)) * 100.0, 1)

        # 2. Khóa 4 Thông Số Giao Dịch
        if is_defensive:
            buy_zone_str = "TẠM NGỪNG MUA MỚI (CHỜ TÍN HIỆU CÂN BẰNG NỀN GIÁ)"
            sl_price = synced_sl if synced_sl > 0 else structural_invalidation
            if 0 < structural_invalidation < c_price and sl_price < structural_invalidation:
                sl_price = structural_invalidation
            risk_pct = round(abs((c_price - sl_price) / max(c_price, 1e-4)) * 100.0, 1) if sl_price > 0 else synced_sl_pct
            stop_loss_str = f"Ngưỡng Phòng Thủ / Hạ Tỷ Trọng: {sl_price:,.2f} (-{risk_pct:.1f}% | {sl_ref_type})"

            ma20_target = ma20 if ma20 > 0 else c_price
            if c_price >= ma20_target:
                tp_target_str = f"Vùng Hỗ Trợ Động (MA20): {ma20_target:,.2f}"
            else:
                tp_target_str = f"Vùng Cản Kháng Cự Cần Hạ Tỷ Trọng (MA20): {ma20_target:,.2f}"
            tp1_price = synced_tp1 if synced_tp1 > 0 else round(ma20_target, 2)
            tp1_pct = synced_tp1_pct if synced_tp1_pct > 0 else (round(((ma20_target - c_price) / max(c_price, 1e-4)) * 100.0, 1) if ma20_target > c_price else 0.0)
            tp1_str = tp_target_str
            tp2_price = synced_tp2 if synced_tp2 > 0 else round(ma20_target, 2)
            tp2_pct = tp1_pct
            tp2_str = tp_target_str

            rr_str = "Không áp dụng (Ưu tiên quản trị rủi ro & giữ tiền mặt)"
            rr_tp1 = 0.0
            rr_tp2 = 0.0
            rr_avg = 0.0
        elif is_pullback_lps:
            # Hạ Vùng Mua An Toàn (Buy Zone) xuống thấp hơn giá hiện tại, quanh vùng hỗ trợ MA20 hoặc vùng 50% thân nến SOS
            ma20_level = ma20 if 0 < ma20 < c_price else c_price * 0.95
            sos_mid = 0.0
            shocks = fact_sheet.get("shock_vol_bars", [])
            for s in reversed(shocks):
                if s.get("vsa_short") == "SOS" or float(s.get("pct_change", 0)) >= 3.0:
                    s_c = float(s["close"])
                    s_pct = float(s.get("pct_change", 4.0))
                    s_o = s_c / (1.0 + s_pct / 100.0)
                    sos_mid = (s_o + s_c) / 2.0
                    break

            if sos_mid > 0 and sos_mid < c_price:
                pullback_anchor = round((sos_mid + ma20_level) / 2.0, 2) if 0 < ma20 < c_price else round(sos_mid, 2)
            else:
                pullback_anchor = round(ma20_level, 2)

            # Cắt lỗ: đọc trực tiếp từ risk_manager (dò đáy Swing 5P / LPS)
            if synced_sl > 0:
                sl_price = synced_sl
                risk_pct = synced_sl_pct
            else:
                raw_sl = max(ma20 * 0.955 if ma20 > 0 else c_price * 0.92, low_min * 0.99)
                risk_pct = round(((c_price - raw_sl) / c_price) * 100.0, 1)
                if risk_pct < 4.0:
                    sl_price = round(c_price * 0.955, 2)
                    risk_pct = 4.5
                elif risk_pct > 7.5:
                    sl_price = round(c_price * 0.93, 2)
                    risk_pct = 7.0
                else:
                    sl_price = round(raw_sl, 2)

            stop_loss_str = f"{sl_price:,.2f} (-{risk_pct:.1f}% | {sl_ref_type})"

            # Bảo đảm bất biến: stop_loss < buy_low <= buy_high < entry (nếu chờ Pullback)
            buy_high = round(min(max(pullback_anchor * 1.015, round(c_price * 0.98, 2)), round(c_price * 0.995, 2)), 2)
            buy_low = max(round(sl_price + 0.1, 2), round(pullback_anchor * 0.985, 2))
            if buy_low > buy_high:
                buy_low = round(min(buy_high, sl_price + max(0.01, (buy_high - sl_price) * 0.5)), 2)

            # Đồng bộ Buy Zone với Fact Sheet / Next-Session Action Triggers (dùng chung 1 cặp biến)
            nst = fact_sheet.get("next_session_triggers", {}) or {}
            pb_t = nst.get("pullback_trigger", {})
            if rm.get("buy_zone_low") is not None and rm.get("buy_zone_high") is not None and float(rm["buy_zone_high"]) < synced_entry:
                z_lo = max(round(sl_price + 0.1, 2), round(float(rm["buy_zone_low"]), 2))
                z_hi = round(float(rm["buy_zone_high"]), 2)
                if z_lo <= z_hi < synced_entry:
                    buy_low, buy_high = z_lo, z_hi
            elif pb_t.get("zone_low") is not None and pb_t.get("zone_high") is not None and float(pb_t["zone_high"]) < synced_entry:
                z_lo = max(round(sl_price + 0.1, 2), round(float(pb_t["zone_low"]), 2))
                z_hi = round(float(pb_t["zone_high"]), 2)
                if z_lo <= z_hi < synced_entry:
                    buy_low, buy_high = z_lo, z_hi

            buy_zone_str = f"{buy_low:,.2f} – {buy_high:,.2f}"

            if synced_tp1 > 0:
                tp1_price = synced_tp1
                tp1_pct = synced_tp1_pct
            else:
                tp1_price = round(c_price * 1.08, 2)
                tp1_pct = 8.0
            tp1_str = f"{tp1_price:,.2f} (+{tp1_pct:.1f}%)"

            if synced_tp2 > 0:
                tp2_price = synced_tp2
                tp2_pct = synced_tp2_pct
            else:
                tp2_price = round(c_price * 1.16, 2)
                tp2_pct = 16.0
            tp2_str = f"{tp2_price:,.2f} (+{tp2_pct:.1f}%)"

            # Unified Parameter Protocol: R:R khóa cứng theo entry_price
            entry_risk = max(synced_entry - sl_price, 0.01)
            rr_tp1 = round(abs(tp1_price - synced_entry) / entry_risk, 1)
            rr_tp2 = round(abs(tp2_price - synced_entry) / entry_risk, 1)
            rr_avg = round((rr_tp1 + rr_tp2) / 2.0, 1)
            rr_str = f"{rr_tp1} : 1 (theo TP1) | {rr_tp2} : 1 (theo TP2) — Bình quân: {rr_avg} : 1"
        else:
            # Điểm cắt lỗ: đọc trực tiếp mức Stop Loss từ risk_manager
            if synced_sl > 0:
                sl_price = synced_sl
                risk_pct = synced_sl_pct
            else:
                raw_sl = max(ma20 * 0.955 if ma20 > 0 else c_price * 0.94, low_min * 0.99)
                risk_pct = round(((c_price - raw_sl) / c_price) * 100.0, 1)
                if risk_pct < 4.0:
                    sl_price = round(c_price * 0.955, 2)
                    risk_pct = 4.5
                elif risk_pct > 7.5:
                    sl_price = round(c_price * 0.93, 2)
                    risk_pct = 7.0
                else:
                    sl_price = round(raw_sl, 2)

            stop_loss_str = f"{sl_price:,.2f} (-{risk_pct:.1f}% | {sl_ref_type})"

            # Vùng Mua chuẩn bất biến & đồng bộ Next-Session Action Triggers
            buy_low = max(round(sl_price + 0.1, 2), round(c_price * 0.985, 2))
            buy_high = round(c_price * 0.995, 2)
            if buy_low > buy_high:
                buy_low = round(min(buy_high, sl_price + max(0.01, (buy_high - sl_price) * 0.5)), 2)

            # Mục tiêu: đọc trực tiếp TP1, TP2 từ risk_manager
            if synced_tp1 > 0:
                tp1_price = synced_tp1
                tp1_pct = synced_tp1_pct
            else:
                tp1_price = round(c_price * 1.08, 2)
                tp1_pct = 8.0
            tp1_str = f"{tp1_price:,.2f} (+{tp1_pct:.1f}%)"

            if synced_tp2 > 0:
                tp2_price = synced_tp2
                tp2_pct = synced_tp2_pct
            else:
                tp2_price = round(c_price * 1.16, 2)
                tp2_pct = 16.0
            tp2_str = f"{tp2_price:,.2f} (+{tp2_pct:.1f}%)"

            # Đồng bộ Buy Zone với Fact Sheet / Next-Session Action Triggers (dùng chung 1 cặp biến)
            nst = fact_sheet.get("next_session_triggers", {}) or {}
            pb_t = nst.get("pullback_trigger", {})
            bo_t = nst.get("breakout_trigger", {})
            if rm.get("buy_zone_low") is not None and rm.get("buy_zone_high") is not None and float(rm["buy_zone_high"]) < synced_entry:
                z_lo = max(round(sl_price + 0.1, 2), round(float(rm["buy_zone_low"]), 2))
                z_hi = round(float(rm["buy_zone_high"]), 2)
                if z_lo <= z_hi < synced_entry:
                    buy_low, buy_high = z_lo, z_hi
            elif pb_t.get("zone_low") is not None and pb_t.get("zone_high") is not None and float(pb_t["zone_high"]) < synced_entry:
                z_lo = max(round(sl_price + 0.1, 2), round(float(pb_t["zone_low"]), 2))
                z_hi = round(float(pb_t["zone_high"]), 2)
                if z_lo <= z_hi < synced_entry:
                    buy_low, buy_high = z_lo, z_hi

            if bo_t.get("price") and float(bo_t["price"]) > synced_entry and buy_high >= synced_entry:
                buy_zone_str = f"Chờ vượt {float(bo_t['price']):,.2f} hoặc nhúng {buy_low:,.2f} – {round(synced_entry * 0.995, 2):,.2f}"
            else:
                buy_zone_str = f"{buy_low:,.2f} – {buy_high:,.2f}"

            # Unified Parameter Protocol: Khóa cứng R:R theo entry_price (không chia theo biên dưới Buy Zone)
            final_risk = max(synced_entry - sl_price, 0.01)
            rr_tp1 = round(abs(tp1_price - synced_entry) / final_risk, 1)
            rr_tp2 = round(abs(tp2_price - synced_entry) / final_risk, 1)
            rr_avg = round((rr_tp1 + rr_tp2) / 2.0, 1)
            rr_str = f"{rr_tp1} : 1 (theo TP1) | {rr_tp2} : 1 (theo TP2) — Bình quân: {rr_avg} : 1"

        return {
            "recommendation": recommendation,
            "rec_badge_color": rec_badge_color,
            "rec_sub": rec_sub,
            "is_defensive": is_defensive,
            "is_pullback_lps": is_pullback_lps,
            "structural_invalidation": structural_invalidation,
            "invalidation_price": invalidation_price,
            "entry_price": synced_entry,
            "buy_zone": buy_zone_str,
            "stop_loss_price": sl_price,
            "stop_loss_pct": risk_pct,
            "stop_loss_str": stop_loss_str,
            "tp1_price": tp1_price,
            "tp1_pct": tp1_pct,
            "tp1_str": tp1_str,
            "tp2_price": tp2_price,
            "tp2_pct": tp2_pct,
            "tp2_str": tp2_str,
            "rr_tp1": rr_tp1,
            "rr_tp2": rr_tp2,
            "rr_avg": rr_avg,
            "rr_ratio_str": rr_str,
        }

    def compile_full_report_markdown(
        self,
        fact_sheet: Dict[str, Any],
        strategist_output: Dict[str, Any],
        plan: Dict[str, Any],
    ) -> str:
        """Ghép nối báo cáo tổng thể định dạng Markdown chuyên nghiệp."""
        symbol = fact_sheet.get("symbol", "CP")
        struct = fact_sheet.get("structure_metrics", {})
        trend = fact_sheet.get("trend_metrics", {})
        lookback = fact_sheet.get("lookback_bars", 20)
        engine_used = strategist_output.get("engine_used", "Deterministic Engine")

        entry_display = plan.get("entry_price", trend.get("current_price", 0.0))

        if plan.get("is_defensive"):
            param_table = f"""| Tham Số Giao Dịch | Mức Giá Định Lượng | Ý Nghĩa Thực Chiến |
| :--- | :---: | :--- |
| **Giá Vào Lệnh Tham Chiếu (Entry)** | **`{entry_display:,.2f}`** | Giá thị trường hiện tại |
| **Vùng Mua An Toàn (Buy Zone)** | **`{plan['buy_zone']}`** | Tạm ngừng mở vị thế mua mới; ưu tiên bảo toàn vốn |
| **Ngưỡng Phòng Thủ / Hạ Tỷ Trọng** | **`{plan['stop_loss_str']}`** | Kích hoạt hạ tỷ trọng ngay khi vi phạm đáy gần nhất |
| **Mục Tiêu Kháng Cự (Hạ Tỷ Trọng)** | **`{plan['tp1_str']}`** | Canh hạ vị thế khi giá hồi kỹ thuật chạm cản MA20 |
| **Tỷ Lệ Lợi Nhuận : Rủi Ro (R:R)** | **`{plan['rr_ratio_str']}`** | Tuyệt đối không bắt đáy khi chưa có tín hiệu cân bằng |"""
        elif plan.get("is_pullback_lps"):
            param_table = f"""| Tham Số Giao Dịch | Mức Giá Định Lượng | Ý Nghĩa Thực Chiến |
| :--- | :---: | :--- |
| **Giá Vào Lệnh Tham Chiếu (Entry)** | **`{entry_display:,.2f}`** | Giá thị trường hiện tại |
| **Vùng Mua An Toàn (Buy Zone)** | **`{plan['buy_zone']}`** | Vùng đón mua điều chỉnh quanh MA20 / 50% nến SOS khi cạn cung |
| **Điểm Cắt Lỗ Kỷ Luật (Stop Loss)** | **`{plan['stop_loss_str']}`** | Vi phạm hỗ trợ cứng MA20 / đáy nến SOS |
| **Mục Tiêu Ngắn Hạn (TP1)** | **`{plan['tp1_str']}`** | Chốt lời chủ động 50% khi bứt phá trở lại |
| **Mục Tiêu Trung Hạn (TP2)** | **`{plan['tp2_str']}`** | Nắm giữ tối đa hóa lợi nhuận theo xu hướng |
| **Tỷ Lệ Lợi Nhuận : Rủi Ro (R:R)** | **`{plan['rr_ratio_str']}`** | Tỷ lệ tối ưu theo điểm đón mua Pullback |"""
        else:
            param_table = f"""| Tham Số Giao Dịch | Mức Giá Định Lượng | Ý Nghĩa Thực Chiến |
| :--- | :---: | :--- |
| **Giá Vào Lệnh Tham Chiếu (Entry)** | **`{entry_display:,.2f}`** | Giá thị trường hiện tại |
| **Vùng Mua An Toàn (Buy Zone)** | **`{plan['buy_zone']}`** | Vùng gom quanh trục MA20 / nền hỗ trợ cạn cung |
| **Điểm Cắt Lỗ Kỷ Luật (Stop Loss)** | **`{plan['stop_loss_str']}`** | Vi phạm mốc hỗ trợ cứng / đáy nến kiểm định |
| **Mục Tiêu Ngắn Hạn (TP1)** | **`{plan['tp1_str']}`** | Chốt lời chủ động 50% vị thế |
| **Mục Tiêu Trung Hạn (TP2)** | **`{plan['tp2_str']}`** | Nắm giữ theo trend lợi nhuận tối đa |
| **Tỷ Lệ Lợi Nhuận : Rủi Ro (R:R)** | **`{plan['rr_ratio_str']}`** | Tỷ lệ tối ưu theo đà tăng trưởng |"""

        start_p = float(struct.get("start_price", 0.0) or 0.0)
        end_p = float(struct.get("end_price", 0.0) or 0.0)
        net_pct_val = float(struct.get("net_pct_change", 0.0) or 0.0)
        low_m = float(struct.get("low_min", 0.0) or 0.0)
        high_m = float(struct.get("high_max", 0.0) or 0.0)
        amp_pct = float(struct.get("amplitude_pct", 0.0) or 0.0)
        up_b = int(struct.get("up_bars_count", 0) or 0)
        down_b = int(struct.get("down_bars_count", 0) or 0)
        avg_v = float(struct.get("avg_vol_ratio", 1.0) or 1.0)
        ma20_v = float(trend.get("ma20", 0.0) or 0.0)
        ma50_v = float(trend.get("ma50", 0.0) or 0.0)
        ma200_v = float(trend.get("ma200", 0.0) or 0.0)
        rh60 = float(trend.get("rolling_high_60", 0.0) or 0.0)
        dh60_pct = float(trend.get("distance_to_high_60_pct", 0.0) or 0.0)
        fn_str = str(trend.get("foreign_net_val_str", "—") or "—")
        fn_str = re.sub(r"\s*\*?\(Lưu ý:.*?\)\*?", "", fn_str).strip()
        fn_vol_str = str(trend.get("foreign_net_vol_str", "0 CP") or "0 CP")
        is_fn_rev = bool(trend.get("foreign_recent_buy_reversal", False))
        fn_rev_line = f"\n- **Tín hiệu Khối ngoại ngắn hạn:** ⭐ Dòng tiền Khối ngoại đảo chiều mua gom tích cực trở lại trong các phiên gần nhất (> 10 tỷ/phiên)" if is_fn_rev else ""
        curr_p_val = float(trend.get("current_price", 0.0) or 0.0)
        mansfield_rs_val = float(trend.get("mansfield_rs", 0.0) or 0.0)
        rs_cat = str(trend.get("rs_category", "N/A") or "N/A")

        # Chuẩn hóa Mục 3 (Risk Critic): Khóa cứng duy nhất 1 mức Stop Loss khớp 100% với Bảng Tham Số Mục 1
        default_sl_val = round(curr_p_val * 0.95, 2)
        invalidation_price_rep = float(plan.get("stop_loss_price") or plan.get("invalidation_price") or fact_sheet.get("sl_price") or default_sl_val)
        invalidation_pct_rep = float(plan.get("stop_loss_pct", 0.0))
        struct_inval_rep = float(plan.get("structural_invalidation", invalidation_price_rep))

        risk_raw = strategist_output.get("risk_critique", "")
        risk_lines = []
        for line in risk_raw.split("\n"):
            line_str = line.strip()
            if not line_str:
                continue
            if "STRUCTURAL INVALIDATION" in line_str or "ĐIỂM VI PHẠM KỊCH BẢN" in line_str or "Ngưỡng kích hoạt Stop Loss:" in line_str:
                line_str = (
                    f"- **ĐIỂM VI PHẠM KỊCH BẢN (STRUCTURAL INVALIDATION):** Ngưỡng kích hoạt Stop Loss: **{invalidation_price_rep:,.2f}** (-{invalidation_pct_rep:.1f}%). "
                    f"Điểm gãy hoàn toàn cấu trúc tích lũy (Structural Invalidation): **{struct_inval_rep:,.2f}**. "
                    f"Nếu giá bị bán xuyên thủng mốc này kèm thanh khoản lớn (> 1.2x MA20), vị thế phải được kích hoạt thanh lý kỷ luật ngay để bảo toàn vốn."
                )
            risk_lines.append(line_str)
        risk_critique_text = "\n".join(risk_lines)

        # Chuẩn hóa Header Thông số Tác chiến theo Khuyến Nghị (Phòng Thủ vs Tấn Công)
        recommendation_str = str(plan.get("recommendation", "")).upper()
        entry_price_hdr = float(plan.get("entry_price", curr_p_val))
        sl_price_hdr = float(plan.get("stop_loss_price", 0.0))
        sl_pct_hdr = -abs(float(plan.get("stop_loss_pct", 0.0)))
        tp1_price_hdr = float(plan.get("tp1_price", 0.0))
        tp1_pct_hdr = abs(float(plan.get("tp1_pct", 0.0)))
        ma20_hdr = float(trend.get("ma20", 0.0) or 0.0)

        if "HẠ TỶ TRỌNG" in recommendation_str or "PHÒNG THỦ" in recommendation_str or "BÁN" in recommendation_str or plan.get("is_defensive"):
            ma20_hdr_label = (
                f"Vùng Hỗ Trợ Động (MA20): {ma20_hdr:,.2f}"
                if (ma20_hdr > 0 and entry_price_hdr >= ma20_hdr)
                else f"Vùng Cản Cần Hạ Tỷ Trọng (MA20): {ma20_hdr:,.2f}"
            )
            header_trade_params = (
                f"Giá hiện tại: {entry_price_hdr:,.2f} | "
                f"Ngưỡng Phòng Thủ (Cắt lỗ): {sl_price_hdr:,.2f} ({sl_pct_hdr:+.1f}%) | "
                f"{ma20_hdr_label} | "
                f"Trạng thái: TẠM NGỪNG MUA MỚI"
            )
        else:
            header_trade_params = (
                f"Giá Vào Lệnh (Entry): {entry_price_hdr:,.2f} | "
                f"Stop Loss: {sl_price_hdr:,.2f} ({sl_pct_hdr:+.1f}%) | "
                f"TP1: {tp1_price_hdr:,.2f} ({tp1_pct_hdr:+.1f}%)"
            )

        triggers = fact_sheet.get("next_session_triggers") or {}
        if triggers and "breakout_trigger" in triggers:
            bo = triggers["breakout_trigger"]
            pb = triggers["pullback_trigger"]
            cn = triggers["cancel_trigger"]
            triggers_md = f"""
### 🎯 KỊCH BẢN GIẢI NGÂN PHIÊN KẾ TIẾP (NEXT-SESSION ACTION TRIGGERS)
- **{bo.get('title', '1. Kịch bản Mua Vượt Đỉnh (Breakout)')}:** {bo.get('desc', '')}
- **{pb.get('title', '2. Kịch bản Mua Kiểm Định (Pullback Test)')}:** {pb.get('desc', '')}
- **{cn.get('title', '3. Kịch bản Hủy Lệnh / Đứng Ngoài')}:** {cn.get('desc', '')}"""
        else:
            triggers_md = ""

        md_text = f"""# 🏛️ BÁO CÁO PHÂN TÍCH ĐA TÁC NHÂN (MULTI-AGENT QUANT WYCKOFF REPORT)
**Mã cổ phiếu:** `{symbol}` | **Chu kỳ:** `{lookback} phiên` (từ {struct.get('start_date', 'N/A')} đến {struct.get('end_date', 'N/A')})  
**Động cơ phân tích:** `{engine_used}`  
**Thông số tác chiến:** `{header_trade_params}`  
**Giá hiện tại:** `{curr_p_val:,.2f}` | **Hiệu suất chu kỳ:** `{net_pct_val:+.2f}%` | **Mansfield RS:** `{mansfield_rs_val:+.2f}` ({rs_cat})

---

## 🎯 KẾT LUẬN & 4 THAM SỐ GIAO DỊCH KHÓA CHẶT
> **KHUYẾN NGHỊ:** **`{plan['recommendation']}`**  
> *{plan['rec_sub']}*

{param_table}
{triggers_md}

---

## 📈 GÓC NHÌN 1: CHIẾN LƯỢC GIA WYCKOFF (THUẬN CUNG CẦU)
{strategist_output.get('bullish_analysis', '')}

---

## ⚠️ GÓC NHÌN 2: PHẢN BIỆN RỦI RO (RISK CRITIC / DEVIL'S ADVOCATE)
{risk_critique_text}

---

## 📋 BẢNG THÔNG SỐ ĐỊNH LƯỢNG RÚT GỌN (FACT SHEET)
- **Biến động giá:** Mở {start_p:,.2f} $\\rightarrow$ Đóng {end_p:,.2f} ({net_pct_val:+.2f}%)
- **Khung dao động Max/Min:** {low_m:,.2f} – {high_m:,.2f} (Biên độ {amp_pct:.2f}%)
- **Tỷ lệ phiên:** {up_b} phiên Tăng / {down_b} phiên Giảm (TB Vol: {avg_v:.2f}x MA20)
- **Dòng tiền Khối ngoại chu kỳ:** {fn_str}{fn_rev_line}
- **Đường trung bình động:** MA20 = {ma20_v:,.2f} | MA50 = {ma50_v:,.2f} | MA200 = {ma200_v:,.2f}
- **Vị thế đỉnh 60 phiên:** {rh60:,.2f} (Cách {dh60_pct:+.2f}%)
"""
        return md_text.strip()

    def export_to_docx(
        self,
        fact_sheet: Dict[str, Any],
        strategist_output: Dict[str, Any],
        plan: Dict[str, Any],
    ) -> bytes:
        """
        Xuất toàn bộ báo cáo sang định dạng Microsoft Word (.docx) chuẩn mực, đẹp mắt.
        """
        doc = docx.Document()

        # Tiêu đề chính
        title = doc.add_heading("BÁO CÁO PHÂN TÍCH ĐA TÁC NHÂN (MULTI-AGENT QUANT WYCKOFF REPORT)", level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        symbol = fact_sheet.get("symbol", "CP")
        struct = fact_sheet.get("structure_metrics", {})
        trend = fact_sheet.get("trend_metrics", {})
        lookback = fact_sheet.get("lookback_bars", 20)

        # Thông tin tóm tắt
        entry_val = float(plan.get("entry_price", trend.get("current_price", 0.0)))
        sl_val = float(plan.get("stop_loss_price", 0.0))
        sl_pct_val = -abs(float(plan.get("stop_loss_pct", 0.0)))
        tp1_val = float(plan.get("tp1_price", 0.0))
        tp1_pct_val = abs(float(plan.get("tp1_pct", 0.0)))
        ma20_val = float(trend.get("ma20", 0.0) or 0.0)

        curr_p_val = float(trend.get("current_price", 0.0) or 0.0)
        mansfield_rs_val = float(trend.get("mansfield_rs", 0.0) or 0.0)

        recommendation_str = str(plan.get("recommendation", "")).upper()
        if "HẠ TỶ TRỌNG" in recommendation_str or "PHÒNG THỦ" in recommendation_str or "BÁN" in recommendation_str or plan.get("is_defensive"):
            ma20_docx_label = (
                f"Vùng Hỗ Trợ Động (MA20): {ma20_val:,.2f}"
                if (ma20_val > 0 and curr_p_val >= ma20_val)
                else f"Vùng Cản Cần Hạ Tỷ Trọng (MA20): {ma20_val:,.2f}"
            )
            header_trade_params = (
                f"Giá hiện tại: {entry_val:,.2f} | "
                f"Ngưỡng Phòng Thủ (Cắt lỗ): {sl_val:,.2f} ({sl_pct_val:+.1f}%) | "
                f"{ma20_docx_label} | "
                f"Trạng thái: TẠM NGỪNG MUA MỚI"
            )
        else:
            header_trade_params = (
                f"Giá Vào Lệnh (Entry): {entry_val:,.2f} | "
                f"Stop Loss: {sl_val:,.2f} ({sl_pct_val:+.1f}%) | "
                f"TP1: {tp1_val:,.2f} ({tp1_pct_val:+.1f}%)"
            )

        p_sub = doc.add_paragraph()
        p_sub.add_run(f"Mã Cổ Phiếu: {symbol} | Chu kỳ: {lookback} phiên ({struct.get('start_date')} đến {struct.get('end_date')})\n").bold = True
        p_sub.add_run(f"{header_trade_params}\n")
        p_sub.add_run(f"Giá hiện tại: {curr_p_val:,.2f} | Biến động: {struct.get('net_pct_change', 0):+.2f}% | Mansfield RS: {mansfield_rs_val:+.2f} ({trend.get('rs_category')})")
        p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Mục 1: Khuyến Nghị & 4 Tham Số Giao Dịch
        doc.add_heading("1. KẾT LUẬN & 4 THAM SỐ GIAO DỊCH KHÓA CHẶT", level=1)
        p_rec = doc.add_paragraph()
        run_rec = p_rec.add_run(f"KHUYẾN NGHỊ CHÍNH THỨC: {plan['recommendation']}\n")
        run_rec.bold = True
        run_rec.font.size = Pt(13)
        p_rec.add_run(f"Định hướng: {plan['rec_sub']}")

        # Bảng 4 tham số (Đồng bộ chuẩn 100% với WebApp Metric)
        if plan.get("is_defensive"):
            table = doc.add_table(rows=6, cols=3)
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            headers = ["Tham Số Giao Dịch", "Mức Giá Định Lượng", "Ghi Chú Kỹ Thuật"]
            for j, h in enumerate(headers):
                cell = table.cell(0, j)
                cell.text = h
                cell.paragraphs[0].runs[0].bold = True

            rows_data = [
                ("Giá Vào Lệnh Tham Chiếu (Entry)", f"{entry_val:,.2f}", "Giá thị trường hiện tại"),
                ("Vùng Mua An Toàn (Buy Zone)", plan["buy_zone"], "Tạm dừng mua mới; chờ cân bằng nền giá"),
                ("Ngưỡng Phòng Thủ / Hạ Tỷ Trọng", plan["stop_loss_str"], "Vi phạm hỗ trợ cứng, cần hạ tỷ trọng"),
                ("Mục Tiêu Kháng Cự (Hạ Tỷ Trọng)", plan["tp1_str"], "Canh hạ vị thế khi hồi chạm cản MA20"),
                ("Tỷ Lệ Lợi Nhuận : Rủi Ro (R:R)", plan["rr_ratio_str"], "Ưu tiên quản trị rủi ro và giữ tiền mặt"),
            ]
        elif plan.get("is_pullback_lps"):
            table = doc.add_table(rows=7, cols=3)
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            headers = ["Tham Số Giao Dịch", "Mức Giá Định Lượng", "Ghi Chú Kỹ Thuật"]
            for j, h in enumerate(headers):
                cell = table.cell(0, j)
                cell.text = h
                cell.paragraphs[0].runs[0].bold = True

            rows_data = [
                ("Giá Vào Lệnh Tham Chiếu (Entry)", f"{entry_val:,.2f}", "Giá thị trường hiện tại"),
                ("Vùng Mua An Toàn (Buy Zone)", plan["buy_zone"], "Vùng đón mua quanh MA20 / 50% nến SOS"),
                ("Điểm Cắt Lỗ Kỷ Luật (Stop Loss)", plan["stop_loss_str"], "Vi phạm hỗ trợ cứng MA20 / đáy nến SOS"),
                ("Mục Tiêu Ngắn Hạn (TP1)", plan["tp1_str"], "Chốt lời chủ động 50% khi bứt phá trở lại"),
                ("Mục Tiêu Trung Hạn (TP2)", plan["tp2_str"], "Nắm giữ tối đa hóa lợi nhuận theo xu hướng"),
                ("Tỷ Lệ Lợi Nhuận : Rủi Ro (R:R)", plan["rr_ratio_str"], "Tỷ lệ tối ưu theo điểm đón mua Pullback"),
            ]
        else:
            table = doc.add_table(rows=7, cols=3)
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            headers = ["Tham Số Giao Dịch", "Mức Giá Định Lượng", "Ghi Chú Kỹ Thuật"]
            for j, h in enumerate(headers):
                cell = table.cell(0, j)
                cell.text = h
                cell.paragraphs[0].runs[0].bold = True

            rows_data = [
                ("Giá Vào Lệnh Tham Chiếu (Entry)", f"{entry_val:,.2f}", "Giá thị trường hiện tại"),
                ("Vùng Mua An Toàn (Buy Zone)", plan["buy_zone"], "Vùng gom quanh trục MA20 / nền tích lũy"),
                ("Điểm Cắt Lỗ Kỷ Luật (Stop Loss)", plan["stop_loss_str"], "Vi phạm hỗ trợ cứng / đáy nến kiểm định"),
                ("Mục Tiêu Ngắn Hạn (TP1)", plan["tp1_str"], "Chốt lời chủ động 50% vị thế"),
                ("Mục Tiêu Trung Hạn (TP2)", plan["tp2_str"], "Nắm giữ tối đa hóa lợi nhuận"),
                ("Tỷ Lệ Lợi Nhuận : Rủi Ro (R:R)", plan["rr_ratio_str"], "Tỷ lệ tối ưu theo đà tăng trưởng"),
            ]

        for i, row in enumerate(rows_data, start=1):
            for j, val in enumerate(row):
                table.cell(i, j).text = str(val)

        # Khối Kịch bản Phiên Kế Tiếp trong Mục 1 DOCX
        triggers = fact_sheet.get("next_session_triggers") or {}
        if triggers and "breakout_trigger" in triggers:
            doc.add_heading("🎯 KỊCH BẢN GIẢI NGÂN PHIÊN KẾ TIẾP (NEXT-SESSION ACTION TRIGGERS)", level=2)
            for t_key in ("breakout_trigger", "pullback_trigger", "cancel_trigger"):
                t_obj = triggers.get(t_key, {})
                if t_obj:
                    t_title = str(t_obj.get("title", ""))
                    t_desc = str(t_obj.get("desc", "")).replace("**", "").replace("$\\rightarrow$", "->")
                    p_t = doc.add_paragraph()
                    r_t = p_t.add_run(f"• {t_title}: ")
                    r_t.bold = True
                    p_t.add_run(t_desc)

        # Mục 2: Góc Nhìn 1
        doc.add_heading("2. GÓC NHÌN 1: CHIẾN LƯỢC GIA WYCKOFF (THUẬN CUNG CẦU)", level=1)
        bullish_text = strategist_output.get("bullish_analysis", "")
        for line in bullish_text.split("\n"):
            line = line.strip()
            if line:
                doc.add_paragraph(line.replace("**", "").replace("- ", "• "))

        # Mục 3: Góc Nhìn 2 (Risk Critic) - Khóa cứng mức Stop Loss khớp 100% với Bảng Tham Số Mục 1
        doc.add_heading("3. GÓC NHÌN 2: PHẢN BIỆN RỦI RO (RISK CRITIC / DEVIL'S ADVOCATE)", level=1)
        default_sl_docx = round(curr_p_val * 0.95, 2)
        invalidation_price_docx = float(plan.get("stop_loss_price") or plan.get("invalidation_price") or fact_sheet.get("sl_price") or default_sl_docx)
        invalidation_pct_docx = float(plan.get("stop_loss_pct", 0.0))
        struct_inval_docx = float(plan.get("structural_invalidation", invalidation_price_docx))

        risk_text = strategist_output.get("risk_critique", "")
        for line in risk_text.split("\n"):
            line = line.strip()
            if line:
                if "STRUCTURAL INVALIDATION" in line or "ĐIỂM VI PHẠM KỊCH BẢN" in line or "Ngưỡng kích hoạt Stop Loss:" in line:
                    line = (
                        f"• ĐIỂM VI PHẠM KỊCH BẢN (STRUCTURAL INVALIDATION): Ngưỡng kích hoạt Stop Loss: {invalidation_price_docx:,.2f} (-{invalidation_pct_docx:.1f}%). "
                        f"Điểm gãy hoàn toàn cấu trúc tích lũy (Structural Invalidation): {struct_inval_docx:,.2f}. "
                        f"Nếu giá bị bán xuyên thủng mốc này kèm thanh khoản lớn (> 1.2x MA20), vị thế phải được kích hoạt thanh lý kỷ luật ngay để bảo toàn vốn."
                    )
                doc.add_paragraph(line.replace("**", "").replace("- ", "• "))

        # Mục 4: Fact Sheet Tóm Tắt
        start_p = float(struct.get("start_price", 0.0) or 0.0)
        end_p = float(struct.get("end_price", 0.0) or 0.0)
        net_pct_val = float(struct.get("net_pct_change", 0.0) or 0.0)
        low_m = float(struct.get("low_min", 0.0) or 0.0)
        high_m = float(struct.get("high_max", 0.0) or 0.0)
        amp_pct = float(struct.get("amplitude_pct", 0.0) or 0.0)
        up_b = int(struct.get("up_bars_count", 0) or 0)
        down_b = int(struct.get("down_bars_count", 0) or 0)
        avg_v = float(struct.get("avg_vol_ratio", 1.0) or 1.0)
        ma20_v = float(trend.get("ma20", 0.0) or 0.0)
        ma50_v = float(trend.get("ma50", 0.0) or 0.0)
        ma200_v = float(trend.get("ma200", 0.0) or 0.0)
        rh60 = float(trend.get("rolling_high_60", 0.0) or 0.0)
        dh60_pct = float(trend.get("distance_to_high_60_pct", 0.0) or 0.0)
        fn_str = str(trend.get("foreign_net_val_str", "—") or "—")
        fn_str = re.sub(r"\s*\*?\(Lưu ý:.*?\)\*?", "", fn_str).strip()
        fn_vol_str = str(trend.get("foreign_net_vol_str", "0 CP") or "0 CP")
        is_fn_rev = bool(trend.get("foreign_recent_buy_reversal", False))
        fn_rev_line = f"\n- **Tín hiệu Khối ngoại ngắn hạn:** ⭐ Dòng tiền Khối ngoại đảo chiều mua gom tích cực trở lại trong các phiên gần nhất (> 10 tỷ/phiên)" if is_fn_rev else ""

        doc.add_heading("4. BẢNG THÔNG SỐ ĐỊNH LƯỢNG RÚT GỌN (FACT SHEET)", level=1)
        doc.add_paragraph(f"• Giá mở: {start_p:,.2f} | Giá đóng: {end_p:,.2f} ({net_pct_val:+.2f}%)")
        doc.add_paragraph(f"• Khung dao động: {low_m:,.2f} – {high_m:,.2f} (Biên độ {amp_pct:.2f}%)")
        doc.add_paragraph(f"• Tỷ lệ phiên: {up_b} tăng / {down_b} giảm (Vol TB: {avg_v:.2f}x MA20)")
        doc.add_paragraph(f"• Dòng tiền Khối ngoại: {fn_str}")
        if is_fn_rev:
            doc.add_paragraph("• Tín hiệu Khối ngoại ngắn hạn: ⭐ Dòng tiền Khối ngoại đảo chiều mua gom tích cực trở lại trong các phiên gần nhất (> 10 tỷ/phiên)")
        doc.add_paragraph(f"• Đường trung bình: MA20 = {ma20_v:,.2f} | MA50 = {ma50_v:,.2f} | MA200 = {ma200_v:,.2f}")
        doc.add_paragraph(f"• Đỉnh 60 phiên: {rh60:,.2f} (Cách {dh60_pct:+.2f}%)")

        bio = io.BytesIO()
        doc.save(bio)
        return bio.getvalue()

    def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Nhận fact_sheet và strategist_output để tổng hợp kế hoạch tác chiến.
        Tự động gọi AutoPlaybookAuditor.log_pending_analysis để lưu vào hàng đợi kiểm chứng ngầm.
        """
        fact_sheet = input_data.get("fact_sheet", {})
        strategist_output = input_data.get("strategist_output", {})

        plan = self.determine_action_plan(fact_sheet, strategist_output)
        md_report = self.compile_full_report_markdown(fact_sheet, strategist_output, plan)
        docx_bytes = self.export_to_docx(fact_sheet, strategist_output, plan)

        # KÍCH HOẠT VÒNG LẶP TỰ ĐỘNG GHI NHỚ (AUTO-LOGGING PIPELINE)
        try:
            symbol = fact_sheet.get("symbol", "CP")
            struct_m = fact_sheet.get("structure_metrics", {})
            as_of_date = struct_m.get("end_date") or fact_sheet.get("as_of_date", "")
            trend_m = fact_sheet.get("trend_metrics", {})
            c_price = float(trend_m.get("current_price", 0.0) or struct_m.get("end_price", 0.0))

            auditor = AutoPlaybookAuditor()
            auditor.log_pending_analysis(
                symbol=symbol,
                date=as_of_date,
                entry_price=c_price,
                sl_price=plan.get("stop_loss_price", c_price * 0.95),
                tp1_price=plan.get("tp1_price", c_price * 1.08),
                tp2_price=plan.get("tp2_price", c_price * 1.16),
                recommendation=plan.get("recommendation", ""),
                vsa_signals_context=fact_sheet.get("key_vsa_signals", []),
                cvd_context={
                    "cvd_divergence": trend_m.get("cvd_divergence", ""),
                    "timeline": fact_sheet.get("daily_flow_timeline", []),
                },
                fact_sheet=fact_sheet,
                report_text=md_report,
            )
        except Exception:
            pass  # Hoạt động ngầm an toàn, không làm gián đoạn luồng chính

        return {
            "status": "success",
            "agent": self.name,
            "role": self.role,
            "plan": plan,
            "markdown_report": md_report,
            "docx_bytes": docx_bytes,
        }

