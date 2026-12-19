import urllib.request
import urllib.parse
import io
import openpyxl
from app.core.database import SessionLocal
from app.models.user import User, UserRole
from app.core.security import create_access_token

db = SessionLocal()
admin_user = db.query(User).filter(User.role == UserRole.ADMIN, User.username == "admin").first()
if not admin_user:
    admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()
tok = create_access_token(str(admin_user.id), role="admin")
db.close()

headers = {"Authorization": f"Bearer {tok}"}
base_url = "http://127.0.0.1:8000/api/v1/admin/export"

TESTS = [
    ("1. Support & Helpdesk Inbox (PDF)", f"{base_url}/support-tickets/pdf", "pdf"),
    ("2. Support & Helpdesk Inbox (Excel)", f"{base_url}/support-tickets/excel", "excel"),
    ("3. HOD Accounts (PDF)", f"{base_url}/hod-management/pdf", "pdf"),
    ("4. HOD Accounts (Excel)", f"{base_url}/hod-management/excel", "excel"),
    ("5. Principal Accounts (PDF)", f"{base_url}/principal-management/pdf", "pdf"),
    ("6. Principal Accounts (Excel)", f"{base_url}/principal-management/excel", "excel"),
]

print("=== VERIFYING ALL 6 EXPORTS ON LIVE SERVER (http://127.0.0.1:8000) ===\n")

all_ok = True

for title, url, fmt in TESTS:
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req) as resp:
            content = resp.read()
            status = resp.status
            content_type = resp.headers.get("Content-Type")
            disposition = resp.headers.get("Content-Disposition")
            print(f"[{title}]")
            print(f"  URL: {url}")
            print(f"  Status: {status} OK")
            print(f"  Content-Type: {content_type}")
            print(f"  Content-Disposition: {disposition}")
            print(f"  Bytes: {len(content):,} bytes")

            if fmt == "pdf":
                assert content.startswith(b"%PDF-"), "Invalid PDF signature!"
                assert "application/pdf" in content_type
                print("  Verification: VALID PDF (%PDF- signature verified)\n")
            elif fmt == "excel":
                assert content.startswith(b"PK\x03\x04"), "Invalid Excel signature!"
                wb = openpyxl.load_workbook(io.BytesIO(content))
                sheet = wb.active
                print(f"  Verification: VALID EXCEL (.xlsx loadable, Sheet: '{sheet.title}', Rows: {sheet.max_row}, Cols: {sheet.max_column})\n")

    except Exception as e:
        print(f"[{title}] FAILED: {e}")
        all_ok = False

if all_ok:
    print("SUCCESS: ALL 6 EXPORT COMBINATIONS RETURNED 200 OK WITH VALID DATA ON LIVE SERVER!")
else:
    print("FAILURE ON LIVE SERVER!")
