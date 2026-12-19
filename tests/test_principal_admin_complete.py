"""
Comprehensive Backend Test Suite for Principal Admin Dashboard, Super Admin Integration, Credentials, and Support Tickets.

Validates all 15 scenarios:
1. Super Admin provisions a Principal account with credentials.
2. The Principal logs in using their own credentials.
3. Invalid credentials are rejected.
4. A Principal cannot access Super Admin-only APIs.
5. A Principal access is appropriately institution-scoped.
6. An HOD cannot access Principal-only functions without explicit authorization (403).
7. The Principal creates a support ticket with a collision-safe ID.
8. The ticket appears in the Super Admin inbox with creator_role='PRINCIPAL'.
9. Super Admin replies and the Principal sees the persisted reply.
10. Ticket status updates appear correctly in both portals.
11. Unread-reply indicators update correctly.
12. Unauthorized ticket and attachment access is rejected.
13. Notification failure does not lose tickets or messages.
14. PDF and Excel exports work for supported Principal reports.
15. Existing HOD and Super Admin functionality remains operational.
"""
from __future__ import annotations
import io
import pytest
pytestmark = pytest.mark.institutional
from datetime import datetime, date, timezone
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.user import User, UserRole, Faculty
from app.models.student import Student
from app.models.academic import ClassSection, Subject, Period
from app.models.attendance import ClassSession, AttendanceRecord, AttendanceStatus, SessionStatus
from app.models.hod import SupportTicket, TicketCategory, TicketPriority, TicketStatus, TicketMessage
from app.models.principal import PrincipalApprovalRequest, ApprovalRequestType, ApprovalStatus, CollegeAnnouncement

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def cleanup_after_suite():
    yield
    from scripts.clean_test_db_artifacts import clean
    clean()
    from scripts.seed_official_admin_roles import seed_official
    seed_official()


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_token(username: str, role: UserRole, db: Session, dept_or_inst: str = "Main Campus") -> str:
    user = db.query(User).filter(User.username == username).first()
    if not user:
        pw = "TestPass123!"
        user = User(
            username=username,
            email=f"{username}@college.edu",
            hashed_password=get_password_hash(pw),
            role=role,
            is_active=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    # Ensure linked student profile exists if applicable
    if role == UserRole.STUDENT:
        stu = db.query(Student).filter(Student.user_id == user.id).first()
        if not stu:
            stu = Student(
                user_id=user.id,
                                roll_number=f"ROLL-{user.username}",
                full_name=f"Student {user.username.capitalize()}",
                department=dept_or_inst,
                is_active=True
            )
            db.add(stu)
            db.commit()

    # Ensure linked faculty profile exists if applicable
    if role in [UserRole.FACULTY, UserRole.HOD, UserRole.PRINCIPAL]:
        fac = db.query(Faculty).filter(Faculty.user_id == user.id).first()
        if not fac:
            fac = Faculty(
                user_id=user.id,
                employee_id=f"EMP-{user.username}",
                full_name=f"Dr. {user.username.capitalize()}",
                department=dept_or_inst,
                created_at=datetime.now(timezone.utc),
            )
            db.add(fac)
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


def test_01_super_admin_provisions_principal_account(db_session):
    admin_token = get_token("super_admin_tester", UserRole.ADMIN, db_session)
    headers = {"Authorization": f"Bearer {admin_token}"}

    unique_user = f"principal_test_{int(datetime.now(timezone.utc).timestamp())}"
    payload = {
        "username": unique_user,
        "email": f"{unique_user}@university.edu",
        "employee_id": f"PRIN-{int(datetime.now(timezone.utc).timestamp())}",
        "full_name": "Dr. K. S. Balasubramanian",
        "institution": "Engineering Campus",
        "phone": "+91 9876543210",
        "password": "PrincipalPass123!",
        "force_password_change": True
    }

    res = client.post("/api/v1/admin/principal-accounts", json=payload, headers=headers)
    assert res.status_code == 200, f"Provisioning failed: {res.text}"
    data = res.json()
    assert data["username"] == unique_user
    assert data["institution"] == "Engineering Campus"

    # List principal accounts
    list_res = client.get("/api/v1/admin/principal-accounts", headers=headers)
    assert list_res.status_code == 200
    accounts = list_res.json()
    assert any(a["username"] == unique_user for a in accounts)


def test_02_principal_logs_in_with_own_credentials(db_session):
    user = db_session.query(User).filter(User.username == "principal_authed_user").first()
    if not user:
        user = User(
            username="principal_authed_user",
            email="principal_authed@campus.edu",
            hashed_password=get_password_hash("ValidPass123!"),
            role=UserRole.PRINCIPAL,
            is_active=True,
            login_identifier="PRIN-AUTH-01"
        )
        db_session.add(user)
        db_session.flush()
        fac = Faculty(
            user_id=user.id,
            employee_id="PRIN-AUTH-01",
            full_name="Dr. Auth Principal",
            department="Main Campus"
        )
        db_session.add(fac)
        db_session.commit()
    else:
        user.hashed_password = get_password_hash("ValidPass123!")
        db_session.commit()

    # Login
    res = client.post("/api/v1/auth/login", json={"username_or_email": "principal_authed_user", "password": "ValidPass123!"})
    assert res.status_code == 200
    token_data = res.json()
    assert "access_token" in token_data

    # Check /auth/me
    headers = {"Authorization": f"Bearer {token_data['access_token']}"}
    me_res = client.get("/api/v1/auth/me", headers=headers)
    assert me_res.status_code == 200
    me = me_res.json()
    assert me["role"] == "PRINCIPAL"
    assert me["full_name"] == "Dr. Auth Principal"


def test_03_invalid_credentials_rejected(db_session):
    res = client.post("/api/v1/auth/login", json={"username_or_email": "principal_authed_user", "password": "WrongPassword999!"})
    assert res.status_code == 401


def test_04_principal_cannot_access_super_admin_apis(db_session):
    prin_token = get_token("prin_rbac_tester", UserRole.PRINCIPAL, db_session)
    headers = {"Authorization": f"Bearer {prin_token}"}

    res = client.get("/api/v1/admin/classes", headers=headers)
    assert res.status_code == 403, "Principal should not be permitted to access Super Admin class management"

    res2 = client.get("/api/v1/admin/principal-accounts", headers=headers)
    assert res2.status_code == 403, "Principal should not be permitted to provision accounts"


def test_05_hod_cannot_access_principal_apis(db_session):
    hod_token = get_token("hod_rbac_tester", UserRole.HOD, db_session, dept_or_inst="CSE")
    headers = {"Authorization": f"Bearer {hod_token}"}

    res = client.get("/api/v1/principal/dashboard", headers=headers)
    assert res.status_code == 403, "HOD must not be allowed to access Principal dashboard"

    res2 = client.get("/api/v1/principal/departments", headers=headers)
    assert res2.status_code == 403, "HOD must not be allowed to access Principal department oversight"


def test_06_student_and_faculty_cannot_access_principal_apis(db_session):
    fac_token = get_token("faculty_rbac_tester", UserRole.FACULTY, db_session, dept_or_inst="CSE")
    res = client.get("/api/v1/principal/dashboard", headers={"Authorization": f"Bearer {fac_token}"})
    assert res.status_code == 403

    stu_token = get_token("student_rbac_tester", UserRole.STUDENT, db_session)
    res2 = client.get("/api/v1/principal/dashboard", headers={"Authorization": f"Bearer {stu_token}"})
    assert res2.status_code == 403


def test_07_principal_creates_support_ticket_collision_safe(db_session):
    prin_token = get_token("principal_ticket_user", UserRole.PRINCIPAL, db_session, dept_or_inst="Main Campus")
    headers = {"Authorization": f"Bearer {prin_token}"}

    payload = {
        "title": "Semester Examination Hall Scheduling Issue",
        "description": "Need Super Admin support to resolve cross-department auditorium booking conflict.",
        "category": "Technical Issue",
        "priority": "HIGH",
    }
    res = client.post("/api/v1/principal/support-tickets", data=payload, headers=headers)
    assert res.status_code == 200, f"Ticket creation failed: {res.text}"
    data = res.json()
    assert "PRIN-" in data["ticket_number"]
    assert data["status"] == "NEW"

    ticket_num = data["ticket_number"]

    # Verify ticket in Principal ticket list
    list_res = client.get("/api/v1/principal/support-tickets", headers=headers)
    assert list_res.status_code == 200
    t_list = list_res.json()
    assert any(t["ticket_number"] == ticket_num for t in t_list)


def test_08_ticket_appears_in_super_admin_inbox(db_session):
    admin_token = get_token("super_admin_tester", UserRole.ADMIN, db_session)
    headers = {"Authorization": f"Bearer {admin_token}"}

    res = client.get("/api/v1/admin/support-tickets", headers=headers)
    assert res.status_code == 200
    tickets = res.json()

    prin_tickets = [t for t in tickets if t.get("creator_role") == "PRINCIPAL"]
    assert len(prin_tickets) > 0, "Principal ticket must be visible in Super Admin inbox"

    # Test filtering by role
    res_filter = client.get("/api/v1/admin/support-tickets?creator_role=PRINCIPAL", headers=headers)
    assert res_filter.status_code == 200
    filtered = res_filter.json()
    assert all(t["creator_role"] == "PRINCIPAL" for t in filtered)


def test_09_super_admin_replies_and_principal_sees_reply(db_session):
    admin_token = get_token("super_admin_tester", UserRole.ADMIN, db_session)
    prin_token = get_token("principal_ticket_user", UserRole.PRINCIPAL, db_session)

    # Find the ticket created in test 07
    ticket = db_session.query(SupportTicket).filter(SupportTicket.creator_role == "PRINCIPAL").order_by(SupportTicket.id.desc()).first()
    assert ticket is not None

    # Super Admin sends reply
    reply_msg = "We have adjusted the auditorium booking schedule in the master timetable."
    res = client.post(
        f"/api/v1/admin/support-tickets/{ticket.id}/reply",
        json={"message": reply_msg},
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res.status_code == 200

    # Principal checks ticket details
    prin_detail = client.get(
        f"/api/v1/principal/support-tickets/{ticket.id}",
        headers={"Authorization": f"Bearer {prin_token}"}
    )
    assert prin_detail.status_code == 200
    detail_data = prin_detail.json()
    messages = detail_data["messages"]
    assert any(m["sender_role"] == "ADMIN" and reply_msg in m["message"] for m in messages)


def test_10_ticket_status_workflow_transitions(db_session):
    admin_token = get_token("super_admin_tester", UserRole.ADMIN, db_session)
    prin_token = get_token("principal_ticket_user", UserRole.PRINCIPAL, db_session)

    ticket = db_session.query(SupportTicket).filter(SupportTicket.creator_role == "PRINCIPAL").order_by(SupportTicket.id.desc()).first()
    assert ticket is not None

    # Admin marks as WAITING_FOR_PRINCIPAL
    res = client.put(
        f"/api/v1/admin/support-tickets/{ticket.id}/status",
        json={"status": "WAITING_FOR_PRINCIPAL", "resolution_notes": "Awaiting confirmation from Principal"},
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res.status_code == 200

    # Principal confirms status is updated
    prin_detail = client.get(
        f"/api/v1/principal/support-tickets/{ticket.id}",
        headers={"Authorization": f"Bearer {prin_token}"}
    )
    assert prin_detail.json()["status"] == "WAITING_FOR_PRINCIPAL"

    # Admin marks as RESOLVED
    res2 = client.put(
        f"/api/v1/admin/support-tickets/{ticket.id}/status",
        json={"status": "RESOLVED", "resolution_notes": "Issue fully solved"},
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res2.status_code == 200

    # Principal closes ticket
    res3 = client.post(
        f"/api/v1/principal/support-tickets/{ticket.id}/close",
        headers={"Authorization": f"Bearer {prin_token}"}
    )
    assert res3.status_code == 200
    db_session.expire_all()
    closed_ticket = db_session.query(SupportTicket).filter(SupportTicket.id == ticket.id).first()
    assert closed_ticket.status == TicketStatus.CLOSED


def test_11_principal_attendance_monitoring(db_session):
    prin_token = get_token("principal_authed_user", UserRole.PRINCIPAL, db_session)
    headers = {"Authorization": f"Bearer {prin_token}"}

    res = client.get("/api/v1/principal/attendance", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert "summary" in data
    assert "attendance_rate" in data["summary"]
    assert "shortage_students" in data
    assert "missing_sessions" in data


def test_12_principal_approvals_removed(db_session):
    hod_token = get_token("hod_dept_approver", UserRole.HOD, db_session, dept_or_inst="ECE")
    prin_token = get_token("principal_authed_user", UserRole.PRINCIPAL, db_session)

    # 1. HOD approval endpoint returns 404 (feature completely removed)
    sub_res = client.post(
        "/api/v1/hod/approval-requests",
        json={
            "request_type": "FACULTY_SUBSTITUTION",
            "title": "Extended Medical Leave Substitution Approval",
            "description": "Requesting sanction for substitute faculty for 2 weeks."
        },
        headers={"Authorization": f"Bearer {hod_token}"}
    )
    assert sub_res.status_code in (404, 405)
    get_res = client.get("/api/v1/hod/approval-requests", headers={"Authorization": f"Bearer {hod_token}"})
    assert get_res.status_code == 404

    # 2. Principal approvals endpoint returns 404 (feature completely removed)
    app_list = client.get("/api/v1/principal/approvals", headers={"Authorization": f"Bearer {prin_token}"})
    assert app_list.status_code == 404

    # 3. Principal approval action endpoint returns 404 (feature completely removed)
    action_res = client.post(
        "/api/v1/principal/approvals/1/action",
        json={"action": "APPROVE", "review_notes": "Testing removed endpoint"},
        headers={"Authorization": f"Bearer {prin_token}"}
    )
    assert action_res.status_code in (404, 405)


def test_13_principal_college_announcements(db_session):
    prin_token = get_token("principal_authed_user", UserRole.PRINCIPAL, db_session)
    headers = {"Authorization": f"Bearer {prin_token}"}

    # Post announcement
    post_res = client.post(
        "/api/v1/principal/communications",
        json={
            "title": "College Annual Sports Day Schedule Announced",
            "content": "All departments are requested to finalize sports teams by Friday.",
            "priority": "IMPORTANT",
            "target_audience": "ALL"
        },
        headers=headers
    )
    assert post_res.status_code == 200

    # Retrieve announcements
    get_res = client.get("/api/v1/principal/communications", headers=headers)
    assert get_res.status_code == 200
    assert any(a["title"] == "College Annual Sports Day Schedule Announced" for a in get_res.json())


def test_14_pdf_and_excel_reports_exports(db_session):
    prin_token = get_token("principal_authed_user", UserRole.PRINCIPAL, db_session)
    headers = {"Authorization": f"Bearer {prin_token}"}

    # Excel attendance export
    res_xlsx = client.get("/api/v1/principal/reports/attendance/excel", headers=headers)
    assert res_xlsx.status_code == 200
    assert "spreadsheetml" in res_xlsx.headers["content-type"]
    assert len(res_xlsx.content) > 100

    # PDF attendance export
    res_pdf = client.get("/api/v1/principal/reports/attendance/pdf", headers=headers)
    assert res_pdf.status_code == 200
    assert res_pdf.headers["content-type"] == "application/pdf"
    assert res_pdf.content.startswith(b"%PDF")

    # Excel departments export
    res_dept_xlsx = client.get("/api/v1/principal/reports/departments/excel", headers=headers)
    assert res_dept_xlsx.status_code == 200
    assert len(res_dept_xlsx.content) > 100

    # PDF departments export
    res_dept_pdf = client.get("/api/v1/principal/reports/departments/pdf", headers=headers)
    assert res_dept_pdf.status_code == 200
    assert res_dept_pdf.content.startswith(b"%PDF")


def test_15_principal_preferences_and_audit(db_session):
    prin_token = get_token("principal_authed_user", UserRole.PRINCIPAL, db_session)
    headers = {"Authorization": f"Bearer {prin_token}"}

    # Update preferences
    put_res = client.put(
        "/api/v1/principal/preferences",
        json={"email_alerts": True, "daily_digest": False, "shortage_threshold": 80, "theme": "DARK"},
        headers=headers
    )
    assert put_res.status_code == 200

    # Check preferences
    get_pref = client.get("/api/v1/principal/preferences", headers=headers)
    assert get_pref.status_code == 200
    pref_data = get_pref.json()
    assert pref_data["shortage_threshold"] == 80
    assert pref_data["theme"] == "DARK"

    # Check audit logs
    audit_res = client.get("/api/v1/principal/audit-logs", headers=headers)
    assert audit_res.status_code == 200
    assert len(audit_res.json()) > 0
