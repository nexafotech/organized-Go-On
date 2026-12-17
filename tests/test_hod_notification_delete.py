import uuid
import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.user import User, UserRole
from app.models.notification import (
    NotificationLog,
    NotificationType,
    NotificationChannel,
    NotificationDeliveryStatus,
)


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def hod_test_users(db: Session):
    """Creates isolated test users across HOD, Student, Faculty, Principal, and Admin roles."""
    uid = uuid.uuid4().hex[:8]
    hod1 = User(
        username=f"hod1_notif_{uid}",
        hashed_password="test_hashed_password",
        role=UserRole.HOD,
        is_active=True,
    )
    hod2 = User(
        username=f"hod2_notif_{uid}",
        hashed_password="test_hashed_password",
        role=UserRole.HOD,
        is_active=True,
    )
    student = User(
        username=f"stu_notif_{uid}",
        hashed_password="test_hashed_password",
        role=UserRole.STUDENT,
        is_active=True,
    )
    faculty = User(
        username=f"fac_notif_{uid}",
        hashed_password="test_hashed_password",
        role=UserRole.FACULTY,
        is_active=True,
    )
    principal = User(
        username=f"prin_notif_{uid}",
        hashed_password="test_hashed_password",
        role=UserRole.PRINCIPAL,
        is_active=True,
    )
    db.add_all([hod1, hod2, student, faculty, principal])
    db.commit()
    for u in [hod1, hod2, student, faculty, principal]:
        db.refresh(u)

    def _headers(u: User):
        token = create_access_token(subject=str(u.id), role=u.role.value)
        return {"Authorization": f"Bearer {token}"}

    yield {
        "hod1": hod1,
        "hod2": hod2,
        "student": student,
        "faculty": faculty,
        "principal": principal,
        "h_hod1": _headers(hod1),
        "h_hod2": _headers(hod2),
        "h_student": _headers(student),
        "h_faculty": _headers(faculty),
        "h_principal": _headers(principal),
    }

    # Cleanup test rows
    user_ids = [hod1.id, hod2.id, student.id, faculty.id, principal.id]
    db.query(NotificationLog).filter(NotificationLog.user_id.in_(user_ids)).delete(synchronize_session=False)
    db.query(User).filter(User.id.in_(user_ids)).delete(synchronize_session=False)
    db.commit()


def _create_notif(
    db: Session,
    user_id: int,
    title: str,
    is_read: bool = False,
    is_pinned: bool = False,
) -> NotificationLog:
    log = NotificationLog(
        user_id=user_id,
        title=title,
        body=f"Body for {title}",
        notification_type=NotificationType.ADMIN,
        channel_id=NotificationChannel.GO_ON_ADMIN,
        is_read=is_read,
        is_pinned=is_pinned,
        is_deleted=False,
        created_at=datetime.now(timezone.utc),
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


class TestHodNotificationDelete:
    def test_hod_can_delete_own_read_and_unread_notifications(self, client, db, hod_test_users):
        hod1 = hod_test_users["hod1"]
        headers = hod_test_users["h_hod1"]

        unread_n = _create_notif(db, hod1.id, "HOD Unread Alert", is_read=False)
        read_n = _create_notif(db, hod1.id, "HOD Read Alert", is_read=True)

        # Verify initial inbox & unread count
        res_before = client.get("/api/v1/hod/notifications", headers=headers)
        assert res_before.status_code == 200
        data_before = res_before.json()
        assert data_before["unread_count"] == 1
        assert {item["id"] for item in data_before["items"]} == {unread_n.id, read_n.id}

        # Delete unread notification via DELETE
        del_unread = client.delete(f"/api/v1/hod/notifications/{unread_n.id}", headers=headers)
        assert del_unread.status_code == 200
        assert del_unread.json()["success"] is True

        # Verify unread_count drops to 0 and unread_n is excluded
        res_mid = client.get("/api/v1/hod/notifications", headers=headers)
        assert res_mid.status_code == 200
        assert res_mid.json()["unread_count"] == 0
        assert [item["id"] for item in res_mid.json()["items"]] == [read_n.id]

        # Delete read notification via POST .../delete
        del_read = client.post(f"/api/v1/hod/notifications/{read_n.id}/delete", headers=headers)
        assert del_read.status_code == 200
        assert del_read.json()["success"] is True

        # Verify inbox is now empty and stays empty on refresh
        res_after = client.get("/api/v1/hod/notifications", headers=headers)
        assert res_after.status_code == 200
        assert res_after.json()["unread_count"] == 0
        assert res_after.json()["items"] == []

        # Confirm soft-delete in DB (not hard-deleted, is_deleted=True)
        db.expire_all()
        db_unread = db.query(NotificationLog).filter(NotificationLog.id == unread_n.id).first()
        db_read = db.query(NotificationLog).filter(NotificationLog.id == read_n.id).first()
        assert db_unread is not None and db_unread.is_deleted is True
        assert db_read is not None and db_read.is_deleted is True

    def test_hod_cannot_delete_other_users_or_nonexistent_notifications(self, client, db, hod_test_users):
        hod2 = hod_test_users["hod2"]
        student = hod_test_users["student"]
        faculty = hod_test_users["faculty"]
        principal = hod_test_users["principal"]
        h_hod1 = hod_test_users["h_hod1"]

        n_hod2 = _create_notif(db, hod2.id, "Other HOD Private")
        n_stu = _create_notif(db, student.id, "Student Private")
        n_fac = _create_notif(db, faculty.id, "Faculty Private")
        n_prin = _create_notif(db, principal.id, "Principal Private")

        for target_id in [n_hod2.id, n_stu.id, n_fac.id, n_prin.id, 99999999]:
            res = client.delete(f"/api/v1/hod/notifications/{target_id}", headers=h_hod1)
            assert res.status_code == 404

        # Verify none of those notifications were deleted
        db.expire_all()
        for target_id in [n_hod2.id, n_stu.id, n_fac.id, n_prin.id]:
            row = db.query(NotificationLog).filter(NotificationLog.id == target_id).first()
            assert row.is_deleted is False

    def test_non_hod_roles_rejected_from_hod_delete_endpoint(self, client, db, hod_test_users):
        hod1 = hod_test_users["hod1"]
        n_hod1 = _create_notif(db, hod1.id, "HOD Only")

        for role_headers in [hod_test_users["h_student"], hod_test_users["h_faculty"]]:
            res = client.delete(f"/api/v1/hod/notifications/{n_hod1.id}", headers=role_headers)
            assert res.status_code in (401, 403)

    def test_campus_wide_announcement_deletion_is_recipient_scoped(self, client, db, hod_test_users):
        hod1 = hod_test_users["hod1"]
        student = hod_test_users["student"]
        faculty = hod_test_users["faculty"]

        # Simulate campus-wide announcement creating recipient-specific logs
        n_hod = _create_notif(db, hod1.id, "Campus Wide Announcement")
        n_stu = _create_notif(db, student.id, "Campus Wide Announcement")
        n_fac = _create_notif(db, faculty.id, "Campus Wide Announcement")

        res = client.delete(f"/api/v1/hod/notifications/{n_hod.id}", headers=hod_test_users["h_hod1"])
        assert res.status_code == 200

        # Student and Faculty still see their copies
        stu_inbox = client.get("/api/v1/notifications/history", headers=hod_test_users["h_student"])
        fac_inbox = client.get("/api/v1/notifications/history", headers=hod_test_users["h_faculty"])
        assert stu_inbox.status_code == 200
        assert fac_inbox.status_code == 200
        assert any(item["id"] == n_stu.id for item in stu_inbox.json())
        assert any(item["id"] == n_fac.id for item in fac_inbox.json())

        # Student and Faculty can still delete their own copies via /api/v1/notifications/{id}
        assert client.delete(f"/api/v1/notifications/{n_stu.id}", headers=hod_test_users["h_student"]).status_code == 200
        assert client.delete(f"/api/v1/notifications/{n_fac.id}", headers=hod_test_users["h_faculty"]).status_code == 200

    def test_pinned_hod_notification_cannot_be_deleted(self, client, db, hod_test_users):
        hod1 = hod_test_users["hod1"]
        pinned_n = _create_notif(db, hod1.id, "Pinned HOD Notice", is_pinned=True)

        res = client.delete(f"/api/v1/hod/notifications/{pinned_n.id}", headers=hod_test_users["h_hod1"])
        assert res.status_code == 400
        assert "Pinned" in res.json()["detail"]

        db.expire_all()
        row = db.query(NotificationLog).filter(NotificationLog.id == pinned_n.id).first()
        assert row.is_deleted is False
