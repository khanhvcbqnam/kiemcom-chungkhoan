"""
==============================================================================
MODULE: AUTO PLAYBOOK AUDITOR (BỘ NÃO TRI THỨC KẾ THỪA & KIỂM CHỨNG TỰ ĐỘNG)
Dự án: Kiemcom_chungkhoan
Chức năng:
1. log_pending_analysis: Tự động ghi lại phân tích mới vào hàng đợi pending_evaluations.json.
2. audit_historical_evaluations: Tự động kiểm chứng diễn biến giá sau T+10 đến T+20 phiên:
   - Chạm TP1/TP2 -> Đóng gói thành Ca Mẫu Thành Công (SUCCESSFUL_EXPANSION).
   - Dính Stop Loss -> Đóng gói thành Ca Mẫu Bẫy Giá Thất Bại (FAILED_BREAKOUT_TRAP).
   - Duy trì giới hạn cân bằng: Tối đa 5 ca Thành Công và 3 ca Bẫy Giá (FIFO).
3. get_playbook_stats: Trích xuất thống kê trạng thái Bộ Não Playbook.
4. get_playbook_prompt_context: Cung cấp tri thức kế thừa nhúng vào Prompt của Agent.
==============================================================================
"""

import os
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import pandas as pd

from config import DATA_DIR
from src.data_loader import load_stock_data

# Đường dẫn tệp dữ liệu tri thức
BASE_DIR = Path(__file__).resolve().parent.parent.parent
PLAYBOOK_FILE = BASE_DIR / "src" / "knowledge_base" / "playbook_cases.json"
PENDING_FILE = BASE_DIR / "data" / "pending_evaluations.json"


class AutoPlaybookAuditor:
    """
    Hệ thống Tự Động Kiểm Chứng & Tích Lũy Tri Thức Giao Dịch (Auto Playbook Auditor).
    """

    def __init__(
        self,
        playbook_path: Optional[Path] = None,
        pending_path: Optional[Path] = None,
    ) -> None:
        self.playbook_file = playbook_path or PLAYBOOK_FILE
        self.pending_file = pending_path or PENDING_FILE
        self._ensure_storage_exists()

    def _ensure_storage_exists(self) -> None:
        """Đảm bảo thư mục và tệp lưu trữ luôn sẵn sàng."""
        self.playbook_file.parent.mkdir(parents=True, exist_ok=True)
        self.pending_file.parent.mkdir(parents=True, exist_ok=True)

        if not self.playbook_file.exists():
            default_playbook = {
                "max_successful_cases": 5,
                "max_failed_cases": 3,
                "successful_cases": [],
                "failed_cases": [],
            }
            with open(self.playbook_file, "w", encoding="utf-8") as f:
                json.dump(default_playbook, f, ensure_ascii=False, indent=2)

        if not self.pending_file.exists():
            with open(self.pending_file, "w", encoding="utf-8") as f:
                json.dump([], f, ensure_ascii=False, indent=2)

    def load_playbook(self) -> Dict[str, Any]:
        """Đọc tệp playbook_cases.json."""
        self._ensure_storage_exists()
        try:
            with open(self.playbook_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {
                "max_successful_cases": 5,
                "max_failed_cases": 3,
                "successful_cases": [],
                "failed_cases": [],
            }

    def save_playbook(self, data: Dict[str, Any]) -> None:
        """Ghi tệp playbook_cases.json."""
        self._ensure_storage_exists()
        with open(self.playbook_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load_pending(self) -> List[Dict[str, Any]]:
        """Đọc danh sách phân tích đang chờ kiểm chứng."""
        self._ensure_storage_exists()
        try:
            with open(self.pending_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def save_pending(self, items: List[Dict[str, Any]]) -> None:
        """Ghi danh sách phân tích đang chờ kiểm chứng."""
        self._ensure_storage_exists()
        with open(self.pending_file, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)

    def log_pending_analysis(
        self,
        symbol: str,
        date: str,
        entry_price: float,
        sl_price: float,
        tp1_price: float,
        tp2_price: float,
        recommendation: str = "",
        vsa_signals_context: Optional[List[Dict[str, Any]]] = None,
        cvd_context: Optional[Dict[str, Any]] = None,
        fact_sheet: Optional[Dict[str, Any]] = None,
        report_text: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Tự động ghi lại phân tích mới vào hàng đợi pending_evaluations.json.
        Lưu đầy đủ: symbol, as_of_date, entry_price, sl_price, tp1_price, tp2_price,
        recommendation, vsa_signals_context, cvd_context.
        """
        clean_sym = symbol.strip().upper()
        clean_date = str(date).strip()
        item_id = f"{clean_sym}_{clean_date}"

        pending_items = self.load_pending()

        # Kiểm tra xem đã có bản ghi của mã và ngày này chưa
        for item in pending_items:
            if item.get("id") == item_id:
                # Cập nhật thông số giá mới nhất
                item["entry_price"] = float(entry_price)
                item["sl_price"] = float(sl_price)
                item["tp1_price"] = float(tp1_price)
                item["tp2_price"] = float(tp2_price)
                item["recommendation"] = recommendation or item.get("recommendation", "")
                item["vsa_signals_context"] = vsa_signals_context if vsa_signals_context is not None else item.get("vsa_signals_context", [])
                item["cvd_context"] = cvd_context if cvd_context is not None else item.get("cvd_context", {})
                item["fact_sheet"] = fact_sheet or item.get("fact_sheet", {})
                item["updated_at"] = pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")
                self.save_pending(pending_items)
                return {"status": "updated", "id": item_id}

        new_entry = {
            "id": item_id,
            "symbol": clean_sym,
            "eval_date": clean_date,
            "entry_price": float(entry_price),
            "sl_price": float(sl_price),
            "tp1_price": float(tp1_price),
            "tp2_price": float(tp2_price),
            "recommendation": recommendation,
            "vsa_signals_context": vsa_signals_context or (fact_sheet.get("key_vsa_signals", []) if fact_sheet else []),
            "cvd_context": cvd_context or {
                "cvd_divergence": (fact_sheet.get("trend_metrics", {}).get("cvd_divergence", "") if fact_sheet else ""),
                "timeline": (fact_sheet.get("daily_flow_timeline", []) if fact_sheet else []),
            },
            "status": "PENDING",
            "fact_sheet": fact_sheet or {},
            "report_summary": (report_text[:400] + "...") if report_text else "",
            "created_at": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

        pending_items.append(new_entry)
        self.save_pending(pending_items)
        return {"status": "added", "id": item_id}

    def audit_historical_evaluations(
        self,
        data_dir: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """
        Tự động quét lại diễn biến giá thực tế sau T+1 đến T+20 phiên:
        - Chạm TP1/TP2 -> SUCCESSFUL_EXPANSION -> đưa vào playbook_cases.json
        - Chạm Stop Loss -> FAILED_BREAKOUT_TRAP -> đưa vào playbook_cases.json
        - Giữ giới hạn tối đa 5 ca Thành Công và 3 ca Bẫy Giá (FIFO).
        """
        pending_items = self.load_pending()
        if not pending_items:
            return {"audited": 0, "success": 0, "failed": 0, "pending": 0}

        playbook = self.load_playbook()
        successful_cases = playbook.get("successful_cases", [])
        failed_cases = playbook.get("failed_cases", [])
        max_succ = playbook.get("max_successful_cases", 5)
        max_fail = playbook.get("max_failed_cases", 3)

        effective_dir = data_dir or DATA_DIR
        audited_count = 0
        new_success_count = 0
        new_failed_count = 0

        # Tập hợp các case_id đã tồn tại trong playbook để tránh trùng lặp
        existing_case_ids = {c.get("case_id") for c in successful_cases + failed_cases}

        for item in pending_items:
            if item.get("status") != "PENDING":
                continue

            sym = item.get("symbol")
            eval_date_str = item.get("eval_date")
            entry_p = float(item.get("entry_price", 0.0))
            sl_p = float(item.get("sl_price", 0.0))
            tp1_p = float(item.get("tp1_price", 0.0))
            tp2_p = float(item.get("tp2_price", 0.0))
            fact_sheet = item.get("fact_sheet", {})

            if entry_p <= 0 or sl_p <= 0 or tp1_p <= 0:
                continue

            df = load_stock_data(sym, data_dir=effective_dir)
            if df is None or df.empty:
                continue

            # Lọc các phiên xảy ra sau ngày đánh giá
            try:
                eval_dt = pd.to_datetime(eval_date_str)
                df_temp = df.copy()
                df_temp["_dt"] = pd.to_datetime(df_temp["date"])
                after_df = df_temp[df_temp["_dt"] > eval_dt].sort_values("_dt").reset_index(drop=True)
            except Exception:
                continue

            if after_df.empty:
                continue

            audited_count += 1
            max_check_bars = min(len(after_df), 20)
            outcome = None
            hit_bar_idx = 0
            hit_date_str = ""

            for i in range(max_check_bars):
                row = after_df.iloc[i]
                b_high = float(row["high"])
                b_low = float(row["low"])
                b_date = pd.to_datetime(row["date"]).strftime("%Y-%m-%d")

                # Kiểm tra chạm Stop Loss trước
                if b_low <= sl_p:
                    outcome = "FAILED"
                    hit_bar_idx = i + 1
                    hit_date_str = b_date
                    break
                # Kiểm tra chạm TP1
                elif b_high >= tp1_p:
                    outcome = "SUCCESS"
                    hit_bar_idx = i + 1
                    hit_date_str = b_date
                    break

            case_unique_id = f"AUTO_{sym}_{eval_date_str}"

            if outcome == "SUCCESS":
                max_gain = round(((after_df.iloc[:hit_bar_idx]["high"].max() - entry_p) / entry_p) * 100.0, 2)
                item["status"] = "COMPLETED_SUCCESS"
                item["outcome_note"] = f"Chạm TP1 (+{((tp1_p - entry_p)/entry_p)*100:.1f}%) tại T+{hit_bar_idx} ({hit_date_str})"
                new_success_count += 1

                if case_unique_id not in existing_case_ids:
                    trend_m = fact_sheet.get("trend_metrics", {})
                    struct_m = fact_sheet.get("structure_metrics", {})
                    rs_val = trend_m.get("mansfield_rs", 0.0)
                    foreign_s = trend_m.get("foreign_net_val_str", "0")

                    new_case = {
                        "case_id": case_unique_id,
                        "type": "SUCCESSFUL_EXPANSION",
                        "symbol": sym,
                        "date": eval_date_str,
                        "entry_price": entry_p,
                        "tp_reached": f"TP1 (+{((tp1_p - entry_p)/entry_p)*100:.1f}%) tại T+{hit_bar_idx}",
                        "max_gain_pct": max_gain,
                        "pattern_summary": f"Cổ phiếu {sym} bứt phá thành công từ nền giá {entry_p:,.2f}, nổ SOS giữ được nền MA20 và chạm mục tiêu TP1 {tp1_p:,.2f} tại T+{hit_bar_idx}.",
                        "key_criteria": [
                            f"Nổ SOS giữ được nền MA20 ({trend_m.get('ma20', 0):,.2f}) và bứt phá thành công",
                            f"Mansfield RS đạt {rs_val:+.2f} thể hiện sức mạnh vượt trội",
                            f"Khối ngoại mua ròng {foreign_s} hỗ trợ xu hướng",
                        ],
                        "lesson_learned": "Nổ SOS giữ được nền MA20 và bứt phá thành công. Giải ngân quanh vùng giá an toàn và kiên nhẫn nắm giữ theo chu kỳ T+ giúp hiện thực hóa lợi nhuận tối ưu.",
                    }
                    successful_cases.append(new_case)
                    existing_case_ids.add(case_unique_id)

            elif outcome == "FAILED":
                loss_pct = round(((sl_p - entry_p) / entry_p) * 100.0, 1)
                item["status"] = "COMPLETED_FAILED"
                item["outcome_note"] = f"Dính Stop Loss ({loss_pct:.1f}%) tại T+{hit_bar_idx} ({hit_date_str})"
                new_failed_count += 1

                if case_unique_id not in existing_case_ids:
                    trend_m = fact_sheet.get("trend_metrics", {})
                    shocks = fact_sheet.get("shock_vol_bars", [])
                    has_wick = any(s.get("upper_wick_pct", 0) >= 40.0 for s in shocks)
                    cvd_div = trend_m.get("cvd_divergence", "")

                    # Bóc tách CVD của 2 phiên chỉnh sau SOS
                    cvd_data = item.get("cvd_context", {})
                    timeline = cvd_data.get("timeline", []) or fact_sheet.get("daily_flow_timeline", [])
                    heavy_cvd_dump = False
                    if len(timeline) >= 3:
                        delta_recent_2 = float(timeline[-1].get("volume_delta", 0.0)) + float(timeline[-2].get("volume_delta", 0.0))
                        prior_bull_delta = 0.0
                        for pb in reversed(timeline[:-2]):
                            pd_val = float(pb.get("volume_delta", 0.0))
                            if pd_val > 0:
                                prior_bull_delta = pd_val
                                break
                        if delta_recent_2 < 0 and prior_bull_delta > 0 and abs(delta_recent_2) >= 0.5 * prior_bull_delta:
                            heavy_cvd_dump = True

                    failure_triggers = [
                        f"Giá bị bán thủng mốc hỗ trợ Stop Loss {sl_p:,.2f} tại phiên T+{hit_bar_idx}",
                    ]
                    if heavy_cvd_dump:
                        failure_triggers.append("Sau nến SOS xuất hiện 2 phiên chỉnh bị xả CVD âm lớn hơn 50% lực mua phiên tăng")
                    if has_wick:
                        failure_triggers.append("Râu trên nến trước đó dài báo hiệu lực cung cản chốt lời mạnh")
                    if "Phân kỳ Âm" in cvd_div:
                        failure_triggers.append("CVD phân kỳ âm phản ánh lực bán chủ động áp đảo lực mua")

                    case_type_code = "CASE_POST_SOS_DISTRIBUTION_TRAP" if heavy_cvd_dump else "FAILED_BREAKOUT_TRAP"
                    lesson_text = (
                        "Sau nến SOS nếu 2 phiên chỉnh bị xả CVD âm lớn hơn 50% thì xác suất bẫy giá lên tới 80%. Tuyệt đối không bắt đáy khi CVD bán chủ động dâng cao."
                        if heavy_cvd_dump else
                        "Tuân thủ kỷ luật cắt lỗ tuyệt đối khi giá vi phạm mốc hỗ trợ; không bao giờ gồng lỗ khi cấu trúc bị phá vỡ."
                    )

                    new_case = {
                        "case_id": case_unique_id,
                        "type": case_type_code,
                        "symbol": sym,
                        "date": eval_date_str,
                        "entry_price": entry_p,
                        "sl_hit": f"Stop Loss ({loss_pct:.1f}%) tại T+{hit_bar_idx}",
                        "pattern_summary": f"Cổ phiếu {sym} sau nhịp đẩy giá quanh {entry_p:,.2f} đã gặp áp lực xả hàng làm thủng mốc SL {sl_p:,.2f}.",
                        "failure_triggers": failure_triggers,
                        "lesson_learned": lesson_text,
                    }
                    failed_cases.append(new_case)
                    existing_case_ids.add(case_unique_id)

            elif max_check_bars >= 20:
                # Quá 20 phiên không chạm TP1 lẫn SL -> Đóng trạng thái Sideway
                item["status"] = "COMPLETED_SIDEWAYS"
                item["outcome_note"] = "Đi ngang tích lũy quá 20 phiên chưa kích hoạt TP1 hoặc SL"

        # Duy trì giới hạn cân bằng (FIFO): tối đa 5 Thành công, 3 Bẫy giá thất bại
        if len(successful_cases) > max_succ:
            successful_cases = successful_cases[-max_succ:]
        if len(failed_cases) > max_fail:
            failed_cases = failed_cases[-max_fail:]

        playbook["successful_cases"] = successful_cases
        playbook["failed_cases"] = failed_cases
        self.save_playbook(playbook)
        self.save_pending(pending_items)

        active_pending = sum(1 for x in pending_items if x.get("status") == "PENDING")
        return {
            "audited": audited_count,
            "success": new_success_count,
            "failed": new_failed_count,
            "pending": active_pending,
        }

    def get_playbook_stats(self) -> Dict[str, Any]:
        """Trích xuất thống kê tổng thể Bộ Não Playbook."""
        playbook = self.load_playbook()
        pending = self.load_pending()

        succ_cases = playbook.get("successful_cases", [])
        fail_cases = playbook.get("failed_cases", [])
        pending_count = sum(1 for x in pending if x.get("status") == "PENDING")
        completed_count = len(pending) - pending_count

        return {
            "total_verified_cases": len(succ_cases) + len(fail_cases),
            "successful_count": len(succ_cases),
            "failed_count": len(fail_cases),
            "pending_count": pending_count,
            "completed_count": completed_count,
            "successful_cases": succ_cases,
            "failed_cases": fail_cases,
        }

    def get_playbook_prompt_context(self) -> str:
        """
        Nén tri thức kế thừa của các ca mẫu thành công và bẫy giá thất bại
        thành đoạn văn bản súc tích để nhúng trực tiếp vào Agent 2-3 (WyckoffStrategist).
        """
        stats = self.get_playbook_stats()
        succ_cases = stats["successful_cases"]
        fail_cases = stats["failed_cases"]

        lines = ["BỘ NÃO PLAYBOOK ĐÃ KIỂM CHỨNG TỰ ĐỘNG (INHERITED KNOWLEDGE):"]

        if succ_cases:
            lines.append("1. CÁC CA MẪU HÌNH THÀNH CÔNG ĐIỂN HÌNH (BENCHMARKS):")
            for c in succ_cases:
                lines.append(f"  + [{c.get('symbol')} ngày {c.get('date')}]: {c.get('pattern_summary')} -> {c.get('tp_reached')}. Bài học: {c.get('lesson_learned')}")

        if fail_cases:
            lines.append("2. CÁC CA BẪY GIÁ THẤT BẠI CẦN CẢNH GIÁC (RISK TRAPS):")
            for c in fail_cases:
                lines.append(f"  + [{c.get('symbol')} ngày {c.get('date')}]: {c.get('pattern_summary')} -> {c.get('sl_hit')}. Bài học: {c.get('lesson_learned')}")

        return "\n".join(lines)


def render_playbook_status_widget(key_prefix: str = "tab10") -> None:
    """
    Widget giao diện Streamlit: '🧠 Trạng Thái Bộ Não Playbook (Inherited Knowledge)'
    Báo cáo số lượng ca mẫu chuẩn hiện có (X ca Thành Công và Y ca Bẫy Giá Thất Bại được kiểm chứng tự động).
    """
    import streamlit as st
    auditor = AutoPlaybookAuditor()
    stats = auditor.get_playbook_stats()

    succ_cnt = stats["successful_count"]
    fail_cnt = stats["failed_count"]
    pend_cnt = stats["pending_count"]

    st.markdown(
        f"""
        <div style="background: linear-gradient(135deg, #131B2E 0%, #0D1527 100%);
                    border: 1px solid #334155; border-radius: 10px; padding: 14px 18px; margin-bottom: 16px;">
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;">
                <div style="display: flex; align-items: center; gap: 8px;">
                    <span style="font-size: 1.25rem;">🧠</span>
                    <span style="font-size: 0.95rem; font-weight: 700; color: #38BDF8;">
                        TRẠNG THÁI BỘ NÃO PLAYBOOK (INHERITED KNOWLEDGE)
                    </span>
                </div>
                <div style="display: flex; gap: 8px; font-size: 0.8rem; flex-wrap: wrap;">
                    <span style="background: rgba(16, 185, 129, 0.15); color: #10B981; border: 1px solid #10B981; padding: 3px 8px; border-radius: 4px; font-weight: 600;">
                        🟢 {succ_cnt} Ca Thành Công
                    </span>
                    <span style="background: rgba(239, 68, 68, 0.15); color: #EF4444; border: 1px solid #EF4444; padding: 3px 8px; border-radius: 4px; font-weight: 600;">
                        🔴 {fail_cnt} Ca Bẫy Giá Thất Bại
                    </span>
                    <span style="background: rgba(245, 158, 11, 0.15); color: #F59E0B; border: 1px solid #F59E0B; padding: 3px 8px; border-radius: 4px; font-weight: 600;">
                        ⏳ {pend_cnt} Đang Theo Dõi
                    </span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("🔍 Chi Tiết Ca Mẫu & Bài Học Kinh Nghiệm Trong Playbook", expanded=False):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("##### 🟢 Ca Mẫu Hình Thành Công (Benchmarks)")
            if stats["successful_cases"]:
                for c in stats["successful_cases"]:
                    st.markdown(f"**[{c.get('symbol')}] Ngày {c.get('date')}** — `{c.get('tp_reached')}`")
                    st.caption(f"• Tóm tắt: {c.get('pattern_summary')}")
                    st.caption(f"• 💡 Bài học: {c.get('lesson_learned')}")
                    st.markdown("<div style='height: 4px;'></div>", unsafe_allow_html=True)
            else:
                st.caption("Chưa có ca thành công được lưu trữ.")
        with c2:
            st.markdown("##### 🔴 Ca Mẫu Bẫy Giá Thất Bại (Trap Warnings)")
            if stats["failed_cases"]:
                for c in stats["failed_cases"]:
                    st.markdown(f"**[{c.get('symbol')}] Ngày {c.get('date')}** — `{c.get('sl_hit')}`")
                    st.caption(f"• Tóm tắt: {c.get('pattern_summary')}")
                    st.caption(f"• 🚨 Bài học: {c.get('lesson_learned')}")
                    st.markdown("<div style='height: 4px;'></div>", unsafe_allow_html=True)
            else:
                st.caption("Chưa có ca bẫy giá thất bại.")

        st.caption("ℹ️ *Cơ chế tự động hóa: Hệ thống theo dõi sau T+10..T+20 phiên, tự động kiểm chứng kết quả và duy trì tối đa 5 ca Thành công, 3 ca Bẫy giá (FIFO) để tránh quá tải Prompt.*")
