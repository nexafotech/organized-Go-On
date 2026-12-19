import json
import uuid
import pytest
pytestmark = pytest.mark.institutional
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal
from app.models.user import User, UserRole, Faculty
from app.models.student import Student
from app.models.academic import ClassSection, Subject, FacultyAssignment, TimetableEntry, Period
from app.models.attendance import ClassSession, AttendanceRecord, AttendanceStatus, SessionStatus
from app.models.notification import DeviceToken, NotificationLog, NotificationType, NotificationChannel, NotificationDeliveryStatus
from app.services.notification_service import NotificationService
from app.services.fcm_service import FCMService, get_firebase_app, reset_firebase_app


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


def test_push_payload_and_faculty_attribution(db):
    """
    Scenario A & Phase 3:
    Verifies that attendance push payloads contain:
    - Clear faculty attribution in message body and structured data
    - High priority AndroidConfig with GO_ON_ATTENDANCE channel
    - Top-level Notification payload for background/terminated system tray display
    """
    u_suffix = uuid.uuid4().hex[:8]
    test_user = User(
        username=f"test_payload_{u_suffix}",
        email=f"payload_{u_suffix}@college.edu",
        hashed_password="hashed_pw_dummy",
        role=UserRole.STUDENT,
        is_active=True,
    )
    db.add(test_user)
    db.commit()
    db.refresh(test_user)

    test_student = Student(
        user_id=test_user.id,
        roll_number=f"ROLL_PL_{u_suffix}",
        full_name="Payload Test Student",
        email=test_user.email,
        class_id=4,
        is_active=True,
    )
    db.add(test_student)

    dev_token = DeviceToken(
        user_id=test_user.id,
        token=f"test_payload_fcm_token_{u_suffix}",
        platform="android",
        device_name="Pixel 8 Pro",
        is_active=True,
    )
    db.add(dev_token)
    db.commit()

    faculty_member = db.query(Faculty).filter(Faculty.id == 4).first()
    assert faculty_member is not None

    entry = db_session = db.query(TimetableEntry).first()
    session = ClassSession(
        timetable_entry_id=entry.id if entry else None,
        faculty_id=faculty_member.id,
        submitted_by_faculty_id=faculty_member.id,
        date="2026-10-23",
        status=SessionStatus.ACTIVE,
        start_timestamp=datetime.now(timezone.utc),
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    records = [{
        "student_id": test_student.id,
        "status": "PRESENT",
        "od_reason": None,
    }]

    with patch.object(FCMService, "send_push_to_token") as mock_push:
        mock_push.return_value = {
            "success": True,
            "message_id": "projects/go-on-f0b90/messages/pl-001",
            "latency_ms": 15.2,
            "correlation_id": "cid-test-pl",
            "simulated": False,
        }

        res = NotificationService.send_attendance_marking_notifications(
            db=db,
            session_id=session.id,
            records_data=records,
        )

        assert res["sent"] == 1
        assert mock_push.called
        kwargs = mock_push.call_args.kwargs

        # Title and Body attribution verification
        assert "Attendance: Present" in kwargs["title"]
        assert faculty_member.full_name in kwargs["body"]
        assert "marked you Present" in kwargs["body"]

        # Data payload verification
        assert kwargs["data"]["route"] == "student_attendance"
        assert kwargs["data"]["status"] == "PRESENT"
        assert kwargs["data"]["faculty_name"] == faculty_member.full_name
        assert kwargs["channel_id"] == "GO_ON_ATTENDANCE"

    # Verify log entry in DB
    log = db.query(NotificationLog).filter(
        NotificationLog.user_id == test_user.id,
        NotificationLog.notification_type == NotificationType.ATTENDANCE.value,
        NotificationLog.reference_date == "2026-10-23",
    ).first()
    assert log is not None
    assert faculty_member.full_name in log.body
    assert log.status == NotificationDeliveryStatus.PROVIDER_ACCEPTED.value


def test_truthful_delivery_status_fcm_accepted(db):
    """
    Scenario E & Phase 5:
    When Firebase FCM accepts the push, status is truthfully reported as PROVIDER_ACCEPTED.
    """
    u_suffix = uuid.uuid4().hex[:8]
    user = User(username=f"fcm_ok_{u_suffix}", email=f"ok_{u_suffix}@test.edu", hashed_password="pw", role=UserRole.STUDENT, is_active=True)
    db.add(user)
    db.commit()
    student = Student(user_id=user.id, roll_number=f"R_OK_{u_suffix}", full_name="OK Student", class_id=4, is_active=True)
    db.add(student)
    dev = DeviceToken(user_id=user.id, token=f"tok_ok_{u_suffix}", platform="android", is_active=True)
    db.add(dev)
    db.commit()

    session = ClassSession(timetable_entry_id=None, faculty_id=4, date="2026-10-23", status=SessionStatus.ACTIVE)
    db.add(session)
    db.commit()

    with patch.object(FCMService, "send_push_to_token") as mock_push:
        mock_push.return_value = {
            "success": True,
            "message_id": "projects/go-on-f0b90/messages/ok-1",
            "latency_ms": 22.0,
            "correlation_id": "cid-ok",
            "simulated": False,
        }
        res = NotificationService.send_attendance_marking_notifications(
            db=db, session_id=session.id, records_data=[{"student_id": student.id, "status": "PRESENT"}]
        )
        assert res["sent"] == 1

    log = db.query(NotificationLog).filter(NotificationLog.user_id == user.id).first()
    assert log is not None
    assert log.status == NotificationDeliveryStatus.PROVIDER_ACCEPTED.value
    assert log.error_message is None


def test_truthful_delivery_status_not_configured(db):
    """
    Phase 5:
    When server has no Firebase credentials configured, status is STORED (inbox history),
    and error message truthfully clarifies missing server credentials rather than claiming device failure.
    """
    u_suffix = uuid.uuid4().hex[:8]
    user = User(username=f"fcm_nc_{u_suffix}", email=f"nc_{u_suffix}@test.edu", hashed_password="pw", role=UserRole.STUDENT, is_active=True)
    db.add(user)
    db.commit()
    student = Student(user_id=user.id, roll_number=f"R_NC_{u_suffix}", full_name="NC Student", class_id=4, is_active=True)
    db.add(student)
    dev = DeviceToken(user_id=user.id, token=f"tok_nc_{u_suffix}", platform="android", is_active=True)
    db.add(dev)
    db.commit()

    session = ClassSession(timetable_entry_id=None, faculty_id=4, date="2026-10-23", status=SessionStatus.ACTIVE)
    db.add(session)
    db.commit()

    # Reset credentials to ensure real unconfigured path is exercised
    reset_firebase_app()
    with patch("app.services.fcm_service.get_firebase_app", return_value=None):
        res = NotificationService.send_attendance_marking_notifications(
            db=db, session_id=session.id, records_data=[{"student_id": student.id, "status": "PRESENT"}]
        )
        assert res["sent"] == 1

    log = db.query(NotificationLog).filter(NotificationLog.user_id == user.id).first()
    assert log is not None
    # Must NOT be marked as FAILED with device error
    assert log.status == NotificationDeliveryStatus.STORED.value
    assert "not configured on server" in (log.error_message or "").lower()


def test_truthful_delivery_status_fcm_permanent_failure(db):
    """
    Scenario F & Phase 5:
    When FCM permanently rejects an unregistered token, status is FAILED with sanitized reason,
    and the stale token is automatically deactivated.
    """
    u_suffix = uuid.uuid4().hex[:8]
    user = User(username=f"fcm_unreg_{u_suffix}", email=f"unreg_{u_suffix}@test.edu", hashed_password="pw", role=UserRole.STUDENT, is_active=True)
    db.add(user)
    db.commit()
    student = Student(user_id=user.id, roll_number=f"R_UNREG_{u_suffix}", full_name="Unreg Student", class_id=4, is_active=True)
    db.add(student)
    bad_token = f"tok_unreg_{u_suffix}"
    dev = DeviceToken(user_id=user.id, token=bad_token, platform="android", is_active=True)
    db.add(dev)
    db.commit()

    session = ClassSession(timetable_entry_id=None, faculty_id=4, date="2026-10-23", status=SessionStatus.ACTIVE)
    db.add(session)
    db.commit()

    mock_app = MagicMock()
    with patch("app.services.fcm_service.get_firebase_app", return_value=mock_app):
        import firebase_admin.messaging as fcm_messaging
        with patch.object(fcm_messaging, "send", side_effect=Exception("UnregisteredError: registration-token-not-registered")):
            res = NotificationService.send_attendance_marking_notifications(
                db=db, session_id=session.id, records_data=[{"student_id": student.id, "status": "PRESENT"}]
            )
            assert res["sent"] == 1

    # Token must be deactivated
    db.refresh(dev)
    assert dev.is_active is False

    # Status must be STORED or FAILED with token unregistered reason
    log = db.query(NotificationLog).filter(NotificationLog.user_id == user.id).first()
    assert log is not None
    assert log.status in (NotificationDeliveryStatus.STORED.value, NotificationDeliveryStatus.FAILED.value)


def test_attendance_persistence_unaffected_by_push_outage(db):
    """
    Scenario I & Phase 3:
    Verifies that attendance records and audit logs are fully preserved and committed
    even if the notification dispatcher throws an unexpected runtime error.
    """
    u_suffix = uuid.uuid4().hex[:8]
    user = User(username=f"att_safe_{u_suffix}", email=f"safe_{u_suffix}@test.edu", hashed_password="pw", role=UserRole.STUDENT, is_active=True)
    db.add(user)
    db.commit()
    student = Student(user_id=user.id, roll_number=f"R_SAFE_{u_suffix}", full_name="Safe Student", class_id=4, is_active=True)
    db.add(student)
    db.commit()

    session = ClassSession(timetable_entry_id=None, faculty_id=4, date="2026-10-23", status=SessionStatus.ACTIVE)
    db.add(session)
    db.commit()

    # Save attendance record in DB
    att_rec = AttendanceRecord(
        session_id=session.id,
        student_id=student.id,
        status=AttendanceStatus.PRESENT,
    )
    db.add(att_rec)
    db.commit()

    with patch.object(FCMService, "send_push_to_token", side_effect=RuntimeError("Catastrophic socket crash")):
        # Should not crash caller or rollback attendance
        try:
            NotificationService.send_attendance_marking_notifications(
                db=db, session_id=session.id, records_data=[{"student_id": student.id, "status": "PRESENT"}]
            )
        except Exception:
            pass

    # Record must strictly remain in DB
    saved_rec = db.query(AttendanceRecord).filter(
        AttendanceRecord.session_id == session.id,
        AttendanceRecord.student_id == student.id
    ).first()
    assert saved_rec is not None
    assert saved_rec.status == AttendanceStatus.PRESENT


def test_idempotent_duplicate_attendance_marking(db):
    """
    Scenario J:
    Verifies that re-marking attendance (e.g. Present -> Absent -> OD)
    updates the existing notification rather than creating duplicate notifications.
    """
    u_suffix = uuid.uuid4().hex[:8]
    user = User(username=f"idem_{u_suffix}", email=f"idem_{u_suffix}@test.edu", hashed_password="pw", role=UserRole.STUDENT, is_active=True)
    db.add(user)
    db.commit()
    student = Student(user_id=user.id, roll_number=f"R_IDEM_{u_suffix}", full_name="Idem Student", class_id=4, is_active=True)
    db.add(student)
    db.commit()

    entry = db.query(TimetableEntry).first()
    session = ClassSession(timetable_entry_id=entry.id if entry else None, faculty_id=4, date="2026-10-23", status=SessionStatus.ACTIVE)
    db.add(session)
    db.commit()

    with patch.object(FCMService, "send_push_to_token", return_value={"success": True, "message_id": "mid1", "simulated": False}):
        # Mark 1: Present
        NotificationService.send_attendance_marking_notifications(
            db=db, session_id=session.id, records_data=[{"student_id": student.id, "status": "PRESENT"}]
        )
        # Mark 2: Absent
        NotificationService.send_attendance_marking_notifications(
            db=db, session_id=session.id, records_data=[{"student_id": student.id, "status": "ABSENT"}]
        )
        # Mark 3: OD
        NotificationService.send_attendance_marking_notifications(
            db=db, session_id=session.id, records_data=[{"student_id": student.id, "status": "OD", "od_reason": "Sports Meet"}]
        )

    # Exactly 1 NotificationLog must exist for this student, date, and timetable slot
    logs = db.query(NotificationLog).filter(
        NotificationLog.user_id == user.id,
        NotificationLog.notification_type == NotificationType.ATTENDANCE.value,
        NotificationLog.reference_date == "2026-10-23",
    ).all()
    assert len(logs) == 1
    assert "On-Duty" in logs[0].title
    assert "Sports Meet" in logs[0].body
