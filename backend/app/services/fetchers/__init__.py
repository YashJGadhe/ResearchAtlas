"""External API fetchers — one module per source."""

from app.services.fetchers import google_scholar, scopus, wos

__all__ = ["google_scholar", "scopus", "wos"]