import time
import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from pywebpush import WebPushException
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.main import app
from app.models.notification import NotificationLog, PushDeliveryJob, WebPushSubscription
from app.models.student import Student
from app.models.user import Faculty, User, UserRole
from app.services.notification_service import NotificationService
from app.services.push_outbox_service import PushOutboxService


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


def _hdr(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(str(user.id), user.role.value)}"}


def _sub_payload(suffix: str, platform: str = "desktop_web") -> dict:
    return {
        "endpoint": f"https://push.synthetic.local/ep/{suffix}",
        "keys": {
            "p256dh": "B syntheticP256dhKeyForWebPushTestingOnly1234567890",
            "auth": "c3ludGhldGljQXV0aEtleQ",
        },
        "user_agent": "SyntheticTestBrowser/1.0",
        "platform": platform,
    }


def test_vapid_public_key_and_production_env_requirement(client: TestClient, monkeypatch):
    r = client.get("/api/v1/notifications/web-push/vapid-public-key")
    assert r.status_code == 200
    assert len(r.json().get("public_key", "")) > 20

    import app.core.vapid_config as vc
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.delenv("VAPID_PRIVATE_KEY_PEM", raising=False)
    monkeypatch.delenv("VAPID_PRIVATE_KEY", raising=False)
    monkeypatch.delenv("VAPID_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("VAPID_PRIVATE_KEY_PATH", raising=False)
    monkeypatch.delenv("VAPID_PUBLIC_KEY_PATH", raising=False)
    monkeypatch.setattr(vc, "_cached_public_key", None)
    monkeypatch.setattr(vc, "_cached_private_key_path", None)
    monkeypatch.setattr(vc, "DEFAULT_PRIVATE_KEY_PATH", "nonexistent_priv.pem")
    monkeypatch.setattr(vc, "DEFAULT_PUBLIC_KEY_PATH", "nonexistent_pub.txt")
    with pytest.raises(RuntimeError):
        vc.init_vapid_keys()


def test_web_push_multi_device_user_switch_and_logout_unsubscribe(db: Session, client: TestClient):
    u1 = _create_user(db, "wp2_u1", UserRole.STUDENT)
    u2 = _create_user(db, "wp2_u2", UserRole.STUDENT)
    ep1 = f"shared_{uuid.uuid4().hex[:8]}"
    ep2 = f"second_{uuid.uuid4().hex[:8]}"
    try:
        # User 1 subscribes on two browsers/devices
        r1 = client.post("/api/v1/notifications/web-push/subscribe", json=_sub_payload(ep1), headers=_hdr(u1))
        r2 = client.post("/api/v1/notifications/web-push/subscribe", json=_sub_payload(ep2, "android_web"), headers=_hdr(u1))
        assert r1.status_code == 200 and r2.status_code == 200
        st1 = client.get("/api/v1/notifications/web-push/status", headers=_hdr(u1)).json()
        assert st1["has_active_subscription"] is True
        assert st1["active_count"] == 2

        # Logout deactivates only that endpoint cleanly
        r_unsub = client.post(
            "/api/v1/notifications/web-push/unsubscribe",
            json={"endpoint": _sub_payload(ep1)["endpoint"]},
            headers=_hdr(u1),
        )
        assert r_unsub.status_code == 200 and r_unsub.json()["success"] is True
        st1_after = client.get("/api/v1/notifications/web-push/status", headers=_hdr(u1)).json()
        assert st1_after["active_count"] == 1

        # User 2 logging in on same browser endpoint ep1 claims ownership of ep1
        r_u2 = client.post("/api/v1/notifications/web-push/subscribe", json=_sub_payload(ep1), headers=_hdr(u2))
        assert r_u2.status_code == 200
        owner = db.query(WebPushSubscription).filter(WebPushSubscription.endpoint == _sub_payload(ep1)["endpoint"]).first()
        assert owner is not None and owner.user_id == u2.id and owner.is_active is True
    finally:
        db.query(WebPushSubscription).filter(WebPushSubscription.user_id.in_([u1.id, u2.id])).delete(synchronize_session=False)
        db.delete(u1)
        db.delete(u2)
        db.commit()


def test_department_targeting_and_granular_non_blocking_outbox_delivery(db: Session, client: TestClient):
    uid = uuid.uuid4().hex[:6]
    dept_name = f"SYN-DEPT-{uid}"
    admin = db.query(User).filter(User.role == UserRole.ADMIN, User.is_active == True).first()
    stu1 = _create_user(db, "wp2_d_stu1", UserRole.STUDENT)
    stu2 = _create_user(db, "wp2_d_stu2", UserRole.STUDENT)
    fac1 = _create_user(db, "wp2_d_fac1", UserRole.FACULTY)
    other_stu = _create_user(db, "wp2_d_other", UserRole.STUDENT)
    try:
        db.add_all([
            Student(user_id=stu1.id, roll_number=f"R1_{uid}", full_name="Dept Stu 1", department=dept_name, is_active=True, is_deleted=False),
            Student(user_id=stu2.id, roll_number=f"R2_{uid}", full_name="Dept Stu 2", department=dept_name, is_active=True, is_deleted=False),
            Faculty(user_id=fac1.id, employee_id=f"E1_{uid}", full_name="Dept Fac 1", department=dept_name, is_deleted=False),
            Student(user_id=other_stu.id, roll_number=f"RO_{uid}", full_name="Other Stu", department="OTHER-DEPT", is_active=True, is_deleted=False),
        ])
        db.commit()

        # stu1 has 1 active WebPush sub; stu2 has 0 subscriptions; fac1 has 1 active WebPush sub
        client.post("/api/v1/notifications/web-push/subscribe", json=_sub_payload(f"s1_{uid}"), headers=_hdr(stu1))
        client.post("/api/v1/notifications/web-push/subscribe", json=_sub_payload(f"f1_{uid}"), headers=_hdr(fac1))

        r_depts = client.get("/api/v1/admin/notifications/departments", headers=_hdr(admin))
        assert r_depts.status_code == 200 and dept_name in r_depts.json()["departments"]

        # Simulate push endpoint sleeping or failing? Here patch BackgroundTasks drain to inspect synchronous non-blocking response + outbox batch
        with patch("app.services.web_push_service.webpush", return_value=SimpleNamespace(status_code=201)) as mock_wp:
            resp = client.post(
                "/api/v1/admin/notifications/send",
                json={
                    "audience": "ALL",
                    "target_type": "DEPARTMENT",
                    "target_id": dept_name,
                    "title": f"Dept Alert {uid}",
                    "body": "Department test message",
                    "channel": "GO_ON_ADMIN",
                    "priority": "HIGH",
                },
                headers=_hdr(admin),
            )
            assert resp.status_code == 200, resp.text
            data = resp.json()
            assert data["notifications_created"] == 3  # stu1 + stu2 + fac1 (not other_stu)
            assert data["web_push_subscriptions_found"] == 2
            assert data["active_subscriptions_found"] == 2
            assert data["recipients_without_subscriptions"] == 1
            assert data["queued_for_delivery"] == 2
            assert data["outbox_batch_id"] is not None
            assert mock_wp.call_count == 2  # TestClient runs BackgroundTasks immediately before returning

            batch_st = client.get(f"/api/v1/admin/notifications/outbox/{data['outbox_batch_id']}", headers=_hdr(admin))
            assert batch_st.status_code == 200
            st_json = batch_st.json()
            assert st_json["push_service_accepted"] == 2
            assert st_json["done"] is True

        # Ensure other_stu received zero notifications
        assert db.query(NotificationLog).filter(NotificationLog.user_id == other_stu.id).count() == 0
    finally:
        db.query(PushDeliveryJob).filter(PushDeliveryJob.user_id.in_([stu1.id, stu2.id, fac1.id])).delete(synchronize_session=False)
        db.query(WebPushSubscription).filter(WebPushSubscription.user_id.in_([stu1.id, stu2.id, fac1.id])).delete(synchronize_session=False)
        db.query(NotificationLog).filter(NotificationLog.user_id.in_([stu1.id, stu2.id, fac1.id])).delete(synchronize_session=False)
        db.query(Student).filter(Student.user_id.in_([stu1.id, stu2.id, other_stu.id])).delete(synchronize_session=False)
        db.query(Faculty).filter(Faculty.user_id == fac1.id).delete(synchronize_session=False)
        for u in (stu1, stu2, fac1, other_stu):
            db.delete(u)
        db.commit()


def test_outbox_idempotency_backoff_retries_and_scoped_410_expiration(db: Session, client: TestClient):
    stu = _create_user(db, "wp2_retry", UserRole.STUDENT)
    uid = uuid.uuid4().hex[:6]
    try:
        client.post("/api/v1/notifications/web-push/subscribe", json=_sub_payload(f"dead_{uid}"), headers=_hdr(stu))
        client.post("/api/v1/notifications/web-push/subscribe", json=_sub_payload(f"live_{uid}"), headers=_hdr(stu))
        subs = db.query(WebPushSubscription).filter(WebPushSubscription.user_id == stu.id).order_by(WebPushSubscription.id.asc()).all()
        sub_dead, sub_live = subs[0], subs[1]

        log = NotificationLog(
            user_id=stu.id,
            notification_type="ADMIN",
            channel_id="GO_ON_ADMIN",
            title=f"Retry Test {uid}",
            body="Testing backoff and 410 isolation",
            status="STORED",
        )
        db.add(log)
        db.commit()
        db.refresh(log)

        # 1. Duplicate idempotent enqueue check
        entries = [
            {"notification_log_id": log.id, "user_id": stu.id, "subscription_id": sub_dead.id, "title": log.title, "body": log.body},
            {"notification_log_id": log.id, "user_id": stu.id, "subscription_id": sub_live.id, "title": log.title, "body": log.body},
        ]
        e1 = PushOutboxService.enqueue_web_push_jobs(db, entries)
        e2 = PushOutboxService.enqueue_web_push_jobs(db, entries)
        assert e1["enqueued"] == 2
        assert e2["enqueued"] == 0 and e2["duplicates_skipped"] == 2

        # 2. Simulate 410 Gone on sub_dead, and transient 503 then 201 on sub_live
        def fake_wp_round1(**kwargs):
            ep = kwargs["subscription_info"]["endpoint"]
            if "dead_" in ep:
                ex = WebPushException("Gone")
                ex.response = SimpleNamespace(status_code=410, text="Gone")
                raise ex
            ex = WebPushException("Service Unavailable")
            ex.response = SimpleNamespace(status_code=503, text="Retry later")
            raise ex

        with patch("app.services.web_push_service.webpush", side_effect=fake_wp_round1):
            r1 = PushOutboxService.process_pending_jobs(db, batch_id=e1["batch_id"])
            assert r1["expired"] == 1
            assert r1["retrying"] == 1
            assert r1["accepted"] == 0

        db.refresh(sub_dead)
        db.refresh(sub_live)
        assert sub_dead.is_active is False  # Expired 410 deactivated
        assert sub_live.is_active is True   # Live device MUST stay active!

        # 3. Fast-forward sub_live job next_attempt_at and verify retry succeeds
        live_job = db.query(PushDeliveryJob).filter(PushDeliveryJob.subscription_id == sub_live.id).first()
        assert live_job.status == "RETRYING" and live_job.attempt_count == 1
        live_job.next_attempt_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()

        with patch("app.services.web_push_service.webpush", return_value=SimpleNamespace(status_code=201)):
            r2 = PushOutboxService.process_pending_jobs(db, batch_id=e1["batch_id"])
            assert r2["accepted"] == 1

        db.refresh(live_job)
        db.refresh(log)
        assert live_job.status == "ACCEPTED" and live_job.attempt_count == 2
        assert log.status == "PROVIDER_ACCEPTED"

        # 4. Atomic claim prevents claiming a non-stale PROCESSING job twice
        processing_job = PushDeliveryJob(
            idempotency_key=f"wp:proc_{uid}:{sub_live.id}",
            batch_id=f"wpb_proc_{uid}",
            notification_log_id=log.id,
            user_id=stu.id,
            channel="web_push",
            subscription_id=sub_live.id,
            payload_json='{"title":"Proc","body":"Lock check"}',
            status="PROCESSING",
            attempt_count=1,
            max_attempts=4,
            next_attempt_at=datetime.now(timezone.utc) - timedelta(seconds=5),
            updated_at=datetime.now(timezone.utc),
        )
        db.add(processing_job)
        db.commit()
        with patch("app.services.web_push_service.webpush", return_value=SimpleNamespace(status_code=201)) as wp_mock:
            r3 = PushOutboxService.process_pending_jobs(db, batch_id=processing_job.batch_id)
            assert r3["attempted"] == 0
            assert wp_mock.call_count == 0
            st_proc = PushOutboxService.get_batch_status(db, processing_job.batch_id)
            assert st_proc["done"] is False
    finally:
        db.query(PushDeliveryJob).filter(PushDeliveryJob.user_id == stu.id).delete(synchronize_session=False)
        db.query(WebPushSubscription).filter(WebPushSubscription.user_id == stu.id).delete(synchronize_session=False)
        db.query(NotificationLog).filter(NotificationLog.user_id == stu.id).delete(synchronize_session=False)
        db.delete(stu)
        db.commit()
