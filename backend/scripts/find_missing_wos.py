import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

# All active faculty
faculty = list(db.faculty.find(
    {"deleted_at": None},
    {"name": 1, "identifiers.wos_author_id": 1},
).sort("name", 1))

# Faculty who have a faculty_metrics doc with wos.status == "success"
wos_ok: set[str] = set()
for m in db.faculty_metrics.find({"wos.status": "success"}, {"faculty_id": 1}):
    wos_ok.add(str(m.get("faculty_id")))

print(f"Total active faculty: {len(faculty)}")
print(f"WoS metrics succeeded: {len(wos_ok)}")
print(f"Missing/failed WoS: {len(faculty) - len(wos_ok)}\n")

print(f"{'Name':<40} {'WoS ID':<22} Reason")
print("-" * 90)

missing_count = 0
for f in faculty:
    fid = str(f["_id"])
    ids = f.get("identifiers") or {}
    wos_id = ids.get("wos_author_id")

    if fid in wos_ok:
        continue

    missing_count += 1

    # Look up the faculty_metrics doc to find the specific error
    mdoc = db.faculty_metrics.find_one({"faculty_id": fid}) or {}
    wos_metrics = mdoc.get("wos") or {}
    error = wos_metrics.get("error")

    if not wos_id:
        reason = "No WoS author ID"
    elif error:
        reason = f"Error: {error[:60]}"
    elif not mdoc:
        reason = "No faculty_metrics doc (never fetched)"
    elif not wos_metrics:
        reason = "No wos sub-document"
    else:
        reason = f"Status={wos_metrics.get('status')}"

    print(f"{(f.get('name') or '')[:38]:<40} {str(wos_id or '—'):<22} {reason}")

print()
print(f"Total missing: {missing_count}")