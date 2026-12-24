"""
Diagnostic: does WoS Starter API return author affiliations?

Uses a real WoS UID from the DB.
"""

import asyncio
import json

import httpx

from app.core.config import settings


TEST_UID = "WOS:000864173800008"   # from the DB query
HEADERS = {
    "X-ApiKey": settings.WOS_API_KEY,
    "Accept": "application/json",
}


async def main():
    if not settings.WOS_API_KEY:
        print("❌ WOS_API_KEY not configured")
        return

    # Strip the WOS: prefix — the API expects the bare UID
    uid = TEST_UID.replace("WOS:", "")

    # Try the documents endpoint filtering by UID
    url = (
        f"https://api.clarivate.com/apis/wos-starter/v1/documents"
        f"?q=UT=({uid})"
        f"&db=WOS"
        f"&limit=1"
    )

    print(f"Querying: {url}\n")

    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.get(url, headers=HEADERS)

        print(f"HTTP {r.status_code}")
        print(f"X-RateLimit-Remaining-Day: {r.headers.get('x-ratelimit-remaining-day', '?')}")
        print()

        if r.status_code != 200:
            print(f"Body: {r.text[:1000]}")
            return

        data = r.json()
        hits = data.get("hits", []) or []

        if not hits:
            print("No hits. Response:")
            print(json.dumps(data, indent=2)[:2000])
            return

        print(f"Hits: {len(hits)}")
        print()
        print("=" * 70)
        print("FULL FIRST HIT")
        print("=" * 70)
        print(json.dumps(hits[0], indent=2, ensure_ascii=False)[:8000])


if __name__ == "__main__":
    asyncio.run(main())