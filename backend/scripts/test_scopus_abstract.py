"""
Diagnostic for Scopus Abstract Retrieval API.

Steps:
    1. Search Scopus for Dr. Shruti Thakur's papers with view=COMPLETE
       (EID only shows up in COMPLETE view)
    2. Take the first paper's EID
    3. Fetch its abstract with view=COMPLETE
    4. Dump raw response
"""

import asyncio
import json

import httpx

from app.core.config import settings


SCOPUS_AUTHOR_ID = "5728957000"  # Dr. Shruti Thakur
HEADERS = {
    "X-ELS-APIKey": settings.SCOPUS_API_KEY,
    "Accept": "application/json",
}


async def main():
    if not settings.SCOPUS_API_KEY:
        print("❌ SCOPUS_API_KEY not configured")
        return

    async with httpx.AsyncClient(timeout=30.0) as client:
        # ---- 1. Search with view=COMPLETE to get EIDs ----
        print(f"Searching Scopus for author {SCOPUS_AUTHOR_ID} (view=COMPLETE)...\n")

        # Build URL manually — Elsevier rejects URL-encoded parens
        search_url = (
            f"https://api.elsevier.com/content/search/scopus"
            f"?query=AU-ID({SCOPUS_AUTHOR_ID})"
            f"&count=5"
            f"&view=COMPLETE"
        )
        r = await client.get(search_url, headers=HEADERS)
        print(f"Search HTTP {r.status_code}")
        print(f"X-ELS-Status: {r.headers.get('X-ELS-Status', '(none)')}")
        print()

        if r.status_code != 200:
            print(f"Body: {r.text[:800]}")
            return

        search_data = r.json()
        entries = search_data.get("search-results", {}).get("entry", []) or []
        print(f"Entries returned: {len(entries)}")

        if not entries:
            print("No papers found for this author in Scopus.")
            return

        # Print what fields are in the first entry
        print(f"\nFields in first entry:")
        for k in sorted(entries[0].keys()):
            print(f"  {k}")

        # Pick first with EID
        eid = None
        doi = None
        title = None
        for e in entries:
            if e.get("eid"):
                eid = e["eid"]
                doi = e.get("prism:doi")
                title = e.get("dc:title")
                break

        if not eid:
            print("\n❌ No EID found in COMPLETE view either.")
            print("Sample entry dump (first):")
            print(json.dumps(entries[0], indent=2, ensure_ascii=False)[:2000])
            return

        print(f"\n✅ Picked paper:")
        print(f"  Title: {title}")
        print(f"  DOI:   {doi}")
        print(f"  EID:   {eid}")

        # ---- 2. Dump the FULL entry from search to see affiliations ----
        print()
        print("=" * 70)
        print("FULL ENTRY from Search+COMPLETE (this is what we'd parse)")
        print("=" * 70)
        full_entry = next((e for e in entries if e.get("eid") == eid), entries[0])
        print(json.dumps(full_entry, indent=2, ensure_ascii=False)[:6000])

        # ---- 3. Try Abstract Retrieval API ----
        print()
        print("=" * 70)
        print("ABSTRACT RETRIEVAL API test")
        print("=" * 70)

        abstract_url = (
            f"https://api.elsevier.com/content/abstract/eid/{eid}"
            f"?view=COMPLETE"
        )
        r2 = await client.get(abstract_url, headers=HEADERS)
        print(f"Abstract HTTP {r2.status_code}")
        print(f"X-ELS-Status: {r2.headers.get('X-ELS-Status', '(none)')}")
        print()

        if r2.status_code == 200:
            print("✅ Abstract API works!")
            data = r2.json()
            print(json.dumps(data, indent=2, ensure_ascii=False)[:6000])
        else:
            print("❌ Abstract API failed")
            print(f"Body: {r2.text[:1000]}")


if __name__ == "__main__":
    asyncio.run(main())