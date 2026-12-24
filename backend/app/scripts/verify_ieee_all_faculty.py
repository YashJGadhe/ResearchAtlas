"""
Verify IEEE author names across all active faculty.

Checks:
  1) Every paper's author list for the same-surname + overlapping-initials
     duplicate that would appear in an IEEE citation.
  2) Reports the raw author names + the fixed IEEE output for any hits.

Usage:
    python -m app.scripts.verify_ieee_all_faculty
    python -m app.scripts.verify_ieee_all_faculty --faculty "Atiya"
    python -m app.scripts.verify_ieee_all_faculty --summary
"""

import argparse
import sys

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings
from app.services.ieee_export_service import (
    _format_authors_ieee,
    _is_same_author,
    _to_ieee_author,
)
import asyncio


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--faculty",
        type=str,
        default=None,
        help="Filter to faculty whose name matches (regex).",
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Print only the per-faculty counts, not the details.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Limit the number of papers checked (0 = all).",
    )
    args = parser.parse_args()

    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    # Load faculty
    fac_query = {"deleted_at": None}
    if args.faculty:
        fac_query["name"] = {"$regex": args.faculty, "$options": "i"}

    faculty_list = await db.faculty.find(fac_query).sort("name", 1).to_list(None)
    print(f"Found {len(faculty_list)} faculty\n")

    total_papers = 0
    total_duplicates = 0
    total_clean = 0
    per_faculty = []

    for fac in faculty_list:
        fid = str(fac["_id"])
        fname = fac.get("name", "Unknown")

        papers_cursor = db.publications.find({"faculty_id": fid})
        if args.limit:
            papers_cursor = papers_cursor.limit(args.limit)
        papers = await papers_cursor.to_list(None)

        f_dupes = 0
        f_clean = 0
        duplicate_details = []

        for p in papers:
            total_papers += 1
            authors = p.get("authors") or []
            if not authors:
                f_clean += 1
                total_clean += 1
                continue

            # ---- Run raw author list through the same fuzzy checker ----
            # First, IEEE-format each author to match what the citation
            # formatter would produce, then look for any two entries that
            # the dedup logic considers the same person.
            ieee_list = [_to_ieee_author(a) for a in authors if a]
            ieee_list = [x for x in ieee_list if x]

            # Note: the formatter dedupes, but we want to *find* duplicates
            # BEFORE the formatter removes them. So we count how many
            # entries would be dropped by the fuzzy rule.
            dupes_in_paper = []
            kept = []
            for name in ieee_list:
                clash = next(
                    (k for k in kept if _is_same_author(name, k)),
                    None,
                )
                if clash:
                    dupes_in_paper.append((clash, name))
                else:
                    kept.append(name)

            if dupes_in_paper:
                f_dupes += 1
                total_duplicates += 1
                duplicate_details.append(
                    {
                        "title": p.get("title"),
                        "doi": p.get("doi"),
                        "raw_authors": authors,
                        "ieee_before": ieee_list,
                        "ieee_after": kept,
                        "dropped_pairs": dupes_in_paper,
                    }
                )
            else:
                f_clean += 1
                total_clean += 1

        per_faculty.append(
            {
                "name": fname,
                "id": fid,
                "papers": len(papers),
                "with_dupes": f_dupes,
                "clean": f_clean,
                "details": duplicate_details,
            }
        )

    # ---- Report ----
    print("=" * 78)
    print(f"{'Faculty':<40} {'Papers':>7} {'Dupes':>7} {'Clean':>7}")
    print("=" * 78)
    for row in per_faculty:
        marker = " ⚠️" if row["with_dupes"] else ""
        print(
            f"{row['name'][:38]:<40} "
            f"{row['papers']:>7} "
            f"{row['with_dupes']:>7} "
            f"{row['clean']:>7}{marker}"
        )
    print("=" * 78)
    print(
        f"{'TOTAL':<40} {total_papers:>7} "
        f"{total_duplicates:>7} {total_clean:>7}"
    )
    print()

    if not args.summary:
        for row in per_faculty:
            if not row["details"]:
                continue
            print(f"\n{'─' * 78}")
            print(f"  {row['name']}  ({row['with_dupes']} paper(s) with duplicates)")
            print(f"{'─' * 78}")
            for d in row["details"]:
                print(f"\n  📄 {d['title']}")
                if d["doi"]:
                    print(f"     DOI: {d['doi']}")
                print(f"\n     Raw authors:")
                for a in d["raw_authors"]:
                    print(f"       - {a}")
                print(f"\n     IEEE before dedup:")
                for a in d["ieee_before"]:
                    print(f"       - {a}")
                print(f"\n     IEEE after dedup:")
                for a in d["ieee_after"]:
                    print(f"       - {a}")
                print(f"\n     Dropped pairs:")
                for kept, dropped in d["dropped_pairs"]:
                    print(f"       ✓ kept   {kept}")
                    print(f"       ✗ dropped {dropped}")

    # Exit code: 0 if no duplicates, 2 if any found (useful for CI)
    client.close()
    if total_duplicates > 0:
        print(f"\n⚠️  {total_duplicates} paper(s) had author duplicates.")
        sys.exit(2)
    else:
        print("\n✅ No IEEE author duplicates found across all faculty.")
        sys.exit(0)


if __name__ == "__main__":
    asyncio.run(main())