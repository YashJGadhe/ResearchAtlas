import json

# Try common encodings
for enc in ("utf-16", "utf-8-sig", "utf-8", "latin-1"):
    try:
        with open("aditya_scopus.json", encoding=enc) as f:
            d = json.load(f)
        print(f"Read with encoding: {enc}")
        break
    except (UnicodeDecodeError, json.JSONDecodeError):
        continue
else:
    raise RuntimeError("Could not read the JSON file with any encoding")

entries = d["search-results"]["entry"]
print(f"Total entries: {len(entries)}")
print()

for e in entries:
    affils = e.get("affiliation") or []
    affil_names = [a.get("affilname") for a in affils if isinstance(a, dict)]
    print(f"Title: {e.get('dc:title', '')[:60]}")
    print(f"  EID: {e.get('eid')}")
    print(f"  Affils ({len(affil_names)}): {affil_names}")
    print()