"""
Test the collaboration classification against real enriched papers.
"""

import asyncio
import json

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings
from app.services.collaboration_service import classify_collaboration


async def main():
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    # Find enriched papers
    cursor = db.publications.find(
        {"authors_with_affiliations": {"$ne": []}}
    ).limit(5)

    papers = await cursor.to_list(None)
    print(f"Found {len(papers)} enriched papers\n")

    for p in papers:
        print("=" * 70)
        print(f"Paper: {p.get('title', '(no title)')[:70]}")
        print(f"DOI:   {p.get('doi')}")

        collab = classify_collaboration(
            authors_with_affiliations=p.get("authors_with_affiliations") or [],
        )

        print(f"\nCategory:  {collab['category']}")
        print(f"Joint:     {collab['is_any_joint']}")
        print(f"Internal:  {collab['is_internal_joint']}")
        print(f"External:  {collab['is_external_joint']}")

        print(f"\nGHRCE authors ({len(collab['ghrce_authors'])}):")
        for n in collab["ghrce_authors"]:
            print(f"   • {n}")

        print(f"\nNon-GHRCE authors ({len(collab['non_ghrce_authors'])}):")
        for n in collab["non_ghrce_authors"]:
            print(f"   • {n}")

        if collab["external_institutions"]:
            print(f"\nExternal institutions:")
            for inst in collab["external_institutions"]:
                print(f"   • {inst}")

        print()

    client.close()


if __name__ == "__main__":
    asyncio.run(main())