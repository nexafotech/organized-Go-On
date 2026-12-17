# 1. Update app/services/principal_export_service.py
with open("app/services/principal_export_service.py", "r", encoding="utf-8") as f:
    text = f.read()

text = text.replace("AttendanceStatus.LATE", "AttendanceStatus.OD")
text = text.replace(
    'sess.subject.name if sess and sess.subject else "Class Session"',
    'sess.timetable_entry.assignment.subject.name if (sess and sess.timetable_entry and sess.timetable_entry.assignment and sess.timetable_entry.assignment.subject) else "Class Session"'
)

with open("app/services/principal_export_service.py", "w", encoding="utf-8") as f:
    f.write(text)
print("Updated principal_export_service.py")

# 2. Update app/api/principal.py
with open("app/api/principal.py", "r", encoding="utf-8") as f:
    text = f.read()

# Replace AttendanceStatus.LATE with AttendanceStatus.OD
text = text.replace("AttendanceStatus.LATE", "AttendanceStatus.OD")

# Replace sess.subject.name and sess.period.name
text = text.replace(
    's.subject.name if s.subject else "Class Session"',
    's.timetable_entry.assignment.subject.name if (s.timetable_entry and s.timetable_entry.assignment and s.timetable_entry.assignment.subject) else "Class Session"'
)
text = text.replace(
    's.period.name if s.period else "Standard Period"',
    's.timetable_entry.period.name if (s.timetable_entry and s.timetable_entry.period) else "Standard Period"'
)

# AuditLog created_at -> timestamp
text = text.replace("AuditLog.created_at.desc()", "AuditLog.timestamp.desc()")
text = text.replace("l.created_at.isoformat() if l.created_at else None", "l.timestamp.isoformat() if l.timestamp else None")

with open("app/api/principal.py", "w", encoding="utf-8") as f:
    f.write(text)
print("Updated app/api/principal.py")

# 3. Update tests/test_principal_admin_complete.py
with open("tests/test_principal_admin_complete.py", "r", encoding="utf-8") as f:
    text = f.read()

# In get_token, support Student record
old_get_token = """    # Ensure linked faculty profile exists if applicable
    if role in [UserRole.FACULTY, UserRole.HOD, UserRole.PRINCIPAL]:"""

new_get_token = """    # Ensure linked student profile exists if applicable
    if role == UserRole.STUDENT:
        stu = db.query(Student).filter(Student.user_id == user.id).first()
        if not stu:
            stu = Student(
                user_id=user.id,
                register_number=f"REG-{user.username}",
                roll_number=f"ROLL-{user.username}",
                full_name=f"Student {user.username.capitalize()}",
                department=dept_or_inst,
                is_active=True
            )
            db.add(stu)
            db.commit()

    # Ensure linked faculty profile exists if applicable
    if role in [UserRole.FACULTY, UserRole.HOD, UserRole.PRINCIPAL]:"""

text = text.replace(old_get_token, new_get_token)

# In test_10, refresh db_session
old_test_10 = """    # Principal closes ticket
    res3 = client.post(
        f"/api/v1/principal/support-tickets/{ticket.id}/close",
        headers={"Authorization": f"Bearer {prin_token}"}
    )
    assert res3.status_code == 200
    assert db_session.query(SupportTicket).filter(SupportTicket.id == ticket.id).first().status == TicketStatus.CLOSED"""

new_test_10 = """    # Principal closes ticket
    res3 = client.post(
        f"/api/v1/principal/support-tickets/{ticket.id}/close",
        headers={"Authorization": f"Bearer {prin_token}"}
    )
    assert res3.status_code == 200
    db_session.expire_all()
    closed_ticket = db_session.query(SupportTicket).filter(SupportTicket.id == ticket.id).first()
    assert closed_ticket.status == TicketStatus.CLOSED"""

text = text.replace(old_test_10, new_test_10)

with open("tests/test_principal_admin_complete.py", "w", encoding="utf-8") as f:
    f.write(text)
print("Updated tests/test_principal_admin_complete.py")
