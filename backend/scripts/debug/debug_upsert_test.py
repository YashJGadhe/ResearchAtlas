"""
Test the exact upsert logic from fetch_and_store on one paper.
"""
import asyncio
from datetime import datetime, timezone

from app.core.database import connect_to_mongo, close_mongo_connection, get_collection
from app.services.fetchers import orcid, scopus
from app.services.papers_merger import merge_papers
from app.services.papers_service import (
    _collaboration_flags,
    _normalize_doi,
    _normalize_title,
)


async def main():
    await connect_to_mongo()
    try:
        fid = "6aac16cc713de27a15309f2c"
        papers_col = get_collection("publications")

        # Fetch
        o = await orcid.fetch_papers("0009-0002-5665-1243")
        s = await scopus.fetch_papers("59465361300")
        o_papers = o.get("items") or []
        s_papers = s.get("items") or []
        for p in o_papers: p["source"] = "orcid"
        for p in s_papers: p["source"] = "scopus"

        # Merge
        merged = merge_papers(o_papers + s_papers)

        # Find VisionGuide
        target = next((m for m in merged if "visionguide" in (m.get("title") or "").lower()), None)
        if not target:
            print("VisionGuide not found in merged output")
            return

        print(f"Target: {target.get('title')}")
        print(f"Target DOI: {target.get('doi')}")
        print()

        # Build doc as fetch_and_store does
        now = datetime.now(timezone.utc)
        doc = {
            "faculty_id": fid,
            "faculty_name": "Dr. Aditya Turankar",
            "sources": target.get("sources") or [],
            "per_source": target.get("per_source") or {},
            "title": target.get("title") or "",
            "authors": target.get("authors") or [],
            "year": target.get("year"),
            "date": target.get("date"),
            "journal": target.get("journal"),
            "work_type": target.get("work_type"),
            "contributors": target.get("contributors") or [],
            "doi": target.get("doi"),
            "issn": target.get("issn") or [],
            "isbn": target.get("isbn") or [],
            "wos_uid": target.get("wos_uid"),
            "scopus_eid": target.get("scopus_eid"),
            "pubmed_id": target.get("pubmed_id"),
            "source_url": target.get("source_url"),
            "author_affiliations": target.get("author_affiliations") or [],
            **_collaboration_flags(target),
            "fetched_at": now,
        }

        # Add normalized fields
        norm_doi = _normalize_doi(doc.get("doi"))
        norm_title = _normalize_title(doc.get("title"))
        doc["normalized_doi"] = norm_doi
        doc["normalized_title"] = norm_title

        print(f"doc['normalized_doi']: {norm_doi}")
        print(f"doc['author_affiliations']: {doc['author_affiliations']}")
        print()

        # Check if it exists first
        existing = await papers_col.find_one({
            "faculty_id": fid,
            "normalized_doi": norm_doi,
        })
        print(f"Existing paper found: {existing is not None}")
        if existing:
            print(f"  _id: {existing['_id']}")
            print(f"  current author_affiliations: {existing.get('author_affiliations')}")
        print()

        # Build the query exactly as fetch_and_store
        if norm_doi:
            query = {"faculty_id": fid, "normalized_doi": norm_doi}
        else:
            query = {"faculty_id": fid, "normalized_title": norm_title, "year": doc.get("year")}

        print(f"Query: {query}")
        print()

        # Run the upsert
        r = await papers_col.update_one(
            query,
            {"$set": doc, "$setOnInsert": {"created_at": now}},
            upsert=True,
        )
        print(f"Upsert result:")
        print(f"  matched_count:  {r.matched_count}")
        print(f"  modified_count: {r.modified_count}")
        print(f"  upserted_id:    {r.upserted_id}")
        print()

        # Read back
        after = await papers_col.find_one({
            "faculty_id": fid,
            "normalized_doi": norm_doi,
        })
        print(f"After upsert:")
        print(f"  author_affiliations: {after.get('author_affiliations')}")
        print(f"  is_external_joint:   {after.get('is_external_joint')}")
        print(f"  is_internal_joint:   {after.get('is_internal_joint')}")

    finally:
        await close_mongo_connection()


if __name__ == "__main__":
    asyncio.run(main())