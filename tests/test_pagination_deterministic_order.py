"""Pass 15 regression tests: deterministic pagination ORDER BY with unique tiebreaker.

Verifies that every paginated API query using OFFSET/LIMIT returns:
1. Identical ID sequence when slicing pages vs fetching the full unpaged result.
2. Zero duplicates and zero gaps across page boundaries.
3. Stable order on PostgreSQL even after updating a row (MVCC relocates updated
   heap tuples, exposing missing ORDER BY clauses immediately) and when rows
   share identical timestamps.
"""
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from sqlalchemy import func

from app.main import app
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.audit import AuditLog
from app.models.notification import NotificationLog
from app.models.student import Student
from app.models.user import Faculty, User, UserRole
from app.services.notification_service import NotificationService

client = TestClient(app)


def _headers_for_role(role: UserRole):
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.role == role).order_by(User.id.asc()).first()
        assert user is not None, f"Seed user for {role} missing"
        return user.id, {"Authorization": f"Bearer {create_access_token(str(user.id), role.value)}"}
    finally:
        db.close()


def _collect_paged_ids(path: str, headers: dict, page_size: int, key: str = "id", extra_params: str = ""):
    ids = []
    skip = 0
    while True:
        sep = "&" if extra_params else ""
        r = client.get(f"{path}?skip={skip}&limit={page_size}{sep}{extra_params}", headers=headers)
        assert r.status_code == 200, f"{path} failed: {r.status_code} {r.text}"
        batch = r.json()
        if not batch:
            break
        ids.extend(item[key] for item in batch)
        if len(batch) < page_size:
            break
        skip += page_size
    return ids


def test_admin_students_pagination_deterministic_after_update():
    """GET /api/v1/admin/students must stay strictly ordered by id asc even after MVCC updates on PostgreSQL."""
    _, hdr = _headers_for_role(UserRole.ADMIN)

    db = SessionLocal()
    try:
        first_stu = db.query(Student).filter(Student.is_deleted == False).order_by(Student.id.asc()).first()
        assert first_stu is not None
        orig_name = first_stu.full_name
        first_stu.full_name = f"{orig_name} "
        db.commit()
        first_stu.full_name = orig_name
        db.commit()
    finally:
        db.close()

    r_all = client.get("/api/v1/admin/students", headers=hdr)
    assert r_all.status_code == 200
    all_ids = [s["id"] for s in r_all.json()]
    assert len(all_ids) >= 3
    assert all_ids == sorted(all_ids), f"Expected ascending Student.id order, got {all_ids}"

    paged_ids = _collect_paged_ids("/api/v1/admin/students", hdr, page_size=2)
    assert paged_ids == all_ids, f"Pagination mismatch: paged={paged_ids} vs all={all_ids}"
    assert len(paged_ids) == len(set(paged_ids)), "Duplicate student IDs across pages"


def test_admin_faculty_pagination_deterministic_after_update():
    """GET /api/v1/admin/faculty must stay strictly ordered by id asc even after MVCC updates on PostgreSQL."""
    _, hdr = _headers_for_role(UserRole.ADMIN)

    db = SessionLocal()
    try:
        first_fac = db.query(Faculty).filter(Faculty.is_deleted == False).order_by(Faculty.id.asc()).first()
        assert first_fac is not None
        orig_name = first_fac.full_name
        first_fac.full_name = f"{orig_name} "
        db.commit()
        first_fac.full_name = orig_name
        db.commit()
    finally:
        db.close()

    r_all = client.get("/api/v1/admin/faculty", headers=hdr)
    assert r_all.status_code == 200
    all_ids = [f["id"] for f in r_all.json()]
    assert len(all_ids) >= 2
    assert all_ids == sorted(all_ids), f"Expected ascending Faculty.id order, got {all_ids}"

    paged_ids = _collect_paged_ids("/api/v1/admin/faculty", hdr, page_size=1)
    assert paged_ids == all_ids, f"Pagination mismatch: paged={paged_ids} vs all={all_ids}"
    assert len(paged_ids) == len(set(paged_ids)), "Duplicate faculty IDs across pages"


def test_audit_logs_and_notifications_tied_timestamps_no_dupes_or_gaps():
    """AuditLog & NotificationLog endpoints must tie-break equal timestamps by id desc with zero dupes/gaps."""
    admin_id, admin_hdr = _headers_for_role(UserRole.ADMIN)
    created_audit_ids = []
    created_notif_ids = []

    db = SessionLocal()
    try:
        # Compute a unique timestamp strictly newer than any existing row so accumulated
        # rows from earlier SQLite test modules cannot push the tied test rows past offset 0.
        now_naive = datetime.now(timezone.utc).replace(tzinfo=None)
        max_audit_ts = db.query(func.max(AuditLog.timestamp)).scalar()
        max_notif_ts = db.query(func.max(NotificationLog.created_at)).scalar()
        candidates = [now_naive]
        for ts in (max_audit_ts, max_notif_ts):
            if ts is not None:
                candidates.append(ts.replace(tzinfo=None) if getattr(ts, "tzinfo", None) else ts)
        fixed_ts = max(candidates) + timedelta(days=1)

        for i in range(6):
            al = AuditLog(
                user_id=admin_id,
                action="PAGINATION_TEST",
                target="Test",
                details=f"tie-{i}",
                timestamp=fixed_ts,
            )
            db.add(al)
            db.flush()
            created_audit_ids.append(al.id)

        for i in range(6):
            nl = NotificationLog(
                user_id=admin_id,
                notification_type="GENERAL",
                title=f"Tie {i}",
                body=f"Pagination tie {i}",
                status="SENT",
                is_pinned=False,
                created_at=fixed_ts,
            )
            db.add(nl)
            db.flush()
            created_notif_ids.append(nl.id)
        db.commit()

        # 1. Admin audit logs (/api/v1/admin/audit)
        expected_audit = sorted(created_audit_ids, reverse=True)
        paged_audit = _collect_paged_ids(
            "/api/v1/admin/audit", admin_hdr, page_size=2, extra_params="action=PAGINATION_TEST"
        )
        assert paged_audit == expected_audit, f"AuditLog tie-break mismatch: {paged_audit} != {expected_audit}"

        # 2. Admin notification logs (/api/v1/admin/notifications/logs) — paginate until all rows collected
        paged_notifs = []
        skip = 0
        while True:
            r = client.get(f"/api/v1/admin/notifications/logs?skip={skip}&limit=2", headers=admin_hdr)
            assert r.status_code == 200, f"notif logs failed: {r.status_code} {r.text}"
            batch = r.json()
            if not batch:
                break
            paged_notifs.extend(item["id"] for item in batch)
            if len(batch) < 2 or set(created_notif_ids).issubset(paged_notifs):
                break
            skip += 2
        ours = [nid for nid in paged_notifs if nid in created_notif_ids]
        assert ours == sorted(created_notif_ids, reverse=True), f"NotificationLog tie-break mismatch: {ours}"
        assert len(paged_notifs) == len(set(paged_notifs)), "Duplicate NotificationLog IDs across pages"

        # 3. User inbox service (get_user_notification_history) with tied timestamps
        svc_ids = []
        skip = 0
        while True:
            batch = NotificationService.get_user_notification_history(db, user_id=admin_id, skip=skip, limit=2)
            if not batch:
                break
            svc_ids.extend(n.id for n in batch if n.id in created_notif_ids)
            if len(batch) < 2 or set(created_notif_ids).issubset(svc_ids):
                break
            skip += 2
        assert svc_ids == sorted(created_notif_ids, reverse=True), f"Inbox service tie-break mismatch: {svc_ids}"
    finally:
        if created_audit_ids:
            db.query(AuditLog).filter(AuditLog.id.in_(created_audit_ids)).delete(synchronize_session=False)
        if created_notif_ids:
            db.query(NotificationLog).filter(NotificationLog.id.in_(created_notif_ids)).delete(synchronize_session=False)
        db.commit()
        db.close()
