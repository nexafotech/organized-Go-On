import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.main import app
from app.models.notification import (
    NotificationChannel,
    NotificationDeliveryStatus,
    NotificationLog,
    NotificationType,
)
from app.models.user import User, UserRole
from app.services.notification_service import NotificationService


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


def _create_user(db: Session, prefix: str, role: UserRole) -> User:
    uid = uuid.uuid4().hex[:8]
    u = User(
        username=f"{prefix}_{uid}",
        email=f"{prefix}_{uid}@synthetic.local",
        hashed_password="test_hashed_password",
        role=role,
        is_active=True,
        session_token="",
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _auth_headers(user: User) -> dict[str, str]:
    token = create_access_token(subject=str(user.id), role=user.role.value)
    return {"Authorization": f"Bearer {token}"}


def test_single_counting_service_handles_null_is_read_and_soft_delete(db: Session, client: TestClient):
    stu = _create_user(db, "wp1_stu_null", UserRole.STUDENT)
    now = datetime.now(timezone.utc)
    try:
        rows = [
            NotificationLog(user_id=stu.id, notification_type=NotificationType.GENERAL.value, channel_id=NotificationChannel.GO_ON_ADMIN.value, title="U1", body="b1", status=NotificationDeliveryStatus.SENT.value, is_read=False, is_deleted=False, created_at=now - timedelta(minutes=1)),
            NotificationLog(user_id=stu.id, notification_type=NotificationType.ADMIN.value, channel_id=NotificationChannel.GO_ON_ADMIN.value, title="U2", body="b2", status=NotificationDeliveryStatus.SENT.value, is_read=False, is_deleted=False, created_at=now - timedelta(minutes=2)),
            NotificationLog(user_id=stu.id, notification_type=NotificationType.NEXT_CLASS_STUDENT.value, channel_id=NotificationChannel.GO_ON_NEXT_CLASS.value, title="U3", body="b3", status=NotificationDeliveryStatus.SENT.value, is_read=False, is_deleted=False, created_at=now - timedelta(minutes=3)),
            NotificationLog(user_id=stu.id, notification_type="HOLIDAY", channel_id="GO_ON_HOLIDAY", title="N1", body="b4", status=NotificationDeliveryStatus.SENT.value, is_read=None, is_deleted=False, created_at=now - timedelta(minutes=4)),
            NotificationLog(user_id=stu.id, notification_type=NotificationType.ADMIN.value, channel_id=NotificationChannel.GO_ON_ADMIN.value, title="N2", body="b5", status=NotificationDeliveryStatus.SENT.value, is_read=None, is_deleted=None, created_at=now - timedelta(minutes=5)),
            NotificationLog(user_id=stu.id, notification_type=NotificationType.ATTENDANCE.value, channel_id=NotificationChannel.GO_ON_ATTENDANCE.value, title="R1", body="b6", status=NotificationDeliveryStatus.SENT.value, is_read=True, is_deleted=False, created_at=now - timedelta(minutes=6)),
            NotificationLog(user_id=stu.id, notification_type=NotificationType.GENERAL.value, channel_id=NotificationChannel.GO_ON_ADMIN.value, title="D1", body="b7", status=NotificationDeliveryStatus.SENT.value, is_read=False, is_deleted=True, created_at=now - timedelta(minutes=7)),
            NotificationLog(user_id=stu.id, notification_type=NotificationType.GENERAL.value, channel_id=NotificationChannel.GO_ON_ADMIN.value, title="D2", body="b8", status=NotificationDeliveryStatus.SENT.value, is_read=True, is_deleted=True, created_at=now - timedelta(minutes=8)),
        ]
        db.add_all(rows)
        db.commit()

        counts = NotificationService.get_user_notification_counts(db, stu.id)
        assert counts == {"total_count": 6, "unread_count": 5, "read_count": 1}

        headers = _auth_headers(stu)
        r_count = client.get("/api/v1/notifications/unread-count", headers=headers)
        assert r_count.status_code == 200, r_count.text
        assert r_count.json() == {"unread_count": 5, "total_count": 6, "read_count": 1}

        # Truncated history limit must not distort backend authoritative count
        r_hist = client.get("/api/v1/notifications/history?limit=3", headers=headers)
        assert r_hist.status_code == 200
        assert len(r_hist.json()) == 3
        r_count_after = client.get("/api/v1/notifications/unread-count", headers=headers)
        assert r_count_after.json() == {"unread_count": 5, "total_count": 6, "read_count": 1}
    finally:
        db.query(NotificationLog).filter(NotificationLog.user_id == stu.id).delete(synchronize_session=False)
        db.delete(stu)
        db.commit()


def test_unread_count_includes_all_categories_and_cross_user_isolation(db: Session, client: TestClient):
    stu_a = _create_user(db, "wp1_stu_a", UserRole.STUDENT)
    stu_b = _create_user(db, "wp1_stu_b", UserRole.STUDENT)
    now = datetime.now(timezone.utc)
    try:
        db.add_all([
            NotificationLog(user_id=stu_a.id, notification_type=NotificationType.GENERAL.value, channel_id=NotificationChannel.GO_ON_GENERAL.value, title="Cat1", body="b", status=NotificationDeliveryStatus.SENT.value, is_read=False, is_deleted=False, created_at=now),
            NotificationLog(user_id=stu_a.id, notification_type=NotificationType.NEXT_CLASS_FACULTY.value, channel_id=NotificationChannel.GO_ON_NEXT_CLASS.value, title="Cat2", body="b", status=NotificationDeliveryStatus.SENT.value, is_read=False, is_deleted=False, created_at=now),
            NotificationLog(user_id=stu_a.id, notification_type="HOLIDAY", channel_id="GO_ON_HOLIDAY", title="Cat3", body="b", status=NotificationDeliveryStatus.SENT.value, is_read=False, is_deleted=False, created_at=now),
            NotificationLog(user_id=stu_a.id, notification_type=NotificationType.ATTENDANCE.value, channel_id=NotificationChannel.GO_ON_ATTENDANCE.value, title="Cat4", body="b", status=NotificationDeliveryStatus.SENT.value, is_read=False, is_deleted=False, created_at=now),
            NotificationLog(user_id=stu_a.id, notification_type=NotificationType.ADMIN.value, channel_id=NotificationChannel.GO_ON_ADMIN.value, title="Cat5", body="b", status=NotificationDeliveryStatus.SENT.value, is_read=False, is_deleted=False, created_at=now),
            NotificationLog(user_id=stu_a.id, notification_type=NotificationType.NEXT_CLASS_STUDENT.value, channel_id=NotificationChannel.GO_ON_NEXT_CLASS.value, title="Cat6", body="b", status=NotificationDeliveryStatus.SENT.value, is_read=True, is_deleted=False, created_at=now),
            NotificationLog(user_id=stu_b.id, notification_type=NotificationType.GENERAL.value, channel_id=NotificationChannel.GO_ON_ADMIN.value, title="BOnly", body="b", status=NotificationDeliveryStatus.SENT.value, is_read=False, is_deleted=False, created_at=now),
        ])
        db.commit()

        hdr_a = _auth_headers(stu_a)
        hdr_b = _auth_headers(stu_b)

        # Client-supplied user_id param must never leak B's count/history to A
        r_a = client.get(f"/api/v1/notifications/unread-count?user_id={stu_b.id}", headers=hdr_a)
        assert r_a.status_code == 200
        assert r_a.json() == {"unread_count": 5, "total_count": 6, "read_count": 1}

        r_hist_a = client.get(f"/api/v1/notifications/history?user_id={stu_b.id}", headers=hdr_a)
        assert r_hist_a.status_code == 200
        titles_a = {item["title"] for item in r_hist_a.json()}
        assert "BOnly" not in titles_a
        assert len(titles_a) == 6

        # Reading all on A must never mutate B
        r_read_all_a = client.post("/api/v1/notifications/read-all", headers=hdr_a)
        assert r_read_all_a.status_code == 200
        assert r_read_all_a.json()["unread_count"] == 0
        assert r_read_all_a.json()["total_count"] == 6
        assert r_read_all_a.json()["read_count"] == 6

        r_b = client.get("/api/v1/notifications/unread-count", headers=hdr_b)
        assert r_b.status_code == 200
        assert r_b.json() == {"unread_count": 1, "total_count": 1, "read_count": 0}
    finally:
        db.query(NotificationLog).filter(NotificationLog.user_id.in_([stu_a.id, stu_b.id])).delete(synchronize_session=False)
        db.delete(stu_a)
        db.delete(stu_b)
        db.commit()


def test_hod_and_principal_authoritative_counts_beyond_pagination_limit(db: Session, client: TestClient):
    hod = _create_user(db, "wp1_hod", UserRole.HOD)
    prin = _create_user(db, "wp1_prin", UserRole.PRINCIPAL)
    now = datetime.now(timezone.utc)
    try:
        # 55 notifications per user (exceeds page size 50): 52 unread, 3 read
        hod_logs = [
            NotificationLog(
                user_id=hod.id,
                notification_type=NotificationType.ADMIN.value,
                channel_id=NotificationChannel.GO_ON_ADMIN.value,
                title=f"HOD-{i}",
                body="msg",
                status=NotificationDeliveryStatus.SENT.value,
                is_read=(i < 3),
                is_deleted=False,
                created_at=now - timedelta(minutes=i),
            )
            for i in range(55)
        ]
        prin_logs = [
            NotificationLog(
                user_id=prin.id,
                notification_type=NotificationType.ADMIN.value,
                channel_id=NotificationChannel.GO_ON_ADMIN.value,
                title=f"PRIN-{i}",
                body="msg",
                status=NotificationDeliveryStatus.SENT.value,
                is_read=(i < 3),
                is_deleted=False,
                created_at=now - timedelta(minutes=i),
            )
            for i in range(55)
        ]
        db.add_all(hod_logs + prin_logs)
        db.commit()

        hod_hdr = _auth_headers(hod)
        prin_hdr = _auth_headers(prin)

        # HOD checks
        r_hod_list = client.get("/api/v1/hod/notifications?limit=50", headers=hod_hdr)
        assert r_hod_list.status_code == 200, r_hod_list.text
        hod_data = r_hod_list.json()
        assert len(hod_data["items"]) == 50
        assert hod_data["unread_count"] == 52
        assert hod_data["total_count"] == 55

        unread_hod_id = next(item["id"] for item in hod_data["items"] if item["is_read"] is False)
        r_hod_read = client.post(f"/api/v1/hod/notifications/{unread_hod_id}/read", headers=hod_hdr)
        assert r_hod_read.status_code == 200
        assert r_hod_read.json()["unread_count"] == 51
        assert r_hod_read.json()["total_count"] == 55
        assert r_hod_read.json()["read_count"] == 4

        # Cross-endpoint parity between /hod/notifications read-count and /notifications/unread-count
        assert client.get("/api/v1/notifications/unread-count", headers=hod_hdr).json() == {
            "unread_count": 51,
            "total_count": 55,
            "read_count": 4,
        }
        # Reading a nonexistent notification returns 404 (not fake success)
        assert client.post("/api/v1/hod/notifications/99999999/read", headers=hod_hdr).status_code == 404

        unread_hod_id_2 = next(item["id"] for item in hod_data["items"] if item["is_read"] is False and item["id"] != unread_hod_id)
        r_hod_del = client.delete(f"/api/v1/hod/notifications/{unread_hod_id_2}", headers=hod_hdr)
        assert r_hod_del.status_code == 200
        assert r_hod_del.json()["unread_count"] == 50
        assert r_hod_del.json()["total_count"] == 54

        # Principal checks
        r_prin_dash = client.get("/api/v1/principal/dashboard", headers=prin_hdr)
        assert r_prin_dash.status_code == 200, r_prin_dash.text
        assert r_prin_dash.json()["metrics"]["unread_notifications_count"] == 52

        r_prin_list = client.get("/api/v1/principal/notifications?limit=50", headers=prin_hdr)
        assert r_prin_list.status_code == 200
        prin_items = r_prin_list.json()
        assert len(prin_items) == 50

        unread_prin_id = next(item["id"] for item in prin_items if item["is_read"] is False)
        r_prin_read = client.post(f"/api/v1/principal/notifications/{unread_prin_id}/read", headers=prin_hdr)
        assert r_prin_read.status_code == 200
        assert r_prin_read.json()["unread_count"] == 51
        assert r_prin_read.json()["total_count"] == 55
        assert client.get("/api/v1/notifications/unread-count", headers=prin_hdr).json() == {
            "unread_count": 51,
            "total_count": 55,
            "read_count": 4,
        }
        r_prin_all = client.post("/api/v1/principal/notifications/read-all", headers=prin_hdr)
        assert r_prin_all.status_code == 200
        assert r_prin_all.json()["unread_count"] == 0
        assert r_prin_all.json()["total_count"] == 55
    finally:
        db.query(NotificationLog).filter(NotificationLog.user_id.in_([hod.id, prin.id])).delete(synchronize_session=False)
        db.delete(hod)
        db.delete(prin)
        db.commit()
