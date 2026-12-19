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
from app.models.attendance import ClassSession, AttendanceRecord, AttendanceStatus, SessionStatus, RecognitionSource
from app.models.notification import DeviceToken, NotificationLog, NotificationType, NotificationChannel, NotificationDeliveryStatus
from app.services.notification_service import NotificationService
from app.services.fcm_service import FCMService, mask_token, sanitize_payload


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.rollback()
        db.close()


def test_mask_token_utility():
    assert mask_token("") == "<empty>"
    assert mask_token(None) == "<empty>"
    short_tok = "12345678"
    assert "..." in mask_token(short_tok)
    long_tok = "do0302UhRwKdyVJH-d1cD8:APA91bEcBGdAKRktmtEeS1EKi32VdmVGnDto"
    masked = mask_token(long_tok)
    assert masked.startswith("do0302...")
    assert masked.endswith("nDto")
    assert "APA91b" not in masked


def test_sanitize_payload_structure():
    title, body, data = sanitize_payload(
        title="Go-On • Attendance: Present",
        body="You were marked Present for Data Structures (Period 1) on 2026-10-22.",
        data={"route": "student_attendance", "status": "PRESENT", "session_id": 101}
    )
    assert title == "Go-On • Attendance: Present"
    assert "Data Structures" in body
    assert data["route"] == "student_attendance"
    assert data["status"] == "PRESENT"
    assert data["session_id"] == "101"
    assert "correlation_id" in data
    assert "fcm_dispatched_at_utc" in data


def test_faculty_attendance_marking_notification_flow(db_session):
    """
    Validates that when attendance is marked, the backend identifies the correct student,
    constructs a valid visible notification + data payload, targets only the student's active token,
    and logs idempotently.
    """
    u_suffix = uuid.uuid4().hex[:8]
    test_user = User(
        username=f"test_stu_{u_suffix}",
        email=f"push_test_{u_suffix}@example.com",
        hashed_password="hashed_pw_dummy",
        role=UserRole.STUDENT,
        is_active=True,
    )
    db_session.add(test_user)
    db_session.commit()
    db_session.refresh(test_user)

    test_student = Student(
        user_id=test_user.id,
        roll_number=f"ROLL_{u_suffix}",
        full_name="Push Test Student",
        email=test_user.email,
        class_id=4,
        is_active=True,
    )
    db_session.add(test_student)

    dev_token = DeviceToken(
        user_id=test_user.id,
        token=f"test_push_token_{u_suffix}",
        platform="android",
        device_name="Test Galaxy S24",
        is_active=True,
    )
    db_session.add(dev_token)
    db_session.commit()
    db_session.refresh(test_student)

    # Setup active session using an entry authorized for faculty_id=4
    entry = (
        db_session.query(TimetableEntry)
        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
        .filter(FacultyAssignment.faculty_id == 4, FacultyAssignment.class_id == 4)
        .first()
    )
    session = ClassSession(
        timetable_entry_id=entry.id if entry else None,
        faculty_id=4,
        date="2026-10-22",
        status=SessionStatus.ACTIVE,
        start_timestamp=datetime.now(timezone.utc),
    )
    db_session.add(session)
    db_session.commit()
    db_session.refresh(session)

    # 1. Mark PRESENT and dispatch
    records = [{
        "student_id": test_student.id,
        "status": "PRESENT",
        "od_reason": None,
    }]

    with patch.object(FCMService, "send_push_to_token") as mock_push:
        mock_push.return_value = {
            "success": True,
            "message_id": "projects/go-on-f0b90/messages/test-msg-001",
            "latency_ms": 42.5,
            "correlation_id": "cid-test-123",
            "simulated": False,
        }

        res = NotificationService.send_attendance_marking_notifications(
            db=db_session,
            session_id=session.id,
            records_data=records,
        )

        assert res["sent"] == 1
        assert mock_push.called
        call_kwargs = mock_push.call_args.kwargs
        assert call_kwargs["token"] == dev_token.token
        assert "Attendance: Present" in call_kwargs["title"]
        assert call_kwargs["channel_id"] == NotificationChannel.GO_ON_ATTENDANCE.value
        assert call_kwargs["high_importance"] is False
        assert call_kwargs["data"]["route"] == "student_attendance"
        assert call_kwargs["data"]["status"] == "PRESENT"

    # 2. Verify NotificationLog created in DB
    log = db_session.query(NotificationLog).filter(
        NotificationLog.user_id == test_user.id,
        NotificationLog.notification_type == NotificationType.ATTENDANCE.value,
        NotificationLog.reference_date == "2026-10-22",
    ).first()
    assert log is not None
    assert "Present" in log.title
    assert log.status == NotificationDeliveryStatus.PROVIDER_ACCEPTED.value
    assert log.is_read is False

    # 3. Mark ABSENT (high importance) and verify idempotent update
    records_absent = [{
        "student_id": test_student.id,
        "status": "ABSENT",
        "od_reason": None,
    }]

    with patch.object(FCMService, "send_push_to_token") as mock_push:
        mock_push.return_value = {
            "success": True,
            "message_id": "projects/go-on-f0b90/messages/test-msg-002",
            "latency_ms": 38.1,
            "correlation_id": "cid-test-456",
            "simulated": False,
        }

        res = NotificationService.send_attendance_marking_notifications(
            db=db_session,
            session_id=session.id,
            records_data=records_absent,
        )

        assert res["sent"] == 1
        assert mock_push.call_args.kwargs["high_importance"] is True
        assert "Attendance: Absent" in mock_push.call_args.kwargs["title"]

    # Check that NotificationLog was updated rather than duplicated
    logs = db_session.query(NotificationLog).filter(
        NotificationLog.user_id == test_user.id,
        NotificationLog.notification_type == NotificationType.ATTENDANCE.value,
        NotificationLog.reference_date == "2026-10-22",
    ).all()
    assert len(logs) == 1
    assert "Absent" in logs[0].title


def test_attendance_saved_even_when_push_fails(db_session):
    """
    Confirms requirement: Attendance persistence does not fail merely because
    notification delivery fails or credentials are unconfigured.
    """
    u_suffix = uuid.uuid4().hex[:8]
    test_user = User(
        username=f"test_fail_{u_suffix}",
        email=f"push_fail_{u_suffix}@example.com",
        hashed_password="hashed_pw_dummy",
        role=UserRole.STUDENT,
        is_active=True,
    )
    db_session.add(test_user)
    db_session.commit()
    db_session.refresh(test_user)

    test_student = Student(
        user_id=test_user.id,
        roll_number=f"ROLL_FAIL_{u_suffix}",
        full_name="Fail Test Student",
        email=test_user.email,
        class_id=4,
        is_active=True,
    )
    db_session.add(test_student)

    dev_token = DeviceToken(
        user_id=test_user.id,
        token=f"test_fail_tok_{u_suffix}",
        platform="android",
        device_name="Test Galaxy S24",
        is_active=True,
    )
    db_session.add(dev_token)
    db_session.commit()
    db_session.refresh(test_student)

    session = ClassSession(
        timetable_entry_id=None,
        faculty_id=4,
        date="2026-10-22",
        status=SessionStatus.ACTIVE,
        start_timestamp=datetime.now(timezone.utc),
    )
    db_session.add(session)
    db_session.commit()
    db_session.refresh(session)

    # Simulate FCM network failure
    with patch.object(FCMService, "send_push_to_token") as mock_push:
        mock_push.return_value = {
            "success": False,
            "error": "Simulated network timeout",
            "latency_ms": 0.0,
            "correlation_id": "cid-err-1",
            "simulated": False,
        }

        res = NotificationService.send_attendance_marking_notifications(
            db=db_session,
            session_id=session.id,
            records_data=[{"student_id": test_student.id, "status": "PRESENT"}],
        )

        assert res["sent"] == 1

    # Log is recorded with FAILED status, but system did not raise exception
    log = db_session.query(NotificationLog).filter(
        NotificationLog.user_id == test_user.id,
        NotificationLog.notification_type == NotificationType.ATTENDANCE.value,
    ).first()
    assert log is not None
    assert log.status == NotificationDeliveryStatus.FAILED.value


def test_api_faculty_mark_attendance_triggers_push(db_session):
    """
    Tests end-to-end API call: POST /api/v1/faculty/sessions/{session_id}/attendance
    ensures attendance record is saved AND notification is triggered.
    """
    client = TestClient(app)
    fac_user = db_session.query(User).filter(User.username == "fac02").first()
    assert fac_user is not None

    from app.core.security import create_access_token
    token = create_access_token(subject=str(fac_user.id), role=fac_user.role.value)
    fac_user.session_token = token
    db_session.commit()
    headers = {"Authorization": f"Bearer {token}"}

    # Find or create an active authorized session owned by fac02 for class 4
    entry = (
        db_session.query(TimetableEntry)
        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
        .filter(
            FacultyAssignment.faculty_id == fac_user.faculty_profile.id,
            FacultyAssignment.class_id == 4,
        )
        .first()
    )
    assert entry is not None, "Expected an active timetable entry for fac02 in class 4"
    session = ClassSession(
        timetable_entry_id=entry.id,
        faculty_id=fac_user.faculty_profile.id,
        date="2026-10-22",
        status=SessionStatus.ACTIVE,
        start_timestamp=datetime.now(timezone.utc),
    )
    db_session.add(session)
    db_session.commit()
    db_session.refresh(session)

    # Ensure student 2 has an active device token so FCM dispatch is invoked
    stu2 = db_session.query(Student).filter(Student.id == 2).first()
    assert stu2 is not None and stu2.user_id is not None
    existing_tok = db_session.query(DeviceToken).filter(
        DeviceToken.user_id == stu2.user_id,
        DeviceToken.is_active == True,
    ).first()
    if not existing_tok:
        db_session.add(DeviceToken(
            user_id=stu2.user_id,
            token=f"test_stu2_push_token_{uuid.uuid4().hex[:8]}",
            platform="android",
            device_name="Test Student2 Device",
            is_active=True,
        ))
        db_session.commit()

    # Student 2 is in class 4
    with patch.object(FCMService, "send_push_to_token") as mock_push:
        mock_push.return_value = {
            "success": True,
            "message_id": "projects/go-on-f0b90/messages/api-test-001",
            "latency_ms": 25.0,
            "correlation_id": "cid-api-123",
            "simulated": False,
        }

        resp = client.post(
            f"/api/v1/faculty/sessions/{session.id}/attendance",
            json={"student_id": 2, "status": "PRESENT"},
            headers=headers
        )

        assert resp.status_code == 200
        data = resp.json()
        assert data["message"] == "Attendance marked successfully"
        assert data["status"] == "PRESENT"
        assert data["student_id"] == 2

        # Verify mock_push was invoked targeting student 2's device
        assert mock_push.called
        call_kwargs = mock_push.call_args.kwargs
        assert call_kwargs["channel_id"] == "GO_ON_ATTENDANCE"
        assert call_kwargs["data"]["status"] == "PRESENT"
        assert call_kwargs["data"]["route"] == "student_attendance"
