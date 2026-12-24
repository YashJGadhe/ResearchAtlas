from pymongo import MongoClient
import re

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]
papers = db.publications

def get_author_fingerprint(name: str):
    """
    Creates a fingerprint: (First 4 letters of surname, Initials)
    "Gaurkhede A." -> ("gaur", {"a"})
    "Gourkhede A." -> ("gour", {"a"})
    "Dr. A Gaurkhede" -> ("gaur", {"a"})
    """
    if not name: return "", set()
    # Remove titles
    clean = re.sub(r"^(dr|prof|professor|mr|mrs|ms)\.?\s+", "", str(name).strip(), flags=re.IGNORECASE)
    clean = re.sub(r"[^\w\s]", "", clean).strip()
    
    parts = clean.split()
    if not parts: return "", set()
    if len(parts) == 1: return parts[0][:4].lower(), set()
    
    surname = parts[-1][:4].lower() # Only check first 4 letters
    initials = {p[0].lower() for p in parts[:-1] if p}
    return surname, initials

def is_same_author(name1: str, name2: str) -> bool:
    s1, i1 = get_author_fingerprint(name1)
    s2, i2 = get_author_fingerprint(name2)
    
    if not s1 or not s2: return False
    
    # 1. First 4 letters of surname must match exactly
    if s1 != s2: return False
    
    # 2. Initials must overlap (at least one match)
    if not i1 or not i2: return i1 == i2
    return bool(i1 & i2)

def dedup_authors(authors: list[str]) -> list[str]:
    if not authors: return []
    cleaned = []
    for a in authors:
        if not a: continue
        # Check against what we've already kept
        if not any(is_same_author(a, kept) for kept in cleaned):
            cleaned.append(a.strip())
    return cleaned

# --- RUN THE CLEANUP ---
total_scanned = 0
total_fixed = 0

print("Scanning database for duplicate authors...")

for p in papers.find({}):
    total_scanned += 1
    old_authors = p.get("authors", [])
    
    if not old_authors: continue

    new_authors = dedup_authors(old_authors)
    
    if len(new_authors) != len(old_authors):
        papers.update_one(
            {"_id": p["_id"]},
            {"$set": {"authors": new_authors}}
        )
        total_fixed += 1
        print(f"Fixed: {p.get('title')[:50]}...")
        print(f"  Old ({len(old_authors)}): {old_authors}")
        print(f"  New ({len(new_authors)}): {new_authors}\n")

print(f"\n✅ Done. Scanned {total_scanned} papers. Fixed {total_fixed} papers.")