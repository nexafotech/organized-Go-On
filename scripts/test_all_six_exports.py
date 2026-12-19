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
if not admin_user:
    admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()
token = create_access_token(subject=str(admin_user.id), role="admin")
headers = {"Authorization": f"Bearer {token}"}
db.close()

print(f"Testing with Admin ID {admin_user.id} ({admin_user.username})")

TEST_CASES = [
    ("Support & Helpdesk Inbox (PDF)", "/api/v1/admin/export/support-tickets/pdf", "pdf"),
    ("Support & Helpdesk Inbox (Excel)", "/api/v1/admin/export/support-tickets/excel", "excel"),
    ("HOD Accounts (PDF)", "/api/v1/admin/export/hod-management/pdf", "pdf"),
    ("HOD Accounts (Excel)", "/api/v1/admin/export/hod-management/excel", "excel"),
    ("Principal Accounts (PDF)", "/api/v1/admin/export/principal-management/pdf", "pdf"),
    ("Principal Accounts (Excel)", "/api/v1/admin/export/principal-management/excel", "excel"),
]

all_passed = True

for label, url, fmt in TEST_CASES:
    resp = client.get(url, headers=headers)
    print(f"\n--- {label} ---")
    print(f"URL: {url}")
    print(f"Status: {resp.status_code}")
    print(f"Content-Type: {resp.headers.get('content-type')}")
    print(f"Content-Disposition: {resp.headers.get('content-disposition')}")
    print(f"Byte Length: {len(resp.content):,} bytes")

    if resp.status_code != 200:
        print(f"FAILED: {resp.text}")
        all_passed = False
        continue

    if fmt == "pdf":
        assert resp.content.startswith(b"%PDF-"), "Invalid PDF signature!"
        assert resp.headers["content-type"].startswith("application/pdf")
        print("  -> Valid PDF stream confirmed (%PDF- signature present).")
    elif fmt == "excel":
        assert resp.content.startswith(b"PK\x03\x04"), "Invalid Excel signature!"
        wb = openpyxl.load_workbook(io.BytesIO(resp.content))
        sheet = wb.active
        print(f"  -> Valid Excel workbook confirmed. Sheet title: '{sheet.title}', Max row: {sheet.max_row}, Max col: {sheet.max_column}")
        assert sheet.max_row >= 4, "Excel sheet does not have headers!"

print("\n=======================================================")
if all_passed:
    print("ALL 6 EXPORT COMBINATIONS VERIFIED SUCCESSFULLY!")
else:
    print("SOME EXPORT TESTS FAILED!")
print("=======================================================")
