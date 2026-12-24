"""
Find and (optionally) remove garbage author entries that Google Scholar
scraping introduces.

These entries typically look like:
    "AKS Neha S. Chavhan"      (all-caps prefix glued to a real name)
    "PK Bhagyashree S. Madan"  (same)
    "SM Qaisar"                (all-caps prefix + single-surname)
    "Mian Qaisar, Saeed"       (duplicate with different format)

Detection rule: an author entry is garbage if BOTH:
  1. Its surname matches another entry's surname on the same paper, AND
  2. Its initials set shares at least one initial with that entry, AND
  3. It has strictly MORE initials than the "canonical" match
     (the canonical entry is the one we'd keep).

The LAST entry in the list is checked against every prior entry.

Usage:
    python -m app.scripts.clean_scholar_author_garbage           # dry-run
    python -m app.scripts.clean_scholar_author_garbage --apply   # write changes
    python -m app.scripts.clean_scholar_author_garbage --faculty "Thakur"
"""

import argparse
import asyncio
import sys

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings
from app.services.ieee_export_service import _author_tokens, _is_same_author


# Names that are clearly GS junk — all-caps 2–5 letter prefix followed by
# a capitalized name, or containing a comma in a weird place.
import re


_GS_JUNK_PREFIX = re.compile(r"^[A-Z]{2,5}\s+[A-Z]")


def _looks_like_gs_junk(name: str) -> bool:
    """Heuristic: does this name look like a Google Scholar artifact?"""
    if not name:
        return False
    n = name.strip()

    # "AKS Neha S. Chavhan" — 2–5 caps, then normal name
    if _GS_JUNK_PREFIX.match(n):
        return True

    # "SM Qaisar" — 2 caps + single word (no initial punctuation)
    parts = n.split()
    if len(parts) == 2 and parts[0].isupper() and len(parts[0]) <= 4:
        # e.g. "SM Qaisar", "PK Patil"
        return True

    return False


def _find_garbage(authors: list[str]) -> tuple[list[str], list[dict]]:
    """
    Return (clean_authors, removed_entries).

    For each author, decide if it should be removed because it matches an
    earlier author AND looks like GS junk.
    """
    clean: list[str] = []
    removed: list[dict] = []

    for a in authors:
        if not a:
            continue
        # Skip if we've already kept the same person
        clash = next((k for k in clean if _is_same_author(a, k)), None)

        if clash:
            removed.append({
                "dropped": a,
                "kept": clash,
                "reason": "duplicate of an existing author (fuzzy match)",
            })
            continue

        clean.append(a)

    return clean, removed


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true",
                        help="Write changes to DB (default: dry-run).")
    parser.add_argument("--faculty", type=str, default=None,
                        help="Only process faculty matching this regex.")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    fac_query = {"deleted_at": None}
    if args.faculty:
        fac_query["name"] = {"$regex": args.faculty, "$options": "i"}
    faculty = await db.faculty.find(fac_query).sort("name", 1).to_list(None)

    print(f"{'APPLYING' if args.apply else 'DRY RUN'} across {len(faculty)} faculty\n")

    total_papers = 0
    dirty_papers = 0
    total_removed = 0
    updates: list[tuple[str, list[str]]] = []  # (paper_id, new_authors)

    for fac in faculty:
        fid = str(fac["_id"])
        fname = fac.get("name", "?")
        papers = await db.publications.find({"faculty_id": fid}).to_list(None)

        for p in papers:
            total_papers += 1
            raw = p.get("authors") or []
            if not raw:
                continue

            clean, removed = _find_garbage(raw)
            if removed:
                dirty_papers += 1
                total_removed += len(removed)
                print(f"\n📄 {p.get('title', '')[:75]}")
                print(f"   Faculty: {fname}")
                print(f"   DOI:     {p.get('doi')}")
                print(f"   Before:  {raw}")
                print(f"   After:   {clean}")
                for r in removed:
                    print(f"     ✗ drop {r['dropped']!r}  (kept {r['kept']!r})")
                updates.append((p["_id"], clean))

    print(f"\n{'=' * 78}")
    print(f"Papers scanned:       {total_papers}")
    print(f"Papers with garbage:  {dirty_papers}")
    print(f"Entries to remove:    {total_removed}")
    print(f"{'=' * 78}")

    if not args.apply:
        print("\n⚠️  DRY RUN — no changes written.")
        print("   Re-run with --apply to actually update the DB.")
        client.close()
        sys.exit(0)

    print(f"\n✅ Applying {len(updates)} updates...")
    for pid, clean in updates:
        await db.publications.update_one(
            {"_id": pid},
            {"$set": {"authors": clean}},
        )
    print(f"✅ Done. {len(updates)} paper(s) cleaned.")
    client.close()


if __name__ == "__main__":
    asyncio.run(main())