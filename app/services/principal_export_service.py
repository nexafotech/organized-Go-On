"""
Principal College-wide Excel & PDF Export Service.
Generates authoritative .xlsx and .pdf reports for institutional attendance and departmental performance.
"""
from __future__ import annotations
import io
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
from app.models.user import User, Faculty, UserRole
from app.models.student import Student
from app.models.academic import ClassSection, Subject, Period, FacultyAssignment, TimetableEntry
from app.models.attendance import ClassSession, AttendanceRecord, AttendanceStatus, SessionStatus
from app.engines.attendance_engine import resolve_attendance_marker
from app.engines.policy_engine import AttendancePolicyEngine, get_active_policy, _status_counts, _safe_percentage
from app.models.hod import FacultySubstitution


def export_college_attendance_excel(
    db: Session,
    institution: str,
    date_str: str,
    department: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None
) -> bytes:
    """Generates college-wide attendance report in Excel with Class Summary and Detailed Records."""
    wb = Workbook()
    
    # ── SHEET 1: CLASS ATTENDANCE SUMMARY ──
    ws_summary = wb.active
    ws_summary.title = "College Attendance"
    ws_summary.views.sheetView[0].showGridLines = True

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

    ws_summary.merge_cells("A1:I1")
    ws_summary["A1"] = f"Go-On College Attendance Summary — {institution}"
    ws_summary["A1"].font = title_font
    ws_summary["A1"].alignment = Alignment(horizontal="center", vertical="center")

    filter_desc = []
    if department: filter_desc.append(f"Dept: {department}")
    if year: filter_desc.append(f"Year: {year}")
    if class_id: filter_desc.append(f"Class ID: {class_id}")
    if status: filter_desc.append(f"Status: {status}")
    if search: filter_desc.append(f"Search: '{search}'")
    filter_text = " | ".join(filter_desc) if filter_desc else "All Departments & Classes"

    ws_summary.merge_cells("A2:I2")
    ws_summary["A2"] = f"Date: {date_str} | Filters: {filter_text} | Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}"
    ws_summary["A2"].font = sub_font
    ws_summary["A2"].alignment = Alignment(horizontal="center", vertical="center")

    summary_headers = ["Department", "Class / Section", "Year", "Enrolled", "Sessions Held", "Present", "Absent", "Attendance %", "Status"]
    for col_idx, h in enumerate(summary_headers, 1):
        cell = ws_summary.cell(row=4, column=col_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Fetch classes
    classes_q = db.query(ClassSection).order_by(ClassSection.name.asc())
    if class_id:
        classes_q = classes_q.filter(ClassSection.id == class_id)
    if year:
        classes_q = classes_q.filter(
            or_(
                ClassSection.grade_level.ilike(f"%{year}%"),
                ClassSection.academic_year.ilike(f"%{year}%"),
                ClassSection.name.ilike(f"%{year}%")
            )
        )
    all_classes = classes_q.all()

    s_row = 5
    for c in all_classes:
        stus_q = db.query(Student).filter(Student.class_id == c.id, Student.is_deleted == False)
        if department:
            stus_q = stus_q.filter(Student.department == department)
        stus = stus_q.all()
        enrolled_cnt = len(stus)
        c_dept = stus[0].department if stus and stus[0].department else (department or "General")

        if department and not stus:
            continue

        c_sessions = (
            db.query(ClassSession)
            .join(TimetableEntry, ClassSession.timetable_entry_id == TimetableEntry.id)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .filter(FacultyAssignment.class_id == c.id, ClassSession.date == date_str)
            .all()
        )
        sessions_cnt = len(c_sessions)

        stu_ids = [s.id for s in stus]
        c_records = (
            db.query(AttendanceRecord)
            .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
            .filter(ClassSession.date == date_str, AttendanceRecord.student_id.in_(stu_ids))
            .all()
        ) if stu_ids else []

        if sessions_cnt == 0 and len(c_records) > 0:
            rec_sess = list({r.session_id for r in c_records})
            sessions_cnt = len(rec_sess)

        c_pres = sum(1 for r in c_records if r.status in (AttendanceStatus.PRESENT, AttendanceStatus.OD))
        c_abs = sum(1 for r in c_records if r.status == AttendanceStatus.ABSENT)
        valid_marked = c_pres + c_abs

        if sessions_cnt == 0:
            rate_str = "N/A"
            c_status = "No sessions today"
        elif valid_marked == 0:
            rate_str = "0.0%"
            c_status = "Not recorded"
        else:
            pct = round((c_pres / valid_marked) * 100.0, 1)
            rate_str = f"{pct}%"
            completed_cnt = sum(1 for s in c_sessions if s.status == SessionStatus.COMPLETED)
            c_status = "Completed" if completed_cnt == sessions_cnt else "Provisional"

        ws_summary.cell(row=s_row, column=1, value=c_dept).alignment = Alignment(horizontal="left")
        ws_summary.cell(row=s_row, column=2, value=c.name).alignment = Alignment(horizontal="left")
        ws_summary.cell(row=s_row, column=3, value=c.grade_level or c.academic_year or "—").alignment = Alignment(horizontal="center")
        ws_summary.cell(row=s_row, column=4, value=enrolled_cnt).alignment = Alignment(horizontal="center")
        ws_summary.cell(row=s_row, column=5, value=sessions_cnt).alignment = Alignment(horizontal="center")
        ws_summary.cell(row=s_row, column=6, value=c_pres).alignment = Alignment(horizontal="center")
        ws_summary.cell(row=s_row, column=7, value=c_abs).alignment = Alignment(horizontal="center")
        
        rate_cell = ws_summary.cell(row=s_row, column=8, value=rate_str)
        rate_cell.alignment = Alignment(horizontal="center")
        rate_cell.font = Font(name="Arial", size=10, bold=True)

        status_cell = ws_summary.cell(row=s_row, column=9, value=c_status)
        status_cell.alignment = Alignment(horizontal="center")
        if c_status == "Completed":
            status_cell.font = Font(name="Arial", size=10, bold=True, color="1B5E20")
        elif c_status == "No sessions today":
            status_cell.font = Font(name="Arial", size=10, italic=True, color="6B5B52")
        elif c_status == "Not recorded":
            status_cell.font = Font(name="Arial", size=10, bold=True, color="B71C1C")

        for col_idx in range(1, 10):
            ws_summary.cell(row=s_row, column=col_idx).border = thin_border
        s_row += 1

    has_records = db.query(AttendanceRecord.id).join(ClassSession, AttendanceRecord.session_id == ClassSession.id).filter(ClassSession.date == date_str).first() is not None
    if not has_records:
        ws_summary.merge_cells(f"A{s_row}:I{s_row}")
        emp_cell = ws_summary.cell(row=s_row, column=1, value="No attendance records found for the selected criteria.")
        emp_cell.alignment = Alignment(horizontal="center")
        emp_cell.font = Font(name="Arial", size=10, italic=True)
        s_row += 1

    for col in ws_summary.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws_summary.column_dimensions[col_letter].width = max(max_len + 3, 14)

    # ── SHEET 2: DETAILED RECORDS ──
    ws_detail = wb.create_sheet(title="Detailed Records")
    ws_detail.views.sheetView[0].showGridLines = True

    ws_detail.merge_cells("A1:I1")
    ws_detail["A1"] = f"Go-On Detailed Student Attendance Logs — {institution}"
    ws_detail["A1"].font = title_font
    ws_detail["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws_detail.merge_cells("A2:I2")
    ws_detail["A2"] = f"Date: {date_str} | Filters: {filter_text} | Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}"
    ws_detail["A2"].font = sub_font
    ws_detail["A2"].alignment = Alignment(horizontal="center", vertical="center")

    headers = ["#", "Department", "Roll Number", "Student Name", "Class", "Subject / Period", "Status", "Marked By", "Marked Time"]
    for col_idx, h in enumerate(headers, 1):
        cell = ws_detail.cell(row=4, column=col_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    records_q = (
        db.query(AttendanceRecord, Student, ClassSection, ClassSession)
        .join(Student, AttendanceRecord.student_id == Student.id)
        .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
        .outerjoin(ClassSection, Student.class_id == ClassSection.id)
        .filter(
            ClassSession.date == date_str,
            ClassSession.status != SessionStatus.CANCELLED,
            Student.is_deleted == False,
        )
    )

    if department:
        records_q = records_q.filter(Student.department == department)
    if class_id:
        records_q = records_q.filter(Student.class_id == class_id)
    if year:
        records_q = records_q.filter(
            or_(
                ClassSection.grade_level.ilike(f"%{year}%"),
                ClassSection.academic_year.ilike(f"%{year}%"),
                ClassSection.name.ilike(f"%{year}%")
            )
        )
    if status:
        if status.upper() == "PRESENT":
            records_q = records_q.filter(AttendanceRecord.status.in_([AttendanceStatus.PRESENT, AttendanceStatus.OD]))
        elif status.upper() == "ABSENT":
            records_q = records_q.filter(AttendanceRecord.status == AttendanceStatus.ABSENT)
    if search:
        s_term = f"%{search}%"
        records_q = records_q.filter(
            or_(
                Student.full_name.ilike(s_term),
                Student.roll_number.ilike(s_term)
            )
        )

    records = records_q.order_by(Student.department.asc(), Student.roll_number.asc()).all()

    current_row = 5
    user_marker_cache = {}
    for u in db.query(User).all():
        fac = getattr(u, "faculty_profile", None)
        if fac:
            user_marker_cache[u.id] = fac.full_name
        else:
            role_val = u.role.value if hasattr(u.role, "value") else str(u.role)
            if role_val in ("ADMIN", "HOD", "PRINCIPAL"):
                user_marker_cache[u.id] = f"{role_val.capitalize()} ({u.username})"
            else:
                user_marker_cache[u.id] = u.username

    faculty_cache = {f.id: f.full_name for f in db.query(Faculty).all()}

    for idx, (rec, stu, cs, sess) in enumerate(records, 1):
        ws_detail.cell(row=current_row, column=1, value=idx).alignment = Alignment(horizontal="center")
        ws_detail.cell(row=current_row, column=2, value=stu.department or "General").alignment = Alignment(horizontal="left")
        ws_detail.cell(row=current_row, column=3, value=stu.roll_number).alignment = Alignment(horizontal="center")
        ws_detail.cell(row=current_row, column=4, value=stu.full_name).alignment = Alignment(horizontal="left")
        ws_detail.cell(row=current_row, column=5, value=cs.name if cs else "N/A").alignment = Alignment(horizontal="center")

        subj_name = sess.timetable_entry.assignment.subject.name if (sess and sess.timetable_entry and sess.timetable_entry.assignment and sess.timetable_entry.assignment.subject) else "Class Session"
        ws_detail.cell(row=current_row, column=6, value=subj_name).alignment = Alignment(horizontal="left")

        status_val = rec.status.value if hasattr(rec.status, "value") else str(rec.status)
        status_cell = ws_detail.cell(row=current_row, column=7, value=status_val)
        status_cell.alignment = Alignment(horizontal="center")
        if status_val in ("PRESENT", "OD"):
            status_cell.font = Font(name="Arial", size=10, bold=True, color="1B5E20")
        elif status_val == "ABSENT":
            status_cell.font = Font(name="Arial", size=10, bold=True, color="B71C1C")
        elif status_val == "LATE":
            status_cell.font = Font(name="Arial", size=10, bold=True, color="E65100")

        marker_name = "System Auto-recorded"
        if rec.marked_by_user_id and rec.marked_by_user_id in user_marker_cache:
            marker_name = user_marker_cache[rec.marked_by_user_id]
        elif sess:
            if getattr(sess, "submitted_by_faculty_id", None) and sess.submitted_by_faculty_id in faculty_cache:
                marker_name = faculty_cache[sess.submitted_by_faculty_id]
            elif getattr(sess, "faculty_id", None) and sess.faculty_id in faculty_cache:
                marker_name = faculty_cache[sess.faculty_id]
        elif getattr(rec, "marked_by_user", None):
            marker_name, _, _ = resolve_attendance_marker(rec, sess, None)
        ws_detail.cell(row=current_row, column=8, value=marker_name).alignment = Alignment(horizontal="left")

        marked_str = rec.marked_at.strftime("%H:%M:%S") if rec.marked_at else "N/A"
        ws_detail.cell(row=current_row, column=9, value=marked_str).alignment = Alignment(horizontal="center")

        for c_idx in range(1, 10):
            ws_detail.cell(row=current_row, column=c_idx).border = thin_border
        current_row += 1

    if len(records) == 0:
        ws_detail.merge_cells(f"A{current_row}:I{current_row}")
        cell = ws_detail.cell(row=current_row, column=1, value="No attendance records matched the specified criteria for this date.")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.font = Font(name="Arial", size=10, italic=True, color="6B5B52")
        for c_idx in range(1, 10):
            ws_detail.cell(row=current_row, column=c_idx).border = thin_border
        current_row += 1

    for col in ws_detail.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws_detail.column_dimensions[col_letter].width = max(max_len + 3, 12)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_college_attendance_pdf(
    db: Session,
    institution: str,
    date_str: str,
    department: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None
) -> bytes:
    """Generates college-wide attendance report in PDF with Department -> Class Breakdown and Detailed Student Logs."""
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
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=colors.HexColor('#2B1A13'),
        alignment=TA_CENTER
    )
    sub_style = ParagraphStyle(
        'DocSub',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#6B5B52'),
        alignment=TA_CENTER
    )
    section_title = ParagraphStyle(
        'SecTitle',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#2B1A13'),
        alignment=TA_LEFT
    )
    th_style = ParagraphStyle(
        'TH',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=11,
        textColor=colors.HexColor('#FFF8F0'),
        alignment=TA_CENTER
    )
    td_style = ParagraphStyle(
        'TD',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor('#2B1A13'),
        alignment=TA_LEFT
    )
    td_center = ParagraphStyle(
        'TDCenter',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor('#2B1A13'),
        alignment=TA_CENTER
    )

    filter_desc = []
    if department: filter_desc.append(f"Dept: {department}")
    if year: filter_desc.append(f"Year: {year}")
    if class_id: filter_desc.append(f"Class ID: {class_id}")
    if status: filter_desc.append(f"Status: {status}")
    if search: filter_desc.append(f"Search: '{search}'")
    filter_text = " | ".join(filter_desc) if filter_desc else "All Departments & Classes"

    story = [
        Paragraph(f"Go-On College Attendance Report — {_xml_esc(institution)}", title_style),
        Spacer(1, 4),
        Paragraph(f"Date: {_xml_esc(date_str)} | Filters: {_xml_esc(filter_text)} | Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}", sub_style),
        Spacer(1, 14),
        Paragraph("1. Department → Class / Section Today's Attendance Summary", section_title),
        Spacer(1, 6),
    ]

    # SECTION 1: Class Attendance Summary
    summary_table_data = [[
        Paragraph("Department", th_style),
        Paragraph("Class / Section", th_style),
        Paragraph("Year", th_style),
        Paragraph("Enrolled", th_style),
        Paragraph("Sessions", th_style),
        Paragraph("Present", th_style),
        Paragraph("Absent", th_style),
        Paragraph("Rate (%)", th_style),
        Paragraph("Status", th_style),
    ]]

    classes_q = db.query(ClassSection).order_by(ClassSection.name.asc())
    if class_id:
        classes_q = classes_q.filter(ClassSection.id == class_id)
    if year:
        classes_q = classes_q.filter(
            or_(
                ClassSection.grade_level.ilike(f"%{year}%"),
                ClassSection.academic_year.ilike(f"%{year}%"),
                ClassSection.name.ilike(f"%{year}%")
            )
        )
    all_classes = classes_q.all()

    # Bulk-load students, sessions, and records once (eliminates N+1 per class)
    all_class_ids = [c.id for c in all_classes]
    stus_by_class: dict = {}
    stu_to_class: dict = {}
    if all_class_ids:
        bulk_stus_q = db.query(Student.id, Student.class_id, Student.department).filter(
            Student.class_id.in_(all_class_ids),
            Student.is_deleted == False,
        )
        if department:
            bulk_stus_q = bulk_stus_q.filter(Student.department == department)
        for sid, cid, s_dept in bulk_stus_q.all():
            stus_by_class.setdefault(cid, []).append((sid, s_dept))
            stu_to_class[sid] = cid

    sessions_by_class: dict = {}
    if all_class_ids:
        bulk_sessions = (
            db.query(FacultyAssignment.class_id, ClassSession.id, ClassSession.status)
            .join(TimetableEntry, TimetableEntry.assignment_id == FacultyAssignment.id)
            .join(ClassSession, ClassSession.timetable_entry_id == TimetableEntry.id)
            .filter(FacultyAssignment.class_id.in_(all_class_ids), ClassSession.date == date_str)
            .all()
        )
        for cid, sess_id, sess_status in bulk_sessions:
            sessions_by_class.setdefault(cid, []).append((sess_id, sess_status))

    records_by_class: dict = {}
    if stu_to_class:
        bulk_records = (
            db.query(AttendanceRecord.student_id, AttendanceRecord.session_id, AttendanceRecord.status)
            .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
            .filter(ClassSession.date == date_str, AttendanceRecord.student_id.in_(list(stu_to_class.keys())))
            .all()
        )
        for sid, sess_id, r_status in bulk_records:
            cid = stu_to_class.get(sid)
            if cid is not None:
                records_by_class.setdefault(cid, []).append((sess_id, r_status))

    has_classes = False
    for c in all_classes:
        stus = stus_by_class.get(c.id, [])
        enrolled_cnt = len(stus)
        c_dept = stus[0][1] if stus and stus[0][1] else (department or "General")

        if department and not stus:
            continue

        c_sessions = sessions_by_class.get(c.id, [])
        sessions_cnt = len(c_sessions)

        c_records = records_by_class.get(c.id, [])

        if sessions_cnt == 0 and len(c_records) > 0:
            rec_sess = list({r[0] for r in c_records})
            sessions_cnt = len(rec_sess)

        c_pres = sum(1 for r in c_records if r[1] in (AttendanceStatus.PRESENT, AttendanceStatus.OD))
        c_abs = sum(1 for r in c_records if r[1] == AttendanceStatus.ABSENT)
        valid_marked = c_pres + c_abs

        if sessions_cnt == 0:
            rate_p = Paragraph("<font color='#6B5B52'>N/A</font>", td_center)
            status_p = Paragraph("<font color='#6B5B52'>No sessions today</font>", td_center)
        elif valid_marked == 0:
            rate_p = Paragraph("<font color='#B71C1C'><b>0.0%</b></font>", td_center)
            status_p = Paragraph("<font color='#B71C1C'><b>Not recorded</b></font>", td_center)
        else:
            pct = round((c_pres / valid_marked) * 100.0, 1)
            rate_color = "#1B5E20" if pct >= 75.0 else ("#E65100" if pct >= 65.0 else "#B71C1C")
            rate_p = Paragraph(f"<font color='{rate_color}'><b>{pct}%</b></font>", td_center)
            completed_cnt = sum(1 for s in c_sessions if s[1] == SessionStatus.COMPLETED)
            stat_text = "Completed" if completed_cnt == sessions_cnt else "Provisional"
            status_p = Paragraph(f"<font color='#1B5E20'><b>{stat_text}</b></font>", td_center)

        summary_table_data.append([
            Paragraph(_xml_esc(c_dept), td_style),
            Paragraph(_xml_esc(c.name), td_style),
            Paragraph(_xml_esc(c.grade_level or c.academic_year or "—"), td_center),
            Paragraph(str(enrolled_cnt), td_center),
            Paragraph(str(sessions_cnt), td_center),
            Paragraph(str(c_pres), td_center),
            Paragraph(str(c_abs), td_center),
            rate_p,
            status_p,
        ])
        has_classes = True

    if not has_classes:
        summary_table_data.append([
            Paragraph("No class sections found matching criteria.", td_center)
        ] + [Paragraph("", td_center)] * 8)

    # Sum of col widths = 792 pt (Landscape A4: 842 - 50 = 792)
    s_col_widths = [130, 160, 65, 55, 55, 55, 55, 85, 132]
    s_table = Table(summary_table_data, colWidths=s_col_widths, repeatRows=1)
    s_table_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2B1A13')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#DCCFBF')),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]
    if not has_classes:
        s_table_style.append(('SPAN', (0, 1), (-1, 1)))
    s_table.setStyle(TableStyle(s_table_style))
    story.append(s_table)

    story.append(Spacer(1, 16))
    story.append(Paragraph("2. Detailed Student Attendance Logs", section_title))
    story.append(Spacer(1, 6))

    # SECTION 2: Detailed Student Attendance Records
    records_q = (
        db.query(AttendanceRecord, Student, ClassSection, ClassSession)
        .join(Student, AttendanceRecord.student_id == Student.id)
        .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
        .outerjoin(ClassSection, Student.class_id == ClassSection.id)
        .filter(
            ClassSession.date == date_str,
            ClassSession.status != SessionStatus.CANCELLED,
            Student.is_deleted == False,
        )
    )

    if department:
        records_q = records_q.filter(Student.department == department)
    if class_id:
        records_q = records_q.filter(Student.class_id == class_id)
    if year:
        records_q = records_q.filter(
            or_(
                ClassSection.grade_level.ilike(f"%{year}%"),
                ClassSection.academic_year.ilike(f"%{year}%"),
                ClassSection.name.ilike(f"%{year}%")
            )
        )
    if status:
        if status.upper() == "PRESENT":
            records_q = records_q.filter(AttendanceRecord.status.in_([AttendanceStatus.PRESENT, AttendanceStatus.OD]))
        elif status.upper() == "ABSENT":
            records_q = records_q.filter(AttendanceRecord.status == AttendanceStatus.ABSENT)
    if search:
        s_term = f"%{search}%"
        records_q = records_q.filter(
            or_(
                Student.full_name.ilike(s_term),
                Student.roll_number.ilike(s_term)
            )
        )

    records = records_q.order_by(Student.department.asc(), Student.roll_number.asc()).all()

    table_data = [[
        Paragraph("#", th_style),
        Paragraph("Department", th_style),
        Paragraph("Roll No", th_style),
        Paragraph("Student Name", th_style),
        Paragraph("Class", th_style),
        Paragraph("Subject / Period", th_style),
        Paragraph("Status", th_style),
        Paragraph("Marked By", th_style),
        Paragraph("Marked At", th_style),
    ]]

    user_marker_cache = {}
    for u in db.query(User).all():
        fac = getattr(u, "faculty_profile", None)
        if fac:
            user_marker_cache[u.id] = fac.full_name
        else:
            role_val = u.role.value if hasattr(u.role, "value") else str(u.role)
            if role_val in ("ADMIN", "HOD", "PRINCIPAL"):
                user_marker_cache[u.id] = f"{role_val.capitalize()} ({u.username})"
            else:
                user_marker_cache[u.id] = u.username

    faculty_cache = {f.id: f.full_name for f in db.query(Faculty).all()}

    for idx, (rec, stu, cs, sess) in enumerate(records, 1):
        status_val = rec.status.value if hasattr(rec.status, "value") else str(rec.status)
        status_color = "#1B5E20" if status_val in ("PRESENT", "OD") else ("#B71C1C" if status_val == "ABSENT" else "#E65100")
        status_p = Paragraph(f"<font color='{status_color}'><b>{status_val}</b></font>", td_center)
        subj_name = sess.timetable_entry.assignment.subject.name if (sess and sess.timetable_entry and sess.timetable_entry.assignment and sess.timetable_entry.assignment.subject) else "Class Session"
        marked_str = rec.marked_at.strftime("%H:%M:%S") if rec.marked_at else "N/A"

        marker_name = "System Auto-recorded"
        if rec.marked_by_user_id and rec.marked_by_user_id in user_marker_cache:
            marker_name = user_marker_cache[rec.marked_by_user_id]
        elif sess:
            if getattr(sess, "submitted_by_faculty_id", None) and sess.submitted_by_faculty_id in faculty_cache:
                marker_name = faculty_cache[sess.submitted_by_faculty_id]
            elif getattr(sess, "faculty_id", None) and sess.faculty_id in faculty_cache:
                marker_name = faculty_cache[sess.faculty_id]
        elif getattr(rec, "marked_by_user", None):
            marker_name, _, _ = resolve_attendance_marker(rec, sess, None)
        table_data.append([
            Paragraph(str(idx), td_center),
            Paragraph(_xml_esc(stu.department or "General"), td_style),
            Paragraph(_xml_esc(stu.roll_number), td_center),
            Paragraph(_xml_esc(stu.full_name), td_style),
            Paragraph(_xml_esc(cs.name if cs else "N/A"), td_center),
            Paragraph(_xml_esc(subj_name), td_style),
            status_p,
            Paragraph(_xml_esc(marker_name), td_style),
            Paragraph(_xml_esc(marked_str), td_center),
        ])

    is_empty = (len(table_data) == 1)
    if is_empty:
        empty_row = [Paragraph("No detailed attendance records matched the specified criteria for this date.", td_center)] + [Paragraph("", td_center)] * 8
        table_data.append(empty_row)

    col_widths = [25, 85, 65, 110, 65, 120, 60, 110, 60]
    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    t_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2B1A13')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#DCCFBF')),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]
    if is_empty:
        t_style.append(('SPAN', (0, 1), (-1, 1)))
    t.setStyle(TableStyle(t_style))
    story.append(t)
    doc.build(story)
    return buf.getvalue()


def export_department_performance_excel(db: Session, institution: str) -> bytes:
    """Generates department comparative performance report in Excel."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Department Performance"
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

    ws.merge_cells("A1:G1")
    ws["A1"] = f"Go-On Department Performance & Oversight Summary — {institution}"
    ws["A1"].font = title_font
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("A2:G2")
    ws["A2"] = f"Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}"
    ws["A2"].font = sub_font
    ws["A2"].alignment = Alignment(horizontal="center", vertical="center")

    headers = ["#", "Department", "HOD In-Charge", "Faculty Count", "Student Count", "Class Sections", "Attendance Rate"]
    for col_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Group departments from active students and active faculty
    student_depts = [
        d[0] for d in db.query(Student.department)
        .distinct()
        .filter(Student.department.isnot(None), Student.is_deleted == False)
        .all()
    ]
    faculty_depts = [
        d[0] for d in db.query(Faculty.department)
        .join(User, Faculty.user_id == User.id)
        .distinct()
        .filter(
            Faculty.department.isnot(None),
            Faculty.is_deleted == False,
            User.is_deleted == False,
            User.is_active == True,
            User.role.in_([UserRole.FACULTY, UserRole.HOD]),
        )
        .all()
    ]
    depts = sorted(list(set(student_depts) | set(faculty_depts)))

    current_row = 5
    for idx, dept in enumerate(depts, 1):
        # HOD
        hod_user = (
            db.query(User)
            .join(Faculty, Faculty.user_id == User.id)
            .filter(
                User.role == UserRole.HOD,
                Faculty.department == dept,
                Faculty.is_deleted == False,
                User.is_deleted == False,
                User.is_active == True,
            )
            .first()
        )
        hod_name = hod_user.faculty_profile.full_name if (hod_user and hod_user.faculty_profile) else "Unassigned"

        faculty_count = (
            db.query(Faculty)
            .join(User, Faculty.user_id == User.id)
            .filter(
                Faculty.department == dept,
                Faculty.is_deleted == False,
                User.is_deleted == False,
                User.is_active == True,
                User.role.in_([UserRole.FACULTY, UserRole.HOD]),
            )
            .count()
        )
        student_count = db.query(Student).filter(Student.department == dept, Student.is_deleted == False).count()
        class_count = (
            db.query(ClassSection.id)
            .join(Student, Student.class_id == ClassSection.id)
            .filter(Student.department == dept, Student.is_deleted == False)
            .distinct()
            .count()
        )

        # Attendance calculation using unified PolicyEngine (deduplicated & excluding cancelled sessions)
        att_rate = AttendancePolicyEngine(db).calculate_department_attendance_summary(dept).get("overall_percentage", 0.0)

        ws.cell(row=current_row, column=1, value=idx).alignment = Alignment(horizontal="center")
        ws.cell(row=current_row, column=2, value=dept).alignment = Alignment(horizontal="left")
        ws.cell(row=current_row, column=3, value=hod_name).alignment = Alignment(horizontal="left")
        ws.cell(row=current_row, column=4, value=faculty_count).alignment = Alignment(horizontal="center")
        ws.cell(row=current_row, column=5, value=student_count).alignment = Alignment(horizontal="center")
        ws.cell(row=current_row, column=6, value=class_count).alignment = Alignment(horizontal="center")
        ws.cell(row=current_row, column=7, value=f"{att_rate}%").alignment = Alignment(horizontal="center")

        for c in range(1, 8):
            ws.cell(row=current_row, column=c).border = thin_border
        current_row += 1

    if len(depts) == 0:
        ws.merge_cells(f"A{current_row}:G{current_row}")
        cell = ws.cell(row=current_row, column=1, value="No department performance records found.")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.font = Font(name="Arial", size=10, italic=True, color="6B5B52")
        for c in range(1, 8):
            ws.cell(row=current_row, column=c).border = thin_border
        current_row += 1

    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 3, 14)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_department_performance_pdf(db: Session, institution: str) -> bytes:
    """Generates department comparative performance report in PDF."""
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
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=colors.HexColor('#2B1A13'),
        alignment=TA_CENTER
    )
    sub_style = ParagraphStyle(
        'DocSub',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#6B5B52'),
        alignment=TA_CENTER
    )
    th_style = ParagraphStyle(
        'TH',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=11,
        textColor=colors.HexColor('#FFF8F0'),
        alignment=TA_CENTER
    )
    td_style = ParagraphStyle(
        'TD',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor('#2B1A13'),
        alignment=TA_LEFT
    )
    td_center = ParagraphStyle(
        'TDCenter',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor('#2B1A13'),
        alignment=TA_CENTER
    )

    story = [
        Paragraph(f"Go-On Department Performance &amp; Oversight Summary — {_xml_esc(institution)}", title_style),
        Spacer(1, 4),
        Paragraph(f"Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}", sub_style),
        Spacer(1, 14),
    ]

    student_depts = [
        d[0] for d in db.query(Student.department)
        .distinct()
        .filter(Student.department.isnot(None), Student.is_deleted == False)
        .all()
    ]
    faculty_depts = [
        d[0] for d in db.query(Faculty.department)
        .join(User, Faculty.user_id == User.id)
        .distinct()
        .filter(Faculty.department.isnot(None), User.is_active == True, User.role.in_([UserRole.FACULTY, UserRole.HOD]))
        .all()
    ]
    depts = sorted(list(set(student_depts) | set(faculty_depts)))

    table_data = [[
        Paragraph("#", th_style),
        Paragraph("Department", th_style),
        Paragraph("HOD In-Charge", th_style),
        Paragraph("Faculty", th_style),
        Paragraph("Students", th_style),
        Paragraph("Classes", th_style),
        Paragraph("Attendance Rate", th_style),
    ]]

    is_empty = (len(depts) == 0)
    for idx, dept in enumerate(depts, 1):
        hod_user = (
            db.query(User)
            .join(Faculty, Faculty.user_id == User.id)
            .filter(User.role == UserRole.HOD, Faculty.department == dept, User.is_active == True)
            .first()
        )
        hod_name = hod_user.faculty_profile.full_name if (hod_user and hod_user.faculty_profile) else "Unassigned"

        faculty_count = (
            db.query(Faculty)
            .join(User, Faculty.user_id == User.id)
            .filter(
                Faculty.department == dept,
                Faculty.is_deleted == False,
                User.is_deleted == False,
                User.is_active == True,
                User.role.in_([UserRole.FACULTY, UserRole.HOD]),
            )
            .count()
        )
        student_count = db.query(Student).filter(Student.department == dept, Student.is_deleted == False).count()
        class_count = (
            db.query(ClassSection.id)
            .join(Student, Student.class_id == ClassSection.id)
            .filter(Student.department == dept, Student.is_deleted == False)
            .distinct()
            .count()
        )

        att_rate = AttendancePolicyEngine(db).calculate_department_attendance_summary(dept).get("overall_percentage", 0.0)

        table_data.append([
            Paragraph(str(idx), td_center),
            Paragraph(_xml_esc(dept), td_style),
            Paragraph(_xml_esc(hod_name), td_style),
            Paragraph(str(faculty_count), td_center),
            Paragraph(str(student_count), td_center),
            Paragraph(str(class_count), td_center),
            Paragraph(f"<b>{att_rate}%</b>", td_center),
        ])

    if is_empty:
        table_data.append([Paragraph("No department performance records found.", td_center)] + [Paragraph("", td_center)] * 6)

    t = Table(table_data, colWidths=[30, 150, 160, 70, 70, 70, 90], repeatRows=1)
    t_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2B1A13')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#DCCFBF')),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]
    if is_empty:
        t_style.append(('SPAN', (0, 1), (-1, 1)))
    t.setStyle(TableStyle(t_style))
    story.append(t)
    doc.build(story)
    return buf.getvalue()


# ═════════════════════════════════════════════════════════════════════════════
# CUSTOM ATTENDANCE REPORT — DATASET BUILDER, EXCEL, AND PDF GENERATION
# ═════════════════════════════════════════════════════════════════════════════

import re

def extract_year_number(year_str: Optional[str]) -> Optional[int]:
    if not year_str or str(year_str).strip() in ("All Years", "ALL", "None", ""):
        return None
    y_clean = str(year_str).strip().upper()
    if "1" in y_clean or "I" in y_clean.split() or "FIRST" in y_clean or "1ST" in y_clean:
        return 1
    if "2" in y_clean or "II" in y_clean.split() or "SECOND" in y_clean or "2ND" in y_clean:
        return 2
    if "3" in y_clean or "III" in y_clean.split() or "THIRD" in y_clean or "3RD" in y_clean:
        return 3
    if "4" in y_clean or "IV" in y_clean.split() or "FOURTH" in y_clean or "4TH" in y_clean:
        return 4
    return None


def class_matches_year(c: ClassSection, y_num: int) -> bool:
    roman = {1: "I", 2: "II", 3: "III", 4: "IV"}[y_num]
    suffix = {1: "1st", 2: "2nd", 3: "3rd", 4: "4th"}[y_num]
    pattern = rf"\b({roman}|{y_num}|{suffix})\s+Year\b|\bYear\s+({roman}|{y_num})\b"
    text = (c.grade_level or "") + " " + (c.name or "")
    return bool(re.search(pattern, text, re.IGNORECASE))


def build_custom_attendance_dataset(
    db: Session,
    institution: str,
    from_date: str,
    to_date: Optional[str] = None,
    department: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
) -> Dict[str, Any]:
    """Authoritative, unified query builder for Custom Attendance Reports (Preview, Excel, and PDF)."""
    # 1. Normalize dates
    start_date = from_date
    end_date = to_date or from_date
    if start_date > end_date:
        start_date, end_date = end_date, start_date

    clean_dept = department.strip() if department and department.strip() not in ("All Departments", "ALL", "") else None
    clean_year = year.strip() if year and year.strip() not in ("All Years", "ALL", "") else None
    clean_status = status.strip() if status and status.strip() not in ("All Statuses", "ALL", "") else None
    clean_search = search.strip() if search and search.strip() else None

    # Filter classes
    classes_q = db.query(ClassSection).order_by(ClassSection.name.asc())
    if class_id and class_id > 0:
        classes_q = classes_q.filter(ClassSection.id == class_id)

    all_classes = classes_q.all()
    y_num = extract_year_number(clean_year)
    if y_num is not None:
        all_classes = [c for c in all_classes if class_matches_year(c, y_num)]

    # If department is selected, filter classes whose enrolled students belong to department
    if clean_dept:
        dept_classes = []
        for c in all_classes:
            has_stu = db.query(Student.id).filter(
                Student.class_id == c.id,
                Student.department == clean_dept,
                Student.is_deleted == False
            ).first()
            if has_stu:
                dept_classes.append(c)
        all_classes = dept_classes

    # Class Summaries and metric accumulation
    class_summaries = []
    unique_student_ids = set()
    total_inst_present = 0
    total_inst_absent = 0
    total_inst_sessions = 0

    for c in all_classes:
        stus_q = db.query(Student).filter(Student.class_id == c.id, Student.is_deleted == False)
        if clean_dept:
            stus_q = stus_q.filter(Student.department == clean_dept)
        if clean_search:
            s_term = f"%{clean_search}%"
            stus_q = stus_q.filter(or_(Student.full_name.ilike(s_term), Student.roll_number.ilike(s_term)))
        stus = stus_q.order_by(Student.roll_number.asc()).all()
        enrolled_cnt = len(stus)
        c_dept = stus[0].department if (stus and stus[0].department) else (clean_dept or "General")

        if clean_dept and not stus:
            continue

        for s in stus:
            unique_student_ids.add(s.id)

        # Class sessions within date range (excluding cancelled sessions)
        c_sessions = (
            db.query(ClassSession)
            .join(TimetableEntry, ClassSession.timetable_entry_id == TimetableEntry.id)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .filter(
                FacultyAssignment.class_id == c.id,
                ClassSession.date >= start_date,
                ClassSession.date <= end_date,
                ClassSession.status != SessionStatus.CANCELLED,
            )
            .all()
        )
        sessions_cnt = len(c_sessions)

        stu_ids = [s.id for s in stus]
        c_records = (
            db.query(AttendanceRecord)
            .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
            .filter(
                ClassSession.date >= start_date,
                ClassSession.date <= end_date,
                ClassSession.status != SessionStatus.CANCELLED,
                AttendanceRecord.student_id.in_(stu_ids),
            )
            .all()
        ) if stu_ids else []

        if sessions_cnt == 0 and len(c_records) > 0:
            rec_sess = list({r.session_id for r in c_records})
            sessions_cnt = len(rec_sess)

        policy = get_active_policy(db)
        c_counts = _status_counts(c_records, policy)
        c_pres = c_counts["present"]
        c_abs = c_counts["absent"]
        valid_marked = c_counts["total"]

        if sessions_cnt == 0:
            rate_str = "N/A"
            c_status = "No sessions in range"
        elif valid_marked == 0:
            rate_str = "0.0%"
            c_status = "Not recorded"
        else:
            pct = _safe_percentage(c_pres, valid_marked)
            rate_str = f"{pct}%"
            completed_cnt = sum(1 for s in c_sessions if s.status == SessionStatus.COMPLETED)
            c_status = "Completed" if completed_cnt == sessions_cnt else "Provisional"

        total_inst_present += c_pres
        total_inst_absent += c_abs
        total_inst_sessions += sessions_cnt

        class_summaries.append({
            "class_id": c.id,
            "department": c_dept,
            "class_name": c.name,
            "year": c.grade_level or c.academic_year or "—",
            "enrolled": enrolled_cnt,
            "sessions": sessions_cnt,
            "present": c_pres,
            "absent": c_abs,
            "rate": rate_str,
            "status": c_status
        })

    # Detailed Records query
    records_q = (
        db.query(AttendanceRecord, Student, ClassSection, ClassSession)
        .join(Student, AttendanceRecord.student_id == Student.id)
        .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
        .outerjoin(ClassSection, Student.class_id == ClassSection.id)
        .filter(
            ClassSession.date >= start_date,
            ClassSession.date <= end_date,
            ClassSession.status != SessionStatus.CANCELLED,
            Student.is_deleted == False,
        )
    )

    if clean_dept:
        records_q = records_q.filter(Student.department == clean_dept)
    if class_id and class_id > 0:
        records_q = records_q.filter(Student.class_id == class_id)
    if y_num is not None:
        matching_class_ids = [c.id for c in all_classes]
        records_q = records_q.filter(Student.class_id.in_(matching_class_ids))
    if clean_status:
        if clean_status.upper() == "PRESENT":
            records_q = records_q.filter(AttendanceRecord.status.in_([AttendanceStatus.PRESENT, AttendanceStatus.OD]))
        elif clean_status.upper() == "ABSENT":
            records_q = records_q.filter(AttendanceRecord.status == AttendanceStatus.ABSENT)
    if clean_search:
        s_term = f"%{clean_search}%"
        records_q = records_q.filter(or_(Student.full_name.ilike(s_term), Student.roll_number.ilike(s_term)))

    records = records_q.order_by(ClassSession.date.desc(), Student.department.asc(), Student.roll_number.asc()).all()

    # User & faculty marker cache
    user_marker_cache = {}
    for u in db.query(User).all():
        fac = getattr(u, "faculty_profile", None)
        if fac:
            user_marker_cache[u.id] = fac.full_name
        else:
            role_val = u.role.value if hasattr(u.role, "value") else str(u.role)
            if role_val in ("ADMIN", "HOD", "PRINCIPAL"):
                user_marker_cache[u.id] = f"{role_val.capitalize()} ({u.username})"
            else:
                user_marker_cache[u.id] = u.username

    faculty_cache = {f.id: f.full_name for f in db.query(Faculty).all()}

    formatted_records = []
    for idx, (rec, stu, cs, sess) in enumerate(records, 1):
        subj_name = sess.timetable_entry.assignment.subject.name if (sess and sess.timetable_entry and sess.timetable_entry.assignment and sess.timetable_entry.assignment.subject) else "Class Session"
        status_val = rec.status.value if hasattr(rec.status, "value") else str(rec.status)
        marker_name = "System Auto-recorded"
        if rec.marked_by_user_id and rec.marked_by_user_id in user_marker_cache:
            marker_name = user_marker_cache[rec.marked_by_user_id]
        elif sess:
            if getattr(sess, "submitted_by_faculty_id", None) and sess.submitted_by_faculty_id in faculty_cache:
                marker_name = faculty_cache[sess.submitted_by_faculty_id]
            elif getattr(sess, "faculty_id", None) and sess.faculty_id in faculty_cache:
                marker_name = faculty_cache[sess.faculty_id]
        elif getattr(rec, "marked_by_user", None):
            marker_name, _, _ = resolve_attendance_marker(rec, sess, None)

        marked_str = rec.marked_at.strftime("%H:%M:%S") if rec.marked_at else "N/A"

        formatted_records.append({
            "id": idx,
            "roll_number": stu.roll_number,
            "student_name": stu.full_name,
            "department": stu.department or "General",
            "class_name": cs.name if cs else "N/A",
            "year": cs.grade_level if cs else "—",
            "subject": subj_name,
            "date": sess.date if sess else "—",
            "status": status_val,
            "marked_by": marker_name,
            "marked_at": marked_str
        })

    valid_total = total_inst_present + total_inst_absent
    overall_rate = round((total_inst_present / valid_total * 100.0), 1) if valid_total > 0 else 0.0

    selected_class_name = next((c.name for c in all_classes if c.id == class_id), None) if class_id else None

    return {
        "institution": institution,
        "from_date": start_date,
        "to_date": end_date,
        "department": clean_dept or "All Departments",
        "year": clean_year or "All Years",
        "class_id": class_id,
        "class_name": selected_class_name or ("All Classes" if not clean_dept else f"All {clean_dept} Classes"),
        "status": clean_status or "All Statuses",
        "search": clean_search or "",
        "total_students": len(unique_student_ids),
        "total_sessions": total_inst_sessions,
        "present_count": total_inst_present,
        "absent_count": total_inst_absent,
        "attendance_rate": overall_rate,
        "class_summaries": class_summaries,
        "records": formatted_records,
        "records_count": len(formatted_records)
    }


def export_custom_attendance_excel(
    db: Session,
    institution: str,
    from_date: str,
    to_date: Optional[str] = None,
    department: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None
) -> bytes:
    """Generates Custom Attendance Report in Excel workbook with Summary & Detailed Sheets."""
    data = build_custom_attendance_dataset(
        db=db,
        institution=institution,
        from_date=from_date,
        to_date=to_date,
        department=department,
        year=year,
        class_id=class_id,
        status=status,
        search=search
    )

    wb = Workbook()

    # ── SHEET 1: SUMMARY ──
    ws_summary = wb.active
    ws_summary.title = "Report Summary"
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

    ws_summary.merge_cells("A1:I1")
    ws_summary["A1"] = f"Go-On Custom Attendance Report — {institution}"
    ws_summary["A1"].font = title_font
    ws_summary["A1"].alignment = Alignment(horizontal="center", vertical="center")

    date_label = data["from_date"] if data["from_date"] == data["to_date"] else f"{data['from_date']} to {data['to_date']}"
    filters_desc = f"Dept: {data['department']} | Class: {data['class_name']} | Year: {data['year']} | Status: {data['status']}"
    
    ws_summary.merge_cells("A2:I2")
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

    ws_summary.merge_cells("G4:H4")
    ws_summary["G4"] = "Overall Attendance Rate"
    ws_summary["G4"].font = Font(name="Arial", size=10, bold=True)
    ws_summary["I4"] = f"{data['attendance_rate']}%"
    ws_summary["I4"].font = Font(name="Arial", size=12, bold=True, color="1B5E20")

    ws_summary.merge_cells("A5:B5")
    ws_summary["A5"] = "Total Present / OD Marks"
    ws_summary["C5"] = data["present_count"]
    ws_summary.merge_cells("D5:E5")
    ws_summary["D5"] = "Total Absent Marks"
    ws_summary["F5"] = data["absent_count"]

    # Table headers for Class Breakdown
    summary_headers = ["Department", "Class / Section", "Year", "Enrolled", "Sessions Held", "Present", "Absent", "Attendance %", "Status"]
    for col_idx, h in enumerate(summary_headers, 1):
        cell = ws_summary.cell(row=7, column=col_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    s_row = 8
    for item in data["class_summaries"]:
        ws_summary.cell(row=s_row, column=1, value=item["department"]).alignment = Alignment(horizontal="left")
        ws_summary.cell(row=s_row, column=2, value=item["class_name"]).alignment = Alignment(horizontal="left")
        ws_summary.cell(row=s_row, column=3, value=item["year"]).alignment = Alignment(horizontal="center")
        ws_summary.cell(row=s_row, column=4, value=item["enrolled"]).alignment = Alignment(horizontal="center")
        ws_summary.cell(row=s_row, column=5, value=item["sessions"]).alignment = Alignment(horizontal="center")
        ws_summary.cell(row=s_row, column=6, value=item["present"]).alignment = Alignment(horizontal="center")
        ws_summary.cell(row=s_row, column=7, value=item["absent"]).alignment = Alignment(horizontal="center")
        
        rate_cell = ws_summary.cell(row=s_row, column=8, value=item["rate"])
        rate_cell.alignment = Alignment(horizontal="center")
        rate_cell.font = Font(name="Arial", size=10, bold=True)

        status_cell = ws_summary.cell(row=s_row, column=9, value=item["status"])
        status_cell.alignment = Alignment(horizontal="center")
        for col_idx in range(1, 10):
            ws_summary.cell(row=s_row, column=col_idx).border = thin_border
        s_row += 1

    if not data["class_summaries"]:
        ws_summary.merge_cells(f"A{s_row}:I{s_row}")
        empty_cell = ws_summary.cell(row=s_row, column=1, value="No classes matched the selected department, class, or year filters.")
        empty_cell.alignment = Alignment(horizontal="center", vertical="center")
        empty_cell.font = Font(name="Arial", size=10, italic=True, color="6B5B52")
        for col_idx in range(1, 10):
            ws_summary.cell(row=s_row, column=col_idx).border = thin_border

    for col in ws_summary.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws_summary.column_dimensions[col_letter].width = max(max_len + 3, 14)

    # ── SHEET 2: DETAILED RECORDS ──
    ws_detail = wb.create_sheet(title="Detailed Records")
    ws_detail.views.sheetView[0].showGridLines = True

    ws_detail.merge_cells("A1:J1")
    ws_detail["A1"] = f"Go-On Detailed Attendance Logs — {institution}"
    ws_detail["A1"].font = title_font
    ws_detail["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws_detail.merge_cells("A2:J2")
    ws_detail["A2"] = f"Date Range: {date_label} | Filters: {filters_desc} | Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}"
    ws_detail["A2"].font = sub_font
    ws_detail["A2"].alignment = Alignment(horizontal="center", vertical="center")

    headers = ["#", "Department", "Roll Number", "Student Name", "Class", "Subject / Period", "Date", "Status", "Marked By", "Marked Time"]
    for col_idx, h in enumerate(headers, 1):
        cell = ws_detail.cell(row=4, column=col_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    d_row = 5
    for rec in data["records"]:
        ws_detail.cell(row=d_row, column=1, value=rec["id"]).alignment = Alignment(horizontal="center")
        ws_detail.cell(row=d_row, column=2, value=rec["department"]).alignment = Alignment(horizontal="left")
        ws_detail.cell(row=d_row, column=3, value=rec["roll_number"]).alignment = Alignment(horizontal="center")
        ws_detail.cell(row=d_row, column=4, value=rec["student_name"]).alignment = Alignment(horizontal="left")
        ws_detail.cell(row=d_row, column=5, value=rec["class_name"]).alignment = Alignment(horizontal="center")
        ws_detail.cell(row=d_row, column=6, value=rec["subject"]).alignment = Alignment(horizontal="left")
        ws_detail.cell(row=d_row, column=7, value=rec["date"]).alignment = Alignment(horizontal="center")

        status_val = rec["status"]
        status_cell = ws_detail.cell(row=d_row, column=8, value=status_val)
        status_cell.alignment = Alignment(horizontal="center")
        if status_val in ("PRESENT", "OD"):
            status_cell.font = Font(name="Arial", size=10, bold=True, color="1B5E20")
        elif status_val == "ABSENT":
            status_cell.font = Font(name="Arial", size=10, bold=True, color="B71C1C")
        elif status_val == "LATE":
            status_cell.font = Font(name="Arial", size=10, bold=True, color="E65100")

        ws_detail.cell(row=d_row, column=9, value=rec["marked_by"]).alignment = Alignment(horizontal="left")
        ws_detail.cell(row=d_row, column=10, value=rec["marked_at"]).alignment = Alignment(horizontal="center")

        for col_idx in range(1, 11):
            ws_detail.cell(row=d_row, column=col_idx).border = thin_border
        d_row += 1

    if not data["records"]:
        ws_detail.merge_cells(f"A{d_row}:J{d_row}")
        empty_cell = ws_detail.cell(row=d_row, column=1, value="No detailed attendance records matched the specified criteria for this date range.")
        empty_cell.alignment = Alignment(horizontal="center", vertical="center")
        empty_cell.font = Font(name="Arial", size=10, italic=True, color="6B5B52")
        for col_idx in range(1, 11):
            ws_detail.cell(row=d_row, column=col_idx).border = thin_border

    for col in ws_detail.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws_detail.column_dimensions[col_letter].width = max(max_len + 3, 12)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_custom_attendance_pdf(
    db: Session,
    institution: str,
    from_date: str,
    to_date: Optional[str] = None,
    department: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None
) -> bytes:
    """Generates Custom Attendance Report in landscape PDF format."""
    data = build_custom_attendance_dataset(
        db=db,
        institution=institution,
        from_date=from_date,
        to_date=to_date,
        department=department,
        year=year,
        class_id=class_id,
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
    filters_desc = f"Dept: {data['department']} | Class: {data['class_name']} | Year: {data['year']} | Status: {data['status']}"

    story = [
        Paragraph(f"Go-On Custom Attendance Report — {_xml_esc(institution)}", title_style),
        Spacer(1, 4),
        Paragraph(f"Date Range: {_xml_esc(date_label)} | Filters: {_xml_esc(filters_desc)} | Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}", sub_style),
        Spacer(1, 12),
        Paragraph("1. Department → Class / Section Performance Summary", section_title),
        Spacer(1, 6),
    ]

    # Section 1: Summary Table
    summary_table_data = [[
        Paragraph("Department", th_style),
        Paragraph("Class / Section", th_style),
        Paragraph("Year", th_style),
        Paragraph("Enrolled", th_style),
        Paragraph("Sessions", th_style),
        Paragraph("Present", th_style),
        Paragraph("Absent", th_style),
        Paragraph("Rate (%)", th_style),
        Paragraph("Status", th_style),
    ]]

    for item in data["class_summaries"]:
        rate_p = Paragraph(f"<b>{_xml_esc(item['rate'])}</b>", td_center)
        status_color = "#1B5E20" if item["status"] == "Completed" else ("#6B5B52" if "No sessions" in item["status"] else "#B71C1C")
        status_p = Paragraph(f"<font color='{status_color}'><b>{_xml_esc(item['status'])}</b></font>", td_center)

        summary_table_data.append([
            Paragraph(_xml_esc(item["department"]), td_style),
            Paragraph(_xml_esc(item["class_name"]), td_style),
            Paragraph(_xml_esc(item["year"]), td_center),
            Paragraph(str(item["enrolled"]), td_center),
            Paragraph(str(item["sessions"]), td_center),
            Paragraph(str(item["present"]), td_center),
            Paragraph(str(item["absent"]), td_center),
            rate_p,
            status_p,
        ])

    has_classes = bool(data["class_summaries"])
    if not has_classes:
        summary_table_data.append([Paragraph("No department or class records matched the selected filters.", td_center)] + [Paragraph("", td_center)] * 8)

    col_widths_s = [120, 180, 60, 60, 60, 60, 60, 70, 80]
    s_table = Table(summary_table_data, colWidths=col_widths_s, repeatRows=1)
    s_table_style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2B1A13")),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DCCFBF")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if not has_classes:
        s_table_style.append(("SPAN", (0, 1), (-1, 1)))
    s_table.setStyle(TableStyle(s_table_style))
    story.append(s_table)

    story.append(Spacer(1, 16))
    story.append(Paragraph("2. Detailed Student Attendance Logs", section_title))
    story.append(Spacer(1, 6))

    # Section 2: Detailed Table
    detail_table_data = [[
        Paragraph("#", th_style),
        Paragraph("Department", th_style),
        Paragraph("Roll No", th_style),
        Paragraph("Student Name", th_style),
        Paragraph("Class", th_style),
        Paragraph("Subject / Period", th_style),
        Paragraph("Date", th_style),
        Paragraph("Status", th_style),
        Paragraph("Marked By", th_style),
        Paragraph("Marked At", th_style),
    ]]

    for rec in data["records"]:
        status_val = rec["status"]
        status_color = "#1B5E20" if status_val in ("PRESENT", "OD") else ("#B71C1C" if status_val == "ABSENT" else "#E65100")
        status_p = Paragraph(f"<font color='{status_color}'><b>{_xml_esc(status_val)}</b></font>", td_center)

        detail_table_data.append([
            Paragraph(str(rec["id"]), td_center),
            Paragraph(_xml_esc(rec["department"]), td_style),
            Paragraph(_xml_esc(rec["roll_number"]), td_center),
            Paragraph(_xml_esc(rec["student_name"]), td_style),
            Paragraph(_xml_esc(rec["class_name"]), td_center),
            Paragraph(_xml_esc(rec["subject"]), td_style),
            Paragraph(_xml_esc(rec["date"]), td_center),
            status_p,
            Paragraph(_xml_esc(rec["marked_by"]), td_style),
            Paragraph(_xml_esc(rec["marked_at"]), td_center),
        ])

    is_empty = (len(detail_table_data) == 1)
    if is_empty:
        detail_table_data.append([Paragraph("No detailed attendance records matched the specified criteria for this date range.", td_center)] + [Paragraph("", td_center)] * 9)

    col_widths_d = [25, 75, 60, 100, 60, 100, 55, 55, 95, 50]
    d_table = Table(detail_table_data, colWidths=col_widths_d, repeatRows=1)
    d_table_style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2B1A13")),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DCCFBF")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if is_empty:
        d_table_style.append(("SPAN", (0, 1), (-1, 1)))
    d_table.setStyle(TableStyle(d_table_style))
    story.append(d_table)

    doc.build(story)
    return buf.getvalue()
