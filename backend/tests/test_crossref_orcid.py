"""
Test whether Crossref returns per-author ORCIDs.
"""

import asyncio
import json

import httpx

from app.core.config import settings


DOI = "10.54105/ijpmh.D1071.05040525"
CROSSREF_EMAIL = getattr(settings, "CROSSREF_EMAIL", "admin@raisoni.net")
HEADERS = {
    "User-Agent": f"ResearchAtlas/1.0 (mailto:{CROSSREF_EMAIL})",
    "Accept": "application/json",
}


async def main():
    url = f"https://api.crossref.org/works/{DOI}"
    print(f"Querying: {url}\n")

    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.get(url, headers=HEADERS)
        print(f"HTTP {r.status_code}\n")
        if r.status_code != 200:
            print(r.text[:500])
            return

        data = r.json().get("message", {})
        authors = data.get("author", []) or []
        print(f"Authors: {len(authors)}\n")

        for a in authors:
            given = a.get("given", "")
            family = a.get("family", "")
            name = f"{given} {family}".strip() or a.get("name", "")
            orcid = a.get("ORCID")
            auth_id = a.get("authenticated-orcid")
            print(f"  • {name}")
            print(f"      ORCID: {orcid}")
            print(f"      Auth'd ORCID: {auth_id}")
            print()


if __name__ == "__main__":
    asyncio.run(main())