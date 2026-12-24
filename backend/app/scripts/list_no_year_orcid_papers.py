"""
List ORCID papers missing a year, so you can decide what to do with them.
"""

import asyncio

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings


async def main():
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    cursor = db.publications.find(
        {
            "sources": "orcid",
            "$or": [{"year": None}, {"year": {"$lte": 1900}}],
        },
        {"title": 1, "doi": 1, "year": 1, "faculty_name": 1, "sources": 1},
    )

    print(f"{'Faculty':<28} {'Year':<6} {'Title'}")
    print("-" * 110)

    count = 0
    async for p in cursor:
        count += 1
        print(
            f"{p.get('faculty_name', '?'):<28} "
            f"{str(p.get('year')):<6} "
            f"{(p.get('title') or '')[:65]}"
        )

    print("-" * 110)
    print(f"Total: {count} papers with no valid year")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())