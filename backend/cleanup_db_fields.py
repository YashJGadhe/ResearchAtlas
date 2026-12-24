from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

fields = [
    "authors_with_affiliations", "category",
    "affiliations_fetched_at", "affiliations_fetched_sources",
    "affiliation_error", "is_any_joint", "is_internal_joint",
    "is_external_joint", "is_single_author", "has_affiliation_data",
    "internal_authors", "external_authors", "ghrce_authors",
    "non_ghrce_authors", "external_institutions", "matched_faculty",
]

result = db.publications.update_many(
    {},
    {"$unset": {f: "" for f in fields}},
)
print(f"Modified {result.modified_count} documents")