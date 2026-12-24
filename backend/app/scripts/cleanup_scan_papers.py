"""
Delete papers flagged as scan_detected so we can re-test the
notification path.

Usage:
    python -m app.scripts.cleanup_scan_papers <faculty_id>
"""

import asyncio
import sys

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings


async def main():
    if len(sys.argv) < 2:
        print("Usage: python -m app.scripts.cleanup_scan_papers <faculty_id>")
        sys.exit(1)

    faculty_id = sys.argv[1]

    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    r = await db.publications.delete_many({
        "faculty_id": faculty_id,
        "scan_detected": True,
    })
    print(f"✅ Deleted {r.deleted_count} scan-detected papers for {faculty_id}")

    # Also clear the quota counter so the test starts fresh
    q = await db["_internal_quota"].delete_many({})
    print(f"✅ Reset {q.deleted_count} quota counters")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())