import json
import uuid
from datetime import datetime
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.core.database import SessionLocal, init_db, engine
from app.core.security import create_access_token
from app.main import app
from app.models.academic import ClassSection, FacultyAssignment, Period, Subject, TimetableEntry
from app.models.hod import FacultySubstitution, SubstitutionStatus
from app.models.holiday import Holiday, HolidayScope, HolidayStatus, HolidayType
from app.models.notification import (
    DeviceToken,
    NotificationDeliveryStatus,
    NotificationLog,
)
from app.models.student import Student
from app.models.user import Faculty, User, UserRole
from app.services.fcm_service import FCMService, reset_firebase_app
from app.services.notification_service import NotificationService, TIMEZONE_KOLKATA

client = TestClient(app)


@pytest.fixture(scope="module")
def db():
    init_db(engine)
    session = SessionLocal()
    yield session
    session.close()


def test_admin_broadcast_supports_principal_hod_and_admin_audiences(db):
    """Verify Super Admin can target PRINCIPAL, HOD, and ADMIN audiences via /admin/notifications/send."""
    admin = db.query(User).filter(User.role == UserRole.ADMIN, User.is_active == True).first()
    principal = db.query(User).filter(User.role == UserRole.PRINCIPAL, User.is_active == True).first()
    hod = db.query(User).filter(User.role == UserRole.HOD, User.is_active == True).first()
    assert admin is not None and principal is not None and hod is not None

    headers = {"Authorization": f"Bearer {create_access_token(str(admin.id), admin.role.value)}"}
    tag = uuid.uuid4().hex[:6]

    for aud in ("PRINCIPAL", "HOD", "ADMIN"):
        resp = client.post(
            "/api/v1/admin/notifications/send",
            json={
                "audience": aud,
                "target_type": "ALL",
                "title": f"Audit Audience {aud} {tag}",
                "body": f"Hello {{{{name}}}}, targeted to {aud}.",
                "channel": "GO_ON_ADMIN",
                "priority": "HIGH",
            },
            headers=headers,
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["recipients_count"] >= 1
        assert data["status"] != "RECORDED"

    # Cleanup created audit logs
    db.query(NotificationLog).filter(NotificationLog.title.like(f"Audit Audience %{tag}")).delete(synchronize_session=False)
    db.commit()


def test_not_configured_aggregate_never_masked_as_recorded(db):
    """Verify /admin/notifications/send returns NOT_CONFIGURED (never RECORDED) when Firebase is missing."""
    admin = db.query(User).filter(User.role == UserRole.ADMIN, User.is_active == True).first()
    assert admin is not None
    u_suffix = uuid.uuid4().hex[:8]
    target_user = User(
        username=f"nc_prin_{u_suffix}",
        email=f"nc_prin_{u_suffix}@test.edu",
        hashed_password="pw",
        role=UserRole.PRINCIPAL,
        is_active=True,
    )
    db.add(target_user)
    db.commit()
    db.refresh(target_user)

    db.add(DeviceToken(user_id=target_user.id, token=f"nc_tok_{u_suffix}", platform="android", is_active=True))
    db.commit()

    headers = {"Authorization": f"Bearer {create_access_token(str(admin.id), admin.role.value)}"}
    try:
        reset_firebase_app()
        with patch("app.services.fcm_service.get_firebase_app", return_value=None):
            resp = client.post(
                "/api/v1/admin/notifications/send",
                json={
                    "audience": "PRINCIPAL",
                    "target_type": "USER",
                    "target_id": target_user.username,
                    "title": f"Unconfigured Check {u_suffix}",
                    "body": "Must report NOT_CONFIGURED cleanly.",
                    "channel": "GO_ON_ADMIN",
                },
                headers=headers,
            )
            assert resp.status_code == 200, resp.text
            body = resp.json()
            assert body["status"] == "NOT_CONFIGURED"
            assert body["fcm_accepted"] == 0

            log = db.query(NotificationLog).filter(NotificationLog.user_id == target_user.id).first()
            assert log is not None
            assert log.status == NotificationDeliveryStatus.STORED.value
            assert "not configured on server" in (log.error_message or "").lower()
    finally:
        db.query(NotificationLog).filter(NotificationLog.user_id == target_user.id).delete()
        db.query(DeviceToken).filter(DeviceToken.user_id == target_user.id).delete()
        db.delete(target_user)
        db.commit()


def test_notify_system_user_and_principal_helper_dispatch_real_push(db):
    """Verify NotificationService.notify_system_user (used by HOD & Principal) sends push with log ID."""
    u_suffix = uuid.uuid4().hex[:8]
    user = User(
        username=f"sys_{u_suffix}",
        email=f"sys_{u_suffix}@test.edu",
        hashed_password="pw",
        role=UserRole.HOD,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    db.add(DeviceToken(user_id=user.id, token=f"sys_tok_{u_suffix}", platform="android", is_active=True))
    db.commit()

    try:
        with patch.object(FCMService, "send_push_to_token") as mock_push:
            mock_push.return_value = {"success": True, "message_id": "m-1", "simulated": False}
            log = NotificationService.notify_system_user(
                db=db,
                user_id=user.id,
                title="Ticket Escalated",
                body="Principal approved request.",
                notif_type="SYSTEM",
                channel="GO_ON_PRINCIPAL",
                route="notifications",
                flush_only=False,
            )
            assert log is not None
            assert log.channel_id == "GO_ON_ADMIN"
            assert log.status == NotificationDeliveryStatus.PROVIDER_ACCEPTED.value
            assert mock_push.called
            sent_data = mock_push.call_args.kwargs["data"]
            assert sent_data["id"] == str(log.id)
            assert sent_data["notification_id"] == str(log.id)
    finally:
        db.query(NotificationLog).filter(NotificationLog.user_id == user.id).delete()
        db.query(DeviceToken).filter(DeviceToken.user_id == user.id).delete()
        db.delete(user)
        db.commit()


def test_substitution_created_and_cancelled_dispatch_and_reminder_routing(db):
    """
    Verify:
    1. Substitution creation & cancellation dispatch FCM with truthful status & log ID.
    2. Next-class reminders skip holidays, skip absent regular faculty, and remind substitute faculty.
    """
    u_suffix = uuid.uuid4().hex[:8]
    u_abs = User(username=f"abs_{u_suffix}", email=f"abs_{u_suffix}@test.edu", hashed_password="pw", role=UserRole.FACULTY, is_active=True)
    u_sub = User(username=f"sub_{u_suffix}", email=f"sub_{u_suffix}@test.edu", hashed_password="pw", role=UserRole.FACULTY, is_active=True)
    u_stu = User(username=f"stu_{u_suffix}", email=f"stu_{u_suffix}@test.edu", hashed_password="pw", role=UserRole.STUDENT, is_active=True)
    db.add_all([u_abs, u_sub, u_stu])
    db.commit()

    f_abs = Faculty(user_id=u_abs.id, employee_id=f"EABS_{u_suffix}", full_name="Absent Prof", department="CSE")
    f_sub = Faculty(user_id=u_sub.id, employee_id=f"ESUB_{u_suffix}", full_name="Sub Prof", department="CSE")
    cls_sec = ClassSection(name=f"AuditSec_{u_suffix}", grade_level="III Year", academic_year="2026-2027")
    subj = Subject(code=f"AS{u_suffix[:6]}", name="Audit Subject")
    period = Period(period_number=9100 + int(u_suffix[:3], 16) % 800, name="Audit Period", start_time="10:00", end_time="10:50")
    db.add_all([f_abs, f_sub, cls_sec, subj, period])
    db.commit()

    stu = Student(user_id=u_stu.id, roll_number=f"RA_{u_suffix}", full_name="Audit Stu", department="CSE", class_id=cls_sec.id, is_active=True)
    assign = FacultyAssignment(faculty_id=f_abs.id, subject_id=subj.id, class_id=cls_sec.id)
    db.add_all([stu, assign])
    db.commit()

    monday_dt = datetime(2026, 11, 16, 9, 50, tzinfo=TIMEZONE_KOLKATA)  # Monday 09:50 AM (within 10m & 15m leads)
    entry = TimetableEntry(assignment_id=assign.id, day_of_week="Monday", period_id=period.id, room="A-101")
    db.add(entry)
    db.commit()

    sub = FacultySubstitution(
        department="CSE",
        absent_faculty_id=f_abs.id,
        substitute_faculty_id=f_sub.id,
        date="2026-11-16",
        period_id=period.id,
        class_id=cls_sec.id,
        subject_id=subj.id,
        timetable_entry_id=entry.id,
        status=SubstitutionStatus.CONFIRMED,
    )
    db.add(sub)
    db.add_all([
        DeviceToken(user_id=u_abs.id, token=f"tok_abs_{u_suffix}", platform="android", is_active=True),
        DeviceToken(user_id=u_sub.id, token=f"tok_sub_{u_suffix}", platform="android", is_active=True),
    ])
    db.commit()

    holiday = None
    try:
        with patch.object(FCMService, "send_push_to_token") as mock_push:
            mock_push.return_value = {"success": True, "message_id": "m-sub", "simulated": False}
            res_created = NotificationService.dispatch_substitution_created(db, sub.id)
            assert res_created["recipients_count"] == 2
            logs = db.query(NotificationLog).filter(NotificationLog.user_id.in_([u_abs.id, u_sub.id])).all()
            assert len(logs) == 2
            for l in logs:
                assert l.status == NotificationDeliveryStatus.PROVIDER_ACCEPTED.value
                assert json.loads(l.data_payload)["id"] == str(l.id)

        # Next-class lookup on Monday 09:50 IST with active substitution:
        # Absent faculty must NOT see this class; substitute faculty MUST see it!
        assert NotificationService.find_faculty_next_class(db, f_abs, monday_dt) is None
        sub_next = NotificationService.find_faculty_next_class(db, f_sub, monday_dt)
        assert sub_next is not None
        assert sub_next[1].id == period.id

        # Student sees class normally when NOT a holiday
        stu_next = NotificationService.find_student_next_class(db, stu, monday_dt)
        assert stu_next is not None and stu_next[1].id == period.id

        # Now add an active institution holiday covering 2026-11-16 -> both student & substitute faculty skipped!
        holiday = Holiday(
            title=f"Audit Holiday {u_suffix}",
            holiday_type=HolidayType.FULL_DAY,
            start_date="2026-11-16",
            end_date="2026-11-16",
            scope=HolidayScope.INSTITUTION,
            created_by_user_id=u_abs.id,
            creator_role="ADMIN",
            status=HolidayStatus.ACTIVE,
        )
        db.add(holiday)
        db.commit()

        assert NotificationService.find_student_next_class(db, stu, monday_dt) is None
        assert NotificationService.find_faculty_next_class(db, f_sub, monday_dt) is None

        with patch.object(FCMService, "send_push_to_token") as mock_push:
            mock_push.return_value = {"success": True, "message_id": "m-can", "simulated": False}
            res_cancel = NotificationService.dispatch_substitution_cancelled(db, sub.id)
            assert res_cancel["recipients_count"] == 2
            assert mock_push.call_count == 2
    finally:
        if holiday is not None:
            db.delete(holiday)
        db.query(NotificationLog).filter(NotificationLog.user_id.in_([u_abs.id, u_sub.id, u_stu.id])).delete(synchronize_session=False)
        db.query(DeviceToken).filter(DeviceToken.user_id.in_([u_abs.id, u_sub.id, u_stu.id])).delete(synchronize_session=False)
        db.delete(sub)
        db.delete(entry)
        db.delete(assign)
        db.delete(stu)
        db.delete(period)
        db.delete(subj)
        db.delete(cls_sec)
        db.delete(f_abs)
        db.delete(f_sub)
        db.delete(u_abs)
        db.delete(u_sub)
        db.delete(u_stu)
        db.commit()
