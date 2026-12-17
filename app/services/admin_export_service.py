"""
Comprehensive Super Admin PDF & Excel Export Service.

Supports all 15 Super Admin Portal modules:
  1. dashboard
  2. students
  3. faculty
  4. attendance
  5. sessions
  6. biometrics
  7. academic
  8. timetable
  9. assignments
  10. users
  11. settings
  12. notifications
  13. bulk-import
  14. password-control
  15. audit

Generates high-fidelity .xlsx and .pdf files containing REAL backend database data,
strictly respecting active filters (search, date, class, status), preserving identifiers
as text (no scientific notation), wrapping table cells to prevent cutoffs, and enforcing
administrative data security (passwords/tokens/embeddings excluded).
"""
from __future__ import annotations

import io
from dataclasses import dataclass, field
from datetime import datetime, date, timezone
from typing import Any, Dict, List, Optional, Set
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    HRFlowable,
    Image as RLImage,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.models.academic import ClassSection, FacultyAssignment, Period, Subject, TimetableEntry
from app.models.app_release import AppRelease
from app.engines.timetable_engine import get_ist_now
from app.engines.policy_engine import get_active_policy, _status_counts, _safe_percentage
from app.models.attendance import AttendanceRecord, ClassSession, FaceEmbedding, SessionStatus
from app.models.audit import AuditLog
from app.models.notification import DeviceToken, NotificationLog, ScheduledNotification
from app.models.policy import AttendancePolicy, SystemSetting
from app.models.student import Student
from app.models.user import AdminSupportSession, Faculty, PasswordChangeWindow, User, UserRole
from app.services.report_branding import BRAND_NAME, badge_path
from app.engines.attendance_engine import resolve_attendance_marker

from app.models.hod import SupportTicket, TicketPriority, TicketStatus

XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
PDF_MEDIA_TYPE = "application/pdf"

# Excel Styling
_BRAND_FILL = PatternFill("solid", fgColor="1E293B")       # Dark Slate Navy
_HEADER_FILL = PatternFill("solid", fgColor="334155")      # Slate header
_ZEBRA_FILL = PatternFill("solid", fgColor="F8FAFC")       # Ultra light slate
_WHITE_FILL = PatternFill("solid", fgColor="FFFFFF")
_BORDER_SIDE = Side(style="thin", color="CBD5E1")
_CELL_BORDER = Border(left=_BORDER_SIDE, right=_BORDER_SIDE, top=_BORDER_SIDE, bottom=_BORDER_SIDE)
_TITLE_FONT = Font(name="Segoe UI", size=14, bold=True, color="1E293B")
_SUBTITLE_FONT = Font(name="Segoe UI", size=9, italic=True, color="64748B")
_HEADER_FONT = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
_DATA_FONT = Font(name="Segoe UI", size=9, color="0F172A")
_BOLD_FONT = Font(name="Segoe UI", size=9, bold=True, color="0F172A")

# PDF Styling
_COLOR_NAVY = colors.HexColor("#1E293B")
_COLOR_SLATE = colors.HexColor("#475569")
_COLOR_MUTED = colors.HexColor("#64748B")
_COLOR_BORDER = colors.HexColor("#CBD5E1")
_COLOR_ZEBRA = colors.HexColor("#F8FAFC")
_COLOR_WHITE = colors.HexColor("#FFFFFF")


@dataclass
class ExportTable:
    title: Optional[str]
    headers: List[str]
    rows: List[List[Any]]
    column_widths: Optional[List[float]] = None
    alignments: Optional[List[str]] = None
    identifier_col_indices: Set[int] = field(default_factory=set)


@dataclass
class AdminExportPayload:
    page: str
    title: str
    filename_prefix: str
    meta: Dict[str, str]
    tables: List[ExportTable]
    is_landscape: bool = False


class _NumberedCanvas(canvas.Canvas):
    """Two-pass canvas for precise 'Page X of Y' footer and confidentiality notice."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_footer(total)
            super().showPage()
        super().save()

    def _draw_footer(self, total: int) -> None:
        self.saveState()
        self.setFont("Helvetica", 7.5)
        self.setFillColor(_COLOR_MUTED)
        self.setStrokeColor(_COLOR_BORDER)
        self.setLineWidth(0.5)

        w = self._pagesize[0]
        margin = 12 * mm
        y = 8 * mm

        self.line(margin, y + 4 * mm, w - margin, y + 4 * mm)
        self.drawString(margin, y, "Confidential — Institutional Administrative Record — Go-On Attendance System")
        self.drawRightString(w - margin, y, f"Page {self._pageNumber} of {total}")
        self.restoreState()


def _format_dt(val: Any, include_time: bool = True) -> str:
    if val is None:
        return "—"
    if isinstance(val, (datetime, date)):
        return val.strftime("%Y-%m-%d %H:%M" if (include_time and isinstance(val, datetime)) else "%Y-%m-%d")
    s = str(val).strip()
    if not s or s == "None":
        return "—"
    if len(s) >= 10 and s[4] == "-" and s[7] == "-":
        if not include_time:
            return s[:10]
        if len(s) >= 16:
            return s[:16].replace("T", " ")
    return s


def _sanitize_cell_text(val: Any) -> str:
    if val is None:
        return "—"
    if isinstance(val, (datetime, date)):
        return _format_dt(val, True)
    return str(val)


# ---------------------------------------------------------------------------
# DATA EXTRACTION LOGIC PER MODULE
# ---------------------------------------------------------------------------

def _build_accountability_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    from app.api.admin_faculty_accountability import get_accountability_register
    reg = get_accountability_register(
        date=params.get("date"),
        date_from=params.get("date_from"),
        date_to=params.get("date_to"),
        institution=params.get("institution"),
        department=params.get("department"),
        academic_year=params.get("academic_year"),
        class_id=params.get("class_id"),
        subject_id=params.get("subject_id"),
        scheduled_faculty_id=params.get("scheduled_faculty_id"),
        marked_faculty_id=params.get("marked_faculty_id"),
        completion_status=params.get("status") or params.get("completion_status") or "ALL",
        search=params.get("search"),
        page=1,
        page_size=params.get("limit", 2000),
        sort_by="date",
        sort_order="desc",
        db=db,
    )
    items = reg.get("items", [])

    headers = [
        "Date", "Period", "Class Section", "Subject", "Scheduled Faculty",
        "Assigned Substitute", "Actual Marking Faculty", "Status", "Present", "Absent", "OD",
        "Expected", "Submitted At", "Last Modified By"
    ]
    rows = []
    for it in items:
        sub_info = f"{it.get('substitute_faculty_name', '')} ({it.get('substitute_faculty_employee_id', '')})" if it.get("is_substitute") and it.get("substitute_faculty_name") else "None (Original)"
        rows.append([
            it.get("date", ""),
            it.get("period_name", ""),
            it.get("class_name", ""),
            f"{it.get('subject_code', '')} - {it.get('subject_name', '')}",
            f"{it.get('scheduled_faculty_name', '')} ({it.get('scheduled_faculty_employee_id', '')})",
            sub_info,
            f"{it.get('marked_faculty_name', '')} ({it.get('marked_faculty_employee_id', '')})" if it.get("marked_faculty_name") and it.get("marked_faculty_name") != "Not Marked (Pending)" else (it.get("marked_faculty_name") or "Not Marked"),
            it.get("completion_status", ""),
            it.get("present_count", 0),
            it.get("absent_count", 0),
            it.get("od_count", 0),
            it.get("total_expected_students", 0),
            it.get("first_submitted_at") or "Pending",
            it.get("last_modified_by_name") or "None",
        ])

    table = ExportTable(
        title=f"Attendance Tracking & Faculty Accountability Register ({len(rows)} Records)",
        headers=headers,
        rows=rows,
    )

    return AdminExportPayload(
        page="faculty-accountability",
        title="Class-Wise Attendance Tracking & Faculty Accountability Report",
        filename_prefix="go_on_faculty_accountability",
        meta=meta,
        tables=[table],
        is_landscape=True,
    )

def build_export_payload(
    db: Session,
    page: str,
    params: Dict[str, Any],
    current_admin_username: str = "Administrator"
) -> AdminExportPayload:
    page_norm = page.strip().lower().replace("_", "-")
    now_str = get_ist_now().strftime("%Y-%m-%d %H:%M:%S")

    # Common meta
    meta = {
        "Generated At": now_str,
        "Generated By": current_admin_username,
        "Institutional System": "Go-On College Attendance System",
    }

    if page_norm == "dashboard":
        return _build_dashboard_payload(db, meta)
    elif page_norm == "students":
        return _build_students_payload(db, params, meta)
    elif page_norm == "faculty":
        return _build_faculty_payload(db, params, meta)
    elif page_norm == "attendance":
        return _build_attendance_payload(db, params, meta)
    elif page_norm == "sessions":
        return _build_sessions_payload(db, params, meta)
    elif page_norm == "biometrics":
        return _build_biometrics_payload(db, params, meta)
    elif page_norm == "academic":
        return _build_academic_payload(db, meta)
    elif page_norm == "timetable":
        return _build_timetable_payload(db, params, meta)
    elif page_norm == "assignments":
        return _build_assignments_payload(db, params, meta)
    elif page_norm == "users":
        return _build_users_payload(db, params, meta)
    elif page_norm == "settings":
        return _build_settings_payload(db, meta)
    elif page_norm == "notifications":
        return _build_notifications_payload(db, params, meta)
    elif page_norm == "bulk-import":
        return _build_bulk_import_payload(db, meta)
    elif page_norm == "password-control":
        return _build_password_control_payload(db, meta)
    elif page_norm == "audit":
        return _build_audit_payload(db, params, meta)
    elif page_norm in ("faculty-accountability", "accountability"):
        return _build_accountability_payload(db, params, meta)
    elif page_norm in ("advisors", "class-advisors"):
        return _build_advisors_payload(db, params, meta)
    elif page_norm in ("app-updates", "app_updates"):
        return _build_app_updates_payload(db, meta)
    elif page_norm in ("principal-management", "principal_management", "principal", "principals"):
        return _build_principal_management_payload(db, params, meta)
    elif page_norm in ("hod-management", "hod_management", "hod", "hods"):
        return _build_hod_management_payload(db, params, meta)

    elif page_norm in ("support-tickets", "support_tickets", "tickets", "ticket", "support", "helpdesk"):

        return _build_support_tickets_payload(db, params, meta)
    else:
        raise ValueError(f"Unsupported export page: {page}")


# 1. Dashboard
def _build_dashboard_payload(db: Session, meta: Dict[str, str]) -> AdminExportPayload:
    total_students = db.query(Student).filter(Student.is_deleted == False).count()
    active_students = db.query(Student).filter(Student.is_active == True, Student.is_deleted == False).count()
    total_faculty = db.query(Faculty).filter(Faculty.is_deleted == False).count()
    total_classes = db.query(ClassSection).count()
    total_sessions = db.query(ClassSession).filter(ClassSession.status != SessionStatus.CANCELLED).count()
    total_records = (
        db.query(AttendanceRecord)
        .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
        .join(Student, AttendanceRecord.student_id == Student.id)
        .filter(ClassSession.status != SessionStatus.CANCELLED, Student.is_deleted == False)
        .count()
    )
    total_bio_enrolled = (
        db.query(Student)
        .join(FaceEmbedding, FaceEmbedding.student_id == Student.id)
        .filter(Student.is_deleted == False, Student.is_active == True)
        .distinct()
        .count()
    )

    # Today's attendance (IST)
    today_str = get_ist_now().strftime("%Y-%m-%d")
    policy = get_active_policy(db)
    today_records = (
        db.query(AttendanceRecord)
        .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
        .join(Student, AttendanceRecord.student_id == Student.id)
        .filter(
            ClassSession.date == today_str,
            ClassSession.status != SessionStatus.CANCELLED,
            Student.is_deleted == False,
            Student.is_active == True,
        )
        .all()
    )
    counts = _status_counts(today_records, policy)
    today_present = counts["pure_present"]
    today_absent = counts["absent"]
    today_od = counts["od"]
    today_total = counts["total"]
    today_pct = f"{_safe_percentage(counts['present'], today_total):.1f}%" if today_total > 0 else "N/A"

    kpi_headers = ["Key Performance Indicator", "Metric Value", "Context / Description"]
    kpi_rows = [
        ["Total Enrolled Students", total_students, f"{active_students} active, {total_students - active_students} inactive"],
        ["Biometric Face Enrolled", total_bio_enrolled, f"{(total_bio_enrolled/total_students*100):.1f}% of all students" if total_students else "0%"],
        ["Total Faculty & Staff", total_faculty, "Registered teaching & administrative staff"],
        ["Active Class Sections", total_classes, "Configured institutional class sections"],
        ["Cumulative Attendance Sessions", total_sessions, "Total classroom sessions marked to date"],
        ["Cumulative Attendance Records", total_records, "Individual student attendance entries recorded"],
        ["Today's Attendance Rate", today_pct, f"Present: {today_present}, Absent: {today_absent}, OD: {today_od} (Total: {today_total})"],
    ]

    # Recent Audit Logs
    audit_logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(15).all()
    audit_headers = ["Timestamp", "Action", "Target", "Details", "IP Address"]
    audit_rows = []
    for al in audit_logs:
        audit_rows.append([
            _format_dt(al.timestamp, True),
            al.action or "—",
            al.target or "—",
            al.details or "—",
            al.ip_address or "—",
        ])

    return AdminExportPayload(
        page="dashboard",
        title="Go-On Super Admin — System Dashboard & Capacity Overview",
        filename_prefix="go_on_super_admin_dashboard",
        meta=meta,
        tables=[
            ExportTable(
                title="System KPI Metrics & Institutional Capacity",
                headers=kpi_headers,
                rows=kpi_rows,
                alignments=["left", "center", "left"]
            ),
            ExportTable(
                title="Recent Administrative Activity Highlights",
                headers=audit_headers,
                rows=audit_rows,
                alignments=["center", "left", "left", "left", "center"]
            )
        ],
        is_landscape=False
    )


# 2. Students
def _build_students_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    query = (
        db.query(Student)
        .outerjoin(ClassSection, ClassSection.id == Student.class_id)
        .filter(Student.is_deleted == False)
    )

    search = params.get("search", "").strip()
    if search:
        s = f"%{search}%"
        query = query.filter(
            or_(
                Student.roll_number.ilike(s),
                Student.full_name.ilike(s),
                Student.email.ilike(s),
                Student.phone.ilike(s),
                Student.department.ilike(s),
            )
        )
        meta["Filter (Search)"] = search

    class_id = params.get("class_id")
    if class_id:
        try:
            cid = int(class_id)
            query = query.filter(Student.class_id == cid)
            c_obj = db.query(ClassSection).filter(ClassSection.id == cid).first()
            if c_obj:
                meta["Filter (Class)"] = c_obj.name
        except (ValueError, TypeError):
            pass

    status = params.get("status")
    if status is not None and status != "":
        is_act = str(status).lower() in ("true", "active", "1")
        query = query.filter(Student.is_active == is_act)
        meta["Filter (Status)"] = "Active" if is_act else "Disabled"

    students = query.order_by(Student.roll_number.asc()).limit(10000).all()

    # Pre-fetch bio counts
    bio_counts = dict(
        db.query(FaceEmbedding.student_id, func.count(FaceEmbedding.id))
        .group_by(FaceEmbedding.student_id)
        .all()
    )

    # Pre-fetch class names
    class_map = {c.id: c.name for c in db.query(ClassSection).all()}

    headers = [
        "Roll Number", "Full Name", "Email", "Mobile Number",
        "Class Section", "Department", "Semester", "Account Status",
        "Biometric Status", "Face Photos"
    ]
    rows = []
    for s in students:
        cnt = bio_counts.get(s.id, 0)
        bio_status = "Enrolled" if cnt >= 3 else ("Partial" if cnt > 0 else "Pending")
        rows.append([
            s.roll_number or "—",
            s.full_name or "—",
            s.email or "—",
            s.phone or "—",
            class_map.get(s.class_id, "—"),
            s.department or "—",
            f"Sem {s.semester}" if s.semester else "—",
            "Active" if s.is_active else "Disabled",
            bio_status,
            cnt
        ])

    meta["Total Records"] = str(len(rows))

    return AdminExportPayload(
        page="students",
        title="Go-On Super Admin — Student Management Registry",
        filename_prefix="go_on_student_management",
        meta=meta,
        tables=[
            ExportTable(
                title=None,
                headers=headers,
                rows=rows,
                alignments=["left", "left", "left", "left", "left", "left", "center", "center", "center", "center"],
                identifier_col_indices={0, 3}  # Roll Number & Mobile Number as literal text
            )
        ],
        is_landscape=True
    )


# 3. Faculty
def _build_faculty_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    query = (
        db.query(Faculty)
        .outerjoin(User, User.id == Faculty.user_id)
        .filter(
            Faculty.is_deleted == False,
            or_(Faculty.user_id.is_(None), User.is_deleted == False),
        )
    )

    search = params.get("search", "").strip()
    if search:
        s = f"%{search}%"
        query = query.filter(
            or_(
                Faculty.employee_id.ilike(s),
                Faculty.full_name.ilike(s),
                Faculty.department.ilike(s),
                Faculty.phone.ilike(s),
                User.email.ilike(s),
            )
        )
        meta["Filter (Search)"] = search

    dept = params.get("department", "").strip()
    if dept:
        query = query.filter(Faculty.department.ilike(f"%{dept}%"))
        meta["Filter (Department)"] = dept

    faculty_list = query.order_by(Faculty.employee_id.asc()).limit(10000).all()

    # Pre-fetch advisor classes
    advisor_classes = dict(
        db.query(ClassSection.class_advisor_id, ClassSection.name)
        .filter(ClassSection.class_advisor_id.isnot(None))
        .all()
    )

    # Pre-fetch user emails & status
    users_map = {u.id: u for u in db.query(User).all()}

    headers = [
        "Employee ID", "Full Name", "Email", "Department",
        "Phone Number", "Advisor For", "Account Status", "Created At"
    ]
    rows = []
    for f in faculty_list:
        u = users_map.get(f.user_id)
        email = u.email if u else "—"
        status_str = "Active" if (u and u.is_active) else "Disabled"
        created_str = _format_dt(f.created_at, False)
        rows.append([
            f.employee_id or "—",
            f.full_name or "—",
            email,
            f.department or "—",
            f.phone or "—",
            advisor_classes.get(f.id, "—"),
            status_str,
            created_str
        ])

    meta["Total Records"] = str(len(rows))

    return AdminExportPayload(
        page="faculty",
        title="Go-On Super Admin — Faculty & Staff Directory",
        filename_prefix="go_on_faculty_management",
        meta=meta,
        tables=[
            ExportTable(
                title=None,
                headers=headers,
                rows=rows,
                alignments=["left", "left", "left", "left", "left", "left", "center", "center"],
                identifier_col_indices={0, 4}
            )
        ],
        is_landscape=True
    )


# 4. Attendance
def _build_attendance_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    query = (
        db.query(AttendanceRecord, Student, ClassSession, Subject, ClassSection, Period)
        .join(Student, Student.id == AttendanceRecord.student_id)
        .join(ClassSession, ClassSession.id == AttendanceRecord.session_id)
        .outerjoin(TimetableEntry, TimetableEntry.id == ClassSession.timetable_entry_id)
        .outerjoin(FacultyAssignment, FacultyAssignment.id == TimetableEntry.assignment_id)
        .outerjoin(Subject, Subject.id == FacultyAssignment.subject_id)
        .outerjoin(ClassSection, ClassSection.id == Student.class_id)
        .outerjoin(Period, Period.id == TimetableEntry.period_id)
    )

    date_str = params.get("date", "").strip()
    if date_str:
        try:
            d = datetime.strptime(date_str, "%Y-%m-%d").date()
            query = query.filter(ClassSession.date == d)
            meta["Filter (Date)"] = date_str
        except ValueError:
            pass

    class_id = params.get("class_id")
    if class_id:
        try:
            cid = int(class_id)
            query = query.filter(Student.class_id == cid)
            c_obj = db.query(ClassSection).filter(ClassSection.id == cid).first()
            if c_obj:
                meta["Filter (Class)"] = c_obj.name
        except (ValueError, TypeError):
            pass

    status = params.get("status", "").strip()
    if status:
        query = query.filter(AttendanceRecord.status.ilike(f"%{status}%"))
        meta["Filter (Status)"] = status

    search = params.get("search", "").strip()
    if search:
        s = f"%{search}%"
        query = query.filter(
            or_(
                Student.roll_number.ilike(s),
                Student.full_name.ilike(s),
            )
        )
        meta["Filter (Search)"] = search

    records = query.order_by(ClassSession.date.desc(), Student.roll_number.asc()).limit(10000).all()

    headers = [
        "Date", "Roll Number", "Student Name", "Class Section",
        "Subject", "Period", "Status", "Confidence", "Marked Via", "Marked By", "Marked At"
    ]
    # Pre-cache user markers and faculty names to eliminate N+1 queries over large recordsets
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

    rows = []
    for rec, stu, sess, subj, cls, per in records:
        conf_str = f"{(rec.confidence * 100):.1f}%" if rec.confidence is not None else "—"
        period_str = per.name if per else "—"
        subj_str = f"{subj.code} - {subj.name}" if subj else "—"
        marked_str = _format_dt(rec.marked_at, True)
        status_disp = str(rec.status).replace("AttendanceStatus.", "").upper()

        marker_name = "Unknown historical marker"
        if rec.marked_by_user_id and rec.marked_by_user_id in user_marker_cache:
            marker_name = user_marker_cache[rec.marked_by_user_id]
        elif sess:
            if getattr(sess, "submitted_by_faculty_id", None) and sess.submitted_by_faculty_id in faculty_cache:
                marker_name = faculty_cache[sess.submitted_by_faculty_id]
            elif getattr(sess, "faculty_id", None) and sess.faculty_id in faculty_cache:
                marker_name = faculty_cache[sess.faculty_id]
        elif getattr(rec, "marked_by_user", None):
            marker_name, _, _ = resolve_attendance_marker(rec, sess, None)
        rows.append([
            _format_dt(sess.date if sess else None, False),
            stu.roll_number or "—",
            stu.full_name or "—",
            cls.name if cls else "—",
            subj_str,
            period_str,
            status_disp,
            conf_str,
            rec.recognized_via or "MANUAL",
            marker_name,
            marked_str
        ])

    meta["Total Records"] = str(len(rows))

    return AdminExportPayload(
        page="attendance",
        title="Go-On Super Admin — Institutional Attendance Records",
        filename_prefix="go_on_attendance_records",
        meta=meta,
        tables=[
            ExportTable(
                title=None,
                headers=headers,
                rows=rows,
                alignments=["center", "left", "left", "left", "left", "center", "center", "center", "center", "left", "center"],
                identifier_col_indices={1}
            )
        ],
        is_landscape=True
    )


# 5. Sessions
def _build_sessions_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    query = (
        db.query(ClassSession, Faculty, Subject, ClassSection, Period, TimetableEntry)
        .outerjoin(Faculty, Faculty.id == ClassSession.faculty_id)
        .outerjoin(TimetableEntry, TimetableEntry.id == ClassSession.timetable_entry_id)
        .outerjoin(FacultyAssignment, FacultyAssignment.id == TimetableEntry.assignment_id)
        .outerjoin(Subject, Subject.id == FacultyAssignment.subject_id)
        .outerjoin(ClassSection, ClassSection.id == FacultyAssignment.class_id)
        .outerjoin(Period, Period.id == TimetableEntry.period_id)
    )

    date_str = params.get("date", "").strip()
    if date_str:
        try:
            d = datetime.strptime(date_str, "%Y-%m-%d").date()
            query = query.filter(ClassSession.date == d)
            meta["Filter (Date)"] = date_str
        except ValueError:
            pass

    class_id = params.get("class_id")
    if class_id:
        try:
            cid = int(class_id)
            query = query.filter(FacultyAssignment.class_id == cid)
            c_obj = db.query(ClassSection).filter(ClassSection.id == cid).first()
            if c_obj:
                meta["Filter (Class)"] = c_obj.name
        except (ValueError, TypeError):
            pass

    subject_id = params.get("subject_id")
    if subject_id:
        try:
            sid = int(subject_id)
            query = query.filter(FacultyAssignment.subject_id == sid)
            s_obj = db.query(Subject).filter(Subject.id == sid).first()
            if s_obj:
                meta["Filter (Subject)"] = f"{s_obj.code} - {s_obj.name}"
        except (ValueError, TypeError):
            pass

    faculty_id = params.get("faculty_id")
    if faculty_id:
        try:
            fid = int(faculty_id)
            query = query.filter(FacultyAssignment.faculty_id == fid)
            f_obj = db.query(Faculty).filter(Faculty.id == fid).first()
            if f_obj:
                meta["Filter (Faculty)"] = f_obj.full_name
        except (ValueError, TypeError):
            pass

    status = params.get("status", "").strip()
    if status:
        query = query.filter(ClassSession.status.ilike(f"%{status}%"))
        meta["Filter (Status)"] = status

    sessions = query.order_by(ClassSession.date.desc(), ClassSession.id.desc()).limit(10000).all()

    # Pre-fetch attendance counts per session
    counts = dict(
        db.query(AttendanceRecord.session_id, func.count(AttendanceRecord.id))
        .group_by(AttendanceRecord.session_id)
        .all()
    )

    headers = [
        "Session ID", "Date", "Subject", "Class Section",
        "Faculty Name", "Period", "Room", "Status", "Students Marked"
    ]
    rows = []
    for sess, fac, subj, cls, per, tt in sessions:
        subj_str = f"{subj.code} - {subj.name}" if subj else "—"
        room_str = tt.room if (tt and tt.room) else "—"
        period_str = f"{per.name} ({per.start_time}-{per.end_time})" if per else "—"
        status_disp = str(sess.status).replace("SessionStatus.", "").upper()
        marked_cnt = counts.get(sess.id, 0)

        rows.append([
            f"SES-{sess.id:04d}",
            _format_dt(sess.date, False),
            subj_str,
            cls.name if cls else "—",
            fac.full_name if fac else "—",
            period_str,
            room_str,
            status_disp,
            marked_cnt
        ])

    meta["Total Records"] = str(len(rows))

    return AdminExportPayload(
        page="sessions",
        title="Go-On Super Admin — Classroom Attendance Sessions",
        filename_prefix="go_on_classroom_sessions",
        meta=meta,
        tables=[
            ExportTable(
                title=None,
                headers=headers,
                rows=rows,
                alignments=["center", "center", "left", "left", "left", "left", "center", "center", "center"],
                identifier_col_indices={0}
            )
        ],
        is_landscape=True
    )


# 6. Biometrics
def _build_biometrics_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    query = (
        db.query(Student)
        .outerjoin(ClassSection, ClassSection.id == Student.class_id)
        .filter(Student.is_deleted == False)
    )

    search = params.get("search", "").strip()
    if search:
        s = f"%{search}%"
        query = query.filter(
            or_(
                Student.roll_number.ilike(s),
                Student.full_name.ilike(s),
                Student.department.ilike(s),
            )
        )
        meta["Filter (Search)"] = search

    students = query.order_by(Student.roll_number.asc()).limit(10000).all()

    active_model_name = None
    try:
        from app.engines.recognition.factory import RecognitionEngineFactory
        engine = RecognitionEngineFactory.get_engine()
        active_model_name = engine.model_name
    except Exception:
        active_model_name = None

    # Pre-fetch embedding info scoped to active recognition model
    emb_query = db.query(
        FaceEmbedding.student_id,
        func.count(FaceEmbedding.id),
        func.max(FaceEmbedding.created_at),
        func.max(FaceEmbedding.model_name),
    )
    if active_model_name:
        emb_query = emb_query.filter(FaceEmbedding.model_name == active_model_name)
    emb_data = emb_query.group_by(FaceEmbedding.student_id).all()
    emb_map = {row[0]: (row[1], row[2], row[3]) for row in emb_data}
    class_map = {c.id: c.name for c in db.query(ClassSection).all()}

    # Check status filter
    status = params.get("status")
    if status is not None and status != "":
        meta["Filter (Enrollment)"] = "Enrolled Only" if str(status).lower() in ("true", "1") else "Pending Only"

    headers = [
        "Roll Number", "Student Name", "Class Section", "Department",
        "Biometric Status", "Photos Enrolled", "Face Engine", "Last Enrolled"
    ]
    rows = []
    for s in students:
        info = emb_map.get(s.id)
        cnt = info[0] if info else 0
        last_dt = _format_dt(info[1] if info else None, True)
        engine_name = info[2] if (info and info[2]) else (active_model_name or "Not Enrolled")

        if cnt >= 3:
            b_status = "ENROLLED"
        elif cnt > 0:
            b_status = "PARTIAL"
        else:
            b_status = "PENDING"

        # Apply status filter if specified
        if status is not None and status != "":
            req_enrolled = str(status).lower() in ("true", "1")
            if req_enrolled and cnt < 3:
                continue
            if not req_enrolled and cnt >= 3:
                continue

        rows.append([
            s.roll_number or "—",
            s.full_name or "—",
            class_map.get(s.class_id, "—"),
            s.department or "—",
            b_status,
            cnt,
            engine_name,
            last_dt
        ])

    meta["Total Records"] = str(len(rows))

    return AdminExportPayload(
        page="biometrics",
        title="Go-On Super Admin — Biometric Face Profiles & Enrollment Status",
        filename_prefix="go_on_biometric_face_profiles",
        meta=meta,
        tables=[
            ExportTable(
                title=None,
                headers=headers,
                rows=rows,
                alignments=["left", "left", "left", "left", "center", "center", "center", "center"],
                identifier_col_indices={0}
            )
        ],
        is_landscape=False
    )


# 7. Academic
def _build_academic_payload(db: Session, meta: Dict[str, str]) -> AdminExportPayload:
    classes = db.query(ClassSection).all()
    faculty_map = {f.id: f.full_name for f in db.query(Faculty).all()}
    student_counts = dict(
        db.query(Student.class_id, func.count(Student.id))
        .filter(Student.is_deleted == False)
        .group_by(Student.class_id)
        .all()
    )

    class_headers = ["Class ID", "Class Section Name", "Grade Level / Year", "Academic Year", "Class Advisor", "Enrolled Students"]
    class_rows = []
    for c in classes:
        class_rows.append([
            c.id,
            c.name,
            c.grade_level or "—",
            c.academic_year or "—",
            faculty_map.get(c.class_advisor_id, "Not Assigned"),
            student_counts.get(c.id, 0)
        ])

    subjects = db.query(Subject).order_by(Subject.code.asc()).all()
    subject_headers = ["Subject Code", "Subject Name", "Description", "Created At"]
    subject_rows = []
    for s in subjects:
        created_str = _format_dt(s.created_at, False)
        subject_rows.append([
            s.code,
            s.name,
            s.description or "—",
            created_str
        ])

    meta["Class Sections Count"] = str(len(class_rows))
    meta["Subject Offerings Count"] = str(len(subject_rows))

    return AdminExportPayload(
        page="academic",
        title="Go-On Super Admin — Class Sections & Curriculum Catalog",
        filename_prefix="go_on_academic_classes_subjects",
        meta=meta,
        tables=[
            ExportTable(
                title="Configured Institutional Class Sections",
                headers=class_headers,
                rows=class_rows,
                alignments=["center", "left", "center", "center", "left", "center"],
                identifier_col_indices={0}
            ),
            ExportTable(
                title="Official Subject Catalog & Course Codes",
                headers=subject_headers,
                rows=subject_rows,
                alignments=["center", "left", "left", "center"],
                identifier_col_indices={0}
            )
        ],
        is_landscape=False
    )


# 8. Timetable
def _build_timetable_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    query = (
        db.query(TimetableEntry, Period, FacultyAssignment, Subject, Faculty, ClassSection)
        .outerjoin(Period, Period.id == TimetableEntry.period_id)
        .outerjoin(FacultyAssignment, FacultyAssignment.id == TimetableEntry.assignment_id)
        .outerjoin(Subject, Subject.id == FacultyAssignment.subject_id)
        .outerjoin(Faculty, Faculty.id == FacultyAssignment.faculty_id)
        .outerjoin(ClassSection, ClassSection.id == FacultyAssignment.class_id)
    )

    class_id = params.get("class_id")
    if class_id:
        try:
            cid = int(class_id)
            query = query.filter(FacultyAssignment.class_id == cid)
            c_obj = db.query(ClassSection).filter(ClassSection.id == cid).first()
            if c_obj:
                meta["Filter (Class)"] = c_obj.name
        except (ValueError, TypeError):
            pass

    subject_id = params.get("subject_id")
    if subject_id:
        try:
            sid = int(subject_id)
            query = query.filter(FacultyAssignment.subject_id == sid)
            s_obj = db.query(Subject).filter(Subject.id == sid).first()
            if s_obj:
                meta["Filter (Subject)"] = f"{s_obj.code} - {s_obj.name}"
        except (ValueError, TypeError):
            pass

    faculty_id = params.get("faculty_id")
    if faculty_id:
        try:
            fid = int(faculty_id)
            query = query.filter(FacultyAssignment.faculty_id == fid)
            f_obj = db.query(Faculty).filter(Faculty.id == fid).first()
            if f_obj:
                meta["Filter (Faculty)"] = f_obj.full_name
        except (ValueError, TypeError):
            pass

    day = params.get("day", "").strip()
    if day:
        query = query.filter(TimetableEntry.day_of_week.ilike(f"%{day}%"))
        meta["Filter (Day)"] = day

    entries = query.order_by(TimetableEntry.day_of_week.asc(), Period.period_number.asc()).all()

    headers = [
        "Entry ID", "Day of Week", "Period #", "Time Slot",
        "Class Section", "Subject Code", "Subject Name", "Faculty Name", "Room / Hall"
    ]
    rows = []
    for tt, per, fa, subj, fac, cls in entries:
        period_num = per.period_number if per else "—"
        time_slot = f"{per.start_time} - {per.end_time}" if per else "—"
        rows.append([
            tt.id,
            tt.day_of_week or "—",
            period_num,
            time_slot,
            cls.name if cls else "—",
            subj.code if subj else "—",
            subj.name if subj else "—",
            fac.full_name if fac else "—",
            tt.room or "—"
        ])

    meta["Total Entries"] = str(len(rows))

    return AdminExportPayload(
        page="timetable",
        title="Go-On Super Admin — Master Institutional Timetable Grid",
        filename_prefix="go_on_timetable_schedule",
        meta=meta,
        tables=[
            ExportTable(
                title=None,
                headers=headers,
                rows=rows,
                alignments=["center", "center", "center", "center", "left", "center", "left", "left", "center"],
                identifier_col_indices={0, 5}
            )
        ],
        is_landscape=True
    )


# 9. Assignments
def _build_assignments_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    query = (
        db.query(FacultyAssignment, Faculty, Subject, ClassSection)
        .outerjoin(Faculty, Faculty.id == FacultyAssignment.faculty_id)
        .outerjoin(Subject, Subject.id == FacultyAssignment.subject_id)
        .outerjoin(ClassSection, ClassSection.id == FacultyAssignment.class_id)
    )

    search = params.get("search", "").strip()
    if search:
        s = f"%{search}%"
        query = query.filter(
            or_(
                Faculty.full_name.ilike(s),
                Faculty.employee_id.ilike(s),
                Subject.code.ilike(s),
                Subject.name.ilike(s),
                ClassSection.name.ilike(s),
            )
        )
        meta["Filter (Search)"] = search

    class_id = params.get("class_id")
    if class_id:
        try:
            cid = int(class_id)
            query = query.filter(FacultyAssignment.class_id == cid)
            c_obj = db.query(ClassSection).filter(ClassSection.id == cid).first()
            if c_obj:
                meta["Filter (Class)"] = c_obj.name
        except (ValueError, TypeError):
            pass

    subject_id = params.get("subject_id")
    if subject_id:
        try:
            sid = int(subject_id)
            query = query.filter(FacultyAssignment.subject_id == sid)
            s_obj = db.query(Subject).filter(Subject.id == sid).first()
            if s_obj:
                meta["Filter (Subject)"] = f"{s_obj.code} - {s_obj.name}"
        except (ValueError, TypeError):
            pass

    faculty_id = params.get("faculty_id")
    if faculty_id:
        try:
            fid = int(faculty_id)
            query = query.filter(FacultyAssignment.faculty_id == fid)
            f_obj = db.query(Faculty).filter(Faculty.id == fid).first()
            if f_obj:
                meta["Filter (Faculty)"] = f_obj.full_name
        except (ValueError, TypeError):
            pass

    assignments = query.order_by(ClassSection.name.asc(), Faculty.full_name.asc()).all()

    headers = [
        "Assignment ID", "Faculty Employee ID", "Faculty Name",
        "Subject Code", "Subject Name", "Assigned Class Section", "Assigned At"
    ]
    rows = []
    for fa, fac, subj, cls in assignments:
        assigned_str = _format_dt(fa.created_at, False)
        rows.append([
            fa.id,
            fac.employee_id if fac else "—",
            fac.full_name if fac else "—",
            subj.code if subj else "—",
            subj.name if subj else "—",
            cls.name if cls else "—",
            assigned_str
        ])

    meta["Total Assignments"] = str(len(rows))

    return AdminExportPayload(
        page="assignments",
        title="Go-On Super Admin — Faculty Subject & Class Assignments",
        filename_prefix="go_on_faculty_assignments",
        meta=meta,
        tables=[
            ExportTable(
                title=None,
                headers=headers,
                rows=rows,
                alignments=["center", "left", "left", "center", "left", "left", "center"],
                identifier_col_indices={0, 1, 3}
            )
        ],
        is_landscape=True
    )


# 10. Users
def _build_users_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    query = db.query(User)

    search = params.get("search", "").strip()
    if search:
        s = f"%{search}%"
        query = query.filter(
            or_(
                User.username.ilike(s),
                User.email.ilike(s),
            )
        )
        meta["Filter (Search)"] = search

    role = params.get("role", "").strip()
    if role:
        query = query.filter(User.role == role)
        meta["Filter (Role)"] = role

    status = params.get("status", "").strip()
    if status:
        is_act = status.lower() in ("true", "active", "1")
        query = query.filter(User.is_active == is_act)
        meta["Filter (Status)"] = "Active" if is_act else "Disabled"

    users = query.order_by(User.id.asc()).limit(10000).all()

    headers = [
        "User ID", "Username / Login ID", "Email Address", "System Role",
        "Account Status", "Force Password Change", "Failed Logins", "Created At"
    ]
    rows = []
    for u in users:
        role_str = str(u.role).replace("UserRole.", "").upper()
        status_str = "ACTIVE" if u.is_active else "DISABLED"
        force_str = "YES" if u.force_password_change else "NO"
        created_str = _format_dt(u.created_at, False)

        rows.append([
            u.id,
            u.username,
            u.email or "—",
            role_str,
            status_str,
            force_str,
            u.failed_login_attempts or 0,
            created_str
        ])

    meta["Total Records"] = str(len(rows))

    return AdminExportPayload(
        page="users",
        title="Go-On Super Admin — User Accounts & Role-Based Security",
        filename_prefix="go_on_user_accounts_security",
        meta=meta,
        tables=[
            ExportTable(
                title=None,
                headers=headers,
                rows=rows,
                alignments=["center", "left", "left", "center", "center", "center", "center", "center"],
                identifier_col_indices={0}
            )
        ],
        is_landscape=False
    )


# 11. Settings
def _build_settings_payload(db: Session, meta: Dict[str, str]) -> AdminExportPayload:
    policy = db.query(AttendancePolicy).filter(AttendancePolicy.is_active == True).first()
    sys_settings = db.query(SystemSetting).all()

    policy_headers = ["Attendance Policy Parameter", "Current Value", "Regulatory Rule / Description"]
    policy_rows = []
    if policy:
        policy_rows = [
            ["Calculation Unit", policy.calculation_unit or "PERIOD", "Institutional attendance tracking unit"],
            ["Minimum Required Attendance", f"{policy.minimum_percentage}%", "Statutory threshold required to sit for examinations"],
            ["Warning Threshold", f"{policy.warning_threshold}%", "Warning notification threshold sent to student and advisor"],
            ["Critical Threshold", f"{policy.critical_threshold}%", "Escalation threshold for formal disciplinary review"],
            ["OD (On-Duty) Status Enabled", "Enabled" if policy.od_enabled else "Disabled", "Official duty approval mechanism for co-curricular activities"],
            ["OD Faculty Authority", "Faculty Allowed" if policy.od_faculty_can_mark else "Admin Approval Required", "Permitted authorization level for marking OD"],
            ["OD Calculation Credit", policy.od_calculation_mode or "CREDITED_AS_PRESENT", "How verified OD periods are computed in cumulative %"],
            ["Unmarked Period Behavior", policy.unmarked_behavior or "MARK_ABSENT", "Automatic fallback behavior when no attendance is submitted"],
        ]
    else:
        policy_rows = [["Attendance Policy", "Default Standard", "Minimum 75% required, warning at 80%"]]

    sys_headers = ["Setting Key", "Configuration Value", "Description", "Last Updated"]
    sys_rows = []
    for s in sys_settings:
        up_str = _format_dt(s.updated_at, True)
        sys_rows.append([
            s.key,
            s.value,
            s.description or "—",
            up_str
        ])

    return AdminExportPayload(
        page="settings",
        title="Go-On Super Admin — System Policies & Engine Configurations",
        filename_prefix="go_on_system_policy_settings",
        meta=meta,
        tables=[
            ExportTable(
                title="Institutional Attendance Calculation Policy Rules",
                headers=policy_headers,
                rows=policy_rows,
                alignments=["left", "center", "left"]
            ),
            ExportTable(
                title="Engine Settings & System Security Parameters",
                headers=sys_headers,
                rows=sys_rows,
                alignments=["left", "center", "left", "center"]
            )
        ],
        is_landscape=False
    )


# 12. Notifications
def _build_notifications_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    # Scheduled notifications
    s_query = db.query(ScheduledNotification)
    status = params.get("status", "").strip()
    if status:
        s_query = s_query.filter(ScheduledNotification.status.ilike(f"%{status}%"))
        meta["Filter (Status)"] = status

    scheduled = s_query.order_by(ScheduledNotification.scheduled_at.desc()).limit(100).all()

    sched_headers = ["ID", "Title", "Body Preview", "Audience", "Channel", "Priority", "Scheduled For", "Status", "Recipients"]
    sched_rows = []
    for n in scheduled:
        sched_time = _format_dt(n.scheduled_at, True)
        sched_rows.append([
            n.id,
            n.title,
            (n.body[:50] + "...") if len(n.body) > 50 else n.body,
            n.audience or "ALL",
            n.channel or "IN_APP",
            n.priority or "NORMAL",
            sched_time,
            n.status or "PENDING",
            n.recipients_count or 0
        ])

    # Recent notification delivery logs
    logs = db.query(NotificationLog).order_by(NotificationLog.created_at.desc()).limit(200).all()
    user_map = {}
    for u in db.query(User).all():
        if u.faculty_profile and u.faculty_profile.full_name:
            user_map[u.id] = f"{u.faculty_profile.full_name} ({u.faculty_profile.employee_id})"
        elif u.student_profile and u.student_profile.full_name:
            user_map[u.id] = f"{u.student_profile.full_name} ({u.student_profile.roll_number})"
        else:
            user_map[u.id] = u.username

    log_headers = ["Log ID", "Recipient User", "Notification Type", "Title", "Delivery Status", "Read?", "Timestamp"]
    log_rows = []
    for l in logs:
        l_time = _format_dt(l.created_at, True)
        log_rows.append([
            l.id,
            user_map.get(l.user_id, f"User #{l.user_id}"),
            l.notification_type or "GENERAL",
            l.title,
            l.status or "SENT",
            "Read" if l.is_read else "Unread",
            l_time
        ])

    meta["Scheduled Broadcasts"] = str(len(sched_rows))
    meta["Delivery Log Sample"] = str(len(log_rows))

    return AdminExportPayload(
        page="notifications",
        title="Go-On Super Admin — Institutional Notifications & Delivery Logs",
        filename_prefix="go_on_notifications_broadcast_logs",
        meta=meta,
        tables=[
            ExportTable(
                title="Scheduled Institutional Broadcasts",
                headers=sched_headers,
                rows=sched_rows,
                alignments=["center", "left", "left", "center", "center", "center", "center", "center", "center"],
                identifier_col_indices={0}
            ),
            ExportTable(
                title="Recent Individual Notification Delivery Audit",
                headers=log_headers,
                rows=log_rows,
                alignments=["center", "left", "center", "left", "center", "center", "center"],
                identifier_col_indices={0}
            )
        ],
        is_landscape=True
    )


# 13. Bulk Import
def _build_bulk_import_payload(db: Session, meta: Dict[str, str]) -> AdminExportPayload:
    # Summary of institutional data counts
    counts = [
        ["Students Roster", db.query(Student).count(), "Roll Number, Full Name, Email, Phone, Class, Semester, Department"],
        ["Faculty Directory", db.query(Faculty).count(), "Employee ID, Full Name, Email, Department, Phone, Advisor Assignment"],
        ["Class Sections", db.query(ClassSection).count(), "Class Name, Grade Level, Academic Year, Advisor ID"],
        ["Subject Catalog", db.query(Subject).count(), "Subject Code, Subject Name, Description"],
        ["Master Timetable", db.query(TimetableEntry).count(), "Day of Week, Period Number, Room, Class Section, Subject, Faculty"],
        ["Institutional Periods", db.query(Period).count(), "Period Number, Name, Start Time, End Time"],
        ["Biometric Face Profiles", db.query(FaceEmbedding).count(), "Stored Multi-Angle Face Embeddings & Weights"],
    ]

    headers = ["Institutional Dataset", "Total Records Loaded", "Mandatory Template Attributes & Columns"]
    meta["Total Entities Managed"] = "7 Datasets"

    return AdminExportPayload(
        page="bulk-import",
        title="Go-On Super Admin — Bulk Data Import & Seed Registry",
        filename_prefix="go_on_bulk_data_import_registry",
        meta=meta,
        tables=[
            ExportTable(
                title="Institutional Database Seed & Migration Catalog",
                headers=headers,
                rows=counts,
                alignments=["left", "center", "left"]
            )
        ],
        is_landscape=False
    )


# 14. Password Control
def _build_password_control_payload(db: Session, meta: Dict[str, str]) -> AdminExportPayload:
    windows = db.query(PasswordChangeWindow).order_by(PasswordChangeWindow.start_at.desc()).all()
    user_map = {}
    for u in db.query(User).all():
        if u.faculty_profile and u.faculty_profile.full_name:
            user_map[u.id] = f"{u.faculty_profile.full_name} ({u.faculty_profile.employee_id})"
        elif u.student_profile and u.student_profile.full_name:
            user_map[u.id] = f"{u.student_profile.full_name} ({u.student_profile.roll_number})"
        else:
            user_map[u.id] = u.username

    win_headers = ["Window ID", "Title", "Target Scope", "Start Date & Time", "End Date & Time", "Active Status", "Created By Admin"]
    win_rows = []
    for w in windows:
        s_time = _format_dt(w.start_at, True)
        e_time = _format_dt(w.end_at, True)
        win_rows.append([
            w.id,
            w.title,
            w.scope or "ALL",
            s_time,
            e_time,
            "ACTIVE" if w.is_active else "EXPIRED",
            user_map.get(w.created_by, "Administrator")
        ])

    support_sessions = db.query(AdminSupportSession).order_by(AdminSupportSession.created_at.desc()).limit(50).all()
    supp_headers = ["Session ID", "Admin User", "Target User ID", "Role", "Reason", "Mode", "Status", "Started At"]
    supp_rows = []
    for ss in support_sessions:
        st_time = _format_dt(ss.created_at, True)
        supp_rows.append([
            ss.session_id,
            user_map.get(ss.admin_user_id, f"Admin #{ss.admin_user_id}"),
            user_map.get(ss.target_user_id, f"User #{ss.target_user_id}"),
            ss.target_role or "—",
            ss.reason or "Diagnostic Support",
            "Read-Only" if ss.read_only else "Full",
            "ACTIVE" if ss.is_active else "CLOSED",
            st_time
        ])

    meta["Configured Windows"] = str(len(win_rows))
    meta["Support Sessions"] = str(len(supp_rows))

    tables = [
        ExportTable(
            title="Institutional Password Change Windows & Mandates",
            headers=win_headers,
            rows=win_rows,
            alignments=["center", "left", "center", "center", "center", "center", "left"],
            identifier_col_indices={0}
        )
    ]
    if supp_rows:
        tables.append(
            ExportTable(
                title="Administrative Support Mode Session Log",
                headers=supp_headers,
                rows=supp_rows,
                alignments=["center", "left", "left", "center", "left", "center", "center", "center"],
                identifier_col_indices={0}
            )
        )

    return AdminExportPayload(
        page="password-control",
        title="Go-On Super Admin — Password Control & Administrative Support Sessions",
        filename_prefix="go_on_password_control_support",
        meta=meta,
        tables=tables,
        is_landscape=False
    )


# 15. Audit
def _build_audit_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    query = db.query(AuditLog, User).outerjoin(User, User.id == AuditLog.user_id)

    search = params.get("search", "").strip()
    if search:
        s = f"%{search}%"
        query = query.filter(
            or_(
                AuditLog.action.ilike(s),
                AuditLog.target.ilike(s),
                AuditLog.details.ilike(s),
                AuditLog.ip_address.ilike(s),
                User.username.ilike(s),
            )
        )
        meta["Filter (Search)"] = search

    action = params.get("action", "").strip()
    if action:
        query = query.filter(AuditLog.action.ilike(f"%{action}%"))
        meta["Filter (Action)"] = action

    limit = 10000
    if "limit" in params:
        try:
            limit = min(int(params["limit"]), 10000)
        except (ValueError, TypeError):
            pass

    logs = query.order_by(AuditLog.timestamp.desc()).limit(limit).all()

    headers = ["Log ID", "Timestamp", "Actor Username", "Actor Role", "Action Executed", "Target Record", "IP Address", "Event Details"]
    rows = []
    for al, u in logs:
        time_str = _format_dt(al.timestamp, True)
        role_str = str(u.role).replace("UserRole.", "").upper() if (u and u.role) else "SYSTEM"
        rows.append([
            al.id,
            time_str,
            u.username if u else "SYSTEM",
            role_str,
            al.action or "—",
            al.target or "—",
            al.ip_address or "—",
            al.details or "—"
        ])

    meta["Total Audit Logs"] = str(len(rows))

    return AdminExportPayload(
        page="audit",
        title="Go-On Super Admin — Institutional Security & Action Audit Trail",
        filename_prefix="go_on_audit_trail_security",
        meta=meta,
        tables=[
            ExportTable(
                title=None,
                headers=headers,
                rows=rows,
                alignments=["center", "center", "left", "center", "center", "left", "center", "left"],
                identifier_col_indices={0}
            )
        ],
        is_landscape=True
    )


# ---------------------------------------------------------------------------

# 16. Class Advisors
def _build_advisors_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    classes = db.query(ClassSection).options(
        joinedload(ClassSection.class_advisor).joinedload(Faculty.user)
    ).order_by(ClassSection.name.asc()).all()

    total_classes = len(classes)
    assigned_count = sum(1 for c in classes if c.class_advisor_id is not None)
    unassigned_count = total_classes - assigned_count
    eligible_faculty_count = db.query(Faculty).join(User, Faculty.user_id == User.id).filter(
        Faculty.is_deleted == False,
        User.is_deleted == False,
        User.is_active == True,
    ).count()

    search = params.get("search")
    status = params.get("status")

    filtered = classes
    if status and str(status).upper() in ["ASSIGNED", "UNASSIGNED"]:
        st = str(status).upper()
        if st == "ASSIGNED":
            filtered = [c for c in filtered if c.class_advisor_id is not None]
        else:
            filtered = [c for c in filtered if c.class_advisor_id is None]

    if search:
        s = str(search).lower().strip()
        def matches(c: ClassSection) -> bool:
            if s in (c.name or "").lower():
                return True
            if c.academic_year and s in c.academic_year.lower():
                return True
            if c.grade_level and s in c.grade_level.lower():
                return True
            if c.class_advisor:
                adv = c.class_advisor
                if s in (adv.full_name or "").lower():
                    return True
                if s in (adv.employee_id or "").lower():
                    return True
                if adv.department and s in adv.department.lower():
                    return True
            return False
        filtered = [c for c in filtered if matches(c)]

    student_counts = dict(
        db.query(Student.class_id, func.count(Student.id))
        .filter(Student.is_deleted == False)
        .group_by(Student.class_id)
        .all()
    )

    headers = [
        "Class Section",
        "Grade / Year",
        "Academic Year",
        "Enrolled Students",
        "Assigned Class Advisor",
        "Employee ID",
        "Department",
        "Advisor Contact",
        "Status"
    ]

    rows = []
    for c in filtered:
        adv = c.class_advisor
        contact = adv.phone if (adv and adv.phone) else (adv.user.email if (adv and adv.user and adv.user.email) else "—")
        rows.append([
            c.name,
            c.grade_level or "—",
            c.academic_year or "—",
            student_counts.get(c.id, 0),
            adv.full_name if adv else "Not Assigned",
            adv.employee_id if adv else "—",
            adv.department if adv else "—",
            contact,
            "Assigned" if c.class_advisor_id else "Needs Advisor"
        ])

    meta["Total Classes"] = str(total_classes)
    meta["Assigned Classes"] = str(assigned_count)
    meta["Needs Advisor"] = str(unassigned_count)
    meta["Eligible Faculty Pool"] = str(eligible_faculty_count)
    meta["Filtered Rows"] = str(len(rows))

    return AdminExportPayload(
        page="advisors",
        title="Go-On Super Admin — Class Advisor Institutional Assignments",
        filename_prefix="go_on_class_advisors_assignment",
        meta=meta,
        tables=[
            ExportTable(
                title="Class Sections & Assigned Class Advisors",
                headers=headers,
                rows=rows,
                alignments=["left", "center", "center", "center", "left", "center", "left", "left", "center"],
                identifier_col_indices={0}
            )
        ],
        is_landscape=True
    )


def _build_app_updates_payload(db: Session, meta: Dict[str, str]) -> AdminExportPayload:
    releases = db.query(AppRelease).order_by(AppRelease.version_code.desc()).all()
    active_release = next((r for r in releases if r.is_active), None)
    total_downloads = sum(r.download_count for r in releases)
    registered_devices = (
        db.query(DeviceToken)
        .filter(DeviceToken.platform == "android", DeviceToken.is_active == True)
        .count()
    )

    meta["Total Releases"] = str(len(releases))
    meta["Active Version"] = f"v{active_release.version_name} (code {active_release.version_code})" if active_release else "None"
    meta["Total Downloads"] = str(total_downloads)
    meta["Registered Android Devices"] = str(registered_devices)

    headers = [
        "Version Name",
        "Version Code",
        "Status",
        "Policy",
        "Published At",
        "File Size",
        "SHA-256 Digest",
        "Downloads",
        "Targeted Devices",
        "Notifications Sent",
        "Notif Status",
    ]

    rows = []
    for r in releases:
        size_mb = f"{(r.file_size_bytes / (1024 * 1024)):.2f} MB" if r.file_size_bytes else "—"
        sha_short = f"{r.sha256_checksum[:12]}..." if r.sha256_checksum else "—"
        status_str = "ACTIVE" if r.is_active else "INACTIVE"
        policy_str = "MANDATORY" if r.is_mandatory else "Optional"
        pub_date = _format_dt(r.published_at, True)

        rows.append([
            f"v{r.version_name}",
            r.version_code,
            status_str,
            policy_str,
            pub_date,
            size_mb,
            sha_short,
            r.download_count,
            r.notification_devices_targeted,
            r.notification_devices_sent,
            r.notification_status or "—",
        ])

    return AdminExportPayload(
        page="app-updates",
        title="Go-On Super Admin — Mobile APK Release & Distribution Audit",
        filename_prefix="go_on_app_updates_audit",
        meta=meta,
        tables=[
            ExportTable(
                title="Android APK Releases & Push Notification Broadcasts",
                headers=headers,
                rows=rows,
                alignments=["left", "center", "center", "center", "center", "right", "center", "center", "center", "center", "center"],
                identifier_col_indices={0, 1}
            )
        ],
        is_landscape=True,
    )


# ---------------------------------------------------------------------------
# EXCEL GENERATION (.xlsx)
# ---------------------------------------------------------------------------

def render_admin_csv(payload: AdminExportPayload) -> bytes:
    """Renders AdminExportPayload into UTF-8-SIG encoded CSV bytes."""
    import io, csv
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([f"# {payload.title}"])
    for k, v in payload.meta.items():
        writer.writerow([f"# {k}: {v}"])
    writer.writerow([])
    for table in payload.tables:
        if table.title:
            writer.writerow([f"## {table.title}"])
        writer.writerow(table.headers)
        for row in table.rows:
            writer.writerow([str(val) if val is not None else "" for val in row])
        writer.writerow([])
    return output.getvalue().encode("utf-8-sig")

def render_admin_excel(payload: AdminExportPayload) -> bytes:
    wb = Workbook()
    ws_default = wb.active

    for idx, table in enumerate(payload.tables):
        if idx == 0:
            ws = ws_default
            sheet_title = (table.title or payload.page).replace(":", "").replace("/", "-")[:28]
            ws.title = sheet_title or "Export Data"
        else:
            sheet_title = (table.title or f"Sheet {idx+1}").replace(":", "").replace("/", "-")[:28]
            ws = wb.create_sheet(title=sheet_title)

        curr_row = 1

        # Title Block
        ws.cell(row=curr_row, column=1, value=payload.title).font = _TITLE_FONT
        curr_row += 1

        # Metadata
        meta_items = [f"{k}: {v}" for k, v in payload.meta.items()]
        meta_str = " | ".join(meta_items)
        ws.cell(row=curr_row, column=1, value=meta_str).font = _SUBTITLE_FONT
        curr_row += 1

        if table.title:
            ws.cell(row=curr_row, column=1, value=table.title).font = _BOLD_FONT
            curr_row += 1

        curr_row += 1  # Empty row

        # Table Headers
        header_row_idx = curr_row
        for col_idx, h in enumerate(table.headers, start=1):
            cell = ws.cell(row=header_row_idx, column=col_idx, value=h)
            cell.font = _HEADER_FONT
            cell.fill = _BRAND_FILL
            cell.border = _CELL_BORDER
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        ws.row_dimensions[header_row_idx].height = 24
        ws.freeze_panes = f"A{header_row_idx + 1}"
        curr_row += 1

        # Data Rows
        if not table.rows:
            cell = ws.cell(row=curr_row, column=1, value="No records found matching the specified criteria.")
            cell.font = _DATA_FONT
            cell.alignment = Alignment(horizontal="left", vertical="center")
            curr_row += 1
        else:
            alignments = table.alignments or ["left"] * len(table.headers)
            for r_idx, r_data in enumerate(table.rows):
                is_zebra = (r_idx % 2 == 1)
                row_fill = _ZEBRA_FILL if is_zebra else _WHITE_FILL

                for c_idx, val in enumerate(r_data, start=1):
                    cell = ws.cell(row=curr_row, column=c_idx)
                    cell.font = _DATA_FONT
                    cell.fill = row_fill
                    cell.border = _CELL_BORDER

                    align_str = alignments[c_idx - 1] if c_idx - 1 < len(alignments) else "left"
                    cell.alignment = Alignment(horizontal=align_str, vertical="center")

                    # If identifier column, enforce text
                    if (c_idx - 1) in table.identifier_col_indices:
                        cell.data_type = "s"
                        cell.number_format = "@"
                        cell.value = str(val) if val is not None else "—"
                    elif isinstance(val, (int, float)):
                        cell.value = val
                    else:
                        cell.value = _sanitize_cell_text(val)

                ws.row_dimensions[curr_row].height = 20
                curr_row += 1

        # Auto-adjust column widths
        for col in ws.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for c in col:
                if c.row < header_row_idx:
                    continue  # skip title/metadata length
                v_str = str(c.value or "")
                max_len = max(max_len, len(v_str))
            ws.column_dimensions[col_letter].width = max(10, min(max_len + 4, 50))

        # Page setup
        ws.page_setup.orientation = "landscape" if payload.is_landscape else "portrait"
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# PDF GENERATION (.pdf)
# ---------------------------------------------------------------------------

def render_admin_pdf(payload: AdminExportPayload) -> bytes:
    buf = io.BytesIO()

    page_size = landscape(A4) if payload.is_landscape else A4
    margin = 12 * mm
    doc = SimpleDocTemplate(
        buf,
        pagesize=page_size,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=14 * mm
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "AdminTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=16,
        textColor=_COLOR_NAVY,
        alignment=TA_LEFT,
        spaceAfter=2
    )

    meta_style = ParagraphStyle(
        "AdminMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.5,
        leading=10,
        textColor=_COLOR_MUTED,
        alignment=TA_LEFT,
        spaceAfter=6
    )

    sec_title_style = ParagraphStyle(
        "AdminSecTitle",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=13,
        textColor=_COLOR_SLATE,
        spaceBefore=6,
        spaceAfter=4
    )

    th_style = ParagraphStyle(
        "AdminTH",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=9,
        textColor=_COLOR_WHITE,
        alignment=TA_CENTER
    )

    td_style_left = ParagraphStyle(
        "AdminTDLeft",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7,
        leading=8.5,
        textColor=_COLOR_NAVY,
        alignment=TA_LEFT
    )

    td_style_center = ParagraphStyle(
        "AdminTDCenter",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7,
        leading=8.5,
        textColor=_COLOR_NAVY,
        alignment=TA_CENTER
    )

    td_style_right = ParagraphStyle(
        "AdminTDRight",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7,
        leading=8.5,
        textColor=_COLOR_NAVY,
        alignment=TA_RIGHT
    )

    content_width = page_size[0] - 2 * margin
    story = []

    # Title & Branding Header
    b_path = badge_path()
    if b_path and b_path.is_file():
        try:
            # 22mm x 22mm logo
            logo_img = RLImage(str(b_path), width=20 * mm, height=20 * mm)
            header_table = Table(
                [[logo_img, [
                    Paragraph(escape(payload.title), title_style),
                    Paragraph(escape(" | ".join(f"{k}: {v}" for k, v in payload.meta.items())), meta_style)
                ]]],
                colWidths=[24 * mm, content_width - 24 * mm]
            )
            header_table.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]))
            story.append(header_table)
        except Exception:
            story.append(Paragraph(escape(payload.title), title_style))
            story.append(Paragraph(escape(" | ".join(f"{k}: {v}" for k, v in payload.meta.items())), meta_style))
    else:
        story.append(Paragraph(escape(payload.title), title_style))
        story.append(Paragraph(escape(" | ".join(f"{k}: {v}" for k, v in payload.meta.items())), meta_style))

    story.append(HRFlowable(width="100%", thickness=1, color=_COLOR_BORDER, spaceBefore=4, spaceAfter=8))

    # Render each table
    for table_idx, t in enumerate(payload.tables):
        if t.title:
            story.append(Paragraph(escape(t.title), sec_title_style))

        num_cols = len(t.headers)
        if num_cols == 0:
            continue

        col_w = content_width / num_cols
        widths = [col_w] * num_cols

        # Build table data with Paragraph wrapped cells
        table_data = []

        # Header row
        header_row = [Paragraph(escape(h), th_style) for h in t.headers]
        table_data.append(header_row)

        alignments = t.alignments or ["left"] * num_cols

        total_table_rows = len(t.rows)
        rows_to_render = t.rows[:500] if total_table_rows > 500 else t.rows

        if not t.rows:
            empty_p = Paragraph("<i>No records found matching the specified criteria.</i>", td_style_center)
            table_data.append([empty_p] + [""] * (num_cols - 1))
        else:
            for r in rows_to_render:
                row_cells = []
                for c_idx, val in enumerate(r):
                    align = alignments[c_idx] if c_idx < len(alignments) else "left"
                    style_to_use = td_style_center if align == "center" else (td_style_right if align == "right" else td_style_left)
                    val_str = _sanitize_cell_text(val)
                    row_cells.append(Paragraph(escape(val_str), style_to_use))
                table_data.append(row_cells)

        rl_table = Table(table_data, colWidths=widths, repeatRows=1)
        t_style = [
            ("BACKGROUND", (0, 0), (-1, 0), _COLOR_NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), _COLOR_WHITE),
            ("ALIGN", (0, 0), (-1, 0), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, _COLOR_BORDER),
            ("BOX", (0, 0), (-1, -1), 0.5, _COLOR_BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (-1, -1), 3),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ]

        if not t.rows:
            t_style.append(("SPAN", (0, 1), (-1, 1)))
        else:
            # Zebra striping
            for r_idx in range(1, len(table_data)):
                if r_idx % 2 == 0:
                    t_style.append(("BACKGROUND", (0, r_idx), (-1, r_idx), _COLOR_ZEBRA))

        rl_table.setStyle(TableStyle(t_style))
        story.append(rl_table)
        if total_table_rows > 500:
            notice_style = ParagraphStyle(
                "PDFTruncNotice",
                parent=styles["Normal"],
                fontName="Helvetica-Oblique",
                fontSize=8,
                leading=10,
                textColor=_COLOR_MUTED,
                alignment=TA_CENTER,
                spaceBefore=4,
                spaceAfter=4
            )
            story.append(Paragraph(
                f"Showing first 500 of {total_table_rows:,} records in official PDF report. "
                "For full dataset, download Excel (.xlsx) or apply date/department filters.",
                notice_style
            ))
        story.append(Spacer(1, 10))

    doc.build(story, canvasmaker=_NumberedCanvas)
    return buf.getvalue()


# 20. Principal Management
def _build_principal_management_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    query = (
        db.query(User, Faculty)
        .outerjoin(Faculty, Faculty.user_id == User.id)
        .filter(User.role == UserRole.PRINCIPAL)
    )

    inst_filter = params.get("institution")
    if inst_filter and inst_filter.strip():
        query = query.filter(Faculty.department == inst_filter.strip())

    search_filter = params.get("search")
    if search_filter and search_filter.strip():
        s = f"%{search_filter.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(User.username).like(s),
                func.lower(User.email).like(s),
                func.lower(Faculty.full_name).like(s),
                func.lower(Faculty.employee_id).like(s),
                func.lower(Faculty.department).like(s),
            )
        )

    principals = query.order_by(User.id.asc()).all()

    headers = [
        "User ID",
        "Full Name",
        "Employee ID",
        "Username",
        "Institution / College",
        "Email",
        "Phone",
        "Status",
        "Created At",
    ]

    rows = []
    for idx, (u, f) in enumerate(principals, 1):
        status_str = "ACTIVE" if u.is_active else "INACTIVE"
        rows.append([
            u.id,
            f.full_name if f else "—",
            f.employee_id if f else "—",
            u.username,
            f.department if f and f.department else "Main Campus",
            u.email or "—",
            f.phone if f and f.phone else "—",
            status_str,
            _format_dt(u.created_at, False),
        ])

    meta["Total Principals"] = str(len(rows))
    meta["Active Principals"] = str(sum(1 for r in rows if r[7] == "ACTIVE"))
    if inst_filter:
        meta["Filter Institution"] = inst_filter

    return AdminExportPayload(
        page="principal-management",
        title="Go-On Super Admin — Principal Accounts & Institutional Scope",
        filename_prefix="go_on_principal_accounts",
        meta=meta,
        tables=[
            ExportTable(
                title="Institutional Principal Accounts",
                headers=headers,
                rows=rows,
                alignments=["center", "left", "center", "left", "left", "left", "center", "center", "center"],
                identifier_col_indices={0, 2}
            )
        ],
        is_landscape=True
    )


# 21. HOD Management
def _build_hod_management_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    query = (
        db.query(User, Faculty)
        .outerjoin(Faculty, Faculty.user_id == User.id)
        .filter(User.role == UserRole.HOD)
    )

    dept_filter = params.get("department")
    if dept_filter and dept_filter.strip():
        query = query.filter(Faculty.department == dept_filter.strip())

    search_filter = params.get("search")
    if search_filter and search_filter.strip():
        s = f"%{search_filter.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(User.username).like(s),
                func.lower(User.email).like(s),
                func.lower(Faculty.full_name).like(s),
                func.lower(Faculty.employee_id).like(s),
                func.lower(Faculty.department).like(s),
            )
        )

    hods = query.order_by(User.id.asc()).all()

    headers = [
        "User ID",
        "Full Name",
        "Employee ID",
        "Username",
        "Assigned Department",
        "Email",
        "Phone",
        "Status",
        "Created At",
    ]

    rows = []
    for idx, (u, f) in enumerate(hods, 1):
        status_str = "ACTIVE" if u.is_active else "INACTIVE"
        rows.append([
            u.id,
            f.full_name if f else "—",
            f.employee_id if f else "—",
            u.username,
            f.department if f and f.department else "—",
            u.email or "—",
            f.phone if f and f.phone else "—",
            status_str,
            _format_dt(u.created_at, False),
        ])

    meta["Total HODs"] = str(len(rows))
    meta["Active HODs"] = str(sum(1 for r in rows if r[7] == "ACTIVE"))
    if dept_filter:
        meta["Filter Department"] = dept_filter

    return AdminExportPayload(
        page="hod-management",
        title="Go-On Super Admin — Head of Department (HOD) Accounts",
        filename_prefix="go_on_hod_accounts",
        meta=meta,
        tables=[
            ExportTable(
                title="Departmental HOD Accounts",
                headers=headers,
                rows=rows,
                alignments=["center", "left", "center", "left", "left", "left", "center", "center", "center"],
                identifier_col_indices={0, 2}
            )
        ],
        is_landscape=True
    )

# 22. Support & Helpdesk Tickets
def _build_support_tickets_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    query = (
        db.query(SupportTicket, User, Faculty)
        .outerjoin(User, User.id == SupportTicket.created_by_user_id)
        .outerjoin(Faculty, Faculty.user_id == User.id)
    )

    search_filter = params.get("search")
    if search_filter and search_filter.strip():
        s = f"%{search_filter.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(SupportTicket.ticket_number).like(s),
                func.lower(SupportTicket.title).like(s),
                func.lower(SupportTicket.department).like(s),
                func.lower(SupportTicket.institution).like(s),
                func.lower(SupportTicket.category).like(s),
            )
        )

    role_filter = params.get("role")
    if role_filter and role_filter.strip():
        query = query.filter(SupportTicket.creator_role == role_filter.strip().upper())

    status_filter = params.get("status")
    if status_filter and status_filter.strip():
        query = query.filter(SupportTicket.status == status_filter.strip().upper())

    priority_filter = params.get("priority")
    if priority_filter and priority_filter.strip():
        query = query.filter(SupportTicket.priority == priority_filter.strip().upper())

    dept_filter = params.get("department")
    if dept_filter and dept_filter.strip():
        query = query.filter(SupportTicket.department == dept_filter.strip())

    inst_filter = params.get("institution")
    if inst_filter and inst_filter.strip():
        query = query.filter(SupportTicket.institution == inst_filter.strip())

    tickets = query.order_by(SupportTicket.created_at.desc()).all()

    headers = [
        "Ticket #",
        "Institution",
        "Department",
        "Title & Description",
        "Category",
        "Priority",
        "Status",
        "Requester & Role",
        "Created At",
        "Last Updated",
    ]

    rows = []
    open_count = 0
    resolved_count = 0

    for t, u, f in tickets:
        status_val = t.status.value if hasattr(t.status, "value") else str(t.status)
        priority_val = t.priority.value if hasattr(t.priority, "value") else str(t.priority)
        category_val = t.category or "General Query"

        if status_val in ("NEW", "OPEN", "IN_PROGRESS", "WAITING_FOR_HOD", "WAITING_FOR_PRINCIPAL"):
            open_count += 1
        elif status_val in ("RESOLVED", "CLOSED"):
            resolved_count += 1

        # Requester display
        if f and f.full_name:
            requester_str = f"{f.full_name} ({t.creator_role})"
        elif u and u.username:
            requester_str = f"{u.username} ({t.creator_role})"
        elif t.created_by_user_id:
            requester_str = f"User #{t.created_by_user_id} ({t.creator_role})"
        else:
            requester_str = f"Unknown ({t.creator_role})"

        desc_snippet = t.title
        if t.description:
            desc_snippet = f"{t.title} — {t.description[:80]}..." if len(t.description) > 80 else f"{t.title} — {t.description}"

        rows.append([
            t.ticket_number,
            t.institution or "Main Campus",
            t.department or "—",
            desc_snippet,
            category_val,
            priority_val,
            status_val,
            requester_str,
            _format_dt(t.created_at, True),
            _format_dt(t.updated_at, True),
        ])

    meta["Total Tickets"] = str(len(rows))
    meta["Open / In Progress"] = str(open_count)
    meta["Resolved / Closed"] = str(resolved_count)

    if search_filter:
        meta["Filter Search"] = search_filter
    if status_filter:
        meta["Filter Status"] = status_filter
    if priority_filter:
        meta["Filter Priority"] = priority_filter
    if dept_filter:
        meta["Filter Department"] = dept_filter

    return AdminExportPayload(
        page="support-tickets",
        title="Go-On Super Admin — Support & Helpdesk Inbox",
        filename_prefix="go_on_support_tickets",
        meta=meta,
        tables=[
            ExportTable(
                title="Support & Helpdesk Tickets Roster",
                headers=headers,
                rows=rows,
                alignments=["center", "left", "left", "left", "center", "center", "center", "left", "center", "center"],
                identifier_col_indices={0}
            )
        ],
        is_landscape=True
    )


