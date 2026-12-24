"""
Email service — async SMTP via aiosmtplib.

Sends emails only when EMAIL_ENABLED=true. Otherwise logs and returns
success=True (so notification creation still works during dev).
"""

from email.message import EmailMessage

import aiosmtplib

from app.core.config import settings
from app.services import email_templates
from app.utils.logger import get_logger

logger = get_logger(__name__)


async def send_email(
    to: str,
    subject: str,
    html: str,
    text: str | None = None,
) -> bool:
    """
    Send one email. Returns True on success (or if emails are disabled),
    False on real transport failure.
    """
    if not settings.EMAIL_ENABLED:
        logger.info(f"[Email] DISABLED — would send to {to}: {subject}")
        return True

    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        logger.warning("[Email] SMTP credentials missing — skipping send")
        return False

    msg = EmailMessage()
    msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL or settings.SMTP_USER}>"
    msg["To"] = to
    msg["Subject"] = subject

    if text:
        msg.set_content(text)
        msg.add_alternative(html, subtype="html")
    else:
        msg.set_content(html, subtype="html")

    try:
        await aiosmtplib.send(
            msg,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER,
            password=settings.SMTP_PASSWORD,
            start_tls=settings.SMTP_TLS,
            timeout=20,
        )
        logger.info(f"[Email] Sent to {to}: {subject}")
        return True
    except Exception as e:
        logger.exception(f"[Email] Failed to send to {to}: {e}")
        return False


async def send_template(
    to: str,
    template_key: str,
    context: dict,
) -> bool:
    """Render a template + send it."""
    subject, html, text = email_templates.render(template_key, context)
    return await send_email(to=to, subject=subject, html=html, text=text)