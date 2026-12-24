import requests
from pymongo import MongoClient

BASE_URL = "http://127.0.0.1:8000"

# Login as admin
r = requests.post(
    f"{BASE_URL}/auth/login",
    json={"email": "shruti.thakur@raisoni.net", "password": "Admin@123"},
)
token = r.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# Fetch all analytics
r = requests.get(f"{BASE_URL}/export/analytics", headers=headers)
print(f"Analytics status: {r.status_code}")

# Instead of downloading, let's inspect the raw analytics service output
# We can do this by querying the faculty list and checking the data
r = requests.get(f"{BASE_URL}/faculty/metrics", headers=headers)
metrics = r.json().get("items", [])

print(f"\nGS Paper count per faculty (from metrics):")
for m in metrics[:5]:
    gs = m.get("google_scholar") or {}
    print(f"  {m['faculty_name'][:30]:<32} → {gs.get('paper_count', 0)} GS papers, "
          f"{gs.get('citation_count', 0)} citations")

print("\nNow fetch the analytics Excel to verify GS Papers column will fill...")