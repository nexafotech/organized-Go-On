"""WP-10: Recognition 503 no-write proof and simulated-engine non-auto-commit checks."""
from datetime import date
from unittest.mock import patch
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.academic import TimetableEntry
from app.models.attendance import AttendanceRecord, ClassSession, SessionStatus
from app.models.user import User, UserRole, Faculty

client = TestClient(app)


def _active_session_and_faculty_headers():
    db = SessionLocal()
    try:
        fac_user = db.query(User).filter(User.role == UserRole.FACULTY).first()
        fac_profile = db.query(Faculty).filter(Faculty.user_id == fac_user.id).first()
        sess = (
            db.query(ClassSession)
            .filter(ClassSession.status == SessionStatus.ACTIVE, ClassSession.faculty_id == fac_profile.id)
            .first()
        )
        if sess is None:
            tt = db.query(TimetableEntry).first()
            sess = ClassSession(
                timetable_entry_id=tt.id if tt else 1,
                faculty_id=fac_profile.id,
                date=date.today().isoformat(),
                status=SessionStatus.ACTIVE,
            )
            db.add(sess)
            db.commit()
            db.refresh(sess)
        assert fac_user is not None and sess is not None
        return sess.id, {"Authorization": f"Bearer {create_access_token(str(fac_user.id), 'faculty')}"}
    finally:
        db.close()


def _record_count(session_id: int) -> int:
    db = SessionLocal()
    try:
        return db.query(AttendanceRecord).filter(AttendanceRecord.session_id == session_id).count()
    finally:
        db.close()


def test_recognition_503_writes_zero_attendance_records():
    session_id, headers = _active_session_and_faculty_headers()
    before = _record_count(session_id)

    with patch("app.api.faculty_recognition.RecognitionEngineFactory.get_engine", return_value=None):
        r = client.post(
            f"/api/v1/faculty/sessions/{session_id}/recognize-image",
            headers=headers,
            files={"file": ("classroom.jpg", b"\xff\xd8\xff\xe0synthetic-jpeg", "image/jpeg")},
        )

    assert r.status_code in (400, 503)
    after = _record_count(session_id)
    assert after == before, "503 recognition failure must not write any AttendanceRecord rows"


def test_recognition_invalid_format_writes_zero_attendance_records():
    session_id, headers = _active_session_and_faculty_headers()
    before = _record_count(session_id)

    r = client.post(
        f"/api/v1/faculty/sessions/{session_id}/recognize-image",
        headers=headers,
        files={"file": ("bad.txt", b"not-an-image", "text/plain")},
    )
    assert r.status_code in (400, 503)
    assert _record_count(session_id) == before
