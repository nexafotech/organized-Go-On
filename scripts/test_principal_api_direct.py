import requests

API_URL = "http://127.0.0.1:8000"
resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "principal", "password": "PrincipalPass123!"})
token = resp.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}
r = requests.get(f"{API_URL}/api/v1/principal/dashboard", headers=headers)
print("Principal dashboard status:", r.status_code)
print("Response JSON:")
print(r.json())
