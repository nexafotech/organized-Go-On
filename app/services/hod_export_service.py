"""
HOD Departmental Excel & PDF Export Service.
Generates authoritative .xlsx and .pdf reports strictly scoped to the HOD's authorized department,
supporting advanced filtering across Class, Date Range, Year of Study, Subject, Faculty, Attendance Status, and Search.
"""
from __future__ import annotations
import io
import re
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from xml.sax.saxutils import escape as _rl_xml_escape


def _xml_esc(value: Any) -> str:
    """Escape dynamic text for ReportLab Paragraph XML markup."""
    return _rl_xml_escape("" if value is None else str(value))

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from app.models.student import Student
from app.models.academic import ClassSection, Subject, Period, TimetableEntry, FacultyAssignment
from app.models.attendance import ClassSession, AttendanceRecord, AttendanceStatus, SessionStatus
from app.models.hod import FacultySubstitution, SubstitutionStatus
from app.models.user import Faculty, User
from app.engines.policy_engine import AttendancePolicyEngine, get_active_policy, _status_counts, _safe_percentage
from app.engines.timetable_engine import get_ist_now


def extract_year_number(year_str: Optional[str]) -> Optional[int]:
    """Extracts integer year of study (1, 2, 3, 4) from a year string."""
    if not year_str or year_str == "All Years":
        return None
    s = str(year_str).strip().lower()
    if "1" in s or "first" in s or ("i" in s and not "ii" in s and not "iii" in s):
        return 1
    if "2" in s or "second" in s or ("ii" in s and not "iii" in s):
        return 2
    if "3" in s or "third" in s or "iii" in s:
        return 3
    if "4" in s or "fourth" in s or "iv" in s:
        return 4
    return None


def class_matches_year(c: ClassSection, y_num: int) -> bool:
    """Matches class section against year of study without Roman numeral collision."""
    if not c or not y_num:
        return True
    roman = ["", "I", "II", "III", "IV"][y_num] if 1 <= y_num <= 4 else ""
    target_texts = [c.grade_level or "", c.academic_year or "", c.name or ""]
    combined = " ".join(target_texts)
    patterns = [
        rf"\b{y_num}(st|nd|rd|th)?\s+Year\b",
        rf"\bYear\s+{y_num}\b",
        rf"\b{roman}\s+Year\b" if roman else "",
        rf"\bYear\s+{roman}\b" if roman else ""
    ]
    for pat in patterns:
        if pat and re.search(pat, combined, re.IGNORECASE):
            return True
    return False


def build_hod_attendance_dataset(
    db: Session,
    department: str,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    class_id: Optional[int] = None,
    year: Optional[str] = None,
    subject_id: Optional[int] = None,
    faculty_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
) -> Dict[str, Any]:
    """Unified query builder returning structured attendance data strictly scoped to HOD department."""
    # Date normalization
    effective_from = from_date or get_ist_now().strftime("%Y-%m-%d")
    effective_to = to_date or effective_from
    if effective_to < effective_from:
        effective_from, effective_to = effective_to, effective_from

    # 1. Base query for attendance records
    q = (
        db.query(AttendanceRecord, Student, ClassSection, ClassSession)
        .join(Student, AttendanceRecord.student_id == Student.id)
        .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
        .outerjoin(ClassSection, Student.class_id == ClassSection.id)
        .outerjoin(TimetableEntry, ClassSession.timetable_entry_id == TimetableEntry.id)
        .outerjoin(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
        .filter(
            Student.department == department,
            Student.is_deleted == False,
            ClassSession.status != SessionStatus.CANCELLED,
        )
        .filter(ClassSession.date >= effective_from, ClassSession.date <= effective_to)
    )

    # Class filter
    selected_class_name = "All Classes"
    if class_id:
        q = q.filter(Student.class_id == class_id)
        cs_obj = db.query(ClassSection).filter(ClassSection.id == class_id).first()
        if cs_obj:
            selected_class_name = cs_obj.name

    # Year filter
    y_num = extract_year_number(year)
    if y_num:
        classes = db.query(ClassSection).all()
        matching_class_ids = [c.id for c in classes if class_matches_year(c, y_num)]
        q = q.filter(Student.class_id.in_(matching_class_ids))

    # Subject filter
    selected_subject_name = "All Subjects"
    if subject_id:
        q = q.filter(FacultyAssignment.subject_id == subject_id)
        subj_obj = db.query(Subject).filter(Subject.id == subject_id).first()
        if subj_obj:
            selected_subject_name = subj_obj.name

    # Faculty filter
    selected_faculty_name = "All Faculty"
    if faculty_id:
        q = q.filter(or_(ClassSession.faculty_id == faculty_id, FacultyAssignment.faculty_id == faculty_id))
        fac_obj = db.query(Faculty).filter(Faculty.id == faculty_id).first()
        if fac_obj:
            selected_faculty_name = fac_obj.full_name

    # Status filter
    if status and status != "All Statuses" and status != "All":
        st_clean = status.upper().strip()
        if st_clean == "PRESENT":
            q = q.filter(AttendanceRecord.status.in_([AttendanceStatus.PRESENT, AttendanceStatus.OD]))
        elif st_clean == "ABSENT":
            q = q.filter(AttendanceRecord.status == AttendanceStatus.ABSENT)
        elif st_clean == "OD":
            q = q.filter(AttendanceRecord.status == AttendanceStatus.OD)

    # Student search
    if search and search.strip():
        term = f"%{search.strip()}%"
        q = q.filter(or_(Student.full_name.ilike(term), Student.roll_number.ilike(term)))

    # Fetch matching records
    raw_records = q.order_by(ClassSession.date.desc(), Student.roll_number.asc()).all()

    # Build detailed records list
    policy = get_active_policy(db)
    records_list = []
    unique_students = set()
    unique_sessions = set()
    raw_att_records = [rec for (rec, _, _, _) in raw_records]
    summary_counts = _status_counts(raw_att_records, policy)
    present_cnt = summary_counts["present"]
    absent_cnt = summary_counts["absent"]
    total_marked = summary_counts["total"]

    for idx, (rec, stu, cs, sess) in enumerate(raw_records, 1):
        unique_students.add(stu.id)
        unique_sessions.add(sess.id)

        st_val = rec.status.value if hasattr(rec.status, "value") else str(rec.status)

        # Subject & Faculty name resolution
        subj_name = "Class Session"
        fac_name = "—"
        if sess.timetable_entry and sess.timetable_entry.assignment:
            assign = sess.timetable_entry.assignment
            if assign.subject:
                subj_name = assign.subject.name
            if assign.faculty:
                fac_name = assign.faculty.full_name
        elif sess.faculty:
            fac_name = sess.faculty.full_name

        records_list.append({
            "id": idx,
            "roll_number": stu.roll_number,
            "student_name": stu.full_name,
            "class_name": cs.name if cs else "—",
            "year": cs.grade_level if cs and cs.grade_level else (cs.academic_year if cs else "—"),
            "subject_name": subj_name,
            "faculty_name": fac_name,
            "date": sess.date,
            "status": st_val,
            "marked_at": rec.marked_at.strftime("%H:%M:%S") if rec.marked_at else "—"
        })

    # Summary metrics
    att_rate = _safe_percentage(present_cnt, total_marked) if total_marked > 0 else 0.0

    # Build Class Summaries
    class_summaries = []
    dept_classes = db.query(ClassSection).order_by(ClassSection.name.asc()).all()
    for c in dept_classes:
        # Check if class belongs to this department
        c_stus = db.query(Student).filter(Student.class_id == c.id, Student.department == department, Student.is_deleted == False).all()
        if not c_stus:
            continue

        if class_id and c.id != class_id:
            continue
        if y_num and not class_matches_year(c, y_num):
            continue

        c_recs = [r for r in records_list if r["class_name"] == c.name]
        c_pres = sum(1 for r in c_recs if r["status"] in ("PRESENT", "OD"))
        c_abs = sum(1 for r in c_recs if r["status"] == "ABSENT")
        c_total = c_pres + c_abs
        c_rate = f"{round((c_pres / c_total) * 100.0, 1)}%" if c_total > 0 else "N/A"
        c_sess_cnt = len(set(r["date"] + r["subject_name"] for r in c_recs))

        status_label = "Completed" if len(c_recs) > 0 else "No sessions in range"

        class_summaries.append({
            "class_id": c.id,
            "class_name": c.name,
            "year": c.grade_level or c.academic_year or "—",
            "enrolled": len(c_stus),
            "sessions": c_sess_cnt,
            "present": c_pres,
            "absent": c_abs,
            "rate": c_rate,
            "status": status_label
        })

    return {
        "department": department,
        "from_date": effective_from,
        "to_date": effective_to,
        "class_id": class_id,
        "class_name": selected_class_name,
        "year": year or "All Years",
        "subject_id": subject_id,
        "subject_name": selected_subject_name,
        "faculty_id": faculty_id,
        "faculty_name": selected_faculty_name,
        "status": status or "All Statuses",
        "search": search or "",
        "total_students": len(unique_students),
        "total_sessions": len(unique_sessions),
        "present_count": present_cnt,
        "absent_count": absent_cnt,
        "attendance_rate": att_rate,
        "records_count": len(records_list),
        "class_summaries": class_summaries,
        "records": records_list
    }


def build_hod_substitutions_dataset(
    db: Session,
    department: str,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    class_id: Optional[int] = None,
    original_faculty_id: Optional[int] = None,
    substitute_faculty_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    status: Optional[str] = None,
) -> Dict[str, Any]:
    """Unified query builder returning faculty substitution records strictly scoped to HOD department."""
    q = (
        db.query(FacultySubstitution)
        .filter(FacultySubstitution.department == department)
        .order_by(FacultySubstitution.date.desc(), FacultySubstitution.period_id.asc())
    )

    if from_date:
        q = q.filter(FacultySubstitution.date >= from_date)
    if to_date:
        q = q.filter(FacultySubstitution.date <= to_date)
    if class_id:
        q = q.filter(FacultySubstitution.class_id == class_id)
    if original_faculty_id:
        q = q.filter(FacultySubstitution.absent_faculty_id == original_faculty_id)
    if substitute_faculty_id:
        q = q.filter(FacultySubstitution.substitute_faculty_id == substitute_faculty_id)
    if subject_id:
        q = q.filter(FacultySubstitution.subject_id == subject_id)
    if status and status != "All Statuses" and status != "All":
        st_clean = status.upper().strip()
        q = q.filter(FacultySubstitution.status == st_clean)

    subs = q.all()

    # Active filter names
    class_name = "All Classes"
    if class_id:
        cs = db.query(ClassSection).filter(ClassSection.id == class_id).first()
        if cs: class_name = cs.name

    orig_fac_name = "All Faculty"
    if original_faculty_id:
        f = db.query(Faculty).filter(Faculty.id == original_faculty_id).first()
        if f: orig_fac_name = f.full_name

    sub_fac_name = "All Faculty"
    if substitute_faculty_id:
        f = db.query(Faculty).filter(Faculty.id == substitute_faculty_id).first()
        if f: sub_fac_name = f.full_name

    subj_name = "All Subjects"
    if subject_id:
        s = db.query(Subject).filter(Subject.id == subject_id).first()
        if s: subj_name = s.name

    records = []
    for idx, s in enumerate(subs, 1):
        status_val = s.status.value if hasattr(s.status, "value") else str(s.status)
        records.append({
            "id": idx,
            "date": s.date,
            "period": s.period.name if s.period else f"Period {s.period_id}",
            "class_name": s.class_section.name if s.class_section else "—",
            "subject_name": s.subject.name if s.subject else "—",
            "absent_faculty": s.absent_faculty.full_name if s.absent_faculty else "—",
            "substitute_faculty": s.substitute_faculty.full_name if s.substitute_faculty else "—",
            "status": status_val,
            "reason": s.reason or "—"
        })

    return {
        "department": department,
        "from_date": from_date or "All Dates",
        "to_date": to_date or "All Dates",
        "class_id": class_id,
        "class_name": class_name,
        "original_faculty_id": original_faculty_id,
        "original_faculty_name": orig_fac_name,
        "substitute_faculty_id": substitute_faculty_id,
        "substitute_faculty_name": sub_fac_name,
        "subject_id": subject_id,
        "subject_name": subj_name,
        "status": status or "All Statuses",
        "records_count": len(records),
        "records": records
    }


def export_hod_attendance_excel(
    db: Session,
    department: str,
    date_str: Optional[str] = None,
    class_id: Optional[int] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    year: Optional[str] = None,
    subject_id: Optional[int] = None,
    faculty_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
) -> bytes:
    """Generates Department Attendance Report in Excel workbook with Summary & Detailed Sheets."""
    f_date = from_date or date_str or get_ist_now().strftime("%Y-%m-%d")
    t_date = to_date or f_date

    data = build_hod_attendance_dataset(
        db=db,
        department=department,
        from_date=f_date,
        to_date=t_date,
        class_id=class_id,
        year=year,
        subject_id=subject_id,
        faculty_id=faculty_id,
        status=status,
        search=search
    )

    wb = Workbook()

    # ── SHEET 1: SUMMARY ──────────────────────────────────────────────────────
    ws_summary = wb.active
    ws_summary.title = "Department Attendance"
    ws_summary.views.sheetView[0].showGridLines = True

    header_fill = PatternFill(start_color="2B1A13", end_color="2B1A13", fill_type="solid")
    header_font = Font(name="Arial", size=11, bold=True, color="FFF8F0")
    title_font = Font(name="Arial", size=14, bold=True, color="2B1A13")
    sub_font = Font(name="Arial", size=10, italic=True, color="6B5B52")
    thin_border = Border(
        left=Side(style="thin", color="DCCFBF"),
        right=Side(style="thin", color="DCCFBF"),
        top=Side(style="thin", color="DCCFBF"),
        bottom=Side(style="thin", color="DCCFBF")
    )

    ws_summary.merge_cells("A1:H1")
    ws_summary["A1"] = f"Go-On Attendance Report — Department of {department}"
    ws_summary["A1"].font = title_font
    ws_summary["A1"].alignment = Alignment(horizontal="center", vertical="center")

    date_label = data["from_date"] if data["from_date"] == data["to_date"] else f"{data['from_date']} to {data['to_date']}"
    filters_desc = f"Class: {data['class_name']} | Year: {data['year']} | Subj: {data['subject_name']} | Fac: {data['faculty_name']} | Status: {data['status']}"
    
    ws_summary.merge_cells("A2:H2")
    ws_summary["A2"] = f"Date Range: {date_label} | Filters: {filters_desc} | Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}"
    ws_summary["A2"].font = sub_font
    ws_summary["A2"].alignment = Alignment(horizontal="center", vertical="center")

    # KPI summary banner
    ws_summary.merge_cells("A4:B4")
    ws_summary["A4"] = "Total Students Included"
    ws_summary["A4"].font = Font(name="Arial", size=10, bold=True)
    ws_summary["C4"] = data["total_students"]
    ws_summary["C4"].font = Font(name="Arial", size=11, bold=True, color="1E1A18")

    ws_summary.merge_cells("D4:E4")
    ws_summary["D4"] = "Total Class Sessions"
    ws_summary["D4"].font = Font(name="Arial", size=10, bold=True)
    ws_summary["F4"] = data["total_sessions"]
    ws_summary["F4"].font = Font(name="Arial", size=11, bold=True, color="1E1A18")

    ws_summary.merge_cells("G4:G4")
    ws_summary["G4"] = "Overall Attendance Rate"
    ws_summary["G4"].font = Font(name="Arial", size=10, bold=True)
    ws_summary["H4"] = f"{data['attendance_rate']}%"
    ws_summary["H4"].font = Font(name="Arial", size=12, bold=True, color="1B5E20")

    ws_summary.merge_cells("A5:B5")
    ws_summary["A5"] = "Total Present / OD Marks"
    ws_summary["C5"] = data["present_count"]
    ws_summary.merge_cells("D5:E5")
    ws_summary["D5"] = "Total Absent Marks"
    ws_summary["F5"] = data["absent_count"]

    # Table headers for Class Breakdown
    summary_headers = ["Class / Section", "Year", "Enrolled", "Sessions Held", "Present", "Absent", "Attendance %", "Status"]
    for col_idx, h in enumerate(summary_headers, 1):
        cell = ws_summary.cell(row=7, column=col_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    s_row = 8
    for item in data["class_summaries"]:
        ws_summary.cell(row=s_row, column=1, value=item["class_name"]).alignment = Alignment(horizontal="left")
        ws_summary.cell(row=s_row, column=2, value=item["year"]).alignment = Alignment(horizontal="center")
        ws_summary.cell(row=s_row, column=3, value=item["enrolled"]).alignment = Alignment(horizontal="center")
        ws_summary.cell(row=s_row, column=4, value=item["sessions"]).alignment = Alignment(horizontal="center")
        ws_summary.cell(row=s_row, column=5, value=item["present"]).alignment = Alignment(horizontal="center")
        ws_summary.cell(row=s_row, column=6, value=item["absent"]).alignment = Alignment(horizontal="center")
        
        rate_cell = ws_summary.cell(row=s_row, column=7, value=item["rate"])
        rate_cell.alignment = Alignment(horizontal="center")
        rate_cell.font = Font(name="Arial", size=10, bold=True)

        status_cell = ws_summary.cell(row=s_row, column=8, value=item["status"])
        status_cell.alignment = Alignment(horizontal="center")
        for col_idx in range(1, 9):
            ws_summary.cell(row=s_row, column=col_idx).border = thin_border
        s_row += 1

    if not data["class_summaries"]:
        ws_summary.merge_cells(f"A{s_row}:H{s_row}")
        ws_summary.cell(row=s_row, column=1, value="No classes matched the selected criteria.").alignment = Alignment(horizontal="center")
        s_row += 1

    if not data.get("records") or data.get("total_sessions", 0) == 0:
        ws_summary.merge_cells(f"A{s_row}:H{s_row}")
        emp_cell = ws_summary.cell(row=s_row, column=1, value="No attendance records found for the selected criteria.")
        emp_cell.alignment = Alignment(horizontal="center")
        emp_cell.font = Font(name="Arial", size=10, italic=True)

    for col in ws_summary.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws_summary.column_dimensions[col_letter].width = max(max_len + 3, 14)

    # ── SHEET 2: DETAILED RECORDS ─────────────────────────────────────────────
    ws_detail = wb.create_sheet(title="Detailed Records")
    ws_detail.views.sheetView[0].showGridLines = True

    ws_detail.merge_cells("A1:J1")
    ws_detail["A1"] = f"Go-On Detailed Attendance Logs — Department of {department}"
    ws_detail["A1"].font = title_font
    ws_detail["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws_detail.merge_cells("A2:J2")
    ws_detail["A2"] = f"Date Range: {date_label} | Filters: {filters_desc} | Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}"
    ws_detail["A2"].font = sub_font
    ws_detail["A2"].alignment = Alignment(horizontal="center", vertical="center")

    headers = ["#", "Roll Number", "Student Name", "Class", "Year", "Subject", "Faculty", "Date", "Status", "Marked Time"]
    for col_idx, h in enumerate(headers, 1):
        cell = ws_detail.cell(row=4, column=col_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    d_row = 5
    for rec in data["records"]:
        ws_detail.cell(row=d_row, column=1, value=rec["id"]).alignment = Alignment(horizontal="center")
        ws_detail.cell(row=d_row, column=2, value=rec["roll_number"]).alignment = Alignment(horizontal="center")
        ws_detail.cell(row=d_row, column=3, value=rec["student_name"]).alignment = Alignment(horizontal="left")
        ws_detail.cell(row=d_row, column=4, value=rec["class_name"]).alignment = Alignment(horizontal="left")
        ws_detail.cell(row=d_row, column=5, value=rec["year"]).alignment = Alignment(horizontal="center")
        ws_detail.cell(row=d_row, column=6, value=rec["subject_name"]).alignment = Alignment(horizontal="left")
        ws_detail.cell(row=d_row, column=7, value=rec["faculty_name"]).alignment = Alignment(horizontal="left")
        ws_detail.cell(row=d_row, column=8, value=rec["date"]).alignment = Alignment(horizontal="center")

        st_val = rec["status"]
        st_cell = ws_detail.cell(row=d_row, column=9, value=st_val)
        st_cell.alignment = Alignment(horizontal="center")
        if st_val == "PRESENT":
            st_cell.font = Font(name="Arial", size=10, bold=True, color="1B5E20")
        elif st_val == "ABSENT":
            st_cell.font = Font(name="Arial", size=10, bold=True, color="B71C1C")
        elif st_val == "OD":
            st_cell.font = Font(name="Arial", size=10, bold=True, color="E65100")

        ws_detail.cell(row=d_row, column=10, value=rec["marked_at"]).alignment = Alignment(horizontal="center")

        for col_idx in range(1, 11):
            ws_detail.cell(row=d_row, column=col_idx).border = thin_border

        d_row += 1

    if not data["records"]:
        ws_detail.merge_cells(f"A{d_row}:J{d_row}")
        ws_detail.cell(row=d_row, column=1, value="No attendance records found matching the specified filters.").alignment = Alignment(horizontal="center")

    for col in ws_detail.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws_detail.column_dimensions[col_letter].width = max(max_len + 3, 13)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_hod_attendance_pdf(
    db: Session,
    department: str,
    date_str: Optional[str] = None,
    class_id: Optional[int] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    year: Optional[str] = None,
    subject_id: Optional[int] = None,
    faculty_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
) -> bytes:
    """Generates Department Attendance Report in landscape PDF format."""
    f_date = from_date or date_str or get_ist_now().strftime("%Y-%m-%d")
    t_date = to_date or f_date

    data = build_hod_attendance_dataset(
        db=db,
        department=department,
        from_date=f_date,
        to_date=t_date,
        class_id=class_id,
        year=year,
        subject_id=subject_id,
        faculty_id=faculty_id,
        status=status,
        search=search
    )

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        rightMargin=25,
        leftMargin=25,
        topMargin=25,
        bottomMargin=25
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#2B1A13"),
        alignment=TA_CENTER
    )
    sub_style = ParagraphStyle(
        "DocSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#6B5B52"),
        alignment=TA_CENTER
    )
    section_title = ParagraphStyle(
        "SecTitle",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#2B1A13"),
        alignment=TA_LEFT
    )
    th_style = ParagraphStyle(
        "TH",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#FFF8F0"),
        alignment=TA_CENTER
    )
    td_style = ParagraphStyle(
        "TD",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#2B1A13"),
        alignment=TA_LEFT
    )
    td_center = ParagraphStyle(
        "TDCenter",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#2B1A13"),
        alignment=TA_CENTER
    )

    date_label = data["from_date"] if data["from_date"] == data["to_date"] else f"{data['from_date']} to {data['to_date']}"
    filters_desc = f"Class: {data['class_name']} | Year: {data['year']} | Subj: {data['subject_name']} | Fac: {data['faculty_name']} | Status: {data['status']}"

    elements = []
    elements.append(Paragraph(f"Go-On Attendance Report — Department of {_xml_esc(department)}", title_style))
    elements.append(Spacer(1, 4))
    elements.append(Paragraph(f"Date Range: {_xml_esc(date_label)} &nbsp;|&nbsp; Filters: {_xml_esc(filters_desc)}", sub_style))
    elements.append(Paragraph(f"Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')} &nbsp;|&nbsp; Total Records: {data['records_count']}", sub_style))
    elements.append(Spacer(1, 14))

    # KPI summary table
    kpi_data = [
        [
            Paragraph(f"<b>Total Students:</b> {data['total_students']}", td_center),
            Paragraph(f"<b>Sessions Held:</b> {data['total_sessions']}", td_center),
            Paragraph(f"<b>Present Marks:</b> <font color='#16A34A'><b>{data['present_count']}</b></font>", td_center),
            Paragraph(f"<b>Absent Marks:</b> <font color='#DC2626'><b>{data['absent_count']}</b></font>", td_center),
            Paragraph(f"<b>Attendance Rate:</b> <font color='#16A34A'><b>{data['attendance_rate']}%</b></font>", td_center),
        ]
    ]
    kpi_table = Table(kpi_data, colWidths=[150, 150, 160, 160, 160])
    kpi_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F9F6F0")),
        ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#DCCFBF")),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5DCCE")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(kpi_table)
    elements.append(Spacer(1, 14))

    # Class performance breakdown
    if data["class_summaries"]:
        elements.append(Paragraph("Class Performance Breakdown", section_title))
        elements.append(Spacer(1, 6))

        c_table_data = [[
            Paragraph("Class / Section", th_style),
            Paragraph("Year", th_style),
            Paragraph("Enrolled", th_style),
            Paragraph("Sessions", th_style),
            Paragraph("Present", th_style),
            Paragraph("Absent", th_style),
            Paragraph("Rate (%)", th_style),
            Paragraph("Status", th_style),
        ]]

        for c in data["class_summaries"]:
            c_table_data.append([
                Paragraph(_xml_esc(c["class_name"]), td_style),
                Paragraph(_xml_esc(c["year"]), td_center),
                Paragraph(str(c["enrolled"]), td_center),
                Paragraph(str(c["sessions"]), td_center),
                Paragraph(f"<font color='#16A34A'><b>{c['present']}</b></font>", td_center),
                Paragraph(f"<font color='#DC2626'><b>{c['absent']}</b></font>", td_center),
                Paragraph(f"<b>{_xml_esc(c['rate'])}</b>", td_center),
                Paragraph(_xml_esc(c["status"]), td_center),
            ])

        c_table = Table(c_table_data, colWidths=[200, 70, 70, 70, 80, 80, 90, 120])
        c_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2B1A13")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DCCFBF")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        elements.append(c_table)
        elements.append(Spacer(1, 14))

    # Detailed attendance logs
    elements.append(Paragraph(f"Detailed Student Attendance Logs ({data['records_count']} Records)", section_title))
    elements.append(Spacer(1, 6))

    d_table_data = [[
        Paragraph("#", th_style),
        Paragraph("Roll No", th_style),
        Paragraph("Student Name", th_style),
        Paragraph("Class", th_style),
        Paragraph("Subject", th_style),
        Paragraph("Faculty", th_style),
        Paragraph("Date", th_style),
        Paragraph("Status", th_style),
        Paragraph("Marked At", th_style),
    ]]

    for r in data["records"]:
        st_color = "#16A34A" if r["status"] in ("PRESENT", "OD") else "#DC2626"
        d_table_data.append([
            Paragraph(str(r["id"]), td_center),
            Paragraph(_xml_esc(r["roll_number"]), td_center),
            Paragraph(_xml_esc(r["student_name"]), td_style),
            Paragraph(_xml_esc(r["class_name"]), td_style),
            Paragraph(_xml_esc(r["subject_name"]), td_style),
            Paragraph(_xml_esc(r["faculty_name"]), td_style),
            Paragraph(_xml_esc(r["date"]), td_center),
            Paragraph(f"<font color='{st_color}'><b>{_xml_esc(r['status'])}</b></font>", td_center),
            Paragraph(_xml_esc(r["marked_at"]), td_center),
        ])

    if not data["records"]:
        d_table_data.append([
            Paragraph("No attendance records found matching the specified filters.", td_center),
            Paragraph("", td_center), Paragraph("", td_center), Paragraph("", td_center),
            Paragraph("", td_center), Paragraph("", td_center), Paragraph("", td_center),
            Paragraph("", td_center), Paragraph("", td_center)
        ])

    d_table = Table(d_table_data, colWidths=[25, 75, 120, 120, 140, 110, 65, 60, 65], repeatRows=1)
    d_style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2B1A13")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DCCFBF")),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if not data["records"]:
        d_style.append(("SPAN", (0, 1), (-1, 1)))
    d_table.setStyle(TableStyle(d_style))
    elements.append(d_table)

    doc.build(elements)
    return buf.getvalue()


def export_hod_substitutions_excel(
    db: Session,
    department: str,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    class_id: Optional[int] = None,
    original_faculty_id: Optional[int] = None,
    substitute_faculty_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    status: Optional[str] = None,
) -> bytes:
    """Generates filtered faculty substitution history in Excel workbook."""
    data = build_hod_substitutions_dataset(
        db=db,
        department=department,
        from_date=from_date,
        to_date=to_date,
        class_id=class_id,
        original_faculty_id=original_faculty_id,
        substitute_faculty_id=substitute_faculty_id,
        subject_id=subject_id,
        status=status
    )

    wb = Workbook()
    ws = wb.active
    ws.title = "Faculty Substitutions"
    ws.views.sheetView[0].showGridLines = True

    header_fill = PatternFill(start_color="2B1A13", end_color="2B1A13", fill_type="solid")
    header_font = Font(name="Arial", size=11, bold=True, color="FFF8F0")
    title_font = Font(name="Arial", size=14, bold=True, color="2B1A13")
    sub_font = Font(name="Arial", size=10, italic=True, color="6B5B52")
    thin_border = Border(
        left=Side(style='thin', color='DCCFBF'),
        right=Side(style='thin', color='DCCFBF'),
        top=Side(style='thin', color='DCCFBF'),
        bottom=Side(style='thin', color='DCCFBF')
    )

    ws.merge_cells("A1:I1")
    ws["A1"] = f"Go-On Faculty Substitution History — Department of {department}"
    ws["A1"].font = title_font
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")

    date_desc = f"{data['from_date']} to {data['to_date']}" if data['from_date'] != "All Dates" else "All Recorded Dates"
    filter_info = f"Class: {data['class_name']} | Orig: {data['original_faculty_name']} | Sub: {data['substitute_faculty_name']} | Subj: {data['subject_name']} | Status: {data['status']}"

    ws.merge_cells("A2:I2")
    ws["A2"] = f"Date Range: {date_desc} | Filters: {filter_info} | Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}"
    ws["A2"].font = sub_font
    ws["A2"].alignment = Alignment(horizontal="center", vertical="center")

    headers = ["#", "Date", "Period", "Class", "Subject", "Absent Faculty", "Substitute Faculty", "Status", "Reason"]
    for col_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    current_row = 5
    for r in data["records"]:
        ws.cell(row=current_row, column=1, value=r["id"]).alignment = Alignment(horizontal="center")
        ws.cell(row=current_row, column=2, value=r["date"]).alignment = Alignment(horizontal="center")
        ws.cell(row=current_row, column=3, value=r["period"]).alignment = Alignment(horizontal="center")
        ws.cell(row=current_row, column=4, value=r["class_name"]).alignment = Alignment(horizontal="left")
        ws.cell(row=current_row, column=5, value=r["subject_name"]).alignment = Alignment(horizontal="left")
        ws.cell(row=current_row, column=6, value=r["absent_faculty"]).alignment = Alignment(horizontal="left")
        ws.cell(row=current_row, column=7, value=r["substitute_faculty"]).alignment = Alignment(horizontal="left")

        st_val = r["status"]
        st_cell = ws.cell(row=current_row, column=8, value=st_val)
        st_cell.alignment = Alignment(horizontal="center")
        if st_val == "CONFIRMED":
            st_cell.font = Font(name="Arial", size=10, bold=True, color="1B5E20")
        elif st_val == "CANCELLED":
            st_cell.font = Font(name="Arial", size=10, bold=True, color="B71C1C")
        else:
            st_cell.font = Font(name="Arial", size=10, bold=True, color="E65100")

        ws.cell(row=current_row, column=9, value=r["reason"]).alignment = Alignment(horizontal="left")

        for col_idx in range(1, 10):
            ws.cell(row=current_row, column=col_idx).border = thin_border

        current_row += 1

    if not data["records"]:
        ws.merge_cells(f"A{current_row}:I{current_row}")
        ws.cell(row=current_row, column=1, value="No faculty substitutions found matching the specified filters.").alignment = Alignment(horizontal="center")

    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_hod_substitutions_pdf(
    db: Session,
    department: str,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    class_id: Optional[int] = None,
    original_faculty_id: Optional[int] = None,
    substitute_faculty_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    status: Optional[str] = None,
) -> bytes:
    """Generates filtered faculty substitution history in landscape PDF."""
    data = build_hod_substitutions_dataset(
        db=db,
        department=department,
        from_date=from_date,
        to_date=to_date,
        class_id=class_id,
        original_faculty_id=original_faculty_id,
        substitute_faculty_id=substitute_faculty_id,
        subject_id=subject_id,
        status=status
    )

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=20,
        rightMargin=20,
        topMargin=20,
        bottomMargin=20
    )
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'DocTitle', parent=styles['Heading1'],
        fontName='Helvetica-Bold', fontSize=16, leading=20,
        textColor=colors.HexColor('#2B1A13'), alignment=TA_CENTER
    )
    sub_style = ParagraphStyle(
        'DocSub', parent=styles['Normal'],
        fontName='Helvetica', fontSize=10, leading=14,
        textColor=colors.HexColor('#6B5B52'), alignment=TA_CENTER
    )
    cell_style = ParagraphStyle(
        'CellText', parent=styles['Normal'],
        fontName='Helvetica', fontSize=8.5, leading=11,
        textColor=colors.HexColor('#22150F')
    )
    cell_center = ParagraphStyle(
        'CellCenter', parent=styles['Normal'],
        fontName='Helvetica', fontSize=8.5, leading=11,
        textColor=colors.HexColor('#22150F'), alignment=TA_CENTER
    )
    header_cell_style = ParagraphStyle(
        'HeaderCell', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=9, leading=12,
        textColor=colors.HexColor('#FFF8F0'), alignment=TA_CENTER
    )

    date_desc = f"{data['from_date']} to {data['to_date']}" if data['from_date'] != "All Dates" else "All Recorded Dates"
    filter_info = f"Class: {data['class_name']} | Orig: {data['original_faculty_name']} | Sub: {data['substitute_faculty_name']} | Subj: {data['subject_name']} | Status: {data['status']}"

    elements = []
    elements.append(Paragraph(f"Go-On Faculty Substitution History — Department of {_xml_esc(department)}", title_style))
    elements.append(Spacer(1, 4))
    elements.append(Paragraph(f"Date Range: {_xml_esc(date_desc)} &nbsp;|&nbsp; Filters: {_xml_esc(filter_info)}", sub_style))
    elements.append(Paragraph(f"Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')} &nbsp;|&nbsp; Total Records: {data['records_count']}", sub_style))
    elements.append(Spacer(1, 14))

    table_data = [[
        Paragraph("#", header_cell_style),
        Paragraph("Date", header_cell_style),
        Paragraph("Period", header_cell_style),
        Paragraph("Class", header_cell_style),
        Paragraph("Subject", header_cell_style),
        Paragraph("Absent Faculty", header_cell_style),
        Paragraph("Substitute Faculty", header_cell_style),
        Paragraph("Status", header_cell_style),
        Paragraph("Reason", header_cell_style),
    ]]

    for r in data["records"]:
        status_val = r["status"]
        st_color = "#16A34A" if status_val == "CONFIRMED" else ("#DC2626" if status_val == "CANCELLED" else "#E65100")
        table_data.append([
            Paragraph(str(r["id"]), cell_center),
            Paragraph(_xml_esc(r["date"]), cell_center),
            Paragraph(_xml_esc(r["period"]), cell_center),
            Paragraph(_xml_esc(r["class_name"]), cell_style),
            Paragraph(_xml_esc(r["subject_name"]), cell_style),
            Paragraph(_xml_esc(r["absent_faculty"]), cell_style),
            Paragraph(_xml_esc(r["substitute_faculty"]), cell_style),
            Paragraph(f"<font color='{st_color}'><b>{_xml_esc(status_val)}</b></font>", cell_center),
            Paragraph(_xml_esc(r["reason"]), cell_style),
        ])

    is_empty = (len(data["records"]) == 0)
    if is_empty:
        table_data.append([Paragraph("No faculty substitutions found matching the specified filters.", cell_center)] + [Paragraph("", cell_style)] * 8)

    col_widths = [25, 70, 55, 105, 125, 115, 115, 65, 125]
    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    t_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2B1A13')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#DCCFBF')),
    ]
    if is_empty:
        t_style.append(('SPAN', (0, 1), (-1, 1)))
        t_style.append(('ALIGN', (0, 1), (-1, 1), 'CENTER'))
    t.setStyle(TableStyle(t_style))
    elements.append(t)
    doc.build(elements)
    return buf.getvalue()


def build_hod_students_dataset(
    db: Session,
    department: str,
    class_id: Optional[int] = None,
    search: Optional[str] = None,
    shortage_only: bool = False,
    semester: Optional[str] = None,
) -> Dict[str, Any]:
    """Extracts department students with cumulative attendance, class, and shortage status."""
    query = (
        db.query(Student)
        .outerjoin(ClassSection, Student.class_id == ClassSection.id)
        .filter(
            Student.department == department,
            Student.is_active == True,
            Student.is_deleted == False
        )
    )

    selected_class_name = "All Department Classes"
    if class_id:
        query = query.filter(Student.class_id == class_id)
        c_obj = db.query(ClassSection).filter(ClassSection.id == class_id).first()
        if c_obj:
            selected_class_name = c_obj.name

    if semester:
        query = query.filter(Student.semester == semester)

    if search and search.strip():
        search_term = f"%{search.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(Student.full_name).like(search_term),
                func.lower(Student.roll_number).like(search_term),
                func.lower(Student.email).like(search_term)
            )
        )

    students = query.order_by(Student.roll_number.asc()).all()

    policy_engine = AttendancePolicyEngine(db)
    shortage_thresh = policy_engine.policy.minimum_percentage
    batch_att = policy_engine.calculate_students_attendance_batch([s.id for s in students])

    student_items = []
    shortage_count = 0
    for s in students:
        st_att = batch_att.get(s.id) or policy_engine.calculate_student_attendance(s.id)
        pct = st_att["percentage"]
        total_cls = st_att["total"]
        attended_cls = st_att["present"]
        is_shortage = pct < shortage_thresh and total_cls > 0
        if is_shortage:
            shortage_count += 1

        if shortage_only and not is_shortage:
            continue

        c_name = s.class_section.name if s.class_section else "—"
        year_str = (s.class_section.grade_level or s.class_section.academic_year or "—") if s.class_section else "—"

        student_items.append({
            "idx": len(student_items) + 1,
            "id": s.id,
            "roll_number": s.roll_number,
            "full_name": s.full_name,
            "email": s.email or "—",
            "phone": s.phone or "—",
            "class_id": s.class_id,
            "class_name": c_name,
            "year": year_str,
            "semester": s.semester or "—",
            "department": s.department,
            "attendance_percentage": pct,
            "total_classes": total_cls,
            "attended_classes": attended_cls,
            "is_shortage": is_shortage,
            "shortage_status": "Shortage (<75%)" if is_shortage else "Normal",
        })

    return {
        "department": department,
        "class_id": class_id,
        "class_name": selected_class_name,
        "search": search or "",
        "shortage_only": shortage_only,
        "total_students": len(student_items),
        "shortage_count": shortage_count,
        "items": student_items,
    }


def export_hod_students_excel(
    db: Session,
    department: str,
    class_id: Optional[int] = None,
    search: Optional[str] = None,
    shortage_only: bool = False,
    semester: Optional[str] = None,
) -> bytes:
    """Generates formatted Excel workbook containing the active filtered student list."""
    data = build_hod_students_dataset(
        db=db,
        department=department,
        class_id=class_id,
        search=search,
        shortage_only=shortage_only,
        semester=semester
    )

    wb = Workbook()
    ws = wb.active
    ws.title = "Department Students"
    ws.views.sheetView[0].showGridLines = True

    header_fill = PatternFill(start_color="2B1A13", end_color="2B1A13", fill_type="solid")
    header_font = Font(name="Arial", size=11, bold=True, color="FFF8F0")
    title_font = Font(name="Arial", size=14, bold=True, color="2B1A13")
    sub_font = Font(name="Arial", size=10, italic=True, color="6B5B52")
    thin_border = Border(
        left=Side(style='thin', color='DCCFBF'),
        right=Side(style='thin', color='DCCFBF'),
        top=Side(style='thin', color='DCCFBF'),
        bottom=Side(style='thin', color='DCCFBF')
    )

    ws.merge_cells("A1:L1")
    ws["A1"] = f"Go-On Student List — Department of {department}"
    ws["A1"].font = title_font
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")

    filter_desc = f"Class: {data['class_name']} | Shortage Only: {'Yes (<75%)' if shortage_only else 'No (All)'} | Search: {data['search'] or 'None'} | Total Records: {data['total_students']}"
    ws.merge_cells("A2:L2")
    ws["A2"] = f"Filter Scope: {filter_desc} | Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}"
    ws["A2"].font = sub_font
    ws["A2"].alignment = Alignment(horizontal="center", vertical="center")

    headers = [
        "#", "Roll Number", "Student Name", "Class / Section", "Year", "Semester",
        "Email", "Phone", "Attended", "Total Sessions", "Attendance Rate", "Status"
    ]
    for col_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border
    ws.row_dimensions[4].height = 24

    zebra_fill = PatternFill(start_color="F9F6F0", end_color="F9F6F0", fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
    red_font = Font(name="Arial", size=10, bold=True, color="DC2626")
    green_font = Font(name="Arial", size=10, bold=True, color="16A34A")

    if data["total_students"] == 0:
        ws.merge_cells("A5:L5")
        ws["A5"] = "No students found matching the specified filters."
        ws["A5"].alignment = Alignment(horizontal="center", vertical="center")
        ws["A5"].font = Font(name="Arial", size=11, italic=True, color="6B5B52")
        ws.row_dimensions[5].height = 28
    else:
        for row_idx, item in enumerate(data["items"], 5):
            fill = zebra_fill if row_idx % 2 == 1 else white_fill
            row_data = [
                item["idx"],
                item["roll_number"],
                item["full_name"],
                item["class_name"],
                item["year"],
                item["semester"],
                item["email"],
                item["phone"],
                item["attended_classes"],
                item["total_classes"],
                f"{item['attendance_percentage']:.1f}%",
                "Shortage Alert" if item["is_shortage"] else "Normal",
            ]
            for col_idx, val in enumerate(row_data, 1):
                cell = ws.cell(row=row_idx, column=col_idx, value=val)
                cell.fill = fill
                cell.border = thin_border
                cell.font = Font(name="Arial", size=10)
                if col_idx in (1, 2, 5, 6, 9, 10):
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                elif col_idx in (11, 12):
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                    cell.font = red_font if item["is_shortage"] else green_font
                else:
                    cell.alignment = Alignment(horizontal="left", vertical="center")
            ws.row_dimensions[row_idx].height = 20

    # Auto-adjust column widths
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.row > 2 and cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max(max_len + 3, 10)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_hod_students_pdf(
    db: Session,
    department: str,
    class_id: Optional[int] = None,
    search: Optional[str] = None,
    shortage_only: bool = False,
    semester: Optional[str] = None,
) -> bytes:
    """Generates landscape A4 PDF containing the active filtered student list."""
    data = build_hod_students_dataset(
        db=db,
        department=department,
        class_id=class_id,
        search=search,
        shortage_only=shortage_only,
        semester=semester
    )

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=20,
        rightMargin=20,
        topMargin=20,
        bottomMargin=20
    )
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'DocTitle', parent=styles['Heading1'],
        fontName='Helvetica-Bold', fontSize=16, leading=20,
        textColor=colors.HexColor('#2B1A13'), alignment=TA_CENTER
    )
    sub_style = ParagraphStyle(
        'DocSub', parent=styles['Normal'],
        fontName='Helvetica', fontSize=9.5, leading=13,
        textColor=colors.HexColor('#6B5B52'), alignment=TA_CENTER
    )
    cell_style = ParagraphStyle(
        'CellText', parent=styles['Normal'],
        fontName='Helvetica', fontSize=8, leading=10,
        textColor=colors.HexColor('#22150F')
    )
    cell_center = ParagraphStyle(
        'CellCenter', parent=styles['Normal'],
        fontName='Helvetica', fontSize=8, leading=10,
        textColor=colors.HexColor('#22150F'), alignment=TA_CENTER
    )
    cell_bold_center = ParagraphStyle(
        'CellBoldCenter', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=8, leading=10,
        textColor=colors.HexColor('#22150F'), alignment=TA_CENTER
    )

    elements = []
    elements.append(Paragraph(f"Go-On Student List — Department of {_xml_esc(department)}", title_style))
    elements.append(Spacer(1, 4))

    filter_desc = f"Class: {data['class_name']} | Shortage Only: {'Yes (<75%)' if shortage_only else 'No (All)'} | Search: {data['search'] or 'None'} | Total Records: {data['total_students']}"
    elements.append(Paragraph(f"Filter Scope: {_xml_esc(filter_desc)}", sub_style))
    elements.append(Paragraph(f"Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')} &nbsp;|&nbsp; Department of {_xml_esc(department)}", sub_style))
    elements.append(Spacer(1, 12))

    headers = ["#", "Roll Number", "Student Name", "Class / Section", "Year", "Sem", "Attended / Total", "Attendance %", "Status"]
    table_data = [[Paragraph(f"<b><font color='#FFF8F0'>{h}</font></b>", cell_center) for h in headers]]

    for item in data["items"]:
        is_short = item["is_shortage"]
        st_color = "#DC2626" if is_short else "#16A34A"
        st_text = "Shortage Alert" if is_short else "Normal"
        table_data.append([
            Paragraph(str(item["idx"]), cell_center),
            Paragraph(_xml_esc(item["roll_number"]), cell_bold_center),
            Paragraph(_xml_esc(item["full_name"]), cell_style),
            Paragraph(_xml_esc(item["class_name"]), cell_style),
            Paragraph(_xml_esc(item["year"]), cell_center),
            Paragraph(_xml_esc(item["semester"]), cell_center),
            Paragraph(f"{item['attended_classes']} / {item['total_classes']}", cell_center),
            Paragraph(f"<font color='{st_color}'><b>{item['attendance_percentage']:.1f}%</b></font>", cell_center),
            Paragraph(f"<font color='{st_color}'><b>{st_text}</b></font>", cell_center),
        ])

    is_empty = (data["total_students"] == 0)
    if is_empty:
        table_data.append([Paragraph("No students found matching the specified filters.", cell_center)] + [Paragraph("", cell_style)] * 8)

    col_widths = [25, 85, 155, 175, 60, 35, 95, 80, 85]
    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    t_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2B1A13')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#DCCFBF')),
    ]
    if is_empty:
        t_style.append(('SPAN', (0, 1), (-1, 1)))
        t_style.append(('ALIGN', (0, 1), (-1, 1), 'CENTER'))
    else:
        for r_idx in range(1, len(table_data)):
            if r_idx % 2 == 1:
                t_style.append(('BACKGROUND', (0, r_idx), (-1, r_idx), colors.HexColor('#F9F6F0')))
    t.setStyle(TableStyle(t_style))
    elements.append(t)
    doc.build(elements)
    return buf.getvalue()
