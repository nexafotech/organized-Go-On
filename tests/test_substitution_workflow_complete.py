import os
import sys
import pytest
pytestmark = pytest.mark.institutional
from datetime import date
from sqlalchemy.orm import Session

# Setup app paths
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.database import get_db, SessionLocal
from app.models import (
    User, Faculty, Student, ClassSection, Subject, Period, TimetableEntry,
    FacultySubstitution, SubstitutionStatus, ClassSession, SessionStatus,
    AttendanceRecord, AttendanceStatus
)
from app.api.hod import check_faculty_substitution_availability
from app.engines.attendance_engine import (
    get_faculty_available_attendance_periods,
    get_faculty_attendance_roster,
    submit_faculty_attendance,
    is_faculty_authorized_for_timetable_slot,
    get_confirmed_substitution_for_slot
)
from app.engines.timetable_engine import get_active_and_upcoming_class
from app.api.student import get_student_timetable
from app.api.admin_faculty_accountability import get_accountability_register, get_accountability_session_detail
from app.services.admin_export_service import build_export_payload, render_admin_csv


@pytest.fixture(scope="module")
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_1_substitution_availability_and_conflict_detection(db: Session):
    """
    Test that availability calculation correctly distinguishes available vs busy faculty:
    - Santhiya (FAC05, ID 7) has Cyber Forensics Lab in Period 3 on Saturday -> Busy/Conflict
    - Showmiya (FAC02, ID 4) has no class in Period 3 -> Available
    """
    target_date_str = "2026-10-24"
    target_period_id = 3
    abs_fac_id = 9 # Princy (FAC07)

    # Santhiya (ID 7)
    is_avail_7, status_7, conflict_7 = check_faculty_substitution_availability(
        db, candidate_faculty_id=7, target_date=target_date_str, target_period_id=target_period_id, absent_faculty_id=abs_fac_id
    )
    assert is_avail_7 is False
    assert conflict_7 is not None
    print(f"[TEST 1 PASS] Santhiya conflict correctly identified: {conflict_7}")

    # Showmiya (ID 4)
    is_avail_4, status_4, conflict_4 = check_faculty_substitution_availability(
        db, candidate_faculty_id=4, target_date=target_date_str, target_period_id=target_period_id, absent_faculty_id=abs_fac_id
    )
    assert is_avail_4 is True
    assert conflict_4 is None
    print(f"[TEST 1 PASS] Showmiya correctly identified as available: {status_4}")


def test_2_substitute_authorization_and_absent_blocking(db: Session):
    """
    Test slot authorization:
    - Timetable slot 231 (Saturday P3, DMC, II Year CSE Cyber Security - Class 1)
    - Confirmed Substitute (FAC05, ID 7): MUST be authorized
    - Absent Faculty (FAC07, ID 9): MUST NOT be authorized (blocked)
    - Unrelated Faculty (FAC04, ID 6): MUST NOT be authorized
    """
    target_date_str = "2026-10-24"
    entry = db.query(TimetableEntry).filter(TimetableEntry.id == 231).first()
    assert entry is not None

    # Check confirmed substitute exists
    sub = get_confirmed_substitution_for_slot(db, timetable_entry_id=entry.id, date_str=target_date_str)
    assert sub is not None
    assert sub.substitute_faculty_id == 7
    assert sub.absent_faculty_id == 9

    # Authorization checks
    auth_7, reason_7 = is_faculty_authorized_for_timetable_slot(db, entry, target_date_str, faculty_id=7)
    assert auth_7 is True, f"Substitute should be authorized: {reason_7}"

    auth_9, reason_9 = is_faculty_authorized_for_timetable_slot(db, entry, target_date_str, faculty_id=9)
    assert auth_9 is False, "Absent faculty should be blocked from slot"
    assert "marked absent" in reason_9

    auth_6, reason_6 = is_faculty_authorized_for_timetable_slot(db, entry, target_date_str, faculty_id=6)
    assert auth_6 is False, "Unrelated faculty should be blocked from slot"
    print("[TEST 2 PASS] Substitute authorized and absent faculty blocked authoritatively!")


def test_3_substitute_and_absent_faculty_available_periods(db: Session):
    """
    Test get_faculty_available_attendance_periods:
    - For Substitute (FAC05, ID 7): Saturday P3 DMC must be present in periods with is_substitute_duty=True
    - For Absent Faculty (FAC07, ID 9): Saturday P3 DMC must have is_substituted_out=True and can_mark=False
    """
    sub_faculty = db.query(Faculty).filter(Faculty.employee_id == "FAC05").first()
    abs_faculty = db.query(Faculty).filter(Faculty.employee_id == "FAC07").first()
    assert sub_faculty is not None and abs_faculty is not None

    from datetime import datetime, timezone, timedelta
    mock_dt = datetime(2026, 10, 24, 12, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))

    # Substitute view
    sub_periods = get_faculty_available_attendance_periods(db, faculty_id=sub_faculty.id, dt=mock_dt)
    all_sub_p = sub_periods.get("today_periods", []) + sub_periods.get("yesterday_periods", [])
    matching_sub_p = [p for p in all_sub_p if p.get("timetable_entry_id") == 231 and p.get("date") == "2026-10-24"]
    assert len(matching_sub_p) > 0, "Substitute should have slot 231 in their attendance periods"
    p_sub = matching_sub_p[0]
    assert p_sub.get("is_substitute_duty") is True
    assert "Princy" in (p_sub.get("original_faculty_name") or "")
    print(f"[TEST 3 PASS] Substitute has substitute duty period: {p_sub.get('subject_code')} (Orig: {p_sub.get('original_faculty_name')})")

    # Absent view
    abs_periods = get_faculty_available_attendance_periods(db, faculty_id=abs_faculty.id, dt=mock_dt)
    all_abs_p = abs_periods.get("today_periods", []) + abs_periods.get("yesterday_periods", [])
    matching_abs_p = [p for p in all_abs_p if p.get("timetable_entry_id") == 231 and p.get("date") == "2026-10-24"]
    assert len(matching_abs_p) > 0, "Absent faculty should see slot 231 marked as substituted out"
    p_abs = matching_abs_p[0]
    assert p_abs.get("is_substituted_out") is True
    assert p_abs.get("can_mark") is False
    assert "Santhiya" in (p_abs.get("substitute_faculty_name") or "")
    print(f"[TEST 3 PASS] Absent faculty has substituted out period: {p_abs.get('subject_code')} (Sub: {p_abs.get('substitute_faculty_name')})")


def test_4_substitute_roster_access_and_attendance_marking(db: Session):
    """
    Test get_faculty_attendance_roster and submit_faculty_attendance for the substitute:
    - Substitute retrieves roster without 403 Forbidden
    - Roster header indicates is_substitute_duty=True
    - Submit attendance records session with substitute attribution
    """
    sub_user = db.query(User).filter(User.username == "fac05").first()
    sub_faculty = db.query(Faculty).filter(Faculty.employee_id == "FAC05").first()
    assert sub_user is not None and sub_faculty is not None

    roster_res = get_faculty_attendance_roster(
        db, faculty_id=sub_faculty.id, timetable_entry_id=231, date_str="2026-10-24"
    )
    assert roster_res.get("is_substitute_duty") is True
    assert roster_res.get("can_mark") is True
    roster_students = roster_res.get("roster", [])
    assert len(roster_students) > 0
    print(f"[TEST 4 PASS] Substitute roster loaded: {len(roster_students)} students")

    # Mark attendance for first student
    first_student = roster_students[0]
    from app.schemas.faculty_attendance import AttendanceStudentSubmission
    
    records = [
        AttendanceStudentSubmission(
            student_id=first_student["student_id"],
            status=AttendanceStatus.PRESENT
        )
    ]
    submit_res = submit_faculty_attendance(
        db,
        faculty_id=sub_faculty.id,
        user_id=sub_user.id,
        timetable_entry_id=231,
        date_str="2026-10-24",
        records=records
    )
    assert submit_res.get("session_id") is not None
    assert submit_res.get("status") == "COMPLETED"
    print(f"[TEST 4 PASS] Substitute submitted attendance! Session ID: {submit_res.get('session_id')}")


def test_5_student_timetable_substitution_display(db: Session):
    """
    Test get_student_timetable:
    - For students enrolled in Class 4 (II Year CSE Cyber Security - Class 1)
    - Slot 231 (Saturday P3) must have is_substituted=True, faculty_name showing substitute attribution
    """
    student = db.query(Student).filter(Student.class_id == 4).first()
    assert student is not None

    tt = get_student_timetable(student=student, db=db)
    items = tt.get("timetable", [])
    sat_p3 = [item for item in items if str(item.get("day_of_week")).lower() == "saturday" and item.get("period_number") == 3]
    assert len(sat_p3) > 0
    item = sat_p3[0]
    assert item.get("is_substituted") is True
    assert "Santhiya" in item.get("faculty_name", "")
    assert "(Substitute)" in item.get("faculty_name", "")
    print(f"[TEST 5 PASS] Student timetable shows: {item.get('faculty_name')}")


def test_6_super_admin_accountability_separation(db: Session):
    """
    Test get_accountability_register and get_accountability_session_detail:
    - Register separates scheduled_faculty, substitute_faculty, and marked_faculty
    - Substitute has is_substitute=True, substitute_faculty_name="Santhiya"
    - Detail endpoint includes complete substitution metadata
    """
    reg = get_accountability_register(
        date=None,
        date_from="2026-10-24",
        date_to="2026-10-24",
        institution=None,
        department=None,
        academic_year=None,
        class_id=4,
        subject_id=None,
        scheduled_faculty_id=None,
        marked_faculty_id=None,
        completion_status="ALL",
        search=None,
        page=1,
        page_size=20,
        sort_by="date",
        sort_order="desc",
        db=db
    )
    items = reg.get("items", [])
    matching = [i for i in items if i["subject_code"] == "DMC"]
    assert len(matching) > 0
    rec = matching[0]

    assert rec["is_substitute"] is True
    assert "Princy" in rec["scheduled_faculty_name"]
    assert "Santhiya" in rec["substitute_faculty_name"]
    print(f"[TEST 6 PASS] Register row: Sched={rec['scheduled_faculty_name']} | Sub={rec['substitute_faculty_name']} | Marked={rec['marked_faculty_name']}")

    # Detail
    detail = get_accountability_session_detail(slot_id=rec["id"], db=db)
    assert detail["scheduled_faculty"]["name"] == rec["scheduled_faculty_name"]
    assert detail["substitution"]["is_substitute"] is True
    assert detail["substitution"]["substitute_faculty_name"] == rec["substitute_faculty_name"]
    print(f"[TEST 6 PASS] Session detail substitution metadata: {detail['substitution']}")


def test_7_admin_export_service_substitute_column(db: Session):
    """
    Test build_export_payload and render_admin_csv:
    - Generates CSV with 'Assigned Substitute' column
    - DMC period row has 'Santhiya (FAC05)' under Assigned Substitute
    """
    payload = build_export_payload(
        db,
        page="faculty-accountability",
        params={"date_from": "2026-10-24", "date_to": "2026-10-24", "class_id": 4}
    )
    csv_bytes = render_admin_csv(payload)
    csv_text = csv_bytes.decode("utf-8")
    assert "Assigned Substitute" in csv_text
    assert "Santhiya" in csv_text
    assert "Princy" in csv_text
    print("[TEST 7 PASS] Accountability CSV export verified with Assigned Substitute column!")


if __name__ == "__main__":
    session = SessionLocal()
    try:
        print("Running complete faculty substitution workflow verification suite...")
        test_1_substitution_availability_and_conflict_detection(session)
        test_2_substitute_authorization_and_absent_blocking(session)
        test_3_substitute_and_absent_faculty_available_periods(session)
        test_4_substitute_roster_access_and_attendance_marking(session)
        test_5_student_timetable_substitution_display(session)
        test_6_super_admin_accountability_separation(session)
        test_7_admin_export_service_substitute_column(session)
        print("\nALL 7 TESTS PASSED ACCURATELY AND AUTHORITATIVELY!")
    finally:
        session.close()
