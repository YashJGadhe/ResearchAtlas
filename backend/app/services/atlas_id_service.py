"""
Atlas ID generator.

Format: ATL-YYYY-NNNN
    ATL    — prefix
    YYYY   — current year (UTC)
    NNNN   — zero-padded sequential number per year (0001, 0002, ...)

Uses MongoDB's atomic findOneAndUpdate with $inc to guarantee
uniqueness even under concurrent registrations.

Example IDs:
    ATL-2026-0001
    ATL-2026-0002
    ATL-2027-0001
"""

from datetime import datetime, timezone

from pymongo import ReturnDocument

from app.core.database import get_collection
from app.utils.logger import get_logger

logger = get_logger(__name__)

ATLAS_ID_PREFIX = "ATL"
COUNTER_COLLECTION = "counters"


async def generate_atlas_id() -> str:
    """
    Generate a new unique Atlas ID for the current year.

    Atomic — safe under concurrent calls.
    """
    year = datetime.now(timezone.utc).year
    counter_key = f"atlas_id_{year}"

    counters = get_collection(COUNTER_COLLECTION)

    # Atomic increment
    result = await counters.find_one_and_update(
        {"_id": counter_key},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )

    seq = result.get("seq", 1)
    atlas_id = f"{ATLAS_ID_PREFIX}-{year}-{seq:04d}"

    logger.info(f"[AtlasID] Generated {atlas_id}")
    return atlas_id


async def peek_next_atlas_id() -> str:
    """
    Return the next Atlas ID WITHOUT incrementing the counter.
    Useful for UI previews.
    """
    year = datetime.now(timezone.utc).year
    counter_key = f"atlas_id_{year}"

    counters = get_collection(COUNTER_COLLECTION)
    doc = await counters.find_one({"_id": counter_key})

    next_seq = (doc.get("seq", 0) if doc else 0) + 1
    return f"{ATLAS_ID_PREFIX}-{year}-{next_seq:04d}"