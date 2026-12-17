"""
Comprehensive Automated Test Suite for Super Admin Support Mode:
- Missing password (422)
- Incorrect password (400)
- Correct password (200, timezone-aware ISO string, seconds_remaining > 0)
- Unauthorized role access (403 for non-admins)
- Invalid student ID (404)
- Targeting Admin or Disabled Account (400)
- Duplicate active session prevention
- Read-only restriction server-side enforcement (403 on write action)
- Session expiry enforcement
- Session termination
- Audit logging verification
"""
import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import Base, get_db
from app.models.user import User, Faculty, UserRole, AdminSupportSession
from app.models.student import Student
from app.models.attendance import AttendanceRecord
from app.models.academic import ClassSection, Subject, Period, FacultyAssignment, TimetableEntry
from app.models.audit import AuditLog
from app.core.security import get_password_hash, create_access_token

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def test_data(db_session):
    # 1. Admin
    admin = User(
        id=1,
        username="admin",
        email="admin@college.edu",
        hashed_password=get_password_hash("AdminPass123!"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db_session.add(admin)

    # 2. Student ABISHEK A
    student_user = User(
        id=13,
        username="721025149002",
        email="abishek@college.edu",
        hashed_password=get_password_hash("StudentSecret123!"),
        role=UserRole.STUDENT,
        is_active=True,
    )
    db_session.add(student_user)
    db_session.flush()

    cs = ClassSection(id=1, name="II Year CSE Cyber Security - Class 1", academic_year="2025-2026", grade_level="2")
    db_session.add(cs)
    db_session.flush()

    student_profile = Student(
        id=2,
        user_id=student_user.id,
        roll_number="721025149002",
        full_name="ABISHEK A",
        class_id=cs.id,
        is_active=True,
    )
    db_session.add(student_profile)

    # 3. Faculty user for unauthorized role testing
    faculty_user = User(
        id=20,
        username="faculty01",
        email="faculty01@college.edu",
        hashed_password=get_password_hash("FacPass123!"),
        role=UserRole.FACULTY,
        is_active=True,
    )
    db_session.add(faculty_user)

    # 4. Another admin
    other_admin = User(
        id=99,
        username="other_admin",
        email="other_admin@college.edu",
        hashed_password=get_password_hash("OtherAdminPass123!"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db_session.add(other_admin)

    # 5. Disabled student
    disabled_user = User(
        id=88,
        username="disabled_student",
        email="disabled@college.edu",
        hashed_password=get_password_hash("Disabled123!"),
        role=UserRole.STUDENT,
        is_active=False,
    )
    db_session.add(disabled_user)
    db_session.flush()

    disabled_st = Student(
        id=88,
        user_id=disabled_user.id,
        roll_number="721025149999",
        full_name="DISABLED STUDENT",
        class_id=cs.id,
        is_active=False,
    )
    db_session.add(disabled_st)
    db_session.commit()

    admin_token = create_access_token(str(admin.id), admin.role.value)
    faculty_token = create_access_token(str(faculty_user.id), faculty_user.role.value)

    return {
        "admin_user_id": admin.id,
        "admin_headers": {"Authorization": f"Bearer {admin_token}"},
        "faculty_headers": {"Authorization": f"Bearer {faculty_token}"},
        "student_id": student_profile.id,
        "disabled_student_id": disabled_st.id,
        "other_admin_user_id": other_admin.id,
    }


def test_missing_password_rejected(client, test_data):
    """Empty or missing password fails validation with 422."""
    r = client.post(
        "/api/v1/admin/support/start",
        json={"admin_password": "", "target_student_id": test_data["student_id"]},
        headers=test_data["admin_headers"],
    )
    assert r.status_code == 422


def test_incorrect_password_rejected(client, test_data):
    """Incorrect password fails with 400 and clear message without exposing secrets."""
    r = client.post(
        "/api/v1/admin/support/start",
        json={"admin_password": "WrongAdminPassword!", "target_student_id": test_data["student_id"]},
        headers=test_data["admin_headers"],
    )
    assert r.status_code == 400
    assert "incorrect admin password" in r.json()["detail"].lower()


def test_unauthorized_role_rejected(client, test_data):
    """Non-admin user cannot start support mode (403 Forbidden)."""
    r = client.post(
        "/api/v1/admin/support/start",
        json={"admin_password": "FacPass123!", "target_student_id": test_data["student_id"]},
        headers=test_data["faculty_headers"],
    )
    assert r.status_code == 403


def test_invalid_student_id_rejected(client, test_data):
    """Non-existent student ID returns 404."""
    r = client.post(
        "/api/v1/admin/support/start",
        json={"admin_password": "AdminPass123!", "target_student_id": 999999},
        headers=test_data["admin_headers"],
    )
    assert r.status_code == 404
    assert "not found" in r.json()["detail"].lower()


def test_targeting_admin_or_disabled_blocked(client, test_data):
    """Cannot target another admin or disabled account."""
    r1 = client.post(
        "/api/v1/admin/support/start",
        json={"admin_password": "AdminPass123!", "target_user_id": test_data["other_admin_user_id"]},
        headers=test_data["admin_headers"],
    )
    assert r1.status_code == 400
    assert "admin accounts cannot be targeted" in r1.json()["detail"].lower()

    r2 = client.post(
        "/api/v1/admin/support/start",
        json={"admin_password": "AdminPass123!", "target_student_id": test_data["disabled_student_id"]},
        headers=test_data["admin_headers"],
    )
    assert r2.status_code == 400
    assert "disabled" in r2.json()["detail"].lower()


def test_successful_support_session_creation(client, test_data, db_session):
    """Valid credentials create a support session with UTC ISO timestamps and audit log."""
    r = client.post(
        "/api/v1/admin/support/start",
        json={
            "admin_password": "AdminPass123!",
            "target_student_id": test_data["student_id"],
            "reason": "Audited Timetable Inspection #1042",
            "duration_minutes": 15,
        },
        headers=test_data["admin_headers"],
    )
    assert r.status_code == 200
    data = r.json()
    assert data["session_id"].startswith("supp_")
    assert data["target_name"] == "ABISHEK A"
    assert data["target_role"] == "STUDENT"
    assert data["read_only"] is True
    assert data["is_active"] is True
    assert data["seconds_remaining"] > 0
    assert data["reason"] == "Audited Timetable Inspection #1042"

    # Verify timezone-aware ISO string
    assert "T" in data["expires_at"]

    # Verify audit log created
    audit = db_session.query(AuditLog).filter(
        AuditLog.action == "START_ADMIN_SUPPORT",
        AuditLog.details.contains(data["session_id"])
    ).first()
    assert audit is not None
    assert "ABISHEK A" in audit.details


def test_duplicate_session_handling(client, test_data, db_session):
    """Starting a new session safely deactivates older active sessions avoiding duplicates."""
    r1 = client.post(
        "/api/v1/admin/support/start",
        json={"admin_password": "AdminPass123!", "target_student_id": test_data["student_id"]},
        headers=test_data["admin_headers"],
    )
    assert r1.status_code == 200
    sess1_id = r1.json()["session_id"]

    r2 = client.post(
        "/api/v1/admin/support/start",
        json={"admin_password": "AdminPass123!", "target_student_id": test_data["student_id"]},
        headers=test_data["admin_headers"],
    )
    assert r2.status_code == 200
    sess2_id = r2.json()["session_id"]

    # Verify sess1 is deactivated in DB
    s1 = db_session.query(AdminSupportSession).filter(AdminSupportSession.session_id == sess1_id).first()
    s2 = db_session.query(AdminSupportSession).filter(AdminSupportSession.session_id == sess2_id).first()
    assert s1.is_active is False
    assert s2.is_active is True


def test_read_only_restriction_enforced(client, test_data):
    """Mutating actions during read-only support session are strictly blocked with 403."""
    r_start = client.post(
        "/api/v1/admin/support/start",
        json={"admin_password": "AdminPass123!", "target_student_id": test_data["student_id"]},
        headers=test_data["admin_headers"],
    )
    session_id = r_start.json()["session_id"]

    # Attempt write action
    r_act = client.post(
        f"/api/v1/admin/support/{session_id}/action",
        json={"action": "UPDATE_PROFILE", "reason": "Attempting modification"},
        headers=test_data["admin_headers"],
    )
    assert r_act.status_code == 403
    assert "read-only support session" in r_act.json()["detail"].lower()


def test_inspection_endpoint(client, test_data):
    """Read-only inspection endpoint returns profile, timetable, and attendance summaries."""
    r_start = client.post(
        "/api/v1/admin/support/start",
        json={"admin_password": "AdminPass123!", "target_student_id": test_data["student_id"]},
        headers=test_data["admin_headers"],
    )
    session_id = r_start.json()["session_id"]

    r_insp = client.get(
        f"/api/v1/admin/support/{session_id}/inspect",
        headers=test_data["admin_headers"],
    )
    assert r_insp.status_code == 200
    data = r_insp.json()
    assert data["role"] == "STUDENT"
    assert data["full_name"] == "ABISHEK A"
    assert data["roll_number"] == "721025149002"
    assert data["read_only"] is True
    assert "attendance" in data


def test_session_expiry_and_termination(client, test_data, db_session):
    """Support session ending revokes access; expired sessions are rejected."""
    r_start = client.post(
        "/api/v1/admin/support/start",
        json={"admin_password": "AdminPass123!", "target_student_id": test_data["student_id"]},
        headers=test_data["admin_headers"],
    )
    session_id = r_start.json()["session_id"]

    # 1. End session explicitly
    r_end = client.post(
        f"/api/v1/admin/support/{session_id}/end",
        headers=test_data["admin_headers"],
    )
    assert r_end.status_code == 200
    assert r_end.json()["is_active"] is False

    # 2. Inspecting ended session is rejected with 400
    r_insp = client.get(
        f"/api/v1/admin/support/{session_id}/inspect",
        headers=test_data["admin_headers"],
    )
    assert r_insp.status_code == 400
    assert "expired or inactive" in r_insp.json()["detail"].lower()

    # 3. Simulate an expired session
    sess = db_session.query(AdminSupportSession).filter(AdminSupportSession.session_id == session_id).first()
    sess.is_active = True
    sess.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
    db_session.commit()

    r_insp_exp = client.get(
        f"/api/v1/admin/support/{session_id}/inspect",
        headers=test_data["admin_headers"],
    )
    assert r_insp_exp.status_code == 400
    assert "expired or inactive" in r_insp_exp.json()["detail"].lower()


def test_readonly_enforcement_blocks_data_modifications_during_support_mode(client, test_data, db_session):
    """
    During an active read-only support session, all administrative data modifications
    (POST, PUT, DELETE, PATCH) are strictly blocked server-side with 403 Forbidden.
    Once support mode is exited, normal administrative write access is fully restored.
    """
    # 1. Start support session
    r_start = client.post(
        "/api/v1/admin/support/start",
        json={"admin_password": "AdminPass123!", "target_student_id": test_data["student_id"]},
        headers=test_data["admin_headers"],
    )
    assert r_start.status_code == 200
    session_id = r_start.json()["session_id"]

    # 2. Attempt a prohibited write action (creating a class section)
    r_modify = client.post(
        "/api/v1/admin/classes",
        json={"name": "Support Mode Test Section", "academic_year": "2026-2027"},
        headers=test_data["admin_headers"],
    )
    assert r_modify.status_code == 403, f"Expected 403 Forbidden, got {r_modify.status_code}"
    assert "strictly prohibited while admin support mode is active" in r_modify.json()["detail"].lower()

    # 3. Reading data is permitted (inspection mode)
    r_read = client.get("/api/v1/admin/classes", headers=test_data["admin_headers"])
    assert r_read.status_code == 200

    # 4. Exit support mode
    r_end = client.post(
        f"/api/v1/admin/support/{session_id}/end",
        headers=test_data["admin_headers"],
    )
    assert r_end.status_code == 200

    # 5. Normal write access is restored
    r_modify_after = client.post(
        "/api/v1/admin/classes",
        json={"name": "Post Support Normal Section", "academic_year": "2026-2027"},
        headers=test_data["admin_headers"],
    )
    assert r_modify_after.status_code == 200 or r_modify_after.status_code == 201


def test_failed_admin_reauth_logged_in_audit(client, test_data, db_session):
    """Failed re-authentication attempts are recorded in security audit logs."""
    r_bad = client.post(
        "/api/v1/admin/support/start",
        json={"admin_password": "WrongPassword999!", "target_student_id": test_data["student_id"]},
        headers=test_data["admin_headers"],
    )
    assert r_bad.status_code == 400
    assert "incorrect admin password" in r_bad.json()["detail"].lower()

    audit = db_session.query(AuditLog).filter(
        AuditLog.action == "SECURITY_FAILED_SUPPORT_REAUTH",
        AuditLog.user_id == test_data["admin_user_id"]
    ).first()
    assert audit is not None
    assert "failed" in audit.details.lower()
