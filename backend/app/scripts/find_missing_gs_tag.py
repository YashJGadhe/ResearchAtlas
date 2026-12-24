"""
Find papers for a faculty that SHOULD have a google_scholar source tag
but don't. Useful for diagnosing merger gaps.
"""

import asyncio
import sys

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings


async def main():
    if len(sys.argv) < 2:
        print("Usage: python -m app.scripts.find_missing_gs_tag <faculty_name>")
        sys.exit(1)

    name_q = sys.argv[1]

    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    faculty = await db.faculty.find_one(
        {"name": {"$regex": name_q, "$options": "i"}, "deleted_at": None},
        {"_id": 1, "name": 1},
    )
    if not faculty:
        print(f"❌ Faculty not found: {name_q}")
        return

    fid = str(faculty["_id"])
    print(f"Faculty: {faculty['name']}  ({fid})\n")

    total = await db.publications.count_documents({"faculty_id": fid})
    with_gs = await db.publications.count_documents(
        {"faculty_id": fid, "sources": "google_scholar"}
    )
    with_scopus = await db.publications.count_documents(
        {"faculty_id": fid, "sources": "scopus"}
    )
    with_orcid = await db.publications.count_documents(
        {"faculty_id": fid, "sources": "orcid"}
    )
    with_wos = await db.publications.count_documents(
        {"faculty_id": fid, "sources": "wos"}
    )

    print(f"Total papers:        {total}")
    print(f"  with GS source:    {with_gs}")
    print(f"  with Scopus:       {with_scopus}")
    print(f"  with ORCID:        {with_orcid}")
    print(f"  with WoS:          {with_wos}")

    # Papers WITHOUT a GS tag
    print(f"\nPapers WITHOUT a google_scholar tag:")
    print("-" * 90)
    cursor = db.publications.find(
        {"faculty_id": fid, "sources": {"$ne": "google_scholar"}},
        {"title": 1, "year": 1, "doi": 1, "sources": 1, "per_source": 1},
    )
    async for p in cursor:
        sources = p.get("sources") or []
        print(f"  • {p.get('title', '')[:70]}")
        print(f"      Year:    {p.get('year')}")
        print(f"      DOI:     {p.get('doi') or '—'}")
        print(f"      Sources: {sources}")
        # Show whether per_source has a GS entry (means it was merged but tag was lost)
        per_src = p.get("per_source") or {}
        if "google_scholar" in per_src:
            print(f"      ⚠️  per_source HAS google_scholar data — merge bug!")
        print()

    client.close()


if __name__ == "__main__":
    asyncio.run(main())