from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

# Count papers with citations field
with_cit = db.publications.count_documents({"citations": {"$exists": True, "$ne": None}})
total = db.publications.count_documents({})

# Count papers with >= 10 citations
ten_plus = db.publications.count_documents({"citations": {"$gte": 10}})

print(f"Total papers:                     {total}")
print(f"Papers with citations field:      {with_cit}")
print(f"Papers with 10+ citations:        {ten_plus}")
print()

# Show a few examples
print("Top papers by citations:")
for p in db.publications.find(
    {"citations": {"$gte": 10}},
    {"title": 1, "citations": 1, "year": 1, "faculty_name": 1}
).sort("citations", -1).limit(10):
    print(f"  {p.get('citations'):>4} citations | {p.get('faculty_name', '')[:20]:<22} | {p.get('title', '')[:50]}")