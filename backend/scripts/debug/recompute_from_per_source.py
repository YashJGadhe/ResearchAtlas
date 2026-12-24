"""
Re-run the merger's logic on the stored per_source data.
Uses the longest author list across sources.
"""
from pymongo import MongoClient
from app.services.collaboration_service import analyze_collaboration


def pick_longest_author_list(per_source: dict) -> list[str]:
    """Return the longest authors array across all sources."""
    longest: list[str] = []
    for src, data in (per_source or {}).items():
        authors = data.get("authors") or []
        if len(authors) > len(longest):
            longest = authors
    return longest


def pick_affiliations(per_source: dict) -> list[dict]:
    """Return author affiliations from whichever source has them."""
    for src in ("scopus", "wos", "orcid", "google_scholar"):
        data = per_source.get(src) or {}
        affils = data.get("author_affiliations") or []
        if affils:
            return affils
    return []


def main():
    c = MongoClient("mongodb://localhost:27017")
    db = c["research_atlas"]
    papers = db.publications

    total = 0
    updated = 0
    any_joint = 0
    internal = 0
    external = 0

    for p in papers.find({}):
        total += 1
        per_source = p.get("per_source") or {}

        new_authors = pick_longest_author_list(per_source)
        new_affils = pick_affiliations(per_source)

        collab = analyze_collaboration(new_affils, authors=new_authors)

        # Only update if authors changed OR flags changed
        old_authors = p.get("authors") or []
        need_update = (
            len(new_authors) > len(old_authors)
            or p.get("is_any_joint") != collab["is_any_joint"]
            or p.get("is_internal_joint") != collab["is_internal_joint"]
            or p.get("is_external_joint") != collab["is_external_joint"]
        )

        if need_update:
            papers.update_one(
                {"_id": p["_id"]},
                {"$set": {
                    "authors": new_authors,
                    "author_affiliations": new_affils,
                    "is_any_joint": collab["is_any_joint"],
                    "is_internal_joint": collab["is_internal_joint"],
                    "is_external_joint": collab["is_external_joint"],
                    "external_institutions": collab["external_institutions"],
                }},
            )
            updated += 1

        if collab["is_any_joint"]:
            any_joint += 1
        if collab["is_internal_joint"]:
            internal += 1
        if collab["is_external_joint"]:
            external += 1

    print(f"Total papers:        {total}")
    print(f"Updated:             {updated}")
    print()
    print(f"Any joint:           {any_joint}")
    print(f"Internal joint:      {internal}")
    print(f"External joint:      {external}")


if __name__ == "__main__":
    main()