"""
Compare ORCID papers against our stored papers, per faculty, per year.

Usage:
    python -m app.scripts.compare_orcid_vs_db
    python -m app.scripts.compare_orcid_vs_db --save  # also write JSON output
"""

import asyncio
import json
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
    import re
    t = t.lower()
    t = re.sub(r"&amp;", "&", t)              # HTML entities
    t = re.sub(r"[^a-z0-9 ]", " ", t)         # strip punctuation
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

    # Load faculty in the canonical order
    from app.core.faculty_order import faculty_sort_key

    faculty_cursor = db.faculty.find(
        {"deleted_at": None},
        {"_id": 1, "name": 1, "identifiers": 1},
    )
    faculty_list = await faculty_cursor.to_list(None)
    faculty_list.sort(key=lambda f: faculty_sort_key(f.get("name")))

    report = {}

    print("=" * 130)
    print("ORCID vs RESEARCH ATLAS — YEAR-WISE PAPER COUNT COMPARISON")
    print("=" * 130)

    for f in faculty_list:
        name = f.get("name")
        fid = str(f["_id"])
        orcid_id = (f.get("identifiers") or {}).get("orcid_id")

        print()
        print("━" * 130)
        print(f"👤 {name}")
        print(f"   ORCID: {orcid_id or '— not linked —'}")
        print("━" * 130)

        # Get our papers for this faculty
        our_papers = await db.publications.find(
            {"faculty_id": fid},
            {"title": 1, "doi": 1, "year": 1, "sources": 1},
        ).to_list(None)

        # Get ORCID papers (live)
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

        # Year-wise counts
        our_by_year = defaultdict(int)
        for p in our_papers:
            if p.get("year"):
                our_by_year[int(p["year"])] += 1

        orcid_by_year = defaultdict(int)
        for p in orcid_papers:
            if p.get("year"):
                orcid_by_year[int(p["year"])] += 1

        # Print table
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
            diff = o - r
            marker = "  ⚠" if diff < 0 else ("  +" if diff > 0 else "")
            print(f"   {y:<6} {o:>8} {r:>8} {diff:>+8}{marker}")

        # Unknown year
        o_unk = sum(c for y, c in our_by_year.items() if y not in YEARS)
        r_unk = sum(c for y, c in orcid_by_year.items() if y not in YEARS)
        if o_unk or r_unk:
            print(f"   {'other':<6} {o_unk:>8} {r_unk:>8} {o_unk - r_unk:>+8}")

        # Total
        print(f"   {'-' * 6} {'-' * 8} {'-' * 8} {'-' * 8}")
        print(f"   {'TOTAL':<6} {total_ours + o_unk:>8} {total_orcid + r_unk:>8} "
              f"{total_ours - total_orcid:>+8}")

        # ---- Diff details: papers in ORCID but not in our DB ----
        our_keys = {paper_key(p) for p in our_papers}
        orcid_keys = {paper_key(p) for p in orcid_papers}

        missing = [
            p for p in orcid_papers if paper_key(p) not in our_keys
        ]
        extra = [
            p for p in our_papers if paper_key(p) not in orcid_keys
        ]

        # Filter extra to only those tagged with ORCID source
        extra_orcid = [
            p for p in extra if "orcid" in (p.get("sources") or [])
        ]

        if missing:
            print()
            print(f"   🔴 In ORCID but NOT in our DB ({len(missing)}):")
            for p in missing[:15]:
                print(f"      [{p.get('year')}] {(p.get('title') or '')[:90]}")
            if len(missing) > 15:
                print(f"      … and {len(missing) - 15} more")

        if extra_orcid:
            print()
            print(f"   🟡 Tagged 'orcid' in our DB but NOT returned by ORCID "
                  f"({len(extra_orcid)}):")
            for p in extra_orcid[:15]:
                print(f"      [{p.get('year')}] {(p.get('title') or '')[:90]}")
            if len(extra_orcid) > 15:
                print(f"      … and {len(extra_orcid) - 15} more")

        # Save to report
        report[name] = {
            "orcid_id": orcid_id,
            "orcid_status": orcid_status,
            "orcid_error": orcid_error,
            "our_total": len(our_papers),
            "orcid_total": len(orcid_papers),
            "our_by_year": dict(our_by_year),
            "orcid_by_year": dict(orcid_by_year),
            "missing_from_db": [
                {"title": p.get("title"), "year": p.get("year"),
                 "doi": p.get("doi")}
                for p in missing
            ],
            "extra_orcid_tagged": [
                {"title": p.get("title"), "year": p.get("year"),
                 "doi": p.get("doi"), "sources": p.get("sources")}
                for p in extra_orcid
            ],
        }

    # ---- Grand total row ----
    print()
    print("=" * 130)
    print("GRAND TOTAL ACROSS ALL FACULTY")
    print("=" * 130)
    print(f"   {'Year':<6} {'Our DB':>8} {'ORCID':>8} {'Diff':>8}")
    print(f"   {'-' * 6} {'-' * 8} {'-' * 8} {'-' * 8}")

    grand_ours = defaultdict(int)
    grand_orcid = defaultdict(int)
    for r in report.values():
        for y, c in r["our_by_year"].items():
            grand_ours[y] += c
        for y, c in r["orcid_by_year"].items():
            grand_orcid[y] += c

    t_o, t_r = 0, 0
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

    # Save JSON if requested
    if save_json:
        path = "orcid_comparison.json"
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, default=str, ensure_ascii=False)
        print(f"\n📄 Full report saved to: {path}")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())