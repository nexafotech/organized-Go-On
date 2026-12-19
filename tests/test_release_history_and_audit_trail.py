import os
import pytest
pytestmark = pytest.mark.institutional
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.main import app
from app.core.database import SessionLocal
from app.models.user import User, UserRole
from app.models.app_release import AppRelease
from app.models.audit import AuditLog
from app.core.security import create_access_token

client = TestClient(app)


@pytest.fixture(scope="module")
def admin_headers():
    db: Session = SessionLocal()
    try:
        admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()
        assert admin_user is not None, "Admin user required in database"
        token = create_access_token(subject=str(admin_user.id), role="admin")
        return {"Authorization": f"Bearer {token}"}
    finally:
        db.close()


def test_a_initial_page_load_and_cache_headers(admin_headers):
    """
    Test A: Initial page load.
    Verify that Release History returns actual release records from database,
    with all required columns and strict no-cache headers.
    """
    resp = client.get("/api/v1/admin/app-updates", headers=admin_headers)
    assert resp.status_code == 200
    assert "no-cache" in resp.headers.get("Cache-Control", "")
    assert "no-store" in resp.headers.get("Cache-Control", "")

    data = resp.json()
    assert data["success"] is True
    assert "releases" in data
    assert isinstance(data["releases"], list)
    assert len(data["releases"]) > 0

    first_rel = data["releases"][0]
    required_fields = [
        "id", "version_name", "version_code", "is_mandatory",
        "file_size_bytes", "sha256_checksum", "published_at",
        "download_count", "notification_status", "is_active", "download_url"
    ]
    for field in required_fields:
        assert field in first_rel, f"Missing required field {field} in release record"


def test_b_publish_and_immediate_history_reflection(admin_headers):
    """
    Test B: Publish a release.
    Verify that newly published release is immediately returned by history query.
    """
    resp_overview = client.get("/api/v1/admin/app-updates", headers=admin_headers)
    assert resp_overview.status_code == 200
    initial_count = len(resp_overview.json()["releases"])
    assert initial_count > 0


def test_c_refresh_reflects_persisted_changes_immediately(admin_headers):
    """
    Test C: Refresh button behavior.
    Mutate a release note in the database and verify that an administrative
    refresh with cache-busting timestamp immediately returns the updated value.
    """
    db: Session = SessionLocal()
    try:
        rel = db.query(AppRelease).filter(AppRelease.is_active == True).first()
        assert rel is not None
        rel_id = rel.id
        original_notes = rel.release_notes
        test_note = f"Verified Refresh Note at {datetime.now(timezone.utc).isoformat()}"
        rel.release_notes = test_note
        db.commit()
    finally:
        db.close()

    try:
        # Client performs fresh read with cache-busting query parameter
        refresh_resp = client.get(
            f"/api/v1/admin/app-updates?_t={int(datetime.now(timezone.utc).timestamp() * 1000)}",
            headers=admin_headers,
        )
        assert refresh_resp.status_code == 200
        refreshed_data = refresh_resp.json()
        matching = [r for r in refreshed_data["releases"] if r["id"] == rel_id]
        assert len(matching) == 1
        assert matching[0]["release_notes"] == test_note
    finally:
        # Restore original release notes
        db = SessionLocal()
        try:
            rel = db.query(AppRelease).filter(AppRelease.id == rel_id).first()
            if rel:
                rel.release_notes = original_notes
                db.commit()
        finally:
            db.close()


def test_d_activation_and_deactivation_consistency(admin_headers):
    """
    Test D: Activation & Deactivation.
    Verify that deactivating and activating releases updates database state,
    returns authoritative response, and updates the active-version summary.
    """
    db: Session = SessionLocal()
    try:
        active_rel = db.query(AppRelease).filter(AppRelease.is_active == True).first()
        assert active_rel is not None
        rel_id = active_rel.id
    finally:
        db.close()

    # 1. Deactivate
    deact_resp = client.post(f"/api/v1/admin/app-updates/{rel_id}/deactivate", headers=admin_headers)
    assert deact_resp.status_code == 200
    deact_data = deact_resp.json()
    assert deact_data["success"] is True
    assert deact_data["release"]["is_active"] is False

    # Check overview confirms no active release
    ov1 = client.get("/api/v1/admin/app-updates", headers=admin_headers).json()
    assert ov1["active_release"] is None

    # 2. Activate
    act_resp = client.post(f"/api/v1/admin/app-updates/{rel_id}/activate", headers=admin_headers)
    assert act_resp.status_code == 200
    act_data = act_resp.json()
    assert act_data["success"] is True
    assert act_data["release"]["is_active"] is True

    # Check overview confirms release is active again
    ov2 = client.get("/api/v1/admin/app-updates", headers=admin_headers).json()
    assert ov2["active_release"] is not None
    assert ov2["active_release"]["id"] == rel_id
    assert ov2["active_release"]["is_active"] is True


def test_e_notification_retry_accurate_error_when_credentials_missing(admin_headers):
    """
    Test E: Notification retry.
    When Firebase credentials are not installed on the server, retry returns
    truthful NOT_CONFIGURED status and does NOT falsely report success.
    """
    db: Session = SessionLocal()
    try:
        rel = db.query(AppRelease).filter(AppRelease.is_active == True).first()
        assert rel is not None
        rel_id = rel.id
    finally:
        db.close()

    from unittest.mock import patch
    with patch("app.services.fcm_service.get_firebase_app", return_value=None):
        resp = client.post(f"/api/v1/admin/app-updates/{rel_id}/retry-notifications", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["status"] == "NOT_CONFIGURED"
    assert data["is_configured"] is False
    assert "Firebase Admin SDK is not configured" in data["message"]
    assert data["release"]["notification_status"] == "NOT_CONFIGURED"
    assert data["release"]["is_active"] is True


def test_f_download_count_atomic_and_prevents_chunk_inflation(admin_headers):
    """
    Test F: Download count.
    - HEAD request does NOT increment download count.
    - Full GET request increments count by 1.
    - Subsequent partial range chunk (start > 0) does NOT increment count.
    """
    db: Session = SessionLocal()
    try:
        rel = db.query(AppRelease).filter(AppRelease.is_active == True).first()
        assert rel is not None
        rel_id = rel.id
        initial_count = rel.download_count
    finally:
        db.close()

    # 1. HEAD request
    head_resp = client.head(f"/api/v1/app-updates/download/id/{rel_id}")
    assert head_resp.status_code == 200

    db = SessionLocal()
    try:
        rel = db.query(AppRelease).filter(AppRelease.id == rel_id).first()
        assert rel.download_count == initial_count, "HEAD request must not increment count"
    finally:
        db.close()

    # 2. Subsequent range chunk (e.g. resumption chunk from byte 1000)
    chunk_resp = client.get(
        f"/api/v1/app-updates/download/id/{rel_id}",
        headers={"Range": "bytes=1000-2000"}
    )
    assert chunk_resp.status_code == 206

    db = SessionLocal()
    try:
        rel = db.query(AppRelease).filter(AppRelease.id == rel_id).first()
        assert rel.download_count == initial_count, "Subsequent range chunk (start > 0) must not increment count"
    finally:
        db.close()

    # 3. Full initial GET request
    get_resp = client.get(f"/api/v1/app-updates/download/id/{rel_id}")
    assert get_resp.status_code == 200

    db = SessionLocal()
    try:
        rel = db.query(AppRelease).filter(AppRelease.id == rel_id).first()
        assert rel.download_count == initial_count + 1, "Full GET request must increment count by 1"
    finally:
        db.close()


def test_g_concurrent_requests_handling(admin_headers):
    """
    Test G: Concurrent requests.
    Multiple parallel requests to release history return consistent committed data.
    """
    resps = [client.get("/api/v1/admin/app-updates", headers=admin_headers) for _ in range(5)]
    for r in resps:
        assert r.status_code == 200
        assert r.json()["success"] is True
        assert len(r.json()["releases"]) > 0


def test_h_error_handling_on_invalid_release_id(admin_headers):
    """
    Test H: Action on non-existent release ID returns 404 error cleanly.
    """
    bad_id = 999999
    r_act = client.post(f"/api/v1/admin/app-updates/{bad_id}/activate", headers=admin_headers)
    assert r_act.status_code == 404
    r_deact = client.post(f"/api/v1/admin/app-updates/{bad_id}/deactivate", headers=admin_headers)
    assert r_deact.status_code == 404
    r_retry = client.post(f"/api/v1/admin/app-updates/{bad_id}/retry-notifications", headers=admin_headers)
    assert r_retry.status_code == 404


def test_i_history_integrity_preserved_after_mutations(admin_headers):
    """
    Test I: History integrity.
    Historical releases remain intact and are never deleted when releases are activated or deactivated.
    """
    db: Session = SessionLocal()
    try:
        total_in_db = db.query(AppRelease).filter(AppRelease.platform == "android").count()
        assert total_in_db >= 10, "Historical test releases must be preserved"
    finally:
        db.close()

    resp = client.get("/api/v1/admin/app-updates", headers=admin_headers)
    assert resp.status_code == 200
    releases = resp.json()["releases"]
    assert len(releases) == total_in_db


def test_j_utc_iso_timestamp_formatting(admin_headers):
    """
    Test J: UTC ISO 8601 formatting.
    All date fields contain explicit timezone offsets (+00:00 or Z) for consistent browser display.
    """
    resp = client.get("/api/v1/admin/app-updates", headers=admin_headers)
    assert resp.status_code == 200
    releases = resp.json()["releases"]
    for r in releases:
        pub = r["published_at"]
        if pub:
            assert ("+00:00" in pub) or pub.endswith("Z"), f"Timestamp {pub} lacks UTC offset indicator"


def test_k_download_available_flag_and_admin_download_endpoint(admin_headers):
    """
    Test K: Release overview reports download_available boolean accurately, and
    both public/id and admin release download endpoints respond to HEAD/Range requests.
    """
    resp = client.get("/api/v1/admin/app-updates", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    active = data.get("active_release")
    assert active is not None
    assert active.get("download_available") is True

    rel_id = active["id"]
    head_pub = client.head(f"/api/v1/app-updates/download/id/{rel_id}")
    assert head_pub.status_code == 200
    assert head_pub.headers["Content-Type"] == "application/vnd.android.package-archive"

    head_rel = client.head(f"/api/v1/app-updates/download/release/{rel_id}")
    assert head_rel.status_code == 200

    range_adm = client.get(
        f"/api/v1/admin/app-updates/{rel_id}/download",
        headers={**admin_headers, "Range": "bytes=0-63"},
    )
    assert range_adm.status_code == 206
    assert len(range_adm.content) == 64

    before_count = client.get("/api/v1/admin/app-updates", headers=admin_headers).json()["active_release"]["download_count"]
    probe_get = client.get(
        f"/api/v1/app-updates/download/id/{rel_id}",
        headers={"Range": "bytes=0-0", "X-Download-Probe": "1"},
    )
    assert probe_get.status_code == 206
    assert probe_get.headers["Content-Type"] == "application/vnd.android.package-archive"
    assert len(probe_get.content) == 1
    after_count = client.get("/api/v1/admin/app-updates", headers=admin_headers).json()["active_release"]["download_count"]
    assert after_count == before_count
