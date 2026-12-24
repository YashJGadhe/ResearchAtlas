from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

fid = "6aac16cc713de27a15309f2c"

# Check what fields exist
p = db.publications.find_one({"faculty_id": fid})
print("Sample paper keys:", sorted(p.keys()))
print()

# Look for author_affiliations
print("author_affiliations:", p.get("author_affiliations"))
print()

# Count papers with different patterns
a = db.publications.count_documents({"faculty_id": fid, "author_affiliations": {"$ne": None}})
b = db.publications.count_documents({"faculty_id": fid, "author_affiliations.0": {"$exists": True}})
c_ = db.publications.count_documents({"faculty_id": fid, "is_external_joint": True})
d = db.publications.count_documents({"faculty_id": fid, "is_internal_joint": True})

print(f"With author_affiliations != None:      {a}")
print(f"With author_affiliations.0 (non-empty): {b}")
print(f"With is_external_joint = True:          {c_}")
print(f"With is_internal_joint = True:          {d}")