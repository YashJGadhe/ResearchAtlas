"""
Joint publication classifier.

Rule (per project spec):
    - If a paper has exactly 1 author         → single_author (not joint)
    - If a paper has 2+ authors AND every author is a tracked faculty
                                              → internal joint
    - If a paper has 2+ authors AND at least one author is NOT a tracked faculty
                                              → external joint

Matching:
    - Normalize author names: lowercase, strip titles (Dr./Prof./etc.),
      remove punctuation, collapse whitespace.
    - Primary match:  full normalized name
    - Fallback match: surname + first initial (e.g. "khobragade p")
      which covers "P. Khobragade", "Prashant Khobragade",
      "Prashant K. Khobragade".
    - This is the industry-standard "loose match" heuristic.

The detector is stateful per faculty-name snapshot so we don't rebuild
the index on every paper.
"""

import re
from dataclasses import dataclass, field

from app.utils.logger import get_logger

logger = get_logger(__name__)


# ----------------------------------------------------------------------
# Normalization helpers
# ----------------------------------------------------------------------
_TITLE_PREFIXES = (
    "dr", "prof", "professor", "mr", "mrs", "ms", "miss",
    "shri", "smt", "sri", "er",
)

# Common tokens we want to strip out entirely
_NOISE_TOKENS = {"phd", "ph.d", "ph.d.", "mtech", "btech", "be", "me"}


def normalize_name(name: str) -> str:
    """
    Normalize a full person name for comparison.

    Steps:
        1. lowercase
        2. remove punctuation except single spaces
        3. strip leading titles (dr, prof, etc.)
        4. collapse whitespace
    """
    if not name:
        return ""

    s = str(name).lower()

    # Remove periods, commas, and other punctuation → replace with space
    s = re.sub(r"[^\w\s]", " ", s)
    # Collapse whitespace
    s = re.sub(r"\s+", " ", s).strip()

    # Split into tokens and strip leading titles
    tokens = s.split(" ")
    while tokens and tokens[0] in _TITLE_PREFIXES:
        tokens = tokens[1:]
    # Also remove noise tokens anywhere
    tokens = [t for t in tokens if t not in _NOISE_TOKENS]

    return " ".join(tokens).strip()


def surname_initial(name: str) -> str:
    """
    Return '<surname> <first-initial>' for fuzzy matching.

    Assumes the last token is the surname and the first is the given name.
    Returns '' if there aren't at least 2 tokens.
    """
    n = normalize_name(name)
    if not n:
        return ""
    tokens = n.split(" ")
    if len(tokens) < 2:
        return ""
    surname = tokens[-1]
    first_initial = tokens[0][0] if tokens[0] else ""
    if not first_initial:
        return ""
    return f"{surname} {first_initial}"


# ----------------------------------------------------------------------
# Index
# ----------------------------------------------------------------------
@dataclass
class FacultyIndex:
    """Precomputed lookup tables for a set of tracked faculty names."""
    full_names: set[str] = field(default_factory=set)
    surname_initials: set[str] = field(default_factory=set)
    # Map from normalized form → original faculty name (for tooltips)
    canonical: dict[str, str] = field(default_factory=dict)

    def add(self, original_name: str) -> None:
        norm = normalize_name(original_name)
        if not norm:
            return

        self.full_names.add(norm)
        self.canonical[norm] = original_name

        si = surname_initial(original_name)
        if si:
            self.surname_initials.add(si)
            # Only set canonical for surname+initial if not already set
            self.canonical.setdefault(f"__si__{si}", original_name)

    def lookup(self, author_name: str) -> str | None:
        """
        Return the canonical faculty name that this author matches, or None.
        """
        norm = normalize_name(author_name)
        if not norm:
            return None

        # 1. Exact normalized match
        if norm in self.full_names:
            return self.canonical.get(norm, author_name)

        # 2. Surname + first initial
        si = surname_initial(author_name)
        if si and si in self.surname_initials:
            return self.canonical.get(f"__si__{si}", author_name)

        return None


def build_faculty_index(faculty_names: list[str]) -> FacultyIndex:
    """Build the lookup index from a list of faculty names."""
    idx = FacultyIndex()
    for name in faculty_names:
        idx.add(name)
    logger.info(f"[JointDetector] Built index for {len(idx.full_names)} faculty")
    return idx


# ----------------------------------------------------------------------
# Classification
# ----------------------------------------------------------------------
def classify_paper(authors: list[str], faculty_index: FacultyIndex) -> dict:
    """
    Classify a single paper's authors.

    Returns:
        {
          "is_any_joint":      bool,
          "is_internal_joint": bool,
          "is_external_joint": bool,
          "is_single_author":  bool,
          "has_no_authors":    bool,   # source returned no author data
          "matched_faculty":   [names],
          "external_authors":  [names],
        }
    """
    clean_authors = [a for a in (authors or []) if a and str(a).strip()]
    n = len(clean_authors)

    if n == 0:
        return {
            "is_any_joint": False,
            "is_internal_joint": False,
            "is_external_joint": False,
            "is_single_author": False,
            "has_no_authors": True,
            "matched_faculty": [],
            "external_authors": [],
        }

    if n == 1:
        matched = faculty_index.lookup(clean_authors[0])
        return {
            "is_any_joint": False,
            "is_internal_joint": False,
            "is_external_joint": False,
            "is_single_author": True,
            "has_no_authors": False,
            "matched_faculty": [matched] if matched else [],
            "external_authors": [] if matched else [clean_authors[0]],
        }

    matched_faculty: list[str] = []
    external_authors: list[str] = []

    for a in clean_authors:
        canonical = faculty_index.lookup(a)
        if canonical:
            if canonical not in matched_faculty:
                matched_faculty.append(canonical)
        else:
            external_authors.append(a)

    is_external = len(external_authors) > 0

    return {
        "is_any_joint": True,
        "is_internal_joint": not is_external,
        "is_external_joint": is_external,
        "is_single_author": False,
        "has_no_authors": False,
        "matched_faculty": matched_faculty,
        "external_authors": external_authors,
    }