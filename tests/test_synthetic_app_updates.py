import io
import zipfile
from unittest.mock import patch
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.user import User, UserRole
from app.services.apk_parser_service import APKParserService

client = TestClient(app)


def _make_synthetic_apk_bytes() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("AndroidManifest.xml", "<manifest package='com.aifaceattendance.mobile_app'/>")
        zf.writestr("classes.dex", b"dex\n035\x00synthetic")
    return buf.getvalue()


def test_synthetic_apk_upload_publish_and_latest_check():
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.role == UserRole.ADMIN).first()
        student = db.query(User).filter(User.role == UserRole.STUDENT).first()
        assert admin is not None and student is not None
        admin_headers = {"Authorization": f"Bearer {create_access_token(str(admin.id), 'admin')}"}
        student_headers = {"Authorization": f"Bearer {create_access_token(str(student.id), 'student')}"}
    finally:
        db.close()

    # Non-admin must be forbidden
    assert client.get("/api/v1/admin/app-updates", headers=student_headers).status_code == 403

    apk_bytes = _make_synthetic_apk_bytes()
    fake_meta = {
        "valid": True,
        "package_name": "com.aifaceattendance.mobile_app",
        "version_name": "2.2.99",
        "version_code": 999,
        "min_sdk_version": 24,
        "target_sdk_version": 36,
        "sha256_checksum": "a" * 64,
        "file_size_bytes": len(apk_bytes),
        "signer_certificate_digest": "b" * 64,
        "signer_dn": "CN=SyntheticTest",
    }

    from app.models.app_release import AppRelease
    pub_id = None
    try:
        with patch.object(APKParserService, "inspect_apk", return_value=fake_meta):
            up = client.post(
                "/api/v1/admin/app-updates/upload",
                headers=admin_headers,
                files={"file": ("synthetic-v2.2.99.apk", apk_bytes, "application/vnd.android.package-archive")},
            )
            assert up.status_code == 200, up.text
            stage_id = up.json()["stage_id"]

            pub = client.post(
                "/api/v1/admin/app-updates/publish",
                headers=admin_headers,
                json={
                    "stage_id": stage_id,
                    "release_notes": "Synthetic APK verification release",
                    "is_mandatory": False,
                    "min_supported_version_code": 1,
                    "send_notifications": False,
                    "platform": "android",
                },
            )
            assert pub.status_code == 200, pub.text
            assert pub.json()["success"] is True
            pub_id = pub.json()["release"]["id"]

        latest = client.get("/api/v1/app-updates/latest?current_version_code=41&platform=android")
        assert latest.status_code == 200
        data = latest.json()
        assert data["update_available"] is True
        assert data["version_code"] == 999
        assert data["version_name"] == "2.2.99"
    finally:
        if pub_id is not None:
            db = SessionLocal()
            try:
                db.query(AppRelease).filter(AppRelease.id == pub_id).delete()
                db.commit()
            finally:
                db.close()
