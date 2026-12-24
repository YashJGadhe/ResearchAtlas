"""
Fix-up script:
  1. Restore 'Shweta V. Bondre' to the cervical cancer paper (was
     incorrectly dropped by the earlier cleanup).
  2. Remove remaining GS-junk author entries from 3 papers that the
     earlier cleanup missed (because it compared raw strings instead
     of IEEE-formatted strings).

Dry run by default. Use --apply to write.
"""

import argparse
import asyncio
import sys

from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId

from app.core.config import settings
from app.services.ieee_export_service import (
    _to_ieee_author,
    _is_same_author,
)


# ---- Target papers (hardcoded by DOI, easier to reason about) ----

FIXES = [
    # (DOI, action, payload)
    {
        "doi": "10.11591/ijai.v14.i1.pp298-306",
        "action": "insert_after",
        "after": "Vipin D. Bondre",
        "entry": "Shweta V. Bondre",
        "reason": "Restore author incorrectly removed",
    },
    {
        "doi": "10.1109/ICCPCT61902.2024.10672972",
        "action": "remove_dupes",
        "reason": "Remove GS-junk 'Siddharth Wankhede, C.' (dup of C. Wankhede)",
    },
    {
        "doi": "10.1016/B978-0-323-95439-6.00020-X",
        "action": "remove_dupes",
        "reason": "Remove GS-junk 'SM Qaisar' (dup of Mian Qaisar, S.)",
    },
    {
        "doi": "10.1371/journal.pone.0293610",
        "action": "remove_dupes",
        "reason": "Remove GS-junk 'Mian Qaisar, Saeed' + 'Plawiak, Pawel'",
    },
]


def _dedupe_ieee(authors: list[str]) -> tuple[list[str], list[dict]]:
    """
    Same dedup rule as verify script: format to IEEE, then drop
    subsequent entries that fuzzy-match an earlier kept entry.
    """
    clean_raw: list[str] = []
    ieee_kept: list[str] = []
    removed: list[dict] = []

    for a in authors:
        if not a:
            continue
        ieee = _to_ieee_author(a)
        if not ieee:
            continue
        clash = next((k for k in ieee_kept if _is_same_author(ieee, k)), None)
        if clash:
            removed.append({"dropped": a, "kept_ieee": clash})
            continue
        clean_raw.append(a)
        ieee_kept.append(ieee)

    return clean_raw, removed


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    print(f"{'APPLYING' if args.apply else 'DRY RUN'}\n")

    for fix in FIXES:
        doi = fix["doi"]
        paper = await db.publications.find_one({"doi": doi})
        if not paper:
            print(f"❌ Paper not found: {doi}")
            continue

        print("=" * 76)
        print(f"📄 {paper.get('title', '')[:70]}")
        print(f"   DOI: {doi}")
        print(f"   Reason: {fix['reason']}")

        before = paper.get("authors") or []

        # ---- Apply fix ----
        if fix["action"] == "insert_after":
            after = list(before)
            try:
                idx = after.index(fix["after"])
                if fix["entry"] not in after:
                    after.insert(idx + 1, fix["entry"])
            except ValueError:
                print(f"   ⚠️  anchor {fix['after']!r} not found — skipping insert")
                after = list(before)

        elif fix["action"] == "remove_dupes":
            after, removed = _dedupe_ieee(before)
            if removed:
                print(f"   Will remove:")
                for r in removed:
                    print(f"     ✗ {r['dropped']!r}  (dup of {r['kept_ieee']!r})")
            else:
                print("   ℹ️  no duplicates found — already clean")

        else:
            print(f"   ❌ unknown action: {fix['action']}")
            continue

        print(f"\n   BEFORE: {before}")
        print(f"   AFTER:  {after}\n")

        if args.apply and before != after:
            await db.publications.update_one(
                {"_id": paper["_id"]},
                {"$set": {"authors": after}},
            )
            print(f"   ✅ Updated\n")

    if not args.apply:
        print("⚠️  DRY RUN — no changes written. Re-run with --apply.")
    else:
        print("✅ Done.")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())