from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

# Delete all papers
r1 = db.publications.delete_many({})
print(f"Cleared {r1.deleted_count} papers")

# Clear fetch timestamps on all faculty
r2 = db.faculty.update_many(
    {},
    {"$unset": {
        "papers_fetched_at": "",
        "papers_fetched_at_by_source": "",
    }},
)
print(f"Cleared timestamps on {r2.modified_count} faculty")