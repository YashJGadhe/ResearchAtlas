import requests
from openpyxl import load_workbook
from io import BytesIO

BASE_URL = "http://127.0.0.1:8000"

# Login
r = requests.post(
    f"{BASE_URL}/auth/login",
    json={"email": "shruti.thakur@raisoni.net", "password": "Admin@123"},
)
token = r.json()["access_token"]

# Download the Excel
r = requests.get(
    f"{BASE_URL}/export/excel",
    headers={"Authorization": f"Bearer {token}"},
)
print(f"Download status: {r.status_code}")
print(f"Content-Type:    {r.headers.get('content-type')}")
print(f"Size:            {len(r.content)} bytes")
print()

# Load it into memory
wb = load_workbook(BytesIO(r.content))
ws = wb.active

print(f"Sheet name: {ws.title}")
print(f"Rows:       {ws.max_row}")
print(f"Columns:    {ws.max_column}")
print()

# Print header row
print("Header row:")
for i, cell in enumerate(ws[1], start=1):
    print(f"  Col {i}: {cell.value}")
print()

# Print first 3 data rows
print("First 3 faculty rows:")
for row_idx in range(2, min(5, ws.max_row + 1)):
    print(f"  --- Row {row_idx} ---")
    for col_idx, cell in enumerate(ws[row_idx], start=1):
        header = ws.cell(row=1, column=col_idx).value
        print(f"    {header}: {cell.value}")
    print()