"""WP-09: Security audit tests (RBAC permission matrix, auth flows, unique importer passwords)."""
import csv
from pathlib import Path
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.user import User, UserRole
from app.services.college_importer import _generate_temp_password

client = TestClient(app)


def _role_headers(role: UserRole):
    db = SessionLocal()
    try:
        u = db.query(User).filter(User.role == role).first()
        assert u is not None, f"Missing synthetic user for {role}"
        return {"Authorization": f"Bearer {create_access_token(str(u.id), role.value)}"}
    finally:
        db.close()


def test_rbac_permission_matrix():
    role_map = {
        "unauth": {},
        "student": _role_headers(UserRole.STUDENT),
        "faculty": _role_headers(UserRole.FACULTY),
        "hod": _role_headers(UserRole.HOD),
        "principal": _role_headers(UserRole.PRINCIPAL),
        "admin": _role_headers(UserRole.ADMIN),
    }

    checks = [
        ("GET", "/api/v1/admin/students?skip=0&limit=5", {
            "unauth": (401, 403), "student": (403,), "faculty": (403,), "hod": (403,), "principal": (403,), "admin": (200,),
        }),
        ("GET", "/api/v1/principal/dashboard", {
            "unauth": (401, 403), "student": (403,), "faculty": (403,), "hod": (403,), "principal": (200,), "admin": (200, 403),
        }),
        ("GET", "/api/v1/hod/dashboard", {
            "unauth": (401, 403), "student": (403,), "faculty": (403,), "hod": (200,), "principal": (403,), "admin": (200, 403),
        }),
        ("GET", "/api/v1/faculty/sessions/active", {
            "unauth": (401, 403), "student": (403,), "faculty": (200,), "hod": (200, 400, 403), "principal": (400, 403), "admin": (200, 400, 403),
        }),
        ("GET", "/api/v1/student/me", {
            "unauth": (401, 403), "student": (200,), "faculty": (403,), "hod": (403,), "principal": (403,), "admin": (200, 403),
        }),
    ]

    matrix_rows = [["method", "endpoint", "role", "status_code", "expected", "result"]]
    for method, path, expected_by_role in checks:
        for role_name, hdrs in role_map.items():
            r = client.request(method, path, headers=hdrs)
            allowed = expected_by_role[role_name]
            ok = r.status_code in allowed
            matrix_rows.append([method, path, role_name, r.status_code, "/".join(map(str, allowed)), "PASS" if ok else "FAIL"])
            assert ok, f"{method} {path} as {role_name} returned {r.status_code}, expected {allowed}"

    out = Path(__file__).resolve().parents[1] / "audit_report_v2/permission-matrix.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(matrix_rows)


def test_auth_login_invalid_password_rejected():
    r = client.post("/api/v1/auth/login", json={"username": "admin", "password": "WrongPassword!999"})
    assert r.status_code == 401


def test_college_importer_generates_unique_temp_passwords():
    pw1 = _generate_temp_password()
    pw2 = _generate_temp_password()
    assert pw1 != pw2
    assert len(pw1) >= 16 and len(pw2) >= 16
    assert pw1 not in ("faculty123", "student123")
    assert pw2 not in ("faculty123", "student123")
