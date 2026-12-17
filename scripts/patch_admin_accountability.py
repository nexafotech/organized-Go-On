with open("app/api/admin_faculty_accountability.py", "r", encoding="utf-8") as f:
    c = f.read()

# 1. Update lines 467-555 in get_accountability_register
old_block1 = """                    is_sub = False
                    sub_reason = None
                    if sub and sub.substitute_faculty_id == (actual_fac.id if actual_fac else None):
                        is_sub = True
                        sub_reason = sub.reason
                    elif sched_fac and actual_fac and sched_fac.id != actual_fac.id:
                        is_sub = True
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
                        "other_count": max(0, other_count),
                        "total_expected_students": expected_students,
                        "total_recorded_students": rec_count,
                        "completion_status": status_str,
                    })
                else:
                    # Slot scheduled, but no session started -> PENDING
                    is_sub = False
                    sub_reason = None
                    if sub and sub.substitute_faculty:
                        is_sub = True
                        sub_reason = f"Designated Substitute: {sub.substitute_faculty.full_name} ({sub.reason or 'Scheduled'})"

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
                        "substitute_faculty_name": sub.substitute_faculty.full_name if sub and sub.substitute_faculty else None,
                        "substitution_reason": sub_reason,
                        "marked_faculty_id": None,
                        "marked_faculty_name": "Not Marked (Pending)",
                        "marked_faculty_employee_id": "N/A","""

new_block1 = """                    is_sub = False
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
                        "marked_faculty_employee_id": "N/A","""

assert old_block1 in c, "old_block1 not found in app/api/admin_faculty_accountability.py"
c = c.replace(old_block1, new_block1, 1)

# 2. Update get_accountability_session_detail substitution dict
old_detail_sub = """        "substitution": {
            "is_substitute": is_substitute,
            "substitute_faculty_name": sub_faculty_name,
            "reason": sub_reason,
        },"""

new_detail_sub = """        "substitution": {
            "is_substitute": is_substitute,
            "substitution_id": sub.id if (tt_entry and slot_date and 'sub' in locals() and sub) else None,
            "substitute_faculty_id": sub.substitute_faculty_id if (tt_entry and slot_date and 'sub' in locals() and sub) else (actual_fac.id if is_substitute and actual_fac else None),
            "substitute_faculty_name": sub_faculty_name,
            "substitute_faculty_employee_id": sub.substitute_faculty.employee_id if (tt_entry and slot_date and 'sub' in locals() and sub and sub.substitute_faculty) else (actual_fac.employee_id if is_substitute and actual_fac else "N/A"),
            "status": sub.status.value if (tt_entry and slot_date and 'sub' in locals() and sub and hasattr(sub.status, "value")) else ("CONFIRMED" if is_substitute else None),
            "reason": sub_reason,
        },"""

assert old_detail_sub in c, "old_detail_sub not found in app/api/admin_faculty_accountability.py"
c = c.replace(old_detail_sub, new_detail_sub, 1)

with open("app/api/admin_faculty_accountability.py", "w", encoding="utf-8") as f:
    f.write(c)

print("Successfully updated app/api/admin_faculty_accountability.py!")
