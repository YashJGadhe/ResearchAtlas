"""
Initialize MongoDB, run the fetch directly, and check the result.
This bypasses the HTTP layer entirely.
"""
import asyncio
from pymongo import MongoClient

from app.core.database import connect_to_mongo, close_mongo_connection, get_collection
from app.services import papers_service


async def main():
    await connect_to_mongo()
    try:
        fid = "6aac16cc713de27a15309f2c"

        # Directly run the fetch (bypasses HTTP)
        result = await papers_service.fetch_and_store(
            fid,
            sources=["orcid", "scopus"],
            force=True,
        )
        print(f"Fetch status: {result.get('status')}")
        print(f"Updated:      {result.get('updated')}")
        print(f"Inserted:     {result.get('inserted')}")
        print(f"Errors:       {result.get('per_source_errors')}")
        print()

        # Inspect what's actually in DB
        papers = get_collection("publications")

        total = await papers.count_documents({"faculty_id": fid})
        with_affils = await papers.count_documents({
            "faculty_id": fid,
            "author_affiliations.0": {"$exists": True},
        })
        missing = await papers.count_documents({
            "faculty_id": fid,
            "author_affiliations": {"$exists": False},
        })

        print(f"Total papers:              {total}")
        print(f"With non-empty affiliations: {with_affils}")
        print(f"Missing field entirely:      {missing}")
        print()

        # Show one paper's raw doc
        p = await papers.find_one(
            {"faculty_id": fid, "per_source.scopus": {"$exists": True}},
            {"title": 1, "author_affiliations": 1, "per_source.scopus.author_affiliations": 1}
        )
        if p:
            print(f"Sample paper:")
            print(f"  title: {p.get('title', '')[:60]}")
            print(f"  top-level author_affiliations: {p.get('author_affiliations')}")
            scopus_affils = (p.get("per_source") or {}).get("scopus", {}).get("author_affiliations")
            print(f"  per_source.scopus affils:      {scopus_affils}")

    finally:
        await close_mongo_connection()


if __name__ == "__main__":
    asyncio.run(main())