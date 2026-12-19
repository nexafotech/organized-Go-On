"""Pass 2 regression tests: LOGIC-001, SEC-005, SEC-001/002 production fail-fast."""
import os
from datetime import date
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.config import Settings
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.academic import TimetableEntry, ClassSection, Subject, FacultyAssignment
from app.models.attendance import ClassSession, SessionStatus
from app.models.user import User, UserRole, Faculty
from app.models.student import Student

client = TestClient(app)


def test_logic_001_blocks_completing_empty_session_without_force_flag():
    db = SessionLocal()
    try:
        fac_u = db.query(User).filter(User.role == UserRole.FACULTY).first()
        fac_p = db.query(Faculty).filter(Faculty.user_id == fac_u.id).first()
        tt = db.query(TimetableEntry).first()
        sess = ClassSession(
            timetable_entry_id=tt.id,
            faculty_id=fac_p.id,
            date=date.today().isoformat(),
            status=SessionStatus.ACTIVE,
        )
        db.add(sess)
        db.commit()
        db.refresh(sess)
        sid = sess.id
        hdr = {"Authorization": f"Bearer {create_access_token(str(fac_u.id), 'faculty')}"}
    finally:
        db.close()

    r_blocked = client.post(f"/api/v1/faculty/sessions/{sid}/complete", headers=hdr)
    assert r_blocked.status_code == 400
    assert "0 marked" in r_blocked.json()["detail"].lower()

    r_forced = client.post(f"/api/v1/faculty/sessions/{sid}/complete?force_empty=true", headers=hdr)
    assert r_forced.status_code == 200
    assert r_forced.json()["status"] == "COMPLETED"


def test_sec_005_blocks_student_accessing_unenrolled_subject():
    db = SessionLocal()
    try:
        stu = db.query(Student).filter(Student.user_id.isnot(None)).first()
        assert stu is not None
        foreign_subj = Subject(code="FOR999", name="Foreign Unenrolled Subject")
        db.add(foreign_subj)
        db.commit()
        db.refresh(foreign_subj)
        hdr = {"Authorization": f"Bearer {create_access_token(str(stu.user_id), 'student')}"}
        f_id = foreign_subj.id
    finally:
        db.close()

    r = client.get(f"/api/v1/student/attendance/subjects/{f_id}", headers=hdr)
    assert r.status_code == 403, f"Expected 403 for unenrolled subject, got {r.status_code}: {r.text}"


def test_sec_001_002_production_fail_fast(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@host/db")
    s = Settings()
    s.ENVIRONMENT = "production"
    s.SECRET_KEY = s._DEFAULT_DEV_SECRET
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        s.validate_production_configuration()

    monkeypatch.setenv("SECRET_KEY", "a" * 64)
    monkeypatch.setenv("DATABASE_URL", "sqlite:////tmp/attendance_system.db")
    s2 = Settings()
    s2.ENVIRONMENT = "production"
    s2.SECRET_KEY = "a" * 64
    with pytest.raises(RuntimeError, match="persistent DATABASE_URL"):
        s2.validate_production_configuration()
