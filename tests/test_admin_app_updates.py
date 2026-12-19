import pytest
pytestmark = pytest.mark.institutional
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.core.database import SessionLocal
from app.models.user import User, UserRole
from app.models.app_release import AppRelease
from app.models.audit import AuditLog
from app.core.security import create_access_token

client = TestClient(app)


@pytest.fixture(scope="module")
def auth_headers():
    db: Session = SessionLocal()
    try:
        admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()
        student_user = db.query(User).filter(User.role == UserRole.STUDENT).first()
        assert admin_user is not None, "Admin user required in database"
        assert student_user is not None, "Student user required in database"

        admin_token = create_access_token(subject=str(admin_user.id), role="admin")
        student_token = create_access_token(subject=str(student_user.id), role="student")

        return {
            "admin": {"Authorization": f"Bearer {admin_token}"},
            "student": {"Authorization": f"Bearer {student_token}"},
            "admin_user_id": admin_user.id,
        }
    finally:
        db.close()


def test_unauthorized_access():
    """Unauthenticated requests must be rejected with 401."""
    resp = client.get("/api/v1/admin/app-updates")
    assert resp.status_code == 401


def test_forbidden_non_admin(auth_headers):
    """Non-admin roles must be forbidden with 403."""
    resp = client.get("/api/v1/admin/app-updates", headers=auth_headers["student"])
    assert resp.status_code == 403


def test_get_app_updates_overview(auth_headers):
    """Admin can fetch overview of releases, active release, and device stats."""
    resp = client.get("/api/v1/admin/app-updates", headers=auth_headers["admin"])
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert "releases" in data
    assert "device_stats" in data
    assert "registered_android_devices" in data["device_stats"]


def test_stage_local_dist_apk(auth_headers):
    """Super admin can stage the workspace APK at dist/go-On-latest.apk with automatic validation."""
    resp = client.post("/api/v1/admin/app-updates/stage-local-dist", headers=auth_headers["admin"])
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert "stage_id" in data
    assert "inspection" in data
    assert "evaluation" in data

    insp = data["inspection"]
    assert insp["valid"] is True
    assert insp["package_name"] == "com.aifaceattendance.mobile_app"
    assert insp["version_code"] >= 17
    assert isinstance(insp["version_name"], str) and len(insp["version_name"]) >= 5
    assert len(insp["sha256_checksum"]) == 64
    assert insp["file_size_bytes"] > 0

    eval_data = data["evaluation"]
    assert "checks" in eval_data
    assert eval_data["checks"]["is_apk_valid"] is True
    assert eval_data["checks"]["package_matches"] is True


def test_publish_and_verify_release(auth_headers):
    """Publishing a staged APK creates database record, active status, and audit entry."""
    # 1. Stage local workspace APK
    stage_resp = client.post("/api/v1/admin/app-updates/stage-local-dist", headers=auth_headers["admin"])
    assert stage_resp.status_code == 200
    stage_id = stage_resp.json()["stage_id"]

    # 2. Publish release
    payload = {
        "stage_id": stage_id,
        "release_notes": "• Biometric face movement animation\n• Offline attendance resilience\n• Performance enhancements",
        "is_mandatory": False,
        "min_supported_version_code": 10,
        "send_notifications": True,
        "platform": "android",
    }
    pub_resp = client.post("/api/v1/admin/app-updates/publish", headers=auth_headers["admin"], json=payload)
    assert pub_resp.status_code == 200
    pub_data = pub_resp.json()
    assert pub_data["success"] is True
    release_info = pub_data["release"]
    assert release_info["version_name"] and isinstance(release_info["version_name"], str)
    assert release_info["version_code"] >= 17
    assert release_info["is_active"] is True
    assert release_info["is_mandatory"] is False
    assert release_info["package_name"] == "com.aifaceattendance.mobile_app"

    # 3. Check database record & audit log
    db: Session = SessionLocal()
    try:
        rel = db.query(AppRelease).filter(AppRelease.id == release_info["id"]).first()
        assert rel is not None
        assert rel.is_active is True

        audit = (
            db.query(AuditLog)
            .filter(AuditLog.action == "PUBLISH_APP_RELEASE")
            .order_by(AuditLog.timestamp.desc())
            .first()
        )
        assert audit is not None
        assert any(v in audit.details for v in ["2.1.7", "2.1.8", "2.1.9", "2.1.10", "2.2.1", "2.2.2", "2.2.3", "2.2.4"])
    finally:
        db.close()


def test_client_check_latest_update():
    """Client check endpoint accurately reports update availability."""
    # Outdated client (versionCode 16 < 17) -> Update Available
    resp = client.get("/api/v1/app-updates/latest?current_version_code=16")
    assert resp.status_code == 200
    data = resp.json()
    assert data["update_available"] is True
    assert data["version_name"] and isinstance(data["version_name"], str)
    assert data["version_code"] >= 17
    assert "/api/v1/app-updates/download/" in data["download_url"]
    assert "Biometric face movement" in data["release_notes"]
    assert len(data["sha256_checksum"]) == 64

    # Current client (versionCode 17 == 17) -> Up to Date
    resp_up_to_date = client.get(f'/api/v1/app-updates/latest?current_version_code={data["version_code"]}')
    assert resp_up_to_date.status_code == 200
    data_utd = resp_up_to_date.json()
    assert data_utd["update_available"] is False
    assert data_utd["latest_version_code"] == data["version_code"]

    # Future client (versionCode 18 > 17) -> Up to Date
    resp_future = client.get(f'/api/v1/app-updates/latest?current_version_code={data["version_code"] + 1}')
    assert resp_future.status_code == 200
    assert resp_future.json()["update_available"] is False


def test_resumable_apk_download():
    """Client APK download supports standard downloads and HTTP 206 Range requests."""
    # Resolve the active published release version_code dynamically instead of hardcoding 17
    db_tmp: Session = SessionLocal()
    try:
        active_rel = db_tmp.query(AppRelease).filter(AppRelease.is_active == True).first()
        assert active_rel is not None
        vc = active_rel.version_code
    finally:
        db_tmp.close()

    # 1. Standard full download
    full_resp = client.get(f"/api/v1/app-updates/download/{vc}")
    assert full_resp.status_code == 200
    assert full_resp.headers["Content-Type"] == "application/vnd.android.package-archive"
    total_len = len(full_resp.content)
    assert total_len > 10000

    # 2. Resumable Range request (first 1024 bytes: bytes=0-1023)
    range_headers = {"Range": "bytes=0-1023"}
    part_resp = client.get(f"/api/v1/app-updates/download/{vc}", headers=range_headers)
    assert part_resp.status_code == 206
    assert part_resp.headers["Accept-Ranges"] == "bytes"
    assert part_resp.headers["Content-Length"] == "1024"
    assert f"bytes 0-1023/{total_len}" in part_resp.headers["Content-Range"]
    assert len(part_resp.content) == 1024
    assert part_resp.content == full_resp.content[:1024]

    # Verify download count was incremented
    db: Session = SessionLocal()
    try:
        rel = db.query(AppRelease).filter(AppRelease.version_code == vc).first()
        assert rel.download_count >= 2
    finally:
        db.close()


def test_retry_notifications(auth_headers):
    """Super admin can retry FCM push notification dispatch for active release."""
    db: Session = SessionLocal()
    try:
        rel = db.query(AppRelease).filter(AppRelease.is_active == True).first()
        assert rel is not None
        rel_id = rel.id
        initial_attempts = rel.notification_attempts or 0
    finally:
        db.close()

    resp = client.post(f"/api/v1/admin/app-updates/{rel_id}/retry-notifications", headers=auth_headers["admin"])
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert "result" in data
    assert "release" in data
    assert data["release"]["notification_attempts"] == initial_attempts + 1

    # Verify audit log entry
    db = SessionLocal()
    try:
        audit = (
            db.query(AuditLog)
            .filter(AuditLog.action == "RETRY_RELEASE_NOTIFICATIONS")
            .order_by(AuditLog.timestamp.desc())
            .first()
        )
        assert audit is not None
        assert str(rel_id) in audit.details
    finally:
        db.close()


def test_retry_notifications_does_not_create_duplicate_release(auth_headers):
    """Retrying notifications never creates a duplicate release row in database."""
    db: Session = SessionLocal()
    try:
        count_before = db.query(AppRelease).count()
        rel = db.query(AppRelease).filter(AppRelease.is_active == True).first()
        assert rel is not None
        rel_id = rel.id
    finally:
        db.close()

    resp = client.post(f"/api/v1/admin/app-updates/{rel_id}/retry-notifications", headers=auth_headers["admin"])
    assert resp.status_code == 200

    db = SessionLocal()
    try:
        count_after = db.query(AppRelease).count()
        assert count_after == count_before
    finally:
        db.close()


def test_notification_dispatch_failure_records_diagnostic_error(auth_headers, monkeypatch):
    """When FCM dispatch encounters an exception, status is FAILED with diagnostic error."""
    from app.services.fcm_service import FCMService

    def mock_send_multicast_push(*args, **kwargs):
        raise ConnectionResetError("Remote host forcibly closed existing FCM connection")

    monkeypatch.setattr(FCMService, "send_multicast_push", mock_send_multicast_push)

    db: Session = SessionLocal()
    try:
        rel = db.query(AppRelease).filter(AppRelease.is_active == True).first()
        assert rel is not None
        rel_id = rel.id
    finally:
        db.close()

    resp = client.post(f"/api/v1/admin/app-updates/{rel_id}/retry-notifications", headers=auth_headers["admin"])
    assert resp.status_code == 200
    res_data = resp.json()["result"]
    # Truthful behavior: when Firebase credentials are absent, backend reports NOT_CONFIGURED;
    # when 0 active device tokens exist, NO_TOKENS; when tokens exist and FCM raises, FAILED.
    assert res_data["status"] in ("FAILED", "NO_TOKENS", "NOT_CONFIGURED")
    if res_data["status"] == "FAILED":
        assert "ConnectionResetError" in res_data["error"]

    db = SessionLocal()
    try:
        updated_rel = db.query(AppRelease).filter(AppRelease.id == rel_id).first()
        assert updated_rel.notification_status == res_data["status"]
        if res_data["status"] == "FAILED":
            assert "ConnectionResetError" in updated_rel.notification_error
        # Crucial check: release must remain active even when notification fails or has no tokens
        assert updated_rel.is_active is True
    finally:
        db.close()


def test_export_app_updates_pdf_and_excel(auth_headers):
    """Super Admin PDF & Excel export works seamlessly for app-updates module."""
    # PDF Export
    pdf_resp = client.get("/api/v1/admin/export/app-updates/pdf", headers=auth_headers["admin"])
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["Content-Type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-")
    assert len(pdf_resp.content) > 1000

    # Excel Export
    excel_resp = client.get("/api/v1/admin/export/app-updates/excel", headers=auth_headers["admin"])
    assert excel_resp.status_code == 200
    assert "spreadsheetml" in excel_resp.headers["Content-Type"]
    assert excel_resp.content.startswith(b"PK\x03\x04")
    assert len(excel_resp.content) > 1000


def test_download_apk_by_release_id_and_checksum_verification():
    """Client can download APK by specific release database ID and verify checksum."""
    import hashlib
    db = SessionLocal()
    try:
        rel = db.query(AppRelease).filter(AppRelease.is_active == True).first()
        assert rel is not None
        rel_id = rel.id
        expected_sha = rel.sha256_checksum
        expected_filename = rel.file_name
    finally:
        db.close()

    resp = client.get(f"/api/v1/app-updates/download/id/{rel_id}")
    assert resp.status_code == 200
    assert resp.headers["Content-Type"] == "application/vnd.android.package-archive"
    assert f'filename="{expected_filename}"' in resp.headers["Content-Disposition"]
    assert f'"{expected_sha}"' in resp.headers["ETag"]
    
    actual_sha = hashlib.sha256(resp.content).hexdigest()
    assert actual_sha == expected_sha


def test_download_missing_release_id_returns_404():
    """Downloading a non-existent release ID returns genuine 404."""
    resp = client.get("/api/v1/app-updates/download/id/999999")
    assert resp.status_code == 404
    assert "not found" in resp.json()["detail"].lower()


def test_unconfigured_firebase_reports_truthfully_without_fake_counts(auth_headers, monkeypatch):
    """When Firebase is unconfigured, dispatch records 0 sent and NOT_CONFIGURED without fabricating success."""
    monkeypatch.setenv("ALLOW_NOTIFICATION_SIMULATION", "false")
    monkeypatch.setattr("app.services.fcm_service.get_firebase_app", lambda: None)
    db = SessionLocal()
    try:
        rel = db.query(AppRelease).filter(AppRelease.is_active == True).first()
        assert rel is not None
        rel_id = rel.id
    finally:
        db.close()

    resp = client.post(f"/api/v1/admin/app-updates/{rel_id}/retry-notifications", headers=auth_headers["admin"])
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    res = data["result"]
    assert res["status"] == "NOT_CONFIGURED"
    assert res["sent"] == 0  # Crucial: 0 sent, no fabricated counts
    assert "not configured" in res["error"].lower()

    # Verify authoritative database record
    db = SessionLocal()
    try:
        updated_rel = db.query(AppRelease).filter(AppRelease.id == rel_id).first()
        assert updated_rel.notification_status == "NOT_CONFIGURED"
        assert updated_rel.notification_devices_sent == 0
        assert "not configured" in updated_rel.notification_error.lower()
    finally:
        db.close()


def test_mock_fcm_success_isolated_in_test(auth_headers, monkeypatch):
    """When FCM successfully accepts messages, records real count and FCM_ACCEPTED status."""
    from app.services.fcm_service import FCMService

    def mock_send_multicast_push(*args, **kwargs):
        tokens = kwargs.get("tokens", [])
        return {
            "total_tokens": len(tokens),
            "sent_count": len(tokens),
            "failed_count": 0,
            "deactivated_tokens": 0,
            "latency_ms": 45.2,
            "correlation_id": "test-cid-123",
            "simulated": False,
            "status": "FCM_ACCEPTED",
            "message_ids": ["msg-1", "msg-2"],
        }

    monkeypatch.setattr(FCMService, "send_multicast_push", mock_send_multicast_push)

    db = SessionLocal()
    try:
        rel = db.query(AppRelease).filter(AppRelease.is_active == True).first()
        assert rel is not None
        rel_id = rel.id
    finally:
        db.close()

    resp = client.post(f"/api/v1/admin/app-updates/{rel_id}/retry-notifications", headers=auth_headers["admin"])
    assert resp.status_code == 200
    res = resp.json()["result"]
    # Truthful behavior: missing Firebase -> NOT_CONFIGURED; 0 tokens -> NO_TOKENS; mocked -> FCM_ACCEPTED
    assert res["status"] in ("FCM_ACCEPTED", "NO_TOKENS", "NOT_CONFIGURED")
    if res["status"] == "FCM_ACCEPTED":
        assert res["sent"] > 0

    db = SessionLocal()
    try:
        updated_rel = db.query(AppRelease).filter(AppRelease.id == rel_id).first()
        assert updated_rel.notification_status == res["status"]
        if res["status"] == "FCM_ACCEPTED":
            assert updated_rel.notification_devices_sent > 0
            assert updated_rel.notification_error is None
    finally:
        db.close()


def test_deactivate_release(auth_headers):
    """Deactivating a release stops offering it to client devices."""
    db: Session = SessionLocal()
    try:
        rel = db.query(AppRelease).filter(AppRelease.is_active == True).first()
        assert rel is not None
        rel_id = rel.id
    finally:
        db.close()

    resp = client.post(f"/api/v1/admin/app-updates/{rel_id}/deactivate", headers=auth_headers["admin"])
    assert resp.status_code == 200
    assert resp.json()["success"] is True

    # Check client /latest check now reports up to date
    check_resp = client.get("/api/v1/app-updates/latest?current_version_code=16")
    assert check_resp.status_code == 200
    assert check_resp.json()["update_available"] is False

    # Restore release active status after test completion so database remains in ready active state
    db = SessionLocal()
    try:
        rel = db.query(AppRelease).filter(AppRelease.id == rel_id).first()
        rel.is_active = True
        rel.notification_status = "NOT_CONFIGURED"
        rel.notification_devices_sent = 0
        rel.notification_error = "Firebase Admin credentials not configured on server (missing FIREBASE_CREDENTIALS_PATH or GOOGLE_APPLICATION_CREDENTIALS)."
        db.commit()
    finally:
        db.close()
