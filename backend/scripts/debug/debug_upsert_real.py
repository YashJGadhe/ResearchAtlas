"""
Run the real fetch_and_store and trace exactly what's written.
"""
import asyncio
from pymongo import MongoClient

from app.core.database import connect_to_mongo, close_mongo_connection, get_collection
from app.services import papers_service
from app.services.fetchers import orcid, scopus
from app.services.papers_merger import merge_papers


async def main():
    await connect_to_mongo()
    try:
        fid = "6aac16cc713de27a15309f2c"

        # 1. Fetch raw items
        o = await orcid.fetch_papers("0009-0002-5665-1243")
        s = await scopus.fetch_papers("59465361300")

        o_papers = o.get("items") or []
        s_papers = s.get("items") or []
        for p in o_papers: p["source"] = "orcid"
        for p in s_papers: p["source"] = "scopus"

        # 2. Merge
        merged = merge_papers(o_papers + s_papers)

        # 3. For each merged paper, simulate the doc that fetch_and_store builds
        from app.services.papers_service import _collaboration_flags

        print(f"Merged: {len(merged)}")
        print()

        for m in merged[:3]:
            print(f"--- Paper: {m.get('title', '')[:55]} ---")
            print(f"  merged author_affiliations:      {m.get('author_affiliations')}")
            print(f"  merged per_source.scopus affils: {(m.get('per_source') or {}).get('scopus', {}).get('author_affiliations')}")

            # Build the doc as fetch_and_store does
            doc = {
                "author_affiliations": m.get("author_affiliations") or [],
                **_collaboration_flags(m),
            }
            print(f"  doc['author_affiliations']:      {doc['author_affiliations']}")
            print(f"  doc['is_external_joint']:        {doc.get('is_external_joint')}")
            print(f"  doc['is_internal_joint']:        {doc.get('is_internal_joint')}")
            print()
            
            # 4. Manually upsert one paper and read it back
        papers = get_collection("publications")

        for m in merged:
            if "visionguide" in (m.get("title") or "").lower():
                # Build doc same as fetch_and_store
                doc = {
                    "faculty_id": fid,
                    "title": m.get("title"),
                    "author_affiliations": m.get("author_affiliations") or [],
                    **_collaboration_flags(m),
                    "test_marker": "debug_" + str(__import__("time").time()),
                }

                # Use a unique marker so we can find it
                marker = doc["test_marker"]

                # Write it
                await papers.insert_one(doc.copy())

                # Read it back
                from bson import ObjectId
                # Actually read by marker
                p = await papers.find_one({"test_marker": marker})
                print(f"Written and read back:")
                print(f"  author_affiliations: {p.get('author_affiliations')}")
                print(f"  is_external_joint:   {p.get('is_external_joint')}")
                break

    finally:
        await close_mongo_connection()


if __name__ == "__main__":
    asyncio.run(main())