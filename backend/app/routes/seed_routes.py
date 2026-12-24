"""
Seed routes:
    POST /seed/faculty   (admin only)

Loads faculty_seed.json and upserts into DB. Idempotent.
"""

from fastapi import APIRouter, Depends, HTTPException

from app.routes.deps import require_admin
from app.services.seed_service import seed_faculty
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/seed", tags=["Seed"])


@router.post("/faculty")
async def seed_faculty_endpoint(_admin: dict = Depends(require_admin)):
    try:
        result = await seed_faculty()
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("[Seed] Unexpected error")
        raise HTTPException(status_code=500, detail=f"Seed failed: {e}")

    return {"message": "Faculty seeded successfully", **result}