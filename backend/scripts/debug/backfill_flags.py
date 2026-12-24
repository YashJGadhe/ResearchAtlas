"""
Recompute collaboration flags for all papers using existing affiliations.
No API calls needed.
"""
from pymongo import MongoClient
from app.services.collaboration_service import analyze_collaboration


def main():
    c = MongoClient("mongodb://localhost:27017")
    db = c["research_atlas"]
    papers = db.publications

    total = 0
    updated = 0
    any_joint = 0
    internal = 0
    external = 0

    for p in papers.find({}, {"authors": 1, "author_affiliations": 1, "is_any_joint": 1}):
        total += 1

        affils = p.get("author_affiliations") or []
        authors = p.get("authors") or []

        collab = analyze_collaboration(affils, authors=authors)

        if collab["is_any_joint"]:
            any_joint += 1
        if collab["is_internal_joint"]:
            internal += 1
        if collab["is_external_joint"]:
            external += 1

        # Only write if changed
        if (
            p.get("is_any_joint") != collab["is_any_joint"]
            or p.get("is_internal_joint") != collab["is_internal_joint"]
            or p.get("is_external_joint") != collab["is_external_joint"]
        ):
            papers.update_one(
                {"_id": p["_id"]},
                {"$set": {
                    "is_any_joint": collab["is_any_joint"],
                    "is_internal_joint": collab["is_internal_joint"],
                    "is_external_joint": collab["is_external_joint"],
                    "external_institutions": collab["external_institutions"],
                }},
            )
            updated += 1

    print(f"Total papers:        {total}")
    print(f"Updated:             {updated}")
    print()
    print(f"Any joint:           {any_joint}")
    print(f"Internal joint:      {internal}")
    print(f"External joint:      {external}")


if __name__ == "__main__":
    main()