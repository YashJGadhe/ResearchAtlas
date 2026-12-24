import httpx
import json
import asyncio
from app.core.config import settings

async def main():
    # Grab the API key directly from your project's settings/.env
    api_key = settings.WOS_API_KEY
    
    if not api_key:
        print("❌ WOS_API_KEY is not set in your .env file.")
        return

    wos_id = "AGH-2671-2022" # Atiya Khan's ID
    
    url = "https://api.clarivate.com/apis/wos-starter/v1/documents"
    params = {
        "q": f"AI=({wos_id})",
        "db": "WOS",
        "limit": 1
    }
    headers = {
        "X-ApiKey": api_key,
        "Accept": "application/json"
    }

    print(f"Querying WoS for Author ID: {wos_id}...\n")
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers, params=params, timeout=30.0)
            
            if response.status_code != 200:
                print(f"❌ Error {response.status_code}: {response.text}")
                return

            data = response.json()
            print(json.dumps(data, indent=2))
            
            # Check for citation data
            hits = data.get("hits", [])
            if hits:
                first_hit = hits[0]
                print("\n--- 🔍 Checking for Citation Data ---")
                print(f"Title: {first_hit.get('title')}")
                
                if "citationCount" in first_hit or "timesCited" in first_hit:
                    print(f"✅ Found citation data: {first_hit.get('citationCount', first_hit.get('timesCited'))}")
                else:
                    print("❌ NO citation data found in this response.")
                    print("   (The Starter API does not return citation counts for this endpoint.)")

    except Exception as e:
        print(f"❌ Request failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())