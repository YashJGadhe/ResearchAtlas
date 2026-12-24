from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]
fid = "6aac16cc713de27a15309f2c"

papers = list(db.publications.find(
    {"faculty_id": fid},
    {"title": 1, "authors": 1, "author_affiliations": 1, "is_any_joint": 1},
))

print(f"Total papers: {len(papers)}\n")

for p in papers:
    authors_n = len(p.get("authors") or [])
    affils_n = len(p.get("author_affiliations") or [])
    any_joint = p.get("is_any_joint")
    title = (p.get("title") or "")[:55]
    print(f"Authors: {authors_n}, Affils: {affils_n}, AnyJoint: {any_joint} | {title}")