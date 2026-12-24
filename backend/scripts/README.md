# Backend Scripts

## `scripts/utils/` — Regular maintenance

| Script | Purpose | When to run |
|---|---|---|
| `take_all_snapshots.py` | Retake monthly R&D snapshots | After bulk fetch or data change |
| `clear_all_papers.py` | Wipe all papers for all faculty | Before a fresh re-fetch |
| `check_all.py` | Show paper counts and coverage stats | Anytime for a quick health check |

## `scripts/debug/` — Diagnostics

One-off scripts for troubleshooting. Not part of production flow.