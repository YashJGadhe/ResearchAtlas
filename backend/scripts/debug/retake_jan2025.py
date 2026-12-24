import requests

BASE_URL = "http://127.0.0.1:8000"
TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI2YWFjMDQwY2U1OWZlNDkyNGIyOTlmNjgiLCJyb2xlIjoiYWRtaW4iLCJleHAiOjE3ODk4MTk1MTUsImlhdCI6MTc4OTgxMjMxNX0.I4hIOyhyhpSC1gu68C-d8Vsz_h7qM0IhNKZ9eRK3oo0"

r = requests.post(
    f"{BASE_URL}/snapshot/take",
    headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
    },
    json={"year": 2025, "month": 1},
)
r.raise_for_status()
print(r.json())