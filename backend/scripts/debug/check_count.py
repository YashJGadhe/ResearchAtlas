from pymongo import MongoClient
from collections import Counter

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]
fid = "6aac16cc713de27a15309f26"

docs = list(db.publications.find({"faculty_id": fid}))
print(f"Total: {len(docs)}")

sources = Counter(tuple(sorted(d.get("sources") or [])) for d in docs)
print()
print("By source combination:")
for combo, n in sources.most_common():
    print(f"  {n:3d}  {combo}")