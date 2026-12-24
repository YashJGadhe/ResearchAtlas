import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings


async def main():
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    # Find Mangala
    f = await db.faculty.find_one({"name": {"$regex": "mangala", "$options": "i"}})
    if not f:
        print("Faculty not found")
        return

    fid = str(f["_id"])
    print(f"Faculty: {f['name']} ({fid})")
    print()

    total = await db.publications.count_documents({"faculty_id": fid})
    gs = await db.publications.count_documents(
        {"faculty_id": fid, "sources": "google_scholar"}
    )
    orcid = await db.publications.count_documents(
        {"faculty_id": fid, "sources": "orcid"}
    )
    scopus = await db.publications.count_documents(
        {"faculty_id": fid, "sources": "scopus"}
    )
    wos = await db.publications.count_documents(
        {"faculty_id": fid, "sources": "wos"}
    )

    print(f"Total stored:       {total}")
    print(f"  with GS source:   {gs}")
    print(f"  with ORCID source:{orcid}")
    print(f"  with Scopus:      {scopus}")
    print(f"  with WoS:         {wos}")
    print()

    # Papers with only GS source (not shared with any other)
    only_gs = await db.publications.count_documents({
        "faculty_id": fid,
        "sources": {"$all": ["google_scholar"], "$size": 1},
    })
    print(f"Only-GS papers:     {only_gs}")

    # Metadata quality
    no_doi = await db.publications.count_documents({
        "faculty_id": fid,
        "doi": None,
    })
    no_year = await db.publications.count_documents({
        "faculty_id": fid,
        "year": None,
    })
    print(f"Missing DOI:        {no_doi}")
    print(f"Missing year:       {no_year}")

    # Sample — check for duplicates
    pipeline = [
        {"$match": {"faculty_id": fid}},
        {"$group": {
            "_id": {"$toLower": "$title"},
            "count": {"$sum": 1},
        }},
        {"$match": {"count": {"$gt": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 5},
    ]
    print()
    print("Possible duplicate titles:")
    async for doc in db.publications.aggregate(pipeline):
        print(f"  x{doc['count']}  {doc['_id'][:80]}")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())