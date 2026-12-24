"""
Send a plain-text email with no links — diagnose if content triggers filters.
"""
import asyncio
import sys
import aiosmtplib
from email.message import EmailMessage
from app.core.config import settings


async def main():
    if len(sys.argv) < 2:
        print("Usage: python -m app.scripts.test_email_plain <email>")
        sys.exit(1)

    to = sys.argv[1].strip().lower()

    msg = EmailMessage()
    msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
    msg["To"] = to
    msg["Subject"] = "Research Atlas test message"
    msg["Reply-To"] = settings.SMTP_FROM_EMAIL
    msg.set_content(
        "This is a plain text test message from Research Atlas.\n"
        "No links, no HTML. Testing deliverability.\n\n"
        "— Research Atlas"
    )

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
        print(f"✅ Sent plain email to {to}")
    except Exception as e:
        print(f"❌ Failed: {e}")


if __name__ == "__main__":
    asyncio.run(main())