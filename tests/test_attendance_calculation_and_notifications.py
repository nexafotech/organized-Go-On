import json
import pytest
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal, init_db, engine
from app.models.user import User, UserRole, Faculty
from app.models.student import Student
from app.models.academic import ClassSection, Subject, Period, FacultyAssignment, TimetableEntry
from app.models.attendance import ClassSession, AttendanceRecord, SessionStatus, AttendanceStatus
from app.models.notification import NotificationLog, NotificationType, NotificationChannel
from app.models.policy import AttendancePolicy, SystemSetting
from app.engines.policy_engine import _status_counts, AttendancePolicyEngine
from app.services.notification_service import NotificationService
from app.engines.attendance_engine import submit_faculty_attendance, submit_class_advisor_attendance

client = TestClient(app)


@pytest.fixture(scope="module")
def db():
    init_db(engine)
    session = SessionLocal()
    yield session
    session.close()


def test_policy_engine_pure_present_avoid_double_counting(db: Session):
    """
    Verify that _status_counts returns pure_present under COUNT_AS_PRESENT mode.
    Pure Present + Absent + OD must equal Total.
    The mutually exclusive breakdown percentages must sum to 100.0%.
    """
    policy = AttendancePolicy(
        description="Standard Test Policy",
        od_calculation_mode="COUNT_AS_PRESENT",
        minimum_percentage=75.0,
        warning_threshold=80.0,
        critical_threshold=65.0,
    )

    # 13 classes: 9 Present, 1 OD, 3 Absent (exact match to user's bug screenshot)
    records = []
    for _ in range(9):
        records.append(AttendanceRecord(status=AttendanceStatus.PRESENT))
    for _ in range(1):
        records.append(AttendanceRecord(status=AttendanceStatus.OD, od_reason="Sports"))
    for _ in range(3):
        records.append(AttendanceRecord(status=AttendanceStatus.ABSENT))

    counts = _status_counts(records, policy)

    assert counts["total"] == 13
    assert counts["present"] == 10  # 9 pure present + 1 OD credit
    assert counts["pure_present"] == 9  # mutually exclusive
    assert counts["absent"] == 3
    assert counts["od"] == 1

    # Mutually exclusive verification
    assert counts["pure_present"] + counts["absent"] + counts["od"] == counts["total"]

    # Percentage breakdown verification
    total = counts["total"]
    pure_present_pct = (counts["pure_present"] / total) * 100.0
    absent_pct = (counts["absent"] / total) * 100.0
    od_pct = (counts["od"] / total) * 100.0

    breakdown_sum = pure_present_pct + absent_pct + od_pct
    assert abs(breakdown_sum - 100.0) < 0.0001
    assert breakdown_sum <= 100.0

    # Official academic percentage
    overall_pct = (counts["present"] / total) * 100.0
    assert round(overall_pct, 1) == 76.9


def test_send_attendance_marking_notifications(db: Session):
    """
    Verify that send_attendance_marking_notifications creates NotificationLog
    records with GO_ON_ATTENDANCE channel for marked students, and updates idempotently.
    """
    # Find or verify active student
    student = db.query(Student).join(User, Student.user_id == User.id).filter(User.is_active == True).first()
    assert student is not None, "Test requires at least one active student"

    # Find or create a class session (self-contained under isolated per-module DB resets)
    session = db.query(ClassSession).first()
    if session is None:
        tt = db.query(TimetableEntry).first()
        fac = db.query(Faculty).first()
        assert tt is not None and fac is not None, "Test requires seeded timetable entry and faculty"
        session = ClassSession(
            timetable_entry_id=tt.id,
            faculty_id=fac.id,
            date=datetime.now(timezone.utc).date().isoformat(),
            status=SessionStatus.ACTIVE,
        )
        db.add(session)
        db.commit()
        db.refresh(session)
    assert session is not None, "Test requires at least one class session"

    # 1. Dispatch PRESENT notification
    res = NotificationService.send_attendance_marking_notifications(
        db=db,
        session_id=session.id,
        records_data=[{
            "student_id": student.id,
            "status": "PRESENT",
            "od_reason": None,
        }],
    )
    assert res["sent"] >= 1

    log = (
        db.query(NotificationLog)
        .filter(
            NotificationLog.user_id == student.user_id,
            NotificationLog.notification_type == NotificationType.ATTENDANCE.value,
            NotificationLog.reference_date == session.date,
        )
        .first()
    )
    assert log is not None
    assert log.channel_id == NotificationChannel.GO_ON_ATTENDANCE.value
    assert "Present" in log.title
    assert "Present" in log.body
    assert log.is_read is False

    payload = json.loads(log.data_payload)
    assert payload["route"] == "student_attendance"
    assert payload["status"] == "PRESENT"

    # 2. Re-mark as OD (updating idempotently)
    res2 = NotificationService.send_attendance_marking_notifications(
        db=db,
        session_id=session.id,
        records_data=[{
            "student_id": student.id,
            "status": "OD",
            "od_reason": "Hackathon participation",
        }],
    )
    assert res2["sent"] >= 1

    # Verify log was updated rather than duplicated
    logs = (
        db.query(NotificationLog)
        .filter(
            NotificationLog.user_id == student.user_id,
            NotificationLog.notification_type == NotificationType.ATTENDANCE.value,
            NotificationLog.reference_date == session.date,
            NotificationLog.timetable_entry_id == session.timetable_entry_id,
        )
        .all()
    )
    assert len(logs) == 1
    updated_log = logs[0]
    assert "On-Duty" in updated_log.title
    assert "Hackathon participation" in updated_log.body
    assert updated_log.is_read is False

    # 3. Re-mark as ABSENT (updating idempotently)
    res3 = NotificationService.send_attendance_marking_notifications(
        db=db,
        session_id=session.id,
        records_data=[{
            "student_id": student.id,
            "status": "ABSENT",
            "od_reason": None,
        }],
    )
    assert res3["sent"] >= 1

    db.refresh(updated_log)
    assert "Absent" in updated_log.title
    assert "Absent" in updated_log.body
    assert updated_log.is_read is False


def test_derive_daily_half_day_and_class_daily_summary_buckets():
    """
    Regression test for daily summary logical bug:
    - Single marked morning period with no absences is PRESENT (not PARTIAL)
    - Morning-only weekday schedule (Saturday, scheduled_afternoon_count == 0)
      resolves directly to FULL DAY PRESENT / FULL DAY ABSENT / FULL DAY ON-DUTY
    - Database-backed get_class_daily_summary classifies weekday & Saturday buckets cleanly.
    """
    from types import SimpleNamespace
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.core.database import Base
    from app.engines.policy_engine import derive_daily_half_day_status
    from app.engines.attendance_engine import get_class_daily_summary
    from app.models.academic import Period, ClassSection, FacultyAssignment, TimetableEntry, Subject
    from app.models.attendance import ClassSession, AttendanceRecord, SessionStatus, AttendanceStatus

    policy = SimpleNamespace(od_calculation_mode="COUNT_AS_PRESENT")

    # 1. Single morning period (P3) marked PRESENT on standard full-day schedule -> HALF DAY PRESENT (MORNING)
    derived_single = derive_daily_half_day_status(
        [{"period_number": 3, "status": "PRESENT"}],
        policy,
        scheduled_morning_count=4,
        scheduled_afternoon_count=3,
    )
    assert derived_single["morning"]["status"] == "PRESENT"
    assert derived_single["daily_result"] == "HALF DAY PRESENT (MORNING)"

    # 2. Morning-only schedule (Saturday, afternoon=0) -> FULL DAY PRESENT / ABSENT / ON-DUTY
    assert derive_daily_half_day_status(
        [{"period_number": 3, "status": "PRESENT"}],
        policy,
        scheduled_morning_count=2,
        scheduled_afternoon_count=0,
    )["daily_result"] == "FULL DAY PRESENT"
    assert derive_daily_half_day_status(
        [{"period_number": 3, "status": "ABSENT"}],
        policy,
        scheduled_morning_count=2,
        scheduled_afternoon_count=0,
    )["daily_result"] == "FULL DAY ABSENT"
    assert derive_daily_half_day_status(
        [{"period_number": 3, "status": "OD"}],
        policy,
        scheduled_morning_count=2,
        scheduled_afternoon_count=0,
    )["daily_result"] == "FULL DAY ON-DUTY"

    # 3. Database-backed get_class_daily_summary (in-memory SQLite) checks weekday timetable & buckets
    mem_engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=mem_engine)
    MemSession = sessionmaker(bind=mem_engine)
    mem_db = MemSession()
    try:
        cls = ClassSection(name="DailySummary-Test-Sec", academic_year="2026-2027", grade_level="II")
        mem_db.add(cls)
        u_fac = User(username="ds_fac", hashed_password="x", role=UserRole.FACULTY, is_active=True, is_deleted=False)
        mem_db.add(u_fac)
        mem_db.flush()
        fac = Faculty(user_id=u_fac.id, employee_id="DSF01", full_name="DS Faculty", department="CSE", is_deleted=False)
        mem_db.add(fac)
        mem_db.flush()

        st_p = Student(roll_number="DS01", full_name="Present Student", class_id=cls.id, department="CSE", is_active=True, is_deleted=False)
        st_a = Student(roll_number="DS02", full_name="Absent Student", class_id=cls.id, department="CSE", is_active=True, is_deleted=False)
        st_od = Student(roll_number="DS03", full_name="OD Student", class_id=cls.id, department="CSE", is_active=True, is_deleted=False)
        mem_db.add_all([st_p, st_a, st_od])

        subj = Subject(code="CS999", name="Daily Test Subj")
        mem_db.add(subj)
        p3 = Period(period_number=3, name="Period 3", start_time="11:10", end_time="12:00")
        mem_db.add(p3)
        mem_db.flush()

        asgn = FacultyAssignment(class_id=cls.id, subject_id=subj.id, faculty_id=fac.id)
        mem_db.add(asgn)
        mem_db.flush()

        tt_sat = TimetableEntry(assignment_id=asgn.id, period_id=p3.id, day_of_week="Saturday")
        mem_db.add(tt_sat)
        mem_db.flush()

        # 2026-12-05 is a Saturday with only morning P3 scheduled
        sess = ClassSession(timetable_entry_id=tt_sat.id, faculty_id=fac.id, date="2026-12-05", status=SessionStatus.COMPLETED)
        mem_db.add(sess)
        mem_db.flush()

        mem_db.add_all([
            AttendanceRecord(session_id=sess.id, student_id=st_p.id, status=AttendanceStatus.PRESENT),
            AttendanceRecord(session_id=sess.id, student_id=st_a.id, status=AttendanceStatus.ABSENT),
            AttendanceRecord(session_id=sess.id, student_id=st_od.id, status=AttendanceStatus.OD, od_reason="Hackathon"),
        ])
        mem_db.commit()

        summary = get_class_daily_summary(mem_db, cls.id, "2026-12-05")
        assert summary["total_students"] == 3
        assert summary["full_day_present_count"] == 1
        assert summary["full_day_absent_count"] == 1
        assert summary["od_count"] == 1
        assert summary["partial_count"] == 0
    finally:
        mem_db.close()
