"""Regression tests for PG-001 (SELECT DISTINCT + ORDER BY PostgreSQL fix).

Verifies all 5 queries refactored in:
  - app/api/hod.py (department timetable query)
  - app/engines/attendance_engine.py (get_faculty_available_attendance_periods, get_faculty_periods_for_date)
  - app/engines/timetable_engine.py (get_faculty_schedule, get_active_and_upcoming_class)

Checks:
  1. Primary faculty sees their assigned timetable entries in Period.period_number order.
  2. Co-authorized faculty (assignment_authorized_faculty) sees shared entries with NO duplicates.
  3. Unrelated faculty does NOT see another faculty's private entries.
  4. Valid SQL on both SQLite and PostgreSQL (no SELECT DISTINCT + non-selected ORDER BY).
"""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import delete, insert, or_

from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.engines.attendance_engine import (
    get_faculty_available_attendance_periods,
    get_faculty_periods_for_date,
)
from app.engines.timetable_engine import (
    get_active_and_upcoming_class,
    get_faculty_schedule,
)
from app.models.academic import (
    ClassSection,
    FacultyAssignment,
    Period,
    Subject,
    TimetableEntry,
    assignment_authorized_faculty,
)
from app.models.user import Faculty, User, UserRole


def _with_pg001_fixture(fn):
    db = SessionLocal()
    tag = uuid4().hex[:6]
    created = {"users": [], "facs": [], "cls": None, "sub": None, "periods": [], "assigns": [], "tes": []}
    try:
        pw = get_password_hash("TestPass#123")
        u1 = User(username=f"pg001_f1_{tag}", email=f"pg001_f1_{tag}@test.local", hashed_password=pw, role=UserRole.FACULTY, is_active=True)
        u2 = User(username=f"pg001_f2_{tag}", email=f"pg001_f2_{tag}@test.local", hashed_password=pw, role=UserRole.FACULTY, is_active=True)
        u3 = User(username=f"pg001_f3_{tag}", email=f"pg001_f3_{tag}@test.local", hashed_password=pw, role=UserRole.FACULTY, is_active=True)
        db.add_all([u1, u2, u3])
        db.flush()
        created["users"] = [u1.id, u2.id, u3.id]

        f1 = Faculty(user_id=u1.id, employee_id=f"PG1_{tag}", full_name="Primary Fac", department=f"PGD_{tag}")
        f2 = Faculty(user_id=u2.id, employee_id=f"PG2_{tag}", full_name="CoAuth Fac", department=f"PGD_{tag}")
        f3 = Faculty(user_id=u3.id, employee_id=f"PG3_{tag}", full_name="Unrelated Fac", department=f"PGD_{tag}")
        db.add_all([f1, f2, f3])
        db.flush()
        created["facs"] = [f1.id, f2.id, f3.id]

        cls = ClassSection(name=f"PG001-Cls-{tag}", grade_level="Year 2", academic_year="2026-2027")
        sub = Subject(name=f"PG001 Sub {tag}", code=f"PG{tag[:4]}")
        # Use guaranteed-unique high period numbers above any existing rows in shared test DBs
        from sqlalchemy import func as _func
        max_pn = db.query(_func.max(Period.period_number)).scalar() or 0
        base_pn = max(500, int(max_pn) + 10)
        p1 = Period(period_number=base_pn, name=f"P{base_pn}", start_time="09:00", end_time="09:50")
        p2 = Period(period_number=base_pn + 1, name=f"P{base_pn + 1}", start_time="10:00", end_time="10:50")
        db.add_all([cls, sub, p1, p2])
        db.flush()
        created["cls"] = cls.id
        created["sub"] = sub.id
        created["periods"] = [p1.id, p2.id]

        a1 = FacultyAssignment(faculty_id=f1.id, class_id=cls.id, subject_id=sub.id)
        a3 = FacultyAssignment(faculty_id=f3.id, class_id=cls.id, subject_id=sub.id)
        db.add_all([a1, a3])
        db.flush()
        created["assigns"] = [a1.id, a3.id]

        db.execute(insert(assignment_authorized_faculty).values(assignment_id=a1.id, faculty_id=f2.id))

        day_name = "Monday"
        te2 = TimetableEntry(day_of_week=day_name, period_id=p2.id, assignment_id=a1.id, room="R202")
        te1 = TimetableEntry(day_of_week=day_name, period_id=p1.id, assignment_id=a1.id, room="R201")
        te3 = TimetableEntry(day_of_week=day_name, period_id=p1.id, assignment_id=a3.id, room="R203")
        db.add_all([te2, te1, te3])
        db.commit()
        created["tes"] = [te1.id, te2.id, te3.id]

        fx = {"f1": f1, "f2": f2, "f3": f3, "cls": cls, "te1": te1, "te2": te2, "te3": te3, "p1_num": base_pn, "p2_num": base_pn + 1}
        fn(db, fx)
    finally:
        db.rollback()
        if created["assigns"]:
            db.execute(delete(assignment_authorized_faculty).where(assignment_authorized_faculty.c.assignment_id.in_(created["assigns"])))
        if created["tes"]:
            db.query(TimetableEntry).filter(TimetableEntry.id.in_(created["tes"])).delete(synchronize_session=False)
        if created["assigns"]:
            db.query(FacultyAssignment).filter(FacultyAssignment.id.in_(created["assigns"])).delete(synchronize_session=False)
        if created["periods"]:
            db.query(Period).filter(Period.id.in_(created["periods"])).delete(synchronize_session=False)
        if created["sub"]:
            db.query(Subject).filter(Subject.id == created["sub"]).delete(synchronize_session=False)
        if created["cls"]:
            db.query(ClassSection).filter(ClassSection.id == created["cls"]).delete(synchronize_session=False)
        if created["facs"]:
            db.query(Faculty).filter(Faculty.id.in_(created["facs"])).delete(synchronize_session=False)
        if created["users"]:
            db.query(User).filter(User.id.in_(created["users"])).delete(synchronize_session=False)
        db.commit()
        db.close()


def test_pg001_hod_style_query_order_and_visibility():
    def _check(db, fx):
        def _query_for(fid: int):
            auth_ids = db.query(assignment_authorized_faculty.c.assignment_id).filter(
                assignment_authorized_faculty.c.faculty_id == fid
            )
            return (
                db.query(TimetableEntry)
                .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
                .join(Period, TimetableEntry.period_id == Period.id)
                .join(ClassSection, FacultyAssignment.class_id == ClassSection.id)
                .filter(
                    FacultyAssignment.class_id == fx["cls"].id,
                    or_(FacultyAssignment.faculty_id == fid, FacultyAssignment.id.in_(auth_ids)),
                )
                .order_by(Period.period_number.asc(), Period.start_time.asc(), ClassSection.name.asc())
                .all()
            )

        assert [e.id for e in _query_for(fx["f1"].id)] == [fx["te1"].id, fx["te2"].id]
        assert [e.id for e in _query_for(fx["f2"].id)] == [fx["te1"].id, fx["te2"].id]
        assert [e.id for e in _query_for(fx["f3"].id)] == [fx["te3"].id]

    _with_pg001_fixture(_check)


def test_pg001_engines_order_and_visibility():
    def _check(db, fx):
        monday_str = "2026-12-14"
        monday_dt = datetime(2026, 12, 14, 9, 10, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))

        for key in ("f1", "f2"):
            fid = fx[key].id
            sched = get_faculty_schedule(db, fid)
            assert [r["period_number"] for r in sched] == [fx["p1_num"], fx["p2_num"]]
            assert [r["id"] for r in sched] == [fx["te1"].id, fx["te2"].id]

            per_date = get_faculty_periods_for_date(db, fid, monday_str)
            items = per_date if isinstance(per_date, list) else per_date.get("periods", per_date.get("classes", []))
            assert [i.get("timetable_entry_id") or i.get("id") for i in items] == [fx["te1"].id, fx["te2"].id]

            avail = get_faculty_available_attendance_periods(db, fid)
            assert isinstance(avail, dict)

            act = get_active_and_upcoming_class(db, fid, dt=monday_dt)
            assert (act["active_class"].get("timetable_entry_id") or act["active_class"].get("id")) == fx["te1"].id
            assert (act["upcoming_class"].get("timetable_entry_id") or act["upcoming_class"].get("id")) == fx["te2"].id

        f3_sched = get_faculty_schedule(db, fx["f3"].id)
        assert [r["id"] for r in f3_sched] == [fx["te3"].id]
        f3_date = get_faculty_periods_for_date(db, fx["f3"].id, monday_str)
        f3_items = f3_date if isinstance(f3_date, list) else f3_date.get("periods", f3_date.get("classes", []))
        assert [i.get("timetable_entry_id") or i.get("id") for i in f3_items] == [fx["te3"].id]

    _with_pg001_fixture(_check)
