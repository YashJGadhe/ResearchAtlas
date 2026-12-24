from pymongo import MongoClient
import json

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

p = db.publications.find_one(
    {"faculty_id": "6aac16cc713de27a15309f2c"},
    {"title": 1, "author_affiliations": 1, "sources": 1, "per_source": 1, "scopus_eid": 1}
)

print("Keys on this paper:", sorted(p.keys()))
print()
print("author_affiliations:", p.get("author_affiliations"))
print("scopus_eid:        ", p.get("scopus_eid"))
print("sources:           ", p.get("sources"))
print()

# Check the per_source data
per_source = p.get("per_source") or {}
scopus_raw = per_source.get("scopus") or {}
print("per_source.scopus keys:", sorted(scopus_raw.keys()) if scopus_raw else "EMPTY")
print()

# Show what's in the raw scopus data
if scopus_raw:
    print("scopus raw sample:")
    print(json.dumps({k: v for k, v in scopus_raw.items() if k != "raw"}, indent=2, default=str)[:1500])