"""
Clear notifications for one user, or all users.

Usage:
    python -m app.scripts.clear_notifications             # all users
    python -m app.scripts.clear_notifications <email>     # one user
"""

import asyncio
import sys

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings


async def main():
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    if len(sys.argv) >= 2:
        email = sys.argv[1].strip().lower()
        user = await db.users.find_one({"email": email}, {"_id": 1})
        if not user:
            print(f"❌ No user with email {email}")
            return
        uid = str(user["_id"])
        r = await db.notifications.delete_many({"user_id": uid})
        print(f"✅ Deleted {r.deleted_count} notifications for {email}")
    else:
        r = await db.notifications.delete_many({})
        print(f"✅ Deleted {r.deleted_count} notifications (all users)")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())