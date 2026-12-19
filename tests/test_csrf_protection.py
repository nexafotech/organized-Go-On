"""Regression tests for SEC-010 (CSRF Origin Protection) and Set-Cookie security flags."""
import os
import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("ENVIRONMENT", "development")
os.environ.setdefault("SECRET_KEY", "pytest-csrf-secret-key-32-chars-minimum!")

from app.main import app


def test_cross_origin_cookie_write_blocked_403():
    """Cookie-authenticated POST from untrusted Origin must be rejected with HTTP 403."""
    client = TestClient(app)
    client.cookies.set("attendance_session", "dummy-cookie-value")
    r = client.post(
        "/api/v1/admin/classes",
        json={"name": "CSRF-TEST", "grade_level": "Year 1", "academic_year": "2026-2027"},
        headers={"Origin": "https://evil.example"},
    )
    assert r.status_code == 403
    assert "CSRF" in r.json().get("detail", "")


def test_null_origin_cookie_write_blocked_403():
    """Sandboxed iframe Origin: null cookie write must be rejected with HTTP 403."""
    client = TestClient(app)
    client.cookies.set("attendance_session", "dummy-cookie-value")
    r = client.post(
        "/api/v1/admin/classes",
        json={"name": "CSRF-NULL", "grade_level": "Year 1", "academic_year": "2026-2027"},
        headers={"Origin": "null"},
    )
    assert r.status_code == 403


def test_bearer_header_request_not_blocked_by_csrf():
    """Explicit Authorization: Bearer requests are immune to browser CSRF and bypass Origin reject."""
    client = TestClient(app)
    r = client.post(
        "/api/v1/admin/classes",
        json={"name": "BEARER-TEST", "grade_level": "Year 1", "academic_year": "2026-2027"},
        headers={"Origin": "https://evil.example", "Authorization": "Bearer invalid.jwt.token"},
    )
    # Should reach JWT auth (401), NOT CSRF (403)
    assert r.status_code == 401


def test_sec_fetch_site_cross_site_blocked_without_origin():
    """Even if Origin is stripped, Sec-Fetch-Site: cross-site with session cookie must return 403."""
    client = TestClient(app)
    client.cookies.set("attendance_session", "dummy-cookie-value")
    r = client.post(
        "/api/v1/admin/classes",
        json={"name": "CSRF-SFS", "grade_level": "Year 1", "academic_year": "2026-2027"},
        headers={"Sec-Fetch-Site": "cross-site"},
    )
    assert r.status_code == 403


def test_reverse_proxy_forwarded_origin_allowed():
    """Same-origin write behind reverse proxy (X-Forwarded-Host/Proto) passes CSRF and reaches auth."""
    client = TestClient(app)
    client.cookies.set("attendance_session", "dummy-cookie-value")
    r = client.post(
        "/api/v1/admin/classes",
        json={"name": "PROXY-OK", "grade_level": "Year 1", "academic_year": "2026-2027"},
        headers={
            "Origin": "https://portal.school.edu",
            "X-Forwarded-Host": "portal.school.edu",
            "X-Forwarded-Proto": "https",
        },
    )
    # Passes CSRF, fails only because cookie value is dummy (401)
    assert r.status_code == 401


def test_reverse_proxy_mismatched_proto_blocked_403():
    """HTTP origin spoofing HTTPS X-Forwarded-Proto must be rejected with 403."""
    client = TestClient(app)
    client.cookies.set("attendance_session", "dummy-cookie-value")
    r = client.post(
        "/api/v1/admin/classes",
        json={"name": "PROXY-BAD", "grade_level": "Year 1", "academic_year": "2026-2027"},
        headers={
            "Origin": "http://portal.school.edu",
            "X-Forwarded-Host": "portal.school.edu",
            "X-Forwarded-Proto": "https",
        },
    )
    assert r.status_code == 403


def test_csrf_trusted_origins_env_var_allowed(monkeypatch):
    """Explicit CSRF_TRUSTED_ORIGINS env var allows configured origin without hardcoding."""
    monkeypatch.setenv("CSRF_TRUSTED_ORIGINS", "https://custom-campus.example")
    client = TestClient(app)
    client.cookies.set("attendance_session", "dummy-cookie-value")
    r = client.post(
        "/api/v1/admin/classes",
        json={"name": "ENV-OK", "grade_level": "Year 1", "academic_year": "2026-2027"},
        headers={"Origin": "https://custom-campus.example"},
    )
    assert r.status_code == 401

