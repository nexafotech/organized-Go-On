"""
HOD Advanced Departmental Reports & Export Service.
Provides strictly department-scoped reporting datasets and formatted .xlsx / .pdf generators for:
  1. Faculty Details: Faculty Attendance Details & Faculty Substitution Details
  2. Student Details: Student Scope (All / Academic Year / Class / Semester / Section / Individual),
     Periods (Today / This Week / This Month / Custom), Statuses (All / Present / Absent / On-Duty / Pending),
     and Students Below 75% Attendance (< 75.0% using AttendancePolicyEngine rules).
"""
from __future__ import annotations

import io
import re
from datetime import date as dt_date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Set, Tuple
from xml.sax.saxutils import escape as _rl_xml_escape


def _xml_esc(value: Any) -> str:
    """Escape dynamic text for ReportLab Paragraph XML markup."""
    return _rl_xml_escape("" if value is None else str(value))

from fastapi import HTTPException
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.engines.policy_engine import AttendancePolicyEngine, _calculate_impact_based_percentage, _safe_percentage, _status_counts
from app.engines.timetable_engine import get_ist_now, normalize_day_name
from app.models.academic import (
    ClassSection,
    FacultyAssignment,
    Period,
    Subject,
    TimetableEntry,
    assignment_authorized_faculty,
)
from app.models.attendance import AttendanceRecord, AttendanceStatus, ClassSession, SessionStatus
from app.models.hod import FacultySubstitution, SubstitutionStatus
from app.models.holiday import HalfDayPeriod, Holiday, HolidayScope, HolidayStatus, HolidayType
from app.models.student import Student
from app.models.user import Faculty, User
from app.services.hod_export_service import class_matches_year, extract_year_number


# ─────────────────────────────────────────────────────────────────────────────
# PDF Page Number Canvas & Common Formatting Helpers
# ─────────────────────────────────────────────────────────────────────────────


class NumberedLandscapeCanvas(canvas.Canvas):
    """ReportLab Canvas subclass adding 'Page X of Y' footer to every page."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_page_footer(num_pages)
            super().showPage()
        super().save()

    def _draw_page_footer(self, page_count: int):
        page_num = self._pageNumber
        width, _ = landscape(A4)
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#6B5B52"))
        self.drawString(24, 14, "Go-On Attendance & Departmental Reporting System (Authoritative Report)")
        self.drawRightString(width - 24, 14, f"Page {page_num} of {page_count}")
        self.restoreState()


def extract_class_year_section(c: Optional[ClassSection]) -> Tuple[str, str]:
    """
    Extracts normalized (year_label, section_label) from a ClassSection record without hardcoding.
    Example: 'II Year CSE Cyber Security - Class 1' with grade_level='II Year' -> ('II Year', 'Class 1')
    """
    if not c:
        return ("—", "—")
    year_label = (c.grade_level or "").strip()
    name = (c.name or "").strip()
    if not year_label:
        m = re.search(r"\b(IV|III|II|I|1st|2nd|3rd|4th)\s*Year\b", name, re.IGNORECASE)
        if m:
            year_label = f"{m.group(1)} Year"
        else:
            year_label = (c.academic_year or "").strip() or "—"

    section_label = "—"
    if " - " in name:
        section_label = name.split(" - ")[-1].strip() or "—"
    else:
        m_sec = re.search(r"\b((?:Section|Sec|Class)\s*[-:]?\s*[A-Za-z0-9]+)\b", name, re.IGNORECASE)
        if m_sec:
            section_label = m_sec.group(1).strip()
    return (year_label, section_label)


def _class_matches_section(c: Optional[ClassSection], section: Optional[str]) -> bool:
    if not section or section.strip() in ("", "All", "All Sections"):
        return True
    if not c:
        return False
    _, parsed_sec = extract_class_year_section(c)
    sec_norm = section.strip().lower()
    return parsed_sec.lower() == sec_norm or sec_norm in (c.name or "").lower()


def _class_matches_year_filter(c: Optional[ClassSection], year_val: Optional[str]) -> bool:
    if not year_val or year_val.strip() in ("", "All", "All Years"):
        return True
    if not c:
        return False
    y_num = extract_year_number(year_val)
    if y_num is not None:
        return class_matches_year(c, y_num)
    parsed_year, _ = extract_class_year_section(c)
    return parsed_year.strip().lower() == year_val.strip().lower()


def _parse_iso_date(val: str, field_name: str) -> dt_date:
    try:
        return dt_date.fromisoformat(val.strip())
    except Exception:
        raise HTTPException(status_code=400, detail=f"Invalid {field_name} date format '{val}'. Expected YYYY-MM-DD.")


def validate_and_resolve_date_range(
    period: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    allow_future: bool = False,
) -> Tuple[str, str, str]:
    """
    Resolves report date bounds in IST (UTC+5:30), rejecting reversed or future historical dates.
    Returns (from_date_str, to_date_str, normalized_period).
    """
    today_ist = get_ist_now().date()
    p_norm = (period or "").strip().lower().replace(" ", "_")
    if p_norm in ("", "default"):
        p_norm = "custom" if (from_date or to_date) else "today"

    if p_norm == "today":
        f_dt = t_dt = today_ist
    elif p_norm in ("this_week", "week"):
        p_norm = "this_week"
        f_dt = today_ist - timedelta(days=today_ist.weekday())
        t_dt = today_ist
    elif p_norm in ("this_month", "month"):
        p_norm = "this_month"
        f_dt = today_ist.replace(day=1)
        t_dt = today_ist
    elif p_norm == "custom":
        f_str = from_date.strip() if from_date and from_date.strip() else today_ist.isoformat()
        t_str = to_date.strip() if to_date and to_date.strip() else f_str
        f_dt = _parse_iso_date(f_str, "from_date")
        t_dt = _parse_iso_date(t_str, "to_date")
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported period '{period}'. Use today, this_week, this_month, or custom.",
        )

    if t_dt < f_dt:
        raise HTTPException(status_code=400, detail="Start date cannot be later than End date.")
    if not allow_future and (f_dt > today_ist or t_dt > today_ist):
        raise HTTPException(
            status_code=400,
            detail="Future dates cannot be included in historical attendance reports.",
        )

    return (f_dt.isoformat(), t_dt.isoformat(), p_norm)


def _resolve_holidays_for_dept(db: Session, department: str, start_str: str, end_str: str) -> Dict[str, List[Holiday]]:
    dept_norm = department.strip().lower()
    rows = (
        db.query(Holiday)
        .filter(
            Holiday.status == HolidayStatus.ACTIVE,
            Holiday.start_date <= end_str,
            Holiday.end_date >= start_str,
            or_(
                Holiday.scope == HolidayScope.INSTITUTION,
                func.lower(func.trim(Holiday.department)) == dept_norm,
            ),
        )
        .all()
    )
    by_date: Dict[str, List[Holiday]] = {}
    s_dt = dt_date.fromisoformat(start_str)
    e_dt = dt_date.fromisoformat(end_str)
    for h in rows:
        try:
            hs = max(s_dt, dt_date.fromisoformat(h.start_date))
            he = min(e_dt, dt_date.fromisoformat(h.end_date))
        except Exception:
            continue
        cur = hs
        while cur <= he:
            by_date.setdefault(cur.isoformat(), []).append(h)
            cur += timedelta(days=1)
    return by_date


def _is_holiday_slot(holiday_map: Dict[str, List[Holiday]], date_str: str, period_num: Optional[int]) -> bool:
    for h in holiday_map.get(date_str, []):
        if h.holiday_type == HolidayType.FULL_DAY:
            return True
        if h.holiday_type == HolidayType.HALF_DAY:
            p = period_num or 1
            if h.half_day_period == HalfDayPeriod.MORNING and p <= 4:
                return True
            if h.half_day_period == HalfDayPeriod.AFTERNOON and p >= 5:
                return True
    return False


def _dept_classes_query(db: Session, department: str) -> List[ClassSection]:
    dept_norm = department.strip().lower()
    student_cids = [
        r[0]
        for r in db.query(Student.class_id)
        .filter(
            func.lower(func.trim(Student.department)) == dept_norm,
            Student.is_deleted == False,
            Student.class_id.isnot(None),
        )
        .distinct()
        .all()
    ]
    faculty_ids = [
        r[0]
        for r in db.query(Faculty.id)
        .filter(
            func.lower(func.trim(Faculty.department)) == dept_norm,
            Faculty.is_deleted == False,
        )
        .all()
    ]
    advisor_cids = []
    if faculty_ids:
        advisor_cids = [
            r[0]
            for r in db.query(ClassSection.id)
            .filter(ClassSection.class_advisor_id.in_(faculty_ids))
            .all()
        ]
    all_cids = sorted(set(student_cids + advisor_cids))
    if not all_cids:
        return []
    return (
        db.query(ClassSection)
        .filter(ClassSection.id.in_(all_cids))
        .order_by(ClassSection.name.asc())
        .all()
    )


def _authorize_dept_class(db: Session, department: str, class_id: Optional[int]) -> Optional[ClassSection]:
    if class_id is None:
        return None
    dept_classes = _dept_classes_query(db, department)
    for c in dept_classes:
        if c.id == class_id:
            return c
    raise HTTPException(status_code=403, detail="Selected class does not belong to your department.")


def _authorize_dept_faculty(db: Session, department: str, faculty_id: Optional[int]) -> Optional[Faculty]:
    if faculty_id is None:
        return None
    dept_norm = department.strip().lower()
    fac = (
        db.query(Faculty)
        .filter(
            Faculty.id == faculty_id,
            Faculty.is_deleted == False,
            func.lower(func.trim(Faculty.department)) == dept_norm,
        )
        .first()
    )
    if not fac:
        raise HTTPException(status_code=403, detail="Selected faculty member does not belong to your department.")
    return fac


def _authorize_dept_student(db: Session, department: str, student_id: Optional[int]) -> Optional[Student]:
    if student_id is None:
        return None
    dept_norm = department.strip().lower()
    st = (
        db.query(Student)
        .filter(
            Student.id == student_id,
            Student.is_deleted == False,
            func.lower(func.trim(Student.department)) == dept_norm,
        )
        .first()
    )
    if not st:
        raise HTTPException(status_code=403, detail="Selected student does not belong to your department.")
    return st


def _safe_dt_ist_time(dt_val: Optional[datetime]) -> str:
    if not dt_val:
        return "—"
    try:
        if dt_val.tzinfo is None:
            dt_utc = dt_val.replace(tzinfo=timezone.utc)
        else:
            dt_utc = dt_val
        ist_dt = dt_utc.astimezone(timezone(timedelta(hours=5, minutes=30)))
        return ist_dt.strftime("%I:%M %p")
    except Exception:
        return dt_val.strftime("%H:%M")


def _sort_year_labels(labels: Set[str]) -> List[str]:
    def _key(val: str) -> Tuple[int, str]:
        num = extract_year_number(val)
        return (num if num is not None else 99, val)

    return sorted(labels, key=_key)


def _sort_semesters(sems: Set[str]) -> List[str]:
    def _key(val: str) -> Tuple[int, str]:
        m = re.search(r"\d+", val)
        return (int(m.group()) if m else 999, val)

    return sorted(sems, key=_key)


def _normalize_excel_workbook_widths(ws, min_width: int = 12, start_row: int = 3):
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.row >= start_row and cell.value is not None:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, min_width), 48)


# ─────────────────────────────────────────────────────────────────────────────
# 1. AUTHORITATIVE DYNAMIC FILTER OPTIONS
# ─────────────────────────────────────────────────────────────────────────────


def build_hod_filter_options_payload(
    db: Session,
    department: str,
    class_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Returns dynamic, strictly department-scoped filter options from live database records."""
    dept_norm = department.strip().lower()
    _authorize_dept_class(db, department, class_id)

    classes_q = _dept_classes_query(db, department)
    class_items = []
    years_set: Set[str] = set()
    academic_years_set: Set[str] = set()
    sections_set: Set[str] = set()

    for c in classes_q:
        year_lbl, section_lbl = extract_class_year_section(c)
        if year_lbl and year_lbl != "—":
            years_set.add(year_lbl)
        if c.academic_year and c.academic_year.strip():
            academic_years_set.add(c.academic_year.strip())
        if section_lbl and section_lbl != "—":
            sections_set.add(section_lbl)
        class_items.append(
            {
                "id": c.id,
                "name": c.name,
                "academic_year": c.academic_year or "",
                "grade_level": c.grade_level or "",
                "year_label": year_lbl,
                "section": section_lbl,
            }
        )

    students_q = (
        db.query(Student)
        .options(joinedload(Student.class_section))
        .filter(
            func.lower(func.trim(Student.department)) == dept_norm,
            Student.is_active == True,
            Student.is_deleted == False,
        )
        .order_by(Student.roll_number.asc())
        .all()
    )
    semesters_set: Set[str] = set()
    student_items = []
    for s in students_q:
        sem_val = (s.semester or "").strip()
        if sem_val:
            semesters_set.add(sem_val)
        yr_lbl, sec_lbl = extract_class_year_section(s.class_section)
        student_items.append(
            {
                "id": s.id,
                "roll_number": s.roll_number,
                "full_name": s.full_name,
                "class_id": s.class_id,
                "class_name": s.class_section.name if s.class_section else "Unassigned",
                "year": yr_lbl,
                "section": sec_lbl,
                "academic_year": (s.class_section.academic_year or "") if s.class_section else "",
                "semester": sem_val,
            }
        )

    all_cids = [c.id for c in classes_q]
    target_cids = [class_id] if class_id else all_cids
    subject_items = []
    if target_cids:
        assigned = db.query(FacultyAssignment).filter(FacultyAssignment.class_id.in_(target_cids)).all()
        subj_ids = sorted({a.subject_id for a in assigned if a.subject_id})
        if subj_ids:
            subj_objs = db.query(Subject).filter(Subject.id.in_(subj_ids)).order_by(Subject.name.asc()).all()
            subject_items = [{"id": s.id, "name": s.name, "code": s.code or ""} for s in subj_objs]

    faculty_objs = (
        db.query(Faculty)
        .join(User, Faculty.user_id == User.id)
        .filter(
            func.lower(func.trim(Faculty.department)) == dept_norm,
            Faculty.is_deleted == False,
            User.is_active == True,
        )
        .order_by(Faculty.full_name.asc())
        .all()
    )
    faculty_items = [
        {
            "id": f.id,
            "full_name": f.full_name,
            "employee_id": f.employee_id,
            "department": f.department or department,
        }
        for f in faculty_objs
    ]

    # Check actual substitution statuses present in DB without inventing non-existent ones
    fac_ids = [f.id for f in faculty_objs]
    sub_statuses = ["All Statuses"]
    seen_sub_vals = set()
    if all_cids or fac_ids:
        sub_rows = db.query(FacultySubstitution.status).distinct().all()
        for (st_enum,) in sub_rows:
            if st_enum is not None:
                val = st_enum.value if hasattr(st_enum, "value") else str(st_enum)
                seen_sub_vals.add(val)
    for opt in ("CONFIRMED", "CANCELLED", "PENDING"):
        if opt in ("CONFIRMED", "CANCELLED") or opt in seen_sub_vals:
            sub_statuses.append(opt)

    return {
        "department": department,
        "classes": class_items,
        "years": _sort_year_labels(years_set),
        "academic_years": sorted(academic_years_set),
        "semesters": _sort_semesters(semesters_set),
        "sections": sorted(sections_set),
        "subjects": subject_items,
        "faculty": faculty_items,
        "students": student_items,
        "attendance_statuses": ["All", "Present", "Absent", "On-Duty", "Pending"],
        "substitution_statuses": sub_statuses,
        "today_ist": get_ist_now().date().isoformat(),
    }


# ─────────────────────────────────────────────────────────────────────────────
# 2. FACULTY ATTENDANCE DETAILS REPORT
# ─────────────────────────────────────────────────────────────────────────────


def build_hod_faculty_attendance_dataset(
    db: Session,
    department: str,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    period: Optional[str] = None,
    faculty_id: Optional[int] = None,
    academic_year: Optional[str] = None,
    class_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    status: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Generates authoritative faculty attendance & teaching-session accountability dataset
    strictly from ClassSession, TimetableEntry, FacultySubstitution, and Holiday records.
    """
    f_str, t_str, period_norm = validate_and_resolve_date_range(
        period=period,
        from_date=from_date,
        to_date=to_date,
        allow_future=False,
    )
    _authorize_dept_class(db, department, class_id)
    target_fac = _authorize_dept_faculty(db, department, faculty_id)

    dept_norm = department.strip().lower()
    fac_query = (
        db.query(Faculty)
        .join(User, Faculty.user_id == User.id)
        .filter(
            func.lower(func.trim(Faculty.department)) == dept_norm,
            Faculty.is_deleted == False,
            User.is_active == True,
        )
    )
    if target_fac is not None:
        fac_query = fac_query.filter(Faculty.id == target_fac.id)
    faculty_list = fac_query.order_by(Faculty.full_name.asc()).all()
    faculty_by_id = {f.id: f for f in faculty_list}
    fac_ids = list(faculty_by_id.keys())

    if not fac_ids:
        return {
            "report_type": "faculty_attendance",
            "department": department,
            "from_date": f_str,
            "to_date": t_str,
            "period": period_norm,
            "applied_filters": {
                "faculty": target_fac.full_name if target_fac else "All Faculty",
                "academic_year": academic_year or "All Academic Years",
                "status": status or "All",
            },
            "summary": {
                "total_faculty": 0,
                "total_working_days": 0,
                "total_sessions": 0,
                "present_sessions": 0,
                "absent_sessions": 0,
                "on_duty_sessions": 0,
                "pending_sessions": 0,
                "average_attendance_percentage": 0.0,
            },
            "faculty_summaries": [],
            "records": [],
        }

    # Fetch timetable entries assigned or authorized to these faculty
    entries = (
        db.query(TimetableEntry)
        .options(
            joinedload(TimetableEntry.period),
            joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.class_section),
            joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.subject),
            joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.authorized_faculty),
        )
        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
        .join(Period, TimetableEntry.period_id == Period.id)
        .outerjoin(
            assignment_authorized_faculty,
            assignment_authorized_faculty.c.assignment_id == FacultyAssignment.id,
        )
        .filter(
            or_(
                FacultyAssignment.faculty_id.in_(fac_ids),
                assignment_authorized_faculty.c.faculty_id.in_(fac_ids),
            )
        )
        .distinct()
        .all()
    )

    # Index scheduled entries by (faculty_id, weekday_lower)
    sched_by_fac_day: Dict[Tuple[int, str], List[TimetableEntry]] = {}
    for ent in entries:
        assign = ent.assignment
        per = ent.period
        if not assign or not per or (per.period_number is not None and per.period_number <= 0):
            continue
        cls_obj = assign.class_section
        subj_obj = assign.subject
        p_name_up = (per.name or "").upper()
        s_code_up = (subj_obj.code or "").upper() if subj_obj else ""
        s_name_up = (subj_obj.name or "").upper() if subj_obj else ""
        if any(term in p_name_up or term in s_code_up or term in s_name_up for term in ("BREAK", "LUNCH", "RECESS")):
            continue
        if class_id and assign.class_id != class_id:
            continue
        if subject_id and assign.subject_id != subject_id:
            continue
        if academic_year and academic_year not in ("", "All", "All Academic Years"):
            if not cls_obj or (cls_obj.academic_year or "").strip() != academic_year.strip():
                continue

        linked_fids = set()
        if assign.faculty_id in faculty_by_id:
            linked_fids.add(assign.faculty_id)
        for af in getattr(assign, "authorized_faculty", []) or []:
            if af.id in faculty_by_id:
                linked_fids.add(af.id)

        day_norm = normalize_day_name(ent.day_of_week or "").lower()
        for fid in linked_fids:
            sched_by_fac_day.setdefault((fid, day_norm), []).append(ent)

    # Fetch real sessions in date range for matched faculty
    sessions_in_range = (
        db.query(ClassSession)
        .options(
            joinedload(ClassSession.timetable_entry).joinedload(TimetableEntry.period),
            joinedload(ClassSession.timetable_entry)
            .joinedload(TimetableEntry.assignment)
            .joinedload(FacultyAssignment.class_section),
            joinedload(ClassSession.timetable_entry)
            .joinedload(TimetableEntry.assignment)
            .joinedload(FacultyAssignment.subject),
            joinedload(ClassSession.attendance_records),
        )
        .filter(
            ClassSession.date >= f_str,
            ClassSession.date <= t_str,
            ClassSession.status != SessionStatus.CANCELLED,
            or_(
                ClassSession.faculty_id.in_(fac_ids),
                ClassSession.timetable_entry_id.in_([e.id for e in entries]) if entries else False,
            ),
        )
        .all()
    )

    sessions_by_fid_date: Dict[Tuple[int, str], List[ClassSession]] = {}
    session_by_entry_date: Dict[Tuple[int, str], ClassSession] = {}
    for sess in sessions_in_range:
        tt = sess.timetable_entry
        assign = tt.assignment if tt else None
        cls_obj = assign.class_section if assign else None
        if class_id and (not assign or assign.class_id != class_id):
            continue
        if subject_id and (not assign or assign.subject_id != subject_id):
            continue
        if academic_year and academic_year not in ("", "All", "All Academic Years"):
            if not cls_obj or (cls_obj.academic_year or "").strip() != academic_year.strip():
                continue
        if sess.faculty_id in faculty_by_id:
            sessions_by_fid_date.setdefault((sess.faculty_id, sess.date), []).append(sess)
        if sess.timetable_entry_id:
            session_by_entry_date[(sess.timetable_entry_id, sess.date)] = sess

    # Fetch confirmed substitutions involving matched faculty in date range
    subs_in_range = (
        db.query(FacultySubstitution)
        .options(
            joinedload(FacultySubstitution.period),
            joinedload(FacultySubstitution.absent_faculty),
            joinedload(FacultySubstitution.substitute_faculty),
            joinedload(FacultySubstitution.timetable_entry)
            .joinedload(TimetableEntry.assignment)
            .joinedload(FacultyAssignment.class_section),
            joinedload(FacultySubstitution.timetable_entry)
            .joinedload(TimetableEntry.assignment)
            .joinedload(FacultyAssignment.subject),
        )
        .filter(
            FacultySubstitution.date >= f_str,
            FacultySubstitution.date <= t_str,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED,
            or_(
                FacultySubstitution.absent_faculty_id.in_(fac_ids),
                FacultySubstitution.substitute_faculty_id.in_(fac_ids),
            ),
        )
        .all()
    )

    absent_sub_by_key: Dict[Tuple[int, str, Optional[int]], FacultySubstitution] = {}
    absent_sub_by_fid_date_per: Dict[Tuple[int, str, int], FacultySubstitution] = {}
    cover_subs_by_fid_date: Dict[Tuple[int, str], List[FacultySubstitution]] = {}
    for sub in subs_in_range:
        assign = sub.timetable_entry.assignment if sub.timetable_entry else None
        cls_obj = assign.class_section if assign else None
        if class_id and assign and assign.class_id != class_id:
            continue
        if subject_id and assign and assign.subject_id != subject_id:
            continue
        if academic_year and academic_year not in ("", "All", "All Academic Years"):
            if cls_obj and (cls_obj.academic_year or "").strip() != academic_year.strip():
                continue
        if sub.absent_faculty_id in faculty_by_id:
            if sub.timetable_entry_id:
                absent_sub_by_key[(sub.absent_faculty_id, sub.date, sub.timetable_entry_id)] = sub
            absent_sub_by_fid_date_per[(sub.absent_faculty_id, sub.date, sub.period_id)] = sub
        if sub.substitute_faculty_id in faculty_by_id:
            cover_subs_by_fid_date.setdefault((sub.substitute_faculty_id, sub.date), []).append(sub)

    holiday_map = _resolve_holidays_for_dept(db, department, f_str, t_str)

    f_dt = dt_date.fromisoformat(f_str)
    t_dt = dt_date.fromisoformat(t_str)
    dates_in_range: List[dt_date] = []
    cur_d = f_dt
    while cur_d <= t_dt:
        dates_in_range.append(cur_d)
        cur_d += timedelta(days=1)

    status_filter_norm = (status or "All").strip().lower()
    if status_filter_norm in ("all", "all statuses", ""):
        target_status = None
    elif status_filter_norm == "present":
        target_status = "PRESENT"
    elif status_filter_norm == "absent":
        target_status = "ABSENT"
    elif status_filter_norm in ("on-duty", "on_duty", "od", "on duty"):
        target_status = "ON_DUTY"
    elif status_filter_norm == "pending":
        target_status = "PENDING"
    else:
        target_status = status_filter_norm.upper()

    faculty_summaries: List[Dict[str, Any]] = []
    all_records: List[Dict[str, Any]] = []

    for fac in faculty_list:
        working_dates_set: Set[str] = set()
        present_dates_set: Set[str] = set()
        absent_dates_set: Set[str] = set()
        onduty_dates_set: Set[str] = set()

        present_sessions = 0
        absent_sessions = 0
        on_duty_sessions = 0
        pending_sessions = 0
        fac_records: List[Dict[str, Any]] = []

        for d_obj in dates_in_range:
            d_str = d_obj.isoformat()
            weekday_low = d_obj.strftime("%A").lower()
            sched_slots = sched_by_fac_day.get((fac.id, weekday_low), [])
            handled_session_ids: Set[int] = set()

            for ent in sorted(sched_slots, key=lambda x: x.period.period_number if x.period else 99):
                per = ent.period
                p_num = per.period_number if per else None
                sess = session_by_entry_date.get((ent.id, d_str))
                is_hol = _is_holiday_slot(holiday_map, d_str, p_num)
                if is_hol and not sess:
                    continue

                working_dates_set.add(d_str)
                assign = ent.assignment
                cls_obj = assign.class_section if assign else None
                subj_obj = assign.subject if assign else None
                _, sec_lbl = extract_class_year_section(cls_obj)
                p_lbl = per.name if per else f"Period {p_num or '?'}"
                time_lbl = f"{per.start_time} - {per.end_time}" if (per and per.start_time and per.end_time) else "—"

                sub_out = absent_sub_by_key.get((fac.id, d_str, ent.id)) or absent_sub_by_fid_date_per.get(
                    (fac.id, d_str, ent.period_id)
                )

                if sess and sess.faculty_id == fac.id:
                    handled_session_ids.add(sess.id)
                    row_status = "PRESENT"
                    present_sessions += 1
                    present_dates_set.add(d_str)
                    mark_cnt = len(sess.attendance_records or [])
                    remarks = f"Conducted class ({mark_cnt} records)"
                elif sub_out:
                    row_status = "ABSENT"
                    absent_sessions += 1
                    absent_dates_set.add(d_str)
                    sub_name = sub_out.substitute_faculty.full_name if sub_out.substitute_faculty else "Substitute"
                    remarks = f"Substituted by {sub_name}" + (f" ({sub_out.reason})" if sub_out.reason else "")
                else:
                    row_status = "PENDING"
                    pending_sessions += 1
                    remarks = "Scheduled session not recorded"

                fac_records.append(
                    {
                        "faculty_id": fac.id,
                        "faculty_name": fac.full_name,
                        "employee_id": fac.employee_id,
                        "department": fac.department or department,
                        "date": d_str,
                        "period": p_lbl,
                        "time_slot": time_lbl,
                        "class_name": cls_obj.name if cls_obj else "—",
                        "section": sec_lbl,
                        "academic_year": (cls_obj.academic_year or "—") if cls_obj else "—",
                        "subject_name": subj_obj.name if subj_obj else "—",
                        "status": row_status,
                        "remarks": remarks,
                    }
                )

            # Confirmed On-Duty / Cover substitutions covered by this faculty
            for cov in cover_subs_by_fid_date.get((fac.id, d_str), []):
                working_dates_set.add(d_str)
                on_duty_sessions += 1
                onduty_dates_set.add(d_str)
                assign = cov.timetable_entry.assignment if cov.timetable_entry else None
                cls_obj = assign.class_section if assign else None
                subj_obj = assign.subject if assign else None
                _, sec_lbl = extract_class_year_section(cls_obj)
                per = cov.period
                p_lbl = per.name if per else f"Period {per.period_number if per else '?'}"
                time_lbl = f"{per.start_time} - {per.end_time}" if (per and per.start_time and per.end_time) else "—"
                abs_name = cov.absent_faculty.full_name if cov.absent_faculty else "Faculty"
                # Avoid double-counting session_id if faculty also marked session for covered slot
                sess_cov = session_by_entry_date.get((cov.timetable_entry_id, d_str)) if cov.timetable_entry_id else None
                if sess_cov:
                    handled_session_ids.add(sess_cov.id)
                fac_records.append(
                    {
                        "faculty_id": fac.id,
                        "faculty_name": fac.full_name,
                        "employee_id": fac.employee_id,
                        "department": fac.department or department,
                        "date": d_str,
                        "period": p_lbl,
                        "time_slot": time_lbl,
                        "class_name": cls_obj.name if cls_obj else "Assigned Cover",
                        "section": sec_lbl,
                        "academic_year": (cls_obj.academic_year or "—") if cls_obj else "—",
                        "subject_name": subj_obj.name if subj_obj else "Substitution Cover",
                        "status": "ON_DUTY",
                        "remarks": f"Cover Duty for {abs_name}" + (f" ({cov.reason})" if cov.reason else ""),
                    }
                )

            # Standalone/extra ClassSessions conducted by fac on d_str
            for sess in sessions_by_fid_date.get((fac.id, d_str), []):
                if sess.id in handled_session_ids:
                    continue
                working_dates_set.add(d_str)
                present_sessions += 1
                present_dates_set.add(d_str)
                tt = sess.timetable_entry
                assign = tt.assignment if tt else None
                cls_obj = assign.class_section if assign else None
                subj_obj = assign.subject if assign else None
                per = tt.period if tt else None
                _, sec_lbl = extract_class_year_section(cls_obj)
                p_lbl = per.name if per else "Extra Session"
                time_lbl = f"{per.start_time} - {per.end_time}" if (per and per.start_time and per.end_time) else "—"
                mark_cnt = len(sess.attendance_records or [])
                fac_records.append(
                    {
                        "faculty_id": fac.id,
                        "faculty_name": fac.full_name,
                        "employee_id": fac.employee_id,
                        "department": fac.department or department,
                        "date": d_str,
                        "period": p_lbl,
                        "time_slot": time_lbl,
                        "class_name": cls_obj.name if cls_obj else "—",
                        "section": sec_lbl,
                        "academic_year": (cls_obj.academic_year or "—") if cls_obj else "—",
                        "subject_name": subj_obj.name if subj_obj else "—",
                        "status": "PRESENT",
                        "remarks": f"Session conducted ({mark_cnt} records)",
                    }
                )

        # Day-level breakdown (mutually exclusive priority: PRESENT > ON_DUTY > ABSENT)
        pure_onduty_days = len(onduty_dates_set - present_dates_set)
        pure_absent_days = len(absent_dates_set - present_dates_set - onduty_dates_set)
        decided_sessions = present_sessions + on_duty_sessions + absent_sessions
        att_pct = _safe_percentage(present_sessions + on_duty_sessions, decided_sessions) if decided_sessions > 0 else 0.0

        summary_dates = sorted({r["date"] for r in fac_records})
        dates_preview = ", ".join(summary_dates[-5:]) if summary_dates else "—"

        faculty_summaries.append(
            {
                "faculty_id": fac.id,
                "faculty_name": fac.full_name,
                "employee_id": fac.employee_id,
                "department": fac.department or department,
                "total_working_days": len(working_dates_set),
                "present_days": len(present_dates_set),
                "absent_days": pure_absent_days,
                "on_duty_days": pure_onduty_days,
                "total_sessions": present_sessions + absent_sessions + on_duty_sessions + pending_sessions,
                "present_sessions": present_sessions,
                "absent_sessions": absent_sessions,
                "on_duty_sessions": on_duty_sessions,
                "pending_sessions": pending_sessions,
                "attendance_percentage": att_pct,
                "dates_summary": dates_preview,
                "status_label": (
                    "No Activity Recorded"
                    if decided_sessions == 0 and pending_sessions == 0
                    else (
                        "Unmarked Only"
                        if decided_sessions == 0
                        else ("Regular" if att_pct >= 75.0 else "Low Attendance")
                    )
                ),
            }
        )

        if target_status:
            fac_records = [r for r in fac_records if r["status"] == target_status]
        all_records.extend(fac_records)

    all_records.sort(key=lambda r: (r["date"], r["faculty_name"], r["period"]), reverse=True)
    tot_pres = sum(f["present_sessions"] for f in faculty_summaries)
    tot_abs = sum(f["absent_sessions"] for f in faculty_summaries)
    tot_od = sum(f["on_duty_sessions"] for f in faculty_summaries)
    tot_pend = sum(f["pending_sessions"] for f in faculty_summaries)
    tot_decided = tot_pres + tot_abs + tot_od
    avg_pct = _safe_percentage(tot_pres + tot_od, tot_decided) if tot_decided > 0 else 0.0

    return {
        "report_type": "faculty_attendance",
        "department": department,
        "from_date": f_str,
        "to_date": t_str,
        "period": period_norm,
        "applied_filters": {
            "faculty": target_fac.full_name if target_fac else "All Faculty",
            "academic_year": academic_year or "All Academic Years",
            "status": status or "All",
        },
        "summary": {
            "total_faculty": len(faculty_summaries),
            "total_working_days": sum(f["total_working_days"] for f in faculty_summaries),
            "total_sessions": tot_pres + tot_abs + tot_od + tot_pend,
            "present_sessions": tot_pres,
            "absent_sessions": tot_abs,
            "on_duty_sessions": tot_od,
            "pending_sessions": tot_pend,
            "total_records": len(all_records),
            "average_attendance_percentage": avg_pct,
        },
        "faculty_summaries": faculty_summaries,
        "records": all_records,
    }


def export_hod_faculty_attendance_excel(
    db: Session,
    department: str,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    period: Optional[str] = None,
    faculty_id: Optional[int] = None,
    academic_year: Optional[str] = None,
    class_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    status: Optional[str] = None,
) -> bytes:
    data = build_hod_faculty_attendance_dataset(
        db=db,
        department=department,
        from_date=from_date,
        to_date=to_date,
        period=period,
        faculty_id=faculty_id,
        academic_year=academic_year,
        class_id=class_id,
        subject_id=subject_id,
        status=status,
    )
    wb = Workbook()
    title_font = Font(name="Arial", size=14, bold=True, color="2B1A13")
    sub_font = Font(name="Arial", size=10, italic=True, color="5A4A42")
    hdr_fill = PatternFill(start_color="2B1A13", end_color="2B1A13", fill_type="solid")
    hdr_font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    alt_fill = PatternFill(start_color="F9F6F0", end_color="F9F6F0", fill_type="solid")
    border = Border(
        left=Side(style="thin", color="D6D3CD"),
        right=Side(style="thin", color="D6D3CD"),
        top=Side(style="thin", color="D6D3CD"),
        bottom=Side(style="thin", color="D6D3CD"),
    )

    gen_str = get_ist_now().strftime("%Y-%m-%d %I:%M %p IST")
    filters_desc = (
        f"Faculty: {data['applied_filters']['faculty']} | Academic Year: {data['applied_filters']['academic_year']} | "
        f"Status: {data['applied_filters']['status']}"
    )

    # Sheet 1: Faculty Summary
    ws_sum = wb.active
    ws_sum.title = "Faculty Attendance Summary"
    ws_sum.merge_cells("A1:K1")
    ws_sum["A1"] = f"GO-ON Faculty Attendance Report — Department of {department}"
    ws_sum["A1"].font = title_font
    ws_sum["A1"].alignment = Alignment(horizontal="center")

    ws_sum.merge_cells("A2:K2")
    ws_sum["A2"] = f"Category: Faculty Attendance Details | Date Range: {data['from_date']} to {data['to_date']} | {filters_desc} | Generated: {gen_str}"
    ws_sum["A2"].font = sub_font
    ws_sum["A2"].alignment = Alignment(horizontal="center")

    sum_stats = data["summary"]
    kpi_items = [
        ("Faculty Count", sum_stats["total_faculty"]),
        ("Total Sessions", sum_stats["total_sessions"]),
        ("Present / Conducted", sum_stats["present_sessions"]),
        ("On-Duty Covers", sum_stats["on_duty_sessions"]),
        ("Absent / Substituted Out", sum_stats["absent_sessions"]),
        ("Unmarked / Pending", sum_stats["pending_sessions"]),
        ("Avg Attendance %", f"{sum_stats['average_attendance_percentage']:.1f}%"),
    ]
    for col_idx, (lbl, val) in enumerate(kpi_items, 1):
        c1 = ws_sum.cell(row=4, column=col_idx, value=lbl)
        c1.fill = PatternFill(start_color="F3ECE4", end_color="F3ECE4", fill_type="solid")
        c1.font = Font(name="Arial", size=9, bold=True, color="6B5B52")
        c1.border = border
        c1.alignment = Alignment(horizontal="center")
        c2 = ws_sum.cell(row=5, column=col_idx, value=val)
        c2.font = Font(name="Arial", size=11, bold=True, color="2B1A13")
        c2.border = border
        c2.alignment = Alignment(horizontal="center")

    s_headers = [
        "Faculty Name",
        "Faculty ID",
        "Department",
        "Working Days",
        "Present Days",
        "Absent Days",
        "On-Duty Days",
        "Scheduled Sessions",
        "Conducted / OD",
        "Unmarked Sessions",
        "Attendance %",
    ]
    for c_idx, h in enumerate(s_headers, 1):
        cell = ws_sum.cell(row=7, column=c_idx, value=h)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center")

    r_idx = 8
    for item in data["faculty_summaries"]:
        vals = [
            item["faculty_name"],
            item["employee_id"],
            item["department"],
            item["total_working_days"],
            item["present_days"],
            item["absent_days"],
            item["on_duty_days"],
            item["total_sessions"],
            item["present_sessions"] + item["on_duty_sessions"],
            item["pending_sessions"],
            round(float(item["attendance_percentage"]), 1),
        ]
        for c_idx, val in enumerate(vals, 1):
            c = ws_sum.cell(row=r_idx, column=c_idx, value=val)
            c.border = border
            if r_idx % 2 == 1:
                c.fill = alt_fill
            c.alignment = Alignment(horizontal="left" if c_idx in (1, 3) else "center")
            if c_idx == 11:
                c.number_format = '0.0"%"'
        r_idx += 1

    if not data["faculty_summaries"]:
        ws_sum.merge_cells(f"A{r_idx}:K{r_idx}")
        ws_sum.cell(row=r_idx, column=1, value="No faculty records matched the active filters.").alignment = Alignment(horizontal="center")
    _normalize_excel_workbook_widths(ws_sum)

    # Sheet 2: Session Date Details
    ws_det = wb.create_sheet("Faculty Session Log")
    ws_det.merge_cells("A1:K1")
    ws_det["A1"] = f"GO-ON Faculty Session & Date Log — Department of {department}"
    ws_det["A1"].font = title_font
    ws_det["A1"].alignment = Alignment(horizontal="center")

    ws_det.merge_cells("A2:K2")
    ws_det["A2"] = f"Date Range: {data['from_date']} to {data['to_date']} | {filters_desc} | Generated: {gen_str}"
    ws_det["A2"].font = sub_font
    ws_det["A2"].alignment = Alignment(horizontal="center")

    d_headers = [
        "Date",
        "Faculty Name",
        "Faculty ID",
        "Period",
        "Time Slot",
        "Class",
        "Section",
        "Subject",
        "Status",
        "Remarks",
    ]
    for c_idx, h in enumerate(d_headers, 1):
        cell = ws_det.cell(row=4, column=c_idx, value=h)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center")

    dr = 5
    for rec in data["records"]:
        row_vals = [
            rec["date"],
            rec["faculty_name"],
            rec["employee_id"],
            rec["period"],
            rec["time_slot"],
            rec["class_name"],
            rec["section"],
            rec["subject_name"],
            rec["status"],
            rec["remarks"],
        ]
        for c_idx, val in enumerate(row_vals, 1):
            c = ws_det.cell(row=dr, column=c_idx, value=val)
            c.border = border
            if dr % 2 == 1:
                c.fill = alt_fill
            c.alignment = Alignment(horizontal="left" if c_idx in (2, 6, 8, 10) else "center")
        dr += 1
    if not data["records"]:
        ws_det.merge_cells(f"A{dr}:J{dr}")
        ws_det.cell(row=dr, column=1, value="No session attendance records matched the selected criteria.").alignment = Alignment(horizontal="center")
    _normalize_excel_workbook_widths(ws_det)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_hod_faculty_attendance_pdf(
    db: Session,
    department: str,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    period: Optional[str] = None,
    faculty_id: Optional[int] = None,
    academic_year: Optional[str] = None,
    class_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    status: Optional[str] = None,
) -> bytes:
    data = build_hod_faculty_attendance_dataset(
        db=db,
        department=department,
        from_date=from_date,
        to_date=to_date,
        period=period,
        faculty_id=faculty_id,
        academic_year=academic_year,
        class_id=class_id,
        subject_id=subject_id,
        status=status,
    )
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=20, rightMargin=20, topMargin=20, bottomMargin=28)
    styles = getSampleStyleSheet()
    title_st = ParagraphStyle("T", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=15, textColor=colors.HexColor("#2B1A13"), alignment=TA_CENTER)
    sub_st = ParagraphStyle("S", parent=styles["Normal"], fontName="Helvetica", fontSize=9, textColor=colors.HexColor("#6B5B52"), alignment=TA_CENTER)
    sec_st = ParagraphStyle("Sec", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11, textColor=colors.HexColor("#2B1A13"))
    c_left = ParagraphStyle("CL", parent=styles["Normal"], fontName="Helvetica", fontSize=7.5, leading=9.5, textColor=colors.HexColor("#22150F"), alignment=TA_LEFT)
    c_ctr = ParagraphStyle("CC", parent=styles["Normal"], fontName="Helvetica", fontSize=7.5, leading=9.5, textColor=colors.HexColor("#22150F"), alignment=TA_CENTER)

    gen_str = get_ist_now().strftime("%Y-%m-%d %I:%M %p IST")
    filters_desc = f"Faculty: {data['applied_filters']['faculty']} | Academic Year: {data['applied_filters']['academic_year']} | Status: {data['applied_filters']['status']}"
    elems: List[Any] = [
        Paragraph(f"GO-ON Faculty Attendance Report — Department of {_xml_esc(department)}", title_st),
        Spacer(1, 3),
        Paragraph(f"Category: Faculty Details (Attendance) &nbsp;|&nbsp; Date Range: {_xml_esc(data['from_date'])} to {_xml_esc(data['to_date'])}", sub_st),
        Paragraph(f"Filters: {_xml_esc(filters_desc)} &nbsp;|&nbsp; Generated: {_xml_esc(gen_str)}", sub_st),
        Spacer(1, 8),
    ]

    st = data["summary"]
    kpi_rows = [
        [Paragraph(f"<b>{h}</b>", c_ctr) for h in ("Faculty", "Total Sessions", "Present / Conducted", "On-Duty Covers", "Absent / Sub Out", "Unmarked / Pending", "Avg Attendance")],
        [
            Paragraph(str(st["total_faculty"]), c_ctr),
            Paragraph(str(st["total_sessions"]), c_ctr),
            Paragraph(f"<font color='#16A34A'><b>{st['present_sessions']}</b></font>", c_ctr),
            Paragraph(f"<font color='#2563EB'><b>{st['on_duty_sessions']}</b></font>", c_ctr),
            Paragraph(f"<font color='#DC2626'><b>{st['absent_sessions']}</b></font>", c_ctr),
            Paragraph(str(st["pending_sessions"]), c_ctr),
            Paragraph(f"<b>{st['average_attendance_percentage']:.1f}%</b>", c_ctr),
        ],
    ]
    kt = Table(kpi_rows, colWidths=[90, 95, 120, 105, 115, 115, 110])
    kt.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F3ECE4")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DCCFBF")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elems.extend([kt, Spacer(1, 10), Paragraph("Faculty Attendance Summary", sec_st), Spacer(1, 4)])

    s_hdrs = ["Faculty Name", "Emp ID", "Working Days", "Present Days", "Absent Days", "On-Duty Days", "Conducted", "Unmarked", "Attendance %"]
    s_tbl_data = [[Paragraph(f"<b><font color='#FFF8F0'>{h}</font></b>", c_ctr) for h in s_hdrs]]
    for item in data["faculty_summaries"]:
        pct = item["attendance_percentage"]
        pct_col = "#16A34A" if pct >= 75.0 else "#DC2626"
        s_tbl_data.append(
            [
                Paragraph(_xml_esc(item["faculty_name"]), c_left),
                Paragraph(_xml_esc(item["employee_id"]), c_ctr),
                Paragraph(str(item["total_working_days"]), c_ctr),
                Paragraph(str(item["present_days"]), c_ctr),
                Paragraph(str(item["absent_days"]), c_ctr),
                Paragraph(str(item["on_duty_days"]), c_ctr),
                Paragraph(str(item["present_sessions"] + item["on_duty_sessions"]), c_ctr),
                Paragraph(str(item["pending_sessions"]), c_ctr),
                Paragraph(f"<font color='{pct_col}'><b>{pct:.1f}%</b></font>", c_ctr),
            ]
        )
    if not data["faculty_summaries"]:
        s_tbl_data.append([Paragraph("No faculty matched the selected criteria.", c_ctr)] + [Paragraph("", c_ctr)] * 8)

    sum_t = Table(s_tbl_data, colWidths=[175, 80, 75, 75, 75, 80, 75, 75, 90], repeatRows=1)
    sum_style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2B1A13")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DCCFBF")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if not data["faculty_summaries"]:
        sum_style.append(("SPAN", (0, 1), (-1, 1)))
    else:
        for i in range(1, len(s_tbl_data)):
            if i % 2 == 1:
                sum_style.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#F9F6F0")))
    sum_t.setStyle(TableStyle(sum_style))
    elems.extend([sum_t, Spacer(1, 12), Paragraph("Detailed Faculty Session Log", sec_st), Spacer(1, 4)])

    d_hdrs = ["Date", "Faculty", "Period / Time", "Class & Section", "Subject", "Status", "Remarks"]
    d_tbl_data = [[Paragraph(f"<b><font color='#FFF8F0'>{h}</font></b>", c_ctr) for h in d_hdrs]]
    for rec in data["records"]:
        st_v = rec["status"]
        col = "#16A34A" if st_v == "PRESENT" else ("#2563EB" if st_v == "ON_DUTY" else ("#DC2626" if st_v == "ABSENT" else "#D97706"))
        d_tbl_data.append(
            [
                Paragraph(_xml_esc(rec["date"]), c_ctr),
                Paragraph(f"{_xml_esc(rec['faculty_name'])}<br/><font size='6.5' color='#6B5B52'>{_xml_esc(rec['employee_id'])}</font>", c_left),
                Paragraph(f"{_xml_esc(rec['period'])}<br/><font size='6.5' color='#6B5B52'>{_xml_esc(rec['time_slot'])}</font>", c_ctr),
                Paragraph(f"{_xml_esc(rec['class_name'])}<br/><font size='6.5' color='#6B5B52'>{_xml_esc(rec['section'])}</font>", c_left),
                Paragraph(_xml_esc(rec["subject_name"]), c_left),
                Paragraph(f"<font color='{col}'><b>{_xml_esc(st_v)}</b></font>", c_ctr),
                Paragraph(_xml_esc(rec["remarks"]), c_left),
            ]
        )
    if not data["records"]:
        d_tbl_data.append([Paragraph("No faculty session logs found matching filters.", c_ctr)] + [Paragraph("", c_ctr)] * 6)

    det_t = Table(d_tbl_data, colWidths=[68, 130, 88, 145, 125, 65, 160], repeatRows=1)
    det_style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2B1A13")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DCCFBF")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if not data["records"]:
        det_style.append(("SPAN", (0, 1), (-1, 1)))
    else:
        for i in range(1, len(d_tbl_data)):
            if i % 2 == 1:
                det_style.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#F9F6F0")))
    det_t.setStyle(TableStyle(det_style))
    elems.append(det_t)

    doc.build(elems, canvasmaker=NumberedLandscapeCanvas)
    return buf.getvalue()


# ─────────────────────────────────────────────────────────────────────────────
# 3. FACULTY SUBSTITUTION DETAILS REPORT (ENHANCED WITH TIME, SECTION & FACULTY)
# ─────────────────────────────────────────────────────────────────────────────


def build_hod_faculty_substitutions_dataset(
    db: Session,
    department: str,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    class_id: Optional[int] = None,
    faculty_id: Optional[int] = None,
    original_faculty_id: Optional[int] = None,
    substitute_faculty_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    academic_year: Optional[str] = None,
    status: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Strictly department-scoped Faculty Substitution Details dataset with Start Time, End Time, Section,
    and unified Faculty filter (All Faculty or Individual Faculty covering absent OR substitute roles).
    """
    _authorize_dept_class(db, department, class_id)
    target_fac = _authorize_dept_faculty(db, department, faculty_id)
    if original_faculty_id:
        _authorize_dept_faculty(db, department, original_faculty_id)
    if substitute_faculty_id:
        _authorize_dept_faculty(db, department, substitute_faculty_id)
    if from_date and to_date and to_date < from_date:
        raise HTTPException(status_code=400, detail="Start date cannot be later than End date.")

    dept_norm = department.strip().lower()
    dept_faculty_ids = [
        r[0]
        for r in db.query(Faculty.id)
        .filter(func.lower(func.trim(Faculty.department)) == dept_norm, Faculty.is_deleted == False)
        .all()
    ]
    dept_class_ids = [c.id for c in _dept_classes_query(db, department)]

    subs = (
        db.query(FacultySubstitution)
        .options(
            joinedload(FacultySubstitution.period),
            joinedload(FacultySubstitution.absent_faculty),
            joinedload(FacultySubstitution.substitute_faculty),
            joinedload(FacultySubstitution.timetable_entry)
            .joinedload(TimetableEntry.assignment)
            .joinedload(FacultyAssignment.class_section),
            joinedload(FacultySubstitution.timetable_entry)
            .joinedload(TimetableEntry.assignment)
            .joinedload(FacultyAssignment.subject),
        )
        .order_by(FacultySubstitution.date.desc(), FacultySubstitution.id.desc())
        .all()
    )

    st_filter = (status or "All").strip().upper()
    if st_filter in ("ALL", "ALL STATUSES", "ALL SUBSTITUTIONS", ""):
        target_st = None
    elif st_filter == "COMPLETED":
        target_st = "CONFIRMED"
    else:
        target_st = st_filter

    records: List[Dict[str, Any]] = []
    confirmed_count = 0
    cancelled_count = 0
    pending_count = 0

    for idx, sub in enumerate(subs, 1):
        assign = sub.timetable_entry.assignment if sub.timetable_entry else None
        cls_obj = assign.class_section if assign else None
        subj_obj = assign.subject if assign else None

        in_dept = False
        if assign and assign.class_id in dept_class_ids:
            in_dept = True
        elif sub.absent_faculty_id in dept_faculty_ids or sub.substitute_faculty_id in dept_faculty_ids:
            in_dept = True
        if not in_dept:
            continue

        if from_date and sub.date < from_date:
            continue
        if to_date and sub.date > to_date:
            continue
        if class_id and (not assign or assign.class_id != class_id):
            continue
        if subject_id and (not assign or assign.subject_id != subject_id):
            continue
        if academic_year and academic_year not in ("", "All", "All Academic Years"):
            if not cls_obj or (cls_obj.academic_year or "").strip() != academic_year.strip():
                continue
        if target_fac and sub.absent_faculty_id != target_fac.id and sub.substitute_faculty_id != target_fac.id:
            continue
        if original_faculty_id and sub.absent_faculty_id != original_faculty_id:
            continue
        if substitute_faculty_id and sub.substitute_faculty_id != substitute_faculty_id:
            continue

        st_val = sub.status.value if hasattr(sub.status, "value") else str(sub.status)
        if target_st and st_val.upper() != target_st:
            continue

        if st_val.upper() == "CONFIRMED":
            confirmed_count += 1
        elif st_val.upper() == "CANCELLED":
            cancelled_count += 1
        elif st_val.upper() == "PENDING":
            pending_count += 1

        per = sub.period
        _, sec_lbl = extract_class_year_section(cls_obj)
        abs_name = sub.absent_faculty.full_name if sub.absent_faculty else "—"
        sub_name = sub.substitute_faculty.full_name if sub.substitute_faculty else "—"
        focus_name = (
            target_fac.full_name
            if target_fac
            else abs_name
        )
        records.append(
            {
                "id": sub.id,
                "idx": len(records) + 1,
                "faculty_name": focus_name,
                "absent_faculty": abs_name,
                "substitute_faculty": sub_name,
                "absent_faculty_id": sub.absent_faculty_id,
                "substitute_faculty_id": sub.substitute_faculty_id,
                "absent_employee_id": sub.absent_faculty.employee_id if sub.absent_faculty else "—",
                "substitute_employee_id": sub.substitute_faculty.employee_id if sub.substitute_faculty else "—",
                "subject_name": subj_obj.name if subj_obj else "—",
                "subject_code": subj_obj.code if subj_obj else "",
                "class_name": cls_obj.name if cls_obj else "—",
                "section": sec_lbl,
                "academic_year": (cls_obj.academic_year or "—") if cls_obj else "—",
                "date": sub.date,
                "period": per.name if per else f"Period {sub.period_id}",
                "start_time": (per.start_time or "—") if per else "—",
                "end_time": (per.end_time or "—") if per else "—",
                "reason": sub.reason or "—",
                "status": st_val,
            }
        )

    return {
        "report_type": "faculty_substitution",
        "department": department,
        "from_date": from_date or "All Dates",
        "to_date": to_date or "All Dates",
        "applied_filters": {
            "faculty": target_fac.full_name if target_fac else "All Faculty",
            "academic_year": academic_year or "All Academic Years",
            "status": status or "All Statuses",
        },
        "total_records": len(records),
        "confirmed_count": confirmed_count,
        "cancelled_count": cancelled_count,
        "pending_count": pending_count,
        "records": records,
    }


def export_hod_faculty_substitutions_excel(
    db: Session,
    department: str,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    class_id: Optional[int] = None,
    faculty_id: Optional[int] = None,
    original_faculty_id: Optional[int] = None,
    substitute_faculty_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    academic_year: Optional[str] = None,
    status: Optional[str] = None,
) -> bytes:
    data = build_hod_faculty_substitutions_dataset(
        db=db,
        department=department,
        from_date=from_date,
        to_date=to_date,
        class_id=class_id,
        faculty_id=faculty_id,
        original_faculty_id=original_faculty_id,
        substitute_faculty_id=substitute_faculty_id,
        subject_id=subject_id,
        academic_year=academic_year,
        status=status,
    )
    wb = Workbook()
    ws = wb.active
    ws.title = "Faculty Substitutions"
    title_font = Font(name="Arial", size=14, bold=True, color="2B1A13")
    sub_font = Font(name="Arial", size=10, italic=True, color="5A4A42")
    hdr_fill = PatternFill(start_color="2B1A13", end_color="2B1A13", fill_type="solid")
    hdr_font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    alt_fill = PatternFill(start_color="F9F6F0", end_color="F9F6F0", fill_type="solid")
    border = Border(
        left=Side(style="thin", color="D6D3CD"),
        right=Side(style="thin", color="D6D3CD"),
        top=Side(style="thin", color="D6D3CD"),
        bottom=Side(style="thin", color="D6D3CD"),
    )

    gen_str = get_ist_now().strftime("%Y-%m-%d %I:%M %p IST")
    f_desc = f"Faculty: {data['applied_filters']['faculty']} | Year: {data['applied_filters']['academic_year']} | Status: {data['applied_filters']['status']}"
    ws.merge_cells("A1:M1")
    ws["A1"] = f"GO-ON Faculty Substitution Report — Department of {department}"
    ws["A1"].font = title_font
    ws["A1"].alignment = Alignment(horizontal="center")

    ws.merge_cells("A2:M2")
    ws["A2"] = f"Date Range: {data['from_date']} to {data['to_date']} | {f_desc} | Confirmed: {data['confirmed_count']} | Cancelled: {data['cancelled_count']} | Generated: {gen_str}"
    ws["A2"].font = sub_font
    ws["A2"].alignment = Alignment(horizontal="center")

    headers = [
        "#",
        "Faculty Name",
        "Original Faculty",
        "Substitute Faculty",
        "Subject",
        "Class",
        "Section",
        "Date",
        "Period",
        "Start Time",
        "End Time",
        "Reason",
        "Status",
    ]
    for c_idx, h in enumerate(headers, 1):
        c = ws.cell(row=4, column=c_idx, value=h)
        c.fill = hdr_fill
        c.font = hdr_font
        c.alignment = Alignment(horizontal="center")

    row_i = 5
    for rec in data["records"]:
        vals = [
            rec["idx"],
            rec["faculty_name"],
            rec["absent_faculty"],
            rec["substitute_faculty"],
            rec["subject_name"],
            rec["class_name"],
            rec["section"],
            rec["date"],
            rec["period"],
            rec["start_time"],
            rec["end_time"],
            rec["reason"],
            rec["status"],
        ]
        for c_idx, v in enumerate(vals, 1):
            cell = ws.cell(row=row_i, column=c_idx, value=v)
            cell.border = border
            if row_i % 2 == 1:
                cell.fill = alt_fill
            cell.alignment = Alignment(horizontal="left" if c_idx in (2, 3, 4, 5, 6, 12) else "center")
        row_i += 1
    if not data["records"]:
        ws.merge_cells(f"A{row_i}:M{row_i}")
        ws.cell(row=row_i, column=1, value="No substitution records matched the selected filters.").alignment = Alignment(horizontal="center")
    _normalize_excel_workbook_widths(ws)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_hod_faculty_substitutions_pdf(
    db: Session,
    department: str,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    class_id: Optional[int] = None,
    faculty_id: Optional[int] = None,
    original_faculty_id: Optional[int] = None,
    substitute_faculty_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    academic_year: Optional[str] = None,
    status: Optional[str] = None,
) -> bytes:
    data = build_hod_faculty_substitutions_dataset(
        db=db,
        department=department,
        from_date=from_date,
        to_date=to_date,
        class_id=class_id,
        faculty_id=faculty_id,
        original_faculty_id=original_faculty_id,
        substitute_faculty_id=substitute_faculty_id,
        subject_id=subject_id,
        academic_year=academic_year,
        status=status,
    )
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=18, rightMargin=18, topMargin=20, bottomMargin=28)
    styles = getSampleStyleSheet()
    title_st = ParagraphStyle("T", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=15, textColor=colors.HexColor("#2B1A13"), alignment=TA_CENTER)
    sub_st = ParagraphStyle("S", parent=styles["Normal"], fontName="Helvetica", fontSize=9, textColor=colors.HexColor("#6B5B52"), alignment=TA_CENTER)
    c_left = ParagraphStyle("CL", parent=styles["Normal"], fontName="Helvetica", fontSize=7.2, leading=9.2, textColor=colors.HexColor("#22150F"), alignment=TA_LEFT)
    c_ctr = ParagraphStyle("CC", parent=styles["Normal"], fontName="Helvetica", fontSize=7.2, leading=9.2, textColor=colors.HexColor("#22150F"), alignment=TA_CENTER)

    gen_str = get_ist_now().strftime("%Y-%m-%d %I:%M %p IST")
    f_desc = f"Faculty: {data['applied_filters']['faculty']} | Year: {data['applied_filters']['academic_year']} | Status: {data['applied_filters']['status']}"
    elems: List[Any] = [
        Paragraph(f"GO-ON Faculty Substitution Report — Department of {_xml_esc(department)}", title_st),
        Spacer(1, 3),
        Paragraph(f"Category: Faculty Substitution Details &nbsp;|&nbsp; Date Range: {_xml_esc(data['from_date'])} to {_xml_esc(data['to_date'])}", sub_st),
        Paragraph(f"Filters: {_xml_esc(f_desc)} &nbsp;|&nbsp; Total: {data['total_records']} (Confirmed: {data['confirmed_count']}, Cancelled: {data['cancelled_count']}) &nbsp;|&nbsp; Generated: {_xml_esc(gen_str)}", sub_st),
        Spacer(1, 8),
    ]

    hdrs = ["#", "Original Faculty", "Substitute Faculty", "Subject", "Class & Section", "Date", "Period", "Start", "End", "Reason", "Status"]
    rows_data = [[Paragraph(f"<b><font color='#FFF8F0'>{h}</font></b>", c_ctr) for h in hdrs]]
    for rec in data["records"]:
        st_v = rec["status"]
        col = "#16A34A" if st_v == "CONFIRMED" else ("#DC2626" if st_v == "CANCELLED" else "#D97706")
        rows_data.append(
            [
                Paragraph(str(rec["idx"]), c_ctr),
                Paragraph(_xml_esc(rec["absent_faculty"]), c_left),
                Paragraph(_xml_esc(rec["substitute_faculty"]), c_left),
                Paragraph(_xml_esc(rec["subject_name"]), c_left),
                Paragraph(f"{_xml_esc(rec['class_name'])}<br/><font size='6.5' color='#6B5B52'>Sec: {_xml_esc(rec['section'])}</font>", c_left),
                Paragraph(_xml_esc(rec["date"]), c_ctr),
                Paragraph(_xml_esc(rec["period"]), c_ctr),
                Paragraph(_xml_esc(rec["start_time"]), c_ctr),
                Paragraph(_xml_esc(rec["end_time"]), c_ctr),
                Paragraph(_xml_esc(rec["reason"]), c_left),
                Paragraph(f"<font color='{col}'><b>{_xml_esc(st_v)}</b></font>", c_ctr),
            ]
        )
    if not data["records"]:
        rows_data.append([Paragraph("No faculty substitutions matched the selected filters.", c_ctr)] + [Paragraph("", c_ctr)] * 10)

    tbl = Table(rows_data, colWidths=[22, 85, 85, 85, 110, 58, 48, 42, 42, 130, 58], repeatRows=1)
    t_style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2B1A13")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DCCFBF")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if not data["records"]:
        t_style.append(("SPAN", (0, 1), (-1, 1)))
    else:
        for i in range(1, len(rows_data)):
            if i % 2 == 1:
                t_style.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#F9F6F0")))
    tbl.setStyle(TableStyle(t_style))
    elems.append(tbl)
    doc.build(elems, canvasmaker=NumberedLandscapeCanvas)
    return buf.getvalue()


# ─────────────────────────────────────────────────────────────────────────────
# 4. STUDENT DETAILS & BELOW 75% ADVANCED REPORTING
# ─────────────────────────────────────────────────────────────────────────────


def build_hod_student_advanced_report(
    db: Session,
    department: str,
    period: Optional[str] = "today",
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    academic_year: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    semester: Optional[str] = None,
    section: Optional[str] = None,
    student_id: Optional[int] = None,
    status: Optional[str] = "All",
    below_75_only: bool = False,
    subject_id: Optional[int] = None,
    search: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Authoritative Student Details & Below-75% report dataset for HOD's department.
    Enforces:
      - Exact department scoping
      - Reversed/Future date validation
      - Pending sessions never treated as Absent or completed attendance
      - Deduplication per (student_id, date, period_number)
      - AttendancePolicyEngine exact calculation rules and strict '< 75.0%' threshold for Below 75%
    """
    p_raw = (period or "today").strip().lower().replace(" ", "_")
    is_overall_below75 = below_75_only and p_raw in ("overall", "all_time", "term")
    if is_overall_below75:
        today_ist = get_ist_now().date()
        f_str, t_str, period_norm = ("ALL", today_ist.isoformat(), "overall")
    else:
        f_str, t_str, period_norm = validate_and_resolve_date_range(
            period=p_raw,
            from_date=from_date,
            to_date=to_date,
            allow_future=False,
        )

    _authorize_dept_class(db, department, class_id)
    target_student = _authorize_dept_student(db, department, student_id)

    dept_norm = department.strip().lower()
    st_q = (
        db.query(Student)
        .options(joinedload(Student.class_section))
        .filter(
            func.lower(func.trim(Student.department)) == dept_norm,
            Student.is_active == True,
            Student.is_deleted == False,
        )
    )
    if class_id is not None:
        st_q = st_q.filter(Student.class_id == class_id)
    if target_student is not None:
        st_q = st_q.filter(Student.id == target_student.id)
    if semester and semester.strip() not in ("", "All", "All Semesters"):
        st_q = st_q.filter(Student.semester == semester.strip())
    if search and search.strip():
        s_term = f"%{search.strip().lower()}%"
        st_q = st_q.filter(
            or_(
                func.lower(Student.full_name).like(s_term),
                func.lower(Student.roll_number).like(s_term),
            )
        )
    candidate_students = st_q.order_by(Student.roll_number.asc()).all()

    matched_students: List[Student] = []
    for st in candidate_students:
        cs = st.class_section
        if academic_year and academic_year.strip() not in ("", "All", "All Academic Years"):
            if not cs or (cs.academic_year or "").strip() != academic_year.strip():
                continue
        if not _class_matches_year_filter(cs, year):
            continue
        if not _class_matches_section(cs, section):
            continue
        matched_students.append(st)

    policy_engine = AttendancePolicyEngine(db)
    policy = policy_engine.policy
    threshold = 75.0
    student_ids = [s.id for s in matched_students]
    student_map = {s.id: s for s in matched_students}

    applied_filters = {
        "academic_year": academic_year or "All",
        "year": year or "All Years",
        "class_id": class_id,
        "class_name": (
            matched_students[0].class_section.name
            if (class_id and matched_students and matched_students[0].class_section)
            else ("All Department Classes" if not class_id else f"Class {class_id}")
        ),
        "semester": semester or "All",
        "section": section or "All",
        "student": f"{target_student.full_name} ({target_student.roll_number})" if target_student else "All Department Students",
        "status": status or "All",
        "below_75_only": below_75_only,
    }

    # Authoritative student summaries using AttendancePolicyEngine
    batch_stats = policy_engine.calculate_students_attendance_batch(
        student_ids=student_ids,
        date_from=None if is_overall_below75 else f_str,
        date_to=None if is_overall_below75 else t_str,
    )

    # For log & daily & pending computation when not overall-only (or compute log within period if dates bounded)
    log_from = get_ist_now().date().isoformat() if is_overall_below75 else f_str
    log_to = get_ist_now().date().isoformat() if is_overall_below75 else t_str

    raw_logs = []
    if student_ids:
        rec_q = (
            db.query(AttendanceRecord)
            .options(
                joinedload(AttendanceRecord.session).joinedload(ClassSession.faculty),
                joinedload(AttendanceRecord.session)
                .joinedload(ClassSession.timetable_entry)
                .joinedload(TimetableEntry.period),
                joinedload(AttendanceRecord.session)
                .joinedload(ClassSession.timetable_entry)
                .joinedload(TimetableEntry.assignment)
                .joinedload(FacultyAssignment.subject),
                joinedload(AttendanceRecord.session)
                .joinedload(ClassSession.timetable_entry)
                .joinedload(TimetableEntry.assignment)
                .joinedload(FacultyAssignment.class_section),
            )
            .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
            .filter(
                AttendanceRecord.student_id.in_(student_ids),
                ClassSession.status != SessionStatus.CANCELLED,
                ClassSession.date >= log_from,
                ClassSession.date <= log_to,
            )
        )
        raw_logs = rec_q.all()

    # Deduplicate log entries per (student_id, date, period_number) cleanly
    dedup_rec_map: Dict[Tuple[int, str, int], AttendanceRecord] = {}
    for rec in raw_logs:
        sess = rec.session
        if not sess:
            continue
        if rec.status in (AttendanceStatus.NO_CLASS, AttendanceStatus.SUSPENDED):
            continue
        tt = sess.timetable_entry
        assign = tt.assignment if tt else None
        if subject_id and (not assign or assign.subject_id != subject_id):
            continue
        per = tt.period if tt else None
        p_num = per.period_number if per and per.period_number else -(sess.id)
        key = (rec.student_id, sess.date, p_num)
        existing = dedup_rec_map.get(key)
        if existing is None or rec.id > existing.id:
            dedup_rec_map[key] = rec

    # Detect scheduled Pending slots in [log_from..log_to] without modifying attendance records
    matched_class_ids = sorted({s.class_id for s in matched_students if s.class_id})
    sched_slots_by_cid_day: Dict[Tuple[int, str], List[TimetableEntry]] = {}
    if matched_class_ids:
        tt_q = (
            db.query(TimetableEntry)
            .options(
                joinedload(TimetableEntry.period),
                joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.subject),
                joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.faculty),
                joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.class_section),
            )
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .join(Period, TimetableEntry.period_id == Period.id)
            .filter(FacultyAssignment.class_id.in_(matched_class_ids))
        )
        if subject_id:
            tt_q = tt_q.filter(FacultyAssignment.subject_id == subject_id)
        for ent in tt_q.all():
            per = ent.period
            assign = ent.assignment
            if not per or not assign or (per.period_number is not None and per.period_number <= 0):
                continue
            p_name = (per.name or "").upper()
            s_code = (assign.subject.code or "").upper() if assign.subject else ""
            s_name = (assign.subject.name or "").upper() if assign.subject else ""
            if any(t in p_name or t in s_code or t in s_name for t in ("BREAK", "LUNCH", "RECESS")):
                continue
            d_norm = normalize_day_name(ent.day_of_week or "").lower()
            sched_slots_by_cid_day.setdefault((assign.class_id, d_norm), []).append(ent)

    holiday_map = _resolve_holidays_for_dept(db, department, log_from, log_to)
    f_dt_log = dt_date.fromisoformat(log_from)
    t_dt_log = dt_date.fromisoformat(log_to)

    pending_slots_per_student: Dict[int, int] = {}
    daily_stats: Dict[str, Dict[str, Any]] = {}
    log_rows_all: List[Dict[str, Any]] = []

    def _ensure_daily(d_s: str, day_nm: str):
        if d_s not in daily_stats:
            daily_stats[d_s] = {
                "date": d_s,
                "day_name": day_nm,
                "present_count": 0,
                "absent_count": 0,
                "od_count": 0,
                "pending_count": 0,
                "completed_count": 0,
                "attendance_percentage": 0.0,
            }
        return daily_stats[d_s]

    # Populate recorded rows first
    recorded_keys: Set[Tuple[int, str, int]] = set()
    for (sid, d_s, p_num), rec in dedup_rec_map.items():
        st = student_map.get(sid)
        sess = rec.session
        if not st or not sess:
            continue
        tt = sess.timetable_entry
        assign = tt.assignment if tt else None
        cs = st.class_section or (assign.class_section if assign else None)
        subj_obj = assign.subject if assign else None
        yr_lbl, sec_lbl = extract_class_year_section(cs)
        per = tt.period if tt else None
        p_lbl = per.name if per else (f"Period {p_num}" if p_num > 0 else "Session")
        time_rng = f" ({per.start_time}-{per.end_time})" if (per and per.start_time and per.end_time) else ""
        try:
            day_nm = dt_date.fromisoformat(d_s).strftime("%A")
        except Exception:
            day_nm = ""
        d_bucket = _ensure_daily(d_s, day_nm)

        if rec.status == AttendanceStatus.PRESENT:
            st_code = "PRESENT"
            recorded_keys.add((sid, d_s, p_num))
            d_bucket["present_count"] += 1
        elif rec.status == AttendanceStatus.ABSENT:
            st_code = "ABSENT"
            recorded_keys.add((sid, d_s, p_num))
            d_bucket["absent_count"] += 1
        elif rec.status == AttendanceStatus.OD:
            st_code = "OD"
            recorded_keys.add((sid, d_s, p_num))
            d_bucket["od_count"] += 1
        else:
            st_code = "PENDING"
            pending_slots_per_student[sid] = pending_slots_per_student.get(sid, 0) + 1
            d_bucket["pending_count"] += 1

        log_rows_all.append(
            {
                "student_id": st.id,
                "roll_number": st.roll_number,
                "student_name": st.full_name,
                "class_name": cs.name if cs else "—",
                "section": sec_lbl,
                "year": yr_lbl,
                "semester": st.semester or "—",
                "subject_name": subj_obj.name if subj_obj else "—",
                "session_label": f"{p_lbl}{time_rng}",
                "attendance_date": d_s,
                "attendance_time": "Not Recorded" if st_code == "PENDING" else _safe_dt_ist_time(rec.marked_at),
                "status": st_code,
                "marked_by": sess.faculty.full_name if sess.faculty else "System",
            }
        )

    # Enumerate Pending scheduled slots (not recorded & not holiday)
    if not is_overall_below75:
        cur_d = f_dt_log
        while cur_d <= t_dt_log:
            d_s = cur_d.isoformat()
            d_nm = cur_d.strftime("%A")
            d_low = d_nm.lower()
            for st in matched_students:
                if not st.class_id:
                    continue
                slots = sched_slots_by_cid_day.get((st.class_id, d_low), [])
                for ent in slots:
                    per = ent.period
                    p_num = per.period_number if per else None
                    if not p_num or (st.id, d_s, p_num) in recorded_keys:
                        continue
                    # Also check if a NOT_ENTERED row was already added for (st.id, d_s, p_num)
                    if (st.id, d_s, p_num) in dedup_rec_map:
                        continue
                    if _is_holiday_slot(holiday_map, d_s, p_num):
                        continue
                    assign = ent.assignment
                    cs = st.class_section or (assign.class_section if assign else None)
                    yr_lbl, sec_lbl = extract_class_year_section(cs)
                    time_rng = f" ({per.start_time}-{per.end_time})" if (per.start_time and per.end_time) else ""
                    pending_slots_per_student[st.id] = pending_slots_per_student.get(st.id, 0) + 1
                    d_bucket = _ensure_daily(d_s, d_nm)
                    d_bucket["pending_count"] += 1
                    fac_name = assign.display_faculty_name if assign else "Assigned Faculty"
                    log_rows_all.append(
                        {
                            "student_id": st.id,
                            "roll_number": st.roll_number,
                            "student_name": st.full_name,
                            "class_name": cs.name if cs else "—",
                            "section": sec_lbl,
                            "year": yr_lbl,
                            "semester": st.semester or "—",
                            "subject_name": assign.subject.name if (assign and assign.subject) else "—",
                            "session_label": f"{per.name}{time_rng}",
                            "attendance_date": d_s,
                            "attendance_time": "Not Recorded",
                            "status": "PENDING",
                            "marked_by": f"{fac_name} (Pending)",
                        }
                    )
            cur_d += timedelta(days=1)

    # Finalize Daily Percentages using policy OD mode (pending strictly excluded!)
    od_counts_as_present = getattr(policy, "od_calculation_mode", "COUNT_AS_PRESENT") == "COUNT_AS_PRESENT"
    daily_summaries = []
    for d_s in sorted(daily_stats.keys(), reverse=True):
        dbkt = daily_stats[d_s]
        comp = dbkt["present_count"] + dbkt["absent_count"] + dbkt["od_count"]
        credited = dbkt["present_count"] + (dbkt["od_count"] if od_counts_as_present else 0)
        dbkt["completed_count"] = comp
        dbkt["attendance_percentage"] = _safe_percentage(credited, comp) if comp > 0 else 0.0
        daily_summaries.append(dbkt)

    # Build Student-Level Summaries
    student_summaries: List[Dict[str, Any]] = []
    below_75_count = 0
    for st in matched_students:
        st_att = batch_stats.get(st.id, {})
        total_el = int(st_att.get("total", 0))
        attended = int(st_att.get("present", 0))
        abs_cnt = int(st_att.get("absent", 0))
        od_cnt = int(st_att.get("od", 0))
        pure_pres = max(0, attended - od_cnt) if od_counts_as_present else attended
        pct = float(st_att.get("percentage", 0.0))
        raw_pct = float(st_att.get("raw_percentage", pct))
        # Exact rule: strict < 75.0% when eligible sessions > 0 (exact 75.0% NOT included!)
        is_below = total_el > 0 and raw_pct < threshold
        if is_below:
            below_75_count += 1
        if below_75_only and not is_below:
            continue

        yr_lbl, sec_lbl = extract_class_year_section(st.class_section)
        student_summaries.append(
            {
                "idx": len(student_summaries) + 1,
                "student_id": st.id,
                "roll_number": st.roll_number,
                "student_name": st.full_name,
                "class_id": st.class_id,
                "class_name": st.class_section.name if st.class_section else "Unassigned",
                "section": sec_lbl,
                "year": yr_lbl,
                "academic_year": (st.class_section.academic_year or "—") if st.class_section else "—",
                "semester": st.semester or "—",
                "total_eligible_sessions": total_el,
                "attended_sessions": attended,
                "present_sessions": pure_pres,
                "od_sessions": od_cnt,
                "missed_sessions": abs_cnt,
                "pending_sessions": pending_slots_per_student.get(st.id, 0),
                "attendance_percentage": pct,
                "is_below_75": is_below,
                "status_label": (
                    "No Recorded Sessions"
                    if total_el == 0
                    else ("Below 75%" if is_below else "Compliant (>=75%)")
                ),
            }
        )

    if below_75_only:
        student_summaries.sort(key=lambda r: (r["attendance_percentage"], r["roll_number"]))
        for idx, item in enumerate(student_summaries, 1):
            item["idx"] = idx

    # Distinct status filter on log rows (Present != OD != Absent != Pending)
    st_filter_low = (status or "All").strip().lower()
    if st_filter_low in ("all", "all statuses", ""):
        target_log_status = None
    elif st_filter_low == "present":
        target_log_status = "PRESENT"
    elif st_filter_low == "absent":
        target_log_status = "ABSENT"
    elif st_filter_low in ("on-duty", "on_duty", "od", "on duty"):
        target_log_status = "OD"
    elif st_filter_low == "pending":
        target_log_status = "PENDING"
    else:
        target_log_status = st_filter_low.upper()

    if below_75_only:
        allowed_sids = {s["student_id"] for s in student_summaries}
        filtered_logs = [r for r in log_rows_all if r["student_id"] in allowed_sids]
    else:
        filtered_logs = list(log_rows_all)

    if target_log_status:
        filtered_logs = [r for r in filtered_logs if r["status"] == target_log_status]

    filtered_logs.sort(key=lambda r: (r["attendance_date"], r["roll_number"], r["session_label"]), reverse=True)

    # Distinct log KPIs across full matched scope (or cumulative batch_stats for Overall Term Below-75%)
    if is_overall_below75:
        total_od_rec = sum(int(v.get("od", 0)) for v in batch_stats.values())
        total_abs_rec = sum(int(v.get("absent", 0)) for v in batch_stats.values())
        credited_all = sum(int(v.get("present", 0)) for v in batch_stats.values())
        total_comp_rec = sum(int(v.get("total", 0)) for v in batch_stats.values())
        total_pres_rec = max(0, credited_all - (total_od_rec if od_counts_as_present else 0))
        total_pend_rec = 0
        overall_pct = _safe_percentage(credited_all, total_comp_rec) if total_comp_rec > 0 else 0.0
    else:
        total_pres_rec = sum(1 for r in log_rows_all if r["status"] == "PRESENT")
        total_abs_rec = sum(1 for r in log_rows_all if r["status"] == "ABSENT")
        total_od_rec = sum(1 for r in log_rows_all if r["status"] == "OD")
        total_pend_rec = sum(1 for r in log_rows_all if r["status"] == "PENDING")
        total_comp_rec = total_pres_rec + total_abs_rec + total_od_rec
        credited_all = total_pres_rec + (total_od_rec if od_counts_as_present else 0)
        overall_pct = _safe_percentage(credited_all, total_comp_rec) if total_comp_rec > 0 else 0.0

    # Unique students counted cleanly without duplicate session inflation for Today Summary
    present_students = {r["student_id"] for r in log_rows_all if r["status"] == "PRESENT"}
    absent_students = {r["student_id"] for r in log_rows_all if r["status"] == "ABSENT"}
    od_students = {r["student_id"] for r in log_rows_all if r["status"] == "OD"}
    pending_only_students = (
        {r["student_id"] for r in log_rows_all if r["status"] == "PENDING"}
        - present_students
        - absent_students
        - od_students
    )

    return {
        "report_type": "students_below_75" if below_75_only else "student_attendance",
        "department": department,
        "period": period_norm,
        "from_date": f_str,
        "to_date": t_str,
        "applied_filters": applied_filters,
        "summary": {
            "total_students_in_scope": len(matched_students),
            "filtered_student_count": len(student_summaries),
            "below_75_count": below_75_count,
            "present_records": total_pres_rec,
            "absent_records": total_abs_rec,
            "od_records": total_od_rec,
            "pending_records": total_pend_rec,
            "unique_present_students": len(present_students),
            "unique_absent_students": len(absent_students),
            "unique_od_students": len(od_students),
            "unique_pending_only_students": len(pending_only_students),
            "completed_records": total_comp_rec,
            "overall_attendance_percentage": overall_pct,
            "displayed_log_records": len(filtered_logs),
            "od_policy_mode": getattr(policy, "od_calculation_mode", "COUNT_AS_PRESENT"),
            "minimum_threshold": threshold,
        },
        "daily_summaries": daily_summaries,
        "student_summaries": student_summaries,
        "records": filtered_logs,
    }


def export_hod_student_advanced_excel(db: Session, department: str, **kwargs) -> bytes:
    """Generates multi-sheet .xlsx for Student Details or Students Below 75% Attendance."""
    data = build_hod_student_advanced_report(db=db, department=department, **kwargs)
    is_b75 = bool(kwargs.get("below_75_only", False))
    wb = Workbook()

    title_font = Font(name="Arial", size=14, bold=True, color="2B1A13")
    sub_font = Font(name="Arial", size=10, italic=True, color="5A4A42")
    hdr_fill = PatternFill(start_color="2B1A13", end_color="2B1A13", fill_type="solid")
    hdr_font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    alt_fill = PatternFill(start_color="F9F6F0", end_color="F9F6F0", fill_type="solid")
    border = Border(
        left=Side(style="thin", color="D6D3CD"),
        right=Side(style="thin", color="D6D3CD"),
        top=Side(style="thin", color="D6D3CD"),
        bottom=Side(style="thin", color="D6D3CD"),
    )

    gen_str = get_ist_now().strftime("%Y-%m-%d %I:%M %p IST")
    af = data["applied_filters"]
    filter_desc = (
        f"Scope: {af['student']} | Year: {af['year']} | Sem: {af['semester']} | Section: {af['section']} | "
        f"Period: {data['period'].upper()} ({data['from_date']} to {data['to_date']}) | Status: {af['status']}"
    )
    report_title = (
        f"GO-ON Students Below 75% Attendance Report — {department}"
        if is_b75
        else f"GO-ON Student Attendance Report — {department}"
    )

    # Sheet 1: Student Summary
    ws_sum = wb.active
    ws_sum.title = "Below 75% Students" if is_b75 else "Student Summary"
    ws_sum.merge_cells("A1:M1")
    ws_sum["A1"] = report_title
    ws_sum["A1"].font = title_font
    ws_sum["A1"].alignment = Alignment(horizontal="center")

    ws_sum.merge_cells("A2:M2")
    ws_sum["A2"] = f"{filter_desc} | Generated: {gen_str}"
    ws_sum["A2"].font = sub_font
    ws_sum["A2"].alignment = Alignment(horizontal="center")

    sm = data["summary"]
    kpi_items = [
        ("Students in Scope", sm["total_students_in_scope"]),
        ("Below 75% Students", sm["below_75_count"]),
        ("Present Records", sm["present_records"]),
        ("Absent Records", sm["absent_records"]),
        ("On-Duty Records", sm["od_records"]),
        ("Pending (Not Recorded)", sm["pending_records"]),
        ("Overall Attendance %", f"{sm['overall_attendance_percentage']:.1f}%"),
    ]
    for c_i, (k_l, k_v) in enumerate(kpi_items, 1):
        c1 = ws_sum.cell(row=4, column=c_i, value=k_l)
        c1.fill = PatternFill(start_color="F3ECE4", end_color="F3ECE4", fill_type="solid")
        c1.font = Font(name="Arial", size=9, bold=True, color="6B5B52")
        c1.border = border
        c1.alignment = Alignment(horizontal="center")
        c2 = ws_sum.cell(row=5, column=c_i, value=k_v)
        c2.font = Font(name="Arial", size=11, bold=True, color="2B1A13")
        c2.border = border
        c2.alignment = Alignment(horizontal="center")

    s_headers = [
        "#",
        "Register Number",
        "Student Name",
        "Class",
        "Section",
        "Year",
        "Semester",
        "Total Eligible",
        "Attended",
        "Missed",
        "Pending Slots",
        "Attendance %",
        "Status",
    ]
    for c_i, h in enumerate(s_headers, 1):
        c = ws_sum.cell(row=7, column=c_i, value=h)
        c.fill = hdr_fill
        c.font = hdr_font
        c.alignment = Alignment(horizontal="center")

    r_idx = 8
    for item in data["student_summaries"]:
        vals = [
            item["idx"],
            item["roll_number"],
            item["student_name"],
            item["class_name"],
            item["section"],
            item["year"],
            item["semester"],
            item["total_eligible_sessions"],
            item["attended_sessions"],
            item["missed_sessions"],
            item["pending_sessions"],
            round(float(item["attendance_percentage"]), 1),
            item["status_label"],
        ]
        for c_i, val in enumerate(vals, 1):
            c = ws_sum.cell(row=r_idx, column=c_i, value=val)
            c.border = border
            if r_idx % 2 == 1:
                c.fill = alt_fill
            c.alignment = Alignment(horizontal="left" if c_i in (3, 4) else "center")
            if c_i == 12:
                c.number_format = '0.0"%"'
                c.font = Font(name="Arial", size=10, bold=True, color="B71C1C" if item["is_below_75"] else "1B5E20")
        r_idx += 1

    if not data["student_summaries"]:
        ws_sum.merge_cells(f"A{r_idx}:M{r_idx}")
        ws_sum.cell(row=r_idx, column=1, value="No students matched the selected filters.").alignment = Alignment(horizontal="center")
    _normalize_excel_workbook_widths(ws_sum)

    # Sheet 2: Detailed Session Log
    if not is_b75 or data["records"]:
        ws_log = wb.create_sheet("Attendance Log")
        ws_log.merge_cells("A1:K1")
        ws_log["A1"] = f"GO-ON Detailed Student Attendance Log — {department}"
        ws_log["A1"].font = title_font
        ws_log["A1"].alignment = Alignment(horizontal="center")

        ws_log.merge_cells("A2:K2")
        ws_log["A2"] = f"{filter_desc} | Generated: {gen_str}"
        ws_log["A2"].font = sub_font
        ws_log["A2"].alignment = Alignment(horizontal="center")

        l_headers = [
            "Register Number",
            "Student Name",
            "Class",
            "Section",
            "Subject",
            "Session / Period",
            "Attendance Date",
            "Attendance Time",
            "Status",
            "Marked By",
        ]
        for c_i, h in enumerate(l_headers, 1):
            c = ws_log.cell(row=4, column=c_i, value=h)
            c.fill = hdr_fill
            c.font = hdr_font
            c.alignment = Alignment(horizontal="center")

        lr = 5
        for rec in data["records"]:
            vals = [
                rec["roll_number"],
                rec["student_name"],
                rec["class_name"],
                rec["section"],
                rec["subject_name"],
                rec["session_label"],
                rec["attendance_date"],
                rec["attendance_time"],
                rec["status"],
                rec["marked_by"],
            ]
            for c_i, val in enumerate(vals, 1):
                c = ws_log.cell(row=lr, column=c_i, value=val)
                c.border = border
                if lr % 2 == 1:
                    c.fill = alt_fill
                c.alignment = Alignment(horizontal="left" if c_i in (2, 3, 5, 6, 10) else "center")
            lr += 1
        if not data["records"]:
            ws_log.merge_cells(f"A{lr}:J{lr}")
            ws_log.cell(row=lr, column=1, value="No session attendance log entries matched the active filters.").alignment = Alignment(horizontal="center")
        _normalize_excel_workbook_widths(ws_log)

    # Sheet 3: Daily Attendance Pattern (when daily summaries exist)
    if data["daily_summaries"] and not is_b75:
        ws_day = wb.create_sheet("Daily Pattern")
        ws_day.merge_cells("A1:H1")
        ws_day["A1"] = f"GO-ON Daily Student Attendance Breakdown — {department}"
        ws_day["A1"].font = title_font
        ws_day["A1"].alignment = Alignment(horizontal="center")

        d_headers = ["Date", "Day", "Present", "Absent", "On-Duty", "Pending", "Completed", "Attendance %"]
        for c_i, h in enumerate(d_headers, 1):
            c = ws_day.cell(row=3, column=c_i, value=h)
            c.fill = hdr_fill
            c.font = hdr_font
            c.alignment = Alignment(horizontal="center")
        dr = 4
        for d in data["daily_summaries"]:
            vals = [
                d["date"],
                d["day_name"],
                d["present_count"],
                d["absent_count"],
                d["od_count"],
                d["pending_count"],
                d["completed_count"],
                round(float(d["attendance_percentage"]), 1),
            ]
            for c_i, val in enumerate(vals, 1):
                c = ws_day.cell(row=dr, column=c_i, value=val)
                c.border = border
                c.alignment = Alignment(horizontal="center")
                if c_i == 8:
                    c.number_format = '0.0"%"'
            dr += 1
        _normalize_excel_workbook_widths(ws_day)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_hod_student_advanced_pdf(db: Session, department: str, **kwargs) -> bytes:
    """Generates landscape A4 PDF with Page X of Y numbering for Student Details or Below 75%."""
    data = build_hod_student_advanced_report(db=db, department=department, **kwargs)
    is_b75 = bool(kwargs.get("below_75_only", False))

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=18, rightMargin=18, topMargin=20, bottomMargin=28)
    styles = getSampleStyleSheet()
    title_st = ParagraphStyle("T", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=15, textColor=colors.HexColor("#2B1A13"), alignment=TA_CENTER)
    sub_st = ParagraphStyle("S", parent=styles["Normal"], fontName="Helvetica", fontSize=8.8, textColor=colors.HexColor("#6B5B52"), alignment=TA_CENTER)
    sec_st = ParagraphStyle("Sec", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=10.5, textColor=colors.HexColor("#2B1A13"))
    c_left = ParagraphStyle("CL", parent=styles["Normal"], fontName="Helvetica", fontSize=7.2, leading=9.2, textColor=colors.HexColor("#22150F"), alignment=TA_LEFT)
    c_ctr = ParagraphStyle("CC", parent=styles["Normal"], fontName="Helvetica", fontSize=7.2, leading=9.2, textColor=colors.HexColor("#22150F"), alignment=TA_CENTER)

    gen_str = get_ist_now().strftime("%Y-%m-%d %I:%M %p IST")
    af = data["applied_filters"]
    filter_desc = (
        f"Scope: {af['student']} | Year: {af['year']} | Sem: {af['semester']} | Section: {af['section']} | "
        f"Status: {af['status']}"
    )
    report_title = (
        f"GO-ON Students Below 75% Attendance Report — {_xml_esc(department)}"
        if is_b75
        else f"GO-ON Student Attendance Report — {_xml_esc(department)}"
    )
    elems: List[Any] = [
        Paragraph(report_title, title_st),
        Spacer(1, 3),
        Paragraph(f"Category: {'Students Below 75% Attendance (&lt;75.0%)' if is_b75 else 'Student Details'} &nbsp;|&nbsp; Period: {_xml_esc(data['period'].upper())} ({_xml_esc(data['from_date'])} to {_xml_esc(data['to_date'])})", sub_st),
        Paragraph(f"Filters: {_xml_esc(filter_desc)} &nbsp;|&nbsp; Generated: {_xml_esc(gen_str)}", sub_st),
        Spacer(1, 8),
    ]

    sm = data["summary"]
    kpi_rows = [
        [Paragraph(f"<b>{h}</b>", c_ctr) for h in ("Students in Scope", "Below 75%", "Present", "Absent", "On-Duty", "Pending", "Overall %")],
        [
            Paragraph(str(sm["total_students_in_scope"]), c_ctr),
            Paragraph(f"<font color='#DC2626'><b>{sm['below_75_count']}</b></font>", c_ctr),
            Paragraph(f"<font color='#16A34A'><b>{sm['present_records']}</b></font>", c_ctr),
            Paragraph(f"<font color='#DC2626'><b>{sm['absent_records']}</b></font>", c_ctr),
            Paragraph(f"<font color='#2563EB'><b>{sm['od_records']}</b></font>", c_ctr),
            Paragraph(f"<font color='#D97706'><b>{sm['pending_records']}</b></font>", c_ctr),
            Paragraph(f"<b>{sm['overall_attendance_percentage']:.1f}%</b>", c_ctr),
        ],
    ]
    kt = Table(kpi_rows, colWidths=[110, 95, 100, 100, 100, 110, 115])
    kt.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F3ECE4")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DCCFBF")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elems.extend([kt, Spacer(1, 10)])

    if is_b75 or data["period"] in ("this_week", "this_month", "custom", "overall"):
        elems.append(Paragraph("Students Below 75% Attendance (< 75.0%)" if is_b75 else "Student Attendance Summary", sec_st))
        elems.append(Spacer(1, 4))
        s_hdrs = ["#", "Register No", "Student Name", "Class", "Section", "Sem", "Eligible", "Attended", "Missed", "Attendance %", "Status"]
        s_rows = [[Paragraph(f"<b><font color='#FFF8F0'>{h}</font></b>", c_ctr) for h in s_hdrs]]
        for item in data["student_summaries"]:
            pct = item["attendance_percentage"]
            col = "#DC2626" if item["is_below_75"] else "#16A34A"
            s_rows.append(
                [
                    Paragraph(str(item["idx"]), c_ctr),
                    Paragraph(_xml_esc(item["roll_number"]), c_ctr),
                    Paragraph(_xml_esc(item["student_name"]), c_left),
                    Paragraph(_xml_esc(item["class_name"]), c_left),
                    Paragraph(_xml_esc(item["section"]), c_ctr),
                    Paragraph(_xml_esc(item["semester"]), c_ctr),
                    Paragraph(str(item["total_eligible_sessions"]), c_ctr),
                    Paragraph(str(item["attended_sessions"]), c_ctr),
                    Paragraph(str(item["missed_sessions"]), c_ctr),
                    Paragraph(f"<font color='{col}'><b>{pct:.1f}%</b></font>", c_ctr),
                    Paragraph(f"<font color='{col}'><b>{_xml_esc(item['status_label'])}</b></font>", c_ctr),
                ]
            )
        if not data["student_summaries"]:
            s_rows.append([Paragraph("No students matched the selected criteria.", c_ctr)] + [Paragraph("", c_ctr)] * 10)

        st_tbl = Table(s_rows, colWidths=[22, 82, 130, 145, 58, 32, 48, 52, 48, 68, 95], repeatRows=1)
        st_style = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2B1A13")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DCCFBF")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]
        if not data["student_summaries"]:
            st_style.append(("SPAN", (0, 1), (-1, 1)))
        else:
            for i in range(1, len(s_rows)):
                if i % 2 == 1:
                    st_style.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#F9F6F0")))
        st_tbl.setStyle(TableStyle(st_style))
        elems.extend([st_tbl, Spacer(1, 10)])

    if not is_b75:
        elems.append(Paragraph("Detailed Student Attendance Log", sec_st))
        elems.append(Spacer(1, 4))
        l_hdrs = ["Reg No", "Student Name", "Class & Section", "Subject", "Session / Period", "Date", "Time", "Status", "Marked By"]
        l_rows = [[Paragraph(f"<b><font color='#FFF8F0'>{h}</font></b>", c_ctr) for h in l_hdrs]]
        for rec in data["records"]:
            st_v = rec["status"]
            col = "#16A34A" if st_v == "PRESENT" else ("#DC2626" if st_v == "ABSENT" else ("#2563EB" if st_v == "OD" else "#D97706"))
            l_rows.append(
                [
                    Paragraph(_xml_esc(rec["roll_number"]), c_ctr),
                    Paragraph(_xml_esc(rec["student_name"]), c_left),
                    Paragraph(f"{_xml_esc(rec['class_name'])}<br/><font size='6.5' color='#6B5B52'>Sec: {_xml_esc(rec['section'])}</font>", c_left),
                    Paragraph(_xml_esc(rec["subject_name"]), c_left),
                    Paragraph(_xml_esc(rec["session_label"]), c_left),
                    Paragraph(_xml_esc(rec["attendance_date"]), c_ctr),
                    Paragraph(_xml_esc(rec["attendance_time"]), c_ctr),
                    Paragraph(f"<font color='{col}'><b>{_xml_esc(st_v)}</b></font>", c_ctr),
                    Paragraph(_xml_esc(rec["marked_by"]), c_left),
                ]
            )
        if not data["records"]:
            l_rows.append([Paragraph("No attendance log records matched the selected criteria.", c_ctr)] + [Paragraph("", c_ctr)] * 8)

        lt = Table(l_rows, colWidths=[78, 108, 128, 105, 95, 58, 56, 54, 100], repeatRows=1)
        lt_style = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2B1A13")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DCCFBF")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]
        if not data["records"]:
            lt_style.append(("SPAN", (0, 1), (-1, 1)))
        else:
            for i in range(1, len(l_rows)):
                if i % 2 == 1:
                    lt_style.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#F9F6F0")))
        lt.setStyle(TableStyle(lt_style))
        elems.append(lt)

    doc.build(elems, canvasmaker=NumberedLandscapeCanvas)
    return buf.getvalue()


def _is_session_actually_completed(
    sess: Optional[ClassSession],
    decided_records: List[AttendanceRecord],
) -> bool:
    """
    Verifies genuinely completed attendance submission from DB state.
    Never infers completion from mere existence of a ClassSession row or ACTIVE draft.
    """
    if sess is None:
        return False
    st_val = sess.status.value if hasattr(sess.status, "value") else str(sess.status)
    if st_val.strip().upper() != "COMPLETED":
        return False
    if not decided_records:
        return False
    has_proof = bool(
        getattr(sess, "first_submitted_at", None)
        or getattr(sess, "end_timestamp", None)
        or getattr(sess, "submitted_by_faculty_id", None)
        or any(getattr(r, "marked_by_user_id", None) is not None for r in decided_records)
    )
    return has_proof


def build_hod_today_absentees_status_report(
    db: Session,
    department: str,
    academic_year: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    semester: Optional[str] = None,
    section: Optional[str] = None,
    student_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    search: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Returns today's completed-session absentees AND pending faculty attendance updates
    strictly for the HOD's authorized department.
    - Verifies each class/subject/period independently for genuine completed submission.
    - Never treats unsubmitted/ACTIVE/empty sessions as Completed or students as Absent.
    - Logically distinct from Shortage (<75%) overall attendance metrics.
    """
    from app.engines.attendance_engine import resolve_attendance_marker

    _authorize_dept_class(db, department, class_id)
    target_student = _authorize_dept_student(db, department, student_id)

    now_ist = get_ist_now()
    today_str = now_ist.date().isoformat()
    today_weekday = now_ist.strftime("%A")
    dept_norm = department.strip().lower()

    dept_classes = _dept_classes_query(db, department)
    scoped_class_map: Dict[int, ClassSection] = {}
    for cs in dept_classes:
        if class_id is not None and cs.id != class_id:
            continue
        if academic_year and academic_year.strip() not in ("", "All", "All Academic Years"):
            if (cs.academic_year or "").strip() != academic_year.strip():
                continue
        if not _class_matches_year_filter(cs, year):
            continue
        if not _class_matches_section(cs, section):
            continue
        if target_student is not None and target_student.class_id != cs.id:
            continue
        scoped_class_map[cs.id] = cs

    scoped_cids = sorted(scoped_class_map.keys())
    enrolled_by_cid: Dict[int, Set[int]] = {cid: set() for cid in scoped_cids}
    filtered_student_ids: Set[int] = set()
    has_student_narrower = bool(
        (semester and semester.strip() not in ("", "All", "All Semesters"))
        or target_student is not None
        or (search and search.strip())
    )

    if scoped_cids:
        all_dept_students = (
            db.query(Student)
            .filter(
                func.lower(func.trim(Student.department)) == dept_norm,
                Student.class_id.in_(scoped_cids),
                Student.is_active == True,
                Student.is_deleted == False,
            )
            .order_by(Student.roll_number.asc())
            .all()
        )
        sem_norm = semester.strip() if semester and semester.strip() not in ("", "All", "All Semesters") else None
        s_term = search.strip().lower() if search and search.strip() else None

        sem_matching_cids: Set[int] = set()
        for st in all_dept_students:
            if st.class_id is not None:
                enrolled_by_cid.setdefault(st.class_id, set()).add(st.id)
            if sem_norm and (st.semester or "").strip() != sem_norm:
                continue
            if target_student is not None and st.id != target_student.id:
                continue
            if s_term:
                full_l = (st.full_name or "").lower()
                roll_l = (st.roll_number or "").lower()
                if s_term not in full_l and s_term not in roll_l:
                    continue
            filtered_student_ids.add(st.id)
            if st.class_id is not None:
                sem_matching_cids.add(st.class_id)

        if has_student_narrower:
            if sem_norm and target_student is None and not s_term:
                scoped_cids = [cid for cid in scoped_cids if cid in sem_matching_cids]
            elif target_student is not None and target_student.class_id is not None:
                scoped_cids = [cid for cid in scoped_cids if cid == target_student.class_id]

        # Only include classes that actually have enrolled department students
        scoped_cids = [cid for cid in scoped_cids if enrolled_by_cid.get(cid)]

    holiday_map = _resolve_holidays_for_dept(db, department, today_str, today_str)

    # Fetch today's scheduled TimetableEntry slots for scoped classes
    sched_entries: List[TimetableEntry] = []
    if scoped_cids:
        tt_q = (
            db.query(TimetableEntry)
            .options(
                joinedload(TimetableEntry.period),
                joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.subject),
                joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.faculty),
                joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.class_section),
            )
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .join(Period, TimetableEntry.period_id == Period.id)
            .filter(
                func.lower(TimetableEntry.day_of_week) == today_weekday.lower(),
                FacultyAssignment.class_id.in_(scoped_cids),
            )
        )
        if subject_id:
            tt_q = tt_q.filter(FacultyAssignment.subject_id == subject_id)
        for ent in tt_q.all():
            per = ent.period
            assign = ent.assignment
            if not per or not assign or (per.period_number is not None and per.period_number <= 0):
                continue
            p_name = (per.name or "").upper()
            s_code = (assign.subject.code or "").upper() if assign.subject else ""
            s_name = (assign.subject.name or "").upper() if assign.subject else ""
            if any(tok in p_name or tok in s_code or tok in s_name for tok in ("BREAK", "LUNCH", "RECESS")):
                continue
            if _is_holiday_slot(holiday_map, today_str, per.period_number):
                continue
            sched_entries.append(ent)

    # Fetch all non-cancelled ClassSession records for today with eager relationships
    today_sessions: List[ClassSession] = []
    if scoped_cids:
        today_sessions = (
            db.query(ClassSession)
            .options(
                joinedload(ClassSession.faculty),
                joinedload(ClassSession.submitted_by_faculty),
                joinedload(ClassSession.timetable_entry).joinedload(TimetableEntry.period),
                joinedload(ClassSession.timetable_entry)
                .joinedload(TimetableEntry.assignment)
                .joinedload(FacultyAssignment.subject),
                joinedload(ClassSession.timetable_entry)
                .joinedload(TimetableEntry.assignment)
                .joinedload(FacultyAssignment.faculty),
                joinedload(ClassSession.timetable_entry)
                .joinedload(TimetableEntry.assignment)
                .joinedload(FacultyAssignment.class_section),
                joinedload(ClassSession.attendance_records).joinedload(AttendanceRecord.student).joinedload(Student.class_section),
                joinedload(ClassSession.attendance_records)
                .joinedload(AttendanceRecord.marked_by_user)
                .joinedload(User.faculty_profile),
            )
            .filter(
                ClassSession.date == today_str,
                ClassSession.status != SessionStatus.CANCELLED,
            )
            .all()
        )

    def _decided_records_for_session(sess: Optional[ClassSession], class_id_hint: Optional[int]) -> List[AttendanceRecord]:
        if not sess:
            return []
        per_student_latest: Dict[int, AttendanceRecord] = {}
        allowed_students = enrolled_by_cid.get(class_id_hint, set()) if class_id_hint else set()
        for rec in getattr(sess, "attendance_records", []) or []:
            st = rec.student
            if not st or not st.is_active or st.is_deleted:
                continue
            if (st.department or "").strip().lower() != dept_norm:
                continue
            if class_id_hint and allowed_students and st.id not in allowed_students and st.class_id != class_id_hint:
                continue
            if rec.status not in (AttendanceStatus.PRESENT, AttendanceStatus.ABSENT, AttendanceStatus.OD):
                continue
            prev = per_student_latest.get(st.id)
            if prev is None or rec.id > prev.id:
                per_student_latest[st.id] = rec
        return list(per_student_latest.values())

    def _session_score(sess: ClassSession, decided: List[AttendanceRecord]) -> Tuple[int, int, int]:
        return (1 if _is_session_actually_completed(sess, decided) else 0, 1 if sess.status == SessionStatus.COMPLETED else 0, sess.id)

    best_by_tt: Dict[int, Tuple[ClassSession, List[AttendanceRecord]]] = {}
    best_by_slot: Dict[Tuple[int, int], Tuple[ClassSession, List[AttendanceRecord]]] = {}
    extra_completed_sessions: List[Tuple[ClassSession, List[AttendanceRecord], Optional[int]]] = []

    scoped_cid_set = set(scoped_cids)
    scheduled_tt_ids = {e.id for e in sched_entries}
    scheduled_slot_keys = {
        (e.assignment.class_id, int(e.period.period_number))
        for e in sched_entries
        if e.assignment and e.period and e.period.period_number is not None
    }

    for sess in today_sessions:
        tt = sess.timetable_entry
        assign = tt.assignment if tt else None
        per = tt.period if tt else None
        cid = assign.class_id if assign else None
        if cid is not None and cid not in scoped_cid_set:
            continue
        if cid is None:
            # Infer class strictly from department-enrolled student records if unlinked
            cids_in_rec = {
                rec.student.class_id
                for rec in (sess.attendance_records or [])
                if rec.student and (rec.student.department or "").strip().lower() == dept_norm and rec.student.class_id in scoped_cid_set
            }
            if len(cids_in_rec) != 1:
                continue
            cid = next(iter(cids_in_rec))
        if subject_id and (not assign or assign.subject_id != subject_id):
            continue
        p_num = int(per.period_number) if (per and per.period_number is not None) else None
        if p_num is not None and _is_holiday_slot(holiday_map, today_str, p_num):
            continue

        decided = _decided_records_for_session(sess, cid)
        score = _session_score(sess, decided)

        if tt is not None:
            prev = best_by_tt.get(tt.id)
            if prev is None or score > _session_score(prev[0], prev[1]):
                best_by_tt[tt.id] = (sess, decided)
        if p_num is not None:
            skey = (cid, p_num)
            prev_s = best_by_slot.get(skey)
            if prev_s is None or score > _session_score(prev_s[0], prev_s[1]):
                best_by_slot[skey] = (sess, decided)

        # Include verified completed extra sessions not already covered by scheduled today slots
        if (
            _is_session_actually_completed(sess, decided)
            and (tt is None or tt.id not in scheduled_tt_ids)
            and (p_num is None or (cid, p_num) not in scheduled_slot_keys)
        ):
            extra_completed_sessions.append((sess, decided, cid))

    # Confirmed substitutions today for responsible faculty resolution
    today_subs = (
        db.query(FacultySubstitution)
        .options(
            joinedload(FacultySubstitution.substitute_faculty),
            joinedload(FacultySubstitution.absent_faculty),
        )
        .filter(
            FacultySubstitution.date == today_str,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED,
            func.lower(func.trim(FacultySubstitution.department)) == dept_norm,
        )
        .all()
    )
    sub_by_tt = {s.timetable_entry_id: s for s in today_subs if s.timetable_entry_id}
    sub_by_cp = {(s.class_id, s.period_id): s for s in today_subs if s.class_id and s.period_id}

    absentees: List[Dict[str, Any]] = []
    seen_absent_keys: Set[Tuple[int, int]] = set()  # (student_id, session_id) prevent duplicates in same session
    completed_sessions: List[Dict[str, Any]] = []
    pending_sessions: List[Dict[str, Any]] = []
    evaluated_session_ids: Set[int] = set()

    def _evaluate_slot(
        *,
        entry: Optional[TimetableEntry],
        sess: Optional[ClassSession],
        decided: List[AttendanceRecord],
        cid: int,
    ):
        assign = entry.assignment if entry else (sess.timetable_entry.assignment if (sess and sess.timetable_entry) else None)
        per = entry.period if entry else (sess.timetable_entry.period if (sess and sess.timetable_entry) else None)
        cs = scoped_class_map.get(cid) or (assign.class_section if assign else None)
        yr_lbl, sec_lbl = extract_class_year_section(cs)
        class_name = cs.name if cs else f"Class {cid}"
        subj = assign.subject if assign else None
        subj_name = subj.name if subj else "General Session"
        subj_code = subj.code if subj else ""
        p_num = int(per.period_number) if (per and per.period_number is not None) else 0
        p_name = per.name if per else (f"Period {p_num}" if p_num > 0 else "Session")
        p_time = f"{per.start_time} - {per.end_time}" if (per and per.start_time and per.end_time) else "—"

        sub = None
        if entry:
            sub = sub_by_tt.get(entry.id) or sub_by_cp.get((cid, entry.period_id))
        if sub and sub.substitute_faculty:
            orig_name = sub.absent_faculty.full_name if sub.absent_faculty else "Faculty"
            assigned_fac = f"{sub.substitute_faculty.full_name} (Sub for {orig_name})"
        elif assign:
            assigned_fac = assign.display_faculty_name
        elif sess and sess.faculty:
            assigned_fac = sess.faculty.full_name
        else:
            assigned_fac = "Assigned Faculty"

        if sess is not None:
            evaluated_session_ids.add(sess.id)

        if _is_session_actually_completed(sess, decided):
            assert sess is not None
            # Resolve faculty who submitted/updated this session cleanly
            sample_marker, _, _ = resolve_attendance_marker(decided[0], sess, db)
            if sample_marker == "Unknown historical marker":
                marker_fac = (
                    sess.submitted_by_faculty.full_name
                    if sess.submitted_by_faculty
                    else (sess.faculty.full_name if sess.faculty else assigned_fac)
                )
            else:
                marker_fac = sample_marker
            sub_at = _safe_dt_ist_time(sess.first_submitted_at or sess.end_timestamp or decided[0].marked_at)

            p_cnt = 0
            a_cnt = 0
            o_cnt = 0
            for rec in sorted(decided, key=lambda r: (r.student.roll_number if r.student else "", r.id)):
                st = rec.student
                if not st:
                    continue
                if rec.status == AttendanceStatus.PRESENT:
                    p_cnt += 1
                elif rec.status == AttendanceStatus.ABSENT:
                    a_cnt += 1
                elif rec.status == AttendanceStatus.OD:
                    o_cnt += 1

                if has_student_narrower and st.id not in filtered_student_ids:
                    continue
                if rec.status != AttendanceStatus.ABSENT:
                    continue
                if (st.id, sess.id) in seen_absent_keys:
                    continue
                seen_absent_keys.add((st.id, sess.id))

                rec_fac, _, _ = resolve_attendance_marker(rec, sess, db)
                fac_display = rec_fac if rec_fac != "Unknown historical marker" else marker_fac
                st_yr, st_sec = extract_class_year_section(st.class_section or cs)

                absentees.append(
                    {
                        "student_id": st.id,
                        "student_name": st.full_name,
                        "roll_number": st.roll_number,
                        "class_id": st.class_id or cid,
                        "class_name": st.class_section.name if st.class_section else class_name,
                        "year": st_yr,
                        "section": st_sec,
                        "semester": st.semester or "—",
                        "subject_name": subj_name,
                        "subject_code": subj_code,
                        "period_number": p_num,
                        "period_name": p_name,
                        "period_time": p_time,
                        "attendance_date": today_str,
                        "faculty_name": fac_display,
                        "submission_status": "COMPLETED",
                        "submitted_at": sub_at,
                        "session_id": sess.id,
                    }
                )

            completed_sessions.append(
                {
                    "session_id": sess.id,
                    "class_id": cid,
                    "class_name": class_name,
                    "year": yr_lbl,
                    "section": sec_lbl,
                    "subject_name": subj_name,
                    "subject_code": subj_code,
                    "period_number": p_num,
                    "period_name": p_name,
                    "period_time": p_time,
                    "attendance_date": today_str,
                    "faculty_name": marker_fac,
                    "submitted_at": sub_at,
                    "submission_status": "COMPLETED",
                    "present_count": p_cnt,
                    "absent_count": a_cnt,
                    "od_count": o_cnt,
                    "total_marked": p_cnt + a_cnt + o_cnt,
                }
            )
        else:
            sess_state = "NOT_SUBMITTED"
            if sess is not None:
                sess_state = sess.status.value if hasattr(sess.status, "value") else str(sess.status)
            pending_sessions.append(
                {
                    "timetable_entry_id": entry.id if entry else None,
                    "class_id": cid,
                    "class_name": class_name,
                    "year": yr_lbl,
                    "section": sec_lbl,
                    "subject_name": subj_name,
                    "subject_code": subj_code,
                    "period_number": p_num,
                    "period_name": p_name,
                    "period_time": p_time,
                    "attendance_date": today_str,
                    "assigned_faculty_name": assigned_fac,
                    "submission_status": "PENDING",
                    "session_state": sess_state,
                    "message": "Faculty needs to update today's attendance.",
                }
            )

    # Deduplicate scheduled entries by (class_id, period_number) preferring matching best session
    seen_sched_slots: Set[Tuple[int, int]] = set()
    sched_sorted = sorted(
        sched_entries,
        key=lambda e: (
            int(e.period.period_number) if (e.period and e.period.period_number) else 99,
            e.assignment.class_section.name if (e.assignment and e.assignment.class_section) else "",
        ),
    )
    for ent in sched_sorted:
        cid = ent.assignment.class_id
        p_num = int(ent.period.period_number)
        if (cid, p_num) in seen_sched_slots:
            continue
        seen_sched_slots.add((cid, p_num))
        pair = best_by_tt.get(ent.id) or best_by_slot.get((cid, p_num))
        _evaluate_slot(
            entry=ent,
            sess=pair[0] if pair else None,
            decided=pair[1] if pair else [],
            cid=cid,
        )

    for sess, decided, cid in extra_completed_sessions:
        if sess.id in evaluated_session_ids or cid is None:
            continue
        _evaluate_slot(entry=sess.timetable_entry, sess=sess, decided=decided, cid=cid)

    absentees.sort(key=lambda a: (a["period_number"], a["class_name"], a["roll_number"], a["student_name"]))
    completed_sessions.sort(key=lambda s: (s["period_number"], s["class_name"]))
    pending_sessions.sort(key=lambda s: (s["period_number"], s["class_name"]))

    unique_absent_ids = {a["student_id"] for a in absentees}
    comp_cnt = len(completed_sessions)
    pend_cnt = len(pending_sessions)
    abs_cnt = len(absentees)

    if comp_cnt == 0 and pend_cnt == 0:
        status_case = "NO_CLASSES_TODAY"
        primary_message = "No classes scheduled for today."
    elif comp_cnt == 0 and pend_cnt > 0:
        status_case = "PENDING_ATTENDANCE"
        primary_message = "Faculty needs to update today's attendance."
    elif abs_cnt == 0 and pend_cnt == 0:
        status_case = "NO_ABSENTEES"
        primary_message = "No absentees recorded today."
    elif abs_cnt == 0 and pend_cnt > 0:
        status_case = "PARTIAL_PENDING_NO_ABSENTEES"
        primary_message = "No absentees recorded today in completed sessions. Pending sessions are awaiting faculty update."
    else:
        status_case = "ABSENTEES_FOUND"
        primary_message = (
            f"{len(unique_absent_ids)} absent student(s) ({abs_cnt} session record(s)) in completed attendance today."
        )

    return {
        "date": today_str,
        "weekday": today_weekday,
        "department": department,
        "status_case": status_case,
        "message": primary_message,
        "summary": {
            "total_scheduled_sessions": comp_cnt + pend_cnt,
            "completed_sessions_count": comp_cnt,
            "pending_sessions_count": pend_cnt,
            "absent_records_count": abs_cnt,
            "unique_absent_students_count": len(unique_absent_ids),
        },
        "absentees": absentees,
        "completed_sessions": completed_sessions,
        "pending_sessions": pending_sessions,
    }
