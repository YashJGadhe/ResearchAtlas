import asyncio
import re
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("MONGO_DB_NAME", "research_atlas")

async def fix_paper_years():
    client = AsyncIOMotorClient(MONGO_URI)
    db = client[DB_NAME]
    papers_collection = db.papers

    current_year = datetime.now().year
    max_valid_year = current_year + 1
    min_valid_year = 1900

    print(f"Scanning all papers for invalid years (Less than {min_valid_year} or greater than {max_valid_year})...\n")

    # Fetch ALL papers (since we don't know if year is String or Int)
    all_papers = await papers_collection.find({}).to_list(length=None)
    
    bad_papers = []
    
    for paper in all_papers:
        raw_year = paper.get("year")
        if raw_year is None:
            continue
            
        try:
            # Convert string "1864" to integer 1864 for comparison
            year_int = int(raw_year)
            if year_int < min_valid_year or year_int > max_valid_year:
                bad_papers.append(paper)
        except (ValueError, TypeError):
            # If it's not even a number (e.g., "Unknown"), flag it
            bad_papers.append(paper)

    print(f"Found {len(bad_papers)} papers with invalid years.\n")

    fixed_count = 0
    manual_fix_needed = 0

    for paper in bad_papers:
        paper_id = paper["_id"]
        bad_year = paper.get("year")
        title = paper.get("title", "Unknown Title")
        date_str = paper.get("date", "")

        print(f"ID: {paper_id}")
        print(f"Title: {title[:80]}...")
        print(f"Current (Bad) Year: {bad_year} | Date Field: {date_str}")

        found_year = None
        
        # 1. Check the 'date' field (e.g., "2010-05-15" or "2010")
        if date_str:
            match = re.search(r'\b(19\d{2}|20\d{2})\b', str(date_str))
            if match:
                found_year = int(match.group(1))
                
        # 2. If not found in date, check the title
        if not found_year and title:
            match = re.search(r'\b(19\d{2}|20\d{2})\b', title)
            if match:
                found_year = int(match.group(1))

        # 3. Validate the found year
        if found_year and min_valid_year <= found_year <= max_valid_year:
            # Save as an INTEGER so future queries work correctly
            await papers_collection.update_one(
                {"_id": paper_id},
                {"$set": {"year": int(found_year)}}
            )
            print(f"✅ FIXED: Updated year from {bad_year} to {found_year}\n")
            fixed_count += 1
        else:
            print(f"❌ MANUAL FIX NEEDED: Could not auto-detect a valid year.\n")
            manual_fix_needed += 1

    print("="*50)
    print("SUMMARY:")
    print(f"Auto-fixed: {fixed_count}")
    print(f"Needs manual review: {manual_fix_needed}")
    print("="*50)

    client.close()

if __name__ == "__main__":
    asyncio.run(fix_paper_years())