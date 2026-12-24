import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import asyncio
import httpx

from app.core.config import settings


async def main():
    author_id = "LVR-9104-2024"

    headers = {
        "X-ApiKey": settings.WOS_API_KEY,
        "Accept": "application/json",
    }

    # Try the AI= query (current fetcher uses this)
    url = (
        f"https://api.clarivate.com/apis/wos-starter/v1/documents"
        f"?q=AI=({author_id})"
        f"&db=WOS"
        f"&limit=5"
    )

    print(f"Testing WoS with AI=({author_id})\n")
    print(f"URL: {url}\n")

    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.get(url, headers=headers)

        print(f"HTTP {r.status_code}")
        print(f"X-RateLimit-Remaining-Day: {r.headers.get('x-ratelimit-remaining-day', '?')}")
        print(f"X-ELS-Status: {r.headers.get('x-els-status', '(none)')}")
        print()

        if r.status_code != 200:
            print(f"Body: {r.text[:500]}")
            return

        data = r.json()
        hits = data.get("hits", []) or []
        total = data.get("metadata", {}).get("total", 0)

        print(f"Total hits returned: {total}")
        print(f"Hits in this page: {len(hits)}")
        print()

        if hits:
            print("First hit:")
            import json
            print(json.dumps(hits[0], indent=2, ensure_ascii=False)[:800])
        else:
            print("No hits. Full response:")
            import json
            print(json.dumps(data, indent=2, ensure_ascii=False)[:800])


if __name__ == "__main__":
    asyncio.run(main())