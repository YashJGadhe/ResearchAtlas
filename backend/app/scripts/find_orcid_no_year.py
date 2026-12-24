# Save as app/scripts/find_orcid_no_year.py
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings

async def main():
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    faculties = await db.faculty.find(
        {"deleted_at": None}, {"name": 1}
    ).sort("name", 1).to_list(None)

    print(f"{'Faculty':<40} {'With year':>10} {'No year':>10} {'Total':>8}")
    print("-" * 72)

    grand_year = 0
    grand_noyear = 0
    for f in faculties:
        fid = str(f["_id"])
        with_year = await db.publications.count_documents(
            {"faculty_id": fid, "sources": "orcid",
             "year": {"$ne": None, "$gt": 1900}}
        )
        no_year = await db.publications.count_documents(
            {"faculty_id": fid, "sources": "orcid",
             "$or": [{"year": None}, {"year": {"$lte": 1900}}]}
        )
        total = with_year + no_year
        grand_year += with_year
        grand_noyear += no_year
        print(f"{f.get('name', '?'):<40} {with_year:>10} {no_year:>10} {total:>8}")

    print("-" * 72)
    print(f"{'TOTAL':<40} {grand_year:>10} {grand_noyear:>10} {grand_year + grand_noyear:>8}")

    client.close()

if __name__ == "__main__":
    asyncio.run(main())