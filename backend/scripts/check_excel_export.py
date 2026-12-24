from app.services.excel_service import _row_from_metrics, COLUMNS


def main():
    # Simulate one faculty doc
    sample_metrics = {
        "faculty_id": "test",
        "faculty_name": "Dr. Atiya Khan",
        "wos":            {"paper_count": 3, "citation_count": 0, "h_index": 0, "status": "success"},
        "scopus":         {"paper_count": 24, "citation_count": 656, "h_index": 9, "status": "success"},
        "google_scholar": {"paper_count": 29, "citation_count": 663, "h_index": 9, "i_index": 8, "status": "success"},
    }

    row = _row_from_metrics(1, sample_metrics)

    print("Excel columns expected:")
    for col in COLUMNS:
        print(f"  {col}")
    print()

    print("Row values generated:")
    for k, v in row.items():
        print(f"  {k!r:>35}: {v}")
    print()

    # Check if column names match
    print("Mismatched column names:")
    for col in COLUMNS:
        if col not in row:
            print(f"  ❌ Missing from row: {col!r}")

    for k in row.keys():
        if k not in COLUMNS:
            print(f"  ⚠️  Extra in row: {k!r}")


if __name__ == "__main__":
    main()