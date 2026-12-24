"""
Test whether Semantic Scholar API returns author affiliations.
Free, no API key needed (rate-limited but generous).
"""

import asyncio
import json

import httpx


DOI = "10.54105/ijpmh.D1071.05040525"  # the paper from your screenshot


async def main():
    url = f"https://api.semanticscholar.org/graph/v1/paper/DOI:{DOI}"
    params = {
        "fields": "title,authors.name,authors.affiliations,authors.externalIds",
    }
    headers = {"Accept": "application/json"}

    print(f"Querying Semantic Scholar for: {DOI}\n")

    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.get(url, params=params, headers=headers)

        print(f"HTTP {r.status_code}")

        if r.status_code == 429:
            print("Rate limited — wait a minute and try again.")
            return
        if r.status_code != 200:
            print(f"Body: {r.text[:800]}")
            return

        data = r.json()
        print(f"\nTitle: {data.get('title')}")
        print(f"Authors: {len(data.get('authors', []))}\n")

        for a in data.get("authors", []):
            print(f"  • {a.get('name')}")
            affs = a.get("affiliations")
            if affs:
                for aff in affs:
                    print(f"      → {aff}")
            else:
                print(f"      → (no affiliation)")
            ext = a.get("externalIds")
            if ext and ext.get("ORCID"):
                print(f"      ORCID: {ext['ORCID']}")
            print()

        print("Full JSON:")
        print(json.dumps(data, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())