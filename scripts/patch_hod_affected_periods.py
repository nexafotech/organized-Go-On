with open("app/api/hod.py", "r", encoding="utf-8") as f:
    c = f.read()

target = """        # Find all timetable entries assigned to this faculty on this weekday
        entries = (
            db.query(TimetableEntry)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .filter(
                TimetableEntry.day_of_week == weekday_name,
                FacultyAssignment.faculty_id == faculty.id
            )
            .order_by(TimetableEntry.period_id.asc())
            .all()
        )

        for te in entries:
            # Check if already substituted on that date
            existing_sub = (
                db.query(FacultySubstitution)
                .filter(
                    FacultySubstitution.date == d_str,
                    FacultySubstitution.period_id == te.period_id,
                    FacultySubstitution.class_id == te.assignment.class_id,
                    FacultySubstitution.status == SubstitutionStatus.CONFIRMED
                )
                .first()
            )

            affected_periods.append({
                "date": d_str,
                "day_of_week": weekday_name,
                "timetable_entry_id": te.id,
                "period_id": te.period_id,
                "period_name": te.period.name,
                "start_time": te.period.start_time,
                "end_time": te.period.end_time,
                "class_id": te.assignment.class_id,
                "class_name": te.assignment.class_section.name,
                "subject_id": te.assignment.subject_id,
                "subject_name": te.assignment.subject.name,
                "already_substituted": existing_sub is not None,
                "existing_substitute_name": existing_sub.substitute_faculty.full_name if existing_sub else None,
            })"""

replacement = """        # Find all timetable entries assigned to this faculty on this weekday (primary or secondary)
        entries = (
            db.query(TimetableEntry)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .outerjoin(assignment_authorized_faculty, assignment_authorized_faculty.c.assignment_id == FacultyAssignment.id)
            .filter(
                TimetableEntry.day_of_week == weekday_name,
                or_(
                    FacultyAssignment.faculty_id == faculty.id,
                    assignment_authorized_faculty.c.faculty_id == faculty.id
                )
            )
            .distinct()
            .order_by(TimetableEntry.period_id.asc())
            .all()
        )

        for te in entries:
            # Check if already substituted on that date
            existing_sub = (
                db.query(FacultySubstitution)
                .filter(
                    FacultySubstitution.date == d_str,
                    FacultySubstitution.period_id == te.period_id,
                    FacultySubstitution.class_id == te.assignment.class_id,
                    FacultySubstitution.status == SubstitutionStatus.CONFIRMED
                )
                .first()
            )

            affected_periods.append({
                "date": d_str,
                "day_of_week": weekday_name,
                "timetable_entry_id": te.id,
                "period_id": te.period_id,
                "period_name": te.period.name,
                "start_time": te.period.start_time,
                "end_time": te.period.end_time,
                "class_id": te.assignment.class_id,
                "class_name": te.assignment.class_section.name,
                "subject_id": te.assignment.subject_id,
                "subject_name": te.assignment.subject.name,
                "already_substituted": existing_sub is not None,
                "substitution_id": existing_sub.id if existing_sub else None,
                "existing_substitute_id": existing_sub.substitute_faculty_id if existing_sub else None,
                "existing_substitute_name": existing_sub.substitute_faculty.full_name if existing_sub else None,
                "substitution_status": existing_sub.status.value if existing_sub else None,
                "substitution_reason": existing_sub.reason if existing_sub else None,
            })"""

assert target in c, "Target for get_affected_periods_for_absence not found"
c = c.replace(target, replacement, 1)
with open("app/api/hod.py", "w", encoding="utf-8") as f:
    f.write(c)
print("Updated get_affected_periods_for_absence successfully!")
