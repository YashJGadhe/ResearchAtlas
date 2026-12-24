from pymongo import MongoClient
import re
import difflib

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]
papers = db.publications

def get_surname_and_initials(name: str):
    if not name: return "", set()
    # Remove titles and punctuation
    clean = re.sub(r"^(dr|prof|professor|mr|mrs|ms)\.?\s+", "", str(name).strip(), flags=re.IGNORECASE)
    clean = re.sub(r"[^\w\s]", "", clean).strip()
    
    parts = clean.split()
    if not parts: return "", set()
    if len(parts) == 1: return parts[0].lower(), set()
    
    surname = parts[-1].lower()
    initials = {p[0].lower() for p in parts[:-1] if p}
    return surname, initials

def is_truly_same_author(name1, name2):
    s1, i1 = get_surname_and_initials(name1)
    s2, i2 = get_surname_and_initials(name2)
    
    if not s1 or not s2: return False
    
    # 1. Surname MUST match exactly or be 90% similar (catches Gaur vs Gour)
    similarity = difflib.SequenceMatcher(None, s1, s2).ratio()
    if similarity < 0.85:
        return False # If surnames are totally different (Khan vs Ahmed), reject immediately
        
    # 2. Initials MUST overlap
    if not i1 or not i2:
        return i1 == i2
    return bool(i1 & i2)

print("🔍 Scanning all papers for TRUE author duplicates...\n")

total_scanned = 0
papers_with_dupes = 0

for p in papers.find({}):
    total_scanned += 1
    authors = p.get("authors", [])
    
    if len(authors) < 2: continue

    dupes = []
    seen = []

    for a in authors:
        match = None
        for kept in seen:
            if is_truly_same_author(a, kept):
                match = kept
                break
        
        if match:
            dupes.append(f"'{a}' matches '{match}'")
        else:
            seen.append(a)

    if dupes:
        papers_with_dupes += 1
        print(f"❌ {p.get('title')[:60]}...")
        print(f"   Authors: {authors}")
        for d in dupes:
            print(f"   -> {d}")
        print()

print("="*60)
if papers_with_dupes == 0:
    print(f"✅ SUCCESS: Scanned {total_scanned} papers. ZERO actual duplicates found!")
else:
    print(f"⚠️ WARNING: Found {papers_with_dupes} papers with ACTUAL duplicates.")
print("="*60)