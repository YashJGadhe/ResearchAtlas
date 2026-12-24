import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import asyncio
from pymongo import MongoClient

from app.services.fetchers import wos as wos_fetcher


async def main():
    c = MongoClient("mongodb://localhost:27017")
    db = c["research_atlas"]

    faculty = list(db.faculty.find({"deleted_at": None}).sort("name", 1))
    print(f"Checking WoS for {len(faculty)} faculty...\n")
    print(f"{'Name':<40} {'WoS ID':<22} Result")
    print("-" * 95)

    missing = []
    for f in faculty:
        name = f.get("name", "")
        ids = f.get("identifiers") or {}
        wos_id = ids.get("wos_author_id")

        if not wos_id:
            print(f"{name[:38]:<40} {'—':<22} No WoS author ID")
            missing.append((name, "no ID"))
            continue

        try:
            result = await wos_fetcher.fetch_metrics(wos_id)
            if result is None:
                print(f"{name[:38]:<40} {str(wos_id):<22} ⚠️  null result")
                missing.append((name, "null result"))
            else:
                docs = result.get("documents") or result.get("papers") or 0
                cites = result.get("citations") or 0
                print(f"{name[:38]:<40} {str(wos_id):<22} ✅ docs={docs}, cites={cites}")
        except Exception as e:
            print(f"{name[:38]:<40} {str(wos_id):<22} ❌ {type(e).__name__}: {e}")
            missing.append((name, str(e)))

    print()
    print(f"Failed: {len(missing)}")
    for n, r in missing:
        print(f"  • {n}  — {r}")


asyncio.run(main())