from app.services.joint_detector import build_faculty_index, classify_paper

FACULTY = [
    "Dr. Mangala Madankar",
    "Dr. Apeksha Sakhare",
    "Prof. Prashant K. Khobragade",
    "Dr. Shruti Thakur",
    "Dr. Sonia Bajaj",
]

idx = build_faculty_index(FACULTY)

tests = [
    # (authors, expected)
    (["Dr. Mangala Madankar"], "single"),
    (["Mangala Madankar", "J. Smith"], "external"),
    (["Mangala Madankar", "Apeksha Sakhare"], "internal"),
    (["P. Khobragade", "S. Thakur"], "internal"),          # initial match
    (["Prashant K. Khobragade", "A. Kumar"], "external"),
    (["Sonia Bajaj"], "single"),
    (["S. Bajaj", "M. Madankar", "A. Sakhare", "X. Yang"], "external"),
    (["Random Person 1", "Random Person 2"], "external"),
]

for authors, expected in tests:
    r = classify_paper(authors, idx)
    if r["is_single_author"]:
        got = "single"
    elif r["is_external_joint"]:
        got = "external"
    elif r["is_internal_joint"]:
        got = "internal"
    else:
        got = "?"

    status = "✅" if got == expected else "❌"
    print(f"{status} {authors} → {got} (expected {expected})")
    if got != expected:
        print(f"     matched={r['matched_faculty']}")
        print(f"     external={r['external_authors']}")