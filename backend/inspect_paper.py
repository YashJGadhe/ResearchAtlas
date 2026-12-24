from pymongo import MongoClient
import json

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

# Find the paper
paper = db.publications.find_one({"title": {"$regex": "Kidney", "$options": "i"}})

if paper:
    # Print only the fields we care about
    output = {
        "title": paper.get("title"),
        "authors": paper.get("authors"),
        "sources": paper.get("sources"),
        "per_source": paper.get("per_source"),
        "matched_faculty": paper.get("matched_faculty")
    }
    print(json.dumps(output, indent=2))
else:
    print("Not found")