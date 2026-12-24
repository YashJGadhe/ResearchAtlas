from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

total = db.publications.count_documents({})
with_journal = db.publications.count_documents({"journal": {"$nin": [None, ""]}})
with_issn = db.publications.count_documents({"issn.0": {"$exists": True}})
with_isbn = db.publications.count_documents({"isbn.0": {"$exists": True}})

# Break down by work type
journal_articles = db.publications.count_documents({
    "work_type": {"$in": ["journal-article", "Article", "journal", "Journal Article", "Review"]},
    "journal": {"$nin": [None, ""]},
})

print(f"Total papers:           {total}")
print(f"With journal name:      {with_journal}")
print(f"With ISSN:              {with_issn}")
print(f"With ISBN:              {with_isbn}")
print(f"Journal articles only:  {journal_articles}")
print()

# Show 5 papers WITH an ISSN
print("=== Sample papers WITH ISSN ===")
for p in db.publications.find({"issn.0": {"$exists": True}}).limit(5):
    print(f"  {p.get('title', '')[:60]}")
    print(f"    journal: {p.get('journal')}")
    print(f"    issn:    {p.get('issn')}")
    print(f"    type:    {p.get('work_type')}")
    print()

# Show 5 journal articles WITHOUT ISSN
print("=== Sample journal articles WITHOUT ISSN ===")
for p in db.publications.find({
    "work_type": {"$in": ["journal-article", "Article", "journal", "Journal Article"]},
    "issn.0": {"$exists": False},
}).limit(5):
    print(f"  {p.get('title', '')[:60]}")
    print(f"    journal: {p.get('journal')}")
    print(f"    type:    {p.get('work_type')}")
    print()