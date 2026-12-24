import httpx
import json

KEY = "2f3ba00cf9aca928eb1e8fd623f81d"     # your key
AUTHOR_ID = "59465361300"                    # Aditya's Scopus ID

url = (
    f"https://api.elsevier.com/content/search/scopus"
    f"?query=AU-ID({AUTHOR_ID})"
    f"&count=25"
    f"&start=0"
    f"&field=author,affiliation"
)

r = httpx.get(
    url,
    headers={"X-ELS-APIKey": KEY, "Accept": "application/json"},
    timeout=30,
)

print(f"Status: {r.status_code}")
print(f"Headers: X-ELS-Status = {r.headers.get('X-ELS-Status')}")
print()

data = r.json()
print(f"Top-level keys: {list(data.keys())}")
print()

if "search-results" in data:
    sr = data["search-results"]
    entries = sr.get("entry", [])
    print(f"Total results: {sr.get('opensearch:totalResults')}")
    print(f"Entries: {len(entries)}")
    if entries:
        e0 = entries[0]
        print()
        print(f"Entry[0] keys: {list(e0.keys())}")
        print()
        print("author field:")
        print(json.dumps(e0.get("author"), indent=2)[:800])
        print()
        print("affiliation field:")
        print(json.dumps(e0.get("affiliation"), indent=2)[:800])
else:
    print("RAW RESPONSE:")
    print(json.dumps(data, indent=2)[:2000])