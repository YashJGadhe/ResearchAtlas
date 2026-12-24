"""
Quota tracking for scan operations.

Counters are stored in `_internal_quota`:
    {
      "_id": "orcid:2026-10-04",       # key: <source>:<period>
      "source": "orcid",
      "period": "day",                  # "day" | "week"
      "period_key": "2026-10-04",
      "used": 12,
      "created_at": ...,
      "updated_at": ...,
    }
"""

from datetime import datetime, timedelta

from app.core.config import settings
from app.core.database import get_collection
from app.utils.helpers import utc_now
from app.utils.logger import get_logger

logger = get_logger(__name__)


def _daily_period_key(now: datetime | None = None) -> str:
    n = now or utc_now()
    return n.strftime("%Y-%m-%d")


def _weekly_period_key(now: datetime | None = None) -> str:
    n = now or utc_now()
    # ISO year-week: e.g. "2026-W40"
    iso = n.isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


def _quota_cap(source: str, period: str) -> int:
    if source == "orcid" and period == "day":
        return settings.QUOTA_ORCID_DAILY
    if source == "scopus" and period == "day":
        return settings.QUOTA_SCOPUS_DAILY
    if source == "google_scholar" and period == "week":
        return settings.QUOTA_GS_WEEKLY
    if source == "wos" and period == "week":
        return settings.QUOTA_WOS_WEEKLY
    return 0


def _period_for(source: str) -> str:
    return "week" if source in ("google_scholar", "wos") else "day"


def _period_key_for(source: str) -> str:
    return _weekly_period_key() if _period_for(source) == "week" else _daily_period_key()


async def get_usage(source: str) -> dict:
    """Return {used, cap, remaining, period, period_key, blocked}."""
    period = _period_for(source)
    key = _period_key_for(source)
    cap = _quota_cap(source, period)

    col = get_collection("_internal_quota")
    doc = await col.find_one({"_id": f"{source}:{key}"})
    used = int((doc or {}).get("used", 0))
    remaining = max(0, cap - used)

    # Block when remaining falls below the reserve floor
    reserve = int(cap * settings.QUOTA_RESERVE_PCT)
    blocked = remaining <= reserve

    return {
        "source": source,
        "period": period,
        "period_key": key,
        "used": used,
        "cap": cap,
        "remaining": remaining,
        "reserve_floor": reserve,
        "blocked": blocked,
    }


async def check_and_reserve(source: str, amount: int = 1) -> bool:
    """
    Atomically check capacity and increment usage by `amount`.
    Returns True if reserved, False if blocked.
    """
    col = get_collection("_internal_quota")
    period = _period_for(source)
    key = _period_key_for(source)
    cap = _quota_cap(source, period)
    reserve = int(cap * settings.QUOTA_RESERVE_PCT)
    hard_ceiling = cap - reserve

    now = utc_now()

    # Atomic: only increment if we stay under the ceiling
    result = await col.update_one(
        {"_id": f"{source}:{key}", "used": {"$lt": hard_ceiling}},
        {
            "$inc": {"used": amount},
            "$setOnInsert": {
                "source": source,
                "period": period,
                "period_key": key,
                "created_at": now,
            },
            "$set": {"updated_at": now},
        },
        upsert=True,
    )

    # If upsert inserted a new doc, always allowed
    if result.upserted_id is not None:
        return True

    # Modified = allowed; not modified = blocked
    if result.modified_count > 0:
        return True

    logger.warning(f"[Quota] {source} blocked — reserve floor reached")
    return False


async def release(source: str, amount: int = 1) -> None:
    """Give back quota (used when a reserved call actually returns nothing)."""
    col = get_collection("_internal_quota")
    key = _period_key_for(source)
    await col.update_one(
        {"_id": f"{source}:{key}"},
        {"$inc": {"used": -max(0, amount)}, "$set": {"updated_at": utc_now()}},
    )


async def all_usage() -> list[dict]:
    """Return usage for every source — used by admin dashboards."""
    return [
        await get_usage("orcid"),
        await get_usage("scopus"),
        await get_usage("google_scholar"),
        await get_usage("wos"),
    ]