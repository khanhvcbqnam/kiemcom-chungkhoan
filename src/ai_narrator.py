"""
==============================================================================
MODULE: AI WYCKOFF NARRATOR (MULTI-AGENT SYSTEM INTEGRATION & UI WIDGET)
Dự án: Kiemcom_chungkhoan
Kiến trúc: Plug-and-Play Multi-Agent System:
- Agent 1: QuantDiagnostician (Lõi Chẩn Đoán Thuần Số Học)
- Agent 2 & 3: WyckoffStrategist (Chiến Lược Gia Wyckoff & Phản Biện Rủi Ro)
- Agent 4: ExecutiveReporter (Giám Đốc Điều Hành & Xuất Bản Báo Cáo)
==============================================================================
"""

import os
import json
import warnings
from typing import Any, Dict, List, Optional
import pandas as pd
import streamlit as st

from src.agents import (
    QuantDiagnostician,
    WyckoffStrategist,
    ExecutiveReporter,
)

warnings.filterwarnings("ignore", category=FutureWarning)


def _sanitize_api_key(raw_key: str) -> str:
    if not raw_key:
        return ""
    return str(raw_key).strip().strip('"').strip("'").strip()


def _is_valid_gemini_key_format(key: str) -> bool:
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


def prepare_context_summary(
    df: pd.DataFrame,
    symbol: str = "CP",
    lookback_bars: int = 5,
    as_of_date: Optional[str] = None,
) -> Dict[str, Any]:
    """Tương thích ngược: sử dụng Agent 1 để trích xuất Fact Sheet chuẩn."""
    agent1 = QuantDiagnostician()
    res = agent1.run({
        "df": df,
        "symbol": symbol,
        "lookback_bars": lookback_bars,
        "as_of_date": as_of_date,
    })
    return res.get("fact_sheet", {})


def generate_ai_wyckoff_synthesis(
    df: pd.DataFrame,
    symbol: str = "CP",
    timeframe_mode: str = "1_week",
    api_key: Optional[str] = None,
    as_of_date: Optional[str] = None,
) -> str:
    """Tương thích ngược: chạy qua pipeline Đa Tác Nhân và trả về Markdown report."""
    mode_str = str(timeframe_mode).lower()
    lookback = 20 if ("month" in mode_str or "tháng" in mode_str or "20" in mode_str) else 5

    # 1. Agent 1
    agent1 = QuantDiagnostician()
    res1 = agent1.run({
        "df": df,
        "symbol": symbol,
        "lookback_bars": lookback,
        "as_of_date": as_of_date,
    })
    fact_sheet = res1.get("fact_sheet", {})

    # 2. Agent 2 & 3
    agent23 = WyckoffStrategist()
    res23 = agent23.run({
        "fact_sheet": fact_sheet,
        "api_key": api_key,
    })

    # 3. Agent 4
    agent4 = ExecutiveReporter()
    res4 = agent4.run({
        "fact_sheet": fact_sheet,
        "strategist_output": res23,
    })

    return res4.get("markdown_report", "")


def render_ai_wyckoff_assistant_widget(
    df: pd.DataFrame,
    symbol: str,
    as_of_date: Optional[str] = None,
    key_prefix: str = "tab10",
) -> None:
    """
    Widget Giao diện Streamlit Hiện đại:
    '🤖 Trợ Lý Đa Tác Nhân (Multi-Agent System): Phân Tích Cung Cầu Chuyên Sâu'
    Thực thi tuần tự qua Pipeline:
      - Agent 1: QuantDiagnostician (Fact Sheet)
      - Agent 2 & 3: WyckoffStrategist (Bullish & Devil's Advocate)
      - Agent 4: ExecutiveReporter (Action Plan & Export DOCX/MD)
    """
    if df is None or df.empty:
        return

    st.markdown("---")
    st.markdown(
        f"""
        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px;">
            <div style="display: flex; align-items: center; gap: 10px;">
                <span style="font-size: 1.6rem;">🤖</span>
                <div>
                    <h3 style="margin: 0; padding: 0; color: #00E5FF; font-size: 1.3rem; font-weight: 800; letter-spacing: 0.3px;">
                        Trợ Lý Đa Tác Nhân (Multi-Agent System): Phân Tích Cung Cầu Chuyên Sâu ({symbol})
                    </h3>
                    <span style="font-size: 0.85rem; color: #94A3B8;">
                        Kiến trúc Plug-and-Play: Agent 1 (Quant) ➔ Agent 2-3 (Wyckoff & Risk Critic) ➔ Agent 4 (Executive Action)
                    </span>
                </div>
            </div>
            <div>
                <span style="background: rgba(0, 229, 255, 0.1); border: 1px solid #00E5FF; color: #00E5FF;
                             padding: 4px 12px; border-radius: 6px; font-size: 0.8rem; font-weight: 700;">
                    4-AGENT PIPELINE
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c_col1, c_col2, c_col3 = st.columns([2.0, 1.8, 1.4])
    with c_col1:
        timeframe_choice = st.selectbox(
            "⏳ Chọn chu kỳ phân tích cấu trúc:",
            options=[
                "Toàn cảnh 1 Tuần (5 phiên)",
                "Toàn cảnh 1 Tháng (20 phiên)",
            ],
            index=1,  # Mặc định 20 phiên theo chuẩn Wyckoff
            key=f"{key_prefix}_tf_choice",
        )
    with c_col2:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        btn_run = st.button(
            "🚀 Khởi Chạy Hệ Thống Đa Tác Nhân",
            key=f"{key_prefix}_btn_run_mas",
            type="primary",
            use_container_width=True,
        )
    with c_col3:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        status_placeholder = st.empty()
        resolved_key = _sanitize_api_key(
            st.session_state.get(f"{key_prefix}_user_gemini_key", "") or _get_api_key_from_env()
        )
        auth_401_failed = bool(st.session_state.get(f"{key_prefix}_gemini_auth_401", False))
        if not resolved_key:
            status_text = "🟡 Lõi Định Lượng (Offline)"
        elif not _is_valid_gemini_key_format(resolved_key) or auth_401_failed:
            status_text = "🔴 Gemini AI: Lỗi xác thực / Sai định dạng Key"
        else:
            status_text = "🟢 Gemini AI: Đã kết nối"
        status_placeholder.caption(f"**Trạng thái AI:** {status_text}")

    # Tùy chọn cấu hình API Key
    with st.expander("🔑 Cấu hình Google Gemini API Key (Tùy chọn - nếu muốn chạy trực tiếp API cá nhân)", expanded=False):
        user_key_input = st.text_input(
            "Nhập Google Gemini API Key:",
            value=st.session_state.get(f"{key_prefix}_user_gemini_key", ""),
            type="password",
            key=f"{key_prefix}_gemini_key_input",
            help="Lấy API Key miễn phí tại: https://aistudio.google.com/app/apikey",
        )
        if user_key_input:
            clean_user_key = _sanitize_api_key(user_key_input)
            if clean_user_key != st.session_state.get(f"{key_prefix}_user_gemini_key", ""):
                st.session_state[f"{key_prefix}_gemini_auth_401"] = False
            st.session_state[f"{key_prefix}_user_gemini_key"] = clean_user_key
            os.environ["GEMINI_API_KEY"] = clean_user_key

    # Khóa bộ nhớ đệm kết quả
    storage_key = f"{key_prefix}_mas_result_{symbol}_{timeframe_choice}_{as_of_date or 'latest'}"

    if btn_run:
        lookback = 20 if "20" in timeframe_choice else 5
        key_to_use = st.session_state.get(f"{key_prefix}_user_gemini_key", "")

        with st.status("🧠 Đang kích hoạt Pipeline Đa Tác Nhân...", expanded=True) as status_box:
            st.write("📊 **Agent 1 (QuantDiagnostician):** Trích xuất Fact Sheet số học, lọc Shock Vol & Dry-up bars...")
            agent1 = QuantDiagnostician()
            res1 = agent1.run({
                "df": df,
                "symbol": symbol,
                "lookback_bars": lookback,
                "as_of_date": as_of_date,
            })
            fact_sheet = res1.get("fact_sheet", {})

            st.write("⚖️ **Agent 2 & 3 (WyckoffStrategist):** Đánh giá Cung Cầu Thuận & Phản biện Rủi ro (Devil's Advocate)...")
            agent23 = WyckoffStrategist()
            res23 = agent23.run({
                "fact_sheet": fact_sheet,
                "api_key": key_to_use,
            })
            err_23 = str(res23.get("api_error", "") or "")
            if "401" in err_23 or "403" in err_23 or "Sai định dạng" in err_23 or "API key not valid" in err_23:
                st.session_state[f"{key_prefix}_gemini_auth_401"] = True
                status_placeholder.caption("**Trạng thái AI:** 🔴 Gemini AI: Lỗi xác thực / Sai định dạng Key")
            elif "Google Gemini" in str(res23.get("engine_used", "")):
                st.session_state[f"{key_prefix}_gemini_auth_401"] = False
                status_placeholder.caption("**Trạng thái AI:** 🟢 Gemini AI: Đã kết nối")

            st.write("🎯 **Agent 4 (ExecutiveReporter):** Chốt Khuyến Nghị, khóa 4 Tham Số Giao Dịch & Render DOCX/MD...")
            agent4 = ExecutiveReporter()
            res4 = agent4.run({
                "fact_sheet": fact_sheet,
                "strategist_output": res23,
            })

            # Tự động ghi lại phân tích mới vào hàng đợi kiểm chứng Playbook
            try:
                from src.knowledge_base.auto_playbook_auditor import AutoPlaybookAuditor
                auditor = AutoPlaybookAuditor()
                eval_date = as_of_date or fact_sheet.get("structure_metrics", {}).get("end_date") or pd.Timestamp.now().strftime("%Y-%m-%d")
                auditor.log_pending_analysis(
                    symbol=symbol,
                    date=eval_date,
                    entry_price=float(fact_sheet.get("trend_metrics", {}).get("current_price", 0.0)),
                    sl_price=float(res4.get("plan", {}).get("stop_loss_price", 0.0)),
                    tp1_price=float(res4.get("plan", {}).get("tp1_price", 0.0)),
                    tp2_price=float(res4.get("plan", {}).get("tp2_price", 0.0)),
                    fact_sheet=fact_sheet,
                    report_text=res4.get("markdown_report", ""),
                )
            except Exception:
                pass

            status_box.update(label="✅ Hoàn tất toàn bộ Pipeline Đa Tác Nhân (Đã tự động lưu vào hàng đợi kiểm chứng Playbook)!", state="complete", expanded=False)

            st.session_state[storage_key] = {
                "fact_sheet": fact_sheet,
                "strategist": res23,
                "executive": res4,
            }

    if storage_key in st.session_state:
        data = st.session_state[storage_key]
        fact_sheet = data["fact_sheet"]
        strategist = data["strategist"]
        executive = data["executive"]
        plan = executive["plan"]

        # =====================================================================
        # KHUNG BANNER KHUYẾN NGHỊ & 4 THÔNG SỐ KHÓA CHẶT
        # =====================================================================
        badge_color = plan["rec_badge_color"]
        if strategist.get("api_error"):
            st.warning(strategist["api_error"])
        st.markdown(
            f"""
            <div style="background: linear-gradient(135deg, #0F172A 0%, #090D1A 100%);
                        border: 2px solid {badge_color};
                        border-radius: 12px;
                        padding: 18px 24px;
                        margin-top: 15px;
                        margin-bottom: 20px;
                        box-shadow: 0 6px 25px rgba(0,0,0,0.45);">
                <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #1E293B; padding-bottom: 10px; margin-bottom: 14px;">
                    <div>
                        <span style="font-size: 0.8rem; font-weight: 700; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.8px;">
                            🏛️ KẾT LUẬN ĐIỀU HÀNH TỔNG HỢP (EXECUTIVE DECISION)
                        </span>
                        <div style="font-size: 1.4rem; font-weight: 900; color: #F8FAFC; margin-top: 2px;">
                            {symbol} — {timeframe_choice}
                        </div>
                    </div>
                    <div style="text-align: right;">
                        <span style="background-color: {badge_color}22; color: {badge_color}; border: 1.5px solid {badge_color};
                                     font-size: 1.05rem; font-weight: 800; padding: 6px 18px; border-radius: 8px;">
                            {plan['recommendation']}
                        </span>
                        <div style="font-size: 0.8rem; color: #94A3B8; margin-top: 4px;">{strategist.get('engine_used', '')}</div>
                    </div>
                </div>
                <div style="font-size: 0.95rem; color: #CBD5E1; margin-bottom: 12px;">
                    <b>Định hướng:</b> {plan['rec_sub']}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # 4 Thẻ Metric Khóa Chặt Tham Số
        m1, m2, m3, m4 = st.columns(4)
        if plan.get("is_defensive"):
            with m1:
                st.markdown(
                    f"""<div class="metric-card" style="border-left: 4px solid #EF4444;">
                    <div class="metric-title">1. VÙNG MUA AN TOÀN</div>
                    <div class="metric-value" style="color: #F87171; font-size: 0.92rem; font-weight: 800; line-height: 1.35;">TẠM NGỪNG MUA MỚI</div>
                    <div class="metric-sub">Chờ tín hiệu cân bằng nền giá</div>
                    </div>""",
                    unsafe_allow_html=True,
                )
            with m2:
                st.markdown(
                    f"""<div class="metric-card" style="border-left: 4px solid #EF4444;">
                    <div class="metric-title">2. PHÒNG THỦ / HẠ TỶ TRỌNG</div>
                    <div class="metric-value" style="color: #F87171; font-size: 1.05rem; font-weight: 800;">{plan['stop_loss_price']:,.2f}</div>
                    <div class="metric-sub">Vi phạm đáy gần nhất</div>
                    </div>""",
                    unsafe_allow_html=True,
                )
            with m3:
                st.markdown(
                    f"""<div class="metric-card" style="border-left: 4px solid #F59E0B;">
                    <div class="metric-title">3. VÙNG CẢN HẠ TỶ TRỌNG</div>
                    <div class="metric-value" style="color: #FBBF24; font-size: 1.05rem; font-weight: 800;">MA20: {plan['tp1_price']:,.2f}</div>
                    <div class="metric-sub">Canh hạ khi hồi chạm cản</div>
                    </div>""",
                    unsafe_allow_html=True,
                )
            with m4:
                st.markdown(
                    f"""<div class="metric-card" style="border-left: 4px solid #94A3B8;">
                    <div class="metric-title">4. TỶ LỆ LỢI NHUẬN : RỦI RO (R:R)</div>
                    <div class="metric-value" style="color: #94A3B8; font-size: 0.88rem; line-height: 1.35; font-weight: 700;">Không áp dụng</div>
                    <div class="metric-sub">Ưu tiên quản trị rủi ro & giữ tiền mặt</div>
                    </div>""",
                    unsafe_allow_html=True,
                )
        else:
            m1_border = "#F59E0B" if plan.get("is_pullback_lps") else "#3B82F6"
            m1_color = "#FBBF24" if plan.get("is_pullback_lps") else "#60A5FA"
            m1_sub = "Chờ nhịp test cạn cung quanh MA20/SOS" if plan.get("is_pullback_lps") else "Quanh trục MA20 / Nền hỗ trợ"
            with m1:
                st.markdown(
                    f"""<div class="metric-card" style="border-left: 4px solid {m1_border};">
                    <div class="metric-title">1. VÙNG MUA AN TOÀN</div>
                    <div class="metric-value" style="color: {m1_color};">{plan['buy_zone']}</div>
                    <div class="metric-sub">{m1_sub}</div>
                    </div>""",
                    unsafe_allow_html=True,
                )
            with m2:
                st.markdown(
                    f"""<div class="metric-card" style="border-left: 4px solid #EF4444;">
                    <div class="metric-title">2. CẮT LỖ KỶ LUẬT (SL)</div>
                    <div class="metric-value" style="color: #F87171;">{plan['stop_loss_str']}</div>
                    <div class="metric-sub">Thủng đáy kiểm định / MA20</div>
                    </div>""",
                    unsafe_allow_html=True,
                )
            with m3:
                st.markdown(
                    f"""<div class="metric-card" style="border-left: 4px solid #10B981;">
                    <div class="metric-title">3. MỤC TIÊU (TP1 / TP2)</div>
                    <div class="metric-value" style="color: #34D399; font-size: 1.15rem;">
                    {plan['tp1_price']:,.2f} <span style="font-size: 0.85rem; color:#94A3B8;">/</span> {plan['tp2_price']:,.2f}
                    </div>
                    <div class="metric-sub">TP1 (+{plan['tp1_pct']:.0f}%) | TP2 (+{plan['tp2_pct']:.0f}%)</div>
                    </div>""",
                    unsafe_allow_html=True,
                )
            with m4:
                st.markdown(
                    f"""<div class="metric-card" style="border-left: 4px solid #F59E0B;">
                    <div class="metric-title">4. TỶ LỆ LỢI NHUẬN : RỦI RO (R:R)</div>
                    <div class="metric-value" style="color: #FBBF24; font-size: 0.90rem; line-height: 1.35; font-weight: 700;">{plan['rr_ratio_str']}</div>
                    <div class="metric-sub">Bình quân TP1 & TP2 đạt chuẩn</div>
                    </div>""",
                    unsafe_allow_html=True,
                )

        st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

        # =====================================================================
        # 4 TABS CHI TIẾT ĐA TÁC NHÂN
        # =====================================================================
        mas_tab1, mas_tab2, mas_tab3, mas_tab4 = st.tabs([
            "🏛️ Kế Hoạch Tác Chiến (Executive)",
            "📈 Góc Nhìn Thuận (Wyckoff)",
            "⚠️ Phản Biện Rủi Ro (Critic)",
            "📋 Fact Sheet Định Lượng (Agent 1)",
        ])

        with mas_tab1:
            st.markdown(f"#### 🏛️ Báo Cáo Chiến Lược Tổng Hợp Cho Mã `{symbol}`")
            st.markdown(executive["markdown_report"])

        with mas_tab2:
            st.markdown("#### 📈 Phân Tích Cung Cầu Thuận (Wyckoff Strategist)")
            st.caption("Bóc tách dấu ấn dòng tiền Smart Money, phiên bùng nổ Vol và nhịp rũ bỏ cạn cung.")
            st.markdown(strategist.get("bullish_analysis", "Chưa có dữ liệu phân tích thuận."))

        with mas_tab3:
            st.markdown("#### ⚠️ Phản Biện Rủi Ro & Kịch Bản Thất Bại (Devil's Advocate)")
            st.caption("Truy tìm các điểm rủi ro tiềm ẩn, áp lực cung kẹp hàng đỉnh cũ và chỉ định mốc vi phạm kịch bản.")
            st.markdown(strategist.get("risk_critique", "Chưa có dữ liệu phản biện rủi ro."))

        with mas_tab4:
            st.markdown("#### 📋 Fact Sheet Định Lượng 100% Thuần Số Học (Agent 1 Output)")
            st.caption("Dữ liệu vi mô trích xuất tự động không chứa nhận định cảm tính.")
            st.json(fact_sheet)

        # =====================================================================
        # 2 NÚT TẢI FILE BÁO CÁO (MARKDOWN & WORD DOCX) & GỬI EMAIL
        # =====================================================================
        st.markdown("---")
        st.markdown("##### 📥 Xuất Bản Báo Cáo Ra Tập Tin & Gửi Tự Động:")
        d_c1, d_c2, d_c3 = st.columns([1.4, 1.4, 1.4])

        docx_fname = f"Bao_Cao_Wyckoff_{symbol}_{timeframe_choice.split()[2]}.docx"

        with d_c1:
            st.download_button(
                label="📄 Tải Báo Cáo Markdown (.md)",
                data=executive["markdown_report"],
                file_name=f"Bao_Cao_Wyckoff_{symbol}_{timeframe_choice.split()[2]}.md",
                mime="text/markdown",
                use_container_width=True,
            )

        with d_c2:
            st.download_button(
                label="📘 Tải Báo Cáo Word (.docx)",
                data=executive["docx_bytes"],
                file_name=docx_fname,
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )

        with d_c3:
            if st.button(
                "📧 Gửi Báo Cáo Word qua Email",
                key=f"{key_prefix}_btn_send_email_{symbol}",
                use_container_width=True,
            ):
                from src.notifier import AlertNotifier
                notifier = AlertNotifier()
                ok_mail = notifier.send_email_report(
                    subject=f"[VSA-WYCKOFF] Báo cáo Phân Tích {symbol} - {plan.get('recommendation', '')}",
                    html_body=(
                        f"<h3>Báo cáo Định lượng VSA-Wyckoff: {symbol}</h3>"
                        f"<p><b>Khuyến nghị:</b> {plan.get('recommendation', 'N/A')}</p>"
                        f"<p>File báo cáo Word chi tiết <b>{docx_fname}</b> được đính kèm.</p>"
                    ),
                    attachment_bytes=executive["docx_bytes"],
                    attachment_filename=docx_fname,
                )
                if ok_mail:
                    st.success("✅ Đã gửi báo cáo Word qua Email thành công!")
                else:
                    st.warning("⚠️ Không thể gửi Email (kiểm tra cấu hình SENDER_EMAIL/SENDER_PASSWORD/RECEIVER_EMAIL trong .env).")
