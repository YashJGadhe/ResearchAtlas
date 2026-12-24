from pymongo import MongoClient
c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

paper = db.publications.find_one({"title": {"$regex": "Kidney", "$options": "i"}})
if paper:
    print("Current Authors in DB:", paper.get("authors"))
    print("Current Sources in DB:", paper.get("sources"))
else:
    print("Paper not found")