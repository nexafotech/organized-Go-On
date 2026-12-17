"""
Unified Faculty Availability and Conflict Validation Service

Authoritative engine for:
1. Validating timetable slot assignments (class slot collision, faculty double-booking across classes, time overlap).
2. Validating substitution assignments (checking if candidate faculty is already teaching, serving as substitute, or absent).
3. Detecting simultaneous class conflicts in timetable displays.
"""

from typing import Optional, Dict, Any, Tuple, List
from datetime import datetime
from dataclasses import dataclass, asdict
from sqlalchemy.orm import Session
from sqlalchemy import func, or_

from app.models.academic import Period, TimetableEntry, FacultyAssignment, ClassSection, Subject, assignment_authorized_faculty
from app.models.user import Faculty, User
from app.models.hod import FacultySubstitution, SubstitutionStatus


def time_to_minutes(t_str: str) -> int:
    """Converts 'HH:MM' or 'HH:MM:SS' string into minutes from midnight (0..1439)."""
    try:
        parts = str(t_str).strip().split(":")
        h = int(parts[0])
        m = int(parts[1]) if len(parts) > 1 else 0
        return h * 60 + m
    except Exception:
        return 0


def normalize_time_str(t: str) -> str:
    """Normalizes time string to HH:MM format."""
    try:
        parts = str(t).strip().split(":")
        if len(parts) >= 2:
            return f"{int(parts[0]):02d}:{int(parts[1]):02d}"
        return str(t)
    except Exception:
        return str(t)


def times_overlap(start1: str, end1: str, start2: str, end2: str) -> bool:
    """
    Returns True if two time intervals strictly overlap.
    Adjacent intervals where one ends exactly when the other begins do NOT overlap.
    """
    try:
        s1 = time_to_minutes(start1)
        e1 = time_to_minutes(end1)
        s2 = time_to_minutes(start2)
        e2 = time_to_minutes(end2)
        return max(s1, s2) < min(e1, e2)
    except Exception:
        return False


def do_periods_overlap(p1: Period, p2: Period) -> bool:
    """Checks whether two Period objects overlap in time."""
    if not p1 or not p2:
        return False
    if p1.id == p2.id or p1.period_number == p2.period_number:
        return True
    return times_overlap(p1.start_time, p1.end_time, p2.start_time, p2.end_time)


@dataclass
class ConflictDetail:
    has_conflict: bool
    conflict_type: Optional[str] = None  # CLASS_SLOT_COLLISION, FACULTY_DOUBLE_BOOKING, FACULTY_SUBSTITUTION_DUTY, FACULTY_ABSENT, INVALID_TIMING, FACULTY_INACTIVE
    warning_title: Optional[str] = None
    warning_message: Optional[str] = None
    conflicting_class_id: Optional[int] = None
    conflicting_class_name: Optional[str] = None
    conflicting_subject_code: Optional[str] = None
    conflicting_subject_name: Optional[str] = None
    conflicting_faculty_id: Optional[int] = None
    conflicting_faculty_name: Optional[str] = None
    conflicting_faculty_emp_id: Optional[str] = None
    period_id: Optional[int] = None
    period_number: Optional[int] = None
    period_name: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    day_of_week: Optional[str] = None
    is_substitution: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def validate_timetable_slot(
    db: Session,
    day_of_week: str,
    period_id: int,
    class_id: int,
    faculty_id: Optional[int] = None,
    exclude_entry_id: Optional[int] = None,
    check_date: Optional[str] = None
) -> ConflictDetail:
    """
    Authoritative validator for timetable slot assignments.
    Evaluates:
    1. Period validity (start_time < end_time).
    2. Class slot collision (same class section already scheduled in overlapping period).
    3. Faculty availability & double-booking (same faculty already scheduled or substituting in overlapping period).
    """
    period = db.query(Period).filter(Period.id == period_id).first()
    if not period:
        return ConflictDetail(
            has_conflict=True,
            conflict_type="INVALID_PERIOD",
            warning_title="Invalid Period",
            warning_message=f"Period ID {period_id} does not exist."
        )

    # 1. Period timing check
    p_start_min = time_to_minutes(period.start_time)
    p_end_min = time_to_minutes(period.end_time)
    if p_start_min >= p_end_min:
        return ConflictDetail(
            has_conflict=True,
            conflict_type="INVALID_TIMING",
            warning_title="Invalid Period Timing",
            warning_message=f"Period {period.name} has invalid timing: {period.start_time} to {period.end_time}."
        )

    # 2. Class slot collision check
    class_entries_query = (
        db.query(TimetableEntry)
        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
        .join(Period, TimetableEntry.period_id == Period.id)
        .filter(
            FacultyAssignment.class_id == class_id,
            func.lower(TimetableEntry.day_of_week) == day_of_week.strip().lower()
        )
    )
    if exclude_entry_id:
        class_entries_query = class_entries_query.filter(TimetableEntry.id != exclude_entry_id)

    for existing in class_entries_query.all():
        if not existing.period:
            continue
        if existing.period_id == period_id or times_overlap(
            period.start_time, period.end_time, existing.period.start_time, existing.period.end_time
        ):
            cs = existing.assignment.class_section if existing.assignment else None
            sub = existing.assignment.subject if existing.assignment else None
            fac = existing.assignment.faculty if existing.assignment else None
            c_name = cs.name if cs else f"Class #{class_id}"
            s_code = sub.code if sub else "Unknown Subject"
            f_name = fac.full_name if fac else "Unassigned"

            return ConflictDetail(
                has_conflict=True,
                conflict_type="CLASS_SLOT_COLLISION",
                warning_title="Class Slot Conflict",
                warning_message=(
                    f"Class '{c_name}' already has a scheduled class on {day_of_week} during "
                    f"{existing.period.name} ({existing.period.start_time}–{existing.period.end_time}) "
                    f"with {s_code} ({f_name})."
                ),
                conflicting_class_id=class_id,
                conflicting_class_name=c_name,
                conflicting_subject_code=s_code,
                conflicting_subject_name=sub.name if sub else None,
                conflicting_faculty_id=fac.id if fac else None,
                conflicting_faculty_name=f_name,
                period_id=existing.period_id,
                period_number=existing.period.period_number,
                period_name=existing.period.name,
                start_time=existing.period.start_time,
                end_time=existing.period.end_time,
                day_of_week=day_of_week,
                is_substitution=False
            )

    # 3. Faculty double-booking check
    if faculty_id:
        faculty = db.query(Faculty).filter(Faculty.id == faculty_id).first()
        if not faculty:
            return ConflictDetail(
                has_conflict=True,
                conflict_type="FACULTY_NOT_FOUND",
                warning_title="Faculty Not Found",
                warning_message=f"Faculty ID {faculty_id} not found."
            )

        if faculty.is_deleted or (faculty.user and not faculty.user.is_active):
            return ConflictDetail(
                has_conflict=True,
                conflict_type="FACULTY_INACTIVE",
                warning_title="Inactive Faculty",
                warning_message=f"Faculty member {faculty.full_name} is archived or inactive."
            )

        # Check regular timetable entries for this faculty across all classes
        faculty_entries_query = (
            db.query(TimetableEntry)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .outerjoin(assignment_authorized_faculty, assignment_authorized_faculty.c.assignment_id == FacultyAssignment.id)
            .join(Period, TimetableEntry.period_id == Period.id)
            .filter(
                func.lower(TimetableEntry.day_of_week) == day_of_week.strip().lower(),
                or_(
                    FacultyAssignment.faculty_id == faculty_id,
                    assignment_authorized_faculty.c.faculty_id == faculty_id
                )
            )
        )
        if exclude_entry_id:
            faculty_entries_query = faculty_entries_query.filter(TimetableEntry.id != exclude_entry_id)

        for existing in faculty_entries_query.all():
            if not existing.period:
                continue
            if existing.period_id == period_id or times_overlap(
                period.start_time, period.end_time, existing.period.start_time, existing.period.end_time
            ):
                # If a specific date is being validated, check if the faculty was substituted out on that date
                if check_date:
                    sub_out = (
                        db.query(FacultySubstitution)
                        .filter(
                            FacultySubstitution.date == check_date,
                            FacultySubstitution.period_id == existing.period_id,
                            FacultySubstitution.class_id == (existing.assignment.class_id if existing.assignment else 0),
                            FacultySubstitution.absent_faculty_id == faculty_id,
                            FacultySubstitution.status == SubstitutionStatus.CONFIRMED
                        )
                        .first()
                    )
                    if sub_out:
                        # Faculty was replaced by a substitute for this slot on this date, so no conflict!
                        continue

                cs = existing.assignment.class_section if existing.assignment else None
                sub = existing.assignment.subject if existing.assignment else None
                c_name = cs.name if cs else f"Class #{existing.assignment.class_id if existing.assignment else ''}"
                s_code = sub.code if sub else "Unknown Subject"
                fac_name = faculty.full_name
                emp_str = f" ({faculty.employee_id})" if faculty.employee_id else ""

                return ConflictDetail(
                    has_conflict=True,
                    conflict_type="FACULTY_DOUBLE_BOOKING",
                    warning_title="Simultaneous Assignment Conflict",
                    warning_message=(
                        f"Timetable conflict: {fac_name}{emp_str} is already assigned to '{c_name}' "
                        f"({s_code}) on {day_of_week} during {existing.period.name} "
                        f"({existing.period.start_time}–{existing.period.end_time})."
                    ),
                    conflicting_class_id=existing.assignment.class_id if existing.assignment else None,
                    conflicting_class_name=c_name,
                    conflicting_subject_code=s_code,
                    conflicting_subject_name=sub.name if sub else None,
                    conflicting_faculty_id=faculty.id,
                    conflicting_faculty_name=fac_name,
                    conflicting_faculty_emp_id=faculty.employee_id,
                    period_id=existing.period_id,
                    period_number=existing.period.period_number,
                    period_name=existing.period.name,
                    start_time=existing.period.start_time,
                    end_time=existing.period.end_time,
                    day_of_week=day_of_week,
                    is_substitution=False
                )

        # If checking a specific date, check active substitution duties
        if check_date:
            sub_duties = (
                db.query(FacultySubstitution)
                .join(Period, FacultySubstitution.period_id == Period.id)
                .filter(
                    FacultySubstitution.date == check_date,
                    FacultySubstitution.substitute_faculty_id == faculty_id,
                    FacultySubstitution.status == SubstitutionStatus.CONFIRMED
                )
                .all()
            )
            for sub in sub_duties:
                if sub.period and (sub.period_id == period_id or times_overlap(
                    period.start_time, period.end_time, sub.period.start_time, sub.period.end_time
                )):
                    c_name = sub.class_section.name if sub.class_section else "Class"
                    return ConflictDetail(
                        has_conflict=True,
                        conflict_type="FACULTY_SUBSTITUTION_DUTY",
                        warning_title="Substitution Conflict",
                        warning_message=(
                            f"Substitution conflict: {faculty.full_name} is already serving as substitute for "
                            f"'{c_name}' in {sub.period.name} ({sub.period.start_time}–{sub.period.end_time}) on {check_date}."
                        ),
                        conflicting_class_id=sub.class_id,
                        conflicting_class_name=c_name,
                        conflicting_faculty_id=faculty.id,
                        conflicting_faculty_name=faculty.full_name,
                        period_id=sub.period_id,
                        period_name=sub.period.name,
                        start_time=sub.period.start_time,
                        end_time=sub.period.end_time,
                        day_of_week=day_of_week,
                        is_substitution=True
                    )

            # Check if faculty is marked absent on check_date
            absent_duties = (
                db.query(FacultySubstitution)
                .join(Period, FacultySubstitution.period_id == Period.id)
                .filter(
                    FacultySubstitution.date == check_date,
                    FacultySubstitution.absent_faculty_id == faculty_id,
                    FacultySubstitution.status == SubstitutionStatus.CONFIRMED
                )
                .all()
            )
            for sub in absent_duties:
                if sub.period and (sub.period_id == period_id or times_overlap(
                    period.start_time, period.end_time, sub.period.start_time, sub.period.end_time
                )):
                    return ConflictDetail(
                        has_conflict=True,
                        conflict_type="FACULTY_ABSENT",
                        warning_title="Faculty Absent",
                        warning_message=(
                            f"Faculty {faculty.full_name} is marked absent on {check_date} in "
                            f"{sub.period.name} ({sub.period.start_time}–{sub.period.end_time})."
                        ),
                        conflicting_faculty_id=faculty.id,
                        conflicting_faculty_name=faculty.full_name,
                        period_id=sub.period_id,
                        period_name=sub.period.name,
                        start_time=sub.period.start_time,
                        end_time=sub.period.end_time,
                        day_of_week=day_of_week,
                        is_substitution=True
                    )

    return ConflictDetail(has_conflict=False)


def check_faculty_substitution_candidate(
    db: Session,
    candidate_faculty_id: int,
    target_date: str,
    target_period_id: int,
    absent_faculty_id: Optional[int] = None,
    exclude_substitution_id: Optional[int] = None
) -> Tuple[bool, str, Optional[str], Optional[ConflictDetail]]:
    """
    Evaluates whether candidate_faculty_id is available for substitution duty.
    Returns: (is_available: bool, availability_status: str, conflict_reason: Optional[str], conflict_detail: Optional[ConflictDetail])
    """
    target_period = db.query(Period).filter(Period.id == target_period_id).first()
    if not target_period:
        cd = ConflictDetail(
            has_conflict=True,
            conflict_type="INVALID_PERIOD",
            warning_title="Invalid Period",
            warning_message="Target period not found."
        )
        return (False, "INVALID_PERIOD", "Target period not found.", cd)

    t_start = target_period.start_time
    t_end = target_period.end_time

    candidate = db.query(Faculty).filter(Faculty.id == candidate_faculty_id).first()
    if not candidate:
        cd = ConflictDetail(
            has_conflict=True,
            conflict_type="NOT_FOUND",
            warning_title="Faculty Not Found",
            warning_message="Faculty member not found."
        )
        return (False, "NOT_FOUND", "Faculty member not found.", cd)

    if candidate.is_deleted or (candidate.user and not candidate.user.is_active):
        cd = ConflictDetail(
            has_conflict=True,
            conflict_type="INACTIVE",
            warning_title="Inactive Account",
            warning_message=f"{candidate.full_name}'s account is archived or inactive."
        )
        return (False, "INACTIVE", f"{candidate.full_name}'s account is archived or inactive.", cd)

    if absent_faculty_id and candidate_faculty_id == absent_faculty_id:
        cd = ConflictDetail(
            has_conflict=True,
            conflict_type="SELF_SUBSTITUTION",
            warning_title="Invalid Substitution",
            warning_message=f"Faculty {candidate.full_name} cannot substitute for themselves."
        )
        return (False, "SELF_SUBSTITUTION", f"Faculty {candidate.full_name} cannot substitute for themselves.", cd)

    try:
        d_obj = datetime.strptime(target_date, "%Y-%m-%d").date()
    except ValueError:
        cd = ConflictDetail(
            has_conflict=True,
            conflict_type="INVALID_DATE",
            warning_title="Invalid Date",
            warning_message="Invalid date format."
        )
        return (False, "INVALID_DATE", "Invalid date format.", cd)

    weekday_name = d_obj.strftime("%A")

    # Check regular timetable overlap on weekday_name
    regular_entries = (
        db.query(TimetableEntry)
        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
        .outerjoin(assignment_authorized_faculty, assignment_authorized_faculty.c.assignment_id == FacultyAssignment.id)
        .join(Period, TimetableEntry.period_id == Period.id)
        .filter(
            func.lower(TimetableEntry.day_of_week) == weekday_name.lower(),
            or_(
                FacultyAssignment.faculty_id == candidate_faculty_id,
                assignment_authorized_faculty.c.faculty_id == candidate_faculty_id
            )
        )
        .all()
    )

    for entry in regular_entries:
        if not entry.period:
            continue
        if times_overlap(entry.period.start_time, entry.period.end_time, t_start, t_end):
            # Check if candidate faculty was substituted out for this specific slot on this date
            sub_out = (
                db.query(FacultySubstitution)
                .filter(
                    FacultySubstitution.date == target_date,
                    FacultySubstitution.period_id == entry.period_id,
                    FacultySubstitution.class_id == (entry.assignment.class_id if entry.assignment else 0),
                    FacultySubstitution.absent_faculty_id == candidate_faculty_id,
                    FacultySubstitution.status == SubstitutionStatus.CONFIRMED
                )
                .first()
            )
            if not sub_out:
                c_name = entry.assignment.class_section.name if (entry.assignment and entry.assignment.class_section) else "Class"
                p_name = entry.period.name
                p_time = f"{entry.period.start_time}–{entry.period.end_time}"
                sub_code = entry.assignment.subject.code if (entry.assignment and entry.assignment.subject) else ""
                reason = f"Already teaching {c_name} in {p_name} ({p_time})"
                cd = ConflictDetail(
                    has_conflict=True,
                    conflict_type="BUSY_EXISTING_CLASS",
                    warning_title="Faculty Double-Booking",
                    warning_message=f"Faculty {candidate.full_name} is already teaching {c_name} ({sub_code}) in {p_name} ({p_time}).",
                    conflicting_class_id=entry.assignment.class_id if entry.assignment else None,
                    conflicting_class_name=c_name,
                    conflicting_subject_code=sub_code,
                    conflicting_faculty_id=candidate.id,
                    conflicting_faculty_name=candidate.full_name,
                    period_id=entry.period_id,
                    period_name=p_name,
                    start_time=entry.period.start_time,
                    end_time=entry.period.end_time,
                    day_of_week=weekday_name,
                    is_substitution=False
                )
                return (False, "BUSY_EXISTING_CLASS", reason, cd)

    # Check confirmed substitution duties on target_date
    sub_duties_query = (
        db.query(FacultySubstitution)
        .join(Period, FacultySubstitution.period_id == Period.id)
        .filter(
            FacultySubstitution.date == target_date,
            FacultySubstitution.substitute_faculty_id == candidate_faculty_id,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED
        )
    )
    if exclude_substitution_id:
        sub_duties_query = sub_duties_query.filter(FacultySubstitution.id != exclude_substitution_id)

    for sub in sub_duties_query.all():
        if sub.period and times_overlap(sub.period.start_time, sub.period.end_time, t_start, t_end):
            c_name = sub.class_section.name if sub.class_section else "Class"
            p_name = sub.period.name
            p_time = f"{sub.period.start_time}–{sub.period.end_time}"
            reason = f"Already serving as substitute for {c_name} in {p_name} ({p_time})"
            cd = ConflictDetail(
                has_conflict=True,
                conflict_type="BUSY_CONFIRMED_SUBSTITUTION",
                warning_title="Active Substitution Duty",
                warning_message=f"Faculty {candidate.full_name} is already serving as substitute for {c_name} in {p_name} ({p_time}).",
                conflicting_class_id=sub.class_id,
                conflicting_class_name=c_name,
                conflicting_faculty_id=candidate.id,
                conflicting_faculty_name=candidate.full_name,
                period_id=sub.period_id,
                period_name=p_name,
                start_time=sub.period.start_time,
                end_time=sub.period.end_time,
                day_of_week=weekday_name,
                is_substitution=True
            )
            return (False, "BUSY_CONFIRMED_SUBSTITUTION", reason, cd)

    # Check if candidate faculty is marked absent on target_date
    absent_duties = (
        db.query(FacultySubstitution)
        .join(Period, FacultySubstitution.period_id == Period.id)
        .filter(
            FacultySubstitution.date == target_date,
            FacultySubstitution.absent_faculty_id == candidate_faculty_id,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED
        )
        .all()
    )
    for sub in absent_duties:
        if sub.period and times_overlap(sub.period.start_time, sub.period.end_time, t_start, t_end):
            p_name = sub.period.name
            p_time = f"{sub.period.start_time}–{sub.period.end_time}"
            reason = f"Marked absent on this date in {p_name} ({p_time})"
            cd = ConflictDetail(
                has_conflict=True,
                conflict_type="ABSENT",
                warning_title="Faculty Absent",
                warning_message=f"Faculty {candidate.full_name} is marked absent on this date in {p_name} ({p_time}).",
                conflicting_faculty_id=candidate.id,
                conflicting_faculty_name=candidate.full_name,
                period_id=sub.period_id,
                period_name=p_name,
                start_time=sub.period.start_time,
                end_time=sub.period.end_time,
                day_of_week=weekday_name,
                is_substitution=True
            )
            return (False, "ABSENT", reason, cd)

    return (True, "AVAILABLE", None, None)
