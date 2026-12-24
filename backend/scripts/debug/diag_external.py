from pymongo import MongoClient
from app.services.collaboration_service import _is_our_college

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

# Papers with affiliations
papers = list(db.publications.find(
    {"author_affiliations.0": {"$exists": True}},
    {"title": 1, "author_affiliations": 1}
))

print(f"Papers with affiliations: {len(papers)}\n")

# Count how many have at least one non-Raisoni affiliation
external_count = 0
for p in papers[:20]:
    affils = p.get("author_affiliations") or []
    external = [a for a in affils if a.get("affiliation") and "raisoni" not in a["affiliation"].lower()]
    if external:
        external_count += 1
        print(f"Title: {p.get('title', '')[:55]}")
        for a in affils:
            print(f"  {a.get('name')}: {a.get('affiliation')}")
        print()

print(f"Papers with external affiliations (out of 20): {external_count}")