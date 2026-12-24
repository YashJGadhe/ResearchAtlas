from bson import ObjectId
from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

faculty_id = "6aac16cc713de27a15309f26"  # Dr. Shruti Thakur

# 1. Delete all papers for Dr. Shruti
r = db.publications.delete_many({"faculty_id": faculty_id})
print(f"Papers deleted: {r.deleted_count}")

# 2. Clear her per-source fetch timestamps
r = db.faculty.update_one(
    {"_id": ObjectId(faculty_id)},
    {"$unset": {"papers_fetched_at": "", "papers_fetched_at_by_source": ""}},
)
print(f"Faculty timestamps cleared: {r.modified_count}")