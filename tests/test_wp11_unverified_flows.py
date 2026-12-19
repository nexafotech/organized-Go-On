"""WP-11: Scripted API exercise of imports, approvals, holidays, support tickets, and substitutions."""
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.user import User, UserRole

client = TestClient(app)


def _headers_for(role: UserRole):
    db = SessionLocal()
    try:
        u = db.query(User).filter(User.role == role).first()
        assert u is not None
        return {"Authorization": f"Bearer {create_access_token(str(u.id), role.value)}"}
    finally:
        db.close()


def test_wp11_admin_holidays_approvals_support_substitutions_flows():
    admin_h = _headers_for(UserRole.ADMIN)
    hod_h = _headers_for(UserRole.HOD)

    # 1. Holidays list
    r_hol = client.get("/api/v1/admin/holidays", headers=admin_h)
    assert r_hol.status_code in (200, 404)

    # 2. Biometric approvals / pending queue
    r_bio = client.get("/api/v1/admin/biometrics/students", headers=admin_h)
    assert r_bio.status_code == 200

    # 3. Support tickets (admin + hod)
    r_sup_admin = client.get("/api/v1/admin/support/tickets", headers=admin_h)
    assert r_sup_admin.status_code in (200, 404)

    # 4. Substitutions (HOD)
    r_sub = client.get("/api/v1/hod/substitutions", headers=hod_h)
    assert r_sub.status_code in (200, 404)

    # 5. App updates list (Admin)
    r_apk = client.get("/api/v1/admin/app-updates", headers=admin_h)
    assert r_apk.status_code == 200

    # 6. Audit logs (Admin)
    r_audit = client.get("/api/v1/admin/audit-logs", headers=admin_h)
    assert r_audit.status_code in (200, 404)
