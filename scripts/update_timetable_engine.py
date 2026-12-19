with open('app/engines/timetable_engine.py', 'r', encoding='utf-8') as f:
    text = f.read()

target = """    from app.models.academic import assignment_authorized_faculty
    from sqlalchemy import or_

    if dt is None:
        dt = get_ist_now()

    current_day = dt.strftime("%A")  # Title Case, matches DB (e.g. 'Tuesday')
    current_time_str = dt.strftime("%H:%M")
    current_date_str = dt.strftime("%Y-%m-%d")


    # Fetch today's timetable entries for this faculty (assigned or authorized)
    entries = (
        db.query(TimetableEntry)
        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
        .join(Period, TimetableEntry.period_id == Period.id)
        .join(Subject, FacultyAssignment.subject_id == Subject.id)
        .join(ClassSection, FacultyAssignment.class_id == ClassSection.id)
        .outerjoin(assignment_authorized_faculty, assignment_authorized_faculty.c.assignment_id == FacultyAssignment.id)
        .filter(
            or_(
                FacultyAssignment.faculty_id == faculty_id,
                assignment_authorized_faculty.c.faculty_id == faculty_id
            ),
            TimetableEntry.day_of_week == current_day
        )
        .distinct()
        .order_by(Period.period_number.asc())
        .all()
    )

    active_class = None
    upcoming_class = None

    for entry in entries:
        start = entry.period.start_time
        end = entry.period.end_time

        # Active class check (start <= current_time <= end)
        if start <= current_time_str <= end:
            active_class = {
                "timetable_entry_id": entry.id,
                "assignment_id": entry.assignment.id,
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
                "subject_id": entry.assignment.subject.id
            }
        # Upcoming class check (start > current_time)
        elif current_time_str < start and upcoming_class is None:
            upcoming_class = {
                "timetable_entry_id": entry.id,
                "assignment_id": entry.assignment.id,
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
                "subject_id": entry.assignment.subject.id
            }

    return {
        "current_date": current_date_str,
        "current_day": current_day,
        "current_time": current_time_str,
        "active_class": active_class,
        "upcoming_class": upcoming_class,
        "has_active_class": active_class is not None
    }"""

replacement = """    from app.models.academic import assignment_authorized_faculty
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
    absent_entry_ids = {s.timetable_entry_id for s in today_subs if s.absent_faculty_id == faculty_id and s.timetable_entry_id}
    substitute_entry_ids = {s.timetable_entry_id for s in today_subs if s.substitute_faculty_id == faculty_id and s.timetable_entry_id}

    # Fetch today's timetable entries for this faculty (assigned, authorized, or substituted)
    entries = (
        db.query(TimetableEntry)
        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
        .join(Period, TimetableEntry.period_id == Period.id)
        .join(Subject, FacultyAssignment.subject_id == Subject.id)
        .join(ClassSection, FacultyAssignment.class_id == ClassSection.id)
        .outerjoin(assignment_authorized_faculty, assignment_authorized_faculty.c.assignment_id == FacultyAssignment.id)
        .filter(
            or_(
                FacultyAssignment.faculty_id == faculty_id,
                assignment_authorized_faculty.c.faculty_id == faculty_id,
                TimetableEntry.id.in_(substitute_entry_ids) if substitute_entry_ids else False
            ),
            TimetableEntry.day_of_week == current_day
        )
        .distinct()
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

        # Active class check (start <= current_time <= end)
        if start <= current_time_str <= end:
            active_class = {
                "timetable_entry_id": entry.id,
                "assignment_id": entry.assignment.id,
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
                "faculty_name": entry.assignment.display_faculty_name,
                "room_no": entry.room
            }
        # Upcoming class check (start > current_time)
        elif current_time_str < start and upcoming_class is None:
            upcoming_class = {
                "timetable_entry_id": entry.id,
                "assignment_id": entry.assignment.id,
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
                "faculty_name": entry.assignment.display_faculty_name,
                "room_no": entry.room
            }

    return {
        "current_date": current_date_str,
        "current_day": current_day,
        "current_time": current_time_str,
        "active_class": active_class,
        "upcoming_class": upcoming_class,
        "has_active_class": active_class is not None
    }"""

normalized = text.replace('\r\n', '\n')
assert target in normalized, "Target not found in normalized text!"
updated = normalized.replace(target, replacement)
with open('app/engines/timetable_engine.py', 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(updated)
print("Successfully patched app/engines/timetable_engine.py")
