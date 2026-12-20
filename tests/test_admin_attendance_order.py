from datetime import datetime, timezone
import os
import uuid

from fastapi.testclient import TestClient
import pytest

from app.core.database import SessionLocal, engine, init_db
from app.core.security import get_password_hash
from app.main import app
from app.models.attendance import AttendanceRecord, AttendanceStatus, ClassSession, RecognitionSource, ReviewStatus, SessionStatus
from app.models.student import Student
from app.models.user import Faculty, User, UserRole

EXPECTED_TOP_DATE = os.getenv("GOON_TEST_EXPECTED_DATE")


@pytest.fixture
def seeded_attendance_order():
    init_db(bind_engine=engine)
    db = SessionLocal()
    uid = uuid.uuid4().hex[:8]
    test_pw = "SyntheticOrderTest#2026"
    created_ids = {}
    try:
        admin_u = User(
            username=f"order_admin_{uid}",
            email=f"order_admin_{uid}@synthetic.local",
            hashed_password=get_password_hash(test_pw),
            role=UserRole.ADMIN,
            is_active=True,
        )
        fac_u = User(
            username=f"order_fac_{uid}",
            email=f"order_fac_{uid}@synthetic.local",
            hashed_password=get_password_hash(test_pw),
            role=UserRole.FACULTY,
            is_active=True,
        )
        stu_u = User(
            username=f"order_stu_{uid}",
            email=f"order_stu_{uid}@synthetic.local",
            hashed_password=get_password_hash(test_pw),
            role=UserRole.STUDENT,
            is_active=True,
        )
        db.add_all([admin_u, fac_u, stu_u])
        db.flush()

        fac = Faculty(user_id=fac_u.id, employee_id=f"OFAC-{uid}", full_name="Order Test Faculty", department="CSE")
        stu = Student(user_id=stu_u.id, roll_number=f"OSTU-{uid}", full_name="Order Test Student", department="CSE", semester="5")
        db.add_all([fac, stu])
        db.flush()

        sess_old = ClassSession(faculty_id=fac.id, date="2026-11-10", status=SessionStatus.COMPLETED)
        sess_new = ClassSession(faculty_id=fac.id, date="2026-12-20", status=SessionStatus.COMPLETED)
        db.add_all([sess_old, sess_new])
        db.flush()

        rec_old = AttendanceRecord(
            session_id=sess_old.id,
            student_id=stu.id,
            status=AttendanceStatus.PRESENT,
            recognized_via=RecognitionSource.MANUAL,
            review_status=ReviewStatus.APPROVED,
            marked_at=datetime(2026, 11, 10, 9, 0, tzinfo=timezone.utc),
        )
        rec_new = AttendanceRecord(
            session_id=sess_new.id,
            student_id=stu.id,
            status=AttendanceStatus.ABSENT,
            recognized_via=RecognitionSource.MANUAL,
            review_status=ReviewStatus.APPROVED,
            marked_at=datetime(2026, 12, 20, 9, 0, tzinfo=timezone.utc),
        )
        db.add_all([rec_old, rec_new])
        db.commit()

        created_ids = {
            "user_ids": [admin_u.id, fac_u.id, stu_u.id],
            "fac_id": fac.id,
            "stu_id": stu.id,
            "session_ids": [sess_old.id, sess_new.id],
            "record_ids": [rec_old.id, rec_new.id],
        }
        yield {"username": admin_u.username, "password": test_pw, "client": TestClient(app)}
    finally:
        if created_ids:
            db.query(AttendanceRecord).filter(AttendanceRecord.id.in_(created_ids["record_ids"])).delete(synchronize_session=False)
            db.query(ClassSession).filter(ClassSession.id.in_(created_ids["session_ids"])).delete(synchronize_session=False)
            db.query(Student).filter(Student.id == created_ids["stu_id"]).delete(synchronize_session=False)
            db.query(Faculty).filter(Faculty.id == created_ids["fac_id"]).delete(synchronize_session=False)
            db.query(User).filter(User.id.in_(created_ids["user_ids"])).delete(synchronize_session=False)
            db.commit()
        db.close()


def test_admin_attendance_and_sessions_chronological_ordering(seeded_attendance_order):
    client: TestClient = seeded_attendance_order["client"]

    # 1. Login as Admin
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"username_or_email": seeded_attendance_order["username"], "password": seeded_attendance_order["password"]},
    )
    assert login_resp.status_code == 200, f"Login failed: {login_resp.status_code}"
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Verify Attendance Records Ordering
    att_resp = client.get("/api/v1/admin/attendance?limit=50", headers=headers)
    assert att_resp.status_code == 200, f"Attendance API failed: {att_resp.status_code}"
    att_records = att_resp.json()
    assert len(att_records) >= 2, "No attendance records found"

    if EXPECTED_TOP_DATE:
        first_record = att_records[0]
        assert first_record["session_date"] == EXPECTED_TOP_DATE, (
            f"Expected {EXPECTED_TOP_DATE} at index 0, got {first_record['session_date']}"
        )

    dates = [r["session_date"] for r in att_records if r.get("session_date")]
    assert dates == sorted(dates, reverse=True), (
        f"Attendance records are not in descending date order: {dates[:10]}"
    )
    assert "2026-12-20" in dates and "2026-11-10" in dates
    assert dates.index("2026-12-20") < dates.index("2026-11-10")

    # 3. Verify Class Sessions Ordering
    sess_resp = client.get("/api/v1/admin/sessions", headers=headers)
    assert sess_resp.status_code == 200, f"Sessions API failed: {sess_resp.status_code}"
    sessions = sess_resp.json()
    assert len(sessions) >= 2, "No sessions found"

    if EXPECTED_TOP_DATE:
        first_session = sessions[0]
        assert first_session["date"] == EXPECTED_TOP_DATE, (
            f"Expected {EXPECTED_TOP_DATE} at index 0, got {first_session['date']}"
        )

    sess_dates = [s["date"] for s in sessions if s.get("date")]
    assert sess_dates == sorted(sess_dates, reverse=True), (
        f"Sessions are not in descending date order: {sess_dates[:10]}"
    )
    assert "2026-12-20" in sess_dates and "2026-11-10" in sess_dates
    assert sess_dates.index("2026-12-20") < sess_dates.index("2026-11-10")
