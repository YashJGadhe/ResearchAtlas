"""
Print the exact doc that gets sent to MongoDB for one paper.
"""
import asyncio
from app.core.database import connect_to_mongo, close_mongo_connection
from app.services.fetchers import orcid, scopus
from app.services.papers_merger import merge_papers
from app.services.papers_service import _collaboration_flags


async def main():
    await connect_to_mongo()
    try:
        # Fetch
        o = await orcid.fetch_papers("0009-0002-5665-1243")
        s = await scopus.fetch_papers("59465361300")
        o_papers = o.get("items") or []
        s_papers = s.get("items") or []
        for p in o_papers: p["source"] = "orcid"
        for p in s_papers: p["source"] = "scopus"

        # Merge
        merged = merge_papers(o_papers + s_papers)

        # For each merged paper, print the exact doc
        for m in merged:
            if "visionguide" not in (m.get("title") or "").lower():
                continue

            print("=" * 60)
            print(f"MERGED PAPER: {m.get('title')[:60]}")
            print("=" * 60)
            print()
            print(f"m.get('author_affiliations'): {m.get('author_affiliations')}")
            print(f"m.get('per_source').keys():   {list((m.get('per_source') or {}).keys())}")
            print()

            collab = _collaboration_flags(m)
            print(f"_collaboration_flags output:")
            for k, v in collab.items():
                print(f"  {k}: {v}")
            print()

            # Build the doc EXACTLY as fetch_and_store does
            doc = {
                "faculty_id": "test",
                "faculty_name": "Test",
                "sources": m.get("sources") or [],
                "per_source": m.get("per_source") or {},
                "title": m.get("title") or "",
                "authors": m.get("authors") or [],
                "year": m.get("year"),
                "date": m.get("date"),
                "journal": m.get("journal"),
                "work_type": m.get("work_type"),
                "contributors": m.get("contributors") or [],
                "doi": m.get("doi"),
                "issn": m.get("issn") or [],
                "isbn": m.get("isbn") or [],
                "wos_uid": m.get("wos_uid"),
                "scopus_eid": m.get("scopus_eid"),
                "pubmed_id": m.get("pubmed_id"),
                "source_url": m.get("source_url"),
                # Collaboration analysis
                "author_affiliations": m.get("author_affiliations") or [],
                **_collaboration_flags(m),
            }

            print("FINAL doc['author_affiliations']:")
            print(f"  {doc['author_affiliations']}")
            print()
            print(f"doc['is_external_joint']: {doc.get('is_external_joint')}")
            print(f"doc['is_internal_joint']: {doc.get('is_internal_joint')}")
            print(f"doc['external_institutions']: {doc.get('external_institutions')}")

    finally:
        await close_mongo_connection()


if __name__ == "__main__":
    asyncio.run(main())