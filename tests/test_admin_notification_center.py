from datetime import datetime, timedelta, timezone
import uuid

from fastapi.testclient import TestClient
import pytest

from app.core.database import SessionLocal, engine, init_db
from app.core.security import get_password_hash
from app.main import app
from app.models.notification import NotificationChannel, NotificationDeliveryStatus, NotificationLog, NotificationType
from app.models.user import User, UserRole


@pytest.fixture
def seeded_notification_center():
    init_db(bind_engine=engine)
    db = SessionLocal()
    uid = uuid.uuid4().hex[:8]
    test_pw = "SyntheticNotifCenter#2026"
    admin_id = None
    try:
        admin_u = User(
            username=f"notif_admin_{uid}",
            email=f"notif_admin_{uid}@synthetic.local",
            hashed_password=get_password_hash(test_pw),
            role=UserRole.ADMIN,
            is_active=True,
        )
        db.add(admin_u)
        db.flush()
        admin_id = admin_u.id

        now = datetime.now(timezone.utc)
        logs = [
            NotificationLog(
                user_id=admin_id,
                notification_type=NotificationType.ADMIN.value,
                channel_id=NotificationChannel.GO_ON_ADMIN.value,
                title=f"Notice A {uid}",
                body="First synthetic notification",
                status=NotificationDeliveryStatus.SENT.value,
                is_read=False,
                is_pinned=False,
                is_deleted=False,
                created_at=now - timedelta(minutes=3),
            ),
            NotificationLog(
                user_id=admin_id,
                notification_type=NotificationType.ADMIN.value,
                channel_id=NotificationChannel.GO_ON_ADMIN.value,
                title=f"Notice B {uid}",
                body="Second synthetic notification",
                status=NotificationDeliveryStatus.SENT.value,
                is_read=False,
                is_pinned=False,
                is_deleted=False,
                created_at=now - timedelta(minutes=2),
            ),
            NotificationLog(
                user_id=admin_id,
                notification_type=NotificationType.ADMIN.value,
                channel_id=NotificationChannel.GO_ON_ADMIN.value,
                title=f"Notice C {uid}",
                body="Third synthetic notification",
                status=NotificationDeliveryStatus.SENT.value,
                is_read=False,
                is_pinned=False,
                is_deleted=False,
                created_at=now - timedelta(minutes=1),
            ),
        ]
        db.add_all(logs)
        db.commit()

        yield {"username": admin_u.username, "password": test_pw, "client": TestClient(app)}
    finally:
        if admin_id is not None:
            db.query(NotificationLog).filter(NotificationLog.user_id == admin_id).delete(synchronize_session=False)
            db.query(User).filter(User.id == admin_id).delete(synchronize_session=False)
            db.commit()
        db.close()


def test_admin_notification_center_endpoints(seeded_notification_center):
    client: TestClient = seeded_notification_center["client"]

    # 1. Login as Admin
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"username_or_email": seeded_notification_center["username"], "password": seeded_notification_center["password"]},
    )
    assert login_resp.status_code == 200, f"Login failed: {login_resp.status_code}"
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Fetch history
    history_resp = client.get("/api/v1/notifications/history?limit=20", headers=headers)
    assert history_resp.status_code == 200, f"Fetch history failed: {history_resp.status_code}"
    history = history_resp.json()
    assert len(history) >= 2, f"Expected at least 2 notifications, got {len(history)}"

    target_item = history[1]
    target_id = target_item["id"]

    # 3. Pin target notification
    pin_resp = client.post(f"/api/v1/notifications/{target_id}/pin", headers=headers)
    assert pin_resp.status_code == 200, f"Pin failed: {pin_resp.text}"
    assert pin_resp.json()["success"] is True

    # 4. Verify pinned item is at the top of history
    after_pin_resp = client.get("/api/v1/notifications/history?limit=20", headers=headers)
    assert after_pin_resp.status_code == 200
    after_pin = after_pin_resp.json()
    assert after_pin[0]["id"] == target_id, "Pinned item must be at index 0 (top of history)"
    assert after_pin[0]["is_pinned"] is True
    assert after_pin[0]["pinned_at"] is not None

    # 5. Mark as read
    read_resp = client.post(f"/api/v1/notifications/{target_id}/read", headers=headers)
    assert read_resp.status_code == 200, f"Mark read failed: {read_resp.text}"

    # 6. Attempt direct delete while pinned -> must be rejected (400)
    del_pinned_resp = client.delete(f"/api/v1/notifications/{target_id}", headers=headers)
    assert del_pinned_resp.status_code == 400, (
        f"Deleting pinned notification should return 400, got: {del_pinned_resp.status_code}"
    )

    # 7. Unpin target notification
    unpin_resp = client.post(f"/api/v1/notifications/{target_id}/unpin", headers=headers)
    assert unpin_resp.status_code == 200, f"Unpin failed: {unpin_resp.text}"
    assert unpin_resp.json()["success"] is True

    # 8. Verify unpinned in history
    after_unpin_resp = client.get("/api/v1/notifications/history?limit=20", headers=headers)
    assert after_unpin_resp.status_code == 200
    unpinned_item = [x for x in after_unpin_resp.json() if x["id"] == target_id][0]
    assert unpinned_item["is_pinned"] is False
    assert unpinned_item["pinned_at"] is None

    # 9. Test delete read endpoint (DELETE /api/v1/notifications/read)
    del_read_resp = client.delete("/api/v1/notifications/read", headers=headers)
    assert del_read_resp.status_code == 200, f"Delete read failed: {del_read_resp.text}"
    del_read_data = del_read_resp.json()
    assert "deleted_count" in del_read_data
    assert "pinned_preserved_count" in del_read_data
    assert del_read_data["deleted_count"] >= 1
