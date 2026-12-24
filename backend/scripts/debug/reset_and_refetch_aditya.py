"""
Reset Aditya's papers and re-fetch from scratch.
"""
import asyncio
from bson import ObjectId

from app.core.database import connect_to_mongo, close_mongo_connection, get_collection
from app.services import papers_service


async def main():
    await connect_to_mongo()
    try:
        fid = "6aac16cc713de27a15309f2c"

        papers = get_collection("publications")
        faculty = get_collection("faculty")

        # 1. Delete all of Aditya's papers
        r = await papers.delete_many({"faculty_id": fid})
        print(f"Deleted {r.deleted_count} papers")

        # 2. Clear fetch timestamps
        await faculty.update_one(
            {"_id": ObjectId(fid)},
            {"$unset": {"papers_fetched_at": "", "papers_fetched_at_by_source": ""}},
        )
        print("Cleared fetch timestamps")

        # 3. Re-fetch
        result = await papers_service.fetch_and_store(
            fid,
            sources=["orcid", "scopus"],
            force=True,
        )
        print(f"\nFetch: {result['status']}")
        print(f"  total:    {result['total']}")
        print(f"  inserted: {result['inserted']}")
        print(f"  errors:   {result.get('per_source_errors')}")

        # 4. Verify
        total = await papers.count_documents({"faculty_id": fid})
        with_affils = await papers.count_documents({
            "faculty_id": fid,
            "author_affiliations.0": {"$exists": True},
        })
        external = await papers.count_documents({
            "faculty_id": fid,
            "is_external_joint": True,
        })
        internal = await papers.count_documents({
            "faculty_id": fid,
            "is_internal_joint": True,
        })

        print(f"\n=== Results ===")
        print(f"  Total papers:            {total}")
        print(f"  With affiliations:       {with_affils}")
        print(f"  External joint:          {external}")
        print(f"  Internal joint:          {internal}")

    finally:
        await close_mongo_connection()


if __name__ == "__main__":
    asyncio.run(main())