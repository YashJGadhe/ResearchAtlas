"""
Find the paper in Apeksha's ORCID papers that has an odd year value.
"""

import asyncio

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings


async def main():
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    # Find Apeksha
    f = await db.faculty.find_one(
        {"name": {"$regex": "apeksha", "$options": "i"}, "deleted_at": None},
        {"_id": 1, "name": 1},
    )
    if not f:
        print("❌ Apeksha not found")
        return

    fid = str(f["_id"])
    print(f"Faculty: {f['name']} ({fid})\n")

    # All ORCID papers, with their year value and type
    print(f"{'Year value':<20} {'Type':<10} {'Title'}")
    print("-" * 90)

    cursor = db.publications.find(
        {"faculty_id": fid, "sources": "orcid"},
        {"title": 1, "year": 1, "doi": 1},
    )
    async for p in cursor:
        y = p.get("year")
        t = type(y).__name__
        title = (p.get("title") or "")[:60]
        # Highlight weird ones
        marker = ""
        try:
            if y is None or int(y) <= 1900:
                marker = "  ⚠"
        except (ValueError, TypeError):
            marker = "  ⚠ INT FAIL"
        print(f"{repr(y):<20} {t:<10} {title}{marker}")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())