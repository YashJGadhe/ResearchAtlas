from pymongo import MongoClient
from collections import Counter

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]
fid = "6aac16cc713de27a15309f26"

docs = list(db.publications.find({"faculty_id": fid}))
print(f"Total: {len(docs)}")

# Group by source combination
source_sets = Counter(tuple(sorted(d.get("sources") or [])) for d in docs)
print()
print("By source combination:")
for combo, n in source_sets.most_common():
    print(f"  {n:3d}  {combo}")

# Count docs missing normalized fields
missing_norm = sum(
    1 for d in docs
    if "normalized_doi" not in d and "normalized_title" not in d
)
print()
print(f"Docs missing normalized fields: {missing_norm}")

# Count duplicates by normalized_doi and normalized_title+year
doi_groups = Counter(d.get("normalized_doi") for d in docs if d.get("normalized_doi"))
title_groups = Counter(
    (d.get("normalized_title"), d.get("year"))
    for d in docs
    if d.get("normalized_title")
)
print()
print(f"Docs with normalized_doi:   {sum(doi_groups.values())}")
print(f"Docs with normalized_title: {sum(title_groups.values())}")

print()
print("Duplicate normalized_doi values:")
for doi, n in doi_groups.most_common():
    if n > 1:
        print(f"  {n}x  {doi}")

print()
print("Duplicate normalized_title+year values (top 10):")
count = 0
for key, n in title_groups.most_common():
    if n > 1:
        print(f"  {n}x  {key}")
        count += 1
        if count >= 10:
            break