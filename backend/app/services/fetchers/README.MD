# Fetcher Services

Each fetcher module exposes two async functions:

- `fetch_metrics(id) -> dict`   — returns aggregate metrics for Excel
- `fetch_papers(id) -> list`    — reserved for future paper-level data

## Return shape of `fetch_metrics`

```python
{
    "paper_count": int,
    "citation_count": int,
    "h_index": int,
    "i_index": int | None,       # GS only
    "profile_link": str,
    "status": "success" | "partial" | "failed",
    "error": str | None
}