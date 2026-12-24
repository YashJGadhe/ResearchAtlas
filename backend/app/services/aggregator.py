"""
Aggregator — orchestrates all 3 fetchers for one or many faculty.

Key behaviors:
    - Fetches all 3 sources for one faculty in parallel.
    - Never raises — if a fetcher fails, it stores partial metrics.
    - Upserts into `faculty_metrics` collection (unique per faculty_id).
    - Returns a list of updated metrics for response payloads.
"""

import asyncio
from typing import Any

from bson import ObjectId

from app.core.database import get_collection
from app.services.fetchers import google_scholar, scopus, wos
from app.core.faculty_order import faculty_sort_key
from app.utils.logger import get_logger
from app.utils.helpers import utc_now

logger = get_logger(__name__)


def _empty_metrics(status: str = "failed", error: str | None = None) -> dict:
    return {
        "paper_count": 0,
        "citation_count": 0,
        "h_index": 0,
        "i_index": None,
        "profile_link": "",
        "status": status,
        "error": error,
    }


async def _fetch_one_faculty(faculty: dict) -> dict:
    """
    Run all 3 fetchers in parallel for a single faculty document.
    Returns a metrics dict ready to be upserted.
    """
    faculty_id = str(faculty["_id"])
    name = faculty.get("name", "Unknown")
    ids = faculty.get("identifiers", {}) or {}

    gs_id = ids.get("google_scholar_id")
    sc_id = ids.get("scopus_author_id")
    wos_id = ids.get("wos_author_id")
    orcid_id = ids.get("orcid_id")

    logger.info(f"[Aggregator] Fetching metrics for '{name}'")

    gs_task = asyncio.create_task(google_scholar.fetch_metrics(gs_id))
    sc_task = asyncio.create_task(scopus.fetch_metrics(sc_id))
    wos_task = asyncio.create_task(wos.fetch_metrics(wos_id, orcid_id))

    gs_res, sc_res, wos_res = await asyncio.gather(
        gs_task, sc_task, wos_task, return_exceptions=True
    )

    # Defensive: if a fetcher somehow raised, convert to a failed result
    if isinstance(gs_res, Exception):
        logger.error(f"[Aggregator] GS raised for {name}: {gs_res}")
        gs_res = _empty_metrics("failed", f"GS exception: {gs_res}")
    if isinstance(sc_res, Exception):
        logger.error(f"[Aggregator] Scopus raised for {name}: {sc_res}")
        sc_res = _empty_metrics("failed", f"Scopus exception: {sc_res}")
    if isinstance(wos_res, Exception):
        logger.error(f"[Aggregator] WoS raised for {name}: {wos_res}")
        wos_res = _empty_metrics("failed", f"WoS exception: {wos_res}")

    return {
        "faculty_id": faculty_id,
        "faculty_name": name,
        "wos": wos_res,
        "scopus": sc_res,
        "google_scholar": gs_res,
        "last_fetched": utc_now(),
    }


async def _upsert_metrics(metrics: dict) -> None:
    """
    Upsert a single faculty's metrics into `faculty_metrics`.

    Safety:
        - If a source returns 0 papers BUT the previous value was > 0,
          we preserve the old values and mark it as failed instead.
        - This prevents a bad fetch (quota, network blip, transient failure)
          from wiping out good data.

    Side effects:
        - Copies the existing values into a `previous` field so the UI
          can render deltas.
        - Appends a snapshot row to `faculty_metrics_history`.
    """
    collection = get_collection("faculty_metrics")
    history_col = get_collection("faculty_metrics_history")

    faculty_id = metrics["faculty_id"]
    existing = await collection.find_one({"faculty_id": faculty_id})

    # ---- Preserve the current values as `previous` ----
    if existing:
        metrics["previous"] = {
            "fetched_at": existing.get("last_fetched"),
            "google_scholar": existing.get("google_scholar"),
            "scopus": existing.get("scopus"),
            "wos": existing.get("wos"),
        }

    # ---- NEW: Guard against zero-overwrite ----
    # For each source, if the new fetch came back with 0 papers but the
    # previous value was non-zero, treat it as a fetch failure: keep the
    # old data and mark status="failed" so the UI shows it as stale.
    if existing:
        for source_key in ("google_scholar", "scopus", "wos"):
            new_data = metrics.get(source_key) or {}
            old_data = existing.get(source_key) or {}

            new_papers = new_data.get("paper_count") or 0
            old_papers = old_data.get("paper_count") or 0

            if new_papers == 0 and old_papers > 0:
                logger.warning(
                    f"[Aggregator] {source_key} returned 0 for "
                    f"{metrics.get('faculty_name')} "
                    f"(was {old_papers}) — preserving old values"
                )
                # Preserve the old values, but flip the status so the UI
                # knows this fetch didn't succeed.
                metrics[source_key] = {
                    **old_data,
                    "status": "failed",
                    "error": (
                        f"Latest fetch returned 0 papers "
                        f"(previously {old_papers}). "
                        f"Showing last known good values."
                    ),
                    "stale": True,
                }

    # ---- Upsert latest ----
    await collection.update_one(
        {"faculty_id": faculty_id},
        {"$set": metrics},
        upsert=True,
    )

    # ---- Append to history (immutable log) ----
    await history_col.insert_one({
        "faculty_id": faculty_id,
        "faculty_name": metrics.get("faculty_name"),
        "google_scholar": metrics.get("google_scholar"),
        "scopus": metrics.get("scopus"),
        "wos": metrics.get("wos"),
        "fetched_at": metrics.get("last_fetched"),
    })


async def fetch_for_one(faculty_id: str) -> dict | None:
    """
    Fetch + store metrics for a single faculty by ID.
    Returns the metrics dict, or None if faculty not found.
    """
    faculty_col = get_collection("faculty")

    try:
        oid = ObjectId(faculty_id)
    except Exception:
        logger.warning(f"[Aggregator] Invalid faculty_id: {faculty_id}")
        return None

    faculty = await faculty_col.find_one({"_id": oid})
    if not faculty:
        return None

    metrics = await _fetch_one_faculty(faculty)
    await _upsert_metrics(metrics)
    return metrics


async def fetch_for_all() -> list[dict]:
    """
    Fetch + store metrics for every faculty in the DB.
    Sequential per-faculty, parallel per-source.
    Returns all updated metrics.
    """
    faculty_col = get_collection("faculty")
    # Only active faculty
    cursor = faculty_col.find({"deleted_at": None})
    faculties = await cursor.to_list(length=None)

    logger.info(f"[Aggregator] Bulk fetch starting for {len(faculties)} faculty")

    results: list[dict] = []
    for fac in faculties:
        try:
            metrics = await _fetch_one_faculty(fac)
            await _upsert_metrics(metrics)
            results.append(metrics)
        except Exception as e:
            # Should never happen — but we don't want one bad faculty to stop the batch
            logger.exception(f"[Aggregator] Unhandled failure for '{fac.get('name')}'")
            failed = {
                "faculty_id": str(fac["_id"]),
                "faculty_name": fac.get("name", "Unknown"),
                "wos": _empty_metrics("failed", str(e)),
                "scopus": _empty_metrics("failed", str(e)),
                "google_scholar": _empty_metrics("failed", str(e)),
                "last_fetched": utc_now(),
            }
            await _upsert_metrics(failed)
            results.append(failed)

    logger.info(f"[Aggregator] Bulk fetch complete — {len(results)} processed")
    return results


async def get_metrics_for_faculty(faculty_id: str) -> dict | None:
    """Read existing metrics from DB (no fetching)."""
    collection = get_collection("faculty_metrics")
    return await collection.find_one({"faculty_id": faculty_id}, {"_id": 0})


async def get_all_metrics() -> list[dict]:
    """Read all stored metrics, in the canonical faculty order."""
    collection = get_collection("faculty_metrics")
    cursor = collection.find({}, {"_id": 0})
    items = await cursor.to_list(length=None)

    # Apply the canonical faculty order
    items.sort(key=lambda m: faculty_sort_key(m.get("faculty_name")))
    return items

async def get_history_for_faculty(faculty_id: str, limit: int = 50) -> list[dict]:
    """
    Return the most recent N snapshots for a faculty, newest first.
    Excludes the `_id` field for clean JSON output.
    """
    history_col = get_collection("faculty_metrics_history")
    cursor = (
        history_col
        .find({"faculty_id": faculty_id}, {"_id": 0})
        .sort("fetched_at", -1)
        .limit(limit)
    )
    return await cursor.to_list(length=None)