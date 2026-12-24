"""
Take R&D snapshots for multiple months in one go.

Usage:
    python take_all_snapshots.py
"""

import requests

BASE_URL = "http://127.0.0.1:8000"
TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI2YWFjMDQwY2U1OWZlNDkyNGIyOTlmNjgiLCJyb2xlIjoiYWRtaW4iLCJleHAiOjE3OTAxODYzODgsImlhdCI6MTc5MDE3OTE4OH0.KFncPh_r3U3pixUbGiU8B9peSJ4hMsN2Vw5iC4CZ65w"   # ← replace this

# Which months to snapshot
MONTHS = [
    (2024, 10),
    (2024, 11),
    (2024, 12),
    (2025, 1),   # 47 papers
    (2025, 2),
    (2025, 3),
    (2025, 5),
    (2025, 7),
    (2025, 8),
    (2025, 9),
    (2025, 10),
    (2025, 12),
    (2026, 1),   # 39 papers
    (2026, 2),
    (2026, 3),
    (2026, 8),   # 1 paper
]


def take_snapshot(year: int, month: int) -> dict:
    url = f"{BASE_URL}/snapshot/take"
    headers = {
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
    }
    body = {"year": year, "month": month}
    r = requests.post(url, headers=headers, json=body, timeout=60)
    r.raise_for_status()
    return r.json()


def main():
    for year, month in MONTHS:
        try:
            result = take_snapshot(year, month)
            print(f"✅ {year}-{month:02d}: {result.get('message')}")
        except requests.HTTPError as e:
            print(f"❌ {year}-{month:02d}: {e.response.status_code} {e.response.text[:200]}")
        except Exception as e:
            print(f"❌ {year}-{month:02d}: {e}")


if __name__ == "__main__":
    main()