"""
Verify papers page data for 6 faculty.
Compares stored papers vs. what each source reports.

Prints one line per faculty per source:
    stored = actual papers in DB with that source tag
    dedup  = expected count (metric paper count - gaps)
    notes  = duplicates, missing DOI/year
"""

import asyncio
from collections import Counter

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings

TARGETS = [
    "mangala",
    "aditya turankar",
    "apeksha",
    "girish",
    "prasad lokulwar",
    "sarika khandelwal",
]

SOURCES = ["google_scholar", "scopus", "wos", "orcid"]


async def analyze(db, faculty):
    fid = str(faculty["_id"])
    name = faculty.get("name")

    print(f"\n{'═' * 90}")
    print(f"👤 {name}   ({fid})")
    print(f"{'═' * 90}")

    # Metrics (source of truth for "should be")
    metrics = await db.faculty_metrics.find_one({"faculty_id": fid}, {"_id": 0}) or {}

    # Total in DB
    total = await db.publications.count_documents({"faculty_id": fid})
    print(f"\n📄 Papers stored (faculty_id match):  {total}")

    # Per-source counts
    print(f"\n{'Source':<20} {'Stored':>8} {'From metrics':>15} {'Diff':>8}")
    print("-" * 55)
    for src in SOURCES:
        stored = await db.publications.count_documents(
            {"faculty_id": fid, "sources": src}
        )
        metric = metrics.get(src) or {}
        metric_papers = metric.get("paper_count") or 0
        diff = stored - metric_papers
        marker = " ⚠" if diff < -1 else ""
        print(f"{src:<20} {stored:>8} {metric_papers:>15} {diff:>8}{marker}")

    # Papers WITHOUT a sources array
    no_sources = await db.publications.count_documents(
        {"faculty_id": fid, "$or": [
            {"sources": {"$exists": False}},
            {"sources": []},
        ]}
    )
    print(f"\nPapers with NO source tag:  {no_sources}")

    # Duplicate titles
    pipeline = [
        {"$match": {"faculty_id": fid}},
        {"$group": {
            "_id": {"$toLower": {"$trim": {"input": "$title"}}},
            "count": {"$sum": 1},
        }},
        {"$match": {"count": {"$gt": 1}}},
        {"$sort": {"count": -1}},
    ]
    dupes = []
    async for d in db.publications.aggregate(pipeline):
        dupes.append(d)
    print(f"\nDuplicate title groups:  {len(dupes)}")
    for d in dupes[:5]:
        print(f"   x{d['count']}  {d['_id'][:75]}")

    # Missing metadata
    no_doi = await db.publications.count_documents(
        {"faculty_id": fid, "$or": [{"doi": None}, {"doi": ""}]}
    )
    no_year = await db.publications.count_documents({"faculty_id": fid, "year": None})
    print(f"\nMissing DOI:  {no_doi}")
    print(f"Missing year: {no_year}")

    # Papers with ONLY one source (helpful to see overlaps)
    pipeline = [
        {"$match": {"faculty_id": fid}},
        {"$project": {"nsources": {"$size": {"$ifNull": ["$sources", []]}}}},
        {"$group": {"_id": "$nsources", "count": {"$sum": 1}}},
        {"$sort": {"_id": 1}},
    ]
    print(f"\nPapers by # of source tags:")
    async for g in db.publications.aggregate(pipeline):
        print(f"   {g['_id']} source(s): {g['count']} papers")


async def main():
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    for q in TARGETS:
        f = await db.faculty.find_one(
            {"name": {"$regex": q, "$options": "i"}, "deleted_at": None}
        )
        if f:
            await analyze(db, f)
        else:
            print(f"\n❌ Not found: {q}")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())