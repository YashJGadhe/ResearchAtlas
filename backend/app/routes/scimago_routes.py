"""
SCImago routes (admin only):
    POST /scimago/import     — import a local SCImago file
    POST /scimago/backfill   — recompute quartiles for all papers
    GET  /scimago/stats      — how many journals loaded
    DELETE /scimago          — wipe SCImago data
"""

from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.database import get_collection
from app.routes.deps import require_admin
from app.services.scimago_importer import import_scimago_file
from app.services.quartile_service import backfill_all_papers
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/scimago", tags=["SCImago"])

# Base directory for the data files
DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "scimago"


# ----------------------------------------------------------------------
# Schemas
# ----------------------------------------------------------------------
class ImportRequest(BaseModel):
    filename: str           # e.g. "sjr_2024.xlsx"
    year: Optional[int] = None   # defaults to filename's YYYY


# ----------------------------------------------------------------------
# Import
# ----------------------------------------------------------------------
@router.post("/import")
async def import_scimago(
    payload: ImportRequest,
    _admin: dict = Depends(require_admin),
):
    """
    Import a SCImago data file from `backend/data/scimago/`.

    Filename must be one of the files placed in that directory.
    Year is auto-detected from the filename (e.g. `sjr_2024.xlsx` → 2024)
    unless explicitly provided.
    """
    path = DATA_DIR / payload.filename
    if not path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"File not found: {payload.filename}. "
                   f"Place it in backend/data/scimago/",
        )

    # Extract year from filename if not provided
    year = payload.year
    if year is None:
        import re
        m = re.search(r"(\d{4})", payload.filename)
        if not m:
            raise HTTPException(
                status_code=400,
                detail="Could not determine year. Pass `year` explicitly.",
            )
        year = int(m.group(1))

    try:
        result = await import_scimago_file(str(path), year=year)
    except Exception as e:
        logger.exception("[SCImago] Import failed")
        raise HTTPException(status_code=500, detail=str(e))

    return {"message": f"Imported SCImago data for {year}", **result}


# ----------------------------------------------------------------------
# Backfill quartiles
# ----------------------------------------------------------------------
@router.post("/backfill")
async def backfill(_admin: dict = Depends(require_admin)):
    """
    Recompute quartiles for all papers based on the currently loaded
    SCImago data. Safe to run multiple times.
    """
    result = await backfill_all_papers()
    return {"message": "Backfill complete", **result}


# ----------------------------------------------------------------------
# Stats
# ----------------------------------------------------------------------
@router.get("/stats")
async def stats(_admin: dict = Depends(require_admin)):
    col = get_collection("sjr_journals")
    total = await col.count_documents({})

    # Year breakdown
    pipeline = [
        {"$group": {"_id": "$year", "count": {"$sum": 1}}},
        {"$sort": {"_id": 1}},
    ]
    years = await col.aggregate(pipeline).to_list(length=None)

    # Quartile distribution
    q_pipe = [
        {"$group": {"_id": "$quartile", "count": {"$sum": 1}}},
        {"$sort": {"_id": 1}},
    ]
    quartiles = await col.aggregate(q_pipe).to_list(length=None)

    return {
        "total_journals": total,
        "by_year": [{"year": r["_id"], "count": r["count"]} for r in years],
        "by_quartile": [{"quartile": r["_id"], "count": r["count"]} for r in quartiles],
    }


# ----------------------------------------------------------------------
# Wipe
# ----------------------------------------------------------------------
@router.delete("")
async def clear_scimago(_admin: dict = Depends(require_admin)):
    col = get_collection("sjr_journals")
    r = await col.delete_many({})
    return {"message": f"Deleted {r.deleted_count} SCImago records", "deleted": r.deleted_count}