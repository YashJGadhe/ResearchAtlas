"""
Seed service — loads faculty_seed.json and upserts into MongoDB.

Validations performed before writing:
    - JSON is valid
    - Every entry has a non-empty `name`
    - No duplicate faculty names
    - No duplicate Scopus IDs (non-null)
    - No duplicate Google Scholar IDs (non-null)
    - No duplicate WoS IDs (non-null)
    - No duplicate ORCIDs (non-null)
    - IDs look plausible (no URLs, no trailing spaces)

Upsert strategy:
    - Match existing faculty by `name` (case-sensitive).
    - Update identifiers + metadata if changed.
    - Never delete existing faculty.
    - Never store `email: null` — only include the field when it's a real string.

Returns a summary dict.
"""

import json
import re
from pathlib import Path

from app.core.database import get_collection
from app.utils.logger import get_logger
from app.utils.helpers import utc_now, safe_str

logger = get_logger(__name__)

SEED_PATH = Path(__file__).resolve().parent.parent / "data" / "faculty_seed.json"

# ----------------------------------------------------------------------
# Loose ID format checks — just to catch obvious mistakes (URLs, spaces).
# Not strict validation — we only warn, never reject.
# ----------------------------------------------------------------------
GS_ID_RE = re.compile(r"^[A-Za-z0-9_\-]{10,15}$")
SCOPUS_ID_RE = re.compile(r"^\d{9,15}$")
WOS_ID_RE = re.compile(r"^([A-Z]{3}-\d{4}-\d{4}|R-\d{4}-\d{4})$")
ORCID_RE = re.compile(r"^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$")


# ----------------------------------------------------------------------
# Load
# ----------------------------------------------------------------------
def _load_seed_file() -> list[dict]:
    if not SEED_PATH.exists():
        raise FileNotFoundError(f"Seed file not found: {SEED_PATH}")

    with SEED_PATH.open("r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in seed file: {e}")

    if not isinstance(data, list):
        raise ValueError("Seed file must contain a JSON array of faculty objects.")

    return data


# ----------------------------------------------------------------------
# Validate & clean
# ----------------------------------------------------------------------
def _validate_and_clean(entries: list[dict]) -> tuple[list[dict], list[str]]:
    """
    Returns (cleaned_entries, warnings).
    Raises ValueError on hard errors (missing name, duplicates).
    """
    warnings: list[str] = []
    cleaned: list[dict] = []

    seen_names: set[str] = set()
    seen_gs: dict[str, str] = {}
    seen_scopus: dict[str, str] = {}
    seen_wos: dict[str, str] = {}
    seen_orcid: dict[str, str] = {}

    for i, e in enumerate(entries):
        row_num = i + 1

        # ---- name (required, unique) ----
        name = safe_str(e.get("name"))
        if not name:
            raise ValueError(f"Row {row_num}: missing 'name'")

        if name in seen_names:
            raise ValueError(f"Row {row_num}: duplicate faculty name '{name}'")
        seen_names.add(name)

        # ---- extract IDs ----
        gs = safe_str(e.get("google_scholar_id")) or None
        sc = safe_str(e.get("scopus_author_id")) or None
        wos_raw = safe_str(e.get("wos_author_id")) or None
        wos = wos_raw.upper() if wos_raw else None
        orcid = safe_str(e.get("orcid_id")) or None

        # ---- format warnings (non-fatal) ----
        if gs and not GS_ID_RE.match(gs):
            warnings.append(f"Row {row_num} ({name}): GS ID looks odd → '{gs}'")
        if sc and not SCOPUS_ID_RE.match(sc):
            warnings.append(f"Row {row_num} ({name}): Scopus ID looks odd → '{sc}'")
        if wos and not WOS_ID_RE.match(wos):
            warnings.append(f"Row {row_num} ({name}): WoS ID looks odd → '{wos}'")
        if orcid and not ORCID_RE.match(orcid):
            warnings.append(f"Row {row_num} ({name}): ORCID looks odd → '{orcid}'")

        # ---- duplicate checks (fatal) ----
        if gs:
            if gs in seen_gs:
                raise ValueError(
                    f"Row {row_num} ({name}): duplicate GS ID '{gs}' — "
                    f"already used by '{seen_gs[gs]}'"
                )
            seen_gs[gs] = name

        if sc:
            if sc in seen_scopus:
                raise ValueError(
                    f"Row {row_num} ({name}): duplicate Scopus ID '{sc}' — "
                    f"already used by '{seen_scopus[sc]}'"
                )
            seen_scopus[sc] = name

        if wos:
            if wos in seen_wos:
                raise ValueError(
                    f"Row {row_num} ({name}): duplicate WoS ID '{wos}' — "
                    f"already used by '{seen_wos[wos]}'"
                )
            seen_wos[wos] = name

        if orcid:
            if orcid in seen_orcid:
                raise ValueError(
                    f"Row {row_num} ({name}): duplicate ORCID '{orcid}' — "
                    f"already used by '{seen_orcid[orcid]}'"
                )
            seen_orcid[orcid] = name

        # ---- build cleaned entry ----
        entry: dict = {
            "name": name,
            "department": safe_str(e.get("department")) or None,
            "designation": safe_str(e.get("designation")) or None,
            "identifiers": {
                "google_scholar_id": gs,
                "scopus_author_id": sc,
                "wos_author_id": wos,
                "orcid_id": orcid,
            },
        }

        # Only include email if it's a non-empty string — never store null
        email = safe_str(e.get("email"))
        if email:
            entry["email"] = email

        cleaned.append(entry)

    return cleaned, warnings


# ----------------------------------------------------------------------
# Public API
# ----------------------------------------------------------------------
async def seed_faculty() -> dict:
    """
    Load seed file, validate, upsert into `faculty` collection.
    Idempotent — safe to run multiple times.
    """
    raw = _load_seed_file()
    cleaned, warnings = _validate_and_clean(raw)

    for w in warnings:
        logger.warning(f"[Seed] {w}")

    collection = get_collection("faculty")
    now = utc_now()

    created = 0
    updated = 0

    for entry in cleaned:
        existing = await collection.find_one({"name": entry["name"]})

        if existing is None:
            doc = {
                **entry,
                "created_at": now,
                "updated_at": now,
            }
            await collection.insert_one(doc)
            created += 1
        else:
            # Build update payload — only set email if present in entry
            update_fields: dict = {
                "department": entry.get("department"),
                "designation": entry.get("designation"),
                "identifiers": entry["identifiers"],
                "updated_at": now,
            }

            if "email" in entry:
                update_fields["email"] = entry["email"]
            else:
                # Remove stale email if it existed before
                await collection.update_one(
                    {"_id": existing["_id"]},
                    {"$unset": {"email": ""}},
                )

            await collection.update_one(
                {"_id": existing["_id"]},
                {"$set": update_fields},
            )
            updated += 1

    logger.info(
        f"[Seed] Faculty seeding complete — created={created}, updated={updated}"
    )

    return {
        "total_in_file": len(cleaned),
        "created": created,
        "updated": updated,
        "warnings": warnings,
    }