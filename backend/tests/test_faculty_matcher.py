"""
Test faculty matching by ORCID.
"""

import asyncio
import json

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings
from app.services.affiliation_merger import merge_author_data
from app.services.faculty_matcher import build_orcid_index, match_authors
from app.services.fetchers import crossref, openalex


DOI = "10.54105/ijpmh.D1071.05040525"


async def main():
    # 1. Fetch merged authors
    cr, oa = await asyncio.gather(
        crossref.fetch_affiliations(DOI),
        openalex.fetch_affiliations(DOI),
    )
    merged = merge_author_data(crossref_result=cr, openalex_result=oa)

    # 2. Load faculty list from MongoDB
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]
    faculty_list = await db.faculty.find({"deleted_at": None}).to_list(None)
    client.close()

    # 3. Build ORCID index
    index = build_orcid_index(faculty_list)
    print(f"\nFaculty with ORCID in index:")
    for orcid, info in index.items():
        print(f"  {orcid}  →  {info['name']}")

    # 4. Match
    matched = match_authors(merged, index)

    print(f"\n{'=' * 70}")
    print(f"MATCHED AUTHORS ({len(matched)})")
    print(f"{'=' * 70}")

    for a in matched:
        marker = "🏫 INTERNAL" if a["is_internal"] else "🌐 EXTERNAL"
        print(f"\n{marker}")
        print(f"  Name:  {a['name']}")
        print(f"  ORCID: {a.get('orcid') or '(none)'}")
        if a["is_internal"]:
            print(f"  Faculty: {a['matched_faculty_name']}  ({a['matched_faculty_id']})")


if __name__ == "__main__":
    asyncio.run(main())