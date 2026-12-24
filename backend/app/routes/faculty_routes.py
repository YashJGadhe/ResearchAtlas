"""
Faculty routes:
    GET    /faculty                        — list active faculty
    GET    /faculty/deleted                — list soft-deleted faculty (admin)
    GET    /faculty/{id}                   — get one faculty
    PATCH  /faculty/{id}                   — admin: edit faculty
    DELETE /faculty/{id}                   — admin: soft-delete
    POST   /faculty/{id}/restore           — admin: restore soft-deleted
    POST   /faculty/fetch-all              — admin: fetch metrics for all
    POST   /faculty/{id}/fetch             — admin: fetch one
    GET    /faculty/metrics                — list metrics for all
    GET    /faculty/{id}/metrics           — metrics for one
"""

from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.database import get_collection
from app.models.faculty import FacultyCreate, FacultyUpdate  
from app.routes.deps import (
    get_current_user,
    require_admin,
    get_current_user_with_faculty,
    get_view_context,
)
from app.services import aggregator
from app.utils.helpers import utc_now
from app.utils.logger import get_logger


logger = get_logger(__name__)
router = APIRouter(prefix="/faculty", tags=["Faculty"])


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def _serialize(doc: dict) -> dict:
    """Convert _id → id (str), keep everything else."""
    if doc is None:
        return doc
    doc["id"] = str(doc.pop("_id"))
    return doc


def _parse_oid(faculty_id: str) -> ObjectId:
    try:
        return ObjectId(faculty_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid faculty id")


def _normalize_identifiers(ids: dict | None) -> dict:
    """Strip empties and uppercase WoS/ORCID."""
    ids = ids or {}
    wos = ids.get("wos_author_id")
    return {
        "google_scholar_id": (ids.get("google_scholar_id") or "").strip() or None,
        "scopus_author_id": (ids.get("scopus_author_id") or "").strip() or None,
        "wos_author_id": wos.strip().upper() if wos else None,
        "orcid_id": (ids.get("orcid_id") or "").strip() or None,
    }


# ======================================================================
# LIST — active faculty
# ======================================================================
@router.get("")
async def list_faculty(
    view_mode: str = "auto",
    ctx: dict = Depends(get_view_context),
):
    """
    List faculty.

    - Admin (admin view) → returns all active faculty
    - Faculty OR admin in faculty view → returns ONLY their own linked record
    """
    col = get_collection("faculty")
    acting_role = ctx.get("acting_role", "faculty")

    if acting_role == "admin":
        cursor = col.find({"deleted_at": None}).sort("name", 1)
        items = [_serialize(d) async for d in cursor]
        return {"total": len(items), "items": items}

    # Faculty view — only their own record
    faculty_id = ctx.get("faculty_id")
    if not faculty_id:
        return {"total": 0, "items": []}

    try:
        oid = ObjectId(faculty_id)
    except Exception:
        return {"total": 0, "items": []}

    doc = await col.find_one({"_id": oid, "deleted_at": None})
    if not doc:
        return {"total": 0, "items": []}

    return {"total": 1, "items": [_serialize(doc)]}


# ======================================================================
# LIST — deleted faculty (admin only)
# ======================================================================
@router.get("/deleted")
async def list_deleted_faculty(_admin: dict = Depends(require_admin)):
    cursor = (
        get_collection("faculty")
        .find({"deleted_at": {"$ne": None}})
        .sort("deleted_at", -1)
    )
    items = [_serialize(d) async for d in cursor]
    return {"total": len(items), "items": items}


# ======================================================================
# METRICS — read-only
# ======================================================================
@router.get("/metrics")
async def list_all_metrics(_user: dict = Depends(get_current_user)):
    # Only metrics for active faculty
    active_ids = [
        str(d["_id"])
        async for d in get_collection("faculty").find(
            {"deleted_at": None}, {"_id": 1}
        )
    ]
    metrics = await aggregator.get_all_metrics()
    filtered = [m for m in metrics if m.get("faculty_id") in active_ids]
    return {"total": len(filtered), "items": filtered}


# ======================================================================
# GET one
# ======================================================================
@router.get("/{faculty_id}")
async def get_faculty(faculty_id: str, _user: dict = Depends(get_current_user)):
    oid = _parse_oid(faculty_id)
    doc = await get_collection("faculty").find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=404, detail="Faculty not found")
    return _serialize(doc)


@router.get("/{faculty_id}/metrics")
async def get_faculty_metrics(
    faculty_id: str, _user: dict = Depends(get_current_user)
):
    metrics = await aggregator.get_metrics_for_faculty(faculty_id)
    if not metrics:
        raise HTTPException(
            status_code=404, detail="Metrics not found — run fetch first"
        )
    return metrics


@router.get("/{faculty_id}/history")
async def get_faculty_history(
    faculty_id: str,
    limit: int = 50,
    _user: dict = Depends(get_current_user),
):
    """
    Return the fetch history for one faculty.
    Admin and faculty (viewing their own record) both allowed.
    """
    items = await aggregator.get_history_for_faculty(faculty_id, limit=limit)
    return {"total": len(items), "items": items}

# ----------------------------------------------------------------------
# Analytics — year-wise charts for one faculty
# ----------------------------------------------------------------------
@router.get("/{faculty_id}/analytics")
async def get_faculty_analytics(
    faculty_id: str, _user: dict = Depends(get_current_user)
):
    """
    Return year-wise analytics for one faculty:
        - GS citation graph (real per-year citations)
        - Scopus papers per year (from publications)
        - WoS availability flag
    """
    oid = _parse_oid(faculty_id)

    faculty = await get_collection("faculty").find_one({"_id": oid})
    if not faculty:
        raise HTTPException(status_code=404, detail="Faculty not found")

    metrics = await get_collection("faculty_metrics").find_one(
        {"faculty_id": faculty_id}
    ) or {}

    gs = metrics.get("google_scholar") or {}
    sc = metrics.get("scopus") or {}
    wos = metrics.get("wos") or {}

    # ---- GS citation graph ----
    raw_graph = gs.get("citation_graph") or []
    citation_graph: list[dict] = []
    for g in raw_graph:
        try:
            year = int(g.get("year"))
            citations = int(g.get("citations") or 0)
            citation_graph.append({"year": year, "citations": citations})
        except (ValueError, TypeError):
            continue
    citation_graph.sort(key=lambda x: x["year"])

    # ---- Scopus papers + cumulative citations per year ----
    papers_col = get_collection("publications")

    # Aggregate: papers per year + total citations per year
    pipeline = [
        {"$match": {
            "faculty_id": faculty_id,
            "sources": "scopus",
            "year": {"$ne": None, "$gt": 1900},
        }},
        {"$group": {
            "_id": "$year",
            "papers": {"$sum": 1},
            "citations": {"$sum": {"$ifNull": ["$citations", 0]}},
        }},
        {"$sort": {"_id": 1}},
    ]

    scopus_by_year: list[dict] = []
    async for doc in papers_col.aggregate(pipeline):
        try:
            scopus_by_year.append({
                "year": int(doc["_id"]),
                "papers": int(doc.get("papers", 0)),
                "citations": int(doc.get("citations", 0) or 0),
            })
        except (ValueError, TypeError):
            continue

    # Build cumulative citations
    cumulative = 0
    scopus_papers_by_year = []
    scopus_citations_by_year = []
    for row in scopus_by_year:
        cumulative += row["citations"]
        scopus_papers_by_year.append({
            "year": row["year"],
            "count": row["papers"],
        })
        scopus_citations_by_year.append({
            "year": row["year"],
            "citations": row["citations"],       # per-year
            "cumulative": cumulative,            # running total
        })
    return {
        "faculty_id": faculty_id,
        "faculty_name": faculty.get("name"),
        "google_scholar": {
            "citation_graph": citation_graph,
            "total_citations": gs.get("citation_count", 0),
            "h_index": gs.get("h_index", 0),
            "i10_index": gs.get("i_index", 0),
        },
        "scopus": {
            "papers_by_year": scopus_papers_by_year,
            "citations_by_year": scopus_citations_by_year,   # ← NEW
            "total_papers": sc.get("paper_count", 0),
            "h_index": sc.get("h_index", 0),
        },
        "wos": {
            "available": False,
            "reason": "The Web of Science Starter API does not expose "
                      "year-wise citation data. Upgrade to Expanded/Premium "
                      "tier to enable this chart.",
            "total_papers": wos.get("paper_count", 0),
            "h_index": wos.get("h_index", 0),
        },
    }


# ======================================================================
# EDIT (admin only)
# ======================================================================
@router.patch("/{faculty_id}")
async def update_faculty(
    faculty_id: str,
    payload: FacultyUpdate,
    _admin: dict = Depends(require_admin),
):
    oid = _parse_oid(faculty_id)
    col = get_collection("faculty")

    existing = await col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=404, detail="Faculty not found")

    update: dict = {"updated_at": utc_now()}

    if payload.name is not None:
        name = payload.name.strip()
        if not name:
            raise HTTPException(status_code=400, detail="Name cannot be empty")
        # Enforce unique name
        clash = await col.find_one({"name": name, "_id": {"$ne": oid}})
        if clash:
            raise HTTPException(
                status_code=409, detail="Another faculty already has this name"
            )
        update["name"] = name

    if payload.email is not None:
        update["email"] = payload.email.lower() if payload.email else None

    if payload.department is not None:
        update["department"] = payload.department.strip() or None

    if payload.designation is not None:
        update["designation"] = payload.designation.strip() or None

    if payload.identifiers is not None:
        update["identifiers"] = _normalize_identifiers(
            payload.identifiers.model_dump()
        )

    await col.update_one({"_id": oid}, {"$set": update})

    refreshed = await col.find_one({"_id": oid})
    logger.info(f"[Faculty] Updated {faculty_id}")
    return _serialize(refreshed)


# ======================================================================
# SOFT DELETE (admin only)
# ======================================================================
@router.delete("/{faculty_id}", status_code=200)
async def delete_faculty(
    faculty_id: str, _admin: dict = Depends(require_admin)
):
    oid = _parse_oid(faculty_id)
    col = get_collection("faculty")

    existing = await col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=404, detail="Faculty not found")

    if existing.get("deleted_at") is not None:
        raise HTTPException(status_code=400, detail="Faculty already deleted")

    now = utc_now()
    await col.update_one(
        {"_id": oid},
        {"$set": {"deleted_at": now, "updated_at": now}},
    )

    logger.info(f"[Faculty] Soft-deleted {faculty_id}")
    return {
        "message": f"Faculty '{existing.get('name')}' moved to deleted",
        "faculty_id": faculty_id,
        "deleted_at": now,
    }


# ======================================================================
# RESTORE (admin only)
# ======================================================================
@router.post("/{faculty_id}/restore")
async def restore_faculty(
    faculty_id: str, _admin: dict = Depends(require_admin)
):
    oid = _parse_oid(faculty_id)
    col = get_collection("faculty")

    existing = await col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=404, detail="Faculty not found")

    if existing.get("deleted_at") is None:
        raise HTTPException(status_code=400, detail="Faculty is not deleted")

    now = utc_now()
    await col.update_one(
        {"_id": oid},
        {"$set": {"deleted_at": None, "updated_at": now}},
    )

    logger.info(f"[Faculty] Restored {faculty_id}")
    return {
        "message": f"Faculty '{existing.get('name')}' restored",
        "faculty_id": faculty_id,
    }


# ======================================================================
# FETCH (admin only)
# ======================================================================
@router.post("/fetch-all")
async def fetch_all(_admin: dict = Depends(require_admin)):
    results = await aggregator.fetch_for_all()
    return {
        "message": f"Fetched metrics for {len(results)} faculty",
        "count": len(results),
    }


@router.post("/{faculty_id}/fetch")
async def fetch_one(
    faculty_id: str, _admin: dict = Depends(require_admin)
):
    metrics = await aggregator.fetch_for_one(faculty_id)
    if metrics is None:
        raise HTTPException(status_code=404, detail="Faculty not found")
    return {"message": "Fetch complete", "metrics": metrics}