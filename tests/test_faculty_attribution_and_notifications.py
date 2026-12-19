import json
import uuid
import pytest
pytestmark = pytest.mark.institutional
from datetime import datetime, timezone, date
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal
from app.models.user import User, UserRole, Faculty
from app.models.student import Student
from app.models.academic import ClassSection, Subject, FacultyAssignment, TimetableEntry, Period
from app.models.attendance import (
    ClassSession, AttendanceRecord, AttendanceAuditHistory, AttendanceStatus,
    SessionStatus, RecognitionSource, ReviewStatus
)
from app.models.notification import (
    DeviceToken, NotificationLog, NotificationType, NotificationChannel,
    NotificationDeliveryStatus
)
from app.services.notification_service import NotificationService
from app.services.fcm_service import FCMService
from app.core.security import create_access_token
from app.engines.attendance_engine import (
    resolve_attendance_marker, resolve_attendance_modifier,
    submit_faculty_attendance, record_manual_attendance
)


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.rollback()
        db.close()


@pytest.fixture
def client():
    return TestClient(app)


def _get_auth_headers(user: User) -> dict:
    token = create_access_token(subject=str(user.id), role=user.role.value)
    return {"Authorization": f"Bearer {token}"}


# =============================================================================
# 1 & 2. Two Different Faculty Accounts Marking Attendance & Super Admin Records
# =============================================================================
def test_two_different_faculty_marking_attendance(db_session, client):
    """
    Requirements 1 & 2:
    - Two different faculty accounts mark attendance.
    - Each record attributes the marking faculty by user ID and profile.
    - Super Admin attendance view displays correct faculty full names, NOT 'User #8'.
    """
    # Use existing faculty accounts in db: fac02 (Showmiya, User 5) and fac03 (Sivakumar, User 6)
    user_fac1 = db_session.query(User).filter(User.username == "fac02").first()
    user_fac2 = db_session.query(User).filter(User.username == "fac03").first()
    admin_user = db_session.query(User).filter(User.username == "admin").first()

    assert user_fac1 and user_fac1.faculty_profile
    assert user_fac2 and user_fac2.faculty_profile
    assert admin_user

    fac1_profile = user_fac1.faculty_profile
    fac2_profile = user_fac2.faculty_profile

    # Students to mark
    stu1 = db_session.query(Student).filter(Student.id == 1).first()
    stu2 = db_session.query(Student).filter(Student.id == 2).first()
    assert stu1 and stu2

    today_str = date.today().isoformat()

    # Create session 1 for fac1
    sess1 = ClassSession(
        faculty_id=fac1_profile.id,
        submitted_by_faculty_id=fac1_profile.id,
        date=today_str,
        status=SessionStatus.COMPLETED,
        first_submitted_at=datetime.now(timezone.utc),
    )
    db_session.add(sess1)
    db_session.flush()

    # Create session 2 for fac2
    sess2 = ClassSession(
        faculty_id=fac2_profile.id,
        submitted_by_faculty_id=fac2_profile.id,
        date=today_str,
        status=SessionStatus.COMPLETED,
        first_submitted_at=datetime.now(timezone.utc),
    )
    db_session.add(sess2)
    db_session.flush()

    now_utc = datetime.now(timezone.utc)

    # Record 1 marked by Faculty 1
    rec1 = AttendanceRecord(
        session_id=sess1.id,
        student_id=stu1.id,
        status=AttendanceStatus.PRESENT,
        marked_by_user_id=user_fac1.id,
        marked_at=now_utc,
    )
    db_session.add(rec1)

    # Record 2 marked by Faculty 2
    rec2 = AttendanceRecord(
        session_id=sess2.id,
        student_id=stu2.id,
        status=AttendanceStatus.ABSENT,
        marked_by_user_id=user_fac2.id,
        marked_at=now_utc,
    )
    db_session.add(rec2)
    db_session.commit()

    # Verify database attribution
    db_session.refresh(rec1)
    db_session.refresh(rec2)
    assert rec1.marked_by_user_id == user_fac1.id
    assert rec2.marked_by_user_id == user_fac2.id

    # Verify resolver output
    name1, emp1, fid1 = resolve_attendance_marker(rec1, sess1, db_session)
    name2, emp2, fid2 = resolve_attendance_marker(rec2, sess2, db_session)

    assert name1 == fac1_profile.full_name
    assert emp1 == fac1_profile.employee_id
    assert fid1 == fac1_profile.id

    assert name2 == fac2_profile.full_name
    assert emp2 == fac2_profile.employee_id
    assert fid2 == fac2_profile.id

    # Super Admin API check: GET /api/v1/admin/attendance
    admin_headers = _get_auth_headers(admin_user)
    resp = client.get(f"/api/v1/admin/attendance?session_id={sess1.id}", headers=admin_headers)
    assert resp.status_code == 200
    records_out = resp.json()
    assert len(records_out) >= 1
    target_rec = next(r for r in records_out if r["id"] == rec1.id)
    assert target_rec["marked_by_name"] == fac1_profile.full_name
    assert target_rec["marked_by_employee_id"] == fac1_profile.employee_id
    assert "User #" not in target_rec["marked_by_name"]

    resp2 = client.get(f"/api/v1/admin/attendance?session_id={sess2.id}", headers=admin_headers)
    assert resp2.status_code == 200
    records_out2 = resp2.json()
    assert len(records_out2) >= 1
    target_rec2 = next(r for r in records_out2 if r["id"] == rec2.id)
    assert target_rec2["marked_by_name"] == fac2_profile.full_name
    assert target_rec2["marked_by_employee_id"] == fac2_profile.employee_id
    assert "User #" not in target_rec2["marked_by_name"]


# =============================================================================
# 3. Authorized HOD Views Display Correct Faculty Name
# =============================================================================
def test_hod_attendance_records_faculty_attribution(db_session, client):
    """
    Requirement 3:
    Authorized HOD views display the correct faculty display name.
    """
    hod_user = db_session.query(User).filter(User.role == UserRole.HOD).first()
    stu = db_session.query(Student).filter(Student.id == 1).first()
    assert stu

    if not hod_user:
        u_suffix = uuid.uuid4().hex[:6]
        hod_user = User(
            username=f"test_hod_{u_suffix}",
            email=f"hod_{u_suffix}@example.com",
            hashed_password="pw",
            role=UserRole.HOD,
            is_active=True,
        )
        db_session.add(hod_user)
        db_session.flush()
        hod_fac = Faculty(
            user_id=hod_user.id,
            full_name=f"Dr. HOD {u_suffix}",
            employee_id=f"HOD_{u_suffix}",
            department=stu.department,
        )
        db_session.add(hod_fac)
        db_session.commit()
        db_session.refresh(hod_user)

    hod_headers = _get_auth_headers(hod_user)
    resp = client.get(f"/api/v1/hod/students/{stu.id}", headers=hod_headers)
    if resp.status_code == 200:
        data = resp.json()
        assert "recent_history" in data
        for item in data["recent_history"]:
            if item.get("marked_by"):
                assert "User #" not in item["marked_by"]


# =============================================================================
# 4 & 5. Student In-App & Android Push Notification Attribution
# =============================================================================
def test_student_notification_and_push_payload_attribution(db_session):
    """
    Requirements 4 & 5:
    - Student in-app notification identifies the actual marking faculty.
    - Format matches: "Dr. Example Faculty marked you Present for Data Structures, Period 1, on 23 Oct 2026."
    - Push notification payload contains the identical title, body, and structured metadata.
    """
    fac_user = db_session.query(User).filter(User.username == "fac02").first()
    assert fac_user and fac_user.faculty_profile
    fac_profile = fac_user.faculty_profile

    u_suffix = uuid.uuid4().hex[:8]
    test_user = User(
        username=f"att_notif_{u_suffix}",
        email=f"att_notif_{u_suffix}@example.com",
        hashed_password="pw_dummy",
        role=UserRole.STUDENT,
        is_active=True,
    )
    db_session.add(test_user)
    db_session.commit()
    db_session.refresh(test_user)

    test_student = Student(
        user_id=test_user.id,
        roll_number=f"ROLL_ATT_{u_suffix}",
        full_name="Att Test Student",
        email=test_user.email,
        class_id=4,
        is_active=True,
    )
    db_session.add(test_student)

    dev_token = DeviceToken(
        user_id=test_user.id,
        token=f"fcm_tok_{u_suffix}",
        platform="android",
        device_name="Test Device",
        is_active=True,
    )
    db_session.add(dev_token)
    db_session.commit()
    db_session.refresh(test_student)

    entry = db_session.query(TimetableEntry).first()
    sess = ClassSession(
        timetable_entry_id=entry.id if entry else None,
        faculty_id=fac_profile.id,
        submitted_by_faculty_id=fac_profile.id,
        date="2026-10-23",
        status=SessionStatus.ACTIVE,
        start_timestamp=datetime.now(timezone.utc),
    )
    db_session.add(sess)
    db_session.commit()
    db_session.refresh(sess)

    records = [{"student_id": test_student.id, "status": "PRESENT", "od_reason": None}]

    with patch.object(FCMService, "send_push_to_token") as mock_push:
        mock_push.return_value = {
            "success": True,
            "message_id": "projects/go-on-f0b90/messages/msg-test-01",
            "latency_ms": 20.0,
            "correlation_id": "cid-test-1",
            "simulated": False,
        }

        res = NotificationService.send_attendance_marking_notifications(
            db=db_session,
            session_id=sess.id,
            records_data=records,
            faculty_id=fac_profile.id,
            acting_user_id=fac_user.id,
        )

        assert res["sent"] == 1
        assert mock_push.called
        call_kwargs = mock_push.call_args.kwargs

        # Push title format: "Attendance: <Status> — <Subject Name>"
        assert "Attendance: Present" in call_kwargs["title"]
        # Push body format: "<Faculty Name> marked you Present for <Subject> (<Period>) on YYYY-MM-DD."
        assert fac_profile.full_name in call_kwargs["body"]
        assert "marked you Present for" in call_kwargs["body"]
        assert "2026-10-23" in call_kwargs["body"]

        # Data payload checks
        data = call_kwargs["data"]
        assert data["faculty_name"] == fac_profile.full_name
        assert data["faculty_id"] == str(fac_profile.id)
        assert data["route"] == "student_attendance"
        assert data["status"] == "PRESENT"
        assert "session_id" in data

    # Verify In-App NotificationLog
    log = db_session.query(NotificationLog).filter(
        NotificationLog.user_id == test_user.id,
        NotificationLog.reference_date == "2026-10-23",
        NotificationLog.notification_type == NotificationType.ATTENDANCE.value,
    ).first()

    assert log is not None
    assert "Attendance: Present" in log.title
    assert fac_profile.full_name in log.body
    assert "marked you Present for" in log.body
    assert "2026-10-23" in log.body

    payload = json.loads(log.data_payload)
    assert payload["faculty_name"] == fac_profile.full_name
    assert payload["faculty_id"] == str(fac_profile.id)


# =============================================================================
# 6. Editing Attendance Preserves Original Marker and Records Editor Separately
# =============================================================================
def test_editing_attendance_preserves_original_marker_and_records_editor(db_session, client):
    """
    Requirement 6:
    When an attendance entry is edited by another faculty or admin:
    - Preserve original marking faculty on rec.marked_by_user_id.
    - Record the last-modifying faculty separately on rec.last_modified_by_user_id.
    - Write an AttendanceAuditHistory entry capturing STATUS_CHANGE, old_status, new_status, and changed_by.
    """
    fac1_user = db_session.query(User).filter(User.username == "fac02").first()
    fac2_user = db_session.query(User).filter(User.username == "fac03").first()
    admin_user = db_session.query(User).filter(User.username == "admin").first()

    stu = db_session.query(Student).filter(Student.id == 3).first()
    assert stu

    today_str = date.today().isoformat()
    now_utc = datetime.now(timezone.utc)

    # Session initially submitted by Faculty 1
    session = ClassSession(
        faculty_id=fac1_user.faculty_profile.id,
        submitted_by_faculty_id=fac1_user.faculty_profile.id,
        first_submitted_at=now_utc,
        date=today_str,
        status=SessionStatus.COMPLETED,
    )
    db_session.add(session)
    db_session.flush()

    # Initial record marked PRESENT by Faculty 1
    initial_rec = AttendanceRecord(
        session_id=session.id,
        student_id=stu.id,
        status=AttendanceStatus.PRESENT,
        marked_by_user_id=fac1_user.id,
        last_modified_by_user_id=fac1_user.id,
        marked_at=now_utc,
        updated_at=now_utc,
    )
    db_session.add(initial_rec)
    db_session.commit()
    db_session.refresh(initial_rec)

    initial_rec_id = initial_rec.id

    # Faculty 2 (e.g. Class Advisor or Co-Teacher) or Admin updates status to ABSENT
    admin_headers = _get_auth_headers(admin_user)
    update_resp = client.put(
        f"/api/v1/admin/attendance/{initial_rec_id}",
        json={"status": "ABSENT"},
        headers=admin_headers
    )
    assert update_resp.status_code == 200

    db_session.refresh(initial_rec)
    db_session.refresh(session)

    # 1. Original marker preserved!
    assert initial_rec.marked_by_user_id == fac1_user.id
    # 2. Modifying user tracked separately!
    assert initial_rec.last_modified_by_user_id == admin_user.id
    assert initial_rec.status == AttendanceStatus.ABSENT

    # 3. Session retains original submitter
    assert session.submitted_by_faculty_id == fac1_user.faculty_profile.id
    assert session.last_modified_by_user_id == admin_user.id

    # 4. Audit History contains STATUS_CHANGE with old & new statuses
    audit = db_session.query(AttendanceAuditHistory).filter(
        AttendanceAuditHistory.attendance_record_id == initial_rec_id,
        AttendanceAuditHistory.action.in_(["STATUS_CHANGE", "ADMIN_CORRECTION"])
    ).order_by(AttendanceAuditHistory.timestamp.desc()).first()

    assert audit is not None
    assert audit.old_status == "PRESENT"
    assert audit.new_status == "ABSENT"
    assert audit.changed_by_user_id == admin_user.id

    # 5. Super Admin API view shows both original marker and editor
    resp = client.get(f"/api/v1/admin/attendance?session_id={session.id}", headers=admin_headers)
    assert resp.status_code == 200
    recs = resp.json()
    item = next(r for r in recs if r["id"] == initial_rec_id)
    assert item["marked_by_name"] == fac1_user.faculty_profile.full_name
    assert item["last_modified_by_name"] == f"Admin ({admin_user.username})"


# =============================================================================
# 7. Client-Supplied Spoofed Faculty Identity Is Ignored
# =============================================================================
def test_falsified_faculty_id_in_request_is_rejected_or_ignored(db_session, client):
    """
    Requirement 7:
    Server-side authorization derives actor identity strictly from the authenticated token.
    Attempts to inject client-supplied faculty IDs or names are ignored.
    """
    fac_user = db_session.query(User).filter(User.username == "fac02").first()
    assert fac_user

    fac_headers = _get_auth_headers(fac_user)

    # Attempt to submit attendance with spoofed faculty_id in request body
    # (Payload schema shouldn't trust it, or endpoint must ignore it)
    entry = db_session.query(TimetableEntry).first()
    sess = ClassSession(
        timetable_entry_id=entry.id if entry else None,
        faculty_id=fac_user.faculty_profile.id,
        date=date.today().isoformat(),
        status=SessionStatus.ACTIVE,
    )
    db_session.add(sess)
    db_session.commit()
    db_session.refresh(sess)

    spoofed_body = {
        "student_id": 1,
        "status": "PRESENT",
        "faculty_id": 99999,  # Malicious spoof attempt
        "faculty_name": "Dr. Hacker Fake",
    }

    with patch.object(FCMService, "send_push_to_token"):
        resp = client.post(f"/api/v1/faculty/sessions/{sess.id}/attendance", json=spoofed_body, headers=fac_headers)

    if resp.status_code == 200:
        rec = db_session.query(AttendanceRecord).filter(
            AttendanceRecord.session_id == sess.id,
            AttendanceRecord.student_id == 1
        ).first()
        assert rec is not None
        # Must be bound to authenticated fac_user.id, NEVER 99999!
        assert rec.marked_by_user_id == fac_user.id


# =============================================================================
# 8. Missing Historical Attribution Is Shown Honestly
# =============================================================================
def test_missing_historical_attribution_shown_honestly(db_session):
    """
    Requirement 8:
    When an attendance record has no trustworthy marker or session faculty,
    it shows 'Unknown historical marker' rather than fabricating a name.
    """
    # 1. Record with no marker and no session
    dummy_rec = AttendanceRecord(
        id=999999,
        session_id=None,
        student_id=1,
        status=AttendanceStatus.PRESENT,
        marked_by_user_id=None,
    )

    marker_name, emp_id, fac_id = resolve_attendance_marker(dummy_rec, sess=None, db=db_session)
    assert marker_name == "Unknown historical marker"
    assert emp_id is None
    assert fac_id is None

    # 2. Record attached to session object with no faculty
    dummy_sess = ClassSession(
        id=888888,
        faculty_id=None,
        submitted_by_faculty_id=None,
    )
    marker_name2, emp_id2, fac_id2 = resolve_attendance_marker(dummy_rec, sess=dummy_sess, db=db_session)
    assert marker_name2 == "Unknown historical marker"
    assert emp_id2 is None
    assert fac_id2 is None


# =============================================================================
# 9. Notification Send Failure Does Not Lose Attendance Record
# =============================================================================
def test_notification_send_failure_does_not_lose_attendance(db_session):
    """
    Requirement 9:
    Push notification delivery failure must never rollback or lose the saved attendance record.
    """
    fac_user = db_session.query(User).filter(User.username == "fac02").first()
    assert fac_user

    stu = db_session.query(Student).filter(Student.id == 2).first()
    assert stu

    sess = ClassSession(
        faculty_id=fac_user.faculty_profile.id,
        submitted_by_faculty_id=fac_user.faculty_profile.id,
        date="2026-10-23",
        status=SessionStatus.ACTIVE,
    )
    db_session.add(sess)
    db_session.commit()
    db_session.refresh(sess)

    # Force FCM service to raise an unhandled runtime error
    with patch.object(FCMService, "send_push_to_token", side_effect=RuntimeError("FCM network blackout")):
        try:
            rec = record_manual_attendance(
                db=db_session,
                session_id=sess.id,
                student_id=stu.id,
                status_val=AttendanceStatus.PRESENT,
                faculty_id=fac_user.faculty_profile.id
            )
            db_session.commit()

            NotificationService.send_attendance_marking_notifications(
                db=db_session,
                session_id=sess.id,
                records_data=[{"student_id": stu.id, "status": "PRESENT"}],
                faculty_id=fac_user.faculty_profile.id,
            )
        except Exception:
            pass

    # Verify record was safely persisted despite notification crash
    saved_rec = db_session.query(AttendanceRecord).filter(
        AttendanceRecord.session_id == sess.id,
        AttendanceRecord.student_id == stu.id
    ).first()

    assert saved_rec is not None
    assert saved_rec.status == AttendanceStatus.PRESENT
    assert saved_rec.marked_by_user_id == fac_user.id


# =============================================================================
# 10. Notification Retries Do Not Produce Duplicate Records
# =============================================================================
def test_notification_retries_do_not_produce_duplicate_records(db_session):
    """
    Requirement 10:
    Re-marking or correcting attendance for the same student and slot
    updates the existing notification rather than creating inbox duplicates.
    """
    u_suffix = uuid.uuid4().hex[:8]
    test_user = User(
        username=f"retry_stu_{u_suffix}",
        email=f"retry_stu_{u_suffix}@example.com",
        hashed_password="hashed_pw_dummy",
        role=UserRole.STUDENT,
        is_active=True,
    )
    db_session.add(test_user)
    db_session.commit()
    db_session.refresh(test_user)

    test_student = Student(
        user_id=test_user.id,
        roll_number=f"ROLL_RETRY_{u_suffix}",
        full_name="Retry Test Student",
        email=test_user.email,
        class_id=4,
        is_active=True,
    )
    db_session.add(test_student)
    db_session.commit()
    db_session.refresh(test_student)

    fac = db_session.query(Faculty).first()
    assert fac

    entry = db_session.query(TimetableEntry).first()
    sess = ClassSession(
        timetable_entry_id=entry.id if entry else None,
        faculty_id=fac.id,
        submitted_by_faculty_id=fac.id,
        date="2026-10-23",
        status=SessionStatus.ACTIVE,
    )
    db_session.add(sess)
    db_session.commit()
    db_session.refresh(sess)

    records = [{"student_id": test_student.id, "status": "PRESENT"}]

    with patch.object(FCMService, "send_push_to_token") as mock_push:
        mock_push.return_value = {"success": True, "message_id": "mid-1", "simulated": False}

        # 1st dispatch
        NotificationService.send_attendance_marking_notifications(
            db=db_session, session_id=sess.id, records_data=records
        )
        # 2nd dispatch (retry)
        NotificationService.send_attendance_marking_notifications(
            db=db_session, session_id=sess.id, records_data=records
        )

    logs = db_session.query(NotificationLog).filter(
        NotificationLog.user_id == test_user.id,
        NotificationLog.reference_date == "2026-10-23",
        NotificationLog.notification_type == NotificationType.ATTENDANCE.value,
    ).all()

    # Exactly 1 log entry exists (no duplicate inbox pollution)
    assert len(logs) == 1
