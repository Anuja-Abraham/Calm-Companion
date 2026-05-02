"""Optional SMTP notifications for auth events (register / login)."""

from __future__ import annotations

import logging
import smtplib
import ssl
from datetime import datetime, timezone
from email.message import EmailMessage

from calm_companion.core import config

logger = logging.getLogger(__name__)


def _smtp_ready() -> bool:
    return bool(
        config.EMAIL_NOTIFICATIONS_ENABLED
        and config.SMTP_HOST
        and config.SMTP_FROM
    )


def send_plain_email(*, to_addr: str, subject: str, body: str) -> None:
    """Send a single plain-text email. Raises on SMTP failure."""
    if not _smtp_ready():
        return
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = config.SMTP_FROM
    msg["To"] = to_addr
    msg.set_content(body)

    if config.SMTP_USE_SSL:
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(config.SMTP_HOST, config.SMTP_PORT, context=context) as server:
            if config.SMTP_USER:
                server.login(config.SMTP_USER, config.SMTP_PASSWORD)
            server.send_message(msg)
        return

    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT) as server:
        server.ehlo()
        if config.SMTP_USE_STARTTLS:
            context = ssl.create_default_context()
            server.starttls(context=context)
            server.ehlo()
        if config.SMTP_USER:
            server.login(config.SMTP_USER, config.SMTP_PASSWORD)
        server.send_message(msg)


def send_welcome_email(to_addr: str, display_name: str | None) -> None:
    name = (display_name or "").strip() or "there"
    subject = "Welcome to Calm Companion"
    body = (
        f"Hi {name},\n\n"
        "Welcome to Calm Companion — we're glad you're here.\n\n"
        "You can journal, reflect in chat, explore spiritual verses, and unwind with curated music "
        "in one calm space.\n\n"
        "If you did not create this account, you can ignore this message.\n\n"
        "— Calm Companion\n"
    )
    send_plain_email(to_addr=to_addr, subject=subject, body=body)


def send_login_notification(to_addr: str, display_name: str | None, *, client_ip: str | None = None) -> None:
    name = (display_name or "").strip() or "there"
    when = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    ip_line = f"\nSign-in IP: {client_ip}\n" if client_ip else ""
    subject = "Sign-in to Calm Companion"
    body = (
        f"Hi {name},\n\n"
        f"You just signed in to Calm Companion at {when}.{ip_line}\n"
        "If this was you, no action is needed.\n"
        "If you do not recognize this sign-in, change your password and review your account security.\n\n"
        "— Calm Companion\n"
    )
    send_plain_email(to_addr=to_addr, subject=subject, body=body)


def safe_send_welcome(to_addr: str, display_name: str | None) -> None:
    try:
        send_welcome_email(to_addr, display_name)
    except Exception:
        logger.exception("welcome_email_failed to=%s", to_addr)


def safe_send_login_notice(to_addr: str, display_name: str | None, *, client_ip: str | None = None) -> None:
    try:
        send_login_notification(to_addr, display_name, client_ip=client_ip)
    except Exception:
        logger.exception("login_email_failed to=%s", to_addr)
