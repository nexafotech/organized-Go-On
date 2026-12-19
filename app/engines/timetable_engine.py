from datetime import datetime, time, timezone, timedelta
from typing import Optional, Dict, Any, List
from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from app.models.academic import Period, TimetableEntry, FacultyAssignment, Subject, ClassSection
from app.models.user import Faculty

# IST = UTC+05:30
_IST_OFFSET = timezone(timedelta(hours=5, minutes=30))

# Canonical day-name ordering (matches strftime %A / DB values)
_DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
_DAY_UPPER_MAP = {d.upper(): d for d in _DAY_ORDER}


def get_ist_now() -> datetime:
    """
    Return current datetime in IST (Asia/Kolkata, UTC+05:30).
    Tries zoneinfo first; falls back to a fixed UTC+05:30 offset so the
    engine is never silently governed by server-local timezone.
    """
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("Asia/Kolkata"))
    except Exception:
        # Fallback: fixed UTC+05:30 offset (always correct for IST)
        return datetime.now(timezone.utc).astimezone(_IST_OFFSET)


def normalize_day_name(day: str) -> str:
    """
    Canonicalize any day string to Title Case matching DB values
    (e.g. 'MONDAY' -> 'Monday', 'monday' -> 'Monday', 'Monday' -> 'Monday').
    Returns the original string if not recognized.
    """
    return _DAY_UPPER_MAP.get(day.strip().upper(), day.strip().capitalize())


def get_current_day_name(dt: Optional[datetime] = None) -> str:
    """Return the Title-Case weekday name for *dt* in IST."""
    if dt is None:
        dt = get_ist_now()
    return dt.strftime("%A")


def get_current_time_str(dt: Optional[datetime] = None) -> str:
    """Return HH:MM string for *dt* in IST."""
    if dt is None:
        dt = get_ist_now()
    return dt.strftime("%H:%M")


def format_time_12h(time_str: str) -> str:
    """Converts 24h 'HH:MM' string to 12h 'h:mm AM/PM' in IST."""
    if not time_str or ":" not in time_str:
        return time_str or ""
    try:
        parts = time_str.split(":")
        h = int(parts[0])
        m = int(parts[1])
        ampm = "PM" if h >= 12 else "AM"
        display_h = 12 if h % 12 == 0 else h % 12
        return f"{display_h}:{m:02d} {ampm}"
    except Exception:
        return time_str



# ── Authoritative Institutional Schedule Constants ────────────────────────────
INSTITUTIONAL_SCHEDULE = {
    1: {"name": "Period 1", "start": "09:10", "end": "10:00", "half": "MORNING"},
    2: {"name": "Period 2", "start": "10:00", "end": "10:50", "half": "MORNING"},
    3: {"name": "Period 3", "start": "11:10", "end": "12:00", "half": "MORNING"},
    4: {"name": "Period 4", "start": "12:00", "end": "12:50", "half": "MORNING"},
    5: {"name": "Period 5", "start": "13:40", "end": "14:30", "half": "AFTERNOON"},
    6: {"name": "Period 6", "start": "14:30", "end": "15:20", "half": "AFTERNOON"},
    7: {"name": "Period 7", "start": "15:20", "end": "16:10", "half": "AFTERNOON"},
}

SHORT_BREAK_START = "10:50"
SHORT_BREAK_END = "11:10"
LUNCH_BREAK_START = "12:50"
LUNCH_BREAK_END = "13:40"
COLLEGE_DAY_END = "16:10"


def is_lunch_break(time_str: str) -> bool:
    """Check if given HH:MM time falls strictly within the lunch break window (12:50 - 13:40)."""
    return LUNCH_BREAK_START <= time_str < LUNCH_BREAK_END


def is_short_break(time_str: str) -> bool:
    """Check if given HH:MM time falls strictly within the short break window (10:50 - 11:10)."""
    return SHORT_BREAK_START <= time_str < SHORT_BREAK_END


def is_after_college_day(time_str: str) -> bool:
    """Check if given HH:MM time is at or after 16:10 (college day ended)."""
    return time_str >= COLLEGE_DAY_END


def get_faculty_schedule(db: Session, faculty_id: int) -> List[Dict[str, Any]]:
    """Retrieve full timetable schedule for a specific faculty member (assigned or authorized)."""
    from app.models.academic import assignment_authorized_faculty
    from sqlalchemy import or_

    auth_assignment_ids = db.query(assignment_authorized_faculty.c.assignment_id).filter(
        assignment_authorized_faculty.c.faculty_id == faculty_id
    )
    entries = (
        db.query(TimetableEntry)
        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
        .join(Period, TimetableEntry.period_id == Period.id)
        .filter(
            or_(
                FacultyAssignment.faculty_id == faculty_id,
                FacultyAssignment.id.in_(auth_assignment_ids)
            )
        )
        .order_by(Period.period_number.asc())
        .all()
    )

    result = []
    seen_entry_ids = set()
    for entry in entries:
        if not entry or entry.id in seen_entry_ids:
            continue

        period = entry.period
        if not period or (period.period_number is not None and period.period_number <= 0):
            continue

        p_name = period.name.upper() if period.name else ""
        sub_code = entry.assignment.subject.code if (entry.assignment and entry.assignment.subject) else ""
        sub_name = entry.assignment.subject.name if (entry.assignment and entry.assignment.subject) else ""

        # Exclude non-teaching breaks and lunch intervals
        if any(term in p_name or term in sub_code.upper() or term in sub_name.upper() for term in ["BREAK", "LUNCH", "RECESS"]):
            continue

        seen_entry_ids.add(entry.id)

        is_lab = False
        if sub_code and "LAB" in sub_code.upper():
            is_lab = True
        elif sub_name and "LAB" in sub_name.upper():
            is_lab = True

        result.append({
            "id": entry.id,
            "day_of_week": entry.day_of_week,
            "period_id": period.id,
            "period_number": period.period_number,
            "period_name": period.name,
            "start_time": period.start_time,
            "end_time": period.end_time,
            "assignment_id": entry.assignment.id,
            "class_id": entry.assignment.class_id,
            "subject_id": entry.assignment.subject_id,
            "subject_code": sub_code,
            "subject_name": sub_name,
            "class_name": entry.assignment.class_section.name,
            "faculty_name": entry.assignment.display_faculty_name,
            "room_no": entry.room,
            "type": "Lab" if is_lab else "Theory",
        })
    # Check active/confirmed substitutions for this faculty strictly within the current IST week
    from app.models.hod import FacultySubstitution, SubstitutionStatus
    now_ist = get_ist_now()
    today_date = now_ist.date()
    week_start_str = (today_date - timedelta(days=today_date.weekday())).strftime("%Y-%m-%d")
    week_end_str = (today_date + timedelta(days=(6 - today_date.weekday()))).strftime("%Y-%m-%d")
    today_str = now_ist.strftime("%Y-%m-%d")
    today_day_name = now_ist.strftime("%A")

    # A. Absent substitutions in the active week
    absent_subs = (
        db.query(FacultySubstitution)
        .filter(
            FacultySubstitution.absent_faculty_id == faculty_id,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED,
            FacultySubstitution.date >= week_start_str,
            FacultySubstitution.date <= week_end_str,
        )
        .all()
    )
    for s in absent_subs:
        try:
            sub_day_name = datetime.strptime(s.date, "%Y-%m-%d").strftime("%A")
        except Exception:
            sub_day_name = today_day_name
        for it in result:
            if normalize_day_name(it.get("day_of_week") or "") != normalize_day_name(sub_day_name):
                continue
            if (s.timetable_entry_id and it.get("id") == s.timetable_entry_id) or (it.get("period_id") == s.period_id):
                it["is_substituted_out"] = True
                sub_name = s.substitute_faculty.full_name if s.substitute_faculty else "Substitute"
                it["substitute_faculty_name"] = sub_name
                it["faculty_name"] = f"{sub_name} (Substitute)"

    # B. Substitute duties in the active week
    duty_subs = (
        db.query(FacultySubstitution)
        .filter(
            FacultySubstitution.substitute_faculty_id == faculty_id,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED,
            FacultySubstitution.date >= week_start_str,
            FacultySubstitution.date <= week_end_str,
        )
        .all()
    )
    for s in duty_subs:
        te = None
        if s.timetable_entry_id:
            te = db.query(TimetableEntry).filter(TimetableEntry.id == s.timetable_entry_id).first()
        if not te:
            d_obj = datetime.strptime(s.date, "%Y-%m-%d").date()
            w_name = d_obj.strftime("%A")
            te = (
                db.query(TimetableEntry)
                .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
                .filter(
                    func.lower(TimetableEntry.day_of_week) == w_name.lower(),
                    TimetableEntry.period_id == s.period_id,
                    FacultyAssignment.class_id == s.class_id
                )
                .first()
            )
        if te and not any(it.get("id") == te.id for it in result):
            p = te.period
            orig_name = s.absent_faculty.full_name if s.absent_faculty else "Scheduled Faculty"
            sub_name = s.substitute_faculty.full_name if s.substitute_faculty else "Substitute"
            result.append({
                "id": te.id,
                "day_of_week": te.day_of_week,
                "period_id": p.id,
                "period_number": p.period_number,
                "period_name": p.name,
                "start_time": p.start_time,
                "end_time": p.end_time,
                "assignment_id": te.assignment.id if te.assignment else 0,
                "subject_code": te.assignment.subject.code if (te.assignment and te.assignment.subject) else "",
                "subject_name": te.assignment.subject.name if (te.assignment and te.assignment.subject) else "",
                "class_name": te.assignment.class_section.name if (te.assignment and te.assignment.class_section) else "",
                "faculty_name": f"{sub_name} (Substitute for {orig_name})",
                "room_no": te.room,
                "type": "Theory",
                "is_substitute_duty": True,
                "original_faculty_name": orig_name,
                "substitute_faculty_name": sub_name,
                "substitution_id": s.id
            })

    day_weights = {d: i for i, d in enumerate(_DAY_ORDER, 1)}
    result.sort(key=lambda x: (day_weights.get(normalize_day_name(x.get("day_of_week") or ""), 8), x.get("period_number") or 0))
    return result

def get_active_and_upcoming_class(db: Session, faculty_id: int, dt: Optional[datetime] = None) -> Dict[str, Any]:
    """
    Evaluates current IST time against configured DB timetable to find:
    - Active class (currently in progress)
    - Next upcoming class for today
    (Considers both primary assigned faculty and secondary authorized faculty)
    """
    from app.models.academic import assignment_authorized_faculty
    from app.models.hod import FacultySubstitution, SubstitutionStatus
    from sqlalchemy import or_

    if dt is None:
        dt = get_ist_now()

    current_day = dt.strftime("%A")  # Title Case, matches DB (e.g. 'Tuesday')
    current_time_str = dt.strftime("%H:%M")
    current_date_str = dt.strftime("%Y-%m-%d")

    # Check confirmed substitutions for this date
    today_subs = (
        db.query(FacultySubstitution)
        .filter(
            FacultySubstitution.date == current_date_str,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED,
            or_(
                FacultySubstitution.absent_faculty_id == faculty_id,
                FacultySubstitution.substitute_faculty_id == faculty_id
            )
        )
        .all()
    )
    absent_entry_ids = set()
    substitute_entry_ids = set()
    for s in today_subs:
        if s.absent_faculty_id == faculty_id:
            if s.timetable_entry_id:
                absent_entry_ids.add(s.timetable_entry_id)
        elif s.substitute_faculty_id == faculty_id:
            if s.timetable_entry_id:
                substitute_entry_ids.add(s.timetable_entry_id)
            else:
                te_match = (
                    db.query(TimetableEntry.id)
                    .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
                    .filter(
                        func.lower(TimetableEntry.day_of_week) == current_day.lower(),
                        TimetableEntry.period_id == s.period_id,
                        FacultyAssignment.class_id == s.class_id
                    )
                    .first()
                )
                if te_match:
                    substitute_entry_ids.add(te_match[0])

    auth_assignment_ids = db.query(assignment_authorized_faculty.c.assignment_id).filter(
        assignment_authorized_faculty.c.faculty_id == faculty_id
    )
    # Fetch today's timetable entries for this faculty (assigned, authorized, or substituted)
    entries = (
        db.query(TimetableEntry)
        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
        .join(Period, TimetableEntry.period_id == Period.id)
        .join(Subject, FacultyAssignment.subject_id == Subject.id)
        .join(ClassSection, FacultyAssignment.class_id == ClassSection.id)
        .filter(
            or_(
                FacultyAssignment.faculty_id == faculty_id,
                FacultyAssignment.id.in_(auth_assignment_ids),
                TimetableEntry.id.in_(substitute_entry_ids) if substitute_entry_ids else False
            ),
            TimetableEntry.day_of_week == current_day
        )
        .order_by(Period.period_number.asc())
        .all()
    )

    if absent_entry_ids:
        entries = [e for e in entries if e.id not in absent_entry_ids]

    active_class = None
    upcoming_class = None

    for entry in entries:
        start = entry.period.start_time
        end = entry.period.end_time

        # Check if entry is a substitute duty
        sub_duty = next((
            s for s in today_subs
            if s.substitute_faculty_id == faculty_id and
            (s.timetable_entry_id == entry.id or (s.period_id == entry.period_id and s.class_id == entry.assignment.class_id))
        ), None)
        is_sub = sub_duty is not None
        orig_fac_name = sub_duty.absent_faculty.full_name if (sub_duty and sub_duty.absent_faculty) else None
        sub_fac_name = sub_duty.substitute_faculty.full_name if (sub_duty and sub_duty.substitute_faculty) else None
        display_fac_name = f"{sub_fac_name} (Substitute for {orig_fac_name})" if is_sub else entry.assignment.display_faculty_name

        # Active class check (start <= current_time <= end)
        if start <= current_time_str <= end:
            from app.models.attendance import ClassSession, SessionStatus
            existing_sess = (
                db.query(ClassSession)
                .filter(
                    ClassSession.timetable_entry_id == entry.id,
                    ClassSession.date == current_date_str,
                    ClassSession.status != SessionStatus.CANCELLED,
                )
                .order_by(ClassSession.id.desc())
                .first()
            )
            active_class = {
                "timetable_entry_id": entry.id,
                "assignment_id": entry.assignment.id,
            "class_id": entry.assignment.class_id,
            "subject_id": entry.assignment.subject_id,
                "day_of_week": current_day,
                "date": current_date_str,
                "period_number": entry.period.period_number,
                "period_name": entry.period.name,
                "start_time": start,
                "end_time": end,
                "subject_code": entry.assignment.subject.code,
                "subject_name": entry.assignment.subject.name,
                "class_name": entry.assignment.class_section.name,
                "class_id": entry.assignment.class_section.id,
                "subject_id": entry.assignment.subject.id,
                "faculty_name": display_fac_name,
                "room_no": entry.room,
                "is_substitute_duty": is_sub,
                "original_faculty_name": orig_fac_name,
                "substitute_faculty_name": sub_fac_name,
                "substitution_id": sub_duty.id if sub_duty else None,
                "session_id": existing_sess.id if existing_sess else None,
                "session_status": existing_sess.status.value if existing_sess else None,
            }
        # Upcoming class check (start > current_time)
        elif current_time_str < start and upcoming_class is None:
            upcoming_class = {
                "timetable_entry_id": entry.id,
                "assignment_id": entry.assignment.id,
            "class_id": entry.assignment.class_id,
            "subject_id": entry.assignment.subject_id,
                "day_of_week": current_day,
                "date": current_date_str,
                "period_number": entry.period.period_number,
                "period_name": entry.period.name,
                "start_time": start,
                "end_time": end,
                "subject_code": entry.assignment.subject.code,
                "subject_name": entry.assignment.subject.name,
                "class_name": entry.assignment.class_section.name,
                "class_id": entry.assignment.class_section.id,
                "subject_id": entry.assignment.subject.id,
                "faculty_name": display_fac_name,
                "room_no": entry.room,
                "is_substitute_duty": is_sub,
                "original_faculty_name": orig_fac_name,
                "substitute_faculty_name": sub_fac_name,
                "substitution_id": sub_duty.id if sub_duty else None,
            }

    return {
        "current_date": current_date_str,
        "current_day": current_day,
        "current_time": current_time_str,
        "active_class": active_class,
        "upcoming_class": upcoming_class,
        "has_active_class": active_class is not None
    }
