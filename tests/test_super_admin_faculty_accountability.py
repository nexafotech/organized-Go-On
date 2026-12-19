import uuid
from datetime import datetime, timezone, timedelta
from unittest.mock import patch
import pytest
pytestmark = pytest.mark.institutional
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal, init_db, engine
from app.models.user import User, UserRole, Faculty
from app.models.student import Student
from app.models.academic import (
    ClassSection, Subject, Period, FacultyAssignment, TimetableEntry
)
from app.models.attendance import (
    ClassSession, AttendanceRecord, AttendanceAuditHistory,
    SessionStatus, AttendanceStatus, RecognitionSource, ReviewStatus
)
from app.models.hod import FacultySubstitution, SubstitutionStatus
from app.core.security import create_access_token


@pytest.fixture
def db():
    init_db(engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def admin_headers(db):
    admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()
    if not admin_user:
        admin_user = User(
            username=f"admin_{uuid.uuid4().hex[:6]}",
            role=UserRole.ADMIN,
            is_active=True,
            hashed_password="hash",
        )
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)

    token = create_access_token(subject=str(admin_user.id), role=admin_user.role.value)
    admin_user.session_token = token
    db.commit()
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def student_headers(db):
    stu_user = db.query(User).filter(User.role == UserRole.STUDENT).first()
    if not stu_user:
        stu_user = User(
            username=f"stu_{uuid.uuid4().hex[:6]}",
            role=UserRole.STUDENT,
            is_active=True,
            hashed_password="hash",
        )
        db.add(stu_user)
        db.commit()
        db.refresh(stu_user)

    token = create_access_token(subject=str(stu_user.id), role=stu_user.role.value)
    stu_user.session_token = token
    db.commit()
    return {"Authorization": f"Bearer {token}"}


# ============================================================================
# 1. DATABASE SCHEMA & SAFE MIGRATION
# ============================================================================

def test_accountability_schema_and_migration(db):
    """Verifies that all accountability columns and audit history tables exist."""
    session_cols = [c.name for c in ClassSession.__table__.columns]
    assert "submitted_by_faculty_id" in session_cols
    assert "first_submitted_at" in session_cols
    assert "last_modified_by_user_id" in session_cols
    assert "last_modified_at" in session_cols

    record_cols = [c.name for c in AttendanceRecord.__table__.columns]
    assert "marked_by_user_id" in record_cols
    assert "last_modified_by_user_id" in record_cols

    audit_cols = [c.name for c in AttendanceAuditHistory.__table__.columns]
    assert "session_id" in audit_cols
    assert "student_id" in audit_cols
    assert "action" in audit_cols
    assert "old_status" in audit_cols
    assert "new_status" in audit_cols
    assert "changed_by_user_id" in audit_cols


# ============================================================================
# 2. DIFFERENT FACULTY MARKING ATTENDANCE
# ============================================================================

def test_different_faculty_marking_attendance(db, client):
    """
    Validates that when different faculty members mark attendance for different classes,
    the submitting faculty is derived from authenticated credentials and recorded properly.
    """
    from app.engines.attendance_engine import record_manual_attendance

    u1 = db.query(User).filter(User.username == "fac02").first()
    u2 = db.query(User).filter(User.username == "fac03").first()
    assert u1 and u2

    fac1 = u1.faculty_profile
    fac2 = u2.faculty_profile

    # Create 2 separate sessions
    sess1 = ClassSession(
        faculty_id=fac1.id,
        date="2026-10-23",
        status=SessionStatus.ACTIVE,
        start_timestamp=datetime.now(timezone.utc),
    )
    sess2 = ClassSession(
        faculty_id=fac2.id,
        date="2026-10-23",
        status=SessionStatus.ACTIVE,
        start_timestamp=datetime.now(timezone.utc),
    )
    db.add_all([sess1, sess2])
    db.commit()
    db.refresh(sess1)
    db.refresh(sess2)

    student1 = db.query(Student).first()
    assert student1

    # Faculty 1 marks attendance in session 1
    rec1 = record_manual_attendance(
        db, session_id=sess1.id, student_id=student1.id,
        status_val=AttendanceStatus.PRESENT, faculty_id=fac1.id
    )

    db.refresh(sess1)
    assert sess1.submitted_by_faculty_id == fac1.id
    assert sess1.first_submitted_at is not None
    assert rec1.marked_by_user_id == u1.id

    # Verify audit history logged for session 1
    audits = db.query(AttendanceAuditHistory).filter(
        AttendanceAuditHistory.session_id == sess1.id
    ).all()
    assert len(audits) >= 1
    assert audits[0].action == "INITIAL_SUBMISSION"
    assert audits[0].changed_by_user_id == u1.id


# ============================================================================
# 3. SCHEDULED VS ACTUAL FACULTY DISTINCTION (SUBSTITUTES)
# ============================================================================

def test_substitute_faculty_distinction(db, client, admin_headers):
    """
    Verifies that scheduled faculty and actual submitting faculty are distinguished,
    and substitute faculty is prominently surfaced.
    """
    facs = db.query(Faculty).limit(2).all()
    assert len(facs) >= 2
    fac_sched, fac_sub = facs[0], facs[1]

    tt_entry = db.query(TimetableEntry).first()
    assert tt_entry

    # Use clean test date 2026-10-26 (Monday) matching tt_entry (Monday)
    test_date = "2026-10-26"
    sess = ClassSession(
        timetable_entry_id=tt_entry.id,
        faculty_id=fac_sub.id,
        submitted_by_faculty_id=fac_sub.id,
        date=test_date,
        status=SessionStatus.COMPLETED,
        start_timestamp=datetime.now(timezone.utc),
        first_submitted_at=datetime.now(timezone.utc),
    )
    db.add(sess)
    db.commit()
    db.refresh(sess)

    try:
        # Fetch register via Admin API
        resp = client.get(f"/api/v1/admin/accountability/register?date={test_date}&page_size=100", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()

        # Find the row for this session
        match = next((item for item in data["items"] if item["session_id"] == sess.id), None)
        assert match is not None
        assert match["marked_faculty_id"] == fac_sub.id
        assert match["marked_faculty_name"] == fac_sub.full_name
        assert match["is_substitute"] is True
    finally:
        db.delete(sess)
        db.commit()


# ============================================================================
# 4. PENDING CLASSES FROM TIMETABLE RULES
# ============================================================================

def test_pending_classes_calculation(db, client, admin_headers):
    """
    Verifies that scheduled timetable slots without a completed session
    are reported as PENDING, and no invented faculty attribution is applied.
    """
    tt_entry = db.query(TimetableEntry).first()
    assert tt_entry

    day_name = tt_entry.day_of_week
    # Pick a date matching this day of week in the future
    test_date = "2026-10-26"  # Monday
    # Ensure no session exists for this slot on this date
    db.query(ClassSession).filter(
        ClassSession.timetable_entry_id == tt_entry.id,
        ClassSession.date == test_date,
    ).delete()
    db.commit()

    resp = client.get(f"/api/v1/admin/accountability/register?date={test_date}", headers=admin_headers)
    assert resp.status_code == 200
    items = resp.json()["items"]

    # Slot must be listed as PENDING with no session_id
    pending_items = [it for it in items if it["completion_status"] == "PENDING"]
    assert len(pending_items) >= 1
    sample = pending_items[0]
    assert sample["session_id"] is None
    assert "Pending" in sample["marked_faculty_name"] or "Not Marked" in sample["marked_faculty_name"]
    assert sample["first_submitted_at"] is None


# ============================================================================
# 5. OVERVIEW DASHBOARD METRICS
# ============================================================================

def test_overview_dashboard_metrics(db, client, admin_headers):
    """Tests GET /api/v1/admin/accountability/overview returns real database-backed figures."""
    resp = client.get("/api/v1/admin/accountability/overview?date=2026-10-22", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "summary" in data
    s = data["summary"]
    assert "total_classes_expected" in s
    assert "classes_marked" in s
    assert "classes_pending" in s
    assert "total_sessions_recorded" in s
    assert "total_present" in s
    assert "total_absent" in s
    assert "faculty_marked_count" in s
    assert isinstance(data["top_faculty_pending"], list)


# ============================================================================
# 6. REGISTER FILTERS AND PAGINATION
# ============================================================================

def test_register_filters_and_pagination(db, client, admin_headers):
    """Tests filtering by completion status, class, search, and pagination."""
    # Filter by COMPLETED
    resp = client.get("/api/v1/admin/accountability/register?completion_status=COMPLETED&page=1&page_size=5", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["page"] == 1
    assert data["page_size"] == 5
    for item in data["items"]:
        assert item["completion_status"] == "COMPLETED"

    # Filter by PENDING
    resp_pend = client.get("/api/v1/admin/accountability/register?completion_status=PENDING&page=1&page_size=5", headers=admin_headers)
    assert resp_pend.status_code == 200
    for item in resp_pend.json()["items"]:
        assert item["completion_status"] == "PENDING"


# ============================================================================
# 7. DETAILED ATTENDANCE VIEW & AUDIT HISTORY
# ============================================================================

def test_session_detail_and_audit_history(db, client, admin_headers):
    """Tests detailed view of a session including roster and audit trail."""
    sess = db.query(ClassSession).filter(ClassSession.attendance_records.any()).first()
    assert sess

    resp = client.get(f"/api/v1/admin/accountability/sessions/sess_{sess.id}/detail", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()

    assert data["session_id"] == sess.id
    assert "scheduled_faculty" in data
    assert "marked_faculty" in data
    assert "roster" in data
    assert len(data["roster"]) > 0
    assert "missing_students" in data
    assert "audit_history" in data
    assert "summary" in data


# ============================================================================
# 8. ATTENDANCE EDITS PRESERVE ATTRIBUTION
# ============================================================================

def test_attendance_correction_preserves_attribution(db, client, admin_headers):
    """
    Verifies that when an administrator modifies attendance, the original submitter
    is preserved, last_modified_by is updated, and an audit trail entry is recorded.
    """
    from app.engines.attendance_engine import admin_correct_attendance

    sess = db.query(ClassSession).filter(ClassSession.attendance_records.any()).first()
    assert sess

    rec = sess.attendance_records[0]
    original_marked_by = rec.marked_by_user_id

    admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()
    assert admin_user

    # Correct attendance from PRESENT to ABSENT
    corrected = admin_correct_attendance(
        db,
        session_id=sess.id,
        student_id=rec.student_id,
        new_status=AttendanceStatus.ABSENT,
        reason="Medical leave verification",
        admin_user_id=admin_user.id
    )

    db.refresh(corrected)
    # Original attribution must NOT be overwritten
    if original_marked_by:
        assert corrected.marked_by_user_id == original_marked_by
    assert corrected.last_modified_by_user_id == admin_user.id

    # Check Audit History
    audit = db.query(AttendanceAuditHistory).filter(
        AttendanceAuditHistory.session_id == sess.id,
        AttendanceAuditHistory.student_id == rec.student_id,
        AttendanceAuditHistory.action == "ADMIN_CORRECTION",
    ).order_by(AttendanceAuditHistory.timestamp.desc()).first()

    assert audit is not None
    assert audit.changed_by_user_id == admin_user.id
    assert audit.changed_by_role == "ADMIN"
    assert audit.new_status == "ABSENT"
    assert "Medical leave" in audit.reason


# ============================================================================
# 9. FACULTY-WISE ATTENDANCE ACTIVITY VIEW
# ============================================================================

def test_faculty_activity_view(db, client, admin_headers):
    """Tests GET /api/v1/admin/accountability/faculty/{id}/activity."""
    fac = db.query(Faculty).first()
    assert fac

    resp = client.get(f"/api/v1/admin/accountability/faculty/{fac.id}/activity", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "faculty" in data
    assert data["faculty"]["id"] == fac.id
    assert "metrics" in data
    assert "marked_sessions" in data
    assert "pending_sessions" in data


# ============================================================================
# 10. SECURITY: UNAUTHORIZED REQUESTS REJECTED
# ============================================================================

def test_unauthorized_access_rejected(client, student_headers):
    """Verifies that non-admin accounts (students) receive HTTP 403 Forbidden."""
    # Student token
    res1 = client.get("/api/v1/admin/accountability/overview", headers=student_headers)
    assert res1.status_code == 403

    res2 = client.get("/api/v1/admin/accountability/register", headers=student_headers)
    assert res2.status_code == 403

    # Unauthenticated
    res3 = client.get("/api/v1/admin/accountability/overview")
    assert res3.status_code == 401


# ============================================================================
# 11. EXPORTS INTEGRATION: EXCEL, CSV, AND PDF
# ============================================================================

def test_accountability_exports(client, admin_headers):
    """Tests Excel, CSV, and PDF export generation with active filters."""
    # Excel
    res_excel = client.get("/api/v1/admin/export/faculty-accountability/excel?status=COMPLETED", headers=admin_headers)
    assert res_excel.status_code == 200
    assert len(res_excel.content) > 1000

    # CSV
    res_csv = client.get("/api/v1/admin/export/faculty-accountability/csv", headers=admin_headers)
    assert res_csv.status_code == 200
    assert "Class Section" in res_csv.text or "Scheduled Faculty" in res_csv.text

    # PDF
    res_pdf = client.get("/api/v1/admin/export/faculty-accountability/pdf", headers=admin_headers)
    assert res_pdf.status_code == 200
    assert res_pdf.content.startswith(b"%PDF")
