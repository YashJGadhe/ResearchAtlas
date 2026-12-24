"""
Test the full affiliation enrichment pipeline end-to-end.
"""

import asyncio

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings
from app.services.affiliation_service import enrich_paper
from app.services.faculty_matcher import build_orcid_index


async def main():
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    # Load faculty list for the ORCID index
    faculty_list = await db.faculty.find({"deleted_at": None}).to_list(None)
    orcid_index = build_orcid_index(faculty_list)

    # Find the paper from earlier
    paper = await db.publications.find_one({
        "doi": "10.54105/ijpmh.D1071.05040525"
    })

    if not paper:
        print("Test paper not found in DB. Available papers:")
        async for p in db.publications.find({}).limit(3):
            print(f"  - {p.get('title')} | doi={p.get('doi')}")
        client.close()
        return

    print(f"Paper: {paper.get('title')}\n")

    # Enrich
    update = await enrich_paper(paper, orcid_index)

    print(f"Category: {update['category']}")
    print(f"Sources:  {update['affiliations_fetched_sources']}")
    print(f"Error:    {update.get('affiliation_error')}")
    print(f"\nAuthors ({len(update['authors_with_affiliations'])}):\n")

    for a in update["authors_with_affiliations"]:
        internal = "🏫" if a["is_internal"] else "🌐"
        ghrce = "✅" if a["affiliation_is_ghrce"] else "❌"
        print(f"{internal} {a['name']}")
        print(f"   ORCID: {a.get('orcid') or '(none)'}")
        print(f"   Internal: {a['is_internal']}  |  GHRCE: {ghrce}")
        for aff in a.get("affiliations") or []:
            print(f"   Affiliation: {aff.get('name')}")
        print()

    # Save to DB
    await db.publications.update_one(
        {"_id": paper["_id"]},
        {"$set": update},
    )
    print("✅ Saved to DB.")
    client.close()


if __name__ == "__main__":
    asyncio.run(main())