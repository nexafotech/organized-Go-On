"""Regression test: all 6 HOD PDF export endpoints must escape dynamic text for ReportLab XML.

Previously, unescaped `<`, `>`, `&`, or mismatched markup tags (e.g. `<b>`, `</font>`)
in department names, student/faculty/subject/class names, reasons, or filter strings
caused uncaught ReportLab ValueError -> HTTP 500 Internal Server Error.
"""
from datetime import date, datetime, timezone
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal
from app.core.security import create_access_token, get_password_hash
from app.models.academic import ClassSection, FacultyAssignment, Period, Subject, TimetableEntry
from app.models.attendance import (
    AttendanceRecord,
    AttendanceStatus,
    ClassSession,
    RecognitionSource,
    SessionStatus,
)
from app.models.hod import FacultySubstitution, SubstitutionStatus
from app.models.student import Student
from app.models.user import Faculty, User, UserRole

client = TestClient(app)


def test_all_hod_pdf_exports_escape_xml_markup_without_500():
    db = SessionLocal()
    created = {}
    bad_dept = "CSE </font> & AI"
    today = date.today().isoformat()
    try:
        pw = get_password_hash("SyntheticTest#2026")
        hod_u = User(username="hod_xml_test", email="hod_xml_test@synth.local", hashed_password=pw, role=UserRole.HOD, is_active=True, session_token="")
        fac_u = User(username="fac_xml_test", email="fac_xml_test@synth.local", hashed_password=pw, role=UserRole.FACULTY, is_active=True, session_token="")
        fac2_u = User(username="fac2_xml_test", email="fac2_xml_test@synth.local", hashed_password=pw, role=UserRole.FACULTY, is_active=True, session_token="")
        stu_u = User(username="stu_xml_test", email="stu_xml_test@synth.local", hashed_password=pw, role=UserRole.STUDENT, is_active=True, session_token="")
        db.add_all([hod_u, fac_u, fac2_u, stu_u])
        db.flush()

        hod_f = Faculty(user_id=hod_u.id, employee_id="HODXML1", full_name="HOD <b>Unclosed", department=bad_dept)
        fac_f = Faculty(user_id=fac_u.id, employee_id="FACXML1", full_name="Fac <b>Name", department=bad_dept)
        fac2_f = Faculty(user_id=fac2_u.id, employee_id="FACXML2", full_name="Sub <font>Name", department=bad_dept)
        db.add_all([hod_f, fac_f, fac2_f])
        db.flush()

        cls = ClassSection(name="CSE-XML <b>Sec", grade_level=None, academic_year=None)
        subj = Subject(code="XML101", name="Algo </font> & DS")
        period = db.query(Period).order_by(Period.id.asc()).first()
        db.add_all([cls, subj])
        db.flush()

        stu = Student(user_id=stu_u.id, roll_number="XML001", full_name="Stu <b>BadTag", class_id=cls.id, department=bad_dept, semester=None)
        db.add(stu)
        db.flush()

        asg = FacultyAssignment(faculty_id=fac_f.id, subject_id=subj.id, class_id=cls.id)
        db.add(asg)
        db.flush()
        tt = TimetableEntry(day_of_week="Saturday", period_id=period.id, assignment_id=asg.id, room="R1")
        db.add(tt)
        db.flush()

        cs = ClassSession(
            timetable_entry_id=tt.id,
            faculty_id=fac_f.id,
            date=today,
            status=SessionStatus.COMPLETED,
            first_submitted_at=datetime.now(timezone.utc),
        )
        db.add(cs)
        db.flush()
        rec = AttendanceRecord(
            session_id=cs.id,
            student_id=stu.id,
            status=AttendanceStatus.OD,
            recognized_via=RecognitionSource.OD_OVERRIDE,
            od_reason="Trip <b>Unclosed & </font>",
        )
        sub = FacultySubstitution(
            department=bad_dept,
            absent_faculty_id=fac_f.id,
            substitute_faculty_id=fac2_f.id,
            date=today,
            period_id=period.id,
            class_id=cls.id,
            subject_id=subj.id,
            timetable_entry_id=tt.id,
            status=SubstitutionStatus.CONFIRMED,
            reason="Leave <b>Unclosed",
            created_by_user_id=hod_u.id,
        )
        db.add_all([rec, sub])
        db.commit()

        created = {
            "sub": sub.id,
            "rec": rec.id,
            "cs": cs.id,
            "tt": tt.id,
            "asg": asg.id,
            "stu": stu.id,
            "subj": subj.id,
            "cls": cls.id,
            "facs": [hod_f.id, fac_f.id, fac2_f.id],
            "users": [hod_u.id, fac_u.id, fac2_u.id, stu_u.id],
        }
        hdr = {"Authorization": f"Bearer {create_access_token(str(hod_u.id), 'HOD')}"}

        endpoints = [
            "/api/v1/hod/students/export/pdf",
            f"/api/v1/hod/reports/attendance/pdf?from_date={today}&to_date={today}",
            f"/api/v1/hod/reports/attendance/pdf?from_date={today}&to_date={today}&status=%3C/font%3E",
            "/api/v1/hod/reports/substitutions/pdf",
            "/api/v1/hod/reports/faculty/pdf?report_type=attendance",
            "/api/v1/hod/reports/faculty/pdf?report_type=substitutions",
            "/api/v1/hod/reports/students/pdf?period=today",
            "/api/v1/hod/reports/students/pdf?period=overall&below_75_only=true",
            f"/api/v1/hod/reports/students/pdf?period=custom&from_date={today}&to_date={today}",
        ]
        for ep in endpoints:
            resp = client.get(ep, headers=hdr)
            assert resp.status_code == 200, f"{ep} returned {resp.status_code}: {resp.text[:250]}"
            assert resp.content.startswith(b"%PDF"), f"{ep} did not return valid PDF bytes"
    finally:
        if created:
            db.query(FacultySubstitution).filter_by(id=created["sub"]).delete()
            db.query(AttendanceRecord).filter_by(id=created["rec"]).delete()
            db.query(ClassSession).filter_by(id=created["cs"]).delete()
            db.query(TimetableEntry).filter_by(id=created["tt"]).delete()
            db.query(FacultyAssignment).filter_by(id=created["asg"]).delete()
            db.query(Student).filter_by(id=created["stu"]).delete()
            db.query(Subject).filter_by(id=created["subj"]).delete()
            db.query(ClassSection).filter_by(id=created["cls"]).delete()
            db.query(Faculty).filter(Faculty.id.in_(created["facs"])).delete(synchronize_session=False)
            db.query(User).filter(User.id.in_(created["users"])).delete(synchronize_session=False)
            db.commit()
        db.close()
