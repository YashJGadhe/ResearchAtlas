"""
Debug the merger with the ACTUAL papers from Aditya's fetch.
"""
from app.services.fetchers import orcid, scopus
import asyncio
import json


async def main():
    orcid_id = "0009-0002-5665-1243"
    scopus_id = "59465361300"

    # Fetch both
    o_result = await orcid.fetch_papers(orcid_id)
    s_result = await scopus.fetch_papers(scopus_id)

    o_papers = o_result.get("items") or []
    s_papers = s_result.get("items") or []

    # Tag sources
    for p in o_papers:
        p["source"] = "orcid"
    for p in s_papers:
        p["source"] = "scopus"

    print(f"ORCID: {len(o_papers)} papers")
    print(f"Scopus: {len(s_papers)} papers")
    print()

    # Find the VisionGuide paper in each
    target_title = "visionguide"

    for label, papers in [("ORCID", o_papers), ("Scopus", s_papers)]:
        for p in papers:
            if target_title in (p.get("title") or "").lower():
                print(f"--- {label} version ---")
                print(f"  title: {p.get('title', '')[:60]}")
                print(f"  author_affiliations: {p.get('author_affiliations')}")
                print()

    # Now merge
    from app.services.papers_merger import merge_papers
    all_papers = o_papers + s_papers
    merged = merge_papers(all_papers)

    print(f"Merged: {len(merged)} papers")
    print()
    for m in merged:
        if target_title in (m.get("title") or "").lower():
            print(f"--- MERGED VisionGuide ---")
            print(f"  title: {m.get('title', '')[:60]}")
            print(f"  author_affiliations: {m.get('author_affiliations')}")
            print(f"  per_source keys: {list((m.get('per_source') or {}).keys())}")
            print()
            scopus_affils = (m.get("per_source") or {}).get("scopus", {}).get("author_affiliations")
            print(f"  per_source.scopus.author_affiliations: {scopus_affils}")


if __name__ == "__main__":
    asyncio.run(main())