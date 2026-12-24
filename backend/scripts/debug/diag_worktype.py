from pymongo import MongoClient
from collections import Counter

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

# Papers in Jan 2025
papers = list(db.publications.find({"date": {"$regex": "^2025-01"}}))

print(f"Total Jan 2025 papers: {len(papers)}")
print()

# Work type distribution
wt = Counter(p.get("work_type") for p in papers)
print("work_type distribution:")
for k, n in wt.most_common():
    print(f"  {n:3d}  {repr(k)}")

print()

# Sources distribution
src = Counter(tuple(sorted(p.get("sources") or [])) for p in papers)
print("sources distribution:")
for k, n in src.most_common():
    print(f"  {n:3d}  {k}")

print()

# Sample 5 papers with full details
print("Sample 5 papers:")
for p in papers[:5]:
    print(f"  title:     {(p.get('title') or '')[:60]}")
    print(f"  work_type: {repr(p.get('work_type'))}")
    print(f"  sources:   {p.get('sources')}")
    print(f"  wos_uid:   {p.get('wos_uid')}")
    print(f"  eid:       {p.get('scopus_eid')}")
    print("  ---")