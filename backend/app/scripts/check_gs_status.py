"""
Diagnose the Google Scholar fetcher — is it returning real data?
"""

import asyncio
import sys

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings
from app.services.fetchers import google_scholar as gs


async def main():
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    # Pick a faculty with a GS id
    faculty = await db.faculty.find_one(
        {"deleted_at": None, "identifiers.google_scholar_id": {"$ne": None}},
        {"name": 1, "identifiers.google_scholar_id": 1},
    )

    if not faculty:
        print("❌ No faculty with a Google Scholar ID found")
        return

    name = faculty.get("name")
    gs_id = faculty["identifiers"]["google_scholar_id"]

    print(f"Faculty: {name}")
    print(f"GS ID:   {gs_id}")
    print(f"API key set: {bool(settings.SERPAPI_KEY)}")
    print(f"API key length: {len(settings.SERPAPI_KEY) if settings.SERPAPI_KEY else 0}")
    print()

    print("Calling google_scholar.fetch_metrics(...)")
    result = await gs.fetch_metrics(gs_id)

    import json
    print(json.dumps(result, indent=2, default=str))

    client.close()


if __name__ == "__main__":
    asyncio.run(main())