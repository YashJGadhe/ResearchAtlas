"""
Canonical faculty display order.

Used by:
    - papers_service.faculty_summary_list()
    - aggregator.get_all_metrics()

The order reflects departmental seniority / role, not alphabetical.
Any faculty NOT in this list is appended at the end, sorted alphabetically.
"""

from app.utils.helpers import safe_str


# The canonical order — edit this list to reorder the UI.
FACULTY_ORDER: list[str] = [
    "Dr. Mangala Madankar",
    "Dr. Apeksha Sakhare",
    "Prof. Neha Purohit",
    "Dr. Girish Talmale",
    "Dr. Atiya Khan",
    "Prof. Prashant K. Khobragade",
    "Dr. Prasad Lokulwar",
    "Dr. Shruti Thakur",
    "Dr. Sarika Khandelwal",
    "Prof. Ashish Soni",
    "Prof. Anuradha Joshi",
    "Prof. Imran Ahmad",
    "Prof. Mrunali Dhone",
    "Dr. Aditya Turankar",
    "Prof. Sonali Bhardwaj",
    "Prof. Wani Bisen",
    "Dr. Sonia Bajaj",
]


# Lookup map for O(1) access: normalized name -> position
_ORDER_INDEX: dict[str, int] = {
    safe_str(name).strip().lower(): i for i, name in enumerate(FACULTY_ORDER)
}


def faculty_sort_key(name: str | None) -> tuple[int, str]:
    """
    Return a sort key for a faculty name.

    Faculty in the canonical list → (index, "")
    Faculty not in the list       → (9999, lowercase name)

    Use as: sorted(faculty, key=lambda f: faculty_sort_key(f["name"]))
    """
    norm = safe_str(name).strip().lower()
    if norm in _ORDER_INDEX:
        return (_ORDER_INDEX[norm], "")
    return (9999, norm)