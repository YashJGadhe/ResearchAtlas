"""
Inspect the authors array on a paper for duplicate names.
"""

import asyncio
import sys

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings


async def main():
    query = sys.argv[1] if len(sys.argv) > 1 else "AI Integration in Agriculture"

    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    p = await db.publications.find_one(
        {"title": {"$regex": query, "$options": "i"}},
        {"title": 1, "authors": 1, "contributors": 1, "per_source": 1},
    )

    if not p:
        print(f"No paper found matching: {query}")
        return

    print(f"Title: {p.get('title')}\n")
    print("authors[]:")
    for i, a in enumerate(p.get("authors") or [], 1):
        print(f"  {i:2d}. {a!r}")

    print(f"\ncontributors[]:")
    for i, c in enumerate(p.get("contributors") or [], 1):
        print(f"  {i:2d}. {c!r}")

    # Show per-source author list if it exists
    per_source = p.get("per_source") or {}
    if per_source:
        print("\nper_source (raw author lists from each source):")
        import json
        for src, data in per_source.items():
            authors = (data or {}).get("authors") or []
            if authors:
                print(f"  [{src}]")
                for a in authors:
                    print(f"      {a!r}")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())