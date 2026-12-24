"""
Test bulk enrichment of all papers for one faculty member.

Properly initializes MongoDB before running.
"""

import asyncio
import sys

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings
from app.services.affiliation_service import enrich_faculty_papers


FACULTY_ID = "6aac16cc713de27a15309f26"   # Dr. Shruti Thakur


async def main():
    # ---- Initialize MongoDB connection manually ----
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    # Monkey-patch the database module so its internal _db points to us
    import app.core.database as db_module
    db_module._client = client
    db_module._db = db

    # Ping to verify
    await client.admin.command("ping")
    print(f"✅ Connected to MongoDB: {settings.MONGO_DB_NAME}\n")

    # ---- Run bulk enrichment ----
    result = await enrich_faculty_papers(FACULTY_ID)

    print(f"\n{'=' * 70}")
    print(f"BULK ENRICHMENT RESULT")
    print(f"{'=' * 70}")
    for k, v in result.items():
        print(f"  {k}: {v}")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())