"""
Inspect a specific paper and see EXACTLY which source each piece of data
came from. Useful for "why is this paper here?" investigations.

Usage:
    python -m app.scripts.inspect_paper_sources "ChatGPT: Unraveling"
"""

import asyncio
import json
import sys

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings


async def main():
    if len(sys.argv) < 2:
        print("Usage: python -m app.scripts.inspect_paper_sources <title fragment>")
        sys.exit(1)

    needle = sys.argv[1]

    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    # Find the paper
    paper = await db.publications.find_one(
        {"title": {"$regex": needle, "$options": "i"}}
    )
    if not paper:
        print(f"❌ No paper found matching '{needle}'")
        return

    print("=" * 100)
    print("PAPER RECORD")
    print("=" * 100)
    print(json.dumps({
        "title": paper.get("title"),
        "year": paper.get("year"),
        "doi": paper.get("doi"),
        "sources": paper.get("sources"),
        "faculty_id": paper.get("faculty_id"),
        "faculty_name": paper.get("faculty_name"),
        "authors": paper.get("authors"),
        "external_authors": paper.get("external_authors"),
        "matched_faculty": paper.get("matched_faculty"),
        "is_any_joint": paper.get("is_any_joint"),
        "is_external_joint": paper.get("is_external_joint"),
        "is_internal_joint": paper.get("is_internal_joint"),
    }, indent=2, default=str))

    # Look up the faculty doc
    fid = paper.get("faculty_id")
    if fid:
        from bson import ObjectId
        faculty = await db.faculty.find_one({"_id": ObjectId(fid)})
        if faculty:
            print()
            print("=" * 100)
            print("FACULTY RECORD")
            print("=" * 100)
            print(f"  Name:   {faculty.get('name')}")
            print(f"  ORCID:  {(faculty.get('identifiers') or {}).get('orcid_id')}")
            print(f"  Scopus: {(faculty.get('identifiers') or {}).get('scopus_author_id')}")
            print(f"  GS:     {(faculty.get('identifiers') or {}).get('google_scholar_id')}")
            print(f"  WoS:    {(faculty.get('identifiers') or {}).get('wos_author_id')}")

    # Now fetch from ORCID live and see if it's actually there
    print()
    print("=" * 100)
    print("LIVE ORCID CHECK")
    print("=" * 100)

    import app.core.database as dm
    dm._client = client
    dm._db = db

    from app.services.fetchers import orcid as orcid_fetcher

    if not faculty:
        print("❌ No faculty doc — can't check ORCID")
        client.close()
        return

    orcid_id = (faculty.get("identifiers") or {}).get("orcid_id")
    if not orcid_id:
        print("❌ No ORCID on file")
        client.close()
        return

    print(f"Fetching live ORCID data for: {orcid_id}")
    print(f"Looking for title fragment: '{needle}'\n")

    result = await orcid_fetcher.fetch_papers(orcid_id)
    items = result.get("items") or []

    print(f"ORCID returned {len(items)} works")
    print(f"Status: {result.get('status')}")
    print()

    found = None
    for p in items:
        title = (p.get("title") or "").lower()
        if needle.lower() in title:
            found = p
            break

    if found:
        print("✅ FOUND in ORCID response:")
        print(json.dumps(found, indent=2, default=str))
    else:
        print("❌ NOT FOUND in ORCID response")
        print()
        print("This means the 'orcid' source tag on the paper is a BUG —")
        print("likely the merger attached it to the wrong record.")
        print()
        print("Sample of what ORCID did return (first 10 titles):")
        for i, p in enumerate(items[:10], 1):
            print(f"  {i:2d}. [{p.get('year')}] {(p.get('title') or '')[:80]}")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())