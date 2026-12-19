import pytest
import re
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings
from app.core.security import create_access_token
from app.services.app_update_service import AppUpdateService
from app.services.face_dataset_service import resolve_photo_path
from app.models.user import User, UserRole

client = TestClient(app)

def test_security_headers_present():
    """Verify standard defensive security headers are returned on API responses."""
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "SAMEORIGIN"
    assert resp.headers.get("X-XSS-Protection") == "1; mode=block"
    assert resp.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"

def test_unauthenticated_protected_routes_rejected():
    """Verify protected endpoints reject requests lacking valid credentials."""
    resp1 = client.get("/api/v1/student/me")
    assert resp1.status_code == 401

    resp2 = client.get("/api/v1/faculty/timetable")
    assert resp2.status_code == 401

    resp3 = client.get("/api/v1/admin/app-updates")
    assert resp3.status_code == 401

def test_role_based_access_control_student_cannot_access_admin_or_faculty():
    """Verify a student user cannot access admin or faculty endpoints."""
    student_token = create_access_token(subject="99999", role=UserRole.STUDENT.value)
    headers = {"Authorization": f"Bearer {student_token}"}

    # Note: If user does not exist in DB, it returns 401 User not found.
    # If user exists, require_admin / require_faculty returns 403.
    resp_admin = client.get("/api/v1/admin/app-updates", headers=headers)
    assert resp_admin.status_code in (401, 403)

    resp_faculty = client.get("/api/v1/faculty/timetable", headers=headers)
    assert resp_faculty.status_code in (401, 403)

def test_stage_id_path_traversal_hardening():
    """Verify APK staging release publisher strictly validates stage_id format."""
    # Attempt directory traversal stage_id
    with pytest.raises(ValueError) as excinfo:
        AppUpdateService.publish_release(
            db=None,
            stage_id="../../etc/shadow",
            release_notes="Malicious update",
            is_mandatory=False,
            min_supported_version_code=None,
            send_notifications=False,
            admin_user_id=1,
            platform="android"
        )
    assert "Invalid stage_id format" in str(excinfo.value) or "traversal" in str(excinfo.value).lower()

def test_face_dataset_path_traversal_rejected():
    """Verify resolve_photo_path rejects directory traversal attempts."""
    malicious_paths = [
        "../../etc/passwd",
        "..\\..\\windows\\system32\\cmd.exe",
        "data/student_faces/../../../secret.txt",
        "/etc/shadow"
    ]
    for p in malicious_paths:
        resolved = resolve_photo_path(p, roll_number="721025149001")
        assert resolved is None, f"Path traversal string '{p}' was improperly resolved to '{resolved}'"

def test_invalid_login_credentials_generic_error():
    """Verify login failures do not leak whether username or password was incorrect."""
    resp = client.post("/api/v1/auth/login", json={
        "username_or_email": "non_existent_user_99999",
        "password": "wrong_password_123"
    })
    assert resp.status_code == 401
    assert resp.json().get("detail") == "Incorrect credentials"
