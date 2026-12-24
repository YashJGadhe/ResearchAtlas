"""
Manual scan trigger for testing.

Usage:
    # one faculty, daily sources
    python -m app.scripts.test_scan <faculty_id> daily

    # all faculty, daily sources
    python -m app.scripts.test_scan ALL daily

    # all faculty, weekly sources
    python -m app.scripts.test_scan ALL weekly
"""

import asyncio
import sys

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings


async def main():
    if len(sys.argv) < 3:
        print("Usage: python -m app.scripts.test_scan <faculty_id|ALL> <daily|weekly>")
        sys.exit(1)

    target = sys.argv[1]
    kind = sys.argv[2].lower()

    # Mongo
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]
    import app.core.database as db_module
    db_module._client = client
    db_module._db = db

    from app.services import scan_service, quota_service

    print(f"📋 Quota snapshot before:")
    for u in await quota_service.all_usage():
        print(f"   {u['source']:16s} {u['used']:>4}/{u['cap']:<4}  blocked={u['blocked']}")

    if kind == "daily":
        sources = scan_service.DAILY_SOURCES
    elif kind == "weekly":
        sources = scan_service.WEEKLY_SOURCES
    else:
        print("kind must be 'daily' or 'weekly'")
        sys.exit(1)

    print(f"\n🔍 Scanning {target} ({kind}) — sources: {sources}\n")

    if target.upper() == "ALL":
        result = await scan_service.scan_all(sources)
    else:
        result = await scan_service.scan_faculty(target, sources)

    import json
    print(json.dumps(result, indent=2, default=str))

    print(f"\n📋 Quota snapshot after:")
    for u in await quota_service.all_usage():
        print(f"   {u['source']:16s} {u['used']:>4}/{u['cap']:<4}  blocked={u['blocked']}")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())