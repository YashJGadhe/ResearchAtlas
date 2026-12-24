import asyncio
from pymongo import MongoClient
from app.services.quartile_service import _normalize_title

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

# Sample papers that DON'T have a quartile yet
papers = list(db.publications.find(
    {"$or": [{"quartile": None}, {"quartile": {"$exists": False}}]},
    {"journal": 1, "issn": 1, "year": 1, "title": 1, "work_type": 1}
).limit(15))

print(f"Papers WITHOUT quartile: {db.publications.count_documents({'$or': [{'quartile': None}, {'quartile': {'$exists': False}}]})}")
print()

for p in papers:
    journal = p.get("journal") or ""
    norm = _normalize_title(journal)
    first_word = norm.split(" ")[0] if norm else ""

    print(f"Journal:       {journal[:70]}")
    print(f"Normalized:    {norm[:70]}")
    print(f"Year:          {p.get('year')}")
    print(f"Work type:     {p.get('work_type')}")
    print(f"First word:    {first_word}")

    # Exact match?
    exact = db.sjr_journals.find_one({"title_normalized": norm})
    print(f"Exact match:   {'YES → ' + exact.get('quartile', '?') if exact else 'NO'}")

    # Fuzzy: any SCImago journal starting with the same first word?
    if first_word and len(first_word) >= 3:
        candidates = list(db.sjr_journals.find(
            {"title_normalized": {"$regex": f"^{first_word}"}},
            {"title": 1, "title_normalized": 1, "quartile": 1}
        ).limit(3))
        if candidates:
            print(f"Candidates ({len(candidates)}):")
            for c_ in candidates:
                print(f"  - {c_.get('title')[:65]} → {c_.get('quartile')}")
        else:
            print(f"Candidates:    NONE (no journal starts with '{first_word}')")
    else:
        print(f"Candidates:    skipped (first word too short)")

    print()