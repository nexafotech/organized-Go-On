"""P6 Scale, Grouped-SQL Parity, Query-Count, Pagination, and Admin UI Tests."""
from pathlib import Path
from fastapi.testclient import TestClient
from sqlalchemy import event

from app.core.database import SessionLocal
from app.core.security import create_access_token, get_password_hash
from app.engines.policy_engine import AttendancePolicyEngine
from app.main import app
from app.models.academic import ClassSection, FacultyAssignment, Period, Subject, TimetableEntry
from app.models.attendance import AttendanceRecord, AttendanceStatus, ClassSession, SessionStatus
from app.models.student import Student
from app.models.user import Faculty, User, UserRole

client = TestClient(app)


def _headers(db, role: UserRole):
    u = db.query(User).filter(User.role == role, User.is_active == True).first()
    if not u:
        u = db.query(User).filter(User.role == UserRole.ADMIN).first()
    return {"Authorization": f"Bearer {create_access_token(str(u.id), u.role.value.lower())}"}


def test_p6_principal_exports_bounded_sql_even_with_many_users():
    """Verify PDF & Excel college exports do not lazy-load faculty_profile per User (N+1)."""
    db = SessionLocal()
    created_users = []
    try:
        pw_hash = get_password_hash("ParityTest#123")
        for idx in range(25):
            uname = f"p6_bulk_u_{idx}"
            if not db.query(User).filter(User.username == uname).first():
                u = User(
                    username=uname,
                    email=f"{uname}@test.local",
                    hashed_password=pw_hash,
                    role=UserRole.STUDENT,
                    is_active=True,
                )
                db.add(u)
                created_users.append(u)
        db.commit()

        hdr = _headers(db, UserRole.PRINCIPAL)
        eng = db.get_bind()
        queries = []

        def _count(conn, cur, stmt, params, ctx, many):
            queries.append(stmt)

        event.listen(eng, "before_cursor_execute", _count)
        try:
            queries.clear()
            r_pdf = client.get("/api/v1/principal/reports/attendance/pdf", headers=hdr)
            assert r_pdf.status_code == 200
            assert len(queries) <= 15, f"PDF export SQL too high ({len(queries)})"

            queries.clear()
            r_xls = client.get("/api/v1/principal/reports/attendance/excel", headers=hdr)
            assert r_xls.status_code == 200
            assert len(queries) <= 15, f"Excel export SQL too high ({len(queries)})"
        finally:
            event.remove(eng, "before_cursor_execute", _count)
    finally:
        for u in created_users:
            db.delete(u)
        db.commit()
        db.close()


def test_p6_batch_vs_single_student_attendance_parity_with_dupes():
    """Grouped SQL fast path & dedup fallback must match calculate_student_attendance identically."""
    db = SessionLocal()
    try:
        pe = AttendancePolicyEngine(db)
        stus = db.query(Student).filter(Student.is_deleted == False).order_by(Student.id.asc()).limit(10).all()
        if not stus:
            return
        sids = [s.id for s in stus]
        batch_full = pe.calculate_students_attendance_batch(sids, include_recovery=True)
        batch_norec = pe.calculate_students_attendance_batch(sids, include_recovery=False)
        for sid in sids:
            single = pe.calculate_student_attendance(sid)
            for k in ("total", "present", "pure_present", "absent", "od", "percentage"):
                assert batch_full[sid][k] == single[k], f"Mismatch full batch sid={sid} key={k}"
                assert batch_norec[sid][k] == single[k], f"Mismatch no-rec batch sid={sid} key={k}"
    finally:
        db.close()


def test_p6_admin_students_and_principal_attendance_additive_pagination():
    """Verify additive pagination headers/params preserve existing contracts cleanly."""
    db = SessionLocal()
    try:
        adm_hdr = _headers(db, UserRole.ADMIN)
        prin_hdr = _headers(db, UserRole.PRINCIPAL)

        r_full = client.get("/api/v1/admin/students?limit=0", headers=adm_hdr)
        assert r_full.status_code == 200
        assert "X-Total-Count" in r_full.headers

        r_def = client.get("/api/v1/admin/students", headers=adm_hdr)
        assert r_def.status_code == 200
        assert r_def.headers["X-Total-Count"] == r_full.headers["X-Total-Count"]
        assert "X-Page-Limit" in r_def.headers

        r_att = client.get("/api/v1/principal/attendance?include_students=false", headers=prin_hdr)
        assert r_att.status_code == 200
        body = r_att.json()
        assert "pagination" in body
        assert body["pagination"]["include_students"] is False
        for c in body.get("classes", []):
            assert c["students"] == []
            assert "students_total" in c
    finally:
        db.close()


def test_p6_admin_quick_jump_placeholder_not_self_duplicated():
    """Ctrl+K badge sits inside .search-kbd so placeholder should not repeat (Ctrl+K)."""
    root = Path(__file__).resolve().parents[1]
    html = (root / "app" / "templates" / "admin_panel.html").read_text(encoding="utf-8")
    assert 'id="globalAdminSearch"' in html
    assert "(Ctrl+K)" not in html.split('id="globalAdminSearch"')[1].split(">")[0]
