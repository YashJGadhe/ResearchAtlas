"""
Compare ONLY the papers we tagged as 'orcid' in our DB against
the live papers that ORCID returns — per faculty, per year.

Usage:
    python -m app.scripts.compare_orcid_only
    python -m app.scripts.compare_orcid_only --save
"""

import asyncio
import json
import re
import sys
from collections import defaultdict

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings

YEARS = [2021, 2022, 2023, 2024, 2025, 2026]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def normalize_title(t: str | None) -> str:
    if not t:
        return ""
    t = t.lower()
    t = re.sub(r"&amp;", "&", t)
    t = re.sub(r"[^a-z0-9 ]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def normalize_doi(d: str | None) -> str | None:
    if not d:
        return None
    d = d.lower().strip()
    for p in ("https://doi.org/", "http://doi.org/", "doi:"):
        if d.startswith(p):
            d = d[len(p):]
    return d.strip("/").strip() or None


def paper_key(p: dict) -> str:
    """Stable identity: prefer DOI, fallback to normalized title."""
    doi = normalize_doi(p.get("doi"))
    if doi:
        return f"doi:{doi}"
    return f"title:{normalize_title(p.get('title'))}"


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
async def main():
    save_json = "--save" in sys.argv

    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    import app.core.database as dm
    dm._client = client
    dm._db = db

    from app.services.fetchers import orcid as orcid_fetcher
    from app.core.faculty_order import faculty_sort_key

    faculty_list = await db.faculty.find(
        {"deleted_at": None},
        {"_id": 1, "name": 1, "identifiers": 1},
    ).to_list(None)
    faculty_list.sort(key=lambda f: faculty_sort_key(f.get("name")))

    report = {}

    print("=" * 130)
    print("ORCID-ONLY COMPARISON — Papers tagged 'orcid' in our DB vs Live ORCID")
    print("=" * 130)

    grand_ours = defaultdict(int)
    grand_orcid = defaultdict(int)

    for f in faculty_list:
        name = f.get("name")
        fid = str(f["_id"])
        orcid_id = (f.get("identifiers") or {}).get("orcid_id")

        print()
        print("━" * 130)
        print(f"👤 {name}")
        print(f"   ORCID: {orcid_id or '— not linked —'}")
        print("━" * 130)

        # ---- OUR DB: only papers tagged with "orcid" ----
        our_papers = await db.publications.find(
            {
                "faculty_id": fid,
                "sources": "orcid",       # ← only ORCID-tagged papers
            },
            {"title": 1, "doi": 1, "year": 1, "sources": 1},
        ).to_list(None)

        # ---- LIVE ORCID ----
        orcid_papers = []
        orcid_status = "—"
        orcid_error = None
        if orcid_id:
            try:
                res = await orcid_fetcher.fetch_papers(orcid_id)
                orcid_status = res.get("status", "—")
                orcid_error = res.get("error")
                orcid_papers = res.get("items") or []
            except Exception as e:
                orcid_status = "exception"
                orcid_error = str(e)

        # ---- Year-wise counts ----
        our_by_year = defaultdict(int)
        for p in our_papers:
            y = p.get("year")
            if y:
                our_by_year[int(y)] += 1

        orcid_by_year = defaultdict(int)
        for p in orcid_papers:
            y = p.get("year")
            if y:
                orcid_by_year[int(y)] += 1

        # ---- Print table ----
        print(f"   ORCID status: {orcid_status}"
              + (f"  ({orcid_error})" if orcid_error else ""))
        print()
        print(f"   {'Year':<6} {'Our DB':>8} {'ORCID':>8} {'Diff':>8}")
        print(f"   {'-' * 6} {'-' * 8} {'-' * 8} {'-' * 8}")

        total_ours = 0
        total_orcid = 0
        for y in YEARS:
            o = our_by_year.get(y, 0)
            r = orcid_by_year.get(y, 0)
            total_ours += o
            total_orcid += r
            grand_ours[y] += o
            grand_orcid[y] += r
            diff = o - r
            marker = "  ⚠" if diff < 0 else ("  +" if diff > 0 else "")
            print(f"   {y:<6} {o:>8} {r:>8} {diff:>+8}{marker}")

        # Unknown / other years
        o_unk = sum(c for y, c in our_by_year.items() if y not in YEARS)
        r_unk = sum(c for y, c in orcid_by_year.items() if y not in YEARS)
        if o_unk or r_unk:
            print(f"   {'other':<6} {o_unk:>8} {r_unk:>8} {o_unk - r_unk:>+8}")

        print(f"   {'-' * 6} {'-' * 8} {'-' * 8} {'-' * 8}")
        print(f"   {'TOTAL':<6} {total_ours + o_unk:>8} {total_orcid + r_unk:>8} "
              f"{total_ours - total_orcid:>+8}")

        # ---- Diff details ----
        our_keys = {paper_key(p) for p in our_papers}
        orcid_keys = {paper_key(p) for p in orcid_papers}

        missing = [
            p for p in orcid_papers if paper_key(p) not in our_keys
        ]
        # Extra = tagged orcid in our DB but ORCID doesn't return it
        extra = [
            p for p in our_papers if paper_key(p) not in orcid_keys
        ]

        if missing:
            print()
            print(f"   🔴 In ORCID but NOT tagged 'orcid' in our DB ({len(missing)}):")
            for p in missing[:20]:
                print(f"      [{p.get('year')}] {(p.get('title') or '')[:90]}")
            if len(missing) > 20:
                print(f"      … and {len(missing) - 20} more")

        if extra:
            print()
            print(f"   🟡 Tagged 'orcid' in our DB but NOT returned by ORCID ({len(extra)}):")
            for p in extra[:20]:
                print(f"      [{p.get('year')}] {(p.get('title') or '')[:90]}")
            if len(extra) > 20:
                print(f"      … and {len(extra) - 20} more")

        # Save
        report[name] = {
            "orcid_id": orcid_id,
            "orcid_status": orcid_status,
            "orcid_error": orcid_error,
            "our_orcid_tagged_total": len(our_papers),
            "orcid_live_total": len(orcid_papers),
            "our_by_year": dict(our_by_year),
            "orcid_by_year": dict(orcid_by_year),
            "missing": [
                {"title": p.get("title"), "year": p.get("year"), "doi": p.get("doi")}
                for p in missing
            ],
            "extra": [
                {"title": p.get("title"), "year": p.get("year"), "doi": p.get("doi")}
                for p in extra
            ],
        }

    # ---- Grand total ----
    print()
    print("=" * 130)
    print("GRAND TOTAL — ACROSS ALL FACULTY")
    print("=" * 130)
    print(f"   {'Year':<6} {'Our DB':>8} {'ORCID':>8} {'Diff':>8}")
    print(f"   {'-' * 6} {'-' * 8} {'-' * 8} {'-' * 8}")

    t_o = 0
    t_r = 0
    for y in YEARS:
        o = grand_ours.get(y, 0)
        r = grand_orcid.get(y, 0)
        t_o += o
        t_r += r
        diff = o - r
        marker = "  ⚠" if diff < 0 else ("  +" if diff > 0 else "")
        print(f"   {y:<6} {o:>8} {r:>8} {diff:>+8}{marker}")

    print(f"   {'-' * 6} {'-' * 8} {'-' * 8} {'-' * 8}")
    print(f"   {'TOTAL':<6} {t_o:>8} {t_r:>8} {t_o - t_r:>+8}")

    if save_json:
        with open("orcid_only_comparison.json", "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, default=str, ensure_ascii=False)
        print(f"\n📄 Full report saved to: orcid_only_comparison.json")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())