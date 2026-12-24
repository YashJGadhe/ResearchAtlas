from pymongo import MongoClient
from collections import Counter

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

# Count papers by their source combinations
source_sets = Counter()
for p in db.publications.find({}, {"sources": 1}):
    srcs = tuple(sorted(p.get("sources") or []))
    source_sets[srcs] += 1

print("Papers grouped by sources:")
for combo, n in source_sets.most_common():
    print(f"  {n:4d}  {combo}")

print()
print(f"Total papers: {db.publications.count_documents({})}")
print(f"Papers with 'google_scholar' source: "
      f"{db.publications.count_documents({'sources': 'google_scholar'})}")