"""
Module src/notifier.py:
Hệ thống gửi thông báo tự động đa kênh qua Telegram và Email (SMTP Gmail)
cho các kịch bản hành động phiên kế tiếp (Next-Session Forward Triggers) và báo cáo Wyckoff DOCX/PDF.
Đảm bảo Graceful Fallback: thiếu cấu hình hoặc lỗi mạng chỉ ghi log cảnh báo,
tuyệt đối không làm gián đoạn luồng tính toán định lượng chính.
"""

from datetime import datetime
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import logging
import os
from pathlib import Path
import smtplib
from typing import Any, Dict, Optional, Union

import requests

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

logger = logging.getLogger(__name__)

# Cache chống spam (Debounce): lưu (SYMBOL, YYYY-MM-DD) đã gửi cảnh báo trong phiên
_INTRADAY_ALERT_SENT_CACHE: set = set()


class AlertNotifier:
    """
    Quản lý gửi thông báo đa kênh qua Telegram Bot API và Email SMTP.
    Cấu hình được nạp tự động từ biến môi trường (.env).
    """

    def __init__(
        self,
        telegram_bot_token: Optional[str] = None,
        telegram_chat_id: Optional[str] = None,
        smtp_server: Optional[str] = None,
        smtp_port: Optional[int] = None,
        sender_email: Optional[str] = None,
        sender_password: Optional[str] = None,
        receiver_email: Optional[str] = None,
    ) -> None:
        self.telegram_bot_token = (
            telegram_bot_token if telegram_bot_token is not None else os.environ.get("TELEGRAM_BOT_TOKEN", "")
        ).strip()
        self.telegram_chat_id = (
            telegram_chat_id if telegram_chat_id is not None else os.environ.get("TELEGRAM_CHAT_ID", "")
        ).strip()

        self.smtp_server = (
            smtp_server if smtp_server is not None else os.environ.get("SMTP_SERVER", "smtp.gmail.com")
        ).strip() or "smtp.gmail.com"
        port_raw = smtp_port if smtp_port is not None else os.environ.get("SMTP_PORT", "587")
        try:
            self.smtp_port = int(port_raw)
        except (TypeError, ValueError):
            self.smtp_port = 587

        self.sender_email = (
            sender_email if sender_email is not None else os.environ.get("SENDER_EMAIL", "")
        ).strip()
        self.sender_password = (
            sender_password if sender_password is not None else os.environ.get("SENDER_PASSWORD", "")
        ).strip()
        self.receiver_email = (
            receiver_email if receiver_email is not None else os.environ.get("RECEIVER_EMAIL", "")
        ).strip()

    @staticmethod
    def _extract_trigger_line(trigger_item: Any) -> str:
        """Chuẩn hóa nội dung kịch bản từ dict hoặc str sang text sạch cho Telegram."""
        if isinstance(trigger_item, dict):
            title = str(trigger_item.get("title", "")).strip()
            desc = str(trigger_item.get("desc", "")).strip()
            text = f"*{title}:*\n{desc}" if title else desc
        else:
            text = str(trigger_item or "").strip()

        return text.replace("$\\rightarrow$", "→").replace("**", "*")

    @staticmethod
    def format_next_session_triggers(
        symbol: str,
        triggers_dict: Dict[str, Any],
        price_now: float,
        pct_change: float,
        current_timestamp: Optional[str] = None,
    ) -> str:
        """
        Định dạng mẫu thông báo Telegram cho Kịch Bản Phiên Kế Tiếp.
        """
        ts_str = current_timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        bo_str = AlertNotifier._extract_trigger_line(triggers_dict.get("breakout_trigger", ""))
        pb_str = AlertNotifier._extract_trigger_line(triggers_dict.get("pullback_trigger", ""))
        cn_str = AlertNotifier._extract_trigger_line(triggers_dict.get("cancel_trigger", ""))

        return (
            f"🎯 *[VSA QUANT TRIGGER] - {symbol}*\n"
            f"💰 Giá hiện tại: {price_now:,.2f} ({pct_change:+.2f}%)\n"
            f"──────────────────────\n"
            f"{bo_str}\n\n"
            f"{pb_str}\n\n"
            f"{cn_str}\n"
            f"──────────────────────\n"
            f"⏰ Thời gian: {ts_str} | Kỷ luật phòng thủ hàng đầu"
        )

    def send_telegram_alert(
        self,
        message_text: str,
        parse_mode: str = "Markdown",
    ) -> bool:
        """
        Gửi tin nhắn định dạng Markdown/HTML qua Telegram Bot API.
        Trả về True nếu thành công, False (ghi log warning) nếu thiếu token hoặc lỗi mạng.
        """
        if not self.telegram_bot_token or not self.telegram_chat_id:
            logger.warning(
                "Bỏ qua gửi Telegram: Thiếu cấu hình TELEGRAM_BOT_TOKEN hoặc TELEGRAM_CHAT_ID trong .env."
            )
            return False

        url = f"https://api.telegram.org/bot{self.telegram_bot_token}/sendMessage"
        payload: Dict[str, Any] = {
            "chat_id": self.telegram_chat_id,
            "text": message_text,
        }
        if parse_mode:
            payload["parse_mode"] = parse_mode

        try:
            resp = requests.post(url, json=payload, timeout=15)
            if resp.status_code == 200:
                return True

            # Nếu lỗi parse Markdown, thử gửi lại dạng plain text để không mất thông báo
            if parse_mode and resp.status_code == 400:
                logger.warning(
                    "Telegram trả về lỗi 400 với parse_mode=%s (%s). Thử gửi lại dạng plain text.",
                    parse_mode,
                    resp.text[:200],
                )
                payload.pop("parse_mode", None)
                retry_resp = requests.post(url, json=payload, timeout=15)
                if retry_resp.status_code == 200:
                    return True

            logger.warning(
                "Gửi Telegram thất bại (HTTP %s): %s",
                resp.status_code,
                resp.text[:300],
            )
            return False
        except Exception as exc:
            logger.warning("Lỗi mạng/kết nối khi gửi Telegram: %s", exc)
            return False

    def send_email_report(
        self,
        subject: str,
        html_body: str,
        attachment_path: Optional[Union[str, Path]] = None,
        attachment_bytes: Optional[bytes] = None,
        attachment_filename: Optional[str] = None,
    ) -> bool:
        """
        Gửi email tổng kết kèm file báo cáo Word/PDF qua SMTP (mặc định Gmail 587 STARTTLS).
        Trả về True nếu thành công, False (ghi log warning) nếu thiếu cấu hình hoặc lỗi mạng.
        """
        if not self.sender_email or not self.sender_password or not self.receiver_email:
            logger.warning(
                "Bỏ qua gửi Email: Thiếu cấu hình SENDER_EMAIL, SENDER_PASSWORD hoặc RECEIVER_EMAIL trong .env."
            )
            return False

        try:
            msg = MIMEMultipart()
            msg["From"] = self.sender_email
            msg["To"] = self.receiver_email
            msg["Subject"] = subject
            msg.attach(MIMEText(html_body, "html", "utf-8"))

            if attachment_path is not None:
                att_path = Path(attachment_path)
                if att_path.exists() and att_path.is_file():
                    with open(att_path, "rb") as f:
                        part = MIMEBase("application", "octet-stream")
                        part.set_payload(f.read())
                    encoders.encode_base64(part)
                    part.add_header(
                        "Content-Disposition",
                        f'attachment; filename="{att_path.name}"',
                    )
                    msg.attach(part)
                else:
                    logger.warning("File đính kèm không tồn tại: %s", att_path)
            elif attachment_bytes is not None and attachment_filename:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(attachment_bytes)
                encoders.encode_base64(part)
                part.add_header(
                    "Content-Disposition",
                    f'attachment; filename="{attachment_filename}"',
                )
                msg.attach(part)

            with smtplib.SMTP(self.smtp_server, self.smtp_port, timeout=20) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(self.sender_email, self.sender_password)
                receivers = [r.strip() for r in self.receiver_email.split(",") if r.strip()]
                server.sendmail(self.sender_email, receivers, msg.as_string())

            return True
        except Exception as exc:
            logger.warning("Lỗi khi gửi Email báo cáo: %s", exc)
            return False

    def send_intraday_risk_alert(
        self,
        symbol: str,
        alert_text: Optional[str],
        session_date: Optional[str] = None,
    ) -> bool:
        """
        Gửi cảnh báo Bẫy Kéo Giá / Râu Trên Trong Phiên qua Telegram Bot.
        Có cơ chế chống spam (Debounce): chỉ gửi tối đa 1 lần cho mỗi mã trong cùng 1 phiên giao dịch.
        """
        if not alert_text:
            return False

        sym_key = str(symbol or "").strip().upper()
        date_key = str(session_date or datetime.now().strftime("%Y-%m-%d"))
        cache_key = (sym_key, date_key)

        if cache_key in _INTRADAY_ALERT_SENT_CACHE:
            logger.info("Bỏ qua cảnh báo trùng lặp trong phiên [%s - %s] (Debounce).", sym_key, date_key)
            return False

        clean_msg = str(alert_text).replace("**", "*")
        sent = self.send_telegram_alert(clean_msg, parse_mode="Markdown")
        if sent:
            _INTRADAY_ALERT_SENT_CACHE.add(cache_key)
        return sent


def format_next_session_triggers(
    symbol: str,
    triggers_dict: Dict[str, Any],
    price_now: float,
    pct_change: float,
    current_timestamp: Optional[str] = None,
) -> str:
    """Module-level wrapper cho AlertNotifier.format_next_session_triggers."""
    return AlertNotifier.format_next_session_triggers(
        symbol=symbol,
        triggers_dict=triggers_dict,
        price_now=price_now,
        pct_change=pct_change,
        current_timestamp=current_timestamp,
    )
