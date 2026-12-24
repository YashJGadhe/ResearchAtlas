from pymongo import MongoClient
import re

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]
papers = db.publications

def get_author_fingerprint(name: str):
    if not name: return "", set()
    clean = re.sub(r"^(dr|prof|professor|mr|mrs|ms)\.?\s+", "", str(name).strip(), flags=re.IGNORECASE)
    clean = re.sub(r"[^\w\s]", "", clean).strip()
    parts = clean.split()
    if not parts: return "", set()
    if len(parts) == 1: return parts[0][:4].lower(), set()
    
    surname = parts[-1][:5].lower() 
    initials = {p[0].lower() for p in parts[:-1] if p}
    return surname, initials

def is_same_author(name1: str, name2: str) -> bool:
    s1, i1 = get_author_fingerprint(name1)
    s2, i2 = get_author_fingerprint(name2)
    
    if not s1 or not s2: return False
    
    # 1. Surname match with typo tolerance (Levenshtein-like logic)
    if s1 != s2:
        if len(s1) == len(s2):
            # Allow up to 2 different characters (catches Gaurkhede vs Gourkhede)
            diffs = sum(1 for a, b in zip(s1, s2) if a != b)
            if diffs > 2:
                return False
        elif abs(len(s1) - len(s2)) > 2:
            return False
            
    # 2. Initials must overlap
    if not i1 or not i2: return i1 == i2
    return bool(i1 & i2)

def clean_authors_list(authors: list[str]) -> list[str]:
    if not authors: return []
    cleaned = []
    for a in authors:
        if not a: continue
        if not any(is_same_author(a, kept) for kept in cleaned):
            cleaned.append(a.strip())
    return cleaned

# --- RUN THE CLEANUP ---
total_scanned = 0
total_fixed = 0

print("Scanning all papers for fuzzy typos...")

for p in papers.find({}):
    total_scanned += 1
    old_authors = p.get("authors", [])
    
    if not old_authors: continue

    new_authors = clean_authors_list(old_authors)
    
    if len(new_authors) != len(old_authors):
        papers.update_one(
            {"_id": p["_id"]},
            {"$set": {"authors": new_authors}}
        )
        total_fixed += 1
        print(f"\nFixed: {p.get('title')[:50]}...")
        print(f"  Old ({len(old_authors)}): {old_authors}")
        print(f"  New ({len(new_authors)}): {new_authors}")

print(f"\n✅ Done. Scanned {total_scanned} papers. Fixed {total_fixed} papers.")