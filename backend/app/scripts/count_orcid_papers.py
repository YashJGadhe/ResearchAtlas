"""
Count ORCID-tagged papers per faculty.
Sanity check before running the analytics export.
"""

import asyncio

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings


async def main():
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    faculties = await db.faculty.find(
        {"deleted_at": None}, {"name": 1}
    ).sort("name", 1).to_list(None)

    print(f"{'Faculty':<40} {'ORCID papers':>14}")
    print("-" * 56)

    total = 0
    for f in faculties:
        fid = str(f["_id"])
        count = await db.publications.count_documents(
            {"faculty_id": fid, "sources": "orcid"}
        )
        total += count
        print(f"{f.get('name', '?'):<40} {count:>14}")

    print("-" * 56)
    print(f"{'TOTAL':<40} {total:>14}")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())