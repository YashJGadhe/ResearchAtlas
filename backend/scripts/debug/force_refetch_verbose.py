"""
Fetch Aditya's papers, then immediately dump the DB state.
"""
import requests
from pymongo import MongoClient
from time import sleep

BASE_URL = "http://127.0.0.1:8000"
TOKEN = "PASTE_YOUR_TOKEN"   # ← replace
FID = "6aac16cc713de27a15309f2c"

# 1. Fetch through the API
r = requests.post(
    f"{BASE_URL}/papers/fetch",
    headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
    json={"faculty_id": FID, "sources": ["orcid", "scopus"], "force": True},
    timeout=120,
)
result = r.json()
print(f"Fetch: {result.get('status')}, updated={result.get('updated')}")
print(f"Errors: {result.get('per_source_errors')}")
print()

# 2. Inspect DB
sleep(1)
c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]
papers = db.publications

total = papers.count_documents({"faculty_id": FID})
with_affils = papers.count_documents({"faculty_id": FID, "author_affiliations.0": {"$exists": True}})
with_affils_empty = papers.count_documents({"faculty_id": FID, "author_affiliations": []})
missing = papers.count_documents({"faculty_id": FID, "author_affiliations": {"$exists": False}})

print(f"Total papers:                {total}")
print(f"With non-empty affiliations: {with_affils}")
print(f"With empty affiliations []:  {with_affils_empty}")
print(f"Missing field entirely:      {missing}")
print()

# 3. Show a paper that has scopus in per_source
p = papers.find_one({"faculty_id": FID, "per_source.scopus": {"$exists": True}})
if p:
    print(f"Sample paper:")
    print(f"  title: {p.get('title', '')[:60]}")
    print(f"  author_affiliations (top): {p.get('author_affiliations')}")
    print(f"  per_source.scopus.author_affiliations: {(p.get('per_source') or {}).get('scopus', {}).get('author_affiliations')}")