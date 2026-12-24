"""
Fix duplicate author names in existing papers.
Runs the same dedup logic used by papers_service on every paper doc.
"""

import asyncio
import re

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings


def normalize_author(a):
    if not a:
        return ""
    s = str(a).strip()
    has_comma = "," in s
    s = re.sub(r"[.,]", " ", s.lower())
    s = re.sub(r"\s+", " ", s).strip()

    if has_comma:
        parts = [p.strip() for p in str(a).split(",", 1)]
        last = re.sub(r"[^a-z ]", "", parts[0].lower()).strip()
        first = re.sub(r"[^a-z ]", "", parts[1].lower()).strip() if len(parts) > 1 else ""
        return f"{last} {first}".strip()

    tokens = s.split()
    if len(tokens) >= 2:
        return f"{tokens[-1]} {' '.join(tokens[:-1])}".strip()
    return s


def dedup_authors(authors):
    seen = set()
    out = []
    for a in authors or []:
        if not a:
            continue
        k = normalize_author(a)
        if not k or k in seen:
            continue
        seen.add(k)
        out.append(a)
    return out


async def main():
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    total = 0
    changed = 0

    cursor = db.publications.find(
        {"authors": {"$exists": True, "$ne": []}},
        {"_id": 1, "authors": 1, "contributors": 1},
    )

    async for p in cursor:
        total += 1
        old_a = p.get("authors") or []
        old_c = p.get("contributors") or []
        new_a = dedup_authors(old_a)
        new_c = dedup_authors(old_c)

        if new_a != old_a or new_c != old_c:
            await db.publications.update_one(
                {"_id": p["_id"]},
                {"$set": {"authors": new_a, "contributors": new_c}},
            )
            changed += 1
            if changed <= 5:
                print(f"  Fixed: {new_a[:3]}... (was {len(old_a)} → {len(new_a)})")

    print(f"\n✅ Scanned {total} papers, updated {changed}")
    client.close()


if __name__ == "__main__":
    asyncio.run(main())