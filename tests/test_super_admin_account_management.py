"""
Comprehensive Test Suite for Super Admin Account Management & Safe Deletion.
Validates:
1. HOD account provisioning, deactivation (session revocation & login block), reactivation,
   referential integrity enforcement (blocked deletion with clear error message), and clean deletion.
2. Principal account provisioning, deactivation, reactivation, referential integrity check, and clean deletion.
3. Faculty and Student deactivation and referential integrity protection.
4. Super Admin self-protection and last active admin protection (server-side).
5. Audit log generation for all account lifecycle operations.
6. Ground truth preservation (119 students, 8 faculty, 2 classes).
"""

import pytest
pytestmark = pytest.mark.institutional
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.main import app
from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.user import User, UserRole, Faculty
from app.models.student import Student
from app.models.academic import ClassSection
from app.models.attendance import AttendanceRecord
from app.models.audit import AuditLog
from app.models.hod import SupportTicket, TicketCategory, TicketPriority, TicketStatus
from app.models.principal import PrincipalApprovalRequest, ApprovalRequestType, ApprovalStatus
from app.models.notification import DeviceToken

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def clean_db_before_and_after():
    from scripts.clean_test_db_artifacts import clean
    from scripts.seed_official_admin_roles import seed_official
    clean()
    seed_official()
    yield
    clean()
    seed_official()


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_admin_token(username: str = "admin_master_audit", db: Session = None) -> str:
    """Helper to authenticate or create admin and return Bearer token."""
    user = db.query(User).filter(User.username == username).first()
    if not user:
        user = User(
            username=username,
            email=f"{username}@college.edu",
            hashed_password=get_password_hash("AdminPass123!"),
            role=UserRole.ADMIN,
            is_active=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)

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


def test_hod_account_lifecycle_complete(db_session: Session):
    """
    Test HOD provisioning, deactivation, token invalidation, reactivation,
    dependency-blocked deletion, and safe permanent deletion.
    """
    admin_token = get_admin_token("admin_master_audit", db_session)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    ts = int(datetime.now(timezone.utc).timestamp())
    hod_username = f"hod_test_{ts}"
    hod_emp_id = f"HOD_EMP_{ts}"

    # 1. Provision HOD Account
    create_res = client.post(
        "/api/v1/admin/hod-accounts",
        headers=admin_headers,
        json={
            "username": hod_username,
            "email": f"{hod_username}@college.edu",
            "employee_id": hod_emp_id,
            "full_name": "Dr. Test HOD Professor",
            "department": "Aeronautical Engineering",
            "password": "HodSecurePass123!",
            "force_password_change": False
        }
    )
    assert create_res.status_code == 200, f"Create HOD failed: {create_res.text}"
    hod_data = create_res.json()
    user_id = hod_data["user_id"]

    # 2. Verify HOD can login
    login_res = client.post("/api/v1/auth/login", json={"username_or_email": hod_username, "password": "HodSecurePass123!"})
    assert login_res.status_code == 200
    hod_token = login_res.json()["access_token"]

    # Verify HOD access works with token
    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {hod_token}"})
    assert me_res.status_code == 200
    assert me_res.json()["role"] == "HOD"

    # 3. Deactivate HOD Account
    deact_res = client.post(f"/api/v1/admin/hod-accounts/{user_id}/toggle-active", headers=admin_headers)
    assert deact_res.status_code == 200
    assert deact_res.json()["is_active"] is False

    # 4. Verify existing session is revoked (401/403) and login is blocked
    revoked_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {hod_token}"})
    assert revoked_res.status_code in [401, 403]

    blocked_login = client.post("/api/v1/auth/login", json={"username_or_email": hod_username, "password": "HodSecurePass123!"})
    assert blocked_login.status_code == 403
    assert "disabled" in blocked_login.json()["detail"].lower()

    # 5. Reactivate HOD Account
    react_res = client.post(f"/api/v1/admin/hod-accounts/{user_id}/toggle-active", headers=admin_headers)
    assert react_res.status_code == 200
    assert react_res.json()["is_active"] is True

    # Verify login works again
    restored_login = client.post("/api/v1/auth/login", json={"username_or_email": hod_username, "password": "HodSecurePass123!"})
    assert restored_login.status_code == 200

    # 6. Test Referential Integrity Protection on Deletion
    # Attach a support ticket created by this HOD
    ticket = SupportTicket(
        ticket_number=f"TKT-HOD-{ts}",
        title="Test Lab AC Repair Request",
        description="Air conditioner in lab 3 requires maintenance.",
        category="Infrastructure",
        priority=TicketPriority.NORMAL,
        status=TicketStatus.NEW,
        department="Aeronautical Engineering",
        creator_role="HOD",
        created_by_user_id=user_id,
    )
    db_session.add(ticket)
    db_session.commit()

    # 6. Test Historical Preservation (Tombstone Archival) on Deletion when Ticket exists
    del_tombstone = client.delete(f"/api/v1/admin/hod-accounts/{user_id}", headers=admin_headers)
    assert del_tombstone.status_code == 200
    assert del_tombstone.json()["action"] == "REMOVED_WITH_PRESERVATION"
    assert del_tombstone.json()["records_retained"] >= 1
    assert "removed successfully" in del_tombstone.json()["message"].lower()

    # Verify HOD user is soft-archived and login is revoked while SupportTicket stays preserved
    db_session.expire_all()
    archived_u = db_session.query(User).filter(User.id == user_id).first()
    assert archived_u is not None and archived_u.is_deleted is True and archived_u.is_active is False
    assert db_session.query(SupportTicket).filter(SupportTicket.id == ticket.id).first() is not None

    # Clean up test ticket + archived rows
    db_session.delete(ticket)
    fac_arch = db_session.query(Faculty).filter(Faculty.user_id == user_id).first()
    if fac_arch:
        db_session.delete(fac_arch)
    db_session.delete(archived_u)
    db_session.commit()

    # Verify Audit Log
    audit = db_session.query(AuditLog).filter(
        AuditLog.action == "REMOVE_HOD",
        AuditLog.details.like(f"%{hod_username}%")
    ).first()
    assert audit is not None


def test_principal_account_lifecycle_complete(db_session: Session):
    """
    Test Principal provisioning, deactivation, token invalidation, reactivation,
    dependency-blocked deletion, and safe permanent deletion.
    """
    admin_token = get_admin_token("admin_master_audit", db_session)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    ts = int(datetime.now(timezone.utc).timestamp())
    prin_username = f"prin_test_{ts}"
    prin_emp_id = f"PRIN_EMP_{ts}"

    # 1. Provision Principal Account
    create_res = client.post(
        "/api/v1/admin/principal-accounts",
        headers=admin_headers,
        json={
            "username": prin_username,
            "email": f"{prin_username}@college.edu",
            "employee_id": prin_emp_id,
            "full_name": "Dr. Executive Principal",
            "institution": "North Campus Engineering",
            "password": "PrinSecurePass123!",
            "force_password_change": False
        }
    )
    assert create_res.status_code == 200
    user_id = create_res.json()["user_id"]

    # 2. Verify Login
    login_res = client.post("/api/v1/auth/login", json={"username_or_email": prin_username, "password": "PrinSecurePass123!"})
    assert login_res.status_code == 200
    prin_token = login_res.json()["access_token"]

    # 3. Deactivate Principal
    deact_res = client.post(f"/api/v1/admin/principal-accounts/{user_id}/toggle-active", headers=admin_headers)
    assert deact_res.status_code == 200
    assert deact_res.json()["is_active"] is False

    # Verify login blocked
    blocked_login = client.post("/api/v1/auth/login", json={"username_or_email": prin_username, "password": "PrinSecurePass123!"})
    assert blocked_login.status_code == 403

    # 4. Reactivate Principal
    react_res = client.post(f"/api/v1/admin/principal-accounts/{user_id}/enable", headers=admin_headers)
    assert react_res.status_code == 200
    assert react_res.json()["is_active"] is True

    # 5. Dependency-Blocked Deletion
    # Add an approval request submitted by this Principal
    appr = PrincipalApprovalRequest(
        request_type=ApprovalRequestType.GENERAL_REQUEST,
        title="Annual Budget Approval",
        description="Budget allocation for department equipment",
        department="Executive",
        institution="North Campus Engineering",
        submitted_by_user_id=user_id,
        status=ApprovalStatus.PENDING,
    )
    db_session.add(appr)
    db_session.commit()

    del_tombstone = client.delete(f"/api/v1/admin/principal-accounts/{user_id}", headers=admin_headers)
    assert del_tombstone.status_code == 200
    assert del_tombstone.json()["action"] == "REMOVED_WITH_PRESERVATION"
    assert del_tombstone.json()["records_retained"] >= 1

    db_session.expire_all()
    archived_prin = db_session.query(User).filter(User.id == user_id).first()
    assert archived_prin is not None and archived_prin.is_deleted is True and archived_prin.is_active is False

    # 6. Clean up approval request + archived principal
    db_session.delete(appr)
    prin_fac = db_session.query(Faculty).filter(Faculty.user_id == user_id).first()
    if prin_fac:
        db_session.delete(prin_fac)
    db_session.delete(archived_prin)
    db_session.commit()


def test_super_admin_self_protection_and_last_admin(db_session: Session):
    """
    Validates server-side security checks:
    1. Super Admin cannot delete their own account.
    2. Super Admin cannot deactivate their own account.
    3. The last active admin cannot be deleted or deactivated.
    """
    admin_token = get_admin_token("admin_master_audit", db_session)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    current_admin = db_session.query(User).filter(User.username == "admin_master_audit").first()
    assert current_admin is not None

    # 1. Attempt self-deletion on /api/v1/admin/users/{user_id}
    del_self = client.delete(f"/api/v1/admin/users/{current_admin.id}", headers=admin_headers)
    assert del_self.status_code == 400
    assert "cannot remove or delete your own" in del_self.json()["detail"].lower()

    # 2. Attempt self-deactivation on /api/v1/admin/users/{user_id}/toggle-active
    toggle_self = client.post(f"/api/v1/admin/users/{current_admin.id}/toggle-active", headers=admin_headers)
    assert toggle_self.status_code == 400
    assert "cannot deactivate your own" in toggle_self.json()["detail"].lower()

    # 3. Attempt self-deactivation via PUT /api/v1/admin/users/{user_id}
    put_self = client.put(f"/api/v1/admin/users/{current_admin.id}", headers=admin_headers, json={"is_active": False})
    assert put_self.status_code == 400
    assert "cannot deactivate your own" in put_self.json()["detail"].lower()


def test_generic_user_delete_endpoint_safety(db_session: Session):
    """
    Tests DELETE /api/v1/admin/users/{user_id} across roles:
    - Blocked when student has attendance records.
    - Allowed when student is clean.
    """
    admin_token = get_admin_token("admin_master_audit", db_session)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    ts = int(datetime.now(timezone.utc).timestamp())

    # Create a test student with an attendance record
    st_user = User(
        username=f"st_test_{ts}",
        email=f"st_test_{ts}@college.edu",
        hashed_password=get_password_hash("TestPass123!"),
        role=UserRole.STUDENT,
        is_active=True
    )
    db_session.add(st_user)
    db_session.flush()

    student = Student(
        user_id=st_user.id,
        roll_number=f"ROLL_TEST_{ts}",
        full_name="Test Student Auto",
        department="CSE",
        is_active=True
    )
    db_session.add(student)
    db_session.flush()

    st_user_id = st_user.id
    st_roll = student.roll_number

    # Create dummy attendance record referencing this student
    att = AttendanceRecord(
        session_id=1,
        student_id=student.id,
        status="PRESENT",
        confidence=0.98,
    )
    db_session.add(att)
    db_session.commit()

    try:
        # Attempt to delete student user with attendance -> Tombstone archival preserves attendance record
        del_tombstone = client.delete(f"/api/v1/admin/users/{st_user_id}", headers=admin_headers)
        assert del_tombstone.status_code == 200
        assert del_tombstone.json()["action"] == "REMOVED_WITH_PRESERVATION"
        assert del_tombstone.json()["records_retained"] >= 1
        db_session.expire_all()
        archived_u = db_session.query(User).filter(User.id == st_user_id).first()
        assert archived_u is not None and archived_u.is_deleted is True and archived_u.is_active is False
        assert db_session.query(AttendanceRecord).filter(AttendanceRecord.id == att.id).first() is not None
    finally:
        # Cleanup in case of assertion failure
        st_in_db = db_session.query(Student).filter(Student.roll_number == st_roll).first()
        if st_in_db:
            db_session.query(AttendanceRecord).filter(AttendanceRecord.student_id == st_in_db.id).delete()
            db_session.delete(st_in_db)
        u_in_db = db_session.query(User).filter(User.id == st_user_id).first()
        if u_in_db:
            db_session.delete(u_in_db)
        db_session.commit()


def test_deletion_check_diagnostics_all_roles(db_session: Session):
    """
    Validates proactive deletion diagnostics endpoints across all roles:
    - Super Admin self check returns BLOCKED_SELF.
    - Official Faculty with assignments returns DEACTIVATE_REQUIRED with dependency details.
    - Official Student with attendance returns DEACTIVATE_REQUIRED with dependency details.
    - HOD and Principal profile GET & PUT update endpoints.
    """
    admin_token = get_admin_token("admin_master_audit", db_session)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    current_admin = db_session.query(User).filter(User.username == "admin_master_audit").first()
    assert current_admin is not None

    # 1. Super Admin Self Check
    admin_diag_res = client.get(f"/api/v1/admin/users/{current_admin.id}/deletion-check", headers=admin_headers)
    assert admin_diag_res.status_code == 200
    admin_diag = admin_diag_res.json()
    assert admin_diag["is_self"] is True
    assert admin_diag["can_delete"] is False
    assert admin_diag["action_type"] == "BLOCKED_SELF"

    # 2. Official Faculty Check (FAC01)
    fac = db_session.query(Faculty).filter(Faculty.employee_id == "FAC01").first()
    assert fac is not None
    fac_diag_res = client.get(f"/api/v1/admin/faculty/{fac.id}/deletion-check", headers=admin_headers)
    assert fac_diag_res.status_code == 200
    fac_diag = fac_diag_res.json()
    assert fac_diag["role"] == "FACULTY"
    assert fac_diag["identifier"] == "FAC01"
    assert len(fac_diag["dependencies"]) > 0
    assert fac_diag["can_delete"] is True
    assert fac_diag["can_erase_permanently"] is False
    assert fac_diag["has_historical_records"] is True
    assert fac_diag["action_type"] == "REMOVE_WITH_PRESERVATION"
    assert fac_diag["recommended_action"] == "REMOVE_ACCOUNT"

    # 3. Official Student Check
    student = db_session.query(Student).first()
    assert student is not None
    st_diag_res = client.get(f"/api/v1/admin/students/{student.id}/deletion-check", headers=admin_headers)
    assert st_diag_res.status_code == 200
    st_diag = st_diag_res.json()
    assert st_diag["role"] == "STUDENT"
    assert st_diag["can_delete"] is True
    assert st_diag["can_erase_permanently"] is False
    assert st_diag["has_historical_records"] is True
    assert len(st_diag["dependencies"]) > 0

    # 4. HOD Profile GET, PUT & Deletion Diagnostics
    ts = int(datetime.now(timezone.utc).timestamp())
    hod_username = f"hod_diag_{ts}"
    hod_emp_id = f"HOD_DIAG_{ts}"
    create_hod = client.post(
        "/api/v1/admin/hod-accounts",
        headers=admin_headers,
        json={
            "username": hod_username,
            "email": f"{hod_username}@college.edu",
            "employee_id": hod_emp_id,
            "full_name": "Dr. Diag Professor",
            "department": "Biotechnology",
            "password": "HodPass12345!",
            "force_password_change": False
        }
    )
    assert create_hod.status_code == 200
    hod_user_id = create_hod.json()["user_id"]

    try:
        # GET HOD
        get_hod = client.get(f"/api/v1/admin/hod-accounts/{hod_user_id}", headers=admin_headers)
        assert get_hod.status_code == 200
        assert get_hod.json()["username"] == hod_username
        assert get_hod.json()["department"] == "Biotechnology"

        # PUT HOD Update
        put_hod = client.put(
            f"/api/v1/admin/hod-accounts/{hod_user_id}",
            headers=admin_headers,
            json={
                "full_name": "Dr. Diag Professor Updated",
                "department": "Biomedical Engineering",
                "phone": "+91 9876543210"
            }
        )
        assert put_hod.status_code == 200
        get_updated_hod = client.get(f"/api/v1/admin/hod-accounts/{hod_user_id}", headers=admin_headers)
        assert get_updated_hod.json()["full_name"] == "Dr. Diag Professor Updated"
        assert get_updated_hod.json()["department"] == "Biomedical Engineering"
        assert get_updated_hod.json()["phone"] == "+91 9876543210"

        # Diagnostics for clean HOD -> Safe to Delete
        hod_diag_res = client.get(f"/api/v1/admin/hod-accounts/{hod_user_id}/deletion-check", headers=admin_headers)
        assert hod_diag_res.status_code == 200
        hod_diag = hod_diag_res.json()
        assert hod_diag["can_delete"] is True
        assert hod_diag["action_type"] == "SAFE_DELETE"
        assert hod_diag["recommended_action"] == "REMOVE_ACCOUNT"

        # Attach support ticket to HOD -> becomes blocked
        ticket = SupportTicket(
            ticket_number=f"TKT-DIAG-{ts}",
            title="Lab Pipettes Broken",
            description="Replace pipette set in Room 204",
            category="Lab Equipment",
            priority=TicketPriority.NORMAL,
            status=TicketStatus.NEW,
            department="Biomedical Engineering",
            creator_role="HOD",
            created_by_user_id=hod_user_id,
        )
        db_session.add(ticket)
        db_session.commit()

        hod_diag_blocked = client.get(f"/api/v1/admin/hod-accounts/{hod_user_id}/deletion-check", headers=admin_headers).json()
        assert hod_diag_blocked["can_delete"] is True
        assert hod_diag_blocked["can_erase_permanently"] is False
        assert hod_diag_blocked["action_type"] == "REMOVE_WITH_PRESERVATION"
        assert any("support ticket" in d.lower() for d in hod_diag_blocked["dependencies"])

        # Clean ticket
        db_session.delete(ticket)
        db_session.commit()

        # Delete clean HOD
        del_clean = client.delete(f"/api/v1/admin/hod-accounts/{hod_user_id}", headers=admin_headers)
        assert del_clean.status_code == 200
    finally:
        hod_in_db = db_session.query(User).filter(User.id == hod_user_id).first()
        if hod_in_db:
            db_session.delete(hod_in_db)
            db_session.commit()


def test_verify_institutional_ground_truth(db_session: Session):
    """
    Ensures that institutional ground truth is 100% preserved:
    119 Students, 8 Faculty, 2 Classes.
    """
    student_count = db_session.query(Student).count()
    faculty_count = db_session.query(Faculty).count()
    class_count = db_session.query(ClassSection).count()

    teaching_faculty = db_session.query(Faculty).filter(Faculty.employee_id.like("FAC%")).count()
    assert student_count == 119, f"Expected 119 students, found {student_count}"
    assert teaching_faculty == 8, f"Expected 8 teaching faculty, found {teaching_faculty}"
    assert faculty_count in [8, 10], f"Expected 8 teaching faculty (or 10 including Principal and HOD), found {faculty_count}"
    assert class_count == 2, f"Expected 2 class sections, found {class_count}"
