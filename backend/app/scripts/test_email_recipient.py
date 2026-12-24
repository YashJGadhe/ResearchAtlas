"""
Send a test email to any address — bypasses users/notifications.

Usage:
    python -m app.scripts.test_email_recipient sjssapra123@gmail.com
"""

import asyncio
import sys

from app.core.config import settings
from app.services import email_service


async def main():
    if len(sys.argv) < 2:
        print("Usage: python -m app.scripts.test_email_recipient <email>")
        sys.exit(1)

    recipient = sys.argv[1].strip().lower()

    print(f"SMTP host:      {settings.SMTP_HOST}")
    print(f"SMTP user:      {settings.SMTP_USER}")
    print(f"SMTP from:      {settings.SMTP_FROM_EMAIL}")
    print(f"EMAIL_ENABLED:  {settings.EMAIL_ENABLED}")
    print(f"Recipient:      {recipient}")
    print()

    # Use the existing publication_new template
    ok = await email_service.send_template(
        to=recipient,
        template_key="publication_new",
        context={
            "recipient_name": "Test Recipient",
            "paper_title": "Diagnostic Test — Email Delivery Check",
            "paper_meta": "This is a diagnostic email from Research Atlas",
            "source_label": "Test",
            "paper_url": f"{settings.FRONTEND_URL}/notifications",
        },
    )

    if ok:
        print(f"✅ Email accepted by {settings.SMTP_HOST} → delivered to {recipient}")
    else:
        print("❌ Email send FAILED — check the log above for the error")


if __name__ == "__main__":
    asyncio.run(main())