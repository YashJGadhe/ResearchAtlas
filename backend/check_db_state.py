from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

print("authors_with_affiliations:", db.publications.count_documents(
    {"authors_with_affiliations": {"$exists": True}}))
print("affiliations_fetched_at:", db.publications.count_documents(
    {"affiliations_fetched_at": {"$ne": None}}))
print("is_any_joint:", db.publications.count_documents(
    {"is_any_joint": {"$exists": True}}))
print("category:", db.publications.count_documents(
    {"category": {"$exists": True}}))