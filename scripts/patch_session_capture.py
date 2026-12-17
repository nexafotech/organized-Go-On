def patch():
    with open('app/api/admin_faculty_accountability.py', 'r', encoding='utf-8') as f:
        content = f.read()

    newline = '\r\n' if '\r\n' in content else '\n'

    old_adhoc_loop = """    # B. Process any ad-hoc sessions not captured above
    for sess in actual_sessions:
        if not sess.timetable_entry_id:
            actual_fac = sess.submitted_by_faculty or sess.faculty
            records = sess.attendance_records or []
            rec_count = len(records)
            present_count = sum(1 for r in records if r.status == AttendanceStatus.PRESENT)
            absent_count = sum(1 for r in records if r.status == AttendanceStatus.ABSENT)
            od_count = sum(1 for r in records if r.status == AttendanceStatus.OD)

            status_str = "COMPLETED" if sess.status == SessionStatus.COMPLETED else ("PARTIAL" if rec_count > 0 else "PENDING")
            last_mod_name = _format_user_name(sess.last_modified_by)

            rows.append({
                "id": f"sess_{sess.id}",
                "session_id": sess.id,
                "timetable_entry_id": None,
                "date": sess.date,
                "institution": institution or "Main Campus",
                "department": actual_fac.department if actual_fac else "General",
                "academic_year": "2026-2027",
                "semester": "N/A",
                "class_id": 0,
                "class_name": "Ad-Hoc Session",
                "subject_id": None,
                "subject_code": "ADHOC",
                "subject_name": "Ad-Hoc Session",
                "period_id": 0,
                "period_name": "Special Session",
                "period_time": "N/A",
                "scheduled_faculty_id": actual_fac.id if actual_fac else None,
                "scheduled_faculty_name": actual_fac.full_name if actual_fac else "Unknown",
                "scheduled_faculty_employee_id": actual_fac.employee_id if actual_fac else "N/A",
                "is_substitute": False,
                "substitute_faculty_name": None,
                "substitution_reason": None,
                "marked_faculty_id": actual_fac.id if actual_fac else None,
                "marked_faculty_name": actual_fac.full_name if actual_fac else "Unknown",
                "marked_faculty_employee_id": actual_fac.employee_id if actual_fac else "N/A",
                "first_submitted_at": sess.first_submitted_at.isoformat() if sess.first_submitted_at else None,
                "last_modified_by_name": last_mod_name,
                "last_modified_at": sess.last_modified_at.isoformat() if sess.last_modified_at else None,
                "present_count": present_count,
                "absent_count": absent_count,
                "od_count": od_count,
                "other_count": 0,
                "total_expected_students": rec_count,
                "total_recorded_students": rec_count,
                "completion_status": status_str,
            })"""

    new_adhoc_loop = """    # B. Process any sessions not captured in the scheduled day matrix (e.g. ad-hoc or off-schedule)
    captured_session_ids = {r["session_id"] for r in rows if r.get("session_id")}
    for sess in actual_sessions:
        if sess.id not in captured_session_ids:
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
            })"""

    content = content.replace(old_adhoc_loop.replace('\n', newline), new_adhoc_loop.replace('\n', newline))

    with open('app/api/admin_faculty_accountability.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("admin_faculty_accountability.py updated with captured_session_ids.")

if __name__ == '__main__':
    patch()
