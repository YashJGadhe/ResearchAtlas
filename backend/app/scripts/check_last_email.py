# app/scripts/check_last_email.py
import asyncio
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings


async def main():
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    # Last notification with a publication_new type
    n = await db.notifications.find_one(
        {"type": "publication_new"},
        sort=[("created_at", -1)],
    )
    if not n:
        print("❌ No publication_new notifications found")
        return

    print("Last publication_new notification:")
    print("  created_at:      ", n.get("created_at"))
    print("  user_id:         ", n.get("user_id"))
    print("  email_sent:      ", n.get("email_sent"))
    print("  email_sent_at:   ", n.get("email_sent_at"))
    print("  title:           ", n.get("title"))
    print()

    # Look up the user
    u = await db.users.find_one({"_id": ObjectId(n["user_id"])})
    if u:
        print("Recipient user:")
        print("  name:   ", u.get("name"))
        print("  email:  ", u.get("email"))
        print("  role:   ", u.get("role"))
    else:
        print("❌ User not found for this notification")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())