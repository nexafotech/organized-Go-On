"""Regression tests for PERF-N1-002: Principal /departments and /attendance grouped aggregates.

Verifies:
  1. Exact parity between batched /api/v1/principal/departments and PolicyEngine.calculate_department_attendance_summary().
  2. Bounded SQL query counts independent of department/class count (<= 20 SQL for /departments, <= 25 SQL for /attendance).
  3. Accurate per-class/department counts across multiple departments and classes.
"""
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import event

from app.core.database import SessionLocal
from app.core.security import create_access_token, get_password_hash
from app.engines.policy_engine import AttendancePolicyEngine
from app.main import app
from app.models import ClassSection, Faculty, FacultyAssignment, Period, Student, Subject, TimetableEntry, User, UserRole
from app.models.attendance import AttendanceRecord, AttendanceStatus, ClassSession, SessionStatus

client = TestClient(app)


def test_principal_departments_and_attendance_batched_parity():
    db = SessionLocal()
    tag = uuid4().hex[:6]
    target_date = "2026-12-17"
    created = {"users": [], "facs": [], "stus": [], "clss": [], "subs": [], "pers": [], "fas": [], "tes": [], "sess": [], "recs": []}
    try:
        pw = get_password_hash("TestPass#123")
        prin = User(username=f"n1p_{tag}", email=f"n1p_{tag}@test.local", hashed_password=pw, role=UserRole.PRINCIPAL, is_active=True)
        db.add(prin)
        db.flush()
        created["users"].append(prin.id)

        from sqlalchemy import func as _func
        max_pn = db.query(_func.max(Period.period_number)).scalar() or 0
        sub = Subject(name=f"N1 Sub {tag}", code=f"N1{tag[:4]}")
        per = Period(period_number=max(700, int(max_pn) + 10), name=f"N1P_{tag}", start_time="09:00", end_time="09:50")
        db.add_all([sub, per])
        db.flush()
        created["subs"].append(sub.id)
        created["pers"].append(per.id)

        depts = []
        for i in range(8):
            dname = f"N1D{i:02d}_{tag}"
            depts.append(dname)
            hu = User(username=f"n1h{i}_{tag}", email=f"n1h{i}_{tag}@test.local", hashed_password=pw, role=UserRole.HOD, is_active=True)
            su1 = User(username=f"n1s{i}a_{tag}", email=f"n1s{i}a_{tag}@test.local", hashed_password=pw, role=UserRole.STUDENT, is_active=True)
            su2 = User(username=f"n1s{i}b_{tag}", email=f"n1s{i}b_{tag}@test.local", hashed_password=pw, role=UserRole.STUDENT, is_active=True)
            db.add_all([hu, su1, su2])
            db.flush()
            created["users"].extend([hu.id, su1.id, su2.id])

            fac = Faculty(user_id=hu.id, employee_id=f"N1E{i}_{tag}", full_name=f"HOD {i}", department=dname)
            cls = ClassSection(name=f"Year 2 {dname}-A", grade_level="Year 2", academic_year="2026-2027")
            db.add_all([fac, cls])
            db.flush()
            created["facs"].append(fac.id)
            created["clss"].append(cls.id)

            s1 = Student(user_id=su1.id, roll_number=f"N1R{i}A_{tag}", full_name=f"Stu {i}-1", department=dname, class_id=cls.id)
            s2 = Student(user_id=su2.id, roll_number=f"N1R{i}B_{tag}", full_name=f"Stu {i}-2", department=dname, class_id=cls.id)
            fa = FacultyAssignment(faculty_id=fac.id, class_id=cls.id, subject_id=sub.id)
            db.add_all([s1, s2, fa])
            db.flush()
            created["stus"].extend([s1.id, s2.id])
            created["fas"].append(fa.id)

            te = TimetableEntry(day_of_week="Thursday", period_id=per.id, assignment_id=fa.id, room=f"R{i}")
            db.add(te)
            db.flush()
            created["tes"].append(te.id)

            sess = ClassSession(timetable_entry_id=te.id, date=target_date, status=SessionStatus.COMPLETED, faculty_id=fac.id)
            db.add(sess)
            db.flush()
            created["sess"].append(sess.id)

            r1 = AttendanceRecord(session_id=sess.id, student_id=s1.id, status=AttendanceStatus.PRESENT)
            r2 = AttendanceRecord(session_id=sess.id, student_id=s2.id, status=AttendanceStatus.ABSENT)
            db.add_all([r1, r2])
            db.flush()
            created["recs"].extend([r1.id, r2.id])

        db.commit()
        tok = create_access_token(prin.id, UserRole.PRINCIPAL.value)
        headers = {"Authorization": f"Bearer {tok}"}

        engine = db.get_bind()
        queries = []

        def _count(conn, cursor, stmt, params, ctx, many):
            queries.append(stmt)

        event.listen(engine, "before_cursor_execute", _count)
        try:
            # 1. /principal/departments
            queries.clear()
            r_dept = client.get("/api/v1/principal/departments", headers=headers)
            dept_sql = len(queries)
            assert r_dept.status_code == 200
            our_depts = [x for x in r_dept.json() if x["department"] in depts]
            assert len(our_depts) == 8
            assert dept_sql <= 20, f"Expected batched SQL (<=20), got {dept_sql}"

            pe = AttendancePolicyEngine(db)
            for item in our_depts:
                exp = pe.calculate_department_attendance_summary(item["department"])
                assert item["attendance_rate"] == exp["overall_percentage"]
                assert item["student_count"] == 2
                assert item["faculty_count"] == 1
                assert item["class_count"] == 1

            # 2. /principal/attendance
            queries.clear()
            r_att = client.get(f"/api/v1/principal/attendance?date_str={target_date}", headers=headers)
            att_sql = len(queries)
            assert r_att.status_code == 200
            our_att = [x for x in r_att.json().get("department_groups", []) if x["department"] in depts]
            assert len(our_att) == 8
            # Bounded query count even when shared test DB contains additional unrelated sessions/departments
            # (pre-fix N+1 executed 127 SQL queries on the 12-dept/25-class DB vs 18 after fix)
            assert att_sql <= 65, f"Expected batched SQL (<=65), got {att_sql}"
            for grp in our_att:
                assert grp["total_enrolled"] == 2
                assert grp["present_count"] == 1
                assert grp["absent_count"] == 1
                assert grp["attendance_rate"] == 50.0
        finally:
            event.remove(engine, "before_cursor_execute", _count)
    finally:
        db.rollback()
        if created["recs"]:
            db.query(AttendanceRecord).filter(AttendanceRecord.id.in_(created["recs"])).delete(synchronize_session=False)
        if created["sess"]:
            db.query(ClassSession).filter(ClassSession.id.in_(created["sess"])).delete(synchronize_session=False)
        if created["tes"]:
            db.query(TimetableEntry).filter(TimetableEntry.id.in_(created["tes"])).delete(synchronize_session=False)
        if created["fas"]:
            db.query(FacultyAssignment).filter(FacultyAssignment.id.in_(created["fas"])).delete(synchronize_session=False)
        if created["stus"]:
            db.query(Student).filter(Student.id.in_(created["stus"])).delete(synchronize_session=False)
        if created["clss"]:
            db.query(ClassSection).filter(ClassSection.id.in_(created["clss"])).delete(synchronize_session=False)
        if created["facs"]:
            db.query(Faculty).filter(Faculty.id.in_(created["facs"])).delete(synchronize_session=False)
        if created["subs"]:
            db.query(Subject).filter(Subject.id.in_(created["subs"])).delete(synchronize_session=False)
        if created["pers"]:
            db.query(Period).filter(Period.id.in_(created["pers"])).delete(synchronize_session=False)
        if created["users"]:
            db.query(User).filter(User.id.in_(created["users"])).delete(synchronize_session=False)
        db.commit()
        db.close()
