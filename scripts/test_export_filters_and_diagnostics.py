import io
import openpyxl
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.user import User, UserRole
from app.core.security import create_access_token

client = TestClient(app)

db = SessionLocal()
admin_user = db.query(User).filter(User.role == UserRole.ADMIN, User.username == "admin").first()
token = create_access_token(subject=str(admin_user.id), role="admin")
headers = {"Authorization": f"Bearer {token}"}
db.close()

print("=== TESTING EXPORT FILTERS & DIAGNOSTICS ===")

# 1. Filtered Support Tickets
resp = client.get("/api/v1/admin/export/support-tickets/excel?status=NEW", headers=headers)
assert resp.status_code == 200, f"Filtered support-tickets failed: {resp.text}"
wb = openpyxl.load_workbook(io.BytesIO(resp.content))
print(f"Support Tickets status=NEW Excel: {resp.status_code}, Max row: {wb.active.max_row}")

# 2. Filtered Support Tickets by Priority
resp = client.get("/api/v1/admin/export/support-tickets/pdf?priority=HIGH", headers=headers)
assert resp.status_code == 200, f"Filtered support-tickets PDF failed: {resp.text}"
assert resp.content.startswith(b"%PDF-")
print(f"Support Tickets priority=HIGH PDF: {resp.status_code}, Bytes: {len(resp.content):,}")

# 3. Aliases for support-tickets
for alias in ["tickets", "support_tickets", "support"]:
    r = client.get(f"/api/v1/admin/export/{alias}/excel", headers=headers)
    assert r.status_code == 200, f"Alias {alias} failed: {r.status_code}"
    print(f"Alias '{alias}': 200 OK")

# 4. Aliases for principal-management
for alias in ["principals", "principal_management", "principal-accounts"]:
    r = client.get(f"/api/v1/admin/export/{alias}/excel", headers=headers)
    assert r.status_code == 200, f"Alias {alias} failed: {r.status_code}"
    print(f"Alias '{alias}': 200 OK")

# 5. Aliases for hod-management
for alias in ["hods", "hod_management", "hod-accounts"]:
    r = client.get(f"/api/v1/admin/export/{alias}/excel", headers=headers)
    assert r.status_code == 200, f"Alias {alias} failed: {r.status_code}"
    print(f"Alias '{alias}': 200 OK")

# 6. Diagnostic 404 for unrecognized page
r_err = client.get("/api/v1/admin/export/unrecognized_random_xyz/pdf", headers=headers)
assert r_err.status_code == 404
detail = r_err.json()["detail"]
assert "Export page 'unrecognized_random_xyz' is not recognized" in detail
assert "support-tickets" in detail
assert "principal-management" in detail
assert "hod-management" in detail
print(f"Diagnostic 404 verified: {detail[:120]}...")

print("\nALL FILTER AND DIAGNOSTIC TESTS PASSED!")
