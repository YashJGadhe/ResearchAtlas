from pymongo import MongoClient
import json

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]
fid = "6aac16cc713de27a15309f2c"

for p in db.publications.find(
    {"faculty_id": fid},
    {"title": 1, "authors": 1, "author_affiliations": 1, "is_any_joint": 1, "is_internal_joint": 1, "is_external_joint": 1, "scopus_eid": 1}
):
    print(f"Title: {(p.get('title') or '')[:70]}")
    print(f"  Authors ({len(p.get('authors') or [])}): {(p.get('authors') or [])[:3]}")
    print(f"  Affils ({len(p.get('author_affiliations') or [])}):")
    for a in (p.get('author_affiliations') or []):
        print(f"    - {a.get('affiliation')}")
    print(f"  Any joint: {p.get('is_any_joint')}")
    print(f"  Internal:  {p.get('is_internal_joint')}")
    print(f"  External:  {p.get('is_external_joint')}")
    print()