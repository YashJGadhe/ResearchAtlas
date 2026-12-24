from pymongo import MongoClient
import difflib
import re

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]
papers = db.publications

def get_surname(name):
    clean = re.sub(r"^(dr|prof|professor|mr|mrs|ms)\.?\s+", "", str(name).strip(), flags=re.IGNORECASE)
    clean = re.sub(r"[^\w\s]", "", clean).strip()
    parts = clean.split()
    if not parts: return ""
    return parts[-1].lower()

def is_same_author(name1, name2):
    s1 = get_surname(name1)
    s2 = get_surname(name2)
    if not s1 or not s2: return False
    
    # Calculate string similarity (0.0 to 1.0)
    # Gaurkhede vs Gourkhede will be ~0.9 (90% match)
    similarity = difflib.SequenceMatcher(None, s1, s2).ratio()
    
    # If surnames are 80% similar, and first letters match, it's a typo
    if similarity > 0.8 and s1[0] == s2[0]:
        return True
    return False

fixed = 0
for p in papers.find({}):
    authors = p.get("authors", [])
    if len(authors) < 2: continue
    
    cleaned = []
    for a in authors:
        if not any(is_same_author(a, kept) for kept in cleaned):
            cleaned.append(a)
            
    if len(cleaned) != len(authors):
        papers.update_one({"_id": p["_id"]}, {"$set": {"authors": cleaned}})
        print(f"Fixed: {p.get('title')[:40]}... -> {cleaned}")
        fixed += 1

print(f"✅ Done. Fixed {fixed} papers.")