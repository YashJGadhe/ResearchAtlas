from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

fid = "6aac16cc713de27a15309f26"  # Dr. Shruti

# Find the duplicate paper
docs = list(
    db.publications.find({
        "faculty_id": fid,
        "title": {"$regex": "plant leaf disease", "$options": "i"},
    })
)

print(f"Found {len(docs)} matching rows\n")

for i, d in enumerate(docs, 1):
    print(f"--- Row {i} ---")
    print(f"  _id:       {d['_id']}")
    print(f"  sources:   {d.get('sources')}")
    print(f"  title:     {d.get('title')}")
    print(f"  year:      {d.get('year')}")
    print(f"  date:      {d.get('date')}")
    print(f"  doi:       {d.get('doi')}")
    print(f"  journal:   {d.get('journal')}")
    print(f"  work_type: {d.get('work_type')}")
    print()