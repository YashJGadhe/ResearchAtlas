from pymongo import MongoClient
import re

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

def get_initials_and_surname(name):
    """Simple parser to get initials and surname"""
    name = re.sub(r'[^\w\s]', '', str(name)).strip()
    parts = name.split()
    if not parts: return "", set()
    surname = parts[-1].lower()
    initials = {p[0].lower() for p in parts[:-1] if p}
    return surname, initials

def is_same_author(name1, name2):
    s1, i1 = get_initials_and_surname(name1)
    s2, i2 = get_initials_and_surname(name2)
    
    # 1. Fuzzy match surnames (handles Gaurkhede vs Gourkhede)
    if not (s1 in s2 or s2 in s1):
        return False
        
    # 2. Match initials
    if not i1 or not i2:
        return i1 == i2
    return bool(i1 & i2) # If they share at least one initial

def clean():
    papers = list(db.publications.find({}))
    fixed_count = 0

    for p in papers:
        authors = p.get("authors", [])
        if not authors or len(authors) < 2:
            continue
            
        clean_list = []
        for a in authors:
            if not any(is_same_author(a, kept) for kept in clean_list):
                clean_list.append(a)
                
        if len(clean_list) != len(authors):
            db.publications.update_one(
                {"_id": p["_id"]}, 
                {"$set": {"authors": clean_list}}
            )
            fixed_count += 1
            print(f"Fixed: {p.get('title')[:50]}... -> {clean_list}")

    print(f"\n✅ Cleaned {fixed_count} papers.")

if __name__ == "__main__":
    clean()