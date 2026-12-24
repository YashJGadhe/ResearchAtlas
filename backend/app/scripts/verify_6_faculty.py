"""
Verify metrics + papers for 6 specific faculty.

Compares:
    1. Faculty metrics stored (faculty_metrics)
    2. Papers stored (publications)
    3. Live fetcher results (real-time)
"""

import asyncio
import json

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings

TARGET_NAMES = [
    "mangala",
    "aditya turankar",
    "apeksha",
    "girish",
    "prasad lokulwar",
    "sarika khandelwal",
]


async def main():
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    # Monkey-patch DB module so fetchers/services can access it
    import app.core.database as dm
    dm._client = client
    dm._db = db

    from app.services.fetchers import google_scholar as gs
    from app.services.fetchers import scopus as sc
    from app.services.fetchers import wos as wos
    from app.services.fetchers import orcid as orcid

    print("=" * 110)
    print("FACULTY DATA VERIFICATION")
    print("=" * 110)

    for name_query in TARGET_NAMES:
        faculty = await db.faculty.find_one(
            {"name": {"$regex": name_query, "$options": "i"}, "deleted_at": None}
        )
        if not faculty:
            print(f"\n❌ Faculty not found: {name_query}")
            continue

        fid = str(faculty["_id"])
        name = faculty.get("name")
        ids = faculty.get("identifiers") or {}

        print(f"\n{'━' * 110}")
        print(f"👤 {name}")
        print(f"   ID: {fid}")
        print(f"{'━' * 110}")

        # ---- 1. Stored metrics ----
        metrics = await db.faculty_metrics.find_one({"faculty_id": fid}, {"_id": 0})
        if metrics:
            gs_m = metrics.get("google_scholar") or {}
            sc_m = metrics.get("scopus") or {}
            wos_m = metrics.get("wos") or {}
            print(f"\n📊 STORED METRICS (what /faculty shows):")
            print(f"   Last fetched: {metrics.get('last_fetched')}")
            print(f"   GS:     papers={gs_m.get('paper_count'):>4}  cites={gs_m.get('citation_count'):>5}  h={gs_m.get('h_index'):>2}  status={gs_m.get('status')}")
            print(f"   Scopus: papers={sc_m.get('paper_count'):>4}  cites={sc_m.get('citation_count'):>5}  h={sc_m.get('h_index'):>2}  status={sc_m.get('status')}")
            print(f"   WoS:    papers={wos_m.get('paper_count'):>4}  cites={wos_m.get('citation_count'):>5}  h={wos_m.get('h_index'):>2}  status={wos_m.get('status')}")

            # ---- Previous (for delta) ----
            prev = metrics.get("previous") or {}
            if prev:
                prev_gs = prev.get("google_scholar") or {}
                prev_sc = prev.get("scopus") or {}
                prev_wos = prev.get("wos") or {}
                print(f"\n   ⬅ Previous snapshot (for deltas):")
                print(f"   GS:     papers={prev_gs.get('paper_count')}  cites={prev_gs.get('citation_count')}")
                print(f"   Scopus: papers={prev_sc.get('paper_count')}  cites={prev_sc.get('citation_count')}")
                print(f"   WoS:    papers={prev_wos.get('paper_count')}  cites={prev_wos.get('citation_count')}")
        else:
            print(f"\n📊 STORED METRICS: ⚠️  none — never fetched")

        # ---- 2. Stored papers ----
        total_pubs = await db.publications.count_documents({"faculty_id": fid})
        gs_pubs = await db.publications.count_documents({"faculty_id": fid, "sources": "google_scholar"})
        sc_pubs = await db.publications.count_documents({"faculty_id": fid, "sources": "scopus"})
        wos_pubs = await db.publications.count_documents({"faculty_id": fid, "sources": "wos"})
        orcid_pubs = await db.publications.count_documents({"faculty_id": fid, "sources": "orcid"})
        print(f"\n📄 STORED PAPERS (what /papers shows):")
        print(f"   Total:        {total_pubs}")
        print(f"   Via GS:       {gs_pubs}")
        print(f"   Via Scopus:   {sc_pubs}")
        print(f"   Via WoS:      {wos_pubs}")
        print(f"   Via ORCID:    {orcid_pubs}")

        # ---- 3. Live fetch ----
        print(f"\n🌐 LIVE FETCH (real-time from sources):")

        # GS
        gs_id = ids.get("google_scholar_id")
        if gs_id:
            try:
                r = await gs.fetch_metrics(gs_id)
                print(f"   GS:     papers={r.get('paper_count'):>4}  cites={r.get('citation_count'):>5}  h={r.get('h_index'):>2}  status={r.get('status')}")
            except Exception as e:
                print(f"   GS:     ❌ {e}")
        else:
            print(f"   GS:     ⚠️  no GS ID")

        # Scopus
        sc_id = ids.get("scopus_author_id")
        if sc_id:
            try:
                r = await sc.fetch_metrics(sc_id)
                print(f"   Scopus: papers={r.get('paper_count'):>4}  cites={r.get('citation_count'):>5}  h={r.get('h_index'):>2}  status={r.get('status')}")
            except Exception as e:
                print(f"   Scopus: ❌ {e}")
        else:
            print(f"   Scopus: ⚠️  no Scopus ID")

        # WoS
        wos_id = ids.get("wos_author_id")
        orcid_id = ids.get("orcid_id")
        if wos_id or orcid_id:
            try:
                r = await wos.fetch_metrics(wos_id, orcid_id)
                print(f"   WoS:    papers={r.get('paper_count'):>4}  cites={r.get('citation_count'):>5}  h={r.get('h_index'):>2}  status={r.get('status')}")
            except Exception as e:
                print(f"   WoS:    ❌ {e}")
        else:
            print(f"   WoS:    ⚠️  no WoS ID or ORCID")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())