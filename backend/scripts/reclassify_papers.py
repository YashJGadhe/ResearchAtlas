"""
One-time script: reclassify joint authorship on every stored paper.

Run this AFTER updating joint_detector.py or adding new faculty —
it does NOT hit external APIs, just reads authors from the DB and
recomputes is_internal_joint / is_external_joint / is_single_author.

Usage:
    python reclassify_papers.py
"""

import asyncio
from collections import Counter

from app.core.database import connect_to_mongo, close_mongo_connection
from app.services.papers_service import reclassify_all_papers
from app.core.database import get_collection


async def main():
    await connect_to_mongo()

    print("⏳ Reclassifying all papers...")
    result = await reclassify_all_papers()
    print(f"✅ Done: {result['total']} scanned, {result['changed']} updated")

    # Print a breakdown by category
    print("\n📊 Category breakdown:")
    docs = await get_collection("publications").find(
        {}, {"is_internal_joint": 1, "is_external_joint": 1, "is_single_author": 1}
    ).to_list(length=None)

    cats = Counter()
    for d in docs:
        if d.get("is_single_author"):
            cats["single"] += 1
        elif d.get("is_internal_joint"):
            cats["internal"] += 1
        elif d.get("is_external_joint"):
            cats["external"] += 1
        else:
            cats["unknown"] += 1

    for k, v in cats.items():
        print(f"  {k:10s}: {v}")

    await close_mongo_connection()


if __name__ == "__main__":
    asyncio.run(main())