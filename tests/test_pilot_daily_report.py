"""Unit tests for scripts/pilot_daily_report.py against a strictly synthetic temp SQLite DB."""
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import pilot_daily_report as pdr  # noqa: E402
from app.core.database import Base  # noqa: E402
from app.models.academic import ClassSection, FacultyAssignment, Period, Subject, TimetableEntry  # noqa: E402
from app.models.attendance import (  # noqa: E402
    AttendanceAuditHistory,
    AttendanceRecord,
    AttendanceStatus,
    ClassSession,
    RecognitionSource,
    SessionStatus,
)
from app.models.audit import AuditLog  # noqa: E402
from app.models.student import Student  # noqa: E402
from app.models.user import Faculty, User, UserRole  # noqa: E402


def _seed_pilot_db(db_path: Path) -> str:
    url = f"sqlite:///{db_path.as_posix()}"
    eng = create_engine(url)
    Base.metadata.create_all(bind=eng)
    Sess = sessionmaker(bind=eng)
    db = Sess()
    try:
        u_fac = User(username="syn_pfac", email="syn_pfac@synthetic.local", hashed_password="x", role=UserRole.FACULTY)
        u_other = User(username="syn_ofac", email="syn_ofac@synthetic.local", hashed_password="x", role=UserRole.FACULTY)
        db.add_all([u_fac, u_other])
        db.flush()

        fac_cse = Faculty(user_id=u_fac.id, employee_id="SYN-P1", full_name="Synthetic Name Hidden", department="CSE")
        fac_ece = Faculty(user_id=u_other.id, employee_id="SYN-P2", full_name="Synthetic Other Hidden", department="ECE")
        db.add_all([fac_cse, fac_ece])
        db.flush()

        cls = ClassSection(name="SYN-PILOT-1", grade_level="Year 2", academic_year="2026-2027")
        subj = Subject(code="SYNP1", name="Synthetic Subject")
        per = Period(period_number=1, name="P1", start_time="09:00", end_time="09:50")
        db.add_all([cls, subj, per])
        db.flush()

        s1 = Student(roll_number="SYNP01", full_name="Hidden Student One", class_id=cls.id, department="CSE")
        s2 = Student(roll_number="SYNP02", full_name="Hidden Student Two", class_id=cls.id, department="CSE")
        db.add_all([s1, s2])
        db.flush()

        asg = FacultyAssignment(faculty_id=fac_cse.id, subject_id=subj.id, class_id=cls.id)
        db.add(asg)
        db.flush()
        tt = TimetableEntry(day_of_week="Monday", period_id=per.id, assignment_id=asg.id, room="R1")
        db.add(tt)
        db.flush()

        # Session 1: COMPLETED, 1 GROUP_PHOTO + 1 MANUAL + 1 post-submission override
        cs1 = ClassSession(
            timetable_entry_id=tt.id,
            faculty_id=fac_cse.id,
            date="2026-12-20",
            status=SessionStatus.COMPLETED,
            first_submitted_at=datetime(2026, 12, 20, 9, 30),
        )
        # Session 2: ACTIVE with zero marks
        cs2 = ClassSession(
            timetable_entry_id=tt.id,
            faculty_id=fac_cse.id,
            date="2026-12-20",
            status=SessionStatus.ACTIVE,
        )
        # Session 3: ECE department (must be excluded from CSE report)
        cs3 = ClassSession(
            faculty_id=fac_ece.id,
            date="2026-12-20",
            status=SessionStatus.COMPLETED,
            first_submitted_at=datetime(2026, 12, 20, 9, 30),
        )
        db.add_all([cs1, cs2, cs3])
        db.flush()

        r1 = AttendanceRecord(session_id=cs1.id, student_id=s1.id, status=AttendanceStatus.PRESENT, recognized_via=RecognitionSource.GROUP_PHOTO)
        r2 = AttendanceRecord(session_id=cs1.id, student_id=s2.id, status=AttendanceStatus.ABSENT, recognized_via=RecognitionSource.MANUAL)
        db.add_all([r1, r2])
        db.flush()

        db.add_all([
            AttendanceAuditHistory(session_id=cs1.id, attendance_record_id=r1.id, student_id=s1.id, action="INITIAL_SUBMISSION", new_status="PRESENT"),
            AttendanceAuditHistory(session_id=cs1.id, attendance_record_id=r2.id, student_id=s2.id, action="STATUS_CHANGE", old_status="PRESENT", new_status="ABSENT"),
            AuditLog(user_id=None, action="LOGIN_FAILED", target="secret-user", timestamp=datetime(2026, 12, 20, 8, 15)),
            AuditLog(user_id=None, action="LOGIN_FAILED", target="secret-user-2", timestamp=datetime(2026, 12, 20, 8, 16)),
        ])
        db.commit()
    finally:
        db.close()
        eng.dispose()
    return url


def test_pilot_daily_report_aggregates_and_no_pii(tmp_path):
    url = _seed_pilot_db(tmp_path / "pilot_synth.sqlite")
    log_file = tmp_path / "server.log"
    log_file.write_text(
        "\n".join([
            'INFO "POST /api/v1/auth/login HTTP/1.1" 401 120ms',
            'ERROR "GET /api/v1/hod/dashboard HTTP/1.1" 500 2450ms',
            'INFO "GET /api/v1/student/attendance HTTP/1.1" 200 180ms',
        ]),
        encoding="utf-8",
    )

    data = pdr.generate_report(
        db_url=url,
        department="CSE",
        start_date="2026-12-20",
        end_date="2026-12-20",
        log_file=log_file,
        slow_ms=2000.0,
    )
    assert data["sessions_created"] == 2
    assert data["sessions_completed"] == 1
    assert data["attendance_submitted"] == 1
    assert data["sessions_with_zero_marks"] == 1
    assert data["students_marked_total"] == 2
    assert data["marked_by_batch_photo"] == 1
    assert data["marked_by_manual"] == 1
    assert data["overrides_after_submission"] == 1
    assert data["login_failures_audit"] == 2
    assert data["log_login_failures"] == 1
    assert data["http_5xx"] == 1
    assert data["slow_endpoints"] == 1

    rendered = pdr.format_report(data)
    assert "Hidden" not in rendered
    assert "syn_pfac" not in rendered
    assert "secret-user" not in rendered
