with open("app/engines/timetable_engine.py", "r", encoding="utf-8") as f:
    c = f.read()

# Update get_faculty_schedule to include substitutions
target_sched = """    day_weights = {d: i for i, d in enumerate(_DAY_ORDER, 1)}
    result.sort(key=lambda x: (day_weights.get(normalize_day_name(x.get("day_of_week") or ""), 8), x.get("period_number") or 0))
    return result"""

replacement_sched = """    # Check active/confirmed substitutions for this faculty
    from app.models.hod import FacultySubstitution, SubstitutionStatus
    from datetime import date as dt_date
    today_str = dt_date.today().isoformat()
    now_ist = get_ist_now()
    today_day_name = now_ist.strftime("%A")

    # A. Absent substitutions
    absent_subs = (
        db.query(FacultySubstitution)
        .filter(
            FacultySubstitution.absent_faculty_id == faculty_id,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED
        )
        .all()
    )
    for s in absent_subs:
        for it in result:
            if (s.timetable_entry_id and it.get("id") == s.timetable_entry_id) or (it.get("period_id") == s.period_id and s.date == today_str and normalize_day_name(it.get("day_of_week") or "") == normalize_day_name(today_day_name)):
                it["is_substituted_out"] = True
                sub_name = s.substitute_faculty.full_name if s.substitute_faculty else "Substitute"
                it["substitute_faculty_name"] = sub_name
                it["faculty_name"] = f"{sub_name} (Substitute)"

    # B. Substitute duties
    duty_subs = (
        db.query(FacultySubstitution)
        .filter(
            FacultySubstitution.substitute_faculty_id == faculty_id,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED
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
    return result"""

assert target_sched in c, "target_sched not found in app/engines/timetable_engine.py"
c = c.replace(target_sched, replacement_sched, 1)

# Update get_active_and_upcoming_class
target_active = """    today_subs = (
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
    substitute_entry_ids = {s.timetable_entry_id for s in today_subs if s.substitute_faculty_id == faculty_id and s.timetable_entry_id}"""

replacement_active = """    today_subs = (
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
                    substitute_entry_ids.add(te_match[0])"""

assert target_active in c, "target_active not found in app/engines/timetable_engine.py"
c = c.replace(target_active, replacement_active, 1)

# Update active_class and upcoming_class serialization
target_active_serial = """        # Active class check (start <= current_time <= end)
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
            }"""

replacement_active_serial = """        # Check if entry is a substitute duty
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
                "faculty_name": display_fac_name,
                "room_no": entry.room,
                "is_substitute_duty": is_sub,
                "original_faculty_name": orig_fac_name,
                "substitute_faculty_name": sub_fac_name,
                "substitution_id": sub_duty.id if sub_duty else None,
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
                "faculty_name": display_fac_name,
                "room_no": entry.room,
                "is_substitute_duty": is_sub,
                "original_faculty_name": orig_fac_name,
                "substitute_faculty_name": sub_fac_name,
                "substitution_id": sub_duty.id if sub_duty else None,
            }"""

assert target_active_serial in c, "target_active_serial not found in app/engines/timetable_engine.py"
c = c.replace(target_active_serial, replacement_active_serial, 1)

with open("app/engines/timetable_engine.py", "w", encoding="utf-8") as f:
    f.write(c)

print("Successfully updated app/engines/timetable_engine.py with substitution schedule & active slot logic!")
