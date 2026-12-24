from app.services.papers_merger import merge_papers
import json

# Simulate the exact inputs for one paper — from ORCID + GS + Scopus
orcid_paper = {
    "source": "orcid",
    "title": "VisionGuide: Empowering Independence for the Visually Impaired",
    "authors": ["Channawar R."],
    "author_affiliations": [],       # ORCID has none
    "year": 2026,
    "doi": "10.1007/978-3-032-02949-2_31",
    "work_type": "conference-paper",
    "sources": ["orcid"],
}

gs_paper = {
    "source": "google_scholar",
    "title": "VisionGuide: Empowering Independence for the Visually Impaired",
    "authors": ["Channawar R."],
    "author_affiliations": [],       # GS has none
    "year": 2026,
    "doi": None,
    "work_type": None,
    "sources": ["google_scholar"],
}

scopus_paper = {
    "source": "scopus",
    "title": "VisionGuide: Empowering Independence for the Visually Impaired",
    "authors": ["Channawar R."],
    "author_affiliations": [
        {"name": "Channawar R.", "affiliation": "G.H. Raisoni College of Engineering, Nagpur"}
    ],
    "year": 2026,
    "doi": "10.1007/978-3-032-02949-2_31",
    "work_type": "Conference Paper",
    "sources": ["scopus"],
}

merged = merge_papers([orcid_paper, gs_paper, scopus_paper])

print(f"Merged: {len(merged)}")
print()
if merged:
    m = merged[0]
    print("top-level author_affiliations:")
    print(json.dumps(m.get("author_affiliations"), indent=2))
    print()
    print("sources:", m.get("sources"))
    print()
    print("per_source keys:", list((m.get("per_source") or {}).keys()))