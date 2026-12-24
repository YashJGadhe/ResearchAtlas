import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings


async def main():
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    # Monkey-patch the global DB module so get_collection() works
    import app.core.database as db_module
    db_module._client = client
    db_module._db = db

    from app.services.aggregator import aggregate_for_faculty  # adjust name if needed

    faculty = await db.faculty.find({"deleted_at": None}).to_list(None)
    print(f"Checking WoS for {len(faculty)} faculty...\n")
    print(f"{'Name':<40} {'WoS ID':<22} Result")
    print("-" * 90)

    missing = []
    for f in faculty:
        name = f.get("name", "")
        ids = f.get("identifiers") or {}
        wos_id = ids.get("wos_author_id")

        if not wos_id:
            print(f"{name[:38]:<40} {'—':<22} No WoS author ID")
            missing.append(name)
            continue

        try:
            # This calls the aggregator which fetches live from WoS
            result = await aggregate_for_faculty(str(f["_id"]))
            wos = (result or {}).get("wos") or {}
            papers = wos.get("papers") or 0
            if papers > 0:
                print(f"{name[:38]:<40} {str(wos_id):<22} ✅ {papers} papers")
            else:
                print(f"{name[:38]:<40} {str(wos_id):<22} ⚠️  0 papers returned")
                missing.append(name)
        except Exception as e:
            print(f"{name[:38]:<40} {str(wos_id):<22} ❌ ERROR: {e}")
            missing.append(name)

    print()
    print(f"Missing/failed WoS: {len(missing)}")
    for n in missing:
        print(f"  • {n}")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())