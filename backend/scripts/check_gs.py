from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

print("Google Scholar metrics per faculty:\n")

for m in db.faculty_metrics.find({}, {
    "faculty_name": 1,
    "google_scholar": 1,
}).sort("faculty_name", 1):
    gs = m.get("google_scholar") or {}
    print(f"  {m.get('faculty_name', 'Unknown')[:32]:<34} "
          f"papers={gs.get('paper_count')} "
          f"citations={gs.get('citation_count')} "
          f"h={gs.get('h_index')} "
          f"status={gs.get('status')}")