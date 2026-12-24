from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

total = db.publications.count_documents({})
with_affils = db.publications.count_documents({"author_affiliations.0": {"$exists": True}})
external = db.publications.count_documents({"is_external_joint": True})
internal = db.publications.count_documents({"is_internal_joint": True})
any_joint = db.publications.count_documents({"is_any_joint": True})

print(f"=== All Faculty Totals ===")
print(f"  Total papers:              {total}")
print(f"  With affiliations:         {with_affils}  ({round(100*with_affils/max(total,1), 1)}%)")
print(f"  Any joint (2+ authors):    {any_joint}")
print(f"  Internal joint (Raisoni only): {internal}")
print(f"  External joint (other inst):   {external}")