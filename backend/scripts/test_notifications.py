"""
CLI test for the notification system.

Run from backend/:
    python -m app.scripts.test_notifications <recipient-email>
"""

import asyncio
import sys

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings
from app.services import notification_service


async def main():
    if len(sys.argv) < 2:
        print("Usage: python -m app.scripts.test_notifications <email>")
        sys.exit(1)

    recipient_email = sys.argv[1].strip().lower()

    # Connect
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    # Monkey-patch app.core.database
    import app.core.database as db_module
    db_module._client = client
    db_module._db = db

    # Find user
    user = await db.users.find_one({"email": recipient_email})
    if not user:
        print(f"❌ No user with email {recipient_email}")
        sys.exit(1)

    user_id = str(user["_id"])
    print(f"✅ Found user: {user.get('name')} ({user_id})")
    print(f"   EMAIL_ENABLED = {settings.EMAIL_ENABLED}")

    # Create an in-app notification + email
    notif = await notification_service.create_notification(
        user_id=user_id,
        type="publication_new",
        title="Test: New publication detected",
        body="This is a test notification from the CLI.",
        priority="success",
        link="/papers",
        meta={"test": True},
        send_email=True,
        email_context={
            "recipient_name": user.get("name", "there"),
            "paper_title": "Enhancing Virtual Assistance for Mental Health Support",
            "paper_meta": "Journal of Progress in Medical Health · 2025 · DOI 10.54105/ijpmh.D1071.05040525",
            "source_label": "Scopus",
            "paper_url": f"{settings.FRONTEND_URL}/papers",
        },
        dedup_key=None,   # no dedup — every run creates a fresh notification
    )

    if notif:
        print(f"✅ Notification created: {notif['_id']}")
        print(f"   email_sent = {notif.get('email_sent')}")
    else:
        print("⚠️  Deduped — a notification with this key already exists")

    # List
    listing = await notification_service.list_for_user(user_id, limit=5)
    print(f"\n📬 Inbox ({listing['unread_count']} unread, {listing['total']} total):")
    for n in listing["items"]:
        mark = "•" if not n["read"] else " "
        print(f"   {mark} [{n['type']}] {n['title']}")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())