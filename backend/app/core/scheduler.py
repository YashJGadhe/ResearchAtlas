"""
APScheduler setup for Research Atlas.

Two jobs:
    - daily scan (ORCID + Scopus) at 02:00 UTC
    - weekly scan (GS + WoS) on Monday at 02:30 UTC

Persistent job store: SQLite file at backend/scheduler.db
"""

from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.core.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

_scheduler: AsyncIOScheduler | None = None


def _build_scheduler() -> AsyncIOScheduler:
    from app.services import scan_service

    jobstores = {
        "default": SQLAlchemyJobStore(url="sqlite:///./scheduler.db"),
    }
    scheduler = AsyncIOScheduler(
        jobstores=jobstores,
        timezone="UTC",
        job_defaults={"coalesce": True, "max_instances": 1, "misfire_grace_time": 3600},
    )

    # Daily — ORCID + Scopus (no quota concern)
    scheduler.add_job(
        scan_service.scan_daily,
        CronTrigger(hour=2, minute=0),
        id="daily_scan",
        name="Daily scan (ORCID + Scopus)",
        replace_existing=True,
    )

    # Weekly — WoS only (Starter: 50 req/day)
    scheduler.add_job(
        scan_service.scan_weekly,
        CronTrigger(day_of_week="mon", hour=2, minute=30),
        id="weekly_scan",
        name="Weekly scan (WoS)",
        replace_existing=True,
    )

    # Monthly — Google Scholar only (SerpAPI: 100 searches/month)
    # Runs at 03:00 UTC on the 1st of every month.
    scheduler.add_job(
        scan_service.scan_monthly,
        CronTrigger(day=1, hour=3, minute=0),
        id="monthly_scan",
        name="Monthly scan (Google Scholar)",
        replace_existing=True,
    )

    return scheduler


def start_scheduler() -> None:
    global _scheduler
    if not settings.SCAN_ENABLED:
        logger.info("[Scheduler] Disabled via SCAN_ENABLED=false")
        return
    if _scheduler is not None:
        return
    _scheduler = _build_scheduler()
    _scheduler.start()
    logger.info(
    "[Scheduler] Started — daily 02:00 UTC, "
    "weekly Mon 02:30 UTC (WoS), "
    "monthly 1st 03:00 UTC (GS)"
)


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
        logger.info("[Scheduler] Stopped")


def get_scheduler() -> AsyncIOScheduler | None:
    return _scheduler