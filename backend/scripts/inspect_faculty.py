import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import json
from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

d = db.faculty.find_one({"name": {"$regex": "shruti", "$options": "i"}})
if not d:
    print("No faculty found matching 'shruti'")
else:
    print("Faculty doc keys:")
    for k in sorted(d.keys()):
        print(f"  {k}")

    print()
    print("Full faculty doc (truncated):")
    print(json.dumps(d, indent=2, default=str)[:2500])