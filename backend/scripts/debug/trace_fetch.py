"""
Trace a single fetch and check whether affiliations end up at the top level.
"""
import asyncio
from bson import ObjectId
from pymongo import MongoClient

from app.services import papers_service


async def main():
    fid = "6aac16cc713de27a15309f2c"   # Aditya

    c = MongoClient("mongodb://localhost:27017")
    db = c["research_atlas"]
    papers = db["publications"]

    # Fetch + store
    result = await papers_service.fetch_and_store(fid, sources=["orcid", "scopus"], force=True)
    print(f"Fetch result: {result.get('status')}, updated={result.get('updated')}, errors={result.get('per_source_errors')}")
    print()

    # Immediately check one paper
    p = papers.find_one({"faculty_id": fid})
    print(f"Sample paper _id: {p['_id']}")
    print(f"  title:                {p.get('title', '')[:60]}")
    print(f"  author_affiliations:  {p.get('author_affiliations')}")
    print(f"  is_external_joint:    {p.get('is_external_joint')}")
    print(f"  is_internal_joint:    {p.get('is_internal_joint')}")
    print(f"  sources:              {p.get('sources')}")
    print()

    # Count
    with_affil = papers.count_documents({"faculty_id": fid, "author_affiliations.0": {"$exists": True}})
    print(f"Papers WITH affiliations: {with_affil}")


if __name__ == "__main__":
    asyncio.run(main())