"""
SCImago Journal Rank (SJR) importer.

Reads a locally downloaded SCImago CSV/XLSX file and populates the
`sjr_journals` collection with journal quartile data.

Usage:
    from app.services.scimago_importer import import_scimago_file
    await import_scimago_file("data/scimago/sjr_2024.xlsx", year=2024)

The file format (from scimagojr.com "Download data"):
    Rank | Sourceid | Title | Type | ISSN | SJR | SJR Best Quartile |
    H index | (Total Docs. (2024)) | ... | Country | Region | Publisher | Coverage | Categories

We keep only what we need: title, ISSN, quartile, category, SJR.
"""

import re
from pathlib import Path

import pandas as pd

from app.core.database import get_collection
from app.utils.logger import get_logger

logger = get_logger(__name__)

def _parse_float(value) -> float | None:
    """
    Parse a numeric value that may use European decimal format.
    '104,065' → 104.065
    '1.234,56' → 1234.56
    '12.5' → 12.5
    Returns None on failure.
    """
    if value is None:
        return None
    s = str(value).strip()
    if not s or s.lower() == "nan":
        return None

    # If both '.' and ',' exist, the LAST one is the decimal separator
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            # Comma is decimal: "1.234,56" → "1234.56"
            s = s.replace(".", "").replace(",", ".")
        else:
            # Dot is decimal: "1,234.56" → "1234.56"
            s = s.replace(",", "")
    elif "," in s:
        # Only comma → decimal separator
        s = s.replace(",", ".")

    try:
        return float(s)
    except (ValueError, TypeError):
        return None


# ----------------------------------------------------------------------
# Normalization
# ----------------------------------------------------------------------
def _normalize_title(title: str | None) -> str:
    """Aggressive normalization for cross-source matching."""
    if not title:
        return ""
    t = str(title).lower()

    # Decode HTML entities and common variants
    t = t.replace("&amp;", "and").replace("&", "and")

    # Strip leading articles
    t = re.sub(r"^(the|a|an)\s+", "", t)

    # Common suffix/prefix variations
    t = re.sub(r"\s*\(proceedings\)\s*$", "", t)
    t = re.sub(r"\s*\(conference proceedings\)\s*$", "", t)

    # Collapse non-alphanumeric to spaces
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return t.strip()


def _clean_issn(raw) -> str:
    """
    Normalize an ISSN string to just the digits and dash: '1865-0929'.
    Returns '' if invalid.
    """
    if raw is None:
        return ""
    s = str(raw).strip()
    if not s or s.lower() == "nan":
        return ""
    # Extract all digit groups of 4
    digits = re.findall(r"\d{4}", s)
    if len(digits) >= 2:
        return f"{digits[0]}-{digits[1]}"
    return ""


# ----------------------------------------------------------------------
# Read file
# ----------------------------------------------------------------------
def _read_file(path: str) -> pd.DataFrame:
    """
    Read the SCImago file. SCImago serves a CSV-with-semicolons file
    under an `.xls` / `.xlsx` extension — so we sniff the content
    instead of trusting the extension.
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"SCImago file not found: {path}")

    # Peek at the first bytes to decide the format
    with open(p, "rb") as f:
        head = f.read(512)

    # Excel files start with the ZIP signature (xlsx) or D0CF11E0 (xls)
    is_zip = head[:2] == b"PK"
    is_xls_binary = head[:4] == b"\xd0\xcf\x11\xe0"
    is_text = b";" in head or b"," in head

    if is_zip:
        return pd.read_excel(p, engine="openpyxl")

    if is_xls_binary:
        return pd.read_excel(p, engine="xlrd")

    if is_text:
        # Try various combinations
        for enc in ("utf-8-sig", "utf-8", "latin-1"):
            for sep in (";", ",", "\t"):
                try:
                    df = pd.read_csv(
                        p,
                        sep=sep,
                        encoding=enc,
                        engine="python",
                        on_bad_lines="skip",
                    )
                    # Heuristic: a valid SCImago file has ≥5 columns
                    if len(df.columns) >= 5:
                        return df
                except Exception:
                    continue
        raise ValueError("Could not parse file as CSV with any known separator")

    raise ValueError(f"Unrecognized file format: {path}")


# ----------------------------------------------------------------------
# Import
# ----------------------------------------------------------------------
async def import_scimago_file(path: str, year: int) -> dict:
    """
    Parse and upsert the SCImago file into `sjr_journals`.

    Returns a summary: { parsed, inserted, updated, skipped, year }
    """
    df = _read_file(path)
    logger.info(f"[SCImago] Loaded {len(df)} rows from {path}")

    # Normalize column names (case-insensitive)
    col_map = {c.lower().strip(): c for c in df.columns}

    def col(*names):
        for n in names:
            key = n.lower().strip()
            if key in col_map:
                return col_map[key]
        return None

    c_title = col("Title")
    c_issn = col("ISSN")
    c_quartile = col("SJR Best Quartile", "SJR Best Quartile ")
    c_sjr = col("SJR")
    c_category = col("Categories", "Category")
    c_hindex = col("H index")
    c_type = col("Type")

    if not c_title or not c_quartile:
        raise ValueError(
            "Required columns missing. Expected 'Title' and 'SJR Best Quartile'."
        )

    col_journals = get_collection("sjr_journals")

    parsed = 0
    inserted = 0
    updated = 0
    skipped = 0

    for _, row in df.iterrows():
        title = row.get(c_title)
        quartile_raw = row.get(c_quartile)

        if not title or not quartile_raw:
            skipped += 1
            continue

        q_raw = str(quartile_raw).strip().upper()
        quartile = q_raw if q_raw in ("Q1", "Q2", "Q3", "Q4") else None

        if not quartile:
            skipped += 1
            continue

        parsed += 1

        doc = {
            "year": year,
            "title": str(title).strip(),
            "title_normalized": _normalize_title(title),
            "issn": _clean_issn(row.get(c_issn)),
            "quartile": quartile,
            "sjr": _parse_float(row.get(c_sjr)) if c_sjr else None,
            "category": str(row.get(c_category) or "").strip() if c_category else None,
            "h_index": int(row.get(c_hindex)) if c_hindex and pd.notna(row.get(c_hindex)) else None,
            "type": str(row.get(c_type) or "").strip() if c_type else None,
        }

        # Upsert by (title_normalized, year)
        r = await col_journals.update_one(
            {"title_normalized": doc["title_normalized"], "year": year},
            {"$set": doc},
            upsert=True,
        )
        if r.upserted_id:
            inserted += 1
        elif r.modified_count:
            updated += 1

    logger.info(
        f"[SCImago] Year {year}: parsed={parsed}, "
        f"inserted={inserted}, updated={updated}, skipped={skipped}"
    )

    return {
        "year": year,
        "parsed": parsed,
        "inserted": inserted,
        "updated": updated,
        "skipped": skipped,
    }