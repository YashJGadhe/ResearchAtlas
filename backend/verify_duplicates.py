from pymongo import MongoClient
import re

# --- CONNECT TO DB ---
c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]
papers = db.publications

# --- COPY THE EXACT LOGIC FROM papers_service.py ---
def _parse_author_name(name: str) -> tuple[str, set[str]]:
    if not name:
        return "", set()
    clean = re.sub(r"^(dr|prof|professor|mr|mrs|ms)\.?\s+", "", str(name).strip(), flags=re.IGNORECASE)
    clean = re.sub(r"[^\w\s]", "", clean).strip()
    parts = clean.split()
    if not parts:
        return "", set()
    if len(parts) == 1:
        return parts[0].lower(), set()
    surname = parts[-1].lower()
    initials = {p[0].lower() for p in parts[:-1] if p}
    return surname, initials

def _is_same_author(name1: str, name2: str) -> bool:
    s1, i1 = _parse_author_name(name1)
    s2, i2 = _parse_author_name(name2)
    
    if not s1 or not s2:
        return False
        
    # Surname check with slight typo tolerance (Gaur/Gour)
    if s1 != s2:
        if len(s1) == len(s2):
            diffs = sum(1 for a, b in zip(s1, s2) if a != b)
            if diffs > 2: return False
        elif abs(len(s1) - len(s2)) > 2:
            return False
            
    # Initials check
    if not i1 or not i2:
        return i1 == i2
    return bool(i1 & i2)

# --- RUN THE AUDIT ---
def verify():
    total_scanned = 0
    papers_with_duplicates = 0
    total_duplicates_found = 0

    print("🔍 Scanning all papers for author duplicates...\n")

    for p in papers.find({}):
        total_scanned += 1
        authors = p.get("authors", [])
        
        if len(authors) < 2:
            continue

        duplicates_in_paper = []
        seen_authors = []

        for a in authors:
            # Check if this author matches anyone we've already seen
            match = None
            for kept in seen_authors:
                if _is_same_author(a, kept):
                    match = kept
                    break
            
            if match:
                duplicates_in_paper.append(f"'{a}' matches '{match}'")
            else:
                seen_authors.append(a)

        # If we found duplicates, print them
        if duplicates_in_paper:
            papers_with_duplicates += 1
            total_duplicates_found += len(duplicates_in_paper)
            print(f"❌ Paper: {p.get('title')[:70]}")
            print(f"   Authors: {authors}")
            for d in duplicates_in_paper:
                print(f"   -> Duplicate: {d}")
            print()

    print("="*60)
    if papers_with_duplicates == 0:
        print(f"✅ SUCCESS: Scanned {total_scanned} papers. No duplicates found!")
    else:
        print(f"⚠️ WARNING: Scanned {total_scanned} papers.")
        print(f"   Found {papers_with_duplicates} papers with {total_duplicates_found} total duplicate authors.")
    print("="*60)

if __name__ == "__main__":
    verify()