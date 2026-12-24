"""
Test that the merger preserves author_affiliations.
"""

from app.services.papers_merger import merge_papers

# Simulate a single paper from Scopus
sample_paper = {
    "source": "scopus",
    "title": "Test Paper Title",
    "authors": ["Author A", "Author B"],
    "author_affiliations": [
        {"name": "Author A", "affiliation": "G.H. Raisoni College of Engineering"},
        {"name": "Author B", "affiliation": "IIT Bombay"},
    ],
    "year": 2024,
    "doi": "10.1000/test",
    "work_type": "Article",
    "sources": ["scopus"],
}

# Run the merger
merged = merge_papers([sample_paper])

print(f"Merged result count: {len(merged)}")
print()
if merged:
    m = merged[0]
    print(f"Top-level keys: {sorted(m.keys())}")
    print()
    print(f"author_affiliations in merged: {m.get('author_affiliations')}")
    print()
    print(f"sources: {m.get('sources')}")