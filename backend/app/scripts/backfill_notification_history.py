"""
Backfill legacy notifications with recipient snapshot fields + email_status.

Run once after deploying the notification history feature.
Safe to run multiple times — only updates records missing the fields.
"""

import asyncio

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings


async def main():
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    # Find notifications missing snapshot fields
    query = {
        "$or": [
            {"recipient_email": {"$exists": False}},
            {"recipient_name": {"$exists": False}},
            {"email_status": {"$exists": False}},
        ],
    }

    total = await db.notifications.count_documents(query)
    print(f"Found {total} legacy notifications to backfill\n")

    if total == 0:
        print("Nothing to do.")
        client.close()
        return

    # Cache user lookups
    user_cache = {}
    updated = 0
    skipped = 0

    cursor = db.notifications.find(query)
    async for n in cursor:
        uid = n.get("user_id")
        if not uid:
            skipped += 1
            continue

        # Lookup user (cached)
        if uid not in user_cache:
            try:
                u = await db.users.find_one(
                    {"_id": ObjectId(uid)}, {"email": 1, "name": 1}
                )
                user_cache[uid] = u
            except Exception:
                user_cache[uid] = None

        u = user_cache.get(uid)
        if not u:
            skipped += 1
            continue

        # Infer email_status from existing flags
        if n.get("email_sent"):
            status = "sent"
        elif n.get("type") in {
            "publication_new",
            "registration_approved",
            "registration_rejected",
            "password_reset",
            "role_changed",
            "account_deactivated",
        }:
            # Eligible but no email_sent flag → unknown outcome
            status = "skipped"
        else:
            status = "skipped"

        update = {
            "recipient_email": u.get("email"),
            "recipient_name": u.get("name"),
            "email_status": status,
        }
        # Only set email_error if missing
        if "email_error" not in n:
            update["email_error"] = None

        await db.notifications.update_one(
            {"_id": n["_id"]},
            {"$set": update},
        )
        updated += 1

    print(f"✅ Updated: {updated}")
    print(f"⏭️  Skipped: {skipped}")
    client.close()


if __name__ == "__main__":
    asyncio.run(main())