"""
System-wide author deduplication.

Applies the normalized-author dedup (Mode A: surname + first initial)
to every paper in the DB. Reports any changes.

Also generates an audit log of same-surname-different-initial cases
so admins can review potential false negatives.
"""

import asyncio
import re
from collections import defaultdict

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings


def _is_initials(s: str) -> bool:
    if not s:
        return False
    clean = re.sub(r"[^A-Za-z]", "", s)
    if not clean or len(clean) > 3:
        return False
    return clean.isupper() or len(clean) == 1


def _normalize_author_key(a: str | None) -> str:
    if not a:
        return ""
    raw = str(a).strip()
    if not raw:
        return ""

    if "," in raw:
        parts = [p.strip() for p in raw.split(",", 1)]
        last, first = parts[0], (parts[1] if len(parts) > 1 else "")
    else:
        tokens = raw.split()
        if len(tokens) == 1:
            return re.sub(r"[^a-z]", "", tokens[0].lower())
        last_token = tokens[-1]
        if _is_initials(last_token):
            last = tokens[0]
            first = " ".join(tokens[1:])
        else:
            last = tokens[-1]
            first = " ".join(tokens[:-1])

    last_clean = re.sub(r"[^a-z]", "", last.lower())
    if not last_clean:
        return ""
    first_clean = re.sub(r"[^a-z ]", " ", first.lower()).strip()
    tokens = [t for t in first_clean.split() if t]
    if not tokens:
        return last_clean
    return f"{last_clean} {tokens[0][0]}"


def _surname_only(a: str | None) -> str:
    """Return just the normalized surname — used for the audit report."""
    key = _normalize_author_key(a)
    return key.split()[0] if key else ""


def _dedup_authors(authors: list[str]) -> tuple[list[str], int]:
    """Return (deduped_list, dropped_count)."""
    seen = set()
    out = []
    for a in authors or []:
        if not a:
            continue
        key = _normalize_author_key(a)
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(a)
    return out, (len(authors) - len(out))


async def main():
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    total = 0
    changed = 0
    total_dropped = 0

    # Track same-surname-different-initial across all papers (audit)
    surname_groups: dict[str, set[str]] = defaultdict(set)

    cursor = db.publications.find(
        {"authors": {"$exists": True, "$ne": []}},
        {"_id": 1, "title": 1, "authors": 1, "contributors": 1},
    )

    async for p in cursor:
        total += 1
        old_a = p.get("authors") or []
        old_c = p.get("contributors") or []

        # Build audit info
        for a in old_a + old_c:
            surname = _surname_only(a)
            if surname:
                surname_groups[surname].add(a)

        new_a, dropped_a = _dedup_authors(old_a)
        new_c, dropped_c = _dedup_authors(old_c)

        if new_a != old_a or new_c != old_c:
            await db.publications.update_one(
                {"_id": p["_id"]},
                {"$set": {"authors": new_a, "contributors": new_c}},
            )
            changed += 1
            total_dropped += (dropped_a + dropped_c)

            if changed <= 10:
                print(f"  [{dropped_a + dropped_c} dropped] {p.get('title', '')[:70]}")

    print(f"\n✅ Scanned {total} papers")
    print(f"   Updated {changed} papers")
    print(f"   Dropped {total_dropped} duplicate author entries")

    # ---- Audit: same surname, different first initial ----
    print(f"\n📋 Audit — surnames appearing with multiple first initials:")
    print("   (Review these: they may be different people, or the same person")
    print("    with inconsistent name formatting across sources.)\n")

    suspicious_count = 0
    for surname, entries in sorted(surname_groups.items()):
        if len(entries) < 2:
            continue
        # Group by first initial
        initials: dict[str, list[str]] = defaultdict(list)
        for e in entries:
            key = _normalize_author_key(e)
            if not key:
                continue
            parts = key.split()
            if len(parts) >= 2:
                initials[parts[1]].append(e)

        if len(initials) >= 2:
            suspicious_count += 1
            print(f"   • {surname}:")
            for ini, names in sorted(initials.items()):
                for n in names:
                    print(f"       [{ini}] {n}")

    print(f"\n   {suspicious_count} surnames flagged for review.")
    client.close()


if __name__ == "__main__":
    asyncio.run(main())