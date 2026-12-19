"""
Super Admin: Class-Wise Attendance Tracking & Faculty Accountability API.

Provides centralized oversight of attendance operations across all classes,
sections, subjects, periods, and institutions. Tracks both scheduled faculty
and actual submitting faculty (including substitutes), monitors pending and
partially marked sessions, maintains audit trails, and offers comprehensive
faculty performance activity views.
"""
import logging
from datetime import datetime, date, timedelta, timezone
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_, and_, func, distinct

from app.core.database import get_db
from app.api.deps import require_admin
from app.models.user import User, Faculty, UserRole
from app.models.student import Student
from app.models.academic import (
    ClassSection, Subject, Period, FacultyAssignment, TimetableEntry,
    assignment_authorized_faculty
)
from app.engines.attendance_engine import resolve_attendance_marker
from app.models.attendance import (
    ClassSession, AttendanceRecord, AttendanceAuditHistory,
    SessionStatus, AttendanceStatus, RecognitionSource, ReviewStatus
)
from app.models.hod import FacultySubstitution, SubstitutionStatus
from app.models.notification import NotificationLog
from app.engines.timetable_engine import get_ist_now

logger = logging.getLogger("admin.accountability")

router = APIRouter(
    prefix="/admin/accountability",
    tags=["Admin Faculty Accountability & Attendance Tracking"],
    dependencies=[Depends(require_admin)],
)


def _format_user_name(user: Optional[User]) -> Optional[str]:
    if not user:
        return None
    if getattr(user, "faculty_profile", None) and user.faculty_profile.full_name:
        return user.faculty_profile.full_name
    return user.username

def _parse_date_range(
    target_date: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None
) -> tuple[str, str, List[str]]:
    """Resolves date or date range to start_date, end_date, and list of date strings."""
    now_ist = get_ist_now()
    today_str = now_ist.strftime("%Y-%m-%d")

    if target_date:
        start_str = target_date
        end_str = target_date
    elif date_from and date_to:
        start_str = date_from
        end_str = date_to
    elif date_from:
        start_str = date_from
        end_str = date_from
    elif date_to:
        start_str = date_to
        end_str = date_to
    else:
        start_str = today_str
        end_str = today_str

    try:
        dt_start = datetime.strptime(start_str, "%Y-%m-%d").date()
        dt_end = datetime.strptime(end_str, "%Y-%m-%d").date()
    except ValueError:
        dt_start = now_ist.date()
        dt_end = now_ist.date()
        start_str = today_str
        end_str = today_str

    if dt_start > dt_end:
        dt_start, dt_end = dt_end, dt_start
        start_str, end_str = end_str, start_str

    # Cap maximum range to 31 days to preserve performance
    if (dt_end - dt_start).days > 31:
        dt_start = dt_end - timedelta(days=31)
        start_str = dt_start.strftime("%Y-%m-%d")

    curr = dt_start
    dates = []
    while curr <= dt_end:
        dates.append(curr.strftime("%Y-%m-%d"))
        curr += timedelta(days=1)

    return start_str, end_str, dates


def _get_enrolled_counts(db: Session) -> Dict[int, int]:
    """Returns mapping of class_id -> active student count."""
    rows = (
        db.query(Student.class_id, func.count(Student.id))
        .filter(Student.is_active == True, Student.class_id != None)
        .group_by(Student.class_id)
        .all()
    )
    return {class_id: count for class_id, count in rows}


def _is_better_session(candidate, current):
    """
    Selects the authoritative session when multiple sessions exist for the same slot.
    Prioritizes:
    1. Highest non-zero attendance record count
    2. COMPLETED status over ACTIVE/SCHEDULED/CANCELLED
    3. Non-cancelled over CANCELLED
    4. Latest submission or creation timestamp
    """
    if current is None:
        return True
    c_recs = len(candidate.attendance_records or [])
    cur_recs = len(current.attendance_records or [])
    if c_recs != cur_recs:
        return c_recs > cur_recs
    if candidate.status == SessionStatus.COMPLETED and current.status != SessionStatus.COMPLETED:
        return True
    if current.status == SessionStatus.COMPLETED and candidate.status != SessionStatus.COMPLETED:
        return False
    if candidate.status != SessionStatus.CANCELLED and current.status == SessionStatus.CANCELLED:
        return True
    if candidate.status == SessionStatus.CANCELLED and current.status != SessionStatus.CANCELLED:
        return False
    c_time = candidate.first_submitted_at or candidate.created_at
    cur_time = current.first_submitted_at or current.created_at
    if c_time and cur_time:
        return c_time > cur_time
    return False


# ============================================================================
# 1. ATTENDANCE OVERVIEW DASHBOARD
# ============================================================================

@router.get("/overview")
def get_accountability_overview(
    date: Optional[str] = Query(None, description="Specific date YYYY-MM-DD"),
    date_from: Optional[str] = Query(None, description="Start date YYYY-MM-DD"),
    date_to: Optional[str] = Query(None, description="End date YYYY-MM-DD"),
    department: Optional[str] = Query(None, description="Filter by department"),
    institution: Optional[str] = Query(None, description="Filter by institution"),
    db: Session = Depends(get_db),
):
    """
    Returns real database-backed summary metrics for attendance operations and faculty
    accountability across the specified date or date range.
    """
    start_str, end_str, date_list = _parse_date_range(date, date_from, date_to)
    enrolled_map = _get_enrolled_counts(db)

    # 1. Find all expected TimetableEntry records for days in date_list
    # Group dates by day of week
    day_date_map: Dict[str, List[str]] = {}
    for d_str in date_list:
        try:
            d_obj = datetime.strptime(d_str, "%Y-%m-%d")
            day_name = d_obj.strftime("%A")
            day_date_map.setdefault(day_name, []).append(d_str)
        except ValueError:
            continue

    tt_query = (
        db.query(TimetableEntry)
        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
        .join(ClassSection, FacultyAssignment.class_id == ClassSection.id)
        .join(Subject, FacultyAssignment.subject_id == Subject.id)
        .outerjoin(Faculty, FacultyAssignment.faculty_id == Faculty.id)
    )

    if department:
        tt_query = tt_query.filter(
            or_(
                ClassSection.name.ilike(f"%{department}%"),
                Faculty.department == department,
            )
        )

    all_tt_entries = tt_query.all()

    # Calculate total expected timetable slots
    total_classes_expected = 0
    expected_slots_by_date: Dict[str, List[TimetableEntry]] = {}
    for day_name, d_strs in day_date_map.items():
        matching_entries = [e for e in all_tt_entries if e.day_of_week.lower() == day_name.lower()]
        for d_str in d_strs:
            expected_slots_by_date[d_str] = matching_entries
            total_classes_expected += len(matching_entries)

    # 2. Query all actual sessions for these dates
    sess_query = (
        db.query(ClassSession)
        .filter(ClassSession.date >= start_str, ClassSession.date <= end_str)
    )
    if department:
        sess_query = sess_query.join(
            TimetableEntry, ClassSession.timetable_entry_id == TimetableEntry.id
        ).join(
            FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id
        ).join(
            ClassSection, FacultyAssignment.class_id == ClassSection.id
        ).filter(
            ClassSection.name.ilike(f"%{department}%")
        )

    sessions = sess_query.all()
    session_map: Dict[tuple[int, str], ClassSession] = {}
    for s in sessions:
        if s.timetable_entry_id:
            key = (s.timetable_entry_id, s.date)
            if _is_better_session(s, session_map.get(key)):
                session_map[key] = s

    total_sessions_recorded = len(sessions)

    # 3. Classify completion status (holiday-aware & attribution-accurate)
    from app.services.holiday_service import HolidayService
    from app.engines.timetable_engine import get_ist_now
    now_ist = get_ist_now()
    today_ist_str = now_ist.strftime("%Y-%m-%d")
    current_time_str = now_ist.strftime("%H:%M")

    # Confirmed substitutions within range for accurate pending accountability
    subs_in_range = (
        db.query(FacultySubstitution)
        .filter(
            FacultySubstitution.date >= start_str,
            FacultySubstitution.date <= end_str,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED,
        )
        .all()
    )
    sub_by_slot: Dict[tuple[str, int, int], FacultySubstitution] = {
        (s.date, s.period_id, s.class_id): s for s in subs_in_range
    }

    classes_marked = 0
    classes_pending = 0
    classes_partially_marked = 0

    faculty_who_marked: set[int] = set()
    faculty_scheduled_all: set[int] = set()
    faculty_with_pending_slots: set[int] = set()
    pending_details_by_faculty: Dict[int, Dict[str, Any]] = {}

    def _record_pending_faculty(fac_obj: Optional[Faculty], fac_id: Optional[int]) -> None:
        if not fac_id:
            return
        faculty_with_pending_slots.add(fac_id)
        if fac_id not in pending_details_by_faculty:
            pending_details_by_faculty[fac_id] = {
                "faculty_id": fac_id,
                "faculty_name": fac_obj.full_name if fac_obj else "Unknown Faculty",
                "employee_id": fac_obj.employee_id if fac_obj else "N/A",
                "department": fac_obj.department if fac_obj else "N/A",
                "pending_count": 0,
            }
        pending_details_by_faculty[fac_id]["pending_count"] += 1

    # Check each expected slot
    for d_str, entries in expected_slots_by_date.items():
        for entry in entries:
            per = entry.period
            assign = entry.assignment
            class_id = assign.class_id if assign else None
            # For today, skip future periods that have not started yet
            if d_str == today_ist_str and per and per.start_time and current_time_str < per.start_time:
                continue
            slot_dept = (assign.faculty.department if (assign and assign.faculty) else None) or department
            is_hol, _ = HolidayService.is_slot_holiday_exempt(
                db=db,
                date_str=d_str,
                department=slot_dept,
                period_number=per.period_number if per else None,
            )
            if is_hol:
                continue

            sub = sub_by_slot.get((d_str, entry.period_id, class_id or 0))
            eff_fac = sub.substitute_faculty if (sub and sub.substitute_faculty) else (assign.faculty if assign else None)
            eff_fac_id = sub.substitute_faculty_id if sub else (assign.faculty_id if assign else None)
            if eff_fac_id:
                faculty_scheduled_all.add(eff_fac_id)

            sess = session_map.get((entry.id, d_str))
            if sess:
                if sess.status == SessionStatus.CANCELLED:
                    continue
                actual_fac_id = sess.submitted_by_faculty_id or sess.faculty_id
                if actual_fac_id:
                    faculty_who_marked.add(actual_fac_id)

                exp_students = enrolled_map.get(class_id, 0) if class_id else 0
                rec_count = len(sess.attendance_records or [])

                if sess.status == SessionStatus.COMPLETED or (rec_count >= exp_students and exp_students > 0):
                    classes_marked += 1
                elif rec_count > 0:
                    classes_partially_marked += 1
                else:
                    classes_pending += 1
                    _record_pending_faculty(eff_fac, eff_fac_id)
            else:
                classes_pending += 1
                _record_pending_faculty(eff_fac, eff_fac_id)

    # Also account for ad-hoc sessions (sessions not linked to timetable or with unexpected slots)
    for sess in sessions:
        if sess.status == SessionStatus.CANCELLED:
            continue
        if not sess.timetable_entry_id or (sess.timetable_entry_id, sess.date) not in session_map:
            actual_fac_id = sess.submitted_by_faculty_id or sess.faculty_id
            if actual_fac_id:
                faculty_who_marked.add(actual_fac_id)

    # 4. Present, Absent, OD totals (strictly honoring department filter & active students)
    att_stats_q = (
        db.query(
            AttendanceRecord.status,
            func.count(AttendanceRecord.id)
        )
        .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
        .join(Student, AttendanceRecord.student_id == Student.id)
        .filter(
            ClassSession.date >= start_str,
            ClassSession.date <= end_str,
            ClassSession.status != SessionStatus.CANCELLED,
            Student.is_deleted == False,
            Student.is_active == True,
        )
    )
    if department:
        att_stats_q = att_stats_q.filter(Student.department == department)
    att_stats = att_stats_q.group_by(AttendanceRecord.status).all()

    stat_counts = {str(st.value if hasattr(st, "value") else st): count for st, count in att_stats}
    total_present = stat_counts.get("PRESENT", 0)
    total_absent = stat_counts.get("ABSENT", 0)
    total_od = stat_counts.get("OD", 0)
    total_uncertain = stat_counts.get("UNCERTAIN", 0)

    # Top faculty members with pending attendance
    pending_faculty_sorted = sorted(
        pending_details_by_faculty.values(),
        key=lambda x: x["pending_count"],
        reverse=True
    )[:10]

    return {
        "date_range": {
            "start_date": start_str,
            "end_date": end_str,
            "days_count": len(date_list),
        },
        "filters_applied": {
            "department": department or "ALL",
            "institution": institution or "Main Campus",
        },
        "summary": {
            "total_classes_expected": total_classes_expected,
            "classes_marked": classes_marked,
            "classes_pending": classes_pending,
            "classes_partially_marked": classes_partially_marked,
            "total_sessions_recorded": total_sessions_recorded,
            "total_present": total_present,
            "total_absent": total_absent,
            "total_od": total_od,
            "total_uncertain": total_uncertain,
            "faculty_marked_count": len(faculty_who_marked),
            "faculty_pending_count": len(faculty_with_pending_slots),
        },
        "top_faculty_pending": pending_faculty_sorted,
    }


# ============================================================================
# 2. CLASS-WISE ATTENDANCE REGISTER
# ============================================================================

@router.get("/register")
def get_accountability_register(
    date: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    institution: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    academic_year: Optional[str] = Query(None),
    class_id: Optional[int] = Query(None),
    subject_id: Optional[int] = Query(None),
    scheduled_faculty_id: Optional[int] = Query(None),
    marked_faculty_id: Optional[int] = Query(None),
    completion_status: Optional[str] = Query("ALL", description="ALL, COMPLETED, PARTIAL, PENDING"),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: str = Query("date"),
    sort_order: str = Query("desc"),
    db: Session = Depends(get_db),
):
    """
    Searchable, filterable attendance register with one row per session / scheduled slot.
    Distinguishes scheduled faculty vs actual faculty, highlights substitutions, and
    displays completion states (Completed, Partially Marked, Pending).
    """
    start_str, end_str, date_list = _parse_date_range(date, date_from, date_to)
    enrolled_map = _get_enrolled_counts(db)

    # 1. Fetch confirmed substitutions in date range
    substitutions = (
        db.query(FacultySubstitution)
        .filter(
            FacultySubstitution.date >= start_str,
            FacultySubstitution.date <= end_str,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED,
        )
        .all()
    )
    # Map (date, period_id, class_id) -> substitution
    sub_map: Dict[tuple[str, int, int], FacultySubstitution] = {}
    for s in substitutions:
        sub_map[(s.date, s.period_id, s.class_id)] = s

    # 2. Fetch actual ClassSessions in date range
    sess_query = (
        db.query(ClassSession)
        .options(
            joinedload(ClassSession.timetable_entry).joinedload(TimetableEntry.period),
            joinedload(ClassSession.timetable_entry).joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.class_section),
            joinedload(ClassSession.timetable_entry).joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.subject),
            joinedload(ClassSession.timetable_entry).joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.faculty),
            joinedload(ClassSession.faculty),
            joinedload(ClassSession.submitted_by_faculty),
            joinedload(ClassSession.last_modified_by),
            joinedload(ClassSession.attendance_records),
        )
        .filter(ClassSession.date >= start_str, ClassSession.date <= end_str)
    )

    actual_sessions = sess_query.all()
    session_map: Dict[tuple[int, str], ClassSession] = {}
    slot_session_map: Dict[tuple[str, int, int], ClassSession] = {}
    for s in actual_sessions:
        if s.timetable_entry_id:
            key = (s.timetable_entry_id, s.date)
            if _is_better_session(s, session_map.get(key)):
                session_map[key] = s
        tt = s.timetable_entry
        assign = tt.assignment if tt else None
        sc_id = assign.class_id if assign else None
        sp_id = tt.period_id if tt else None
        if sc_id and sp_id:
            s_key = (s.date, sp_id, sc_id)
            if _is_better_session(s, slot_session_map.get(s_key)):
                slot_session_map[s_key] = s

    # 3. Fetch scheduled TimetableEntries for days of the week in range
    day_date_map: Dict[str, List[str]] = {}
    for d_str in date_list:
        try:
            day_name = datetime.strptime(d_str, "%Y-%m-%d").strftime("%A")
            day_date_map.setdefault(day_name, []).append(d_str)
        except ValueError:
            continue

    tt_query = (
        db.query(TimetableEntry)
        .options(
            joinedload(TimetableEntry.period),
            joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.class_section),
            joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.subject),
            joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.faculty),
        )
    )
    all_tt_entries = tt_query.all()

    # Build unified record list
    rows: List[Dict[str, Any]] = []

    # A. Process scheduled timetable slots
    for day_name, d_strs in day_date_map.items():
        matching_entries = [e for e in all_tt_entries if e.day_of_week.lower() == day_name.lower()]
        for d_str in d_strs:
            for entry in matching_entries:
                assign = entry.assignment
                class_sec = assign.class_section if assign else None
                subject = assign.subject if assign else None
                sched_fac = assign.faculty if assign else None
                period = entry.period

                c_id = class_sec.id if class_sec else 0
                p_id = period.id if period else 0
                expected_students = enrolled_map.get(c_id, 0)

                # Check for confirmed substitution
                sub = sub_map.get((d_str, p_id, c_id))

                sess = session_map.get((entry.id, d_str)) or slot_session_map.get((d_str, p_id, c_id))

                if sess:
                    actual_fac = sess.submitted_by_faculty or sess.faculty
                    records = sess.attendance_records or []
                    rec_count = len(records)

                    present_count = sum(1 for r in records if r.status == AttendanceStatus.PRESENT)
                    absent_count = sum(1 for r in records if r.status == AttendanceStatus.ABSENT)
                    od_count = sum(1 for r in records if r.status == AttendanceStatus.OD)
                    other_count = rec_count - (present_count + absent_count + od_count)

                    if sess.status == SessionStatus.COMPLETED or (rec_count >= expected_students and expected_students > 0):
                        status_str = "COMPLETED"
                    elif rec_count > 0:
                        status_str = "PARTIAL"
                    else:
                        status_str = "PENDING"

                    is_sub = False
                    sub_fac_id = None
                    sub_fac_name = None
                    sub_fac_emp_id = None
                    sub_status = None
                    sub_reason = None

                    if sub and sub.substitute_faculty:
                        is_sub = True
                        sub_fac_id = sub.substitute_faculty_id
                        sub_fac_name = sub.substitute_faculty.full_name
                        sub_fac_emp_id = sub.substitute_faculty.employee_id
                        sub_status = sub.status.value if hasattr(sub.status, "value") else str(sub.status)
                        sub_reason = sub.reason or "Assigned substitute"
                    elif sched_fac and actual_fac and sched_fac.id != actual_fac.id:
                        is_sub = True
                        sub_fac_id = actual_fac.id
                        sub_fac_name = actual_fac.full_name
                        sub_fac_emp_id = actual_fac.employee_id
                        sub_status = "CONFIRMED"
                        sub_reason = "Alternate Faculty Submission"

                    last_mod_name = _format_user_name(sess.last_modified_by)

                    rows.append({
                        "id": f"sess_{sess.id}",
                        "session_id": sess.id,
                        "timetable_entry_id": entry.id,
                        "date": d_str,
                        "institution": institution or "Main Campus",
                        "department": (class_sec.grade_level if class_sec and class_sec.grade_level else (sched_fac.department if sched_fac else "General")),
                        "academic_year": class_sec.academic_year if class_sec else "2026-2027",
                        "semester": class_sec.grade_level if class_sec else "N/A",
                        "class_id": c_id,
                        "class_name": class_sec.name if class_sec else "N/A",
                        "subject_id": subject.id if subject else None,
                        "subject_code": subject.code if subject else "N/A",
                        "subject_name": subject.name if subject else "N/A",
                        "period_id": p_id,
                        "period_name": period.name if period else "N/A",
                        "period_time": f"{period.start_time} - {period.end_time}" if period else "N/A",
                        "scheduled_faculty_id": sched_fac.id if sched_fac else None,
                        "scheduled_faculty_name": sched_fac.full_name if sched_fac else "Unassigned",
                        "scheduled_faculty_employee_id": sched_fac.employee_id if sched_fac else "N/A",
                        "is_substitute": is_sub,
                        "substitution_id": sub.id if sub else None,
                        "substitute_faculty_id": sub_fac_id,
                        "substitute_faculty_name": sub_fac_name,
                        "substitute_faculty_employee_id": sub_fac_emp_id,
                        "substitution_status": sub_status,
                        "substitution_reason": sub_reason,
                        "marked_faculty_id": actual_fac.id if actual_fac else None,
                        "marked_faculty_name": actual_fac.full_name if actual_fac else "Unknown",
                        "marked_faculty_employee_id": actual_fac.employee_id if actual_fac else "N/A",
                        "first_submitted_at": sess.first_submitted_at.isoformat() if sess.first_submitted_at else (sess.start_timestamp.isoformat() if sess.start_timestamp else None),
                        "last_modified_by_name": last_mod_name,
                        "last_modified_at": sess.last_modified_at.isoformat() if sess.last_modified_at else None,
                        "present_count": present_count,
                        "absent_count": absent_count,
                        "od_count": od_count,
                        "other_count": max(0, other_count),
                        "total_expected_students": expected_students,
                        "total_recorded_students": rec_count,
                        "completion_status": status_str,
                    })
                else:
                    # Slot scheduled, but no session started -> PENDING
                    is_sub = False
                    sub_fac_id = None
                    sub_fac_name = None
                    sub_fac_emp_id = None
                    sub_status = None
                    sub_reason = None
                    if sub and sub.substitute_faculty:
                        is_sub = True
                        sub_fac_id = sub.substitute_faculty_id
                        sub_fac_name = sub.substitute_faculty.full_name
                        sub_fac_emp_id = sub.substitute_faculty.employee_id
                        sub_status = sub.status.value if hasattr(sub.status, "value") else str(sub.status)
                        sub_reason = sub.reason or "Assigned substitute"

                    rows.append({
                        "id": f"tt_{entry.id}_{d_str}",
                        "session_id": None,
                        "timetable_entry_id": entry.id,
                        "date": d_str,
                        "institution": institution or "Main Campus",
                        "department": (class_sec.grade_level if class_sec and class_sec.grade_level else (sched_fac.department if sched_fac else "General")),
                        "academic_year": class_sec.academic_year if class_sec else "2026-2027",
                        "semester": class_sec.grade_level if class_sec else "N/A",
                        "class_id": c_id,
                        "class_name": class_sec.name if class_sec else "N/A",
                        "subject_id": subject.id if subject else None,
                        "subject_code": subject.code if subject else "N/A",
                        "subject_name": subject.name if subject else "N/A",
                        "period_id": p_id,
                        "period_name": period.name if period else "N/A",
                        "period_time": f"{period.start_time} - {period.end_time}" if period else "N/A",
                        "scheduled_faculty_id": sched_fac.id if sched_fac else None,
                        "scheduled_faculty_name": sched_fac.full_name if sched_fac else "Unassigned",
                        "scheduled_faculty_employee_id": sched_fac.employee_id if sched_fac else "N/A",
                        "is_substitute": is_sub,
                        "substitution_id": sub.id if sub else None,
                        "substitute_faculty_id": sub_fac_id,
                        "substitute_faculty_name": sub_fac_name,
                        "substitute_faculty_employee_id": sub_fac_emp_id,
                        "substitution_status": sub_status,
                        "substitution_reason": sub_reason,
                        "marked_faculty_id": None,
                        "marked_faculty_name": "Not Marked (Pending)",
                        "marked_faculty_employee_id": "N/A",
                        "first_submitted_at": None,
                        "last_modified_by_name": None,
                        "last_modified_at": None,
                        "present_count": 0,
                        "absent_count": 0,
                        "od_count": 0,
                        "other_count": 0,
                        "total_expected_students": expected_students,
                        "total_recorded_students": 0,
                        "completion_status": "PENDING",
                    })

    # B. Process any sessions not captured in the scheduled day matrix (e.g. ad-hoc or off-schedule)
    captured_session_ids = {r["session_id"] for r in rows if r.get("session_id")}
    captured_slots = {(r["date"], r["class_id"], r["period_id"]) for r in rows if r.get("class_id") and r.get("period_id")}
    all_tt_entry_ids = {e.id for e in all_tt_entries}

    for sess in actual_sessions:
        if sess.id not in captured_session_ids:
            rec_count = len(sess.attendance_records or [])
            # Suppress unconducted cancelled sessions that have no records
            if sess.status == SessionStatus.CANCELLED and rec_count == 0:
                continue

            tt = sess.timetable_entry
            assign = tt.assignment if tt else None
            class_sec = assign.class_section if assign else None
            subject = assign.subject if assign else None
            period = tt.period if tt else None

            # Must be an actual academic class session with a class or subject
            if not class_sec and not subject:
                continue

            c_id = class_sec.id if class_sec else 0
            p_id = period.id if period else 0

            # Suppress duplicate off-schedule entries for an already represented slot
            slot_key = (sess.date, c_id, p_id)
            if c_id and p_id and slot_key in captured_slots:
                continue
            if c_id and p_id:
                captured_slots.add(slot_key)
            tt = sess.timetable_entry
            assign = tt.assignment if tt else None
            class_sec = assign.class_section if assign else None
            subject = assign.subject if assign else None
            sched_fac = assign.faculty if assign else None
            period = tt.period if tt else None

            actual_fac = sess.submitted_by_faculty or sess.faculty
            records = sess.attendance_records or []
            rec_count = len(records)
            present_count = sum(1 for r in records if r.status == AttendanceStatus.PRESENT)
            absent_count = sum(1 for r in records if r.status == AttendanceStatus.ABSENT)
            od_count = sum(1 for r in records if r.status == AttendanceStatus.OD)

            c_id = class_sec.id if class_sec else 0
            expected_students = enrolled_map.get(c_id, rec_count) if c_id else rec_count

            if sess.status == SessionStatus.COMPLETED or (rec_count >= expected_students and expected_students > 0):
                status_str = "COMPLETED"
            elif rec_count > 0:
                status_str = "PARTIAL"
            else:
                status_str = "PENDING"

            is_sub = False
            sub_reason = None
            if sched_fac and actual_fac and sched_fac.id != actual_fac.id:
                is_sub = True
                sub_reason = "Alternate / Off-Schedule Faculty Session"

            last_mod_name = _format_user_name(sess.last_modified_by)

            rows.append({
                "id": f"sess_{sess.id}",
                "session_id": sess.id,
                "timetable_entry_id": sess.timetable_entry_id,
                "date": sess.date,
                "institution": institution or "Main Campus",
                "department": class_sec.grade_level if class_sec and class_sec.grade_level else (actual_fac.department if actual_fac else "General"),
                "academic_year": class_sec.academic_year if class_sec else "2026-2027",
                "semester": class_sec.grade_level if class_sec else "N/A",
                "class_id": c_id,
                "class_name": class_sec.name if class_sec else "Special Session",
                "subject_id": subject.id if subject else None,
                "subject_code": subject.code if subject else "N/A",
                "subject_name": subject.name if subject else "N/A",
                "period_id": period.id if period else 0,
                "period_name": period.name if period else "Special Session",
                "period_time": f"{period.start_time} - {period.end_time}" if period else "N/A",
                "scheduled_faculty_id": sched_fac.id if sched_fac else None,
                "scheduled_faculty_name": sched_fac.full_name if sched_fac else (actual_fac.full_name if actual_fac else "Unknown"),
                "scheduled_faculty_employee_id": sched_fac.employee_id if sched_fac else "N/A",
                "is_substitute": is_sub,
                "substitute_faculty_name": actual_fac.full_name if is_sub and actual_fac else None,
                "substitution_reason": sub_reason,
                "marked_faculty_id": actual_fac.id if actual_fac else None,
                "marked_faculty_name": actual_fac.full_name if actual_fac else "Unknown",
                "marked_faculty_employee_id": actual_fac.employee_id if actual_fac else "N/A",
                "first_submitted_at": sess.first_submitted_at.isoformat() if sess.first_submitted_at else (sess.start_timestamp.isoformat() if sess.start_timestamp else None),
                "last_modified_by_name": last_mod_name,
                "last_modified_at": sess.last_modified_at.isoformat() if sess.last_modified_at else None,
                "present_count": present_count,
                "absent_count": absent_count,
                "od_count": od_count,
                "other_count": 0,
                "total_expected_students": expected_students,
                "total_recorded_students": rec_count,
                "completion_status": status_str,
            })

    # Apply Filters
    filtered_rows = rows

    if department:
        dept_lower = department.lower()
        filtered_rows = [
            r for r in filtered_rows
            if dept_lower in (r.get("department") or "").lower() or dept_lower in (r.get("class_name") or "").lower()
        ]

    if class_id:
        filtered_rows = [r for r in filtered_rows if r.get("class_id") == class_id]

    if subject_id:
        filtered_rows = [r for r in filtered_rows if r.get("subject_id") == subject_id]

    if scheduled_faculty_id:
        filtered_rows = [r for r in filtered_rows if r.get("scheduled_faculty_id") == scheduled_faculty_id]

    if marked_faculty_id:
        filtered_rows = [r for r in filtered_rows if r.get("marked_faculty_id") == marked_faculty_id]

    if completion_status and completion_status.upper() != "ALL":
        c_upper = completion_status.upper()
        filtered_rows = [r for r in filtered_rows if r.get("completion_status") == c_upper]

    if search:
        s_lower = search.lower().strip()
        filtered_rows = [
            r for r in filtered_rows
            if s_lower in (r.get("class_name") or "").lower()
            or s_lower in (r.get("subject_code") or "").lower()
            or s_lower in (r.get("subject_name") or "").lower()
            or s_lower in (r.get("scheduled_faculty_name") or "").lower()
            or s_lower in (r.get("marked_faculty_name") or "").lower()
            or s_lower in (r.get("scheduled_faculty_employee_id") or "").lower()
            or s_lower in (r.get("marked_faculty_employee_id") or "").lower()
            or s_lower in (r.get("period_name") or "").lower()
        ]

    # Sorting
    reverse = (sort_order.lower() == "desc")
    if sort_by == "date":
        filtered_rows.sort(key=lambda r: (r.get("date", ""), r.get("period_name", "")), reverse=reverse)
    elif sort_by == "class":
        filtered_rows.sort(key=lambda r: r.get("class_name", ""), reverse=reverse)
    elif sort_by == "subject":
        filtered_rows.sort(key=lambda r: r.get("subject_code", ""), reverse=reverse)
    elif sort_by == "status":
        filtered_rows.sort(key=lambda r: r.get("completion_status", ""), reverse=reverse)
    elif sort_by == "submitted_at":
        filtered_rows.sort(key=lambda r: r.get("first_submitted_at") or "", reverse=reverse)

    total_records = len(filtered_rows)
    start_idx = (page - 1) * page_size
    end_idx = start_idx + page_size
    paginated_items = filtered_rows[start_idx:end_idx]

    return {
        "page": page,
        "page_size": page_size,
        "total_records": total_records,
        "total_pages": max(1, (total_records + page_size - 1) // page_size),
        "items": paginated_items,
    }


# ============================================================================
# 3. DETAILED ATTENDANCE VIEW & AUDIT HISTORY
# ============================================================================

@router.get("/sessions/{slot_id}/detail")
def get_accountability_session_detail(
    slot_id: str,
    db: Session = Depends(get_db),
):
    """
    Detailed attendance view for an individual class session or pending scheduled slot.
    Returns:
    - Metadata (scheduled faculty, actual submitting faculty, timestamps, substitute info)
    - Full student-wise attendance roster with Present, Absent, OD, Unmarked counts
    - Missing student entries
    - Audit history from AttendanceAuditHistory (who changed what, old/new values, timestamps, reason)
    - Relevant notification delivery history
    """
    session_id: Optional[int] = None
    tt_entry_id: Optional[int] = None
    slot_date: Optional[str] = None

    if slot_id.startswith("sess_"):
        try:
            session_id = int(slot_id.replace("sess_", ""))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid session ID format")
    elif slot_id.startswith("tt_"):
        parts = slot_id.split("_")
        if len(parts) >= 3:
            try:
                tt_entry_id = int(parts[1])
                slot_date = parts[2]
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid timetable slot format")
    elif slot_id.isdigit():
        session_id = int(slot_id)
    elif "_" in slot_id:
        parts = slot_id.split("_")
        if len(parts) == 2 and parts[0].isdigit():
            try:
                tt_entry_id = int(parts[0])
                slot_date = parts[1]
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid timetable slot format")
        else:
            raise HTTPException(status_code=400, detail="Unrecognized slot identifier")
    else:
        raise HTTPException(status_code=400, detail="Unrecognized slot identifier")

    sess: Optional[ClassSession] = None
    tt_entry: Optional[TimetableEntry] = None

    if session_id:
        sess = (
            db.query(ClassSession)
            .options(
                joinedload(ClassSession.timetable_entry).joinedload(TimetableEntry.period),
                joinedload(ClassSession.timetable_entry).joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.class_section),
                joinedload(ClassSession.timetable_entry).joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.subject),
                joinedload(ClassSession.timetable_entry).joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.faculty),
                joinedload(ClassSession.faculty),
                joinedload(ClassSession.submitted_by_faculty),
                joinedload(ClassSession.last_modified_by),
                joinedload(ClassSession.attendance_records).joinedload(AttendanceRecord.student),
                joinedload(ClassSession.attendance_records).joinedload(AttendanceRecord.marked_by_user).joinedload(User.faculty_profile),
                joinedload(ClassSession.attendance_records).joinedload(AttendanceRecord.last_modified_by),
            )
            .filter(ClassSession.id == session_id)
            .first()
        )
        if not sess:
            raise HTTPException(status_code=404, detail=f"Class session #{session_id} not found")
        tt_entry = sess.timetable_entry
        slot_date = sess.date
    elif tt_entry_id:
        tt_entry = (
            db.query(TimetableEntry)
            .options(
                joinedload(TimetableEntry.period),
                joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.class_section),
                joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.subject),
                joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.faculty),
            )
            .filter(TimetableEntry.id == tt_entry_id)
            .first()
        )
        if not tt_entry:
            raise HTTPException(status_code=404, detail=f"Timetable slot #{tt_entry_id} not found")

    assign = tt_entry.assignment if tt_entry else None
    class_sec = assign.class_section if assign else None
    subject = assign.subject if assign else None
    sched_fac = assign.faculty if assign else None
    period = tt_entry.period if tt_entry else None

    # Load enrolled active students for this class section
    enrolled_students = []
    if class_sec:
        enrolled_students = (
            db.query(Student)
            .filter(Student.class_id == class_sec.id, Student.is_active == True)
            .order_by(Student.roll_number.asc())
            .all()
        )

    # Check for substitution
    is_substitute = False
    sub_faculty_name = None
    sub_reason = None
    if tt_entry and slot_date:
        sub = (
            db.query(FacultySubstitution)
            .filter(
                FacultySubstitution.date == slot_date,
                FacultySubstitution.period_id == tt_entry.period_id,
                FacultySubstitution.class_id == (class_sec.id if class_sec else 0),
                FacultySubstitution.status == SubstitutionStatus.CONFIRMED,
            )
            .first()
        )
        if sub:
            is_substitute = True
            sub_faculty_name = sub.substitute_faculty.full_name if sub.substitute_faculty else "Assigned Substitute"
            sub_reason = sub.reason

    # Parse attendance records
    rec_by_student_id: Dict[int, AttendanceRecord] = {}
    if sess and sess.attendance_records:
        rec_by_student_id = {r.student_id: r for r in sess.attendance_records}

    actual_fac = sess.submitted_by_faculty or sess.faculty if sess else None
    if sess and sched_fac and actual_fac and sched_fac.id != actual_fac.id:
        is_substitute = True
        if not sub_reason:
            sub_reason = "Alternate Faculty Conducted Session"
        if not sub_faculty_name:
            sub_faculty_name = actual_fac.full_name

    roster = []
    missing_students = []
    present_cnt = 0
    absent_cnt = 0
    od_cnt = 0
    unmarked_cnt = 0

    for st in enrolled_students:
        rec = rec_by_student_id.get(st.id)
        if rec:
            st_val = rec.status.value if hasattr(rec.status, "value") else str(rec.status)
            if st_val == "PRESENT":
                present_cnt += 1
            elif st_val == "ABSENT":
                absent_cnt += 1
            elif st_val == "OD":
                od_cnt += 1
            else:
                unmarked_cnt += 1

            marker_name, _, _ = resolve_attendance_marker(rec, sess)
            marked_by_str = marker_name
            last_mod_str = rec.last_modified_by.username if rec.last_modified_by else None

            roster.append({
                "student_id": st.id,
                "roll_number": st.roll_number,
                "full_name": st.full_name,
                "email": st.email,
                "status": st_val,
                "confidence": rec.confidence,
                "recognized_via": rec.recognized_via.value if hasattr(rec.recognized_via, "value") else str(rec.recognized_via),
                "od_reason": rec.od_reason,
                "marked_at": rec.marked_at.isoformat() if rec.marked_at else None,
                "marked_by": marked_by_str,
                "last_modified_by": last_mod_str,
                "updated_at": rec.updated_at.isoformat() if rec.updated_at else None,
            })
        else:
            unmarked_cnt += 1
            missing_students.append({
                "student_id": st.id,
                "roll_number": st.roll_number,
                "full_name": st.full_name,
                "email": st.email,
                "reason": "No attendance record submitted for this student",
            })
            roster.append({
                "student_id": st.id,
                "roll_number": st.roll_number,
                "full_name": st.full_name,
                "email": st.email,
                "status": "UNMARKED",
                "confidence": None,
                "recognized_via": None,
                "od_reason": None,
                "marked_at": None,
                "marked_by": None,
                "last_modified_by": None,
                "updated_at": None,
            })

    # Fetch audit history
    audit_history_items = []
    if sess:
        history_rows = (
            db.query(AttendanceAuditHistory)
            .options(
                joinedload(AttendanceAuditHistory.student),
                joinedload(AttendanceAuditHistory.changed_by_user),
            )
            .filter(AttendanceAuditHistory.session_id == sess.id)
            .order_by(AttendanceAuditHistory.timestamp.desc())
            .all()
        )
        for h in history_rows:
            st_name = h.student.full_name if h.student else "Student"
            st_roll = h.student.roll_number if h.student else f"#{h.student_id}"
            user_desc = h.changed_by_user.username if h.changed_by_user else (h.changed_by_role or "System")
            audit_history_items.append({
                "id": h.id,
                "action": h.action,
                "student_roll": st_roll,
                "student_name": st_name,
                "old_status": h.old_status or "None",
                "new_status": h.new_status,
                "changed_by": user_desc,
                "changed_by_role": h.changed_by_role or "UNKNOWN",
                "reason": h.reason or "No comment provided",
                "timestamp": h.timestamp.isoformat() if h.timestamp else None,
            })

    # Fetch relevant notification history
    notification_logs = []
    if sess and slot_date:
        enrolled_user_ids = [st.user_id for st in enrolled_students if st.user_id]
        if enrolled_user_ids:
            logs = (
                db.query(NotificationLog)
                .filter(
                    NotificationLog.reference_date == slot_date,
                    NotificationLog.user_id.in_(enrolled_user_ids),
                )
                .order_by(NotificationLog.created_at.desc())
                .limit(50)
                .all()
            )
            for l in logs:
                notification_logs.append({
                    "id": l.id,
                    "user_id": l.user_id,
                    "title": l.title,
                    "body": l.body,
                    "channel": l.channel_id,
                    "status": l.status,
                    "created_at": l.created_at.isoformat() if l.created_at else None,
                })

    completion_status = "PENDING"
    if sess:
        total_rec = len(sess.attendance_records or [])
        total_exp = len(enrolled_students)
        if sess.status == SessionStatus.COMPLETED or (total_rec >= total_exp and total_exp > 0):
            completion_status = "COMPLETED"
        elif total_rec > 0:
            completion_status = "PARTIAL"

    return {
        "session_id": sess.id if sess else None,
        "timetable_entry_id": tt_entry.id if tt_entry else None,
        "date": slot_date,
        "period": {
            "id": period.id if period else None,
            "name": period.name if period else "N/A",
            "time": f"{period.start_time} - {period.end_time}" if period else "N/A",
        },
        "class_section": {
            "id": class_sec.id if class_sec else None,
            "name": class_sec.name if class_sec else "N/A",
            "academic_year": class_sec.academic_year if class_sec else "2026-2027",
            "grade_level": class_sec.grade_level if class_sec else "N/A",
        },
        "subject": {
            "id": subject.id if subject else None,
            "code": subject.code if subject else "N/A",
            "name": subject.name if subject else "N/A",
        },
        "scheduled_faculty": {
            "id": sched_fac.id if sched_fac else None,
            "name": sched_fac.full_name if sched_fac else "Unassigned",
            "employee_id": sched_fac.employee_id if sched_fac else "N/A",
            "department": sched_fac.department if sched_fac else "N/A",
        },
        "marked_faculty": {
            "id": actual_fac.id if actual_fac else None,
            "name": actual_fac.full_name if actual_fac else "Not Marked / Pending",
            "employee_id": actual_fac.employee_id if actual_fac else "N/A",
            "department": actual_fac.department if actual_fac else "N/A",
        },
        "substitution": {
            "is_substitute": is_substitute,
            "substitution_id": sub.id if (tt_entry and slot_date and 'sub' in locals() and sub) else None,
            "substitute_faculty_id": sub.substitute_faculty_id if (tt_entry and slot_date and 'sub' in locals() and sub) else (actual_fac.id if is_substitute and actual_fac else None),
            "substitute_faculty_name": sub_faculty_name,
            "substitute_faculty_employee_id": sub.substitute_faculty.employee_id if (tt_entry and slot_date and 'sub' in locals() and sub and sub.substitute_faculty) else (actual_fac.employee_id if is_substitute and actual_fac else "N/A"),
            "status": sub.status.value if (tt_entry and slot_date and 'sub' in locals() and sub and hasattr(sub.status, "value")) else ("CONFIRMED" if is_substitute else None),
            "reason": sub_reason,
        },
        "timestamps": {
            "first_submitted_at": sess.first_submitted_at.isoformat() if sess and sess.first_submitted_at else (sess.start_timestamp.isoformat() if sess and sess.start_timestamp else None),
            "last_modified_by": _format_user_name(sess.last_modified_by) if sess else None,
            "last_modified_at": sess.last_modified_at.isoformat() if sess and sess.last_modified_at else None,
        },
        "summary": {
            "total_expected": len(enrolled_students),
            "total_recorded": len(rec_by_student_id),
            "present_count": present_cnt,
            "absent_count": absent_cnt,
            "od_count": od_cnt,
            "unmarked_count": unmarked_cnt,
            "completion_status": completion_status,
        },
        "roster": roster,
        "missing_students": missing_students,
        "audit_history": audit_history_items,
        "notification_history": notification_logs,
    }


# ============================================================================
# 4. FACULTY-WISE ATTENDANCE ACTIVITY VIEW
# ============================================================================

@router.get("/faculty/{faculty_id}/activity")
def get_faculty_attendance_activity(
    faculty_id: int,
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """
    Returns complete attendance activity for an individual faculty member:
    - Classes and periods where they were scheduled vs where they marked attendance
    - Submission times, subjects, sections covered
    - Completed sessions vs pending sessions
    - Edits and modifications made
    """
    faculty = db.query(Faculty).filter(Faculty.id == faculty_id).first()
    if not faculty:
        raise HTTPException(status_code=404, detail=f"Faculty #{faculty_id} not found")

    start_str, end_str, date_list = _parse_date_range(None, date_from, date_to)

    # 1. Sessions marked by this faculty
    marked_sessions = (
        db.query(ClassSession)
        .options(
            joinedload(ClassSession.timetable_entry).joinedload(TimetableEntry.period),
            joinedload(ClassSession.timetable_entry).joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.class_section),
            joinedload(ClassSession.timetable_entry).joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.subject),
            joinedload(ClassSession.attendance_records),
        )
        .filter(
            ClassSession.date >= start_str,
            ClassSession.date <= end_str,
            or_(
                ClassSession.submitted_by_faculty_id == faculty_id,
                and_(ClassSession.submitted_by_faculty_id == None, ClassSession.faculty_id == faculty_id),
            )
        )
        .order_by(ClassSession.date.desc())
        .all()
    )

    # 2. Scheduled timetable slots for this faculty across the date range
    day_date_map: Dict[str, List[str]] = {}
    for d_str in date_list:
        try:
            day_name = datetime.strptime(d_str, "%Y-%m-%d").strftime("%A")
            day_date_map.setdefault(day_name, []).append(d_str)
        except ValueError:
            continue

    sched_tt = (
        db.query(TimetableEntry)
        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
        .options(
            joinedload(TimetableEntry.period),
            joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.class_section),
            joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.subject),
        )
        .filter(FacultyAssignment.faculty_id == faculty_id)
        .all()
    )

    marked_tt_slot_dates: set[tuple[int, str]] = {
        (s.timetable_entry_id, s.date) for s in marked_sessions if s.timetable_entry_id
    }

    pending_slots = []
    for day_name, d_strs in day_date_map.items():
        matching = [e for e in sched_tt if e.day_of_week.lower() == day_name.lower()]
        for d_str in d_strs:
            for entry in matching:
                if (entry.id, d_str) not in marked_tt_slot_dates:
                    assign = entry.assignment
                    class_sec = assign.class_section if assign else None
                    subject = assign.subject if assign else None
                    period = entry.period

                    pending_slots.append({
                        "id": f"tt_{entry.id}_{d_str}",
                        "session_id": None,
                        "timetable_entry_id": entry.id,
                        "date": d_str,
                        "period_name": period.name if period else "N/A",
                        "period_time": f"{period.start_time} - {period.end_time}" if period else "N/A",
                        "class_name": class_sec.name if class_sec else "N/A",
                        "subject_code": subject.code if subject else "N/A",
                        "subject_name": subject.name if subject else "N/A",
                        "status": "PENDING",
                    })

    # 3. Format completed sessions list
    activity_sessions = []
    for s in marked_sessions:
        tt = s.timetable_entry
        assign = tt.assignment if tt else None
        class_sec = assign.class_section if assign else None
        subject = assign.subject if assign else None
        period = tt.period if tt else None

        records = s.attendance_records or []
        present_cnt = sum(1 for r in records if r.status == AttendanceStatus.PRESENT)
        absent_cnt = sum(1 for r in records if r.status == AttendanceStatus.ABSENT)
        od_cnt = sum(1 for r in records if r.status == AttendanceStatus.OD)

        is_sub = False
        if assign and assign.faculty_id != faculty_id:
            is_sub = True

        activity_sessions.append({
            "id": f"sess_{s.id}",
            "session_id": s.id,
            "timetable_entry_id": s.timetable_entry_id,
            "date": s.date,
            "period_name": period.name if period else "N/A",
            "period_time": f"{period.start_time} - {period.end_time}" if period else "N/A",
            "class_name": class_sec.name if class_sec else "Ad-Hoc",
            "subject_code": subject.code if subject else "ADHOC",
            "subject_name": subject.name if subject else "Ad-Hoc Session",
            "first_submitted_at": s.first_submitted_at.isoformat() if s.first_submitted_at else (s.start_timestamp.isoformat() if s.start_timestamp else None),
            "present_count": present_cnt,
            "absent_count": absent_cnt,
            "od_count": od_cnt,
            "total_records": len(records),
            "is_substitute": is_sub,
            "status": "COMPLETED" if s.status == SessionStatus.COMPLETED else "ACTIVE",
        })

    # Modifications log by this faculty
    modifications_count = (
        db.query(func.count(AttendanceAuditHistory.id))
        .filter(
            AttendanceAuditHistory.changed_by_user_id == faculty.user_id,
            AttendanceAuditHistory.action == "STATUS_CHANGE",
        )
        .scalar() or 0
    )

    return {
        "faculty": {
            "id": faculty.id,
            "name": faculty.full_name,
            "employee_id": faculty.employee_id,
            "department": faculty.department or "N/A",
            "email": faculty.user.email if faculty.user else None,
            "phone": faculty.phone,
        },
        "date_range": {
            "start_date": start_str,
            "end_date": end_str,
        },
        "metrics": {
            "sessions_completed": len(activity_sessions),
            "sessions_pending": len(pending_slots),
            "modifications_count": modifications_count,
            "total_assigned_classes": len(sched_tt),
        },
        "marked_sessions": activity_sessions,
        "pending_sessions": pending_slots,
    }


# ============================================================================
# 5. FILTER OPTIONS DROPDOWNS
# ============================================================================

@router.get("/filter-options")
def get_accountability_filter_options(db: Session = Depends(get_db)):
    """Returns available options for frontend filter dropdowns."""
    classes = db.query(ClassSection).order_by(ClassSection.name.asc()).all()
    subjects = db.query(Subject).order_by(Subject.code.asc()).all()
    faculties = db.query(Faculty).order_by(Faculty.full_name.asc()).all()

    # Extract distinct departments
    depts = set()
    for f in faculties:
        if f.department:
            depts.add(f.department.strip())
    for c in classes:
        if c.grade_level:
            depts.add(c.grade_level.strip())

    # Extract distinct academic years
    acad_years = set()
    for c in classes:
        if c.academic_year:
            acad_years.add(c.academic_year.strip())

    return {
        "institutions": ["Main Campus"],
        "departments": sorted(list(depts)),
        "academic_years": sorted(list(acad_years), reverse=True),
        "classes": [{"id": c.id, "name": c.name, "academic_year": c.academic_year} for c in classes],
        "subjects": [{"id": s.id, "code": s.code, "name": s.name} for s in subjects],
        "faculty": [
            {"id": f.id, "name": f.full_name, "employee_id": f.employee_id, "department": f.department}
            for f in faculties
        ],
    }
