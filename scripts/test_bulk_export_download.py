import sys
sys.path.insert(0, '.')
import requests

BASE_URL = "http://127.0.0.1:8000"
res = requests.post(f"{BASE_URL}/api/v1/auth/login", json={"username_or_email": "admin", "password": "AdminPass123!"})
token = res.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# Test PDF
res_pdf = requests.get(f"{BASE_URL}/api/v1/admin/export/bulk-import/pdf", headers=headers)
print(f"Export PDF status: {res_pdf.status_code}, length: {len(res_pdf.content)}, type: {res_pdf.headers.get('content-type')}")
assert res_pdf.status_code == 200
assert res_pdf.content[:4] == b'%PDF'

# Test Excel
res_xlsx = requests.get(f"{BASE_URL}/api/v1/admin/export/bulk-import/excel", headers=headers)
print(f"Export Excel status: {res_xlsx.status_code}, length: {len(res_xlsx.content)}, type: {res_xlsx.headers.get('content-type')}")
assert res_xlsx.status_code == 200
assert len(res_xlsx.content) > 1000

print("Bulk-import export controls verified successfully!")
