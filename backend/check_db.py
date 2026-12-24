from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
dbs = ["research_atlas", "researchatlas_new"]

for db_name in dbs:
    db = c[db_name]
    print(f"\n--- Checking {db_name} ---")
    
    # Check for Kidney
    kidney_count = db.publications.count_documents({"title": {"$regex": "Kidney", "$options": "i"}})
    print(f"Kidney papers: {kidney_count}")
    
    # Check for Madankar
    madankar_count = db.publications.count_documents({"faculty_name": {"$regex": "Madankar", "$options": "i"}})
    print(f"Madankar papers: {madankar_count}")