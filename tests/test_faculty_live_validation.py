"""Regression tests verifying /api/v1/auth/validate-identifier never enumerates accounts."""
import pytest
pytestmark = pytest.mark.institutional
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_validate_identifier_non_enumerating_across_roles():
    """Verify valid, invalid, student, and admin identifiers yield identical non-enumerating responses."""
    r_fac = client.post("/api/v1/auth/validate-identifier", json={"identifier": "fac01", "role": "FACULTY"})
    r_admin = client.post("/api/v1/auth/validate-identifier", json={"identifier": "admin", "role": "FACULTY"})
    r_stu_as_fac = client.post("/api/v1/auth/validate-identifier", json={"identifier": "721025149001", "role": "FACULTY"})
    r_unknown = client.post("/api/v1/auth/validate-identifier", json={"identifier": "nonexistent_faculty_xyz", "role": "FACULTY"})

    for res in (r_fac, r_admin, r_stu_as_fac, r_unknown):
        assert res.status_code == 200
        data = res.json()
        assert data["valid"] is True
        assert data["role"] == "FACULTY"
        assert data["message"] == "Proceed to sign in with your password"
        assert "hashed_password" not in data
        assert "id" not in data
        assert "session_token" not in data
        assert "Administrator" not in data["message"]

    assert r_fac.json() == r_admin.json() == r_stu_as_fac.json() == r_unknown.json()


def test_validate_identifier_student_non_enumerating():
    """Verify student role pre-validation also returns uniform non-enumerating output."""
    r_stu = client.post("/api/v1/auth/validate-identifier", json={"identifier": "721025149001", "role": "STUDENT"})
    r_missing = client.post("/api/v1/auth/validate-identifier", json={"identifier": "999999999999", "role": "STUDENT"})
    assert r_stu.status_code == 200 and r_missing.status_code == 200
    assert r_stu.json() == r_missing.json() == {
        "valid": True,
        "role": "STUDENT",
        "message": "Proceed to sign in with your password",
    }


def test_validate_empty_or_unsupported_identifier():
    """Verify empty identifier and unknown role return valid: False cleanly."""
    r_empty = client.post("/api/v1/auth/validate-identifier", json={"identifier": "   ", "role": "FACULTY"})
    assert r_empty.status_code == 200
    assert r_empty.json()["valid"] is False

    r_bad_role = client.post("/api/v1/auth/validate-identifier", json={"identifier": "fac01", "role": "SUPERUSER"})
    assert r_bad_role.status_code == 200
    assert r_bad_role.json()["valid"] is False
