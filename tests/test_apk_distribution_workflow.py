import hashlib
import io
import os
import pytest
pytestmark = pytest.mark.institutional
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.core.database import SessionLocal
from app.models.user import User, UserRole
from app.models.app_release import AppRelease
from app.models.notification import DeviceToken
from app.core.security import create_access_token
from app.services.fcm_service import FCMService, is_token_unregistered_error, deactivate_tokens

client = TestClient(app)


@pytest.fixture(scope="module")
def admin_and_tokens():
    db: Session = SessionLocal()
    try:
        admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()
        assert admin_user is not None, "Admin user required in database"

        admin_token = create_access_token(subject=str(admin_user.id), role="admin")

        return {
            "headers": {"Authorization": f"Bearer {admin_token}"},
            "admin_id": admin_user.id,
        }
    finally:
        db.close()


def test_stage_local_dist_inspection(admin_and_tokens):
    """Test staging the workspace APK dist/go-On-latest.apk."""
    resp = client.post(
        "/api/v1/admin/app-updates/stage-local-dist",
        json={"dist_path": "dist/go-On-latest.apk"},
        headers=admin_and_tokens["headers"],
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert "stage_id" in data
    assert "inspection" in data
    assert "evaluation" in data
    assert data["inspection"]["package_name"] == "com.aifaceattendance.mobile_app"
    assert isinstance(data["inspection"]["version_code"], int) and data["inspection"]["version_code"] >= 17
    assert bool(data["inspection"]["version_name"])
    assert data["inspection"]["is_signature_verified"] is True


def test_invalid_apk_rejected(admin_and_tokens):
    """Uploading non-APK or corrupted file must be rejected with 400."""
    fake_file = io.BytesIO(b"this is not an APK file")
    resp = client.post(
        "/api/v1/admin/app-updates/upload",
        files={"file": ("corrupt.txt", fake_file, "text/plain")},
        headers=admin_and_tokens["headers"],
    )
    assert resp.status_code == 400


def test_client_check_update_logic():
    """Mobile app checking for update when installed versionCode is lower vs current."""
    db: Session = SessionLocal()
    try:
        active = db.query(AppRelease).filter(AppRelease.is_active == True).first()
        assert active is not None, "Active release required"

        # Check with older client version (e.g. 10)
        resp_older = client.get(
            f"/api/v1/app-updates/latest?current_version_code=10&platform=android"
        )
        assert resp_older.status_code == 200
        data_older = resp_older.json()
        assert data_older["update_available"] is True
        assert data_older["version_code"] == active.version_code
        assert data_older["version_name"] == active.version_name
        assert data_older["download_url"] == f"/api/v1/app-updates/download/{active.version_code}"
        assert data_older["sha256_checksum"] == active.sha256_checksum

        # Check with equal client version (up to date)
        resp_current = client.get(
            f"/api/v1/app-updates/latest?current_version_code={active.version_code}&platform=android"
        )
        assert resp_current.status_code == 200
        data_current = resp_current.json()
        assert data_current["update_available"] is False
        assert "Your app is up to date" in data_current["message"]
    finally:
        db.close()


def test_client_download_and_checksum_verification():
    """Client can download active APK with matching SHA-256 and incremented download count."""
    db: Session = SessionLocal()
    try:
        active = db.query(AppRelease).filter(AppRelease.is_active == True).first()
        initial_downloads = active.download_count or 0

        # Perform HEAD request (should NOT increment download count)
        head_resp = client.head(f"/api/v1/app-updates/download/{active.version_code}")
        assert head_resp.status_code == 200
        assert head_resp.headers["content-type"] == "application/vnd.android.package-archive"
        assert int(head_resp.headers["content-length"]) == active.file_size_bytes

        # Perform GET request (should stream bytes and increment download count)
        get_resp = client.get(f"/api/v1/app-updates/download/{active.version_code}")
        assert get_resp.status_code == 200
        content = get_resp.content
        assert len(content) == active.file_size_bytes

        # Verify SHA-256 matches expected
        sha256_calc = hashlib.sha256(content).hexdigest()
        assert sha256_calc.lower() == active.sha256_checksum.lower()

        # Check DB download count incremented
        db.refresh(active)
        assert active.download_count == initial_downloads + 1
    finally:
        db.close()


def test_fcm_not_configured_clean_reporting(admin_and_tokens):
    """When Firebase credentials are absent, notification retry reports NOT_CONFIGURED without fabricating SIMULATED."""
    db: Session = SessionLocal()
    try:
        active = db.query(AppRelease).filter(AppRelease.is_active == True).first()
        assert active is not None

        with patch("app.services.fcm_service.get_firebase_app", return_value=None):
            resp = client.post(
                f"/api/v1/admin/app-updates/{active.id}/retry-notifications",
                headers=admin_and_tokens["headers"],
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["success"] is True
            assert data["notification"]["status"] in ("NOT_CONFIGURED", "NO_TOKENS")
            assert data["notification"]["sent"] == 0
    finally:
        db.close()


def test_fcm_multicast_payload_and_mock_success(admin_and_tokens):
    """Verify FCM payload construction and dispatch when Firebase Admin SDK is mocked."""
    mock_batch_resp = MagicMock()
    mock_batch_resp.success_count = 2
    mock_batch_resp.failure_count = 0
    mock_resp1 = MagicMock()
    mock_resp1.success = True
    mock_resp1.message_id = "projects/go-on-f0b90/messages/msg_001"
    mock_resp2 = MagicMock()
    mock_resp2.success = True
    mock_resp2.message_id = "projects/go-on-f0b90/messages/msg_002"
    mock_batch_resp.responses = [mock_resp1, mock_resp2]

    db: Session = SessionLocal()
    try:
        active = db.query(AppRelease).filter(AppRelease.is_active == True).first()
        assert active is not None

        # Ensure at least 2 active test tokens exist
        admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()
        tok1 = DeviceToken(user_id=admin_user.id, token="tok_test_fcm_mock_001", platform="android", is_active=True)
        tok2 = DeviceToken(user_id=admin_user.id, token="tok_test_fcm_mock_002", platform="android", is_active=True)
        db.add_all([tok1, tok2])
        db.commit()

        with patch("app.services.fcm_service.get_firebase_app", return_value=MagicMock()):
            with patch("firebase_admin.messaging.send_each_for_multicast", return_value=mock_batch_resp) as mock_send:
                resp = client.post(
                    f"/api/v1/admin/app-updates/{active.id}/retry-notifications",
                    headers=admin_and_tokens["headers"],
                )
                assert resp.status_code == 200
                data = resp.json()
                assert data["success"] is True
                assert data["notification"]["status"] == "FCM_ACCEPTED"
                assert data["notification"]["sent"] >= 2

                # Verify payload was constructed with correct app_update action and channel
                assert mock_send.called
                multicast_msg = mock_send.call_args[0][0]
                assert multicast_msg.data["action"] == "app_update"
                assert multicast_msg.data["route"] == "app_update"
                assert multicast_msg.android.notification.channel_id in ("GO_ON_ADMIN", "GO_ON_GENERAL")
    finally:
        db.query(DeviceToken).filter(DeviceToken.token.in_(["tok_test_fcm_mock_001", "tok_test_fcm_mock_002"])).delete()
        db.commit()
        db.close()


def test_expired_token_cleanup_on_unregistered():
    """Verify that when an unregistered token error occurs, deactivate_tokens marks it inactive."""
    db: Session = SessionLocal()
    try:
        admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()
        stale_tok = DeviceToken(user_id=admin_user.id, token="tok_stale_unregistered_999", platform="android", is_active=True)
        db.add(stale_tok)
        db.commit()

        # Deactivate
        count = deactivate_tokens(db, ["tok_stale_unregistered_999"])
        assert count == 1

        db.refresh(stale_tok)
        assert stale_tok.is_active is False
    finally:
        db.query(DeviceToken).filter(DeviceToken.token == "tok_stale_unregistered_999").delete()
        db.commit()
        db.close()


def test_telemetry_receipt_and_open():
    """Verify that POST /api/v1/app-updates/telemetry records device receipt and open events."""
    db: Session = SessionLocal()
    try:
        active = db.query(AppRelease).filter(AppRelease.is_active == True).first()
        assert active is not None
        rx_before = active.notification_devices_received or 0
        op_before = active.notification_devices_opened or 0

        # Send 'received' event
        resp_rx = client.post(
            "/api/v1/app-updates/telemetry",
            json={"release_id": active.id, "event": "received", "client_version_code": 17},
        )
        assert resp_rx.status_code == 200
        assert resp_rx.json()["success"] is True

        # Send 'opened' event
        resp_op = client.post(
            "/api/v1/app-updates/telemetry",
            json={"release_id": active.id, "event": "opened", "client_version_code": 17},
        )
        assert resp_op.status_code == 200
        assert resp_op.json()["success"] is True

        db.refresh(active)
        assert active.notification_devices_received == rx_before + 1
        assert active.notification_devices_opened == op_before + 1
    finally:
        db.close()


def test_exports_head_and_get_all_pages(admin_and_tokens):
    """Verify PDF/Excel export endpoints for advisors, class-advisors, app-updates, assignments (GET & HEAD)."""
    test_cases = [
        ("advisors", "pdf"),
        ("advisors", "excel"),
        ("class-advisors", "pdf"),
        ("app-updates", "pdf"),
        ("app-updates", "excel"),
        ("assignments", "pdf"),
        ("assignments", "excel"),
    ]
    for page, fmt in test_cases:
        # GET
        get_resp = client.get(f"/api/v1/admin/export/{page}/{fmt}", headers=admin_and_tokens["headers"])
        assert get_resp.status_code == 200, f"GET /api/v1/admin/export/{page}/{fmt} failed: {get_resp.status_code}"
        assert len(get_resp.content) > 0

        # HEAD
        head_resp = client.head(f"/api/v1/admin/export/{page}/{fmt}", headers=admin_and_tokens["headers"])
        assert head_resp.status_code == 200, f"HEAD /api/v1/admin/export/{page}/{fmt} failed: {head_resp.status_code}"
        assert int(head_resp.headers["content-length"]) > 0


def test_openapi_redirect_and_schema():
    """Verify /openapi.json redirects or returns OpenAPI schema, and /docs loads."""
    resp = client.get("/openapi.json", follow_redirects=True)
    assert resp.status_code == 200
    data = resp.json()
    assert "openapi" in data
    assert "paths" in data

    docs_resp = client.get("/docs")
    assert docs_resp.status_code == 200


def test_deactivate_and_reactivate(admin_and_tokens):
    """Admin can deactivate release; client update check reflects deactivation."""
    db: Session = SessionLocal()
    try:
        active = db.query(AppRelease).filter(AppRelease.is_active == True).first()
        release_id = active.id

        # Deactivate
        deact_resp = client.post(
            f"/api/v1/admin/app-updates/{release_id}/deactivate",
            headers=admin_and_tokens["headers"],
        )
        assert deact_resp.status_code == 200
        assert deact_resp.json()["success"] is True

        # Check client update: now no active release
        check_resp = client.get("/api/v1/app-updates/latest?current_version_code=10&platform=android")
        assert check_resp.status_code == 200
        assert check_resp.json()["update_available"] is False

        # Reactivate for consistency
        db.query(AppRelease).filter(AppRelease.id == release_id).update({"is_active": True})
        db.commit()
    finally:
        db.close()
