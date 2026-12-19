"""Pass 17 regression tests: all 5 ReportLab PDF generators must escape XML safely
AND render literal characters (e.g. 'R&D <Dept>') verbatim in extracted PDF text.
"""
import base64
import re
import zlib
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
from app.services.admin_export_service import (
    AdminExportPayload,
    ExportTable,
    render_admin_pdf,
)
from app.services.attendance_report_pdf import render_pdf as render_range_pdf
from app.services.attendance_report_service import (
    AttendanceRangeReport,
    DetailRow,
    StudentSummaryRow,
)
from app.services.principal_export_service import (
    export_college_attendance_pdf,
    export_custom_attendance_pdf,
    export_department_performance_pdf,
)

client = TestClient(app)


def _extract_pdf_text_streams(pdf_bytes: bytes) -> str:
    """Pure-Python PDF text extractor for ReportLab PDF streams (ASCII85+Flate / Flate / raw)."""
    chunks = []
    for m in re.finditer(rb"stream\r?\n(.*?)\s*endstream", pdf_bytes, re.DOTALL):
        raw = m.group(1)
        data = raw
        try:
            data = zlib.decompress(data)
        except zlib.error:
            try:
                decoded = base64.a85decode(raw.strip(), adobe=True)
                data = zlib.decompress(decoded)
            except Exception:
                data = raw
        text = data.decode("latin-1", errors="ignore")
        for sm in re.finditer(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)", text):
            s = sm.group(1)
            s = (
                s.replace(r"\(", "(")
                .replace(r"\)", ")")
                .replace(r"\\", "\\")
                .replace(r"\n", "\n")
                .replace(r"\r", "\r")
            )
            chunks.append(s)
    return "".join(chunks)


def test_admin_and_range_pdf_escape_special_markup_and_none():
    """admin_export_service & attendance_report_pdf handle <, >, &, <b>, </font>, and None."""
    payload = AdminExportPayload(
        page="test",
        title="Admin Report — R&D <Dept> <b> </font>",
        filename_prefix="test_admin",
        meta={"Dept": "R&D <Dept>", "Note": "A & B <b>"},
        tables=[
            ExportTable(
                title="Rows <1&2> <b>",
                headers=["Col & <1>", "Val </font>"],
                rows=[
                    ["R&D <Dept>", "<b>Unclosed & </font>"],
                    [None, "x > 1 & y < 2"],
                ],
            )
        ],
    )
    admin_pdf = render_admin_pdf(payload)
    assert admin_pdf.startswith(b"%PDF")
    admin_txt = _extract_pdf_text_streams(admin_pdf)
    assert "R&D <Dept>" in admin_txt
    assert "&amp;" not in admin_txt and "&lt;" not in admin_txt

    report = AttendanceRangeReport(
        institution="College R&D <Dept> & Lab",
        class_name="CSE-A <b>",
        subject_label="Algo </font> & DS",
        subject_code="R&D<1>",
        from_date=date(2026, 12, 1),
        to_date=date(2026, 12, 19),
        generated_at=datetime(2026, 12, 19, 12, 0),
        scope_note="Scope <b> & </font> <note>",
        percentage_basis="Basis R&D <Dept>",
        student_count=1,
        present=1,
        absent=0,
        od=0,
        total_marked=1,
        percentage=100.0,
        has_records=True,
        summary=[
            StudentSummaryRow(
                roll_number="XML-R1",
                full_name="Stu <b> </font> & R&D <Dept>",
                present=1,
                absent=0,
                od=0,
                total_marked=1,
                percentage=100.0,
            )
        ],
        details=[
            DetailRow(
                date=date(2026, 12, 19),
                period_number=1,
                period_name="Period 1",
                subject_code="R&D<1>",
                subject_name="Algo </font> & DS",
                roll_number="XML-R1",
                full_name="Stu <b> </font> & R&D <Dept>",
                status="PRESENT",
            )
        ],
    )
    range_pdf = render_range_pdf(report, compress=False)
    assert range_pdf.startswith(b"%PDF")
    range_txt = _extract_pdf_text_streams(range_pdf)
    assert "R&D <Dept>" in range_txt
    assert "&amp;" not in range_txt and "&lt;" not in range_txt


def test_principal_and_hod_pdfs_escape_and_render_literal_rd_dept():
    """All 3 Principal PDF generators + HOD PDF render 'R&D <Dept>' verbatim (not XML entities)."""
    db = SessionLocal()
    created = {}
    rd_dept = "R&D <Dept>"
    inst = "Synth Inst R&D <Dept> & Co"
    today = date.today().isoformat()
    try:
        pw = get_password_hash("SyntheticTest#2026")
        hod_u = User(username="hod_rd_pdf", email="hod_rd_pdf@synth.local", hashed_password=pw, role=UserRole.HOD, is_active=True, session_token="")
        fac_u = User(username="fac_rd_pdf", email="fac_rd_pdf@synth.local", hashed_password=pw, role=UserRole.FACULTY, is_active=True, session_token="")
        fac2_u = User(username="fac2_rd_pdf", email="fac2_rd_pdf@synth.local", hashed_password=pw, role=UserRole.FACULTY, is_active=True, session_token="")
        stu_u = User(username="stu_rd_pdf", email="stu_rd_pdf@synth.local", hashed_password=pw, role=UserRole.STUDENT, is_active=True, session_token="")
        db.add_all([hod_u, fac_u, fac2_u, stu_u])
        db.flush()

        hod_f = Faculty(user_id=hod_u.id, employee_id="HODRD1", full_name="HOD R&D <b> </font>", department=rd_dept)
        fac_f = Faculty(user_id=fac_u.id, employee_id="FACRD1", full_name="Fac <b> & </font>", department=rd_dept)
        fac2_f = Faculty(user_id=fac2_u.id, employee_id="FACRD2", full_name="Sub <Dept> & Co", department=rd_dept)
        db.add_all([hod_f, fac_f, fac2_f])
        db.flush()

        cls = ClassSection(name="RD-Sec <b>", grade_level=None, academic_year=None)
        subj = Subject(code="RD101", name="Algo </font> & DS")
        period = db.query(Period).order_by(Period.id.asc()).first()
        db.add_all([cls, subj])
        db.flush()

        stu = Student(user_id=stu_u.id, roll_number="RD001", full_name="Stu <b> </font> & <X>", class_id=cls.id, department=rd_dept, semester=None)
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
            od_reason="OD <b> </font> & <X>",
        )
        sub = FacultySubstitution(
            department=rd_dept,
            absent_faculty_id=fac_f.id,
            substitute_faculty_id=fac2_f.id,
            date=today,
            period_id=period.id,
            class_id=cls.id,
            subject_id=subj.id,
            timetable_entry_id=tt.id,
            status=SubstitutionStatus.CONFIRMED,
            reason="Leave <b> </font> & <X>",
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

        # 1. All 3 Principal PDFs
        p1 = export_college_attendance_pdf(db, institution=inst, date_str=today, department=rd_dept, search="<b>")
        p2 = export_department_performance_pdf(db, institution=inst)
        p3 = export_custom_attendance_pdf(db, institution=inst, from_date=today, to_date=today, department=rd_dept)
        for label, pdf_bytes in (("principal_att", p1), ("principal_dept", p2), ("principal_custom", p3)):
            assert pdf_bytes.startswith(b"%PDF"), f"{label} invalid PDF"
            extracted = _extract_pdf_text_streams(pdf_bytes)
            assert "R&D <Dept>" in extracted, f"{label} missing literal 'R&D <Dept>'"
            assert "&amp;" not in extracted and "&lt;" not in extracted, f"{label} leaked escaped entity"

        # 2. HOD PDF via real API route
        hod_hdr = {"Authorization": f"Bearer {create_access_token(str(hod_u.id), 'HOD')}"}
        r_hod = client.get(f"/api/v1/hod/reports/attendance/pdf?from_date={today}&to_date={today}", headers=hod_hdr)
        assert r_hod.status_code == 200 and r_hod.content.startswith(b"%PDF")
        hod_txt = _extract_pdf_text_streams(r_hod.content)
        assert "R&D <Dept>" in hod_txt, "HOD PDF missing literal 'R&D <Dept>'"
        assert "&amp;" not in hod_txt and "&lt;" not in hod_txt, "HOD PDF leaked escaped entity"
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
