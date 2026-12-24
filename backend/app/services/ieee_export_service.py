"""
IEEE citation Word export.

Generates a fully editable `.docx` file with:
    - Cover page (metadata + filters summary)
    - Per-faculty sections (numbered [1], [2], ...)
    - Optional alphabetical index
"""

from datetime import datetime
from io import BytesIO
import re

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.shared import Inches, Pt, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from app.utils.logger import get_logger

logger = get_logger(__name__)


# ----------------------------------------------------------------------
# Author formatting
# ----------------------------------------------------------------------
def _is_initials(s: str) -> bool:
    """
    True if `s` looks like initials (1–3 letters, optionally separated).
        "A"     → True
        "A."    → True
        "AD"    → True
        "A.D."  → True
        "Khan"  → False
        "Patil" → False
    """
    if not s:
        return False
    clean = re.sub(r"[^A-Za-z]", "", s)
    if not clean or len(clean) > 3:
        return False
    return clean.isupper() or len(clean) == 1


def _to_ieee_author(name: str | None) -> str:
    """Convert a name to IEEE 'F. Lastname' format.

    Handles:
        "A. Khan"    → "A. Khan"
        "Khan A."    → "A. Khan"
        "Khan, A."   → "A. Khan"
        "CH Patil"   → "C. Patil"
        "Patil, C."  → "C. Patil"
        "Prashant Khobragade" → "P. Khobragade"
    """
    if not name:
        return ""
    n = name.strip()

    # "Last, First"
    if "," in n:
        parts = [p.strip() for p in n.split(",", 1)]
        last = parts[0]
        first = parts[1] if len(parts) > 1 else ""
        if not first:
            return last
        initials = " ".join(w[0] + "." for w in first.split() if w)
        return f"{initials} {last}".strip()

    tokens = n.split()
    if len(tokens) == 1:
        return tokens[0]

    # Heuristic: is the last token initials?
    last_token = tokens[-1]
    if _is_initials(last_token):
        # surname-first: "Khan A." → A. Khan
        last = tokens[0]
        first_tokens = tokens[1:]
    else:
        # initials-first: "A Khan" → A. Khan
        last = tokens[-1]
        first_tokens = tokens[:-1]

    initials = " ".join(w[0] + "." for w in first_tokens if w)
    return f"{initials} {last}".strip()


def _normalize_author_key(a: str | None) -> str:
    """
    Return a canonical key for author dedup.

    Format-agnostic:
        "Khan A."       → "khan a"
        "A Khan"        → "khan a"       (same ✓)
        "CH Patil"      → "patil c"
        "C. Patil"      → "patil c"      (same ✓)
        "Patil, C. H."  → "patil c"
        "A. D. Vibhute" → "vibhute a"
        "Vibhute, A. D."→ "vibhute a"    (same ✓)
    """
    if not a:
        return ""
    raw = str(a).strip()
    if not raw:
        return ""

    # Determine surname and first-name portion
    if "," in raw:
        parts = [p.strip() for p in raw.split(",", 1)]
        last, first = parts[0], (parts[1] if len(parts) > 1 else "")
    else:
        tokens = raw.split()
        if len(tokens) == 1:
            return re.sub(r"[^a-z]", "", tokens[0].lower())

        last_token = tokens[-1]
        if _is_initials(last_token):
            # surname-first: "Khan A." → last="Khan", first="A."
            last = tokens[0]
            first = " ".join(tokens[1:])
        else:
            # initials-first: "A Khan" → last="Khan", first="A"
            last = tokens[-1]
            first = " ".join(tokens[:-1])

    last_clean = re.sub(r"[^a-z]", "", last.lower())
    if not last_clean:
        return ""

    first_clean = re.sub(r"[^a-z ]", " ", first.lower()).strip()
    tokens = [t for t in first_clean.split() if t]
    if not tokens:
        return last_clean

    return f"{last_clean} {tokens[0][0]}"


# ----------------------------------------------------------------------
# Fuzzy author dedup — same surname + overlapping initials
# ----------------------------------------------------------------------
def _author_tokens(name: str | None) -> tuple[str, set[str]]:
    """
    Return (surname_lower, set_of_initials_lower) for a name.
    Empty surname means unparseable.

        "N. S. Chavhan"     → ("chavhan", {"n", "s"})
        "A. N. S. Chavhan"  → ("chavhan", {"a", "n", "s"})
        "Chavhan, N. S."    → ("chavhan", {"n", "s"})
        "A. Khan"           → ("khan", {"a"})
        "Khan"              → ("khan", set())
        "Khan, A."          → ("khan", {"a"})
    """
    if not name:
        return ("", set())
    raw = str(name).strip()
    if not raw:
        return ("", set())

    if "," in raw:
        left, right = raw.split(",", 1)
        last = left.strip()
        first = right.strip()
    else:
        tokens = raw.split()
        if len(tokens) == 1:
            return (re.sub(r"[^a-z]", "", tokens[0].lower()), set())
        if _is_initials(tokens[-1]):
            last = tokens[0]
            first = " ".join(tokens[1:])
        else:
            last = tokens[-1]
            first = " ".join(tokens[:-1])

    last_clean = re.sub(r"[^a-z]", "", last.lower())
    initials = {
        tok[0].lower()
        for tok in re.findall(r"[A-Za-z]+", first or "")
        if tok
    }
    return (last_clean, initials)


def _is_same_author(a: str, b: str) -> bool:
    """
    Two names refer to the same person if:
      - surname matches exactly (case-insensitive), AND
      - at least one initial is shared.

    Rationale: authors frequently appear with different initial sets
    across sources ("N. S. Chavhan" vs "A. N. S. Chavhan"). Same
    surname + overlapping initials is almost always the same person.
    """
    la, ia = _author_tokens(a)
    lb, ib = _author_tokens(b)
    if not la or not lb:
        return False
    if la != lb:
        return False
    # If either has no initials, only exact match counts
    if not ia or not ib:
        return ia == ib
    # One initials-set must be a strict subset of the other
    return ia.issubset(ib) or ib.issubset(ia)


def _format_authors_ieee(authors: list[str] | None) -> str:
    """
    Build the IEEE author string with fuzzy deduplication.

    Steps:
        1) Exact dedup by normalized key (handles format differences)
        2) IEEE-format every name ("F. Lastname")
        3) Fuzzy dedup: same surname + overlapping initials → keep first
        4) Join with IEEE rules: "X and Y", "X, Y, and Z", "X et al."
    """
    if not authors:
        return ""

    # Step 1 — exact dedup by normalized key
    seen: set[str] = set()
    unique_raw: list[str] = []
    for a in authors:
        if not a:
            continue
        key = _normalize_author_key(a)
        if not key or key in seen:
            continue
        seen.add(key)
        unique_raw.append(a)

    # Step 2 — IEEE format
    cleaned = [_to_ieee_author(a) for a in unique_raw]
    cleaned = [c for c in cleaned if c]

    # Step 3 — fuzzy dedup (same surname + overlapping initials)
    deduped: list[str] = []
    for c in cleaned:
        if any(_is_same_author(c, kept) for kept in deduped):
            continue
        deduped.append(c)

    if not deduped:
        return ""
    if len(deduped) == 1:
        return deduped[0]
    if len(deduped) == 2:
        return f"{deduped[0]} and {deduped[1]}"
    if len(deduped) >= 7:
        return f"{deduped[0]} et al."
    return ", ".join(deduped[:-1]) + f" and {deduped[-1]}"


# ----------------------------------------------------------------------
# IEEE citation line
# ----------------------------------------------------------------------
def build_ieee_citation(paper: dict) -> str:
    """Return one IEEE-format citation string."""
    parts: list[str] = []

    authors = _format_authors_ieee(paper.get("authors") or [])
    if authors:
        parts.append(authors + ",")

    title = (paper.get("title") or "").strip()
    if title:
        parts.append(f'"{title},"')

    venue = (paper.get("journal") or "").strip()
    year = paper.get("year")

    venue_bits = []
    if venue:
        venue_bits.append(venue)
    if year:
        venue_bits.append(str(year))
    if venue_bits:
        parts.append(", ".join(venue_bits) + ",")

    if paper.get("pages"):
        parts.append(f"pp. {paper['pages']},")

    doi = (paper.get("doi") or "").strip()
    if doi:
        parts.append(f"doi: {doi}.")
    elif paper.get("source_url"):
        parts.append(f"{paper['source_url']}.")

    line = " ".join(parts)
    # Collapse extra spaces
    return " ".join(line.split()).strip()


# ----------------------------------------------------------------------
# Word helpers
# ----------------------------------------------------------------------
FONT_NAME = "Times New Roman"
FONT_SIZE = Pt(11)
FONT_SIZE_SMALL = Pt(9)
FONT_SIZE_SECTION = Pt(14)
FONT_SIZE_TITLE = Pt(20)


def _apply_base_font(doc: Document) -> None:
    """Set default font on the Normal style."""
    style = doc.styles["Normal"]
    style.font.name = FONT_NAME
    style.font.size = FONT_SIZE
    # East-Asian fallback required by python-docx to actually apply
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), FONT_NAME)
    rfonts.set(qn("w:hAnsi"), FONT_NAME)
    rfonts.set(qn("w:cs"), FONT_NAME)


def _hanging_indent(paragraph, left_in: float = 0.4) -> None:
    """Apply a hanging indent to a paragraph."""
    pPr = paragraph._p.get_or_add_pPr()
    ind = OxmlElement("w:ind")
    ind.set(qn("w:left"), str(int(left_in * 1440)))
    ind.set(qn("w:hanging"), str(int(left_in * 1440)))
    pPr.append(ind)


def _add_page_break(doc: Document) -> None:
    p = doc.add_paragraph()
    p.add_run().add_break(WD_BREAK.PAGE)


# ----------------------------------------------------------------------
# Sections
# ----------------------------------------------------------------------
def _build_cover(
    doc: Document,
    meta: dict,
) -> None:
    # Title
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("RESEARCH ATLAS")
    run.bold = True
    run.font.size = FONT_SIZE_TITLE

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("IEEE Citation Export")
    run.bold = True
    run.font.size = Pt(14)

    # Blank line
    doc.add_paragraph()

    # Metadata block
    meta_lines = [
        ("Generated", datetime.utcnow().strftime("%d %B %Y, %H:%M UTC")),
        ("Exported by", meta.get("exported_by") or "—"),
        ("Total papers", str(meta.get("total_papers", 0))),
        ("Faculty", str(meta.get("faculty_count", 0))),
    ]
    if meta.get("year_range"):
        meta_lines.append(("Year range", meta["year_range"]))

    for label, value in meta_lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = p.add_run(f"{label}: ")
        r1.bold = True
        r1.font.size = FONT_SIZE_SMALL
        r2 = p.add_run(value)
        r2.font.size = FONT_SIZE_SMALL

    # Filters summary
    filters = meta.get("filters") or {}
    active = []
    if filters.get("year"):
        active.append(f"Year = {', '.join(filters['year'])}")
    if filters.get("month"):
        active.append(f"Month = {filters['month']}")
    if filters.get("dateFrom") or filters.get("dateTo"):
        active.append(
            f"Date = {filters.get('dateFrom') or '—'} to {filters.get('dateTo') or '—'}"
        )
    if filters.get("workType"):
        active.append(f"Work type = {', '.join(filters['workType'])}")
    if filters.get("source"):
        active.append(f"Source = {', '.join(filters['source'])}")
    if filters.get("quartile"):
        active.append(f"Quartile = {', '.join(filters['quartile'])}")
    if filters.get("joint"):
        active.append(f"Joint = {filters['joint']}")
    if filters.get("doi"):
        active.append(f"DOI = {filters['doi']}")
    if filters.get("query"):
        active.append(f'Search = "{filters["query"]}"')

    if active:
        doc.add_paragraph()
        p = doc.add_paragraph()
        r = p.add_run("Filters applied:")
        r.bold = True
        r.font.size = FONT_SIZE_SMALL
        for a in active:
            bp = doc.add_paragraph(style="List Bullet")
            br = bp.add_run(a)
            br.font.size = FONT_SIZE_SMALL

    _add_page_break(doc)


def _build_faculty_section(
    doc: Document,
    faculty: dict,
    papers: list[dict],
) -> None:
    """One faculty block with heading + numbered citations."""
    # Heading: "Dr. Name — Designation · Dept — N papers"
    name = faculty.get("name") or "Unknown"
    designation = faculty.get("designation") or ""
    department = faculty.get("department") or ""
    count = len(papers)

    parts = [name]
    if designation and department:
        parts.append(f"{designation} · {department}")
    elif designation:
        parts.append(designation)
    elif department:
        parts.append(department)
    heading_text = "  ·  ".join(parts) + f"  —  {count} paper{'' if count == 1 else 's'}"

    p = doc.add_paragraph()
    run = p.add_run(heading_text)
    run.bold = True
    run.font.size = Pt(12)

    # Citations
    for i, paper in enumerate(papers, start=1):
        cite = build_ieee_citation(paper)
        if not cite:
            continue
        cp = doc.add_paragraph()
        cp.paragraph_format.space_after = Pt(8)
        cp.paragraph_format.space_before = Pt(0)
        _hanging_indent(cp, 0.4)

        num = cp.add_run(f"[{i}]  ")
        num.bold = True
        cp.add_run(cite)

    doc.add_paragraph()  # spacer


def _build_alphabetical_index(
    doc: Document,
    papers: list[dict],
) -> None:
    _add_page_break(doc)

    p = doc.add_paragraph()
    run = p.add_run("SECTION 2 — ALPHABETICAL INDEX")
    run.bold = True
    run.font.size = FONT_SIZE_SECTION

    doc.add_paragraph()

    # Sort by title (case-insensitive)
    sorted_papers = sorted(
        papers,
        key=lambda x: (x.get("title") or "").lower(),
    )

    for i, paper in enumerate(sorted_papers, start=1):
        title = (paper.get("title") or "").strip()
        faculty = paper.get("faculty_name") or ""
        year = paper.get("year") or ""

        cp = doc.add_paragraph()
        cp.paragraph_format.space_after = Pt(4)
        _hanging_indent(cp, 0.4)

        num = cp.add_run(f"[{i}]  ")
        num.bold = True

        cp.add_run(f"{title}")
        if year or faculty:
            meta = "  ·  ".join(filter(None, [str(year) if year else "", faculty]))
            mr = cp.add_run(f"  ({meta})")
            mr.italic = True
            mr.font.size = FONT_SIZE_SMALL


# ----------------------------------------------------------------------
# Public
# ----------------------------------------------------------------------
def build_ieee_docx(
    papers_by_faculty: dict[str, list[dict]],
    faculty_by_id: dict[str, dict],
    meta: dict,
    include_alphabetical: bool = False,
) -> BytesIO:
    """
    Build the .docx file.

    Args:
        papers_by_faculty: { faculty_id: [paper_docs] }
        faculty_by_id:     { faculty_id: faculty_doc }
        meta:              metadata for the cover page
        include_alphabetical: append alphabetical index at the end
    """
    doc = Document()
    _apply_base_font(doc)

    # Set 1" margins
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    # Cover
    _build_cover(doc, meta)

    # Section 1 heading
    p = doc.add_paragraph()
    run = p.add_run("SECTION 1 — FACULTY-WISE CITATIONS")
    run.bold = True
    run.font.size = FONT_SIZE_SECTION

    doc.add_paragraph()

    # Faculty blocks — in the given iteration order (already sorted upstream)
    all_papers: list[dict] = []
    for fid, papers in papers_by_faculty.items():
        faculty = faculty_by_id.get(fid) or {}
        if not papers:
            continue
        _build_faculty_section(doc, faculty, papers)
        all_papers.extend(papers)

    # Optional index
    if include_alphabetical and all_papers:
        _build_alphabetical_index(doc, all_papers)

    # Save
    output = BytesIO()
    doc.save(output)
    output.seek(0)

    logger.info(
        f"[IEEE Export] Built docx — "
        f"{len(papers_by_faculty)} faculty, "
        f"{sum(len(p) for p in papers_by_faculty.values())} papers"
    )
    return output