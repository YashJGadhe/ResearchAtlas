from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]


# ---- 1. Papers with date starting "2025-01" ----
papers_jan = list(db.publications.find({"date": {"$regex": "^2025-01"}}))
print(f"Papers with date starting '2025-01': {len(papers_jan)}")

for p in papers_jan[:3]:
    print(f"  faculty_id: {p.get('faculty_id')}  |  date: {p.get('date')}  |  year: {p.get('year')}")


# ---- 2. Papers with date == "2025" (year only) ----
papers_year_only = list(db.publications.find({"date": "2025"}))
print(f"Papers with date == '2025' (year only): {len(papers_year_only)}")


# ---- 3. Papers with year == 2025 ----
papers_year_2025 = list(db.publications.find({"year": 2025}))
print(f"Papers with year == 2025: {len(papers_year_2025)}")


# ---- 4. Faculty ID match ----
fac_ids_in_papers = set(str(p.get("faculty_id")) for p in db.publications.find({}, {"faculty_id": 1}))
fac_ids_current = set(str(f["_id"]) for f in db.faculty.find({"deleted_at": None}, {"_id": 1}))

print()
print(f"Faculty IDs in papers:  {len(fac_ids_in_papers)}")
print(f"Faculty IDs in DB:      {len(fac_ids_current)}")
print(f"Mismatched (papers not matching any faculty): {len(fac_ids_in_papers - fac_ids_current)}")
if fac_ids_in_papers - fac_ids_current:
    print(f"  Examples: {list(fac_ids_in_papers - fac_ids_current)[:3]}")


# ---- 5. Query exactly as monthly_snapshot_service does ----
query = {
    "$or": [
        {"date": {"$regex": "^2025-01"}},
        {"year": 2025, "date": {"$in": [None, ""]}},
    ]
}
count_all = db.publications.count_documents(query)
print()
print(f"Query match (all):           {count_all}")

count_active = db.publications.count_documents({
    **query,
    "faculty_id": {"$in": list(fac_ids_current)},
})
print(f"Query match (active faculty): {count_active}")


# ---- 6. Snapshot info ----
snaps = list(db.rd_monthly_snapshots.find({}).sort([("year", 1), ("month", 1)]))
print()
print("Snapshots taken:")
for s in snaps:
    dept_map = (s.get("matrix") or {}).get("count_papers") or {}
    cse = dept_map.get("CSE", 0)
    print(f"  {s['year']}-{s['month']:02d}  |  CSE papers: {cse}  |  taken_at: {s.get('taken_at')}")