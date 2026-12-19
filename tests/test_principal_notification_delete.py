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
def principal_test_users(db: Session):
    uid = uuid.uuid4().hex[:8]
    prin1 = User(
        username=f"prin1_notif_{uid}",
        hashed_password="test_hashed_password",
        role=UserRole.PRINCIPAL,
        is_active=True,
    )
    prin2 = User(
        username=f"prin2_notif_{uid}",
        hashed_password="test_hashed_password",
        role=UserRole.PRINCIPAL,
        is_active=True,
    )
    student = User(
        username=f"stu_pnotif_{uid}",
        hashed_password="test_hashed_password",
        role=UserRole.STUDENT,
        is_active=True,
    )
    db.add_all([prin1, prin2, student])
    db.commit()
    for u in [prin1, prin2, student]:
        db.refresh(u)

    def _headers(u: User):
        token = create_access_token(subject=str(u.id), role=u.role.value)
        return {"Authorization": f"Bearer {token}"}

    yield {
        "prin1": prin1,
        "prin2": prin2,
        "student": student,
        "h_prin1": _headers(prin1),
        "h_prin2": _headers(prin2),
        "h_student": _headers(student),
    }

    user_ids = [prin1.id, prin2.id, student.id]
    db.query(NotificationLog).filter(NotificationLog.user_id.in_(user_ids)).delete(
        synchronize_session=False
    )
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
        body=f"Details for {title}",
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


class TestPrincipalNotificationDelete:
    def test_principal_notifications_include_metadata_and_delete(
        self, client, db, principal_test_users
    ):
        prin1 = principal_test_users["prin1"]
        headers = principal_test_users["h_prin1"]

        unread_n = _create_notif(db, prin1.id, "Principal Unread", is_read=False)
        read_n = _create_notif(db, prin1.id, "Principal Read", is_read=True)

        res = client.get("/api/v1/principal/notifications", headers=headers)
        assert res.status_code == 200
        items = res.json()
        assert len(items) == 2
        assert items[0]["channel_id"] == "GO_ON_ADMIN"
        assert "is_pinned" in items[0]

        # Delete unread notification
        del_res = client.delete(
            f"/api/v1/principal/notifications/{unread_n.id}", headers=headers
        )
        assert del_res.status_code == 200
        assert del_res.json()["success"] is True

        # Dashboard unread count must exclude soft-deleted unread notification
        dash = client.get("/api/v1/principal/dashboard", headers=headers)
        assert dash.status_code == 200
        assert dash.json()["metrics"]["unread_notifications_count"] == 0

        # Delete read notification via POST .../delete
        del_read = client.post(
            f"/api/v1/principal/notifications/{read_n.id}/delete", headers=headers
        )
        assert del_read.status_code == 200

        res_after = client.get("/api/v1/principal/notifications", headers=headers)
        assert res_after.status_code == 200
        assert res_after.json() == []

    def test_principal_cannot_delete_other_users_or_pinned_or_nonexistent(
        self, client, db, principal_test_users
    ):
        prin1 = principal_test_users["prin1"]
        prin2 = principal_test_users["prin2"]
        student = principal_test_users["student"]
        h_prin1 = principal_test_users["h_prin1"]

        n_prin2 = _create_notif(db, prin2.id, "Other Principal")
        n_stu = _create_notif(db, student.id, "Student Notice")
        n_pinned = _create_notif(db, prin1.id, "Pinned Notice", is_pinned=True)

        assert (
            client.delete(
                f"/api/v1/principal/notifications/{n_prin2.id}", headers=h_prin1
            ).status_code
            == 404
        )
        assert (
            client.delete(
                f"/api/v1/principal/notifications/{n_stu.id}", headers=h_prin1
            ).status_code
            == 404
        )
        assert (
            client.delete(
                "/api/v1/principal/notifications/99999999", headers=h_prin1
            ).status_code
            == 404
        )
        assert (
            client.delete(
                f"/api/v1/principal/notifications/{n_pinned.id}", headers=h_prin1
            ).status_code
            == 400
        )

        # Student role rejected
        assert (
            client.delete(
                f"/api/v1/principal/notifications/{n_pinned.id}",
                headers=principal_test_users["h_student"],
            ).status_code
            in (401, 403)
        )
