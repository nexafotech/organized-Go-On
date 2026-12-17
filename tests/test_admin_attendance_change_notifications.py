import json
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.core.database import SessionLocal, init_db, engine
from app.core.security import create_access_token, get_password_hash
from app.models.user import User, Faculty, UserRole
from app.models.student import Student
from app.models.academic import ClassSection, Subject, Period, FacultyAssignment, TimetableEntry
from app.models.attendance import ClassSession, AttendanceRecord, AttendanceStatus, SessionStatus
from app.models.notification import (
    DeviceToken, NotificationLog, NotificationType, NotificationChannel,
    NotificationDeliveryStatus
)
from app.services.fcm_service import reset_firebase_app
from app.services.notification_service import NotificationService

client = TestClient(app)


@pytest.fixture(scope="module")
def db_session():
    init_db(engine)
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture(autouse=True)
def clean_fcm():
    reset_firebase_app()
    yield
    reset_firebase_app()


@pytest.fixture(scope="module")
def setup_test_data(db_session: Session):
    # 1. Admin User
    admin = db_session.query(User).filter(User.username == "test_admin_att").first()
    if not admin:
        admin = User(
            username="test_admin_att",
            email="test_admin_att@college.edu",
            hashed_password=get_password_hash("admin123"),
            role=UserRole.ADMIN,
            is_active=True,
        )
        db_session.add(admin)
        db_session.commit()
        db_session.refresh(admin)

    admin_token = create_access_token(subject=admin.id, role="admin")

    # 2. Test Student A (Primary target)
    student_user_a = db_session.query(User).filter(User.username == "test_student_notif_a").first()
    if not student_user_a:
        student_user_a = User(
            username="test_student_notif_a",
            email="test_student_notif_a@college.edu",
            hashed_password=get_password_hash("student123"),
            role=UserRole.STUDENT,
            is_active=True,
        )
        db_session.add(student_user_a)
        db_session.commit()
        db_session.refresh(student_user_a)

    student_a = db_session.query(Student).filter(Student.user_id == student_user_a.id).first()
    if not student_a:
        student_a = Student(
            user_id=student_user_a.id,
            roll_number="TEST_ROLL_9901",
            full_name="Aarav Sharma",
            is_active=True,
        )
        db_session.add(student_a)
        db_session.commit()
        db_session.refresh(student_a)

    student_token_a = create_access_token(subject=student_user_a.id, role="student")

    # 3. Test Student B (Control / non-target)
    student_user_b = db_session.query(User).filter(User.username == "test_student_notif_b").first()
    if not student_user_b:
        student_user_b = User(
            username="test_student_notif_b",
            email="test_student_notif_b@college.edu",
            hashed_password=get_password_hash("student123"),
            role=UserRole.STUDENT,
            is_active=True,
        )
        db_session.add(student_user_b)
        db_session.commit()
        db_session.refresh(student_user_b)

    student_b = db_session.query(Student).filter(Student.user_id == student_user_b.id).first()
    if not student_b:
        student_b = Student(
            user_id=student_user_b.id,
            roll_number="TEST_ROLL_9902",
            full_name="Bhavna Patel",
            is_active=True,
        )
        db_session.add(student_b)
        db_session.commit()
        db_session.refresh(student_b)

    student_token_b = create_access_token(subject=student_user_b.id, role="student")

    # 4. Academic Structure: Class, Subject (OOPS), Period, Assignment, TimetableEntry, Session
    class_sec = db_session.query(ClassSection).filter(ClassSection.name == "CSE-Test-A").first()
    if not class_sec:
        class_sec = ClassSection(name="CSE-Test-A", grade_level="Year 3", academic_year="2025-2026")
        db_session.add(class_sec)
        db_session.commit()
        db_session.refresh(class_sec)

    subject = db_session.query(Subject).filter(Subject.code == "OOPS").first()
    if not subject:
        subject = Subject(code="OOPS", name="Object Oriented Programming System")
        db_session.add(subject)
        db_session.commit()
        db_session.refresh(subject)

    period = db_session.query(Period).filter(Period.period_number == 99).first()
    if not period:
        period = Period(
            period_number=99,
            name="Period 99",
            start_time="10:00",
            end_time="10:50",
        )
        db_session.add(period)
        db_session.commit()
        db_session.refresh(period)

    assignment = db_session.query(FacultyAssignment).filter(
        FacultyAssignment.subject_id == subject.id,
        FacultyAssignment.class_id == class_sec.id,
    ).first()
    if not assignment:
        assignment = FacultyAssignment(
            subject_id=subject.id,
            class_id=class_sec.id,
        )
        db_session.add(assignment)
        db_session.commit()
        db_session.refresh(assignment)

    tt_entry = db_session.query(TimetableEntry).filter(
        TimetableEntry.assignment_id == assignment.id,
        TimetableEntry.period_id == period.id,
        TimetableEntry.day_of_week == "Wednesday",
    ).first()
    if not tt_entry:
        tt_entry = TimetableEntry(
            day_of_week="Wednesday",
            period_id=period.id,
            assignment_id=assignment.id,
            room="Lab 3",
        )
        db_session.add(tt_entry)
        db_session.commit()
        db_session.refresh(tt_entry)

    faculty = db_session.query(Faculty).first()
    faculty_id = faculty.id if faculty else 3

    session = db_session.query(ClassSession).filter(
        ClassSession.date == "2026-10-21",
        ClassSession.timetable_entry_id == tt_entry.id,
    ).first()
    if not session:
        session = ClassSession(
            timetable_entry_id=tt_entry.id,
            faculty_id=faculty_id,
            date="2026-10-21",
            status=SessionStatus.COMPLETED,
        )
        db_session.add(session)
        db_session.commit()
        db_session.refresh(session)

    # 5. Attendance Record for Student A
    record_a = db_session.query(AttendanceRecord).filter(
        AttendanceRecord.session_id == session.id,
        AttendanceRecord.student_id == student_a.id,
    ).first()
    if not record_a:
        record_a = AttendanceRecord(
            session_id=session.id,
            student_id=student_a.id,
            status=AttendanceStatus.OD,
            od_reason="Hackathon",
        )
        db_session.add(record_a)
        db_session.commit()
        db_session.refresh(record_a)

    return {
        "admin": admin,
        "admin_token": admin_token,
        "student_a": student_a,
        "student_user_a": student_user_a,
        "student_token_a": student_token_a,
        "student_b": student_b,
        "student_user_b": student_user_b,
        "student_token_b": student_token_b,
        "subject": subject,
        "session": session,
        "record_a": record_a,
    }


def clean_student_notifications(db: Session, user_id: int):
    """Utility to clean notification logs for a test user."""
    db.query(NotificationLog).filter(NotificationLog.user_id == user_id).delete()
    db.commit()


# =============================================================================
# 1. OD -> Present Transition
# =============================================================================
def test_transition_od_to_present(db_session: Session, setup_test_data: dict):
    rec = setup_test_data["record_a"]
    user_a = setup_test_data["student_user_a"]
    admin_token = setup_test_data["admin_token"]

    rec.status = AttendanceStatus.OD
    rec.od_reason = "Hackathon"
    db_session.commit()
    clean_student_notifications(db_session, user_a.id)

    res = client.put(
        f"/api/v1/admin/attendance/{rec.id}",
        json={"status": "PRESENT", "od_reason": None},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "PRESENT"

    db_session.refresh(rec)
    assert rec.status == AttendanceStatus.PRESENT

    # In-app notification verification
    logs = db_session.query(NotificationLog).filter(
        NotificationLog.user_id == user_a.id,
        NotificationLog.notification_type == NotificationType.ATTENDANCE.value,
        NotificationLog.reference_date == "2026-10-21",
    ).all()
    assert len(logs) == 1
    log = logs[0]
    assert log.title == "Go-On • Attendance: Present"
    assert "Your attendance for OOPS on 21 Oct has been updated from OD to Present." in log.body
    assert log.channel_id == NotificationChannel.GO_ON_ATTENDANCE.value
    assert log.is_read is False


# =============================================================================
# 2. OD -> Absent Transition
# =============================================================================
def test_transition_od_to_absent(db_session: Session, setup_test_data: dict):
    rec = setup_test_data["record_a"]
    user_a = setup_test_data["student_user_a"]
    admin_token = setup_test_data["admin_token"]

    rec.status = AttendanceStatus.OD
    rec.od_reason = "Medical Leave"
    db_session.commit()
    clean_student_notifications(db_session, user_a.id)

    res = client.put(
        f"/api/v1/admin/attendance/{rec.id}",
        json={"status": "ABSENT"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "ABSENT"

    log = db_session.query(NotificationLog).filter(
        NotificationLog.user_id == user_a.id,
        NotificationLog.reference_date == "2026-10-21",
    ).first()
    assert log is not None
    assert log.title == "Go-On • Attendance: Absent"
    assert "Your attendance for OOPS on 21 Oct has been updated from OD to Absent." in log.body


# =============================================================================
# 3. Present -> Absent Transition
# =============================================================================
def test_transition_present_to_absent(db_session: Session, setup_test_data: dict):
    rec = setup_test_data["record_a"]
    user_a = setup_test_data["student_user_a"]
    admin_token = setup_test_data["admin_token"]

    rec.status = AttendanceStatus.PRESENT
    db_session.commit()
    clean_student_notifications(db_session, user_a.id)

    res = client.put(
        f"/api/v1/admin/attendance/{rec.id}",
        json={"status": "ABSENT"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "ABSENT"

    log = db_session.query(NotificationLog).filter(
        NotificationLog.user_id == user_a.id,
        NotificationLog.reference_date == "2026-10-21",
    ).first()
    assert log is not None
    assert log.title == "Go-On • Attendance: Absent"
    assert "Your attendance for OOPS on 21 Oct has been updated from Present to Absent." in log.body


# =============================================================================
# 4. Absent -> Present Transition
# =============================================================================
def test_transition_absent_to_present(db_session: Session, setup_test_data: dict):
    rec = setup_test_data["record_a"]
    user_a = setup_test_data["student_user_a"]
    admin_token = setup_test_data["admin_token"]

    rec.status = AttendanceStatus.ABSENT
    db_session.commit()
    clean_student_notifications(db_session, user_a.id)

    res = client.put(
        f"/api/v1/admin/attendance/{rec.id}",
        json={"status": "PRESENT"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "PRESENT"

    log = db_session.query(NotificationLog).filter(
        NotificationLog.user_id == user_a.id,
        NotificationLog.reference_date == "2026-10-21",
    ).first()
    assert log is not None
    assert log.title == "Go-On • Attendance: Present"
    assert "Your attendance for OOPS on 21 Oct has been updated from Absent to Present." in log.body


# =============================================================================
# 5. Status Unchanged -> No Notification Sent
# =============================================================================
def test_status_unchanged_suppresses_notification(db_session: Session, setup_test_data: dict):
    rec = setup_test_data["record_a"]
    user_a = setup_test_data["student_user_a"]
    admin_token = setup_test_data["admin_token"]

    rec.status = AttendanceStatus.PRESENT
    db_session.commit()
    clean_student_notifications(db_session, user_a.id)

    # Submitting identical status
    res = client.put(
        f"/api/v1/admin/attendance/{rec.id}",
        json={"status": "PRESENT"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 200

    # Ensure NO notification was created
    count = db_session.query(NotificationLog).filter(NotificationLog.user_id == user_a.id).count()
    assert count == 0


# =============================================================================
# 6. Invalid Status -> Rejected with 400
# =============================================================================
def test_invalid_attendance_status_rejected(db_session: Session, setup_test_data: dict):
    rec = setup_test_data["record_a"]
    user_a = setup_test_data["student_user_a"]
    admin_token = setup_test_data["admin_token"]

    clean_student_notifications(db_session, user_a.id)

    res = client.put(
        f"/api/v1/admin/attendance/{rec.id}",
        json={"status": "INVALID_STATE_XYZ"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 400
    assert "Invalid status" in res.json()["detail"]

    # No notification created
    count = db_session.query(NotificationLog).filter(NotificationLog.user_id == user_a.id).count()
    assert count == 0


# =============================================================================
# 7. Unauthorized Attendance Update -> Rejected with 401/403
# =============================================================================
def test_unauthorized_attendance_update_rejected(db_session: Session, setup_test_data: dict):
    rec = setup_test_data["record_a"]
    student_token = setup_test_data["student_token_a"]

    # Student trying to call admin endpoint
    res = client.put(
        f"/api/v1/admin/attendance/{rec.id}",
        json={"status": "PRESENT"},
        headers={"Authorization": f"Bearer {student_token}"},
    )
    assert res.status_code == 403

    # Unauthenticated user
    res_no_auth = client.put(
        f"/api/v1/admin/attendance/{rec.id}",
        json={"status": "PRESENT"},
    )
    assert res_no_auth.status_code in (401, 403)


# =============================================================================
# 8. Database Rollback / Failed Update -> No Notification
# =============================================================================
def test_nonexistent_record_update_no_notification(db_session: Session, setup_test_data: dict):
    user_a = setup_test_data["student_user_a"]
    admin_token = setup_test_data["admin_token"]

    clean_student_notifications(db_session, user_a.id)

    res = client.put(
        "/api/v1/admin/attendance/99999999",
        json={"status": "PRESENT"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 404
    assert res.json()["detail"] == "Attendance record not found"

    count = db_session.query(NotificationLog).filter(NotificationLog.user_id == user_a.id).count()
    assert count == 0


# =============================================================================
# 9. Successful In-App Notification Creation & Payload Integrity
# =============================================================================
def test_in_app_notification_creation_and_payload(db_session: Session, setup_test_data: dict):
    rec = setup_test_data["record_a"]
    user_a = setup_test_data["student_user_a"]
    admin_token = setup_test_data["admin_token"]

    rec.status = AttendanceStatus.OD
    rec.od_reason = "Conference"
    db_session.commit()
    clean_student_notifications(db_session, user_a.id)

    res = client.put(
        f"/api/v1/admin/attendance/{rec.id}",
        json={"status": "PRESENT"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 200

    log = db_session.query(NotificationLog).filter(
        NotificationLog.user_id == user_a.id,
        NotificationLog.notification_type == NotificationType.ATTENDANCE.value,
    ).first()
    assert log is not None
    assert log.channel_id == NotificationChannel.GO_ON_ATTENDANCE.value
    assert log.is_read is False

    payload = json.loads(log.data_payload)
    assert payload["type"] == "attendance"
    assert payload["route"] == "student_attendance"
    assert payload["status"] == "PRESENT"
    assert payload["previous_status"] == "OD"
    assert payload["subject"] == "OOPS"
    assert payload["date"] == "2026-10-21"
    assert payload["record_id"] == str(rec.id)


# =============================================================================
# 10. Correct Recipient Isolation
# =============================================================================
def test_recipient_isolation_between_students(db_session: Session, setup_test_data: dict):
    rec = setup_test_data["record_a"]
    user_a = setup_test_data["student_user_a"]
    user_b = setup_test_data["student_user_b"]
    admin_token = setup_test_data["admin_token"]

    rec.status = AttendanceStatus.ABSENT
    db_session.commit()
    clean_student_notifications(db_session, user_a.id)
    clean_student_notifications(db_session, user_b.id)

    res = client.put(
        f"/api/v1/admin/attendance/{rec.id}",
        json={"status": "PRESENT"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 200

    # Target Student A received notification
    log_a = db_session.query(NotificationLog).filter(NotificationLog.user_id == user_a.id).first()
    assert log_a is not None

    # Control Student B received ZERO notifications
    count_b = db_session.query(NotificationLog).filter(NotificationLog.user_id == user_b.id).count()
    assert count_b == 0


# =============================================================================
# 11. Duplicate-Request Protection & Idempotency
# =============================================================================
def test_duplicate_request_protection(db_session: Session, setup_test_data: dict):
    rec = setup_test_data["record_a"]
    user_a = setup_test_data["student_user_a"]
    admin_token = setup_test_data["admin_token"]

    rec.status = AttendanceStatus.OD
    db_session.commit()
    clean_student_notifications(db_session, user_a.id)

    # First request: OD -> PRESENT
    res1 = client.put(
        f"/api/v1/admin/attendance/{rec.id}",
        json={"status": "PRESENT"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res1.status_code == 200
    assert db_session.query(NotificationLog).filter(NotificationLog.user_id == user_a.id).count() == 1

    # Second request: duplicate identical request (e.g. client double-tap or network retry)
    res2 = client.put(
        f"/api/v1/admin/attendance/{rec.id}",
        json={"status": "PRESENT"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res2.status_code == 200

    # Count strictly remains 1 (no duplicate notification created)
    assert db_session.query(NotificationLog).filter(NotificationLog.user_id == user_a.id).count() == 1


# =============================================================================
# 12. FCM Success Delivery Mode
# =============================================================================
def test_fcm_success_delivery(db_session: Session, setup_test_data: dict):
    rec = setup_test_data["record_a"]
    user_a = setup_test_data["student_user_a"]
    admin_token = setup_test_data["admin_token"]

    # Register active device token for student A
    db_session.query(DeviceToken).filter(DeviceToken.user_id == user_a.id).delete()
    dev = DeviceToken(
        user_id=user_a.id,
        token="test_fcm_device_token_valid_12345678",
        platform="android",
        is_active=True,
    )
    db_session.add(dev)
    db_session.commit()

    rec.status = AttendanceStatus.OD
    db_session.commit()
    clean_student_notifications(db_session, user_a.id)

    with patch("firebase_admin.messaging.send", return_value="projects/test/messages/msg_99"):
        with patch("app.services.fcm_service.get_firebase_app", return_value=MagicMock()):
            res = client.put(
                f"/api/v1/admin/attendance/{rec.id}",
                json={"status": "PRESENT"},
                headers={"Authorization": f"Bearer {admin_token}"},
            )
            assert res.status_code == 200

    log = db_session.query(NotificationLog).filter(NotificationLog.user_id == user_a.id).first()
    assert log is not None
    assert log.status in (NotificationDeliveryStatus.PROVIDER_ACCEPTED.value, NotificationDeliveryStatus.SIMULATED.value)


# =============================================================================
# 13. FCM Failure Preserves Valid Attendance Update
# =============================================================================
def test_fcm_failure_preserves_attendance_update(db_session: Session, setup_test_data: dict):
    rec = setup_test_data["record_a"]
    user_a = setup_test_data["student_user_a"]
    admin_token = setup_test_data["admin_token"]

    db_session.query(DeviceToken).filter(DeviceToken.user_id == user_a.id).delete()
    dev = DeviceToken(
        user_id=user_a.id,
        token="test_fcm_failing_token_12345678",
        platform="android",
        is_active=True,
    )
    db_session.add(dev)
    db_session.commit()

    rec.status = AttendanceStatus.OD
    db_session.commit()
    clean_student_notifications(db_session, user_a.id)

    # Simulate FCM upstream outage / 503 error
    with patch("firebase_admin.messaging.send", side_effect=Exception("503 Service Unavailable: FCM Down")):
        with patch("app.services.fcm_service.get_firebase_app", return_value=MagicMock()):
            res = client.put(
                f"/api/v1/admin/attendance/{rec.id}",
                json={"status": "PRESENT"},
                headers={"Authorization": f"Bearer {admin_token}"},
            )
            assert res.status_code == 200
            assert res.json()["status"] == "PRESENT"

    # Attendance update must REMAIN SUCCESSFUL in DB
    db_session.refresh(rec)
    assert rec.status == AttendanceStatus.PRESENT

    # Notification log recorded with FAILED push status and descriptive error
    log = db_session.query(NotificationLog).filter(NotificationLog.user_id == user_a.id).first()
    assert log is not None
    assert log.status == NotificationDeliveryStatus.FAILED.value
    assert "FCM Down" in (log.error_message or "")
    # In-app inbox still displays the notification
    assert "updated from OD to Present" in log.body


# =============================================================================
# 14. Missing or Expired Device Token
# =============================================================================
def test_missing_or_expired_device_token(db_session: Session, setup_test_data: dict):
    rec = setup_test_data["record_a"]
    user_a = setup_test_data["student_user_a"]
    admin_token = setup_test_data["admin_token"]

    # 1. No active device token
    db_session.query(DeviceToken).filter(DeviceToken.user_id == user_a.id).delete()
    db_session.commit()

    rec.status = AttendanceStatus.ABSENT
    db_session.commit()
    clean_student_notifications(db_session, user_a.id)

    res = client.put(
        f"/api/v1/admin/attendance/{rec.id}",
        json={"status": "PRESENT"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 200

    log = db_session.query(NotificationLog).filter(NotificationLog.user_id == user_a.id).first()
    assert log is not None
    assert log.status == NotificationDeliveryStatus.STORED.value
    assert "No active device" in (log.error_message or "")

    # 2. Expired / Unregistered token
    expired_token = "expired_token_unregistered_12345678"
    dev = DeviceToken(
        user_id=user_a.id,
        token=expired_token,
        platform="android",
        is_active=True,
    )
    db_session.add(dev)
    db_session.commit()

    clean_student_notifications(db_session, user_a.id)
    rec.status = AttendanceStatus.PRESENT
    db_session.commit()

    with patch("firebase_admin.messaging.send", side_effect=Exception("registration-token-not-registered")):
        with patch("app.services.fcm_service.get_firebase_app", return_value=MagicMock()):
            res2 = client.put(
                f"/api/v1/admin/attendance/{rec.id}",
                json={"status": "OD", "od_reason": "Sports"},
                headers={"Authorization": f"Bearer {admin_token}"},
            )
            assert res2.status_code == 200

    # Expired token was automatically deactivated
    db_session.refresh(dev)
    assert dev.is_active is False


# =============================================================================
# 15. Accurate Unread Badge & Mark-Read Lifecycle
# =============================================================================
def test_unread_badge_and_mark_read_lifecycle(db_session: Session, setup_test_data: dict):
    rec = setup_test_data["record_a"]
    user_a = setup_test_data["student_user_a"]
    admin_token = setup_test_data["admin_token"]
    student_token = setup_test_data["student_token_a"]

    clean_student_notifications(db_session, user_a.id)

    # Initially 0 unread
    res_badge0 = client.get(
        "/api/v1/notifications/unread-count",
        headers={"Authorization": f"Bearer {student_token}"},
    )
    assert res_badge0.status_code == 200
    assert res_badge0.json()["unread_count"] == 0

    # Admin updates attendance: OD -> PRESENT
    rec.status = AttendanceStatus.OD
    db_session.commit()

    res_up = client.put(
        f"/api/v1/admin/attendance/{rec.id}",
        json={"status": "PRESENT"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res_up.status_code == 200

    # Unread badge should now be exactly 1
    res_badge1 = client.get(
        "/api/v1/notifications/unread-count",
        headers={"Authorization": f"Bearer {student_token}"},
    )
    assert res_badge1.status_code == 200
    assert res_badge1.json()["unread_count"] == 1

    # Fetch history
    res_hist = client.get(
        "/api/v1/notifications/history",
        headers={"Authorization": f"Bearer {student_token}"},
    )
    assert res_hist.status_code == 200
    items = res_hist.json()
    assert len(items) == 1
    log_id = items[0]["id"]
    assert items[0]["is_read"] is False

    # Mark as read
    res_read = client.post(
        f"/api/v1/notifications/{log_id}/read",
        headers={"Authorization": f"Bearer {student_token}"},
    )
    assert res_read.status_code == 200
    assert res_read.json()["success"] is True

    # Unread badge returns to 0
    res_badge2 = client.get(
        "/api/v1/notifications/unread-count",
        headers={"Authorization": f"Bearer {student_token}"},
    )
    assert res_badge2.status_code == 200
    assert res_badge2.json()["unread_count"] == 0
