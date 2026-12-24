from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["research_atlas"]

print("Users:")
for u in db.users.find({}, {"email": 1, "role": 1, "is_active": 1}):
    print(f"  {u.get('email')} | role={u.get('role')} | active={u.get('is_active', True)}")

print()
print("Total:", db.users.count_documents({}))