with open('app/engines/attendance_engine.py', 'r', encoding='utf-8') as f:
    text = f.read()

target = """    # No confirmed substitution: check regular assignment authorization
    if entry.assignment and entry.assignment.is_faculty_authorized(faculty_id):
        return (True, None)"""

replacement = """    # Check cross-department authorization for HOD-role faculty
    from app.models.user import Faculty, UserRole
    from app.models.student import Student
    faculty = db.query(Faculty).filter(Faculty.id == faculty_id).first()
    if faculty and faculty.user and faculty.user.role == UserRole.HOD:
        hod_dept = (faculty.department or '').strip()
        class_id = entry.assignment.class_id if entry.assignment else None
        if class_id:
            dept_match = db.query(Student.id).filter(
                Student.class_id == class_id,
                Student.department == hod_dept
            ).first()
            if not dept_match and (not sub or sub.department != hod_dept):
                return (False, f"HOD is not authorized to teach classes outside '{hod_dept}'.")

    # No confirmed substitution: check regular assignment authorization
    if entry.assignment and entry.assignment.is_faculty_authorized(faculty_id):
        return (True, None)"""

target_crlf = target.replace('\n', '\r\n')
replacement_crlf = replacement.replace('\n', '\r\n')

if target in text:
    text = text.replace(target, replacement)
    print("Replaced LF")
elif target_crlf in text:
    text = text.replace(target_crlf, replacement_crlf)
    print("Replaced CRLF")
else:
    print("Target not found!")

with open('app/engines/attendance_engine.py', 'w', encoding='utf-8') as f:
    f.write(text)
print("Finished writing attendance_engine.py")
