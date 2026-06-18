"""Optional email notification when a district's days off change."""
from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from . import config

log = logging.getLogger(__name__)


def notify_change(
    district_name: str, added: list[str], removed: list[str]
) -> None:
    """Send an email if SMTP + recipient are configured; otherwise no-op."""
    if not (config.SMTP_HOST and config.NOTIFY_EMAIL):
        return

    lines = [f"The no-school calendar for {district_name} changed.\n"]
    if added:
        lines.append("Added days off:")
        lines += [f"  + {d}" for d in added]
    if removed:
        lines.append("\nRemoved days off:")
        lines += [f"  - {d}" for d in removed]
    body = "\n".join(lines)

    msg = EmailMessage()
    msg["Subject"] = f"[School Calendar] {district_name} days off changed"
    msg["From"] = config.SMTP_FROM
    msg["To"] = config.NOTIFY_EMAIL
    msg.set_content(body)

    try:
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT) as server:
            server.starttls()
            if config.SMTP_USER:
                server.login(config.SMTP_USER, config.SMTP_PASSWORD)
            server.send_message(msg)
        log.info("Sent change notification for %s", district_name)
    except Exception as exc:  # pragma: no cover - network dependent
        log.warning("Failed to send notification email: %s", exc)
