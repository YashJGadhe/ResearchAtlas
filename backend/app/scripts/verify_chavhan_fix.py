# app/scripts/verify_chavhan_fix.py
from pymongo import MongoClient
from app.services.ieee_export_service import build_ieee_citation

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

paper = db.publications.find_one(
    {"title": {"$regex": "Multilingual Profanity", "$options": "i"}}
)

if not paper:
    print("❌ Paper not found")
else:
    print("Raw authors:", paper.get("authors"))
    print()
    print("IEEE citation:")
    print(build_ieee_citation(paper))

c.close()