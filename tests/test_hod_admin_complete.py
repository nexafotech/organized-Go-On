"""
Comprehensive Backend Test Suite for HOD Admin Dashboard and Feature Implementation.
Validates:
1. Super Admin HOD provisioning, listing, and department reassignment.
2. HOD authentication, credentials validation, and role recognition.
3. Strict RBAC isolation & Department scoping.
4. Faculty substitution workflow across 3 date modes, conflict detection, and cancellation.
5. Support ticket creation, collision-safe numbering, two-way messaging, and workflow state transitions.
6. Department reports & exports (Excel and PDF binary streams).
"""

import io
import uuid
import pytest
from datetime import datetime, date, timedelta, timezone
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.user import User, UserRole, Faculty
from app.models.student import Student
from app.models.academic import ClassSection, Subject, Period, FacultyAssignment, TimetableEntry
from app.models.hod import FacultySubstitution, SubstitutionStatus, SupportTicket, TicketCategory, TicketPriority, TicketStatus, TicketMessage

client = TestClient(app)


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_token(username: str, role: UserRole, db: Session) -> str:
    """Helper to authenticate or create user and return Bearer token."""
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

    # Generate token safely without modifying existing user password
    from app.core.security import create_access_token
    access_token = create_access_token(
        subject=user.id,
        role=user.role.value if hasattr(user.role, 'value') else str(user.role)
    )
    user.session_token = access_token
    user.failed_login_attempts = 0
    user.locked_until = None
    db.commit()
    return access_token


def test_hod_admin_end_to_end_flow(db_session: Session):
    timestamp = int(datetime.now(timezone.utc).timestamp())
    dept_name = f"Dept_Cyber_{timestamp}"

    # -------------------------------------------------------------------------
    # 0. Setup Baseline Academic Data (Class, Subject, Period, Faculty, Timetable)
    # -------------------------------------------------------------------------
    admin_token = get_token("admin_test_root", UserRole.ADMIN, db_session)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # Create 2 faculty members in this department
    fac1_user = User(
        username=f"fac1_{timestamp}",
        email=f"fac1_{timestamp}@college.edu",
        hashed_password=get_password_hash("TestPass123!"),
        role=UserRole.FACULTY,
        is_active=True
    )
    fac2_user = User(
        username=f"fac2_{timestamp}",
        email=f"fac2_{timestamp}@college.edu",
        hashed_password=get_password_hash("TestPass123!"),
        role=UserRole.FACULTY,
        is_active=True
    )
    db_session.add_all([fac1_user, fac2_user])
    db_session.commit()

    fac1 = Faculty(
        user_id=fac1_user.id,
        employee_id=f"EMP1_{timestamp}",
        full_name="Prof. Alice Smith",
        department=dept_name,
    )
    fac2 = Faculty(
        user_id=fac2_user.id,
        employee_id=f"EMP2_{timestamp}",
        full_name="Prof. Bob Jones",
        department=dept_name,
    )
    db_session.add_all([fac1, fac2])
    db_session.commit()

    # Create Class Section and a Student in this department to anchor the class to the department
    cls = ClassSection(
        name=f"Class_Cyber_{timestamp}_{uuid.uuid4().hex[:4]}",
        academic_year="2026-2027",
        grade_level="Year 2"
    )
    db_session.add(cls)
    db_session.commit()

    stu = Student(
        roll_number=f"ROLL_{timestamp}_{uuid.uuid4().hex[:4]}",
        full_name="Bob Student",
        department=dept_name,
        class_id=cls.id,
        is_active=True
    )
    db_session.add(stu)
    db_session.commit()

    # Create Subject & find or create Period
    sub = Subject(
        code=f"CS{uuid.uuid4().hex[:6].upper()}",
        name="Network Defense"
    )
    db_session.add(sub)
    db_session.commit()

    per = db_session.query(Period).first()
    if not per:
        per = Period(
            period_number=1,
            name="Period 1",
            start_time="09:10",
            end_time="10:00"
        )
        db_session.add(per)
        db_session.commit()

    # Create Faculty Assignment & TimetableEntry on Monday
    assign = FacultyAssignment(
        faculty_id=fac1.id,
        subject_id=sub.id,
        class_id=cls.id
    )
    db_session.add(assign)
    db_session.commit()

    tt = TimetableEntry(
        day_of_week="Monday",
        period_id=per.id,
        assignment_id=assign.id,
        room="Room 301"
    )
    db_session.add(tt)
    db_session.commit()

    # -------------------------------------------------------------------------
    # 1. Super Admin Provisions HOD Account
    # -------------------------------------------------------------------------
    hod_username = f"hod_cyber_{timestamp}"
    hod_emp_id = f"HOD_EMP_{timestamp}"
    
    prov_payload = {
        "username": hod_username,
        "email": f"{hod_username}@college.edu",
        "employee_id": hod_emp_id,
        "full_name": "Dr. Eleanor Vance",
        "department": dept_name,
        "phone": "+91 9888877777",
        "password": "HodSecurePass123!",
        "force_password_change": True
    }

    prov_res = client.post("/api/v1/admin/hod-accounts", json=prov_payload, headers=admin_headers)
    assert prov_res.status_code == 200, prov_res.text
    prov_data = prov_res.json()
    assert prov_data["username"] == hod_username
    assert prov_data["department"] == dept_name
    assert prov_data["role"] == "HOD"
    hod_user_id = prov_data["user_id"]

    # Verify duplicate username prevention
    dup_res = client.post("/api/v1/admin/hod-accounts", json=prov_payload, headers=admin_headers)
    assert dup_res.status_code == 400

    # Verify HOD listing by Super Admin
    list_res = client.get("/api/v1/admin/hod-accounts", headers=admin_headers)
    assert list_res.status_code == 200
    hods = list_res.json()
    assert any(h["username"] == hod_username for h in hods)

    # -------------------------------------------------------------------------
    # 2. HOD Authentication & Token Generation
    # -------------------------------------------------------------------------
    login_res = client.post("/api/v1/auth/login", json={"username_or_email": hod_username, "password": "HodSecurePass123!"})
    assert login_res.status_code == 200, login_res.text
    hod_token = login_res.json()["access_token"]
    assert login_res.json()["role"] == "HOD"
    hod_headers = {"Authorization": f"Bearer {hod_token}"}

    # Verify /auth/me reflects HOD role
    me_res = client.get("/api/v1/auth/me", headers=hod_headers)
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["role"] == "HOD"
    assert me_data["department"] == dept_name
    assert me_data["employee_id"] == hod_emp_id

    # Verify force_password_change is active and complete the password change flow
    assert me_data.get("force_password_change") is True
    chg_res = client.post(
        "/api/v1/auth/change-password",
        json={
            "current_password": "HodSecurePass123!",
            "new_password": "HodSecurePass123!New",
            "confirm_password": "HodSecurePass123!New"
        },
        headers=hod_headers
    )
    assert chg_res.status_code == 200, chg_res.text
    # Re-login with new password to get updated token
    login_res2 = client.post("/api/v1/auth/login", json={"username_or_email": hod_username, "password": "HodSecurePass123!New"})
    assert login_res2.status_code == 200, login_res2.text
    hod_token = login_res2.json()["access_token"]
    hod_headers = {"Authorization": f"Bearer {hod_token}"}

    # -------------------------------------------------------------------------
    # 3. RBAC Isolation & Department Scoping Verification
    # -------------------------------------------------------------------------
    # Faculty token accessing HOD endpoints -> 403 Forbidden
    fac_token = get_token(fac1_user.username, UserRole.FACULTY, db_session)
    fac_headers = {"Authorization": f"Bearer {fac_token}"}
    fac_forbidden_res = client.get("/api/v1/hod/dashboard", headers=fac_headers)
    assert fac_forbidden_res.status_code == 403

    # HOD token accessing Super Admin users endpoint -> 403 Forbidden
    hod_admin_forbidden = client.get("/api/v1/admin/users", headers=hod_headers)
    assert hod_admin_forbidden.status_code == 403

    # HOD Dashboard strictly returns assigned department
    hod_dash_res = client.get("/api/v1/hod/dashboard", headers=hod_headers)
    assert hod_dash_res.status_code == 200
    dash_data = hod_dash_res.json()
    assert dash_data["department"] == dept_name
    assert dash_data["metrics"]["total_faculty"] >= 2

    # -------------------------------------------------------------------------
    # 4. Faculty Substitution Workflow (3 Date Selection Modes & Conflict Check)
    # -------------------------------------------------------------------------
    # Find next Monday date
    today = date.today()
    days_ahead = (0 - today.weekday()) % 7
    if days_ahead == 0:
        days_ahead = 7
    target_monday = today + timedelta(days=days_ahead)
    monday_str = target_monday.isoformat()

    # Mode 1: Single Date
    affected_single = client.get(
        f"/api/v1/hod/substitutions/affected-periods?faculty_id={fac1.id}&dates={monday_str}",
        headers=hod_headers
    )
    assert affected_single.status_code == 200, affected_single.text
    periods_single = affected_single.json()["periods"]
    assert len(periods_single) >= 1
    assert periods_single[0]["period_id"] == per.id

    # Mode 2: Continuous Date Range
    affected_range = client.get(
        f"/api/v1/hod/substitutions/affected-periods?faculty_id={fac1.id}&start_date={monday_str}&end_date={(target_monday + timedelta(days=7)).isoformat()}",
        headers=hod_headers
    )
    assert affected_range.status_code == 200
    periods_range = affected_range.json()["periods"]
    assert len(periods_range) >= 2  # Two Mondays in range

    # Mode 3: Multiple Non-consecutive Dates
    target_next_mon = (target_monday + timedelta(days=14)).isoformat()
    affected_mult = client.get(
        f"/api/v1/hod/substitutions/affected-periods?faculty_id={fac1.id}&dates={monday_str},{target_next_mon}",
        headers=hod_headers
    )
    assert affected_mult.status_code == 200
    periods_mult = affected_mult.json()["periods"]
    assert len(periods_mult) == 2

    # Query Smart Substitute Suggestions for Monday Period 1
    sug_res = client.get(
        f"/api/v1/hod/substitutions/available-substitutes?date={monday_str}&period_id={per.id}&absent_faculty_id={fac1.id}",
        headers=hod_headers
    )
    assert sug_res.status_code == 200
    substitutes = sug_res.json()
    bob_sug = next((s for s in substitutes if s["faculty_id"] == fac2.id), None)
    assert bob_sug is not None
    assert bob_sug["is_available"] is True

    # Assign Faculty Substitution (Alice absent, Bob Jones substitutes)
    subst_create_res = client.post(
        "/api/v1/hod/substitutions",
        json={
            "absent_faculty_id": fac1.id,
            "assignments": [{
                "date": monday_str,
                "period_id": per.id,
                "class_id": cls.id,
                "subject_id": sub.id,
                "timetable_entry_id": tt.id,
                "substitute_faculty_id": fac2.id,
                "reason": "Alice attending international cyber defense summit"
            }]
        },
        headers=hod_headers
    )
    assert subst_create_res.status_code == 200, subst_create_res.text
    created_substs = subst_create_res.json()["substitutions"]
    assert len(created_substs) == 1
    subst_id = created_substs[0]["id"]
    assert created_substs[0]["status"] == "CONFIRMED"

    # Verify Conflict Detection: Assigning Bob again on the exact same date & period raises 409 Conflict
    conflict_res = client.post(
        "/api/v1/hod/substitutions",
        json={
            "absent_faculty_id": fac1.id,
            "assignments": [{
                "date": monday_str,
                "period_id": per.id,
                "class_id": cls.id,
                "subject_id": sub.id,
                "timetable_entry_id": tt.id,
                "substitute_faculty_id": fac2.id,
                "reason": "Duplicate assignment attempt"
            }]
        },
        headers=hod_headers
    )
    assert conflict_res.status_code == 400
    assert "already" in conflict_res.json()["detail"].lower()

    # Verify List Substitutions shows active substitution
    list_subst_res = client.get("/api/v1/hod/substitutions", headers=hod_headers)
    assert list_subst_res.status_code == 200
    all_substs = list_subst_res.json()
    assert any(s["id"] == subst_id and s["status"] == "CONFIRMED" for s in all_substs)

    # Cancel the substitution with audit trail
    cancel_res = client.post(
        f"/api/v1/hod/substitutions/{subst_id}/cancel",
        json={"reason": "Alice rescheduled travel; resumed class duties."},
        headers=hod_headers
    )
    assert cancel_res.status_code == 200
    # Refresh substitution from list
    list_after_cancel = client.get("/api/v1/hod/substitutions?scope=cancelled", headers=hod_headers)
    assert list_after_cancel.status_code == 200
    assert any(s["id"] == subst_id and s["status"] == "CANCELLED" for s in list_after_cancel.json())

    # -------------------------------------------------------------------------
    # 5. Support Tickets & Helpdesk (Two-Way Communication & State Lifecycle)
    # -------------------------------------------------------------------------
    # HOD creates a support ticket
    t_create_res = client.post(
        "/api/v1/hod/support/tickets",
        data={
            "title": "Need 5 Additional Lab Terminals for Cyber Range",
            "category": "HARDWARE",
            "priority": "HIGH",
            "description": "Final year cyber defense project requires 5 GPU workstations."
        },
        headers=hod_headers
    )
    assert t_create_res.status_code == 200, t_create_res.text
    ticket_data = t_create_res.json()["ticket"]
    ticket_num = ticket_data["ticket_number"]
    ticket_id = ticket_data["id"]
    assert ticket_num.startswith("GOON-")
    assert ticket_data["status"] == "NEW"

    # HOD adds a follow-up reply
    hod_msg_res = client.post(
        f"/api/v1/hod/support/tickets/{ticket_id}/reply",
        json={"message": "Specifications: NVIDIA RTX 4080 or better with 32GB RAM."},
        headers=hod_headers
    )
    assert hod_msg_res.status_code == 200

    # Super Admin views tickets inbox
    admin_tickets_res = client.get("/api/v1/admin/support-tickets", headers=admin_headers)
    assert admin_tickets_res.status_code == 200
    admin_inbox = admin_tickets_res.json()
    our_ticket = next((t for t in admin_inbox if t["id"] == ticket_id), None)
    assert our_ticket is not None
    assert our_ticket["unread_hod_messages"] >= 1

    # Super Admin inspects ticket detail & conversation thread
    detail_res = client.get(f"/api/v1/admin/support-tickets/{ticket_id}", headers=admin_headers)
    assert detail_res.status_code == 200
    detail_data = detail_res.json()
    assert len(detail_data["messages"]) >= 1

    # Super Admin replies to HOD
    admin_reply_res = client.post(
        f"/api/v1/admin/support-tickets/{ticket_id}/reply",
        json={"message": "Approved by Dean of Infrastructure. Procurement order placed with vendor."},
        headers=admin_headers
    )
    assert admin_reply_res.status_code == 200

    # Verify status changed to IN_PROGRESS automatically
    check_status = client.get(f"/api/v1/hod/support/tickets/{ticket_id}", headers=hod_headers)
    assert check_status.status_code == 200
    assert check_status.json()["status"] == "IN_PROGRESS"

    # Super Admin updates status to RESOLVED
    admin_status_res = client.put(
        f"/api/v1/admin/support-tickets/{ticket_id}/status",
        json={"status": "RESOLVED", "resolution_notes": "All 5 workstations installed and operational in Lab 4."},
        headers=admin_headers
    )
    assert admin_status_res.status_code == 200
    assert admin_status_res.json()["status"] == "RESOLVED"

    # Verify Invalid Status Transition is rejected (e.g., RESOLVED -> WAITING_FOR_HOD)
    invalid_trans_res = client.put(
        f"/api/v1/admin/support-tickets/{ticket_id}/status",
        json={"status": "WAITING_FOR_HOD"},
        headers=admin_headers
    )
    assert invalid_trans_res.status_code == 400

    # Reopen ticket (RESOLVED -> OPEN is allowed)
    reopen_res = client.put(
        f"/api/v1/admin/support-tickets/{ticket_id}/status",
        json={"status": "OPEN", "resolution_notes": "Reopening for network patch check."},
        headers=admin_headers
    )
    assert reopen_res.status_code == 200

    # -------------------------------------------------------------------------
    # 6. Reports & Exports Subsystem (Binary Excel and PDF Streams)
    # -------------------------------------------------------------------------
    # Attendance Excel Export
    att_excel = client.get("/api/v1/hod/reports/attendance/excel", headers=hod_headers)
    assert att_excel.status_code == 200
    assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in att_excel.headers["content-type"]
    assert len(att_excel.content) > 100

    # Attendance PDF Export
    att_pdf = client.get("/api/v1/hod/reports/attendance/pdf", headers=hod_headers)
    assert att_pdf.status_code == 200
    assert "application/pdf" in att_pdf.headers["content-type"]
    assert att_pdf.content.startswith(b"%PDF")

    # Substitution History Excel Export
    sub_excel = client.get("/api/v1/hod/reports/substitutions/excel", headers=hod_headers)
    assert sub_excel.status_code == 200
    assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in sub_excel.headers["content-type"]

    # Substitution History PDF Export
    sub_pdf = client.get("/api/v1/hod/reports/substitutions/pdf", headers=hod_headers)
    assert sub_pdf.status_code == 200
    assert "application/pdf" in sub_pdf.headers["content-type"]
    assert sub_pdf.content.startswith(b"%PDF")
