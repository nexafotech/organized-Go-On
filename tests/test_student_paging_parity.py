"""WP-08: Server-side student paging parity & export UX contract tests."""
from pathlib import Path
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.user import User, UserRole

client = TestClient(app)


def _admin_headers():
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.role == UserRole.ADMIN).first()
        assert admin is not None
        return {"Authorization": f"Bearer {create_access_token(str(admin.id), 'admin')}"}
    finally:
        db.close()


def test_admin_students_server_paging_parity():
    headers = _admin_headers()
    r_all = client.get("/api/v1/admin/students", headers=headers)
    assert r_all.status_code == 200
    all_items = r_all.json()
    assert int(r_all.headers["X-Total-Count"]) == len(all_items)

    # Paged slices must partition the full set cleanly without overlap
    r_p1 = client.get("/api/v1/admin/students?skip=0&limit=3", headers=headers)
    r_p2 = client.get("/api/v1/admin/students?skip=3&limit=3", headers=headers)
    assert r_p1.status_code == 200 and r_p2.status_code == 200
    assert int(r_p1.headers["X-Total-Count"]) == len(all_items)
    assert int(r_p2.headers["X-Total-Count"]) == len(all_items)
    p1_ids = [s["id"] for s in r_p1.json()]
    p2_ids = [s["id"] for s in r_p2.json()]
    assert len(p1_ids) <= 3
    assert set(p1_ids).isdisjoint(set(p2_ids))
    assert p1_ids + p2_ids == [s["id"] for s in all_items[:6]]

    # Search filter parity
    r_search = client.get("/api/v1/admin/students?search=SYN001&skip=0&limit=50", headers=headers)
    assert r_search.status_code == 200
    assert int(r_search.headers["X-Total-Count"]) == len(r_search.json())
    assert any(s["roll_number"] == "SYN001" for s in r_search.json())


def test_admin_js_uses_server_paging_and_export_guard():
    js = (Path(__file__).resolve().parents[1] / "app/static/js/admin_app.js").read_text(encoding="utf-8")
    assert "params.set('skip'" in js
    assert "params.set('limit', String(studentPageSize))" in js
    assert "X-Total-Count" in js
    assert "_exportInFlight" in js
    assert "exportProgressBanner" in js
    assert "exportCancelBtn" in js
