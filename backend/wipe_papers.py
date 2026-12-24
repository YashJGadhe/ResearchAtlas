from pymongo import MongoClient
c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

# 1. Delete all papers
result = db.publications.delete_many({})
print(f"Deleted {result.deleted_count} papers.")

# 2. Reset the cache timestamps on all faculty so they fetch immediately
db.faculty.update_many(
    {},
    {"$set": {"papers_fetched_at": None, "papers_fetched_at_by_source": {}}}
)
print("Reset faculty fetch timestamps.")