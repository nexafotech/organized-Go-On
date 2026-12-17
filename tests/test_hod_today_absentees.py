import os
import tempfile
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.core.database import Base, get_db
from app.core.security import create_access_token
from app.api.hod import get_ist_now
from app.models.user import User, UserRole, Faculty
from app.models.student import Student
from app.models.academic import ClassSection, Subject, Period, FacultyAssignment, TimetableEntry
from app.models.attendance import ClassSession, AttendanceRecord, AttendanceStatus, SessionStatus


@pytest.fixture
def isolated_client_and_db():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test_hod_absentees.db")
        engine = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
        )
        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        Base.metadata.create_all(bind=engine)

        def _override_get_db():
            db = TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = _override_get_db
        try:
            with TestingSessionLocal() as session:
                yield TestClient(app), session
        finally:
            app.dependency_overrides.pop(get_db, None)
            engine.dispose()


def test_hod_today_absentees_auth_and_states(isolated_client_and_db):
    client, db = isolated_client_and_db

    # 1. Create HOD (CSE Cyber Security), Student, Faculty, and another dept HOD
    hod_user = User(username="hod_cs_test", hashed_password="x", role=UserRole.HOD, is_active=True)
    other_hod_user = User(username="hod_ece_test", hashed_password="x", role=UserRole.HOD, is_active=True)
    faculty_user = User(username="fac_cs_test", hashed_password="x", role=UserRole.FACULTY, is_active=True)
    student_user = User(username="stu_cs_test", hashed_password="x", role=UserRole.STUDENT, is_active=True)
    db.add_all([hod_user, other_hod_user, faculty_user, student_user])
    db.flush()

    hod_fac = Faculty(
        user_id=hod_user.id,
        employee_id="EMP_HOD_CS",
        full_name="HOD Cyber",
        department="CSE Cyber Security",
    )
    other_hod_fac = Faculty(
        user_id=other_hod_user.id,
        employee_id="EMP_HOD_ECE",
        full_name="HOD ECE",
        department="ECE",
    )
    cs_fac = Faculty(
        user_id=faculty_user.id,
        employee_id="EMP_FAC_CS",
        full_name="Prof Alpha",
        department="CSE Cyber Security",
    )
    db.add_all([hod_fac, other_hod_fac, cs_fac])
    db.flush()

    cs_class = ClassSection(name="II Year CSE Cyber Security - Class 1", grade_level="Year 2", academic_year="2026-2027")
    ece_class = ClassSection(name="II Year ECE - Class 1", grade_level="Year 2", academic_year="2026-2027")
    subj = Subject(code="CS3401", name="Cyber Security")
    p1 = Period(period_number=1, name="Period 1", start_time="09:00", end_time="09:50")
    p2 = Period(period_number=2, name="Period 2", start_time="09:50", end_time="10:40")
    db.add_all([cs_class, ece_class, subj, p1, p2])
    db.flush()

    assign = FacultyAssignment(faculty_id=cs_fac.id, subject_id=subj.id, class_id=cs_class.id)
    db.add(assign)
    db.flush()

    now_ist = get_ist_now()
    today_str = now_ist.strftime("%Y-%m-%d")
    yesterday_str = (now_ist - timedelta(days=1)).strftime("%Y-%m-%d")
    today_weekday = now_ist.strftime("%A")

    tt1 = TimetableEntry(day_of_week=today_weekday, period_id=p1.id, assignment_id=assign.id, room="Lab 1")
    tt2 = TimetableEntry(day_of_week=today_weekday, period_id=p2.id, assignment_id=assign.id, room="Lab 1")
    db.add_all([tt1, tt2])
    db.flush()

    stu_present = Student(
        roll_number="721025149001",
        full_name="ABINAYA B",
        class_id=cs_class.id,
        department="CSE Cyber Security",
        is_active=True,
    )
    stu_absent = Student(
        roll_number="721025149002",
        full_name="ABISHEK A",
        class_id=cs_class.id,
        department="CSE Cyber Security",
        is_active=True,
    )
    stu_other_dept = Student(
        roll_number="721025106001",
        full_name="KARTHIK ECE",
        class_id=ece_class.id,
        department="ECE",
        is_active=True,
    )
    db.add_all([stu_present, stu_absent, stu_other_dept])
    db.commit()

    hod_headers = {"Authorization": f"Bearer {create_access_token(subject=str(hod_user.id), role='HOD')}"}
    stu_headers = {"Authorization": f"Bearer {create_access_token(subject=str(student_user.id), role='STUDENT')}"}

    # Unauthenticated & wrong-role access blocked
    assert client.get("/api/v1/hod/absentees/today").status_code == 401
    assert client.get("/api/v1/hod/absentees/today", headers=stu_headers).status_code == 403

    # State A: Yesterday has an absent record, today has NO records -> today is unrecorded
    sess_yest = ClassSession(
        timetable_entry_id=tt1.id,
        faculty_id=cs_fac.id,
        date=yesterday_str,
        status=SessionStatus.COMPLETED,
    )
    db.add(sess_yest)
    db.flush()
    db.add(AttendanceRecord(session_id=sess_yest.id, student_id=stu_present.id, status=AttendanceStatus.ABSENT))
    db.commit()

    r_unrec = client.get("/api/v1/hod/absentees/today", headers=hod_headers)
    assert r_unrec.status_code == 200
    d_unrec = r_unrec.json()
    assert d_unrec["attendance_recorded"] is False
    assert d_unrec["absentees_count"] == 0
    assert d_unrec["absentees"] == []

    # State B: Attendance recorded today, but everyone PRESENT / OD -> zero absentees
    sess1 = ClassSession(
        timetable_entry_id=tt1.id,
        faculty_id=cs_fac.id,
        date=today_str,
        status=SessionStatus.COMPLETED,
    )
    sess2 = ClassSession(
        timetable_entry_id=tt2.id,
        faculty_id=cs_fac.id,
        date=today_str,
        status=SessionStatus.COMPLETED,
    )
    db.add_all([sess1, sess2])
    db.flush()
    db.add_all([
        AttendanceRecord(session_id=sess1.id, student_id=stu_present.id, status=AttendanceStatus.PRESENT),
        AttendanceRecord(session_id=sess1.id, student_id=stu_absent.id, status=AttendanceStatus.OD),
        # Other department student is ABSENT today -> must NOT leak to CSE Cyber Security HOD
        AttendanceRecord(session_id=sess1.id, student_id=stu_other_dept.id, status=AttendanceStatus.ABSENT),
    ])
    db.commit()

    r_zero = client.get("/api/v1/hod/absentees/today", headers=hod_headers)
    assert r_zero.status_code == 200
    d_zero = r_zero.json()
    assert d_zero["attendance_recorded"] is True
    assert d_zero["absentees_count"] == 0
    assert d_zero["absentees"] == []

    # State C: Mark stu_absent as ABSENT in P1 & P2 -> grouped single row with P1, P2
    rec_p1 = db.query(AttendanceRecord).filter_by(session_id=sess1.id, student_id=stu_absent.id).one()
    rec_p1.status = AttendanceStatus.ABSENT
    db.add(AttendanceRecord(session_id=sess2.id, student_id=stu_absent.id, status=AttendanceStatus.ABSENT))
    db.commit()

    r_abs = client.get("/api/v1/hod/absentees/today", headers=hod_headers)
    assert r_abs.status_code == 200
    d_abs = r_abs.json()
    assert d_abs["attendance_recorded"] is True
    assert d_abs["absentees_count"] == 1
    assert len(d_abs["absentees"]) == 1
    row = d_abs["absentees"][0]
    assert row["student_name"] == "ABISHEK A"
    assert row["roll_number"] == "721025149002"
    assert row["class_name"] == "II Year CSE Cyber Security - Class 1"
    assert row["periods"] == ["P1", "P2"]
    assert row["absent_periods_count"] == 2
    assert "P1, P2" in row["status_label"]

    # Dashboard endpoint includes matching live values
    r_dash = client.get("/api/v1/hod/dashboard", headers=hod_headers)
    assert r_dash.status_code == 200
    dash = r_dash.json()
    assert dash["today_absentees_count"] == 1
    assert dash["today_attendance"]["attendance_recorded"] is True
    assert dash["today_attendance"]["absent_students_count"] == 1
    assert len(dash["today_absentees"]) == 1
    assert dash["today_absentees"][0]["roll_number"] == "721025149002"
