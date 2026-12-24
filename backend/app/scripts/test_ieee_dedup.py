# app/scripts/test_ieee_dedup.py
from app.services.ieee_export_service import _format_authors_ieee

CASES = [
    (
        ["N. S. Chavhan", "A. Khan", "A. K. Soni", "A. N. S. Chavhan"],
        "N. S. Chavhan, A. Khan and A. K. Soni",
    ),
    (["A. Khan", "A. B. Khan"], "A. Khan"),
    (["A. Khan", "B. Khan"], "A. Khan and B. Khan"),
    (["N. S. Chavhan", "N. S. Chavhan"], "N. S. Chavhan"),
    (["Shruti Thakur", "S. Thakur", "A. Patel"], "S. Thakur and A. Patel"),
    # Same author across format variations
    (["Khan, A.", "A. Khan"], "A. Khan"),
    (["CH Patil", "C. Patil"], "C. Patil"),
    # Real negatives — different people, keep both
    (["Khan", "A. Khan"], "Khan and A. Khan"),   # not enough info → keep both
    (["A. Khan", "A. Sharma"], "A. Khan and A. Sharma"),
]


def main():
    failures = 0
    for authors, expected in CASES:
        got = _format_authors_ieee(authors)
        ok = got == expected
        print(f"{'✅' if ok else '❌'} {authors}")
        if not ok:
            print(f"     expected: {expected}")
            print(f"     got:      {got}")
            failures += 1
    print(f"\n{len(CASES) - failures}/{len(CASES)} passed")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()