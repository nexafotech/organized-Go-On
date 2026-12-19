import requests

API_URL = "http://127.0.0.1:8000"

for user, pwd in [
    ("principal", "PrincipalPass123!"),
    ("hod_cse", "HodPass123!"),
    ("mathu", "FacultyPass123!"),
    ("admin", "AdminPass123!")
]:
    try:
        r = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": user, "password": pwd})
        print(f"Login {user}: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            print(f"  Role: {data.get('role')}, Token: {data.get('access_token')[:20]}...")
        else:
            print(f"  Error: {r.text}")
    except Exception as e:
        print(f"Login {user} failed: {e}")
