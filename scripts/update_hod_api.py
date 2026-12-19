import re

path = 'app/api/hod.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update today_classes in get_hod_dashboard
old_section = """    # 5. Ongoing & Upcoming classes for authorized department today
    ongoing_classes = []
    upcoming_classes = []

    if dept_class_ids:
        today_all_entries = (
            db.query(TimetableEntry)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .join(Period, TimetableEntry.period_id == Period.id)
            .filter(
                func.lower(TimetableEntry.day_of_week) == today_weekday.lower(),
                FacultyAssignment.class_id.in_(dept_class_ids)
            )
            .order_by(Period.start_time.asc(), Period.period_number.asc(), FacultyAssignment.class_id.asc())
            .all()
        )

        for entry in today_all_entries:
            p = entry.period
            c = entry.assignment.class_section
            s_subj = entry.assignment.subject
            regular_fac = entry.assignment.display_faculty_name

            sub = sub_map.get((entry.assignment.class_id, entry.period_id))
            is_sub = sub is not None
            effective_fac = f"{sub.substitute_faculty.full_name} (Substitute)" if is_sub else regular_fac
            sub_name = sub.substitute_faculty.full_name if is_sub else None

            session = (
                db.query(ClassSession)
                .filter(ClassSession.timetable_entry_id == entry.id, ClassSession.date == today_str)
                .first()
            )
            if session:
                session_status = session.status.value if hasattr(session.status, "value") else str(session.status)
            elif current_time_str > p.end_time:
                session_status = "COMPLETED"
            elif p.start_time <= current_time_str <= p.end_time:
                session_status = "IN_PROGRESS"
            else:
                session_status = "SCHEDULED"

            item = {
                "timetable_entry_id": entry.id,
                "class_id": c.id,
                "class_name": c.name,
                "subject_id": s_subj.id,
                "subject_name": s_subj.name,
                "period_id": p.id,
                "period_number": p.period_number,
                "period_name": p.name,
                "start_time": p.start_time,
                "end_time": p.end_time,
                "scheduled_faculty_name": regular_fac,
                "effective_faculty_name": effective_fac,
                "substitute_faculty_name": sub_name,
                "is_substituted": is_sub,
                "status": session_status,
                "room": entry.room,
            }

            if p.start_time <= current_time_str <= p.end_time:
                ongoing_classes.append(item)
            elif current_time_str < p.start_time:
                upcoming_classes.append(item)"""

new_section = """    # 5. Ongoing & Upcoming classes for authorized department today
    ongoing_classes = []
    upcoming_classes = []
    today_classes = []

    if dept_class_ids:
        today_all_entries = (
            db.query(TimetableEntry)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .join(Period, TimetableEntry.period_id == Period.id)
            .filter(
                func.lower(TimetableEntry.day_of_week) == today_weekday.lower(),
                FacultyAssignment.class_id.in_(dept_class_ids)
            )
            .order_by(Period.start_time.asc(), Period.period_number.asc(), FacultyAssignment.class_id.asc())
            .all()
        )

        for entry in today_all_entries:
            p = entry.period
            c = entry.assignment.class_section
            s_subj = entry.assignment.subject
            regular_fac = entry.assignment.display_faculty_name

            sub = sub_map.get((entry.assignment.class_id, entry.period_id))
            is_sub = sub is not None
            effective_fac = f"{sub.substitute_faculty.full_name} (Substitute)" if is_sub else regular_fac
            sub_name = sub.substitute_faculty.full_name if is_sub else None

            session = (
                db.query(ClassSession)
                .filter(ClassSession.timetable_entry_id == entry.id, ClassSession.date == today_str)
                .first()
            )
            if session:
                session_status = session.status.value if hasattr(session.status, "value") else str(session.status)
            elif current_time_str > p.end_time:
                session_status = "COMPLETED"
            elif p.start_time <= current_time_str <= p.end_time:
                session_status = "IN_PROGRESS"
            else:
                session_status = "UPCOMING"

            item = {
                "timetable_entry_id": entry.id,
                "class_id": c.id,
                "class_name": c.name,
                "academic_year": c.academic_year if hasattr(c, "academic_year") else "",
                "subject_id": s_subj.id,
                "subject_name": s_subj.name,
                "subject_code": s_subj.code if hasattr(s_subj, "code") else "",
                "period_id": p.id,
                "period_number": p.period_number,
                "period_name": p.name,
                "start_time": p.start_time,
                "end_time": p.end_time,
                "scheduled_faculty_name": regular_fac,
                "effective_faculty_name": effective_fac,
                "substitute_faculty_name": sub_name,
                "is_substituted": is_sub,
                "status": session_status,
                "room": entry.room,
            }

            today_classes.append(item)

            if p.start_time <= current_time_str <= p.end_time:
                ongoing_classes.append(item)
            elif current_time_str < p.start_time:
                upcoming_classes.append(item)"""

assert old_section in content.replace('\r\n', '\n'), "Could not find old_section in content"
content_unix = content.replace('\r\n', '\n')
content_unix = content_unix.replace(old_section, new_section)

# 2. Update dashboard return dict
old_metrics = """        "metrics": {
            "total_students": total_students,
            "total_faculty": total_faculty,
            "total_classes": total_classes,
            "total_subjects": total_subjects,
            "attendance_shortage_alerts": shortage_count,
            "pending_tickets_count": pending_tickets,
            "unread_ticket_replies_count": unread_ticket_replies,
            "unread_notifications_count": unread_notifs,
        },"""

new_metrics = """        "metrics": {
            "total_students": total_students,
            "total_faculty": total_faculty,
            "total_classes": total_classes,
            "total_subjects": total_subjects,
            "today_classes_count": len(today_classes),
            "pending_attendance_count": len(unmarked_classes),
            "attendance_shortage_alerts": shortage_count,
            "pending_tickets_count": pending_tickets,
            "unread_ticket_replies_count": unread_ticket_replies,
            "unread_notifications_count": unread_notifs,
        },"""

assert old_metrics in content_unix, "Could not find old_metrics"
content_unix = content_unix.replace(old_metrics, new_metrics)

old_return_ongoing = """        "ongoing_classes": ongoing_classes,
        "upcoming_classes": upcoming_classes,"""

new_return_ongoing = """        "today_classes": today_classes,
        "today_classes_count": len(today_classes),
        "pending_attendance_count": len(unmarked_classes),
        "ongoing_classes": ongoing_classes,
        "upcoming_classes": upcoming_classes,"""

assert old_return_ongoing in content_unix, "Could not find old_return_ongoing"
content_unix = content_unix.replace(old_return_ongoing, new_return_ongoing)

# 3. Update get_hod_timetable entries & conflict detection
old_tt_loop = """        result.append({
            "id": te.id,
            "day_of_week": te.day_of_week,
            "period_id": te.period_id,
            "period_name": te.period.name,
            "period_number": te.period.period_number,
            "start_time": te.period.start_time,
            "end_time": te.period.end_time,
            "class_id": te.assignment.class_id,
            "class_name": te.assignment.class_section.name,
            "subject_id": te.assignment.subject_id,
            "subject_name": te.assignment.subject.name,
            "room": te.room,
            "regular_faculty": regular_faculty,
            "effective_faculty": effective_faculty,
            "is_substituted": is_substituted,
            "substitution": substitution_info,
        })

    return result"""

new_tt_loop = """        result.append({
            "id": te.id,
            "day_of_week": te.day_of_week,
            "period_id": te.period_id,
            "period_name": te.period.name,
            "period_number": te.period.period_number,
            "start_time": te.period.start_time,
            "end_time": te.period.end_time,
            "class_id": te.assignment.class_id,
            "class_name": te.assignment.class_section.name,
            "academic_year": te.assignment.class_section.academic_year if te.assignment and te.assignment.class_section else "—",
            "subject_id": te.assignment.subject_id,
            "subject_name": te.assignment.subject.name,
            "subject_code": te.assignment.subject.code if te.assignment and te.assignment.subject else "—",
            "faculty_employee_id": te.assignment.faculty.employee_id if te.assignment and te.assignment.faculty else None,
            "room": te.room or "—",
            "regular_faculty": regular_faculty,
            "effective_faculty": effective_faculty,
            "is_substituted": is_substituted,
            "substitution": substitution_info,
        })

    # Detect simultaneous faculty assignment conflicts within the same period
    fac_period_counts = {}
    for r in result:
        day_k = (r.get("day_of_week") or "").upper()
        p_k = r.get("period_id")
        fac_k = r.get("effective_faculty")
        if fac_k and fac_k not in ("Pending", "—"):
            k = (day_k, p_k, fac_k)
            fac_period_counts[k] = fac_period_counts.get(k, 0) + 1

    for r in result:
        day_k = (r.get("day_of_week") or "").upper()
        p_k = r.get("period_id")
        fac_k = r.get("effective_faculty")
        k = (day_k, p_k, fac_k)
        if fac_period_counts.get(k, 0) > 1:
            r["has_conflict"] = True
            r["conflict_detail"] = f"Simultaneous Assignment: {fac_k} is assigned to multiple classes in {r.get('period_name')} ({r.get('start_time')} - {r.get('end_time')})."
        else:
            r["has_conflict"] = False
            r["conflict_detail"] = None

    return result"""

assert old_tt_loop in content_unix, "Could not find old_tt_loop"
content_unix = content_unix.replace(old_tt_loop, new_tt_loop)

# Write back preserving CRLF
with open(path, 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(content_unix)

print("Successfully updated app/api/hod.py")
