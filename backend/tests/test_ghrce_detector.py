"""
Test GHRCE detection with various affiliation variants + the real DOI.
"""

import asyncio

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings
from app.services.fetchers import crossref, openalex
from app.services.affiliation_merger import merge_author_data
from app.services.faculty_matcher import build_orcid_index, match_authors
from app.services.ghrce_detector import (
    annotate_authors_with_ghrce,
    classify_paper_category,
    is_ghrce_affiliation,
)


DOI = "10.54105/ijpmh.D1071.05040525"


# ----------------------------------------------------------------------
# Variant detection test
# ----------------------------------------------------------------------
VARIANTS = [
    "G.H. Raisoni College of Engineering",
    "G H Raisoni College of Engineering, Nagpur",
    "GHRCE",
    "GHRCE Nagpur",
    "Raisoni College of Engineering",
    "Raisoni College",
    "G H Raisoni Coll Engn, Nagpur",
    "GH Raisoni College of Engineering, Pune",
    "UG Student, G H Raisoni College of Engineering, Nagpur (Maharashtra), India.",
    "Assistant Professor, G H Raisoni College of Engineering, Nagpur (Maharashtra), India.",
    # Negatives — should NOT match
    "IIT Bombay",
    "Symbiosis Institute of Technology, Pune",
    "University of Pune",
    "Vishwakarma Institute",
    "",
    None,
]


async def main():
    print("=" * 70)
    print("GHRCE VARIANT DETECTION TEST")
    print("=" * 70)

    for v in VARIANTS:
        ok, variant = is_ghrce_affiliation(v)
        marker = "✅" if ok else "❌"
        display = (v or "(empty)")[:60]
        print(f"  {marker}  {display:62s}  → {variant or ''}")


async def test_real_paper():
    print("\n" + "=" * 70)
    print("REAL PAPER TEST")
    print("=" * 70)

    cr, oa = await asyncio.gather(
        crossref.fetch_affiliations(DOI),
        openalex.fetch_affiliations(DOI),
    )
    merged = merge_author_data(crossref_result=cr, openalex_result=oa)

    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]
    faculty_list = await db.faculty.find({"deleted_at": None}).to_list(None)
    client.close()

    index = build_orcid_index(faculty_list)
    matched = match_authors(merged, index)
    annotated = annotate_authors_with_ghrce(matched)

    for a in annotated:
        internal_marker = "🏫" if a["is_internal"] else "🌐"
        ghrce_marker = "✅" if a["affiliation_is_ghrce"] else "❌"
        print(f"\n{internal_marker} {a['name']}")
        print(f"   ORCID: {a.get('orcid') or '(none)'}")
        print(f"   Internal faculty: {a['is_internal']}")
        print(f"   GHRCE affiliation: {ghrce_marker}")
        for aff in a.get("affiliations") or []:
            print(f"      Affiliation: {aff.get('name')}")

    category = classify_paper_category(annotated)
    print(f"\n📄 Paper category: {category}")


if __name__ == "__main__":
    asyncio.run(main())
    asyncio.run(test_real_paper())