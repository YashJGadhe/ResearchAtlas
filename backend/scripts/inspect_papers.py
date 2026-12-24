"""Inspect classified papers for joint-publication QA."""

from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]


# --- 1. Unknown papers ---
print("=" * 70)
print("UNKNOWN papers (no joint flags set)")
print("=" * 70)
q = {
    "is_single_author": {"$ne": True},
    "is_internal_joint": {"$ne": True},
    "is_external_joint": {"$ne": True},
}
unknown = list(db.publications.find(q, {
    "title": 1, "authors": 1, "faculty_name": 1, "sources": 1,
}))
print(f"Total: {len(unknown)}\n")
for d in unknown:
    print(f"--- {d.get('faculty_name')} | sources={d.get('sources')}")
    print(f"    title:   {(d.get('title') or '')[:80]}")
    print(f"    authors: {d.get('authors')} (count: {len(d.get('authors') or [])})")
    print()


# --- 2. Internal papers ---
print("=" * 70)
print("INTERNAL papers (all authors are tracked faculty)")
print("=" * 70)
internal = list(db.publications.find({"is_internal_joint": True}, {
    "title": 1, "authors": 1, "faculty_name": 1, "matched_faculty": 1,
}))
print(f"Total: {len(internal)}\n")
for d in internal:
    print(f"--- {d.get('faculty_name')}")
    print(f"    title:   {(d.get('title') or '')[:80]}")
    print(f"    authors: {d.get('authors')}")
    print(f"    matched: {d.get('matched_faculty')}")
    print()


# --- 3. Sample external papers ---
print("=" * 70)
print("EXTERNAL sample (5)")
print("=" * 70)
external = list(db.publications.find({"is_external_joint": True}, {
    "title": 1, "authors": 1, "faculty_name": 1,
    "matched_faculty": 1, "external_authors": 1,
}).limit(5))
for d in external:
    print(f"--- {d.get('faculty_name')}")
    print(f"    title:    {(d.get('title') or '')[:80]}")
    print(f"    authors:  {d.get('authors')}")
    print(f"    matched:  {d.get('matched_faculty')}")
    print(f"    external: {d.get('external_authors')}")
    print()


# --- 4. Aggregate counts ---
print("=" * 70)
print("SUMMARY")
print("=" * 70)
total = db.publications.count_documents({})
single = db.publications.count_documents({"is_single_author": True})
internal_n = db.publications.count_documents({"is_internal_joint": True})
external_n = db.publications.count_documents({"is_external_joint": True})
unknown_n = db.publications.count_documents(q)

print(f"Total:     {total}")
print(f"Single:    {single}")
print(f"Internal:  {internal_n}")
print(f"External:  {external_n}")
print(f"Unknown:   {unknown_n}")