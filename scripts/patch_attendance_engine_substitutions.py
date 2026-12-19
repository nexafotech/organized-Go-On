with open("app/engines/attendance_engine.py", "r", encoding="utf-8") as f:
    c = f.read()

# 1. Add import for FacultySubstitution, SubstitutionStatus if not already added
import_target = "from app.engines.timetable_engine import get_active_and_upcoming_class, get_ist_now, format_time_12h"
import_replacement = """from app.engines.timetable_engine import get_active_and_upcoming_class, get_ist_now, format_time_12h
from app.models.hod import FacultySubstitution, SubstitutionStatus"""

if "from app.models.hod import FacultySubstitution, SubstitutionStatus" not in c:
    assert import_target in c, "import_target not found in app/engines/attendance_engine.py"
    c = c.replace(import_target, import_replacement, 1)

# 2. Add helper functions right after resolve_attendance_modifier
helper_funcs = '''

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
'''

modifier_end = """        if role_val in ("ADMIN", "HOD", "PRINCIPAL"):
            return f"{role_val.capitalize()} ({user.username})"
        return user.username
    return None"""

if "def get_confirmed_substitution_for_slot(" not in c:
    assert modifier_end in c, "modifier_end not found"
    c = c.replace(modifier_end, modifier_end + helper_funcs, 1)

# 3. Update start_class_session authorization check
old_start_check = """        if not raw_entry.assignment or not raw_entry.assignment.is_faculty_authorized(faculty_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to manage attendance for this timetable slot."
            )"""

new_start_check = """        is_auth, reject_reason = is_faculty_authorized_for_timetable_slot(db, raw_entry, date_str, faculty_id)
        if not is_auth:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=reject_reason or "You are not authorized to manage attendance for this timetable slot."
            )"""

if old_start_check in c:
    c = c.replace(old_start_check, new_start_check, 1)

# In start_class_session creation:
old_start_create = """    new_session = ClassSession(
        timetable_entry_id=tt_entry_id,
        faculty_id=faculty_id,
        date=date_str,
        status=SessionStatus.ACTIVE,
        start_timestamp=datetime.now(timezone.utc)
    )"""

new_start_create = """    sched_faculty_id = raw_entry.assignment.faculty_id if (timetable_entry_id and raw_entry and raw_entry.assignment and raw_entry.assignment.faculty_id) else faculty_id
    new_session = ClassSession(
        timetable_entry_id=tt_entry_id,
        faculty_id=sched_faculty_id,
        submitted_by_faculty_id=faculty_id,
        date=date_str,
        status=SessionStatus.ACTIVE,
        start_timestamp=datetime.now(timezone.utc)
    )"""

if old_start_create in c:
    c = c.replace(old_start_create, new_start_create, 1)

# 4. Update get_session_details_with_roster authorization check
old_roster_check = """    if faculty_id is not None and session.faculty_id != faculty_id:
        is_auth = (
            session.timetable_entry
            and session.timetable_entry.assignment
            and session.timetable_entry.assignment.is_faculty_authorized(faculty_id)
        )
        if not is_auth:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not authorized to manage attendance for this timetable slot.")"""

new_roster_check = """    if faculty_id is not None:
        is_auth, reject_reason = is_faculty_authorized_for_session(db, session, faculty_id)
        if not is_auth:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=reject_reason or "You are not authorized to manage attendance for this timetable slot.")"""

if old_roster_check in c:
    c = c.replace(old_roster_check, new_roster_check, 1)

# 5. Update record_manual_attendance authorization check
old_manual_check = """    if session.faculty_id != faculty_id:
        is_auth = (
            session.timetable_entry
            and session.timetable_entry.assignment
            and session.timetable_entry.assignment.is_faculty_authorized(faculty_id)
        )
        if not is_auth:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not authorized to manage attendance for this timetable slot.")"""

new_manual_check = """    is_auth, reject_reason = is_faculty_authorized_for_session(db, session, faculty_id)
    if not is_auth:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=reject_reason or "You are not authorized to manage attendance for this timetable slot.")"""

if old_manual_check in c:
    c = c.replace(old_manual_check, new_manual_check, 1)

# 6. Update complete_class_session authorization check
old_complete_check = """    if session.faculty_id != faculty_id:
        is_auth = (
            session.timetable_entry
            and session.timetable_entry.assignment
            and session.timetable_entry.assignment.is_faculty_authorized(faculty_id)
        )
        if not is_auth:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not authorized to manage attendance for this timetable slot.")"""

new_complete_check = """    is_auth, reject_reason = is_faculty_authorized_for_session(db, session, faculty_id)
    if not is_auth:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=reject_reason or "You are not authorized to manage attendance for this timetable slot.")"""

if old_complete_check in c:
    c = c.replace(old_complete_check, new_complete_check, 1)

# 7. Update get_faculty_available_attendance_periods to include substitute duties and handle absent slots
old_periods_block = """    today_entries = _fetch_entries_for_day(today_day)
    yesterday_entries = _fetch_entries_for_day(yesterday_day)

    today_periods = [_get_entry_status(e, today_date_str, is_yesterday=False) for e in today_entries]
    yesterday_periods = [_get_entry_status(e, yesterday_date_str, is_yesterday=True) for e in yesterday_entries]

    return {
        "today_date": today_date_str,
        "today_day": today_day,
        "yesterday_date": yesterday_date_str,
        "yesterday_day": yesterday_day,
        "current_time": current_time_str,
        "today_periods": today_periods,
        "yesterday_periods": yesterday_periods
    }"""

new_periods_block = """    today_entries = _fetch_entries_for_day(today_day)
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
    }"""

if old_periods_block in c:
    c = c.replace(old_periods_block, new_periods_block, 1)

# 8. Update get_faculty_periods_for_date similarly
old_pfd_block = """    periods = []
    for entry in entries:"""

new_pfd_block = """    # Fetch confirmed substitutions for requested date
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
    for entry in entries:"""

if old_pfd_block in c:
    c = c.replace(old_pfd_block, new_pfd_block, 1)

old_pfd_return = """    return {
        "date": date_str,
        "day_of_week": day_name,
        "is_today": is_today,
        "periods": periods
    }"""

new_pfd_return = """    # Add substitute duties for this date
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
            if not is_today:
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
    }"""

if old_pfd_return in c:
    c = c.replace(old_pfd_return, new_pfd_return, 1)

# 9. Update get_faculty_attendance_roster authorization check
old_roster_auth = """    # 4. Validate faculty authorization
    if not entry.assignment or not entry.assignment.is_faculty_authorized(faculty_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to mark attendance for this class."
        )"""

new_roster_auth = """    # 4. Validate faculty authorization
    is_auth, reject_reason = is_faculty_authorized_for_timetable_slot(db, entry, date_str, faculty_id)
    if not is_auth:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=reject_reason or "You are not authorized to mark attendance for this class."
        )"""

if old_roster_auth in c:
    c = c.replace(old_roster_auth, new_roster_auth, 1)

# In get_faculty_attendance_roster return dictionary:
old_roster_dict = """    return {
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
        "faculty_name": entry.assignment.display_faculty_name,
        "status": "ALREADY_MARKED" if already_marked else "AVAILABLE",
        "can_mark": True,
        "lock_reason": None,
        "session_id": session_id,
        "already_marked": already_marked,
        "roster": roster
    }"""

new_roster_dict = """    # Check substitution info for roster header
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
    }"""

assert old_roster_dict in c, "old_roster_dict not found"
c = c.replace(old_roster_dict, new_roster_dict, 1)

# 10. Update submit_faculty_attendance authorization and session creation
old_submit_auth = """    # 4. Validate faculty authorization
    if not entry.assignment or not entry.assignment.is_faculty_authorized(faculty_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to mark attendance for this class."
        )"""

new_submit_auth = """    # 4. Validate faculty authorization
    is_auth, reject_reason = is_faculty_authorized_for_timetable_slot(db, entry, date_str, faculty_id)
    if not is_auth:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=reject_reason or "You are not authorized to mark attendance for this class."
        )"""

assert old_submit_auth in c, "old_submit_auth not found"
c = c.replace(old_submit_auth, new_submit_auth, 1)

old_submit_session = """    # 7. Find or create ClassSession
    existing_session = db.query(ClassSession).filter(
        ClassSession.timetable_entry_id == entry.id,
        ClassSession.date == date_str
    ).first()

    existing_record_count = 0
    if existing_session:
        session = existing_session
        session.status = SessionStatus.COMPLETED
        session.end_timestamp = datetime.now(timezone.utc)
        existing_record_count = db.query(AttendanceRecord).filter(
            AttendanceRecord.session_id == session.id
        ).count()
    else:
        session = ClassSession(
            timetable_entry_id=entry.id,
            faculty_id=faculty_id,
            date=date_str,
            status=SessionStatus.COMPLETED,
            start_timestamp=datetime.now(timezone.utc),
            end_timestamp=datetime.now(timezone.utc)
        )
        db.add(session)
        db.flush()"""

new_submit_session = """    # 7. Find or create ClassSession
    existing_session = db.query(ClassSession).filter(
        ClassSession.timetable_entry_id == entry.id,
        ClassSession.date == date_str
    ).first()

    sched_faculty_id = entry.assignment.faculty_id if (entry.assignment and entry.assignment.faculty_id) else faculty_id
    existing_record_count = 0
    if existing_session:
        session = existing_session
        session.status = SessionStatus.COMPLETED
        session.end_timestamp = datetime.now(timezone.utc)
        session.submitted_by_faculty_id = faculty_id
        session.last_modified_by_user_id = user_id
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
        db.flush()"""

assert old_submit_session in c, "old_submit_session not found"
c = c.replace(old_submit_session, new_submit_session, 1)

with open("app/engines/attendance_engine.py", "w", encoding="utf-8") as f:
    f.write(c)

print("Successfully patched attendance_engine.py with substitution authorization & marking logic!")
