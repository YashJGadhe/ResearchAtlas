import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import json
from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

print("Total metrics docs:", db.metrics.count_documents({}))
print()

print("Distinct 'source' values:")
for s in db.metrics.distinct("source"):
    n = db.metrics.count_documents({"source": s})
    print(f"  {s!r} -> {n}")

print()
print("Distinct 'source_name' values:")
for s in db.metrics.distinct("source_name"):
    n = db.metrics.count_documents({"source_name": s})
    print(f"  {s!r} -> {n}")

print()
d = db.metrics.find_one({})
print("Sample metrics doc:")
print(json.dumps(d, indent=2, default=str)[:800] if d else "  (no docs)")