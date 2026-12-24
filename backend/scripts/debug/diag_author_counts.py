from pymongo import MongoClient
from collections import Counter

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

# Distribution of author counts
author_counts = Counter()
affil_counts = Counter()

for p in db.publications.find({}, {"authors": 1, "author_affiliations": 1}):
    a = len(p.get("authors") or [])
    aff = len(p.get("author_affiliations") or [])
    author_counts[a] += 1
    affil_counts[aff] += 1

print("Author count distribution:")
for n in sorted(author_counts.keys()):
    print(f"  {n} authors:  {author_counts[n]} papers")

print()
print("Affiliation count distribution:")
for n in sorted(affil_counts.keys()):
    print(f"  {n} affils:  {affil_counts[n]} papers")