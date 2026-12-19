import io
import warnings
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.core.database import SessionLocal
from app.models.user import User, UserRole
from app.models.app_release import AppRelease
from app.api.admin_export import SUPPORTED_PAGES
from app.services.admin_export_service import build_export_payload, render_admin_pdf, render_admin_excel


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


@pytest.fixture(scope="module")
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="module")
def admin_token(db):
    from app.core.security import create_access_token
    admin_user = db.query(User).filter(
        User.role == UserRole.ADMIN,
        User.is_active == True,
        User.is_deleted == False,
    ).first()
    assert admin_user is not None, "Active admin user required for health/export tests"
    return create_access_token(subject=str(admin_user.id), role="admin")


def test_openapi_schema_generation_clean():
    """Verify that OpenAPI schema generates without any errors or duplicate operation ID warnings."""
    with warnings.catch_warnings(record=True) as recorded_warnings:
        warnings.simplefilter("always")
        schema = app.openapi()
        assert schema is not None, "OpenAPI schema must not be None"
        assert schema.get("info", {}).get("title") == "Go-On Attendance System"
        paths = schema.get("paths", {})
        assert len(paths) >= 170, f"Expected at least 170 paths, found {len(paths)}"

        # Check for duplicate operation IDs
        dup_warnings = [
            w for w in recorded_warnings
            if "Duplicate Operation ID" in str(w.message)
        ]
        assert len(dup_warnings) == 0, f"Found duplicate operation ID warnings: {dup_warnings}"


def test_docs_and_openapi_endpoints(client):
    """Verify HTTP GET /docs, /api/v1/openapi.json, and /openapi.json return 200 OK."""
    docs_res = client.get("/docs")
    assert docs_res.status_code == 200
    assert "SwaggerUIBundle" in docs_res.text

    # Both versioned and root OpenAPI endpoints must return 200 OK
    for path in ["/api/v1/openapi.json", "/openapi.json"]:
        res = client.get(path)
        assert res.status_code == 200
        data = res.json()
        assert data["openapi"].startswith("3.")
        assert "/api/v1/admin/dashboard-stats" in data["paths"]
        assert "/api/v1/admin/export/{page}/{fmt}" in data["paths"]


def test_dashboard_stats_endpoint(client, admin_token):
    """Verify that /api/v1/admin/dashboard-stats returns real database metrics without failures."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    res = client.get("/api/v1/admin/dashboard-stats", headers=headers)
    assert res.status_code == 200, f"Dashboard stats failed: {res.text}"
    stats = res.json()

    # Verify all 8 Master KPI fields exist and are non-negative integers
    kpis = [
        "total_students",
        "total_faculty",
        "total_classes",
        "total_subjects",
        "total_timetable_entries",
        "today_sessions",
        "today_attendance",
        "biometric_enrolled",
    ]
    for kpi in kpis:
        assert kpi in stats, f"Missing KPI field: {kpi}"
        assert isinstance(stats[kpi], int), f"KPI {kpi} must be integer, got {type(stats[kpi])}"
        assert stats[kpi] >= 0, f"KPI {kpi} cannot be negative: {stats[kpi]}"

    # Verify recent audit logs list
    assert "recent_audit" in stats
    assert isinstance(stats["recent_audit"], list)
    if stats["recent_audit"]:
        audit = stats["recent_audit"][0]
        assert "action" in audit
        assert "actor" in audit
        assert "timestamp" in audit


def test_export_super_admin_endpoints(client, admin_token):
    """Verify export endpoints across various page names and aliases for both PDF and Excel."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    test_cases = [
        ("dashboard", "pdf"),
        ("dashboard", "excel"),
        ("assignments", "pdf"),
        ("assignments", "excel"),
        ("faculty-assignments", "pdf"),
        ("faculty-subject-assignments", "excel"),
        ("advisors", "pdf"),
        ("students", "excel"),
        ("faculty", "pdf"),
        ("attendance", "excel"),
        ("app-updates", "pdf"),
    ]

    for page, fmt in test_cases:
        res = client.get(f"/api/v1/admin/export/{page}/{fmt}", headers=headers)
        assert res.status_code == 200, f"Export failed for {page}/{fmt}: {res.status_code} - {res.text}"
        if fmt == "pdf":
            assert res.content.startswith(b"%PDF"), f"Expected PDF magic header for {page}"
        else:
            assert res.content.startswith(b"PK\x03\x04"), f"Expected XLSX ZIP magic header for {page}"


def test_apk_download_endpoints(client, db):
    """Verify APK download endpoint with both GET and HEAD methods."""
    active = db.query(AppRelease).filter(AppRelease.is_active == True, AppRelease.platform == "android").first()
    if not active:
        pytest.skip("No active release found in database for download test")

    # Test HEAD request on download/id/{id}
    head_res = client.head(f"/api/v1/app-updates/download/id/{active.id}")
    assert head_res.status_code == 200
    assert head_res.headers.get("content-type") == "application/vnd.android.package-archive"
    assert "content-length" in head_res.headers
    assert head_res.headers.get("accept-ranges") == "bytes"

    # Test GET request on download/id/{id}
    get_res = client.get(f"/api/v1/app-updates/download/id/{active.id}")
    assert get_res.status_code == 200
    assert get_res.headers.get("content-type") == "application/vnd.android.package-archive"
    assert len(get_res.content) > 1000000  # Multi-megabyte APK file
