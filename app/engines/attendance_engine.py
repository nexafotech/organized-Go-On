from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional, Tuple
import logging
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func, or_
from fastapi import HTTPException, status

from app.models.user import Faculty, User, UserRole
from app.models.academic import TimetableEntry, FacultyAssignment, ClassSection, Subject, Period, assignment_authorized_faculty
from app.models.student import Student
from app.models.attendance import ClassSession, AttendanceRecord, AttendanceAuditHistory, SessionStatus, AttendanceStatus, RecognitionSource, ReviewStatus
from app.models.audit import AuditLog
from app.services.sync_bus import sync_bus
from app.engines.timetable_engine import get_active_and_upcoming_class, get_ist_now, format_time_12h
from app.models.hod import FacultySubstitution, SubstitutionStatus
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)


def _resolve_assignment_department(
    db: Session,
    assignment: Optional[FacultyAssignment],
) -> Optional[str]:
    """Resolve department for a faculty assignment without assuming ClassSection.department."""
    if not assignment:
        return None
    if assignment.faculty and getattr(assignment.faculty, "department", None):
        return assignment.faculty.department
    if assignment.class_id:
        dept_row = (
            db.query(Student.department)
            .filter(
                Student.class_id == assignment.class_id,
                Student.is_active == True,
                Student.is_deleted == False,
                Student.department.isnot(None),
            )
            .first()
        )
        if dept_row and dept_row[0]:
            return dept_row[0]
    return None


def _check_slot_holiday_exemption(
    db: Session,
    date_str: str,
    assignment: Optional[FacultyAssignment],
    period: Optional[Period],
) -> Tuple[bool, Optional[str]]:
    """Checks if a timetable slot is exempt due to an active College or Department holiday."""
    from app.services.holiday_service import HolidayService
    class_dept = _resolve_assignment_department(db, assignment)
    is_holiday, holiday = HolidayService.is_slot_holiday_exempt(
        db=db,
        date_str=date_str,
        department=class_dept,
        period_number=period.period_number if period else None,
    )
    if is_holiday and holiday:
        return True, f"Holiday Declared: {holiday.title} (Attendance Exempt)"
    return False, None


def resolve_attendance_marker(
    rec: AttendanceRecord,
    sess: Optional[ClassSession] = None,
    db: Optional[Session] = None
) -> Tuple[str, Optional[str], Optional[int]]:
    """
    Authoritatively resolves the original marking faculty or user of an attendance record.
    Returns: (display_name, employee_id, faculty_id)
    - If marked by a user with a faculty profile: returns (faculty.full_name, faculty.employee_id, faculty.id)
    - If marked by an admin: returns (f"Admin ({user.username})", None, None)
    - If marked by HOD/Principal: returns (f"{role} ({user.username})", None, None)
    - If rec.marked_by_user is not loaded but rec.marked_by_user_id exists: queries User if db provided
    - If no marked_by_user_id exists on record, checks sess.submitted_by_faculty or sess.faculty
    - If no historical link exists: returns ("Unknown historical marker", None, None)
    Never fabricates fake names.
    """
    if rec is None:
        return ("Unknown historical marker", None, None)

    user = getattr(rec, "marked_by_user", None)
    if not user and getattr(rec, "marked_by_user_id", None) and db is not None:
        user = db.query(User).filter(User.id == rec.marked_by_user_id).first()

    if user:
        if getattr(user, "faculty_profile", None):
            fac = user.faculty_profile
            return (fac.full_name, fac.employee_id, fac.id)
        role_val = user.role.value if hasattr(user.role, "value") else str(user.role)
        if role_val in ("ADMIN", "HOD", "PRINCIPAL"):
            return (f"{role_val.capitalize()} ({user.username})", None, None)
        return (user.username, None, None)

    s = sess or getattr(rec, "session", None)
    if not s and getattr(rec, "session_id", None) and db is not None:
        s = db.query(ClassSession).filter(ClassSession.id == rec.session_id).first()

    if s:
        if getattr(s, "submitted_by_faculty", None):
            fac = s.submitted_by_faculty
            return (fac.full_name, fac.employee_id, fac.id)
        if getattr(s, "faculty", None):
            fac = s.faculty
            return (fac.full_name, fac.employee_id, fac.id)

    return ("Unknown historical marker", None, None)


def resolve_attendance_modifier(
    rec: AttendanceRecord,
    db: Optional[Session] = None
) -> Optional[str]:
    """
    Authoritatively resolves the last modifier of an attendance record.
    Returns: display_name or None
    """
    if rec is None:
        return None
    user = getattr(rec, "last_modified_by", None)
    if not user and getattr(rec, "last_modified_by_user_id", None) and db is not None:
        user = db.query(User).filter(User.id == rec.last_modified_by_user_id).first()

    if user:
        if getattr(user, "faculty_profile", None):
            return user.faculty_profile.full_name
        role_val = user.role.value if hasattr(user.role, "value") else str(user.role)
        if role_val in ("ADMIN", "HOD", "PRINCIPAL"):
            return f"{role_val.capitalize()} ({user.username})"
        return user.username
    return None

def get_confirmed_substitution_for_slot(
    db: Session,
    timetable_entry_id: Optional[int],
    date_str: str,
    period_id: Optional[int] = None,
    class_id: Optional[int] = None
) -> Optional[FacultySubstitution]:
    """
    Finds an active, confirmed FacultySubstitution for a timetable slot on a specific date.
    Matches primarily by timetable_entry_id, with fallback to (date, period_id, class_id).
    """
    if timetable_entry_id:
        sub = (
            db.query(FacultySubstitution)
            .filter(
                FacultySubstitution.date == date_str,
                FacultySubstitution.timetable_entry_id == timetable_entry_id,
                FacultySubstitution.status == SubstitutionStatus.CONFIRMED,
            )
            .first()
        )
        if sub:
            return sub

    if period_id and class_id:
        sub = (
            db.query(FacultySubstitution)
            .filter(
                FacultySubstitution.date == date_str,
                FacultySubstitution.period_id == period_id,
                FacultySubstitution.class_id == class_id,
                FacultySubstitution.status == SubstitutionStatus.CONFIRMED,
            )
            .first()
        )
        if sub:
            return sub

    return None


def is_faculty_authorized_for_timetable_slot(
    db: Session,
    entry: TimetableEntry,
    date_str: str,
    faculty_id: int
) -> Tuple[bool, Optional[str]]:
    """
    Authoritatively evaluates whether faculty_id is authorized to manage attendance for this slot on date_str.
    Returns (True, None) if authorized, or (False, rejection_reason) if rejected.
    """
    sub = get_confirmed_substitution_for_slot(
        db,
        timetable_entry_id=entry.id,
        date_str=date_str,
        period_id=entry.period_id,
        class_id=(entry.assignment.class_id if entry.assignment else None)
    )
    if sub:
        if sub.substitute_faculty_id == faculty_id:
            return (True, None)
        elif sub.absent_faculty_id == faculty_id:
            sub_name = sub.substitute_faculty.full_name if sub.substitute_faculty else "Assigned substitute"
            return (False, f"You are marked absent for this class on {date_str}. Confirmed substitute {sub_name} is assigned to mark attendance.")
        else:
            return (False, "You are not authorized to mark attendance for this class.")

    # Check cross-department authorization for HOD-role faculty
    from app.models.user import Faculty, UserRole
    from app.models.student import Student
    faculty = db.query(Faculty).filter(Faculty.id == faculty_id).first()
    if faculty and faculty.user and faculty.user.role == UserRole.HOD:
        hod_dept = (faculty.department or '').strip()
        class_id = entry.assignment.class_id if entry.assignment else None
        if class_id:
            dept_match = db.query(Student.id).filter(
                Student.class_id == class_id,
                Student.department == hod_dept,
                Student.is_deleted == False,
            ).first()
            if not dept_match and (not sub or sub.department != hod_dept):
                return (False, f"HOD is not authorized to teach classes outside '{hod_dept}'.")

    # No confirmed substitution: check regular assignment authorization
    if entry.assignment and entry.assignment.is_faculty_authorized(faculty_id):
        return (True, None)

    return (False, "You are not authorized to mark attendance for this class.")


def is_faculty_authorized_for_session(
    db: Session,
    session: ClassSession,
    faculty_id: int
) -> Tuple[bool, Optional[str]]:
    """
    Evaluates whether faculty_id is authorized to view or manage an existing ClassSession.
    """
    if session.submitted_by_faculty_id == faculty_id:
        return (True, None)
    if session.timetable_entry:
        return is_faculty_authorized_for_timetable_slot(
            db, session.timetable_entry, session.date, faculty_id
        )
    if session.faculty_id == faculty_id:
        return (True, None)
    return (False, "You are not authorized to manage attendance for this session.")



def start_class_session(
    db: Session,
    faculty_id: int,
    dt: Optional[datetime] = None,
    timetable_entry_id: Optional[int] = None
) -> ClassSession:
    """
    Validates class slot for faculty and starts an ACTIVE ClassSession.
    Prevents duplicate active sessions for the same timetable entry and date.
    """
    if dt is None:
        dt = get_ist_now()

    date_str = dt.strftime("%Y-%m-%d")

    if timetable_entry_id is not None:
        raw_entry = db.query(TimetableEntry).filter(TimetableEntry.id == timetable_entry_id).first()
        if not raw_entry:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Timetable slot not found")
        is_auth, reject_reason = is_faculty_authorized_for_timetable_slot(db, raw_entry, date_str, faculty_id)
        if not is_auth:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=reject_reason or "You are not authorized to manage attendance for this timetable slot."
            )
        tt_entry_id = raw_entry.id
    else:
        # 1. Resolve current active class slot
        status_info = get_active_and_upcoming_class(db, faculty_id=faculty_id, dt=dt)
        if not status_info["has_active_class"] or not status_info["active_class"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot start session: No active class scheduled for your account at current time"
            )

        ac = status_info["active_class"]
        tt_entry_id = ac["timetable_entry_id"]
        date_str = ac["date"]

    # Holiday exemption check
    from app.services.holiday_service import HolidayService
    check_entry = db.query(TimetableEntry).filter(TimetableEntry.id == tt_entry_id).first()
    if check_entry:
        c_dept = _resolve_assignment_department(db, check_entry.assignment)
        p_num = check_entry.period.period_number if check_entry.period else None
        is_exempt, h_obj = HolidayService.is_slot_holiday_exempt(
            db=db,
            date_str=date_str,
            department=c_dept,
            period_number=p_num,
        )
        if is_exempt:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot start session: '{h_obj.title}' is an active holiday for this session."
            )

    # 2. Check for existing active or completed session for this timetable entry and date
    existing_session = db.query(ClassSession).filter(
        ClassSession.timetable_entry_id == tt_entry_id,
        ClassSession.date == date_str,
        ClassSession.status.in_([SessionStatus.ACTIVE, SessionStatus.COMPLETED])
    ).first()

    if existing_session:
        if existing_session.status == SessionStatus.ACTIVE:
            return existing_session
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A session for this class slot has already been completed today."
            )

    # 3. Only reuse another active session when no explicit timetable_entry_id was requested
    if timetable_entry_id is None:
        other_active = db.query(ClassSession).filter(
            ClassSession.faculty_id == faculty_id,
            ClassSession.date == date_str,
            ClassSession.status == SessionStatus.ACTIVE
        ).first()
        if other_active:
            return other_active

    # 4. Create new ACTIVE session
    sched_faculty_id = raw_entry.assignment.faculty_id if (timetable_entry_id and raw_entry and raw_entry.assignment and raw_entry.assignment.faculty_id) else faculty_id
    new_session = ClassSession(
        timetable_entry_id=tt_entry_id,
        faculty_id=sched_faculty_id,
        submitted_by_faculty_id=faculty_id,
        date=date_str,
        status=SessionStatus.ACTIVE,
        start_timestamp=datetime.now(timezone.utc)
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    return new_session

def get_session_details_with_roster(db: Session, session_id: int, faculty_id: Optional[int] = None) -> Dict[str, Any]:
    """
    Fetches session details, class information, student roster, and current attendance records.
    Ensures faculty ownership if faculty_id is provided.
    """
    session = db.query(ClassSession).filter(ClassSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class session not found")

    if faculty_id is not None:
        is_auth, reject_reason = is_faculty_authorized_for_session(db, session, faculty_id)
        if not is_auth:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=reject_reason or "You are not authorized to manage attendance for this timetable slot.")

    tt_entry = session.timetable_entry
    assignment = tt_entry.assignment if tt_entry else None
    class_sec = assignment.class_section if assignment else None
    subject = assignment.subject if assignment else None
    period = tt_entry.period if tt_entry else None

    # Load active students belonging to the class section
    students = []
    if class_sec:
        students = db.query(Student).filter(
            Student.class_id == class_sec.id,
            Student.is_active == True,
            Student.is_deleted == False,
        ).order_by(Student.roll_number.asc()).all()

    # Load existing attendance records for this session
    attendance_records = db.query(AttendanceRecord).filter(
        AttendanceRecord.session_id == session_id
    ).all()
    attendance_map = {att.student_id: att for att in attendance_records}

    present_count = 0
    absent_count = 0
    od_count = 0
    uncertain_count = 0

    student_roster = []
    for st in students:
        att = attendance_map.get(st.id)
        att_status = att.status.value if att else "UNMARKED"
        if att_status == "PRESENT":
            present_count += 1
        elif att_status == "ABSENT":
            absent_count += 1
        elif att_status == "OD":
            od_count += 1
        elif att_status == "UNCERTAIN":
            uncertain_count += 1

        marker_name, marker_emp, marker_fid = resolve_attendance_marker(att, session, db) if att else (None, None, None)
        modifier_name = resolve_attendance_modifier(att, db) if att else None
        student_roster.append({
            "student_id": st.id,
            "roll_number": st.roll_number,
            "full_name": st.full_name,
            "email": st.email,
            "attendance_status": att_status,
            "confidence": att.confidence if att else None,
            "recognized_via": att.recognized_via.value if att else None,
            "marked_by_name": marker_name,
            "marked_by_employee_id": marker_emp,
            "marked_by_faculty_id": marker_fid,
            "last_modified_by_name": modifier_name,
            "last_modified_at": att.updated_at.isoformat() if att and att.updated_at else None,
            "marked_at": att.marked_at.isoformat() if att and att.marked_at else None
        })

    total_students = len(students)
    remaining_count = total_students - (present_count + absent_count + od_count + uncertain_count)

    return {
        "session_id": session.id,
        "date": session.date,
        "status": session.status.value,
        "faculty_id": session.faculty_id,
        "faculty_name": session.faculty.full_name if session.faculty else None,
        "submitted_by_faculty_id": session.submitted_by_faculty_id,
        "submitted_by_faculty_name": session.submitted_by_faculty.full_name if session.submitted_by_faculty else (session.faculty.full_name if session.faculty else None),
        "last_modified_by_user_id": session.last_modified_by_user_id,
        "last_modified_at": session.last_modified_at.isoformat() if session.last_modified_at else None,
        "subject_code": subject.code if subject else "N/A",
        "subject_name": subject.name if subject else "N/A",
        "class_name": class_sec.name if class_sec else "N/A",
        "period_name": period.name if period else "N/A",
        "start_time": period.start_time if period else "N/A",
        "end_time": period.end_time if period else "N/A",
        "start_timestamp": session.start_timestamp.isoformat() if session.start_timestamp else None,
        "end_timestamp": session.end_timestamp.isoformat() if session.end_timestamp else None,
        "summary": {
            "total_students": total_students,
            "present_count": present_count,
            "absent_count": absent_count,
            "od_count": od_count,
            "uncertain_count": uncertain_count,
            "remaining_count": max(0, remaining_count)
        },
        "roster": student_roster
    }

def record_manual_attendance(
    db: Session,
    session_id: int,
    student_id: int,
    status_val: AttendanceStatus,
    faculty_id: int
) -> AttendanceRecord:
    """
    Records or updates attendance for a student in an ACTIVE session.
    Enforces per-session deduplication (1 record per student per session).
    """
    session = db.query(ClassSession).filter(ClassSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    is_auth, reject_reason = is_faculty_authorized_for_session(db, session, faculty_id)
    if not is_auth:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=reject_reason or "You are not authorized to manage attendance for this timetable slot.")

    if session.status != SessionStatus.ACTIVE:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot mark attendance: Session is not ACTIVE")

    student = db.query(Student).filter(
        Student.id == student_id,
        Student.is_deleted == False,
    ).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")
    if not student.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot mark attendance for an inactive student")

    session_class_id = (
        session.timetable_entry.assignment.class_id
        if (session.timetable_entry and session.timetable_entry.assignment)
        else None
    )
    if session_class_id is not None and student.class_id != session_class_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Student {student.roll_number} is not enrolled in this session's class"
        )

    # Check for existing record in this session (Deduplication per session)
    existing_record = db.query(AttendanceRecord).filter(
        AttendanceRecord.session_id == session_id,
        AttendanceRecord.student_id == student_id
    ).first()

    faculty = db.query(Faculty).filter(Faculty.id == faculty_id).first()
    faculty_user_id = faculty.user_id if faculty else None
    now_utc = datetime.now(timezone.utc)

    if existing_record:
        old_status = existing_record.status.value if hasattr(existing_record.status, "value") else str(existing_record.status)
        new_status_str = status_val.value if hasattr(status_val, "value") else str(status_val)
        if old_status != new_status_str:
            audit = AttendanceAuditHistory(
                session_id=session_id,
                attendance_record_id=existing_record.id,
                student_id=student_id,
                action="STATUS_CHANGE",
                old_status=old_status,
                new_status=new_status_str,
                changed_by_user_id=faculty_user_id,
                changed_by_role="FACULTY",
                timestamp=now_utc
            )
            db.add(audit)
        existing_record.status = status_val
        existing_record.recognized_via = RecognitionSource.MANUAL
        existing_record.review_status = ReviewStatus.APPROVED
        existing_record.last_modified_by_user_id = faculty_user_id
        existing_record.updated_at = now_utc
        if not existing_record.marked_by_user_id:
            existing_record.marked_by_user_id = faculty_user_id
        record = existing_record
    else:
        new_status_str = status_val.value if hasattr(status_val, "value") else str(status_val)
        record = AttendanceRecord(
            session_id=session_id,
            student_id=student_id,
            status=status_val,
            confidence=100.0,
            recognized_via=RecognitionSource.MANUAL,
            review_status=ReviewStatus.APPROVED,
            marked_by_user_id=faculty_user_id,
            last_modified_by_user_id=faculty_user_id,
            marked_at=now_utc,
            updated_at=now_utc
        )
        db.add(record)
        db.flush()
        audit = AttendanceAuditHistory(
            session_id=session_id,
            attendance_record_id=record.id,
            student_id=student_id,
            action="INITIAL_SUBMISSION",
            old_status=None,
            new_status=new_status_str,
            changed_by_user_id=faculty_user_id,
            changed_by_role="FACULTY",
            timestamp=now_utc
        )
        db.add(audit)

    if not session.submitted_by_faculty_id:
        session.submitted_by_faculty_id = faculty_id
    if not session.first_submitted_at:
        session.first_submitted_at = now_utc
    session.last_modified_by_user_id = faculty_user_id
    session.last_modified_at = now_utc

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Concurrent attendance update detected for this student and session. Please retry."
        )
    db.refresh(record)
    return record

def complete_class_session(
    db: Session,
    session_id: int,
    faculty_id: int,
    force_empty: bool = False,
) -> ClassSession:
    """
    Transitions an ACTIVE session to COMPLETED status.
    Prevents further modifications by faculty.
    LOGIC-001: Blocks completing a session with 0 attendance records unless force_empty=True.
    """
    session = db.query(ClassSession).filter(ClassSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    is_auth, reject_reason = is_faculty_authorized_for_session(db, session, faculty_id)
    if not is_auth:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=reject_reason or "You are not authorized to manage attendance for this timetable slot.")

    if session.status != SessionStatus.ACTIVE:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Cannot complete session in state {session.status.value}")

    marked_count = db.query(AttendanceRecord).filter(AttendanceRecord.session_id == session_id).count()
    if marked_count == 0 and not force_empty:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot complete session with 0 marked attendance records. Mark attendance first or pass force_empty=true.",
        )

    session.status = SessionStatus.COMPLETED
    session.end_timestamp = datetime.now(timezone.utc)
    db.commit()
    db.refresh(session)
    return session

def admin_correct_attendance(
    db: Session,
    session_id: int,
    student_id: int,
    new_status: AttendanceStatus,
    reason: str,
    admin_user_id: int,
    od_reason: Optional[str] = None,
) -> AttendanceRecord:
    """
    Explicit administrative correction workflow for attendance records.
    Records an entry in AuditLog.
    """
    session = db.query(ClassSession).filter(ClassSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    student = db.query(Student).filter(
        Student.id == student_id,
        Student.is_deleted == False,
    ).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    session_class_id = (
        session.timetable_entry.assignment.class_id
        if (session.timetable_entry and session.timetable_entry.assignment)
        else None
    )
    if session_class_id is not None and student.class_id != session_class_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Student {student.roll_number} does not belong to this session's class"
        )

    record = db.query(AttendanceRecord).filter(
        AttendanceRecord.session_id == session_id,
        AttendanceRecord.student_id == student_id
    ).first()

    old_status_str = record.status.value if record else "UNMARKED"
    effective_od_reason = od_reason if od_reason is not None else (reason if new_status == AttendanceStatus.OD else None)

    now_utc = datetime.now(timezone.utc)
    if record:
        record.status = new_status
        if new_status == AttendanceStatus.OD:
            record.od_reason = effective_od_reason
        elif od_reason is not None:
            record.od_reason = od_reason
        record.last_modified_by_user_id = admin_user_id
        record.updated_at = now_utc
        if not record.marked_by_user_id:
            record.marked_by_user_id = admin_user_id
    else:
        record = AttendanceRecord(
            session_id=session_id,
            student_id=student_id,
            status=new_status,
            od_reason=effective_od_reason,
            confidence=100.0,
            recognized_via=RecognitionSource.MANUAL,
            review_status=ReviewStatus.APPROVED,
            marked_by_user_id=admin_user_id,
            last_modified_by_user_id=admin_user_id,
            marked_at=now_utc,
            updated_at=now_utc
        )
        db.add(record)
        db.flush()

    # Log to AttendanceAuditHistory
    audit_hist = AttendanceAuditHistory(
        session_id=session_id,
        attendance_record_id=record.id,
        student_id=student_id,
        action="ADMIN_CORRECTION",
        old_status=old_status_str,
        new_status=new_status.value if hasattr(new_status, "value") else str(new_status),
        changed_by_user_id=admin_user_id,
        changed_by_role="ADMIN",
        reason=reason,
        timestamp=now_utc
    )
    db.add(audit_hist)

    session.last_modified_by_user_id = admin_user_id
    session.last_modified_at = now_utc

    # Log to AuditLog
    audit_entry = AuditLog(
        user_id=admin_user_id,
        action="ADMIN_ATTENDANCE_CORRECTION",
        details=f"Admin corrected attendance for Session #{session_id}, Student '{student.full_name}' ({student.roll_number}): {old_status_str} -> {new_status.value}. Reason: {reason}"
    )
    db.add(audit_entry)

    db.commit()
    db.refresh(record)

    try:
        if old_status_str and old_status_str != "UNMARKED" and old_status_str != new_status.value:
            NotificationService.send_attendance_status_change_notification(
                db=db,
                record=record,
                old_status=old_status_str,
                new_status=new_status,
                actor_name="Administrator",
            )
        elif old_status_str != new_status.value:
            NotificationService.send_attendance_marking_notifications(
                db=db,
                session_id=session_id,
                records_data=[{
                    "student_id": student_id,
                    "status": new_status.value,
                    "od_reason": reason if new_status == AttendanceStatus.OD else None,
                }],
            )
    except Exception as e:
        logger.error(f"Failed to send admin attendance correction notification: {e}", exc_info=True)

    return record


def get_faculty_available_attendance_periods(
    db: Session,
    faculty_id: int,
    dt: Optional[datetime] = None
) -> Dict[str, Any]:
    """
    Evaluates attendance availability for the faculty attendance-entry window:
    - TODAY: available periods (now_local >= scheduled period start_time)
    - YESTERDAY: all scheduled periods
    Strictly uses Asia/Kolkata local time.
    """
    if dt is None:
        dt = get_ist_now()

    today_date = dt.date()
    today_date_str = today_date.strftime("%Y-%m-%d")
    today_day = dt.strftime("%A")
    current_time_str = dt.strftime("%H:%M")

    yesterday_date = today_date - timedelta(days=1)
    yesterday_date_str = yesterday_date.strftime("%Y-%m-%d")
    yesterday_day = yesterday_date.strftime("%A")

    def _fetch_entries_for_day(day_name: str) -> List[TimetableEntry]:
        auth_assignment_ids = db.query(assignment_authorized_faculty.c.assignment_id).filter(
            assignment_authorized_faculty.c.faculty_id == faculty_id
        )
        return (
            db.query(TimetableEntry)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .join(Period, TimetableEntry.period_id == Period.id)
            .join(Subject, FacultyAssignment.subject_id == Subject.id)
            .join(ClassSection, FacultyAssignment.class_id == ClassSection.id)
            .filter(
                or_(
                    FacultyAssignment.faculty_id == faculty_id,
                    FacultyAssignment.id.in_(auth_assignment_ids)
                ),
                TimetableEntry.day_of_week == day_name
            )
            .order_by(Period.period_number.asc())
            .all()
        )

    def _get_entry_status(entry: TimetableEntry, date_str: str, is_yesterday: bool) -> Dict[str, Any]:
        session = db.query(ClassSession).filter(
            ClassSession.timetable_entry_id == entry.id,
            ClassSession.date == date_str
        ).first()

        session_id = session.id if session else None
        has_records = False
        if session:
            has_records = db.query(AttendanceRecord).filter(
                AttendanceRecord.session_id == session.id
            ).count() > 0

        start = entry.period.start_time
        end = entry.period.end_time

        # Check holiday exemption
        from app.services.holiday_service import HolidayService
        class_dept = _resolve_assignment_department(db, entry.assignment)
        is_holiday, holiday = HolidayService.is_slot_holiday_exempt(
            db=db,
            date_str=date_str,
            department=class_dept,
            period_number=entry.period.period_number if entry.period else None,
        )

        if is_holiday:
            status_str = 'HOLIDAY_EXEMPT'
            can_mark = False
            lock_reason = f'Holiday Declared: {holiday.title} (Attendance Exempt)'
        elif is_yesterday:
            if has_records or (session and session.status == SessionStatus.COMPLETED):
                status_str = "ALREADY_MARKED"
                can_mark = False
                lock_reason = "Attendance has already been recorded for this period."
            else:
                status_str = "AVAILABLE"
                can_mark = True
                lock_reason = None
        else:
            if current_time_str >= start:
                if has_records or (session and session.status == SessionStatus.COMPLETED):
                    status_str = "ALREADY_MARKED"
                    can_mark = False
                    lock_reason = "Attendance has already been recorded for this period."
                else:
                    status_str = "AVAILABLE"
                    can_mark = True
                    lock_reason = None
            else:
                status_str = "LOCKED"
                can_mark = False
                lock_reason = f"Attendance opens at {format_time_12h(start)}"

        return {
            "timetable_entry_id": entry.id,
            "period_id": entry.period.id,
            "period_number": entry.period.period_number,
            "period_name": entry.period.name,
            "start_time": start,
            "end_time": end,
            "subject_code": entry.assignment.subject.code,
            "subject_name": entry.assignment.subject.name,
            "class_id": entry.assignment.class_section.id,
            "class_name": entry.assignment.class_section.name,
            "date": date_str,
            "day_of_week": entry.day_of_week,
            "faculty_name": entry.assignment.display_faculty_name,
            "status": status_str,
            "can_mark": can_mark,
            "lock_reason": lock_reason,
            "session_id": session_id
        }

    today_entries = _fetch_entries_for_day(today_day)
    yesterday_entries = _fetch_entries_for_day(yesterday_day)

    today_periods = [_get_entry_status(e, today_date_str, is_yesterday=False) for e in today_entries]
    yesterday_periods = [_get_entry_status(e, yesterday_date_str, is_yesterday=True) for e in yesterday_entries]

    # Process confirmed substitutions for today and yesterday
    for target_date_str, target_day_name, p_list, is_yest in [
        (today_date_str, today_day, today_periods, False),
        (yesterday_date_str, yesterday_day, yesterday_periods, True)
    ]:
        # A. Slots where faculty was absent and substituted out
        absent_subs = (
            db.query(FacultySubstitution)
            .filter(
                FacultySubstitution.date == target_date_str,
                FacultySubstitution.absent_faculty_id == faculty_id,
                FacultySubstitution.status == SubstitutionStatus.CONFIRMED
            )
            .all()
        )
        for s in absent_subs:
            sub_fac_name = s.substitute_faculty.full_name if s.substitute_faculty else "Assigned substitute"
            for p in p_list:
                if (p.get("timetable_entry_id") == s.timetable_entry_id) or (p.get("period_id") == s.period_id and p.get("class_id") == s.class_id):
                    p["can_mark"] = False
                    p["status"] = "SUBSTITUTED_OUT"
                    p["lock_reason"] = f"Class substituted by {sub_fac_name}."
                    p["is_substituted_out"] = True
                    p["substitute_faculty_name"] = sub_fac_name
                    p["substitution_id"] = s.id

        # B. Slots where faculty is serving as substitute duty
        duty_subs = (
            db.query(FacultySubstitution)
            .filter(
                FacultySubstitution.date == target_date_str,
                FacultySubstitution.substitute_faculty_id == faculty_id,
                FacultySubstitution.status == SubstitutionStatus.CONFIRMED
            )
            .all()
        )
        for s in duty_subs:
            # Find matching TimetableEntry
            te = None
            if s.timetable_entry_id:
                te = db.query(TimetableEntry).filter(TimetableEntry.id == s.timetable_entry_id).first()
            if not te:
                te = (
                    db.query(TimetableEntry)
                    .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
                    .filter(
                        func.lower(TimetableEntry.day_of_week) == target_day_name.lower(),
                        TimetableEntry.period_id == s.period_id,
                        FacultyAssignment.class_id == s.class_id
                    )
                    .first()
                )
            if te:
                # Avoid duplicating if already present
                if not any(p.get("timetable_entry_id") == te.id for p in p_list):
                    entry_dict = _get_entry_status(te, target_date_str, is_yesterday=is_yest)
                    orig_name = s.absent_faculty.full_name if s.absent_faculty else "Scheduled Faculty"
                    sub_name = s.substitute_faculty.full_name if s.substitute_faculty else "Substitute"
                    entry_dict["is_substitute_duty"] = True
                    entry_dict["original_faculty_name"] = orig_name
                    entry_dict["substitute_faculty_name"] = sub_name
                    entry_dict["faculty_name"] = f"{sub_name} (Substitute for {orig_name})"
                    entry_dict["substitution_id"] = s.id
                    p_list.append(entry_dict)

        # Sort list by period_number
        p_list.sort(key=lambda x: x.get("period_number", 0))

    return {
        "today_date": today_date_str,
        "today_day": today_day,
        "yesterday_date": yesterday_date_str,
        "yesterday_day": yesterday_day,
        "current_time": current_time_str,
        "today_periods": today_periods,
        "yesterday_periods": yesterday_periods
    }


def get_faculty_periods_for_date(
    db: Session,
    faculty_id: int,
    date_str: str,
    dt: Optional[datetime] = None
) -> Dict[str, Any]:
    """
    Returns available timetable periods for a specific past or current date for authorized faculty.
    Strictly forbids future dates.
    Calculates completed/available/locked status based on date and time.
    """
    if dt is None:
        dt = get_ist_now()

    today_date = dt.date()
    today_date_str = today_date.strftime("%Y-%m-%d")
    current_time_str = dt.strftime("%H:%M")

    try:
        req_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Expected YYYY-MM-DD."
        )

    if req_date > today_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot mark attendance for future dates."
        )

    is_today = (date_str == today_date_str)
    day_name = req_date.strftime("%A")

    auth_assignment_ids = db.query(assignment_authorized_faculty.c.assignment_id).filter(
        assignment_authorized_faculty.c.faculty_id == faculty_id
    )
    entries = (
        db.query(TimetableEntry)
        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
        .join(Period, TimetableEntry.period_id == Period.id)
        .join(Subject, FacultyAssignment.subject_id == Subject.id)
        .join(ClassSection, FacultyAssignment.class_id == ClassSection.id)
        .filter(
            or_(
                FacultyAssignment.faculty_id == faculty_id,
                FacultyAssignment.id.in_(auth_assignment_ids)
            ),
            func.lower(TimetableEntry.day_of_week) == day_name.lower()
        )
        .order_by(Period.period_number.asc())
        .all()
    )

    # Fetch confirmed substitutions for requested date
    absent_subs = (
        db.query(FacultySubstitution)
        .filter(
            FacultySubstitution.date == date_str,
            FacultySubstitution.absent_faculty_id == faculty_id,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED
        )
        .all()
    )
    absent_entry_ids = {s.timetable_entry_id for s in absent_subs if s.timetable_entry_id}

    duty_subs = (
        db.query(FacultySubstitution)
        .filter(
            FacultySubstitution.date == date_str,
            FacultySubstitution.substitute_faculty_id == faculty_id,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED
        )
        .all()
    )

    periods = []
    for entry in entries:
        session = db.query(ClassSession).filter(
            ClassSession.timetable_entry_id == entry.id,
            ClassSession.date == date_str
        ).first()

        session_id = session.id if session else None
        has_records = False
        if session:
            has_records = db.query(AttendanceRecord).filter(
                AttendanceRecord.session_id == session.id
            ).count() > 0

        start = entry.period.start_time
        end = entry.period.end_time

        from app.services.holiday_service import HolidayService
        class_dept = _resolve_assignment_department(db, entry.assignment)
        is_holiday, holiday = HolidayService.is_slot_holiday_exempt(
            db=db,
            date_str=date_str,
            department=class_dept,
            period_number=entry.period.period_number if entry.period else None,
        )

        if is_holiday:
            status_str = 'HOLIDAY_EXEMPT'
            can_mark = False
            lock_reason = f'Holiday Declared: {holiday.title} (Attendance Exempt)'
        elif entry.id in absent_entry_ids:
            status_str = "SUBSTITUTED"
            can_mark = False
            lock_reason = "This period has been substituted to another faculty member."
        elif not is_today:
            if has_records or (session and session.status == SessionStatus.COMPLETED):
                status_str = "ALREADY_MARKED"
                can_mark = True
                lock_reason = None
            else:
                status_str = "AVAILABLE"
                can_mark = True
                lock_reason = None
        else:
            if current_time_str >= start:
                if has_records or (session and session.status == SessionStatus.COMPLETED):
                    status_str = "ALREADY_MARKED"
                    can_mark = True
                    lock_reason = None
                else:
                    status_str = "AVAILABLE"
                    can_mark = True
                    lock_reason = None
            else:
                status_str = "LOCKED"
                can_mark = False
                lock_reason = f"Attendance opens at {format_time_12h(start)}"

        periods.append({
            "timetable_entry_id": entry.id,
            "period_id": entry.period.id,
            "period_number": entry.period.period_number,
            "period_name": entry.period.name,
            "start_time": start,
            "end_time": end,
            "subject_code": entry.assignment.subject.code,
            "subject_name": entry.assignment.subject.name,
            "class_id": entry.assignment.class_section.id,
            "class_name": entry.assignment.class_section.name,
            "date": date_str,
            "day_of_week": entry.day_of_week,
            "faculty_name": entry.assignment.display_faculty_name,
            "status": status_str,
            "can_mark": can_mark,
            "lock_reason": lock_reason,
            "session_id": session_id
        })

    # Add substitute duties for this date
    for s in duty_subs:
        te = None
        if s.timetable_entry_id:
            te = db.query(TimetableEntry).filter(TimetableEntry.id == s.timetable_entry_id).first()
        if not te:
            te = (
                db.query(TimetableEntry)
                .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
                .filter(
                    func.lower(TimetableEntry.day_of_week) == day_name.lower(),
                    TimetableEntry.period_id == s.period_id,
                    FacultyAssignment.class_id == s.class_id
                )
                .first()
            )
        if te and not any(p.get("timetable_entry_id") == te.id for p in periods):
            session = db.query(ClassSession).filter(
                ClassSession.timetable_entry_id == te.id,
                ClassSession.date == date_str
            ).first()
            session_id = session.id if session else None
            has_records = False
            if session:
                has_records = db.query(AttendanceRecord).filter(
                    AttendanceRecord.session_id == session.id
                ).count() > 0

            start = te.period.start_time
            end = te.period.end_time
            from app.services.holiday_service import HolidayService
            class_dept = _resolve_assignment_department(db, te.assignment)
            is_holiday, holiday = HolidayService.is_slot_holiday_exempt(
                db=db,
                date_str=date_str,
                department=class_dept,
                period_number=te.period.period_number if te.period else None,
            )
            if is_holiday:
                can_mark = False
                status_str = 'HOLIDAY_EXEMPT'
                lock_reason = f'Holiday Declared: {holiday.title} (Attendance Exempt)'
            elif not is_today:
                can_mark = True
                status_str = "ALREADY_MARKED" if (has_records or (session and session.status == SessionStatus.COMPLETED)) else "AVAILABLE"
                lock_reason = None
            else:
                if current_time_str >= start:
                    can_mark = True
                    status_str = "ALREADY_MARKED" if (has_records or (session and session.status == SessionStatus.COMPLETED)) else "AVAILABLE"
                    lock_reason = None
                else:
                    can_mark = False
                    status_str = "LOCKED"
                    lock_reason = f"Attendance opens at {format_time_12h(start)}"

            orig_name = s.absent_faculty.full_name if s.absent_faculty else "Scheduled Faculty"
            sub_name = s.substitute_faculty.full_name if s.substitute_faculty else "Substitute"
            periods.append({
                "timetable_entry_id": te.id,
                "period_id": te.period.id,
                "period_number": te.period.period_number,
                "period_name": te.period.name,
                "start_time": start,
                "end_time": end,
                "subject_code": te.assignment.subject.code,
                "subject_name": te.assignment.subject.name,
                "class_id": te.assignment.class_section.id,
                "class_name": te.assignment.class_section.name,
                "date": date_str,
                "day_of_week": te.day_of_week,
                "faculty_name": f"{sub_name} (Substitute for {orig_name})",
                "status": status_str,
                "can_mark": can_mark,
                "lock_reason": lock_reason,
                "session_id": session_id,
                "is_substitute_duty": True,
                "original_faculty_name": orig_name,
                "substitute_faculty_name": sub_name,
                "substitution_id": s.id
            })

    periods.sort(key=lambda x: x.get("period_number", 0))

    return {
        "date": date_str,
        "day_of_week": day_name,
        "is_today": is_today,
        "periods": periods
    }



def get_faculty_attendance_roster(
    db: Session,
    faculty_id: int,
    timetable_entry_id: int,
    date_str: str,
    dt: Optional[datetime] = None,
    is_admin: bool = False,
) -> Dict[str, Any]:
    """
    Validates eligibility and returns the student roster for marking attendance.
    Strictly enforces:
    - Date must be today or yesterday
    - Day of week must match timetable entry
    - Authenticated faculty must be authorized
    - Today's period must have ended
    """
    if dt is None:
        dt = get_ist_now()

    today_date = dt.date()
    today_date_str = today_date.strftime("%Y-%m-%d")
    yesterday_date = today_date - timedelta(days=1)
    yesterday_date_str = yesterday_date.strftime("%Y-%m-%d")

    # 1. Validate date window
    try:
        req_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Expected YYYY-MM-DD."
        )

    if req_date > today_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot mark attendance for future dates."
        )

    # 2. Validate timetable entry exists
    entry = db.query(TimetableEntry).filter(TimetableEntry.id == timetable_entry_id).first()
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Timetable slot not found."
        )

    # 3. Validate day of week match
    req_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    req_day_name = req_date.strftime("%A")
    if entry.day_of_week.lower() != req_day_name.lower():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Timetable slot #{timetable_entry_id} is scheduled for {entry.day_of_week}, which does not match date {date_str} ({req_day_name})."
        )

    # 4. Validate faculty authorization (Admin bypasses slot ownership check)
    if not is_admin:
        is_auth, reject_reason = is_faculty_authorized_for_timetable_slot(db, entry, date_str, faculty_id)
        if not is_auth:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=reject_reason or "You are not authorized to mark attendance for this class."
            )

    is_exempt, holiday_msg = _check_slot_holiday_exemption(db, date_str, entry.assignment, entry.period)
    if is_exempt:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=holiday_msg or "Cannot submit attendance on a declared holiday."
        )

    # 5. If date is today, validate period has started
    current_time_str = dt.strftime("%H:%M")
    if date_str == today_date_str:
        if current_time_str < entry.period.start_time:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Attendance isn't open yet. This period starts at {format_time_12h(entry.period.start_time)}."
            )

    # 6. Check existing session and records
    session = db.query(ClassSession).filter(
        ClassSession.timetable_entry_id == entry.id,
        ClassSession.date == date_str,
        ClassSession.status != SessionStatus.CANCELLED,
    ).first()

    attendance_map = {}
    already_marked = False
    session_id = None
    if session:
        session_id = session.id
        records = db.query(AttendanceRecord).filter(AttendanceRecord.session_id == session.id).all()
        if records:
            already_marked = True
            attendance_map = {r.student_id: r for r in records}

    # 7. Load students for the class
    class_sec = entry.assignment.class_section
    students = (
        db.query(Student)
        .filter(Student.class_id == class_sec.id, Student.is_active == True, Student.is_deleted == False)
        .order_by(Student.roll_number.asc())
        .all()
    )

    roster = []
    for s in students:
        rec = attendance_map.get(s.id)
        roster.append({
            "student_id": s.id,
            "roll_number": s.roll_number,
            "full_name": s.full_name,
            "email": s.email,
            "attendance_status": rec.status.value if rec else "UNMARKED",
            "od_reason": rec.od_reason if rec else None
        })

    # Check substitution info for roster header
    sub = get_confirmed_substitution_for_slot(db, entry.id, date_str, entry.period_id, class_sec.id)
    fac_display_name = entry.assignment.display_faculty_name
    is_sub_duty = False
    orig_fac = None
    sub_fac = None
    sub_id = None
    if sub:
        is_sub_duty = (sub.substitute_faculty_id == faculty_id)
        orig_fac = sub.absent_faculty.full_name if sub.absent_faculty else None
        sub_fac = sub.substitute_faculty.full_name if sub.substitute_faculty else None
        sub_id = sub.id
        if is_sub_duty:
            fac_display_name = f"{sub_fac} (Substitute for {orig_fac})"

    return {
        "timetable_entry_id": entry.id,
        "date": date_str,
        "day_of_week": entry.day_of_week,
        "period_id": entry.period.id,
        "period_number": entry.period.period_number,
        "period_name": entry.period.name,
        "start_time": entry.period.start_time,
        "end_time": entry.period.end_time,
        "subject_code": entry.assignment.subject.code,
        "subject_name": entry.assignment.subject.name,
        "class_id": class_sec.id,
        "class_name": class_sec.name,
        "faculty_name": fac_display_name,
        "status": "ALREADY_MARKED" if already_marked else "AVAILABLE",
        "can_mark": True,
        "lock_reason": None,
        "session_id": session_id,
        "already_marked": already_marked,
        "roster": roster,
        "is_substitute_duty": is_sub_duty,
        "original_faculty_name": orig_fac,
        "substitute_faculty_name": sub_fac,
        "substitution_id": sub_id
    }


def submit_faculty_attendance(
    db: Session,
    faculty_id: int,
    user_id: int,
    timetable_entry_id: int,
    date_str: str,
    records: List[Any],
    dt: Optional[datetime] = None,
    is_admin: bool = False,
) -> Dict[str, Any]:
    """
    Submits attendance for a completed timetable period.
    Strictly verifies:
    - Date window (today or yesterday)
    - Timetable day of week
    - Faculty authorization
    - Period start time (for today)
    - Student enrollment
    Creates or reuses ClassSession with exact class date.
    Deduplicates attendance records and creates an AuditLog.
    """
    if dt is None:
        dt = get_ist_now()

    today_date = dt.date()
    today_date_str = today_date.strftime("%Y-%m-%d")
    yesterday_date = today_date - timedelta(days=1)
    yesterday_date_str = yesterday_date.strftime("%Y-%m-%d")

    # 1. Validate date window strictly
    try:
        req_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Expected YYYY-MM-DD."
        )

    if req_date > today_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot mark attendance for future dates."
        )

    # 2. Validate timetable entry exists
    entry = db.query(TimetableEntry).filter(TimetableEntry.id == timetable_entry_id).first()
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Timetable slot not found."
        )

    # 3. Validate day of week
    req_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    req_day_name = req_date.strftime("%A")
    if entry.day_of_week.lower() != req_day_name.lower():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Timetable slot #{timetable_entry_id} is scheduled for {entry.day_of_week}, which does not match date {date_str} ({req_day_name})."
        )

    # 4. Validate faculty authorization (Admin bypasses slot ownership check)
    if not is_admin:
        is_auth, reject_reason = is_faculty_authorized_for_timetable_slot(db, entry, date_str, faculty_id)
        if not is_auth:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=reject_reason or "You are not authorized to mark attendance for this class."
            )

    is_exempt, holiday_msg = _check_slot_holiday_exemption(db, date_str, entry.assignment, entry.period)
    if is_exempt:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=holiday_msg or "Cannot submit attendance on a declared holiday."
        )

    # 5. If date is today, re-validate period start time
    current_time_str = dt.strftime("%H:%M")
    if date_str == today_date_str:
        if current_time_str < entry.period.start_time:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Attendance isn't open yet. This period starts at {format_time_12h(entry.period.start_time)}."
            )

    # 6. Validate all student IDs belong to the class
    class_id = entry.assignment.class_id
    valid_student_ids = {
        s.id for s in db.query(Student.id).filter(
            Student.class_id == class_id,
            Student.is_active == True,
            Student.is_deleted == False,
        ).all()
    }
    for r in records:
        sid = r.get("student_id") if isinstance(r, dict) else r.student_id
        if sid not in valid_student_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Student ID {sid} is not enrolled in this class."
            )

    # 7. Find or create ClassSession
    existing_session = db.query(ClassSession).filter(
        ClassSession.timetable_entry_id == entry.id,
        ClassSession.date == date_str,
        ClassSession.status != SessionStatus.CANCELLED,
    ).first()

    sched_faculty_id = entry.assignment.faculty_id if (entry.assignment and entry.assignment.faculty_id) else faculty_id
    existing_record_count = 0
    if existing_session:
        session = existing_session
        session.status = SessionStatus.COMPLETED
        session.end_timestamp = datetime.now(timezone.utc)
        session.submitted_by_faculty_id = faculty_id
        session.last_modified_by_user_id = user_id
        if sched_faculty_id:
            session.faculty_id = sched_faculty_id
        existing_record_count = db.query(AttendanceRecord).filter(
            AttendanceRecord.session_id == session.id
        ).count()
    else:
        session = ClassSession(
            timetable_entry_id=entry.id,
            faculty_id=sched_faculty_id,
            submitted_by_faculty_id=faculty_id,
            date=date_str,
            status=SessionStatus.COMPLETED,
            start_timestamp=datetime.now(timezone.utc),
            end_timestamp=datetime.now(timezone.utc),
            last_modified_by_user_id=user_id
        )
        db.add(session)
        db.flush()

    # 8. Upsert attendance records to prevent duplicates
    now_utc = datetime.now(timezone.utc)
    for r in records:
        sid = r.get("student_id") if isinstance(r, dict) else r.student_id
        st_val = r.get("status") if isinstance(r, dict) else r.status
        od_r = r.get("od_reason") if isinstance(r, dict) else getattr(r, "od_reason", None)

        if isinstance(st_val, str):
            st_val = AttendanceStatus(st_val)

        source = RecognitionSource.OD_OVERRIDE if st_val == AttendanceStatus.OD else RecognitionSource.MANUAL

        existing_record = db.query(AttendanceRecord).filter(
            AttendanceRecord.session_id == session.id,
            AttendanceRecord.student_id == sid
        ).first()

        if existing_record:
            old_status = existing_record.status.value if hasattr(existing_record.status, "value") else str(existing_record.status)
            new_status_str = st_val.value if hasattr(st_val, "value") else str(st_val)
            if old_status != new_status_str:
                audit = AttendanceAuditHistory(
                    session_id=session.id,
                    attendance_record_id=existing_record.id,
                    student_id=sid,
                    action="STATUS_CHANGE",
                    old_status=old_status,
                    new_status=new_status_str,
                    changed_by_user_id=user_id,
                    changed_by_role="FACULTY",
                    timestamp=now_utc
                )
                db.add(audit)
            existing_record.status = st_val
            existing_record.od_reason = od_r
            existing_record.recognized_via = source
            existing_record.review_status = ReviewStatus.APPROVED
            # Preserve original marker
            if not existing_record.marked_by_user_id:
                existing_record.marked_by_user_id = user_id
            existing_record.last_modified_by_user_id = user_id
            existing_record.updated_at = now_utc
        else:
            new_status_str = st_val.value if hasattr(st_val, "value") else str(st_val)
            rec = AttendanceRecord(
                session_id=session.id,
                student_id=sid,
                status=st_val,
                confidence=100.0,
                recognized_via=source,
                review_status=ReviewStatus.APPROVED,
                od_reason=od_r,
                marked_by_user_id=user_id,
                last_modified_by_user_id=user_id,
                marked_at=now_utc,
                updated_at=now_utc
            )
            db.add(rec)
            db.flush()
            audit = AttendanceAuditHistory(
                session_id=session.id,
                attendance_record_id=rec.id,
                student_id=sid,
                action="INITIAL_SUBMISSION",
                old_status=None,
                new_status=new_status_str,
                changed_by_user_id=user_id,
                changed_by_role="FACULTY",
                timestamp=now_utc
            )
            db.add(audit)

    if not session.submitted_by_faculty_id:
        session.submitted_by_faculty_id = faculty_id
    if not session.first_submitted_at:
        session.first_submitted_at = now_utc
    session.last_modified_by_user_id = user_id
    session.last_modified_at = now_utc

    # 9. Audit Logging
    audit_action = "FACULTY_ATTENDANCE_CORRECTED" if existing_record_count > 0 else "FACULTY_ATTENDANCE_SUBMITTED"
    audit_log = AuditLog(
        user_id=user_id,
        action=audit_action,
        target=f"ClassSession #{session.id}",
        details=(
            f"Faculty ID {faculty_id} submitted attendance for Session #{session.id} "
            f"(TT #{entry.id}, {entry.assignment.subject.code}, {entry.assignment.class_section.name}, "
            f"{date_str} P{entry.period.period_number}): {len(records)} students recorded."
        ),
        timestamp=now_utc
    )
    db.add(audit_log)
    db.commit()
    db.refresh(session)
    sync_bus.publish(entity="attendance", action="SUBMIT", session_id=session.id, class_id=class_id)

    try:
        NotificationService.send_attendance_marking_notifications(
            db=db,
            session_id=session.id,
            records_data=records,
            faculty_id=faculty_id,
            acting_user_id=user_id,
        )
    except Exception as e:
        logger.error(f"Failed to send faculty attendance notifications: {e}", exc_info=True)

    return {
        "message": "Attendance submitted successfully.",
        "session_id": session.id,
        "date": session.date,
        "period_number": entry.period.period_number,
        "records_count": len(records),
        "status": session.status.value
    }


def get_class_advisor_available_periods(
    db: Session,
    faculty_id: int,
    dt: Optional[datetime] = None
) -> Dict[str, Any]:
    """
    Evaluates periods for the Class Advisor's assigned class:
    - TODAY: completed or active periods (current_time >= period start_time)
    - YESTERDAY: all scheduled periods
    - Institutional Lunch Break (12:50 - 13:40): strictly excluded from attendance slots.
    """
    if dt is None:
        dt = get_ist_now()

    today_date = dt.date()
    today_date_str = today_date.strftime("%Y-%m-%d")
    today_day = dt.strftime("%A")
    current_time_str = dt.strftime("%H:%M")

    yesterday_date = today_date - timedelta(days=1)
    yesterday_date_str = yesterday_date.strftime("%Y-%m-%d")
    yesterday_day = yesterday_date.strftime("%A")

    # Find class section where this faculty is class advisor
    class_sec = db.query(ClassSection).filter(ClassSection.class_advisor_id == faculty_id).first()
    if not class_sec:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not assigned as a Class Advisor for any active class."
        )

    def _fetch_entries(day_name: str) -> List[TimetableEntry]:
        return (
            db.query(TimetableEntry)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .join(Period, TimetableEntry.period_id == Period.id)
            .filter(
                FacultyAssignment.class_id == class_sec.id,
                func.lower(TimetableEntry.day_of_week) == day_name.lower()
            )
            .order_by(Period.period_number.asc())
            .all()
        )

    def _get_entry_status(entry: TimetableEntry, date_str: str, is_yesterday: bool) -> Dict[str, Any]:
        session = db.query(ClassSession).filter(
            ClassSession.timetable_entry_id == entry.id,
            ClassSession.date == date_str
        ).first()

        session_id = session.id if session else None
        has_records = False
        record_count = 0
        if session:
            records = db.query(AttendanceRecord).filter(AttendanceRecord.session_id == session.id).all()
            record_count = len(records)
            has_records = record_count > 0

        start = entry.period.start_time
        end = entry.period.end_time
        period_num = entry.period.period_number
        is_morning = period_num in (1, 2, 3, 4)
        session_type = "MORNING" if is_morning else "AFTERNOON"

        is_holiday, holiday_msg = _check_slot_holiday_exemption(db, date_str, entry.assignment, entry.period)
        if is_holiday:
            status_str = "HOLIDAY_EXEMPT"
            can_mark = False
            lock_reason = holiday_msg
        elif is_yesterday:
            if has_records:
                status_str = "ALREADY_MARKED"
                can_mark = True
                lock_reason = None
            else:
                status_str = "AVAILABLE"
                can_mark = True
                lock_reason = None
        else:
            if current_time_str >= start:
                if has_records:
                    status_str = "ALREADY_MARKED"
                    can_mark = True
                    lock_reason = None
                else:
                    status_str = "AVAILABLE"
                    can_mark = True
                    lock_reason = None
            else:
                status_str = "LOCKED"
                can_mark = False
                lock_reason = f"Attendance opens at {format_time_12h(start)}"

        subject_fac_name = entry.assignment.display_faculty_name if entry.assignment else "Unassigned"

        return {
            "timetable_entry_id": entry.id,
            "period_id": entry.period.id,
            "period_number": period_num,
            "period_name": entry.period.name,
            "start_time": start,
            "end_time": end,
            "session_type": session_type,
            "subject_code": entry.assignment.subject.code if entry.assignment and entry.assignment.subject else "N/A",
            "subject_name": entry.assignment.subject.name if entry.assignment and entry.assignment.subject else "N/A",
            "class_id": class_sec.id,
            "class_name": class_sec.name,
            "date": date_str,
            "day_of_week": entry.day_of_week,
            "subject_faculty_name": subject_fac_name,
            "status": status_str,
            "can_mark": can_mark,
            "lock_reason": lock_reason,
            "session_id": session_id,
            "record_count": record_count
        }

    today_entries = _fetch_entries(today_day)
    yesterday_entries = _fetch_entries(yesterday_day)

    today_periods = [_get_entry_status(e, today_date_str, is_yesterday=False) for e in today_entries]
    yesterday_periods = [_get_entry_status(e, yesterday_date_str, is_yesterday=True) for e in yesterday_entries]

    return {
        "is_class_advisor": True,
        "advised_class": {
            "id": class_sec.id,
            "name": class_sec.name,
            "academic_year": class_sec.academic_year,
            "grade_level": class_sec.grade_level,
        },
        "today_date": today_date_str,
        "today_day": today_day,
        "yesterday_date": yesterday_date_str,
        "yesterday_day": yesterday_day,
        "current_time": current_time_str,
        "day_end_time": "16:10",
        "today_periods": today_periods,
        "yesterday_periods": yesterday_periods,
        "lunch_break": {
            "start_time": "12:50",
            "end_time": "13:40",
            "label": "Lunch Break (12:50 PM - 01:40 PM)",
            "note": "Institutional break — strictly excluded from attendance marking and calculations."
        }
    }


def get_class_advisor_periods_for_date(
    db: Session,
    faculty_id: int,
    date_str: str,
    dt: Optional[datetime] = None
) -> Dict[str, Any]:
    """
    Returns timetable periods for the Class Advisor's advised class on any past or current date.
    Strictly forbids future dates.
    Institutional Lunch Break (12:50 - 13:40) is metadata-indicated and excluded from periods.
    """
    if dt is None:
        dt = get_ist_now()

    today_date = dt.date()
    today_date_str = today_date.strftime("%Y-%m-%d")
    current_time_str = dt.strftime("%H:%M")

    try:
        req_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Expected YYYY-MM-DD."
        )

    if req_date > today_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot mark attendance for future dates."
        )

    is_today = (date_str == today_date_str)
    day_name = req_date.strftime("%A")

    class_sec = db.query(ClassSection).filter(ClassSection.class_advisor_id == faculty_id).first()
    if not class_sec:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not assigned as a Class Advisor for any active class."
        )

    entries = (
        db.query(TimetableEntry)
        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
        .join(Period, TimetableEntry.period_id == Period.id)
        .filter(
            FacultyAssignment.class_id == class_sec.id,
            func.lower(TimetableEntry.day_of_week) == day_name.lower()
        )
        .order_by(Period.period_number.asc())
        .all()
    )

    periods = []
    for entry in entries:
        session = db.query(ClassSession).filter(
            ClassSession.timetable_entry_id == entry.id,
            ClassSession.date == date_str
        ).first()

        session_id = session.id if session else None
        has_records = False
        record_count = 0
        if session:
            records = db.query(AttendanceRecord).filter(AttendanceRecord.session_id == session.id).all()
            record_count = len(records)
            has_records = record_count > 0

        start = entry.period.start_time
        end = entry.period.end_time
        period_num = entry.period.period_number
        is_morning = period_num in (1, 2, 3, 4)
        session_type = "MORNING" if is_morning else "AFTERNOON"

        is_holiday, holiday_msg = _check_slot_holiday_exemption(db, date_str, entry.assignment, entry.period)
        if is_holiday:
            status_str = "HOLIDAY_EXEMPT"
            can_mark = False
            lock_reason = holiday_msg
        elif not is_today:
            if has_records:
                status_str = "ALREADY_MARKED"
                can_mark = True
                lock_reason = None
            else:
                status_str = "AVAILABLE"
                can_mark = True
                lock_reason = None
        else:
            if current_time_str >= start:
                if has_records:
                    status_str = "ALREADY_MARKED"
                    can_mark = True
                    lock_reason = None
                else:
                    status_str = "AVAILABLE"
                    can_mark = True
                    lock_reason = None
            else:
                status_str = "LOCKED"
                can_mark = False
                lock_reason = f"Attendance opens at {format_time_12h(start)}"

        subject_fac_name = entry.assignment.display_faculty_name if entry.assignment else "Unassigned"

        periods.append({
            "timetable_entry_id": entry.id,
            "period_id": entry.period.id,
            "period_number": period_num,
            "period_name": entry.period.name,
            "start_time": start,
            "end_time": end,
            "session_type": session_type,
            "subject_code": entry.assignment.subject.code if entry.assignment and entry.assignment.subject else "N/A",
            "subject_name": entry.assignment.subject.name if entry.assignment and entry.assignment.subject else "N/A",
            "class_id": class_sec.id,
            "class_name": class_sec.name,
            "date": date_str,
            "day_of_week": entry.day_of_week,
            "subject_faculty_name": subject_fac_name,
            "status": status_str,
            "can_mark": can_mark,
            "lock_reason": lock_reason,
            "session_id": session_id,
            "record_count": record_count
        })

    return {
        "is_class_advisor": True,
        "advised_class": {
            "id": class_sec.id,
            "name": class_sec.name,
            "academic_year": class_sec.academic_year,
            "grade_level": class_sec.grade_level,
        },
        "date": date_str,
        "day_of_week": day_name,
        "is_today": is_today,
        "periods": periods,
        "lunch_break": {
            "start_time": "12:50",
            "end_time": "13:40",
            "label": "Lunch Break (12:50 PM - 01:40 PM)",
            "note": "Institutional break — strictly excluded from attendance marking and calculations."
        }
    }


def get_class_advisor_attendance_roster(
    db: Session,
    faculty_id: int,
    timetable_entry_id: int,
    date_str: str,
    dt: Optional[datetime] = None
) -> Dict[str, Any]:
    """
    Returns student roster for a timetable period of the advised class.
    Enforces that faculty is the designated Class Advisor for this class section.
    """
    if dt is None:
        dt = get_ist_now()

    today_date = dt.date()
    today_date_str = today_date.strftime("%Y-%m-%d")
    yesterday_date = today_date - timedelta(days=1)
    yesterday_date_str = yesterday_date.strftime("%Y-%m-%d")

    # 1. Validate date window
    try:
        req_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Expected YYYY-MM-DD."
        )

    if req_date > today_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot mark attendance for future dates."
        )

    # 2. Timetable entry
    entry = db.query(TimetableEntry).filter(TimetableEntry.id == timetable_entry_id).first()
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Timetable slot not found.")

    class_sec = entry.assignment.class_section if entry.assignment else None
    if not class_sec:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No class assigned to timetable slot.")

    # 3. Authorization: Faculty MUST be the Class Advisor for this class section
    if class_sec.class_advisor_id != faculty_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"You are not the assigned Class Advisor for {class_sec.name}. Class Advisor access denied."
        )

    # 4. Day of week check
    req_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    req_day_name = req_date.strftime("%A")
    if entry.day_of_week.lower() != req_day_name.lower():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Timetable slot #{timetable_entry_id} is for {entry.day_of_week}, which does not match date {date_str} ({req_day_name})."
        )

    # 5. For today, period must have started
    current_time_str = dt.strftime("%H:%M")
    if date_str == today_date_str and current_time_str < entry.period.start_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Attendance cannot be entered before the period starts at {format_time_12h(entry.period.start_time)}."
        )

    # 6. Existing records
    session = db.query(ClassSession).filter(
        ClassSession.timetable_entry_id == entry.id,
        ClassSession.date == date_str
    ).first()

    attendance_map = {}
    already_marked = False
    session_id = None
    last_updated_at = None

    if session:
        session_id = session.id
        records = db.query(AttendanceRecord).filter(AttendanceRecord.session_id == session.id).all()
        if records:
            already_marked = True
            attendance_map = {r.student_id: r for r in records}
            timestamps = [
                r.updated_at or r.marked_at for r in records if (r.updated_at or r.marked_at)
            ]
            if timestamps:
                last_updated_at = max(timestamps).isoformat()

    # 7. Student roster
    students = (
        db.query(Student)
        .filter(Student.class_id == class_sec.id, Student.is_active == True, Student.is_deleted == False)
        .order_by(Student.roll_number.asc())
        .all()
    )

    roster = []
    for s in students:
        rec = attendance_map.get(s.id)
        roster.append({
            "student_id": s.id,
            "roll_number": s.roll_number,
            "full_name": s.full_name,
            "email": s.email,
            "attendance_status": rec.status.value if rec else "UNMARKED",
            "od_reason": rec.od_reason if rec else None
        })

    subject_fac_name = entry.assignment.display_faculty_name if entry.assignment else "Unassigned"

    return {
        "timetable_entry_id": entry.id,
        "date": date_str,
        "day_of_week": entry.day_of_week,
        "period_id": entry.period.id,
        "period_number": entry.period.period_number,
        "period_name": entry.period.name,
        "start_time": entry.period.start_time,
        "end_time": entry.period.end_time,
        "subject_code": entry.assignment.subject.code if entry.assignment and entry.assignment.subject else "N/A",
        "subject_name": entry.assignment.subject.name if entry.assignment and entry.assignment.subject else "N/A",
        "class_id": class_sec.id,
        "class_name": class_sec.name,
        "subject_faculty_name": subject_fac_name,
        "status": "ALREADY_MARKED" if already_marked else "AVAILABLE",
        "can_mark": True,
        "session_id": session_id,
        "already_marked": already_marked,
        "last_updated_at": last_updated_at,
        "roster": roster
    }


def submit_class_advisor_attendance(
    db: Session,
    faculty_id: int,
    user_id: int,
    timetable_entry_id: int,
    date_str: str,
    records: List[Any],
    expected_last_updated: Optional[str] = None,
    dt: Optional[datetime] = None
) -> Dict[str, Any]:
    """
    Submits attendance as Class Advisor for any period of their advised class.
    Logs audit trail (CLASS_ADVISOR_ATTENDANCE_ADDED or CLASS_ADVISOR_ATTENDANCE_CORRECTED).
    Detects concurrency conflicts via expected_last_updated.
    """
    if dt is None:
        dt = get_ist_now()

    today_date = dt.date()
    today_date_str = today_date.strftime("%Y-%m-%d")
    yesterday_date = today_date - timedelta(days=1)
    yesterday_date_str = yesterday_date.strftime("%Y-%m-%d")

    # 1. Validate date window
    try:
        req_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid date format. Expected YYYY-MM-DD.")

    if req_date > today_date:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot mark attendance for future dates.")

    # 2. Timetable entry
    entry = db.query(TimetableEntry).filter(TimetableEntry.id == timetable_entry_id).first()
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Timetable slot not found.")

    class_sec = entry.assignment.class_section if entry.assignment else None
    if not class_sec:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No class assigned to timetable slot.")

    # 3. Class Advisor RBAC
    if class_sec.class_advisor_id != faculty_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"You are not the assigned Class Advisor for {class_sec.name}."
        )

    # 4. Day of week
    req_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    req_day_name = req_date.strftime("%A")
    if entry.day_of_week.lower() != req_day_name.lower():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Timetable slot is for {entry.day_of_week}, which does not match date {date_str} ({req_day_name})."
        )

    is_exempt, holiday_msg = _check_slot_holiday_exemption(db, date_str, entry.assignment, entry.period)
    if is_exempt:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=holiday_msg or "Cannot submit attendance on a declared holiday."
        )

    # 5. Period start time for today
    current_time_str = dt.strftime("%H:%M")
    if date_str == today_date_str and current_time_str < entry.period.start_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Attendance cannot be entered before the period starts at {format_time_12h(entry.period.start_time)}."
        )

    # 6. Validate student enrollment
    valid_student_ids = {
        s.id for s in db.query(Student.id).filter(
            Student.class_id == class_sec.id,
            Student.is_active == True,
            Student.is_deleted == False,
        ).all()
    }
    for r in records:
        sid = r.get("student_id") if isinstance(r, dict) else r.student_id
        if sid not in valid_student_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Student ID {sid} is not enrolled in {class_sec.name}."
            )

    # 7. Check existing session and Concurrency
    existing_session = db.query(ClassSession).filter(
        ClassSession.timetable_entry_id == entry.id,
        ClassSession.date == date_str,
        ClassSession.status != SessionStatus.CANCELLED,
    ).first()

    now_utc = datetime.now(timezone.utc)
    existing_records = []
    if existing_session:
        existing_records = db.query(AttendanceRecord).filter(
            AttendanceRecord.session_id == existing_session.id
        ).all()

        # Concurrency check
        if expected_last_updated and existing_records:
            try:
                clean_exp = expected_last_updated.replace('Z', '+00:00')
                exp_dt = datetime.fromisoformat(clean_exp)
                current_latest_dt = max(
                    [r.updated_at or r.marked_at for r in existing_records if (r.updated_at or r.marked_at)] or [datetime.min.replace(tzinfo=timezone.utc)]
                )
                if current_latest_dt.tzinfo is None:
                    current_latest_dt = current_latest_dt.replace(tzinfo=timezone.utc)
                if exp_dt.tzinfo is None:
                    exp_dt = exp_dt.replace(tzinfo=timezone.utc)

                if current_latest_dt > exp_dt + timedelta(seconds=1):
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Conflict: This period's attendance was modified concurrently. Please reload the roster and review the latest changes before saving."
                    )
            except HTTPException:
                raise
            except Exception as e:
                logger.warning(f"Class advisor concurrency check parsing failed: {e}")

        session = existing_session
        session.status = SessionStatus.COMPLETED
        session.end_timestamp = now_utc
        session.submitted_by_faculty_id = faculty_id
        session.last_modified_by_user_id = user_id
        session.last_modified_at = now_utc
    else:
        session = ClassSession(
            timetable_entry_id=entry.id,
            faculty_id=entry.assignment.faculty_id or faculty_id,
            submitted_by_faculty_id=faculty_id,
            last_modified_by_user_id=user_id,
            date=date_str,
            status=SessionStatus.COMPLETED,
            start_timestamp=now_utc,
            end_timestamp=now_utc
        )
        db.add(session)
        db.flush()

    # 8. Upsert attendance records
    for r in records:
        sid = r.get("student_id") if isinstance(r, dict) else r.student_id
        st_val = r.get("status") if isinstance(r, dict) else r.status
        od_r = r.get("od_reason") if isinstance(r, dict) else getattr(r, "od_reason", None)

        if isinstance(st_val, str):
            st_val = AttendanceStatus(st_val)

        source = RecognitionSource.OD_OVERRIDE if st_val == AttendanceStatus.OD else RecognitionSource.MANUAL

        existing_rec = db.query(AttendanceRecord).filter(
            AttendanceRecord.session_id == session.id,
            AttendanceRecord.student_id == sid
        ).first()

        if existing_rec:
            old_status = existing_rec.status.value if hasattr(existing_rec.status, "value") else str(existing_rec.status)
            new_status_str = st_val.value if hasattr(st_val, "value") else str(st_val)
            if old_status != new_status_str:
                audit = AttendanceAuditHistory(
                    session_id=session.id,
                    attendance_record_id=existing_rec.id,
                    student_id=sid,
                    action="STATUS_CHANGE",
                    old_status=old_status,
                    new_status=new_status_str,
                    changed_by_user_id=user_id,
                    changed_by_role="CLASS_ADVISOR",
                    timestamp=now_utc
                )
                db.add(audit)
            existing_rec.status = st_val
            existing_rec.od_reason = od_r
            existing_rec.recognized_via = source
            existing_rec.review_status = ReviewStatus.APPROVED
            if not existing_rec.marked_by_user_id:
                existing_rec.marked_by_user_id = user_id
            existing_rec.last_modified_by_user_id = user_id
            existing_rec.updated_at = now_utc
        else:
            new_status_str = st_val.value if hasattr(st_val, "value") else str(st_val)
            rec = AttendanceRecord(
                session_id=session.id,
                student_id=sid,
                status=st_val,
                confidence=100.0,
                recognized_via=source,
                review_status=ReviewStatus.APPROVED,
                od_reason=od_r,
                marked_by_user_id=user_id,
                last_modified_by_user_id=user_id,
                marked_at=now_utc,
                updated_at=now_utc
            )
            db.add(rec)
            db.flush()
            audit = AttendanceAuditHistory(
                session_id=session.id,
                attendance_record_id=rec.id,
                student_id=sid,
                action="INITIAL_SUBMISSION",
                old_status=None,
                new_status=new_status_str,
                changed_by_user_id=user_id,
                changed_by_role="CLASS_ADVISOR",
                timestamp=now_utc
            )
            db.add(audit)

    if not session.submitted_by_faculty_id:
        session.submitted_by_faculty_id = faculty_id
    if not session.first_submitted_at:
        session.first_submitted_at = now_utc
    session.last_modified_by_user_id = user_id
    session.last_modified_at = now_utc

    # 9. Audit Logging
    audit_action = "CLASS_ADVISOR_ATTENDANCE_CORRECTED" if len(existing_records) > 0 else "CLASS_ADVISOR_ATTENDANCE_ADDED"
    faculty_obj = db.query(Faculty).filter(Faculty.id == faculty_id).first()
    fac_name = faculty_obj.full_name if faculty_obj else str(faculty_id)

    audit_log = AuditLog(
        user_id=user_id,
        action=audit_action,
        target=f"ClassSession #{session.id}",
        details=(
            f"Class Advisor {fac_name} (ID {faculty_id}) saved attendance for {class_sec.name}, "
            f"P{entry.period.period_number} ({entry.assignment.subject.code}) on {date_str}: {len(records)} records."
        ),
        timestamp=now_utc
    )
    db.add(audit_log)
    db.commit()
    db.refresh(session)
    sync_bus.publish(entity="attendance", action="SUBMIT", session_id=session.id, class_id=class_sec.id if class_sec else None)

    try:
        NotificationService.send_attendance_marking_notifications(
            db=db,
            session_id=session.id,
            records_data=records,
            faculty_id=faculty_id,
            acting_user_id=user_id,
        )
    except Exception as e:
        logger.error(f"Failed to send class advisor attendance notifications: {e}", exc_info=True)

    # 10. Compute updated daily summary
    daily_summary = get_class_daily_summary(db, class_sec.id, date_str)

    return {
        "message": f"Attendance successfully saved by Class Advisor for Period {entry.period.period_number}.",
        "session_id": session.id,
        "date": session.date,
        "period_number": entry.period.period_number,
        "records_count": len(records),
        "total_submitted": len(records),
        "updated_at": now_utc.isoformat(),
        "status": session.status.value,
        "daily_summary": daily_summary
    }


def get_class_daily_summary(db: Session, class_id: int, date_str: str) -> Dict[str, Any]:
    """
    Computes daily half-day summary for all students in a class on date_str:
    - Morning: P1-P4
    - Lunch Break: 12:50 - 13:40 (Excluded from calculation)
    - Afternoon: P5-P7
    """
    from app.engines.policy_engine import get_active_policy, derive_daily_half_day_status
    policy = get_active_policy(db)

    class_sec = db.query(ClassSection).filter(ClassSection.id == class_id).first()
    if not class_sec:
        raise HTTPException(status_code=404, detail="Class section not found")

    students = (
        db.query(Student)
        .filter(Student.class_id == class_id, Student.is_active == True, Student.is_deleted == False)
        .order_by(Student.roll_number.asc())
        .all()
    )

    sessions = (
        db.query(ClassSession)
        .join(TimetableEntry, ClassSession.timetable_entry_id == TimetableEntry.id)
        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
        .filter(
            FacultyAssignment.class_id == class_id,
            ClassSession.date == date_str,
            ClassSession.status != SessionStatus.CANCELLED,
        )
        .all()
    )

    # Determine actual scheduled morning/afternoon period counts for this class on date_str's weekday
    sched_morning_count = 4
    sched_afternoon_count = 3
    try:
        day_name = datetime.strptime(date_str, "%Y-%m-%d").strftime("%A")
        sched_rows = (
            db.query(Period.period_number)
            .join(TimetableEntry, TimetableEntry.period_id == Period.id)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .filter(
                FacultyAssignment.class_id == class_id,
                func.lower(TimetableEntry.day_of_week) == day_name.lower(),
            )
            .distinct()
            .all()
        )
        if sched_rows:
            sched_morning_count = sum(1 for (pnum,) in sched_rows if pnum in (1, 2, 3, 4))
            sched_afternoon_count = sum(1 for (pnum,) in sched_rows if pnum in (5, 6, 7))
    except Exception:
        pass

    session_ids = [s.id for s in sessions]
    session_pnum_map = {
        s.id: (s.timetable_entry.period.period_number if (s.timetable_entry and s.timetable_entry.period) else None)
        for s in sessions
    }
    records = []
    if session_ids:
        records = (
            db.query(AttendanceRecord)
            .filter(AttendanceRecord.session_id.in_(session_ids))
            .all()
        )

    student_period_map: Dict[int, Dict[int, Dict[str, Any]]] = {s.id: {} for s in students}
    for rec in records:
        if rec.student_id in student_period_map:
            pnum = session_pnum_map.get(rec.session_id)
            if pnum is not None:
                student_period_map[rec.student_id][pnum] = {
                    "period_number": pnum,
                    "status": rec.status.value,
                    "od_reason": rec.od_reason,
                }

    full_day_present_count = 0
    half_day_present_count = 0
    full_day_absent_count = 0
    od_count = 0
    not_entered_count = 0
    partial_count = 0

    student_summaries = []
    for s in students:
        s_recs = list(student_period_map.get(s.id, {}).values())
        derived = derive_daily_half_day_status(
            s_recs,
            policy,
            scheduled_morning_count=sched_morning_count,
            scheduled_afternoon_count=sched_afternoon_count,
        )
        daily_res = derived["daily_result"]

        if daily_res in ("FULL DAY PRESENT", "FULL DAY PRESENT (ON-DUTY)"):
            full_day_present_count += 1
        elif daily_res == "FULL DAY ABSENT":
            full_day_absent_count += 1
        elif daily_res in (
            "OD",
            "FULL DAY ON-DUTY",
            "HALF DAY ON-DUTY (MORNING)",
            "HALF DAY ON-DUTY (AFTERNOON)",
            "HALF DAY ON-DUTY",
        ):
            od_count += 1
        elif daily_res == "NOT ENTERED":
            not_entered_count += 1
        elif daily_res.startswith("HALF DAY PRESENT"):
            half_day_present_count += 1
        else:
            partial_count += 1

        student_summaries.append({
            "student_id": s.id,
            "roll_number": s.roll_number,
            "full_name": s.full_name,
            "morning_status": derived["morning"]["status"],
            "morning_text": derived["morning"]["summary_text"],
            "afternoon_status": derived["afternoon"]["status"],
            "afternoon_text": derived["afternoon"]["summary_text"],
            "daily_result": daily_res
        })

    return {
        "class_id": class_sec.id,
        "class_name": class_sec.name,
        "date": date_str,
        "total_students": len(students),
        "full_day_present_count": full_day_present_count,
        "half_day_present_count": half_day_present_count,
        "full_day_absent_count": full_day_absent_count,
        "od_count": od_count,
        "not_entered_count": not_entered_count,
        "partial_count": partial_count,
        "lunch_interval": "12:50 PM - 01:40 PM (Not Counted)",
        "students": student_summaries
    }
