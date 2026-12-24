import asyncio
from pymongo import MongoClient
from bson import ObjectId

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

# Pick one paper
p = db.publications.find_one({"faculty_id": "6aac16cc713de27a15309f2c"})
print(f"Paper _id: {p['_id']}")
print(f"Current author_affiliations: {p.get('author_affiliations')}")
print()

# Simulate an upsert with new author_affiliations
test_affils = [{"name": "Test Author", "affiliation": "G.H. Raisoni College of Engineering"}]

db.publications.update_one(
    {"_id": p["_id"]},
    {"$set": {"author_affiliations": test_affils}},
)

# Re-fetch
p2 = db.publications.find_one({"_id": p["_id"]})
print(f"After update: {p2.get('author_affiliations')}")