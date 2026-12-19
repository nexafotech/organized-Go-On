"""
Test Suite for HOD and Principal Admin Excel and PDF Exports.

Covers:
1. Super Admin exports for Principal Management (Excel & PDF)
2. Super Admin exports for HOD Management (Excel & PDF)
3. Principal reports exports (College Attendance & Department Performance - Excel & PDF)
4. HOD reports exports (Department Attendance & Substitutions - Excel & PDF)
5. Super Admin cross-panel export access to Principal & HOD report endpoints
6. Empty dataset handling with clean messaging and table spanning (no 500s)
7. Security & Role-Based Access Control (401 unauthenticated, 403 forbidden for unauthorized roles, department scoping)
"""

import io
import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
import openpyxl

from app.main import app
from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.user import User, UserRole, Faculty
from app.models.student import Student

client = TestClient(app)


@pytest.fixture(scope="module")
def db():
    db_session = SessionLocal()
    try:
        yield db_session
    finally:
        db_session.close()


def get_token_for(username: str, role: UserRole, db: Session, dept: str = "Computer Science") -> str:
    user = db.query(User).filter(User.username == username).first()
    if not user:
        user = User(
            username=username,
            email=f"{username}@college.edu",
            hashed_password=get_password_hash("TestPass123!"),
            role=role,
            is_active=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    if role == UserRole.STUDENT:
        stu = db.query(Student).filter(Student.user_id == user.id).first()
        if not stu:
            stu = Student(
                user_id=user.id,
                roll_number=f"ROLL-{user.username}",
                full_name=f"Student {user.username}",
                department=dept,
                is_active=True
            )
            db.add(stu)
            db.commit()

    if role in [UserRole.FACULTY, UserRole.HOD, UserRole.PRINCIPAL]:
        fac = db.query(Faculty).filter(Faculty.user_id == user.id).first()
        if not fac:
            fac = Faculty(
                user_id=user.id,
                employee_id=f"EMP-{user.username}",
                full_name=f"Dr. {user.username}",
                department=dept,
                created_at=datetime.now(timezone.utc),
            )
            db.add(fac)
            db.commit()
        elif fac.department != dept:
            fac.department = dept
            db.commit()

    # Generate token safely without modifying existing user credentials
    from app.core.security import create_access_token
    access_token = create_access_token(
        subject=user.id,
        role=user.role.value if hasattr(user.role, 'value') else str(user.role)
    )
    user.is_active = True
    user.session_token = access_token
    user.failed_login_attempts = 0
    user.locked_until = None
    db.commit()
    return access_token


@pytest.fixture(scope="module")
def tokens(db):
    admin_tok = get_token_for("export_admin_tester", UserRole.ADMIN, db, "Main Administration")
    principal_tok = get_token_for("export_principal_tester", UserRole.PRINCIPAL, db, "Engineering Campus")
    hod_tok = get_token_for("export_hod_tester", UserRole.HOD, db, "Computer Science")
    faculty_tok = get_token_for("export_faculty_tester", UserRole.FACULTY, db, "Computer Science")
    student_tok = get_token_for("export_student_tester", UserRole.STUDENT, db, "Computer Science")

    return {
        "admin": {"Authorization": f"Bearer {admin_tok}"},
        "principal": {"Authorization": f"Bearer {principal_tok}"},
        "hod": {"Authorization": f"Bearer {hod_tok}"},
        "faculty": {"Authorization": f"Bearer {faculty_tok}"},
        "student": {"Authorization": f"Bearer {student_tok}"},
    }


# =============================================================================
# 1. Super Admin: Principal Management Exports
# =============================================================================

def test_super_admin_export_principal_management_excel(tokens):
    resp = client.get("/api/v1/admin/export/principal-management/excel", headers=tokens["admin"])
    assert resp.status_code == 200
    assert "spreadsheetml" in resp.headers["content-type"]
    assert "principal" in resp.headers["content-disposition"].lower()
    wb = openpyxl.load_workbook(io.BytesIO(resp.content))
    assert wb.active is not None


def test_super_admin_export_principal_management_pdf(tokens):
    resp = client.get("/api/v1/admin/export/principal-management/pdf", headers=tokens["admin"])
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/pdf")
    assert resp.content.startswith(b"%PDF-")
    assert len(resp.content) > 1000


# =============================================================================
# 2. Super Admin: HOD Management Exports
# =============================================================================

def test_super_admin_export_hod_management_excel(tokens):
    resp = client.get("/api/v1/admin/export/hod-management/excel", headers=tokens["admin"])
    assert resp.status_code == 200
    assert "spreadsheetml" in resp.headers["content-type"]
    assert "hod" in resp.headers["content-disposition"].lower()
    wb = openpyxl.load_workbook(io.BytesIO(resp.content))
    assert wb.active is not None


def test_super_admin_export_hod_management_pdf(tokens):
    resp = client.get("/api/v1/admin/export/hod-management/pdf", headers=tokens["admin"])
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/pdf")
    assert resp.content.startswith(b"%PDF-")
    assert len(resp.content) > 1000


# =============================================================================
# 2B. Super Admin: Support & Helpdesk Tickets Exports
# =============================================================================

def test_super_admin_export_support_tickets_excel(tokens):
    resp = client.get("/api/v1/admin/export/support-tickets/excel", headers=tokens["admin"])
    assert resp.status_code == 200
    assert "spreadsheetml" in resp.headers["content-type"]
    assert "support_tickets" in resp.headers["content-disposition"].lower()
    wb = openpyxl.load_workbook(io.BytesIO(resp.content))
    assert wb.active is not None
    assert wb.active.max_row >= 4


def test_super_admin_export_support_tickets_pdf(tokens):
    resp = client.get("/api/v1/admin/export/support-tickets/pdf", headers=tokens["admin"])
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/pdf")
    assert resp.content.startswith(b"%PDF-")
    assert len(resp.content) > 1000


def test_super_admin_export_support_tickets_filters(tokens):
    resp = client.get("/api/v1/admin/export/support-tickets/excel?status=NEW&priority=NORMAL", headers=tokens["admin"])
    assert resp.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(resp.content))
    assert wb.active is not None


# =============================================================================
# 3. Principal Panel Reports Exports
# =============================================================================

def test_principal_export_college_attendance_excel(tokens):
    resp = client.get("/api/v1/principal/reports/college-attendance?format=excel", headers=tokens["principal"])
    assert resp.status_code == 200
    assert "spreadsheetml" in resp.headers["content-type"]
    wb = openpyxl.load_workbook(io.BytesIO(resp.content))
    assert wb.active.title == "College Attendance"
    assert wb.active.cell(row=1, column=1).value is not None


def test_principal_export_college_attendance_pdf(tokens):
    resp = client.get("/api/v1/principal/reports/college-attendance?format=pdf", headers=tokens["principal"])
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF-")
    assert len(resp.content) > 1000


def test_principal_export_department_performance_excel(tokens):
    resp = client.get("/api/v1/principal/reports/department-performance?format=excel", headers=tokens["principal"])
    assert resp.status_code == 200
    assert "spreadsheetml" in resp.headers["content-type"]
    wb = openpyxl.load_workbook(io.BytesIO(resp.content))
    assert wb.active.title == "Department Performance"


def test_principal_export_department_performance_pdf(tokens):
    resp = client.get("/api/v1/principal/reports/department-performance?format=pdf", headers=tokens["principal"])
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF-")
    assert len(resp.content) > 1000


# =============================================================================
# 4. HOD Panel Reports Exports
# =============================================================================

def test_hod_export_attendance_excel(tokens):
    resp = client.get("/api/v1/hod/reports/attendance?format=excel", headers=tokens["hod"])
    assert resp.status_code == 200
    assert "spreadsheetml" in resp.headers["content-type"]
    wb = openpyxl.load_workbook(io.BytesIO(resp.content))
    assert wb.active.title in ["Department Attendance", "Attendance Summary"]


def test_hod_export_attendance_pdf(tokens):
    resp = client.get("/api/v1/hod/reports/attendance?format=pdf", headers=tokens["hod"])
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF-")
    assert len(resp.content) > 1000


def test_hod_export_substitutions_excel(tokens):
    resp = client.get("/api/v1/hod/reports/substitutions?format=excel", headers=tokens["hod"])
    assert resp.status_code == 200
    assert "spreadsheetml" in resp.headers["content-type"]
    wb = openpyxl.load_workbook(io.BytesIO(resp.content))
    assert wb.active.title in ["Substitutions", "Faculty Substitutions"]


def test_hod_export_substitutions_pdf(tokens):
    resp = client.get("/api/v1/hod/reports/substitutions?format=pdf", headers=tokens["hod"])
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF-")
    assert len(resp.content) > 1000


# =============================================================================
# 5. Super Admin Cross-Panel Access to Principal and HOD Reports
# =============================================================================

def test_super_admin_can_access_principal_reports(tokens):
    resp_xlsx = client.get("/api/v1/principal/reports/college-attendance?format=excel&institution=Engineering+Campus", headers=tokens["admin"])
    assert resp_xlsx.status_code == 200
    assert "spreadsheetml" in resp_xlsx.headers["content-type"]

    resp_pdf = client.get("/api/v1/principal/reports/college-attendance?format=pdf&institution=Engineering+Campus", headers=tokens["admin"])
    assert resp_pdf.status_code == 200
    assert resp_pdf.headers["content-type"] == "application/pdf"
    assert resp_pdf.content.startswith(b"%PDF-")


def test_super_admin_can_access_hod_reports(tokens):
    resp_xlsx = client.get("/api/v1/hod/reports/attendance?format=excel&department=Computer+Science", headers=tokens["admin"])
    assert resp_xlsx.status_code == 200
    assert "spreadsheetml" in resp_xlsx.headers["content-type"]

    resp_pdf = client.get("/api/v1/hod/reports/attendance?format=pdf&department=Computer+Science", headers=tokens["admin"])
    assert resp_pdf.status_code == 200
    assert resp_pdf.headers["content-type"] == "application/pdf"
    assert resp_pdf.content.startswith(b"%PDF-")


# =============================================================================
# 6. Empty Dataset Handling (No 500 Errors, Spanned Clean Rows)
# =============================================================================

def test_empty_dataset_handling_principal(tokens):
    empty_date = "1990-01-01"
    # Excel empty test
    resp_xlsx = client.get(f"/api/v1/principal/reports/college-attendance?format=excel&date={empty_date}", headers=tokens["principal"])
    assert resp_xlsx.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(resp_xlsx.content))
    sheet = wb.active
    found_empty_msg = any(cell.value and "no attendance records" in str(cell.value).lower() for row in sheet.iter_rows() for cell in row)
    assert found_empty_msg, "Empty dataset message not found in Principal Excel"

    # PDF empty test
    resp_pdf = client.get(f"/api/v1/principal/reports/college-attendance?format=pdf&date={empty_date}", headers=tokens["principal"])
    assert resp_pdf.status_code == 200
    assert resp_pdf.content.startswith(b"%PDF-")


def test_empty_dataset_handling_hod(tokens):
    empty_date = "1990-01-01"
    # Excel empty test
    resp_xlsx = client.get(f"/api/v1/hod/reports/attendance?format=excel&date={empty_date}", headers=tokens["hod"])
    assert resp_xlsx.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(resp_xlsx.content))
    sheet = wb.active
    found_empty_msg = any(cell.value and "no attendance records" in str(cell.value).lower() for row in sheet.iter_rows() for cell in row)
    assert found_empty_msg, "Empty dataset message not found in HOD Excel"

    # PDF empty test
    resp_pdf = client.get(f"/api/v1/hod/reports/attendance?format=pdf&date={empty_date}", headers=tokens["hod"])
    assert resp_pdf.status_code == 200
    assert resp_pdf.content.startswith(b"%PDF-")


# =============================================================================
# 7. Security and Role-Based Permissions
# =============================================================================

def test_unauthenticated_export_rejected():
    anon = TestClient(app)
    assert anon.get("/api/v1/principal/reports/college-attendance?format=excel").status_code == 401
    assert anon.get("/api/v1/principal/reports/college-attendance?format=pdf").status_code == 401
    assert anon.get("/api/v1/hod/reports/attendance?format=excel").status_code == 401
    assert anon.get("/api/v1/hod/reports/attendance?format=pdf").status_code == 401
    assert anon.get("/api/v1/admin/export/principal-management/excel").status_code == 401
    assert anon.get("/api/v1/admin/export/hod-management/excel").status_code == 401


def test_student_and_faculty_forbidden(tokens):
    # Student
    assert client.get("/api/v1/principal/reports/college-attendance?format=excel", headers=tokens["student"]).status_code == 403
    assert client.get("/api/v1/principal/reports/college-attendance?format=pdf", headers=tokens["student"]).status_code == 403
    assert client.get("/api/v1/hod/reports/attendance?format=excel", headers=tokens["student"]).status_code == 403
    assert client.get("/api/v1/hod/reports/attendance?format=pdf", headers=tokens["student"]).status_code == 403
    assert client.get("/api/v1/admin/export/principal-management/excel", headers=tokens["student"]).status_code == 403

    # Faculty (not HOD or Principal)
    assert client.get("/api/v1/principal/reports/college-attendance?format=excel", headers=tokens["faculty"]).status_code == 403
    assert client.get("/api/v1/principal/reports/college-attendance?format=pdf", headers=tokens["faculty"]).status_code == 403
    assert client.get("/api/v1/hod/reports/attendance?format=excel", headers=tokens["faculty"]).status_code == 403
    assert client.get("/api/v1/hod/reports/attendance?format=pdf", headers=tokens["faculty"]).status_code == 403
    assert client.get("/api/v1/admin/export/principal-management/excel", headers=tokens["faculty"]).status_code == 403


def test_hod_cannot_access_principal_reports(tokens):
    assert client.get("/api/v1/principal/reports/college-attendance?format=excel", headers=tokens["hod"]).status_code == 403
    assert client.get("/api/v1/principal/reports/college-attendance?format=pdf", headers=tokens["hod"]).status_code == 403


def test_hod_department_scoping_enforced(tokens):
    # HOD passes a different department param in query, but backend scopes to HOD's assigned department
    resp = client.get("/api/v1/hod/reports/attendance?format=excel&department=Mechanical+Engineering", headers=tokens["hod"])
    assert resp.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(resp.content))
    sheet = wb.active
    cell_val = str(sheet.cell(row=1, column=1).value)
    assert "Computer Science" in cell_val
    assert "Mechanical" not in cell_val
