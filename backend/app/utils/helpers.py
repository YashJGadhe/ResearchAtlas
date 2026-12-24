"""
Generic helpers used across the app.
"""

from datetime import datetime, timezone
from typing import Any


def utc_now() -> datetime:
    """Timezone-aware UTC now."""
    return datetime.now(timezone.utc)


def safe_int(value: Any, default: int = 0) -> int:
    """Best-effort int conversion — never raises."""
    try:
        if value is None or value == "":
            return default
        return int(str(value).strip())
    except (ValueError, TypeError):
        return default


def safe_str(value: Any, default: str = "") -> str:
    """Best-effort string conversion — never raises."""
    try:
        if value is None:
            return default
        return str(value).strip()
    except Exception:
        return default


def clean_url(url: Any) -> str:
    """Normalize URLs; return '' for None/invalid."""
    s = safe_str(url)
    return s if s.startswith(("http://", "https://")) else ""