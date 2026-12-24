from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]
fid = "6aac16cc713de27a15309f26"

# Show 3 docs that appear to be duplicates (same title, different _id)
docs = list(db.publications.find({"faculty_id": fid}).limit(6))

print(f"Showing {len(docs)} sample docs:\n")
for d in docs:
    print(f"_id:               {d['_id']}")
    print(f"sources:           {d.get('sources')}")
    print(f"title:             {(d.get('title') or '')[:80]}")
    print(f"year:              {d.get('year')}")
    print(f"doi:               {d.get('doi')}")
    print(f"normalized_doi:    {d.get('normalized_doi')}")
    print(f"normalized_title:  {(d.get('normalized_title') or '')[:80]}")
    print(f"fetched_at:        {d.get('fetched_at')}")
    print("---")