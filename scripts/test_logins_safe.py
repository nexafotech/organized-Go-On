from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.user import User

client = TestClient(app)

print("=== SAFE AUTHENTICATION VERIFICATION TEST ===")

# Test admin
for uname, pw in [("admin", "admin123"), ("admin", "AdminPass123!"), ("admin", "TestPass123!")]:
    r = client.post("/api/v1/auth/login", json={"username_or_email": uname, "password": pw})
    if r.status_code == 200:
        print(f"User '{uname}' login: SUCCESS (200)")
        break
    else:
        print(f"User '{uname}' with candidate pw: Failed ({r.status_code})")

# Test faculty fac01, fac02
for uname in ["fac01", "fac02", "fac05"]:
    for pw in ["FacultyPass123!", "TestPass123!", "fac123"]:
        r = client.post("/api/v1/auth/login", json={"username_or_email": uname, "password": pw})
        if r.status_code == 200:
            print(f"User '{uname}' login: SUCCESS (200)")
            break

# Test student
for uname in ["721025149001", "721025149002"]:
    for pw in ["StudentPass123!", "TestPass123!", "student123"]:
        r = client.post("/api/v1/auth/login", json={"username_or_email": uname, "password": pw})
        if r.status_code == 200:
            print(f"User '{uname}' login: SUCCESS (200)")
            break

# Test dedicated test accounts from test suite
for uname in ["admin_test_root", "super_admin_tester", "export_admin_tester"]:
    r = client.post("/api/v1/auth/login", json={"username_or_email": uname, "password": "TestPass123!"})
    if r.status_code == 200:
        print(f"Test user '{uname}' login: SUCCESS (200)")
    else:
        print(f"Test user '{uname}' login: Failed ({r.status_code})")
