"""
Standalone test for the Crossref affiliation fetcher.
Run: python test_crossref.py
"""

import asyncio
import json

from app.services.fetchers import crossref


async def main():
    # The DOI from your screenshot
    doi = "10.54105/ijpmh.D1071.05040525"

    print(f"Fetching Crossref for: {doi}\n")
    result = await crossref.fetch_affiliations(doi)

    print(f"Status: {result['status']}")
    print(f"Error:  {result.get('error')}")
    print(f"Authors: {len(result['authors'])}\n")

    for a in result["authors"]:
        print(f"  • {a['name']}")
        print(f"      → {a['affiliation'] or '(no affiliation)'}")

    print("\nFull JSON:")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())