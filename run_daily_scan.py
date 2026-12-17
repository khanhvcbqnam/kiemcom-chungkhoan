"""
Script run_daily_scan.py:
Quy trình quét tín hiệu định lượng VSA-Wyckoff hàng ngày & gửi thông báo tự động đa kênh:
1. Nạp dữ liệu VN-Index và các mã trong Watchlist (bao gồm PVD, CTS, TCH nếu có).
2. Chạy phân tích VSA + Khuyến nghị + Kịch bản Hành động Phiên Kế Tiếp (Next-Session Triggers).
3. Tự động gửi kịch bản qua Telegram (`AlertNotifier.send_telegram_alert`).
4. Xuất báo cáo Word (`Bao_Cao_Wyckoff_*.docx`) và tự động gửi qua Email (`AlertNotifier.send_email_report`).
"""

import argparse
from datetime import datetime
import logging
from pathlib import Path
from typing import List, Optional

from config import DATA_DIR, DEFAULT_BENCHMARK
from src.agents.agent_executive_reporter import ExecutiveReporter
from src.agents.agent_quant_diagnostician import QuantDiagnostician
from src.agents.agent_wyckoff_strategist import WyckoffStrategist
from src.data_loader import load_stock_data
from src.notifier import AlertNotifier
from src.relative_strength import load_benchmark_data
from src.signal_generator import (
    generate_next_session_triggers,
    generate_stock_recommendation,
)
from src.vsa_engine import analyze_vsa
from src.watchlist_manager import get_watchlist

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("run_daily_scan")

REPORTS_DIR = Path("reports")


def run_daily_scan(
    symbols: Optional[List[str]] = None,
    export_docx: bool = True,
    send_telegram: bool = True,
    send_email: bool = True,
) -> None:
    """
    Thực thi quy trình quét tín hiệu hàng ngày cho VN-Index và Watchlist,
    tự động gửi thông báo Telegram & Email kèm báo cáo Word.
    """
    notifier = AlertNotifier()
    diagnostician = QuantDiagnostician()
    strategist = WyckoffStrategist()
    reporter = ExecutiveReporter()

    if symbols is None:
        wl = get_watchlist()
        default_watch = ["PVD", "CTS", "TCH"]
        merged = [DEFAULT_BENCHMARK] + list(wl)
        for s in default_watch:
            if s not in merged:
                merged.append(s)
        target_symbols = merged
    else:
        target_symbols = symbols

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    today_str = datetime.now().strftime("%Y-%m-%d")

    logger.info("Bắt đầu quét tín hiệu hàng ngày cho %d mã: %s", len(target_symbols), target_symbols)

    for sym in target_symbols:
        try:
            is_index = sym.upper() in ("VNINDEX", "VN-INDEX", "^VNINDEX", "VN30", "HNXINDEX")
            if is_index:
                df = load_benchmark_data(data_dir=DATA_DIR, benchmark_symbol=sym)
            else:
                df = load_stock_data(sym, data_dir=DATA_DIR)

            if df is None or len(df) < 5:
                logger.warning("Không đủ dữ liệu cho mã %s, bỏ qua.", sym)
                continue

            df_vsa = analyze_vsa(df)
            close_now = float(df_vsa["close"].iloc[-1])
            prev_close = float(df_vsa["close"].iloc[-2]) if len(df_vsa) >= 2 else close_now
            pct_change = ((close_now - prev_close) / max(prev_close, 1e-4)) * 100.0

            rec = generate_stock_recommendation(df_vsa, sym)
            triggers = generate_next_session_triggers(
                df_vsa,
                symbol=sym,
                current_rec=rec.get("action", "THEO DÕI"),
                risk_metrics=rec,
            )

            # 1. Gửi kịch bản phiên kế tiếp qua Telegram
            if send_telegram and triggers:
                tg_msg = notifier.format_next_session_triggers(
                    symbol=sym,
                    triggers_dict=triggers,
                    price_now=close_now,
                    pct_change=pct_change,
                )
                ok_tg = notifier.send_telegram_alert(tg_msg)
                logger.info("Telegram [%s]: %s", sym, "OK" if ok_tg else "SKIPPED/FAILED")

            # 2. Xuất báo cáo Word & gửi qua Email (áp dụng cho cổ phiếu trong Watchlist)
            if export_docx and not is_index:
                fact_sheet = diagnostician.extract_fact_sheet(df_vsa, symbol=sym, lookback_bars=20)
                strat_out = strategist.run({"fact_sheet": fact_sheet})
                exec_out = reporter.run({
                    "fact_sheet": fact_sheet,
                    "strategist_output": strat_out,
                })

                docx_bytes = exec_out.get("docx_bytes")
                plan = exec_out.get("plan", {})
                if docx_bytes:
                    docx_filename = f"Bao_Cao_Wyckoff_{sym}_{today_str}.docx"
                    docx_path = REPORTS_DIR / docx_filename
                    docx_path.write_bytes(docx_bytes)
                    logger.info("Đã xuất báo cáo Word: %s", docx_path)

                    if send_email:
                        subject = f"[VSA-WYCKOFF] Báo cáo Phân Tích {sym} ({today_str}) - {plan.get('recommendation', '')}"
                        html_body = (
                            f"<h3>Báo cáo Định lượng VSA-Wyckoff: {sym}</h3>"
                            f"<p><b>Khuyến nghị:</b> {plan.get('recommendation', 'N/A')}</p>"
                            f"<p><b>Giá hiện tại:</b> {close_now:,.2f} ({pct_change:+.2f}%)</p>"
                            f"<p><b>Entry:</b> {plan.get('entry_price', close_now):,.2f} | "
                            f"<b>SL:</b> {plan.get('stop_loss_str', 'N/A')} | "
                            f"<b>TP1:</b> {plan.get('tp1_str', 'N/A')}</p>"
                            f"<p>Chi tiết đầy đủ được đính kèm trong file <b>{docx_filename}</b>.</p>"
                        )
                        ok_mail = notifier.send_email_report(
                            subject=subject,
                            html_body=html_body,
                            attachment_path=docx_path,
                        )
                        logger.info("Email [%s]: %s", sym, "OK" if ok_mail else "SKIPPED/FAILED")

        except Exception as exc:
            logger.warning("Lỗi khi xử lý mã %s (tiếp tục luồng chính): %s", sym, exc)


def run_autopilot_mode(
    as_of_date: Optional[str] = None,
    send_telegram: bool = True,
    send_email: bool = True,
) -> None:
    """
    Chạy chế độ Auto-Pilot khép kín cuối ngày (--autopilot) cho Windows Task Scheduler sau 15h15:
    - Lọc Phễu 3 Tầng chọn Top 5 -> Batch Multi-Agent -> Xuất Ke_Hoach_Hanh_Dong_{YYYY-MM-DD}.md.
    - Gửi tóm tắt Phần A (Thị trường) & Phần B (Danh mục đang cầm) qua Telegram & Email.
    """
    from src.daily_autopilot import run_daily_autopilot, _determine_max_nav_exposure

    notifier = AlertNotifier()
    ap_res = run_daily_autopilot(
        data_dir=DATA_DIR,
        benchmark_symbol=DEFAULT_BENCHMARK,
        as_of_date=as_of_date,
        top_n=10,
    )
    date_tag = ap_res["date_tag"]
    regime = ap_res.get("regime_info", {})
    p_rows = ap_res.get("portfolio_rows", [])
    plan_path = Path(ap_res["action_plan_path"])

    # Tóm tắt Phần A & Phần B để gửi Telegram & Email
    vni_c = float(regime.get("vni_close", 0.0) or 0.0)
    vni_chg = float(regime.get("vni_change_pct", 0.0) or 0.0)
    dist_cnt = int(regime.get("dist_days_count", regime.get("dist_days", 0)) or 0)
    max_nav = _determine_max_nav_exposure(regime)

    part_b_lines = []
    for pr in p_rows:
        part_b_lines.append(
            f"• *{pr['symbol']}* ({pr['pnl_pct']:+.2f}% | SL {pr['stop_loss']:,.2f}): {pr['action_cmd']}"
        )
    part_b_text = "\n".join(part_b_lines) if part_b_lines else "• Chưa có vị thế OPEN trong sổ giao dịch."

    tg_summary = (
        f"🤖 *[AUTO-PILOT KẾ HOẠCH NGÀY MAI - {date_tag}]*\n"
        f"──────────────────────\n"
        f"*PHẦN A — THỊ TRƯỜNG CHUNG (VNINDEX)*\n"
        f"• Trạng thái: {regime.get('label', 'N/A')}\n"
        f"• VN-Index: {vni_c:,.2f} ({vni_chg:+.2f}%) | Ngày PP: {dist_cnt}\n"
        f"• Tỷ trọng tối đa: *{max_nav}*\n\n"
        f"*PHẦN B — DANH MỤC ĐANG CẦM*\n"
        f"{part_b_text}\n"
        f"──────────────────────\n"
        f"📄 Tờ trình chi tiết: `{plan_path.name}`"
    )

    if send_telegram:
        ok_tg = notifier.send_telegram_alert(tg_summary)
        logger.info("Auto-Pilot Telegram Summary: %s", "OK" if ok_tg else "SKIPPED/FAILED")

    if send_email:
        html_body = (
            f"<h2>🤖 Tờ Trình Kế Hoạch Hành Động Ngày Mai ({date_tag})</h2>"
            f"<h3>Phần A: Bối cảnh VN-Index</h3>"
            f"<p><b>Trạng thái:</b> {regime.get('label', 'N/A')} | <b>VN-Index:</b> {vni_c:,.2f} ({vni_chg:+.2f}%) | "
            f"<b>Ngày phân phối:</b> {dist_cnt}</p>"
            f"<p><b>Tỷ trọng cổ phiếu tối đa:</b> {max_nav}</p>"
            f"<h3>Phần B: Danh mục đang cầm</h3>"
            f"<pre>{chr(10).join([l.replace('*', '') for l in part_b_lines]) or 'Không có vị thế mở.'}</pre>"
            f"<p>File đính kèm đầy đủ (bao gồm Phần C Top 5 cơ hội): <b>{plan_path.name}</b>.</p>"
        )
        ok_mail = notifier.send_email_report(
            subject=f"[AUTO-PILOT] Kế Hoạch Hành Động Ngày Mai ({date_tag})",
            html_body=html_body,
            attachment_path=plan_path,
        )
        logger.info("Auto-Pilot Email Summary: %s", "OK" if ok_mail else "SKIPPED/FAILED")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chạy quét VSA-Wyckoff hàng ngày và gửi thông báo.")
    parser.add_argument("--symbols", nargs="*", default=None, help="Danh sách mã cần quét (mặc định: VNINDEX + Watchlist).")
    parser.add_argument("--autopilot", action="store_true", help="Chạy chế độ Daily End-of-Day Auto-Pilot khép kín.")
    parser.add_argument("--as-of-date", default=None, help="Ngày khai thác dữ liệu (YYYY-MM-DD) cho chế độ Replay/Auto-Pilot.")
    parser.add_argument("--no-docx", action="store_true", help="Không xuất báo cáo Word.")
    parser.add_argument("--no-telegram", action="store_true", help="Tắt gửi Telegram.")
    parser.add_argument("--no-email", action="store_true", help="Tắt gửi Email.")
    args = parser.parse_args()

    if args.autopilot:
        run_autopilot_mode(
            as_of_date=args.as_of_date,
            send_telegram=not args.no_telegram,
            send_email=not args.no_email,
        )
    else:
        run_daily_scan(
            symbols=args.symbols,
            export_docx=not args.no_docx,
            send_telegram=not args.no_telegram,
            send_email=not args.no_email,
        )
