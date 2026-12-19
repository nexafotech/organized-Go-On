"""Regression tests for verified defects discovered during the Master Audit (audit/fix-v2.2.21)."""
from datetime import date
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.academic import TimetableEntry
from app.models.attendance import AttendanceRecord, ClassSession, SessionStatus
from app.models.student import Student
from app.models.user import User, UserRole, Faculty

client = TestClient(app)


def test_p1_od_500_review_status_import_fixed():
    """P1-OD-500: POST /api/v1/faculty/sessions/{id}/attendance with status=OD must return 200, not 500 NameError."""
    db = SessionLocal()
    try:
        fac_u = db.query(User).filter(User.role == UserRole.FACULTY).first()
        fac_p = db.query(Faculty).filter(Faculty.user_id == fac_u.id).first()
        tt = db.query(TimetableEntry).first()
        stu = db.query(Student).first()
        assert fac_u and fac_p and tt and stu
        sess = ClassSession(
            timetable_entry_id=tt.id,
            faculty_id=fac_p.id,
            date=date.today().isoformat(),
            status=SessionStatus.ACTIVE,
        )
        db.add(sess)
        db.commit()
        db.refresh(sess)
        sid, st_id = sess.id, stu.id
        hdr = {"Authorization": f"Bearer {create_access_token(str(fac_u.id), 'faculty')}"}
    finally:
        db.close()

    r = client.post(
        f"/api/v1/faculty/sessions/{sid}/attendance",
        headers=hdr,
        json={"student_id": st_id, "status": "OD", "od_reason": "Regression Test OD"},
    )
    assert r.status_code == 200, f"Expected 200 for OD marking, got {r.status_code}: {r.text}"
    assert r.json()["status"] == "OD"

    db = SessionLocal()
    try:
        rec = db.query(AttendanceRecord).filter_by(session_id=sid, student_id=st_id).first()
        assert rec is not None and rec.status.value == "OD"
    finally:
        db.close()


def test_logic_002_hod_summary_pure_present_balanced():
    """LOGIC-002: HOD /attendance/summary exposes pure_present_count so pure_present + od + absent == total_marked."""
    db = SessionLocal()
    try:
        hod_u = db.query(User).filter(User.role == UserRole.HOD).first()
        assert hod_u is not None
        hdr = {"Authorization": f"Bearer {create_access_token(str(hod_u.id), 'hod')}"}
    finally:
        db.close()

    r = client.get("/api/v1/hod/attendance/summary", headers=hdr)
    assert r.status_code == 200
    d = r.json()
    assert "pure_present_count" in d
    assert d["pure_present_count"] + d["od_count"] + d["absent_count"] == d["total_marked"]


def test_sec_004_security_headers_present():
    """SEC-004: Permissions-Policy and Content-Security-Policy-Report-Only headers must be set."""
    r = client.get("/admin")
    assert r.headers.get("X-Content-Type-Options") == "nosniff"
    assert r.headers.get("X-Frame-Options") == "SAMEORIGIN"
    assert r.headers.get("Permissions-Policy")
    csp = r.headers.get("Content-Security-Policy", "")
    assert csp
    assert "object-src 'none'" in csp
    assert "connect-src 'self' blob:" in csp
