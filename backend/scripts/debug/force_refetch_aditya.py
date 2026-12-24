import requests

BASE_URL = "http://127.0.0.1:8000"
TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI2YWFjMDQwY2U1OWZlNDkyNGIyOTlmNjgiLCJyb2xlIjoiYWRtaW4iLCJleHAiOjE3OTAxODExMDksImlhdCI6MTc5MDE3MzkwOX0.G8IkFVCoITVlo9v3AY-Lu-jV_kKtFV7lmSkfz1NWwpo"     # ← replace
FACULTY_ID = "6aac16cc713de27a15309f2c"    # Aditya Turankar

r = requests.post(
    f"{BASE_URL}/papers/fetch",
    headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
    },
    json={
        "faculty_id": FACULTY_ID,
        "sources": ["orcid", "scopus"],
        "force": True,        # ← this bypasses the 24h cache
    },
    timeout=180,
)
r.raise_for_status()
result = r.json()
print("Fetch result:")
print(f"  faculty:  {result.get('faculty_name')}")
print(f"  cached:   {result.get('cached')}")
print(f"  total:    {result.get('total')}")
print(f"  inserted: {result.get('inserted')}")
print(f"  updated:  {result.get('updated')}")
print(f"  status:   {result.get('status')}")
print(f"  errors:   {result.get('per_source_errors')}")