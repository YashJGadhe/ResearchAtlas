"""
Check whether ORCID papers have full author lists.
"""
import asyncio
from app.services.fetchers import orcid


async def main():
    # Aditya
    result = await orcid.fetch_papers("0009-0002-5665-1243")
    items = result.get("items") or []
    print(f"ORCID papers: {len(items)}")
    print()
    for p in items:
        authors = p.get("authors") or []
        contributors = p.get("contributors") or []
        print(f"  Authors: {len(authors)}, Contributors: {len(contributors)}")
        print(f"    Title: {(p.get('title') or '')[:60]}")
        print(f"    Authors: {authors[:3]}")
        print()


if __name__ == "__main__":
    asyncio.run(main())