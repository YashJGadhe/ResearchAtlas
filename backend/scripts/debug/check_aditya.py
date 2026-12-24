from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]
fid = "6aac16cc713de27a15309f2c"   # Aditya Turankar

# Counts
total = db.publications.count_documents({"faculty_id": fid})
with_affil = db.publications.count_documents({
    "faculty_id": fid,
    "author_affiliations.0": {"$exists": True},
})
external = db.publications.count_documents({
    "faculty_id": fid,
    "is_external_joint": True,
})
internal = db.publications.count_documents({
    "faculty_id": fid,
    "is_internal_joint": True,
})

print(f"Aditya Turankar:")
print(f"  Total papers:       {total}")
print(f"  With affiliations:  {with_affil}")
print(f"  External joint:     {external}")
print(f"  Internal joint:     {internal}")
print()

# Show one paper with affiliations
p = db.publications.find_one(
    {"faculty_id": fid, "author_affiliations.0": {"$exists": True}},
    {"title": 1, "author_affiliations": 1, "is_external_joint": 1, "is_internal_joint": 1},
)
if p:
    print("Sample paper with affiliations:")
    print(f"  Title:     {p.get('title', '')[:80]}")
    print(f"  Affils:")
    for a in p.get("author_affiliations", []):
        print(f"    - {a.get('name')}: {a.get('affiliation')}")
    print(f"  External: {p.get('is_external_joint')}")
    print(f"  Internal: {p.get('is_internal_joint')}")
else:
    print("No papers with affiliations found.")