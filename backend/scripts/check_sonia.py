from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

doc = db.faculty.find_one({"name": "Dr. Sonia Bajaj"})
if not doc:
    print("❌ Faculty 'Dr. Sonia Bajaj' not found in DB")
else:
    print("✅ Found:", doc.get("name"))
    print("   identifiers:", doc.get("identifiers"))
    print("   orcid_id:", (doc.get("identifiers") or {}).get("orcid_id"))