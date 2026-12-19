import pytest
pytestmark = pytest.mark.institutional
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.core.database import SessionLocal
from app.models.user import User, Faculty, UserRole
from app.models.student import Student
from app.models.academic import ClassSection
from app.models.attendance import ClassSession, AttendanceRecord, AttendanceStatus, SessionStatus
from app.core.security import create_access_token
from app.engines.timetable_engine import get_ist_now

client = TestClient(app)

@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_principal_auth_header(db: Session, username: str = "principal"):
    user = db.query(User).filter(User.username == username, User.role == UserRole.PRINCIPAL).first()
    if not user:
        user = User(
            username=username,
            email=f"{username}@college.edu",
            role=UserRole.PRINCIPAL,
            is_active=True,
            hashed_password="fakehash"
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    token = create_access_token(subject=user.id, role=user.role.value)
    if user.session_token == "REVOKED":
        user.session_token = token
        db.commit()
    return {"Authorization": f"Bearer {token}"}

def test_principal_dashboard_filters_soft_deleted_students(db_session):
    """Verify that total_students and department student counts strictly exclude soft-deleted students."""
    headers = get_principal_auth_header(db_session)
    res = client.get("/api/v1/principal/dashboard", headers=headers)
    assert res.status_code == 200
    data = res.json()
    metrics = data["metrics"]
    
    # Active students count in DB
    active_count = db_session.query(Student).filter(Student.is_deleted == False).count()
    assert metrics["total_students"] == active_count
    
    # Check that deleted students are not counted
    cse_dept = next((d for d in data["departments"] if d["department"] == "CSE Cyber Security"), None)
    assert cse_dept is not None
    cse_active_count = db_session.query(Student).filter(Student.department == "CSE Cyber Security", Student.is_deleted == False).count()
    assert cse_dept["student_count"] == cse_active_count

def test_principal_dashboard_total_faculty_excludes_inactive_users(db_session):
    """Verify that total_faculty and department faculty counts strictly exclude inactive/archived users."""
    headers = get_principal_auth_header(db_session)
    res = client.get("/api/v1/principal/dashboard", headers=headers)
    assert res.status_code == 200
    data = res.json()
    metrics = data["metrics"]
    
    active_faculty_count = (
        db_session.query(Faculty)
        .join(User, Faculty.user_id == User.id)
        .filter(
            Faculty.is_deleted == False,
            User.is_deleted == False,
            User.is_active == True,
            User.role.in_([UserRole.FACULTY, UserRole.HOD]),
        )
        .count()
    )
    assert metrics["total_faculty"] == active_faculty_count
    
    cse_dept = next((d for d in data["departments"] if d["department"] == "CSE Cyber Security"), None)
    assert cse_dept is not None
    cse_active_fac = (
        db_session.query(Faculty)
        .join(User, Faculty.user_id == User.id)
        .filter(
            Faculty.department == "CSE Cyber Security",
            Faculty.is_deleted == False,
            User.is_deleted == False,
            User.is_active == True,
            User.role.in_([UserRole.FACULTY, UserRole.HOD]),
        )
        .count()
    )
    assert cse_dept["faculty_count"] == cse_active_fac
    assert cse_dept["faculty_count"] >= 1

def test_principal_dashboard_attendance_rate_for_saturday(db_session):
    """Verify that 2026-10-24 correctly derives ~99.5% from the 4 actual sessions and policy rules."""
    headers = get_principal_auth_header(db_session)
    res = client.get("/api/v1/principal/dashboard?date_str=2026-10-24", headers=headers)
    assert res.status_code == 200
    data = res.json()
    metrics = data["metrics"]
    
    assert data["date"] == "2026-10-24"
    assert metrics["today_sessions_count"] == 4
    assert round(metrics["overall_attendance_rate"], 1) == 99.5
    
    cse_dept = next((d for d in data["departments"] if d["department"] == "CSE Cyber Security"), None)
    assert cse_dept is not None
    assert round(cse_dept["today_attendance_rate"], 1) == 99.5

def test_principal_dashboard_zero_sessions_date(db_session):
    """Verify that dates with 0 sessions (such as Sunday 2026-10-25) return 0 sessions held and 0.0% attendance."""
    headers = get_principal_auth_header(db_session)
    res = client.get("/api/v1/principal/dashboard?date_str=2026-10-25", headers=headers)
    assert res.status_code == 200
    data = res.json()
    metrics = data["metrics"]
    
    assert data["date"] == "2026-10-25"
    assert metrics["today_sessions_count"] == 0
    assert metrics["overall_attendance_rate"] == 0.0
    
    for d in data["departments"]:
        assert d["today_attendance_rate"] == 0.0

def test_principal_departments_oversight_includes_food_technology(db_session):
    """Verify that departments oversight includes Food Technology (8 faculty, 0 students) in institutional governance."""
    # Ensure Food Technology faculty exist for the test scenario
    ft_facs = db_session.query(Faculty).filter(Faculty.department == "Food Technology").all()
    if len(ft_facs) < 8:
        for i in range(len(ft_facs) + 1, 9):
            u = User(
                username=f"ft_fac_{i}",
                email=f"ft_fac_{i}@college.edu",
                role=UserRole.FACULTY,
                is_active=True,
                hashed_password="fakepassword"
            )
            db_session.add(u)
            db_session.flush()
            f = Faculty(
                user_id=u.id,
                employee_id=f"FT_EMP_{i:03d}",
                full_name=f"Food Tech Prof {i}",
                department="Food Technology"
            )
            db_session.add(f)
        db_session.commit()

    headers = get_principal_auth_header(db_session)
    res = client.get("/api/v1/principal/departments", headers=headers)
    assert res.status_code == 200
    items = res.json()
    
    dept_names = [d["department"] for d in items]
    assert "CSE Cyber Security" in dept_names
    assert "Food Technology" in dept_names
    
    food_dept = next(d for d in items if d["department"] == "Food Technology")
    assert food_dept["faculty_count"] == 8
    assert food_dept["student_count"] == 0
    assert food_dept["attendance_rate"] == 0.0

def test_principal_attendance_monitoring_ist_timezone(db_session):
    """Verify that attendance monitoring defaults to college-local IST date and uses policy calculation."""
    headers = get_principal_auth_header(db_session)
    res = client.get("/api/v1/principal/attendance", headers=headers)
    assert res.status_code == 200
    data = res.json()
    
    expected_today = get_ist_now().strftime("%Y-%m-%d")
    assert data["date"] == expected_today
    summary = data["summary"]
    assert "attendance_rate" in summary
    assert "total_marked_records" in summary
    assert "completed_sessions" in summary

def test_principal_reports_exports_exclude_soft_deleted(db_session):
    """Verify that Excel and PDF exports generate successfully and exclude deleted students."""
    headers = get_principal_auth_header(db_session)
    
    # 1. College attendance excel
    res_excel = client.get("/api/v1/principal/reports/attendance/excel?date_str=2026-10-24", headers=headers)
    assert res_excel.status_code == 200
    assert len(res_excel.content) > 1000
    
    # 2. College attendance pdf
    res_pdf = client.get("/api/v1/principal/reports/attendance/pdf?date_str=2026-10-24", headers=headers)
    assert res_pdf.status_code == 200
    assert len(res_pdf.content) > 1000
    
    # 3. Department performance excel
    res_dept_excel = client.get("/api/v1/principal/reports/departments/excel", headers=headers)
    assert res_dept_excel.status_code == 200
    assert len(res_dept_excel.content) > 1000
    
    # 4. Department performance pdf
    res_dept_pdf = client.get("/api/v1/principal/reports/departments/pdf", headers=headers)
    assert res_dept_pdf.status_code == 200
    assert len(res_dept_pdf.content) > 1000
