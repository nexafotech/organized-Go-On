with open("app/api/faculty_sessions.py", "r", encoding="utf-8") as f:
    c = f.read()

old_import = """from app.engines.attendance_engine import (
    start_class_session,
    get_session_details_with_roster,
    record_manual_attendance,
    complete_class_session
)"""

new_import = """from app.engines.attendance_engine import (
    start_class_session,
    get_session_details_with_roster,
    record_manual_attendance,
    complete_class_session,
    is_faculty_authorized_for_session
)"""

assert old_import in c, "old_import not found in app/api/faculty_sessions.py"
c = c.replace(old_import, new_import, 1)

old_validate = """    if session.faculty_id != faculty_id:
        is_auth = (
            session.timetable_entry
            and session.timetable_entry.assignment
            and session.timetable_entry.assignment.is_faculty_authorized(faculty_id)
        )
        if not is_auth:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to manage attendance for this timetable slot."
            )"""

new_validate = """    is_auth, reject_reason = is_faculty_authorized_for_session(db, session, faculty_id)
    if not is_auth:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=reject_reason or "You are not authorized to manage attendance for this timetable slot."
        )"""

assert old_validate in c, "old_validate not found in app/api/faculty_sessions.py"
c = c.replace(old_validate, new_validate, 1)

with open("app/api/faculty_sessions.py", "w", encoding="utf-8") as f:
    f.write(c)

print("Successfully updated app/api/faculty_sessions.py!")
