import pytest
pytestmark = pytest.mark.institutional
from datetime import datetime, date
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.user import User, Faculty, UserRole
from app.models.academic import TimetableEntry, FacultyAssignment, ClassSection, Subject, Period
from app.models.attendance import ClassSession, AttendanceRecord, SessionStatus, AttendanceStatus
from app.models.hod import FacultySubstitution, SubstitutionStatus


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def mock_ist_saturday(monkeypatch):
    from datetime import timezone, timedelta
    sat_dt = datetime(2026, 10, 24, 12, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    monkeypatch.setattr("app.engines.timetable_engine.get_ist_now", lambda: sat_dt)
    monkeypatch.setattr("app.api.hod.get_ist_now", lambda: sat_dt)

@pytest.fixture(scope="module")
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def test_hod_with_teaching_assignments_dashboard_and_my_teaching(client, db_session):
    """
    Scenario 1: An HOD with a valid teaching assignment sees it under My Teaching
    in both /hod/dashboard and /hod/my-teaching.
    """
    hod_user = db_session.query(User).filter_by(username="mathu").first()
    assert hod_user is not None
    assert hod_user.role == UserRole.HOD
    assert hod_user.faculty_profile is not None
    assert hod_user.faculty_profile.department == "CSE Cyber Security"

    token = create_access_token(str(hod_user.id), "HOD")
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Test /api/v1/hod/dashboard includes my_teaching
    resp_dash = client.get("/api/v1/hod/dashboard", headers=headers)
    assert resp_dash.status_code == 200
    dash_data = resp_dash.json()
    assert "my_teaching" in dash_data
    my_teaching = dash_data["my_teaching"]

    assert my_teaching["has_teaching_assignments"] is True
    assert my_teaching["faculty_name"] in ["Mathu T", "Dr. Mathu M", hod_user.faculty_profile.full_name]
    assert my_teaching["department"] == "CSE Cyber Security"
    assert len(my_teaching["all_teaching_assignments"]) >= 1

    # Assignment verification
    assign = my_teaching["all_teaching_assignments"][0]
    assert assign["subject_name"] == "Data Structures"
    assert "II Year CSE Cyber Security" in assign["class_name"]

    # Today classes verification (Saturday)
    today_classes = my_teaching["today_classes"]
    assert len(today_classes) >= 1
    ds_class = next((c for c in today_classes if c["subject_name"] == "Data Structures"), None)
    assert ds_class is not None
    assert ds_class["period_name"] == "Period 4"
    assert ds_class["start_time"] == "12:00"
    assert ds_class["end_time"] == "12:50"
    assert ds_class["can_mark_attendance"] is True

    # 2. Test dedicated /api/v1/hod/my-teaching endpoint
    resp_mt = client.get("/api/v1/hod/my-teaching", headers=headers)
    assert resp_mt.status_code == 200
    mt_data = resp_mt.json()
    assert mt_data["has_teaching_assignments"] is True
    assert len(mt_data["weekly_timetable"]) == 5  # Mon, Wed, Thu, Fri, Sat


def test_hod_without_teaching_assignment_empty_state(client, db_session):
    """
    Scenario 2: An HOD without a teaching assignment sees an appropriate empty state.
    """
    # hod_cse has no faculty profile / assignments
    hod_cse = db_session.query(User).filter_by(username="hod_cse").first()
    assert hod_cse is not None

    token = create_access_token(str(hod_cse.id), "HOD")
    hod_cse.session_token = token
    db_session.commit()
    headers = {"Authorization": f"Bearer {token}"}

    resp = client.get("/api/v1/hod/my-teaching", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["has_teaching_assignments"] is False
    assert len(data["today_classes"]) == 0
    assert len(data["all_teaching_assignments"]) == 0
    assert data["summary"]["total_assigned_classes"] == 0


def test_hod_fetch_roster_for_assigned_class(client, db_session):
    """
    Scenario 4: The HOD can open an assigned class and see the correct students.
    """
    hod_user = db_session.query(User).filter_by(username="mathu").first()
    token = create_access_token(str(hod_user.id), "HOD")
    headers = {"Authorization": f"Bearer {token}"}

    # Entry 232 is Saturday Period 4 Data Structures for Class 4
    resp = client.get("/api/v1/faculty/attendance/roster/232?date=2026-10-24", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["class_name"] == "II Year CSE Cyber Security - Class 1"
    assert data["subject_name"] == "Data Structures"
    assert len(data["roster"]) == 63
    first_student = data["roster"][0]
    assert "roll_number" in first_student
    assert "full_name" in first_student
    assert first_student["full_name"] == "ABINAYA B"


def test_hod_cannot_mark_unauthorized_class(client, db_session):
    """
    Scenario 6: The HOD cannot mark attendance for an unauthorized class.
    Entry 229 is Saturday Period 1 (assigned to Santhiya, not Mathu).
    """
    hod_user = db_session.query(User).filter_by(username="mathu").first()
    token = create_access_token(str(hod_user.id), "HOD")
    headers = {"Authorization": f"Bearer {token}"}

    # Should be rejected with 403 Forbidden
    resp = client.get("/api/v1/faculty/attendance/roster/229?date=2026-10-24", headers=headers)
    assert resp.status_code == 403
    assert "not authorized" in resp.json()["detail"].lower()


def test_hod_attendance_submission_and_persistence(client, db_session):
    """
    Scenario 5: Attendance saves correctly against correct teacher and remains correct upon reload.
    """
    hod_user = db_session.query(User).filter_by(username="mathu").first()
    token = create_access_token(str(hod_user.id), "HOD")
    headers = {"Authorization": f"Bearer {token}"}

    # Fetch roster
    resp_roster = client.get("/api/v1/faculty/attendance/roster/232?date=2026-10-24", headers=headers)
    assert resp_roster.status_code == 200
    roster = resp_roster.json()["roster"]

    # Mark all students: 1st student Present, 2nd Absent, others Present
    records = []
    for i, s in enumerate(roster):
        status_val = "ABSENT" if i == 1 else "PRESENT"
        records.append({"student_id": s["student_id"], "status": status_val})

    payload = {
        "timetable_entry_id": 232,
        "date": "2026-10-24",
        "records": records
    }

    # Submit attendance
    resp_submit = client.post("/api/v1/faculty/attendance/submit", json=payload, headers=headers)
    assert resp_submit.status_code == 200
    sub_data = resp_submit.json()
    assert sub_data["status"] == "COMPLETED"
    assert sub_data["records_count"] == len(roster)

    # Verify session in DB
    session = db_session.query(ClassSession).filter(
        ClassSession.timetable_entry_id == 232,
        ClassSession.date == "2026-10-24"
    ).first()
    assert session is not None
    assert session.status == SessionStatus.COMPLETED
    assert session.submitted_by_faculty_id == hod_user.faculty_profile.id
    assert session.faculty_id == hod_user.faculty_profile.id

    # Verify reload of roster shows saved statuses
    resp_reload = client.get("/api/v1/faculty/attendance/roster/232?date=2026-10-24", headers=headers)
    assert resp_reload.status_code == 200
    reload_roster = resp_reload.json()["roster"]
    assert reload_roster[0]["attendance_status"] == "PRESENT"
    assert reload_roster[1]["attendance_status"] == "ABSENT"

    # Verify HOD dashboard now marks this class as COMPLETED
    resp_dash = client.get("/api/v1/hod/dashboard", headers=headers)
    assert resp_dash.status_code == 200
    ds_today = next(c for c in resp_dash.json()["my_teaching"]["today_classes"] if c["timetable_entry_id"] == 232)
    assert ds_today["status"] == "COMPLETED"


def test_faculty_portal_continues_working_normally(client, db_session):
    """
    Scenario 9: Regular faculty portal continues working normally without regression.
    """
    fac_user = db_session.query(User).filter_by(username="fac02").first()
    assert fac_user is not None
    assert fac_user.role == UserRole.FACULTY

    token = create_access_token(str(fac_user.id), "FACULTY")
    headers = {"Authorization": f"Bearer {token}"}

    # Fetch faculty timetable
    resp_tt = client.get("/api/v1/faculty/timetable", headers=headers)
    assert resp_tt.status_code == 200
    assert "timetable" in resp_tt.json()

    # Fetch active class
    resp_act = client.get("/api/v1/faculty/active-class", headers=headers)
    assert resp_act.status_code == 200
