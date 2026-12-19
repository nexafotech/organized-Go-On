import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.user import User, UserRole
from app.core.security import create_access_token

client = TestClient(app)

@pytest.fixture(scope="module")
def auth_headers():
    db = SessionLocal()
    try:
        admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()
        student_user = db.query(User).filter(User.role == UserRole.STUDENT).first()
        assert admin_user is not None
        assert student_user is not None
        admin_token = create_access_token(subject=str(admin_user.id), role="admin")
        student_token = create_access_token(subject=str(student_user.id), role="student")
        return {
            "admin": {"Authorization": f"Bearer {admin_token}"},
            "student": {"Authorization": f"Bearer {student_token}"},
        }
    finally:
        db.close()

PAGES = [
    "dashboard",
    "students",
    "faculty",
    "attendance",
    "sessions",
    "biometrics",
    "academic",
    "timetable",
    "assignments",
    "users",
    "settings",
    "notifications",
    "bulk-import",
    "password-control",
    "audit",
    "advisors",
    "app-updates",
    "faculty-accountability",
    "principal-management",
    "hod-management",
    "support-tickets",
]

def test_unauthorized_access():
    resp = client.get("/api/v1/admin/export/students/pdf")
    assert resp.status_code == 401

def test_forbidden_non_admin(auth_headers):
    resp = client.get("/api/v1/admin/export/students/pdf", headers=auth_headers["student"])
    assert resp.status_code == 403

def test_unsupported_page_returns_404(auth_headers):
    resp = client.get("/api/v1/admin/export/nonexistent_xyz/pdf", headers=auth_headers["admin"])
    assert resp.status_code == 404
    assert "not recognized" in resp.json()["detail"]

@pytest.mark.parametrize("page", PAGES)
def test_export_pdf_success(auth_headers, page):
    resp = client.get(f"/api/v1/admin/export/{page}/pdf", headers=auth_headers["admin"])
    assert resp.status_code == 200, f"Failed for page {page}: {resp.text}"
    assert resp.headers["content-type"].startswith("application/pdf")
    assert "attachment;" in resp.headers["content-disposition"]
    assert resp.headers["content-disposition"].endswith('.pdf"')
    assert resp.content.startswith(b"%PDF-"), f"Content is not valid PDF for {page}"
    assert len(resp.content) > 500

@pytest.mark.parametrize("page", PAGES)
def test_export_excel_success(auth_headers, page):
    resp = client.get(f"/api/v1/admin/export/{page}/excel", headers=auth_headers["admin"])
    assert resp.status_code == 200, f"Failed for page {page}: {resp.text}"
    assert resp.headers["content-type"].startswith("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    assert "attachment;" in resp.headers["content-disposition"]
    assert resp.headers["content-disposition"].endswith('.xlsx"')
    # ZIP magic bytes for openpyxl xlsx
    assert resp.content.startswith(b"PK\x03\x04"), f"Content is not valid XLSX for {page}"
    assert len(resp.content) > 1000


def test_export_aliases(auth_headers):
    """Verify URL aliases map cleanly without 404."""
    aliases = ["faculty-assignments", "subject-assignments", "classes", "subjects", "class-advisors"]
    for alias in aliases:
        resp = client.get(f"/api/v1/admin/export/{alias}/excel", headers=auth_headers["admin"])
        assert resp.status_code == 200, f"Alias {alias} failed: {resp.text}"


def test_export_default_format_and_trailing_slashes(auth_headers):
    """Verify route handles missing format (defaults to PDF) and trailing slashes."""
    resp1 = client.get("/api/v1/admin/export/assignments", headers=auth_headers["admin"])
    assert resp1.status_code == 200
    assert resp1.headers["content-type"].startswith("application/pdf")

    resp2 = client.get("/api/v1/admin/export/assignments/excel/", headers=auth_headers["admin"])
    assert resp2.status_code == 200
    assert resp2.headers["content-type"].startswith("application/vnd.openxmlformats")


def test_export_assignments_filters(auth_headers):
    """Verify assignments export handles search, class_id, subject_id, faculty_id filters."""
    resp = client.get("/api/v1/admin/export/assignments/excel?class_id=1&subject_id=1&search=test", headers=auth_headers["admin"])
    assert resp.status_code == 200
    assert resp.content.startswith(b"PK\x03\x04")

