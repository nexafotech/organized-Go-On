"""
Precise patch script to insert sync_bus.publish calls into all backend mutation points.
"""

def patch_file(filepath, replacements):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    changed = False
    for target, rep in replacements:
        if rep in content:
            print(f"[{filepath}] Already patched!")
            continue
        if target not in content:
            print(f"[{filepath}] WARNING: Target not found:\n{target[:60]}...")
            continue
        content = content.replace(target, rep, 1)
        changed = True
        print(f"[{filepath}] Successfully patched target!")

    if changed:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"[{filepath}] Saved changes.")
    else:
        print(f"[{filepath}] No changes made.")

# 1. app/api/admin.py
admin_reps = [
    (
        '''    _add_audit(
        db, current_user.id, "UPDATE_STUDENT",
        f"Updated student #{student.id} ({student.full_name}): {', '.join(changes) if changes else 'no changes'}",
        target=student.roll_number
    )
    db.commit()
    db.refresh(student)''',
        '''    _add_audit(
        db, current_user.id, "UPDATE_STUDENT",
        f"Updated student #{student.id} ({student.full_name}): {', '.join(changes) if changes else 'no changes'}",
        target=student.roll_number
    )
    db.commit()
    db.refresh(student)
    sync_bus.publish(entity="students", action="UPDATE", entity_id=student.id, department=student.department, class_id=student.class_id)'''
    ),
    (
        '''    _add_audit(db, current_user.id, "DELETE_STUDENT", f"Removed student profile #{student.id} ({student.full_name})", target=student.roll_number)
    db.commit()''',
        '''    _add_audit(db, current_user.id, "DELETE_STUDENT", f"Removed student profile #{student.id} ({student.full_name})", target=student.roll_number)
    db.commit()
    sync_bus.publish(entity="students", action="DELETE", entity_id=student_id)'''
    ),
    (
        '''    _add_audit(
        db, current_user.id, "ASSIGN_CLASS_ADVISOR",
        f"Assigned faculty #{faculty.id} ({faculty.full_name}, {faculty.employee_id}) as Class Advisor for class '{cs.name}' (previous: {old_advisor_name})",
        target=cs.name
    )
    db.commit()
    db.refresh(cs)''',
        '''    _add_audit(
        db, current_user.id, "ASSIGN_CLASS_ADVISOR",
        f"Assigned faculty #{faculty.id} ({faculty.full_name}, {faculty.employee_id}) as Class Advisor for class '{cs.name}' (previous: {old_advisor_name})",
        target=cs.name
    )
    db.commit()
    db.refresh(cs)
    sync_bus.publish(entity="class_advisors", action="ASSIGN", class_id=class_id, faculty_id=faculty_id)'''
    )
]
patch_file("app/api/admin.py", admin_reps)

# 2. app/api/hod.py
hod_reps = [
    (
        '''from app.models.principal import PrincipalApprovalRequest, CollegeAnnouncement''',
        '''from app.models.principal import PrincipalApprovalRequest, CollegeAnnouncement\nfrom app.services.sync_bus import sync_bus'''
    ),
    (
        '''    db.commit()

    return {
        "message": f"Successfully created {len(created_substitutions)} substitution assignment(s).",''',
        '''    db.commit()
    sync_bus.publish(entity="substitutions", action="CREATE", department=dept, count=len(created_substitutions))

    return {
        "message": f"Successfully created {len(created_substitutions)} substitution assignment(s).",'''
    ),
    (
        '''    _add_audit(
        db, current_user.id, "CANCEL_SUBSTITUTION",
        f"Cancelled substitution #{sub.id} ({sub.date} P{sub.period_id}) for {sub.absent_faculty.full_name}. Reason: {data.reason}",
        target=f"SubID #{sub.id}"
    )

    db.commit()''',
        '''    _add_audit(
        db, current_user.id, "CANCEL_SUBSTITUTION",
        f"Cancelled substitution #{sub.id} ({sub.date} P{sub.period_id}) for {sub.absent_faculty.full_name}. Reason: {data.reason}",
        target=f"SubID #{sub.id}"
    )

    db.commit()
    sync_bus.publish(entity="substitutions", action="CANCEL", entity_id=sub.id, department=dept)'''
    )
]
patch_file("app/api/hod.py", hod_reps)

# 3. app/engines/attendance_engine.py
att_reps = [
    (
        '''    db.add(audit_log)
    db.commit()
    db.refresh(session)

    try:
        NotificationService.send_attendance_marking_notifications(
            db=db,''',
        '''    db.add(audit_log)
    db.commit()
    db.refresh(session)
    sync_bus.publish(entity="attendance", action="SUBMIT", session_id=session.id, class_id=class_id)

    try:
        NotificationService.send_attendance_marking_notifications(
            db=db,'''
    ),
    (
        '''    db.add(audit_log)
    db.commit()
    db.refresh(session)

    try:
        NotificationService.send_attendance_marking_notifications(
            db=db,
            session_id=session.id,
            action_type="ADVISOR_MARKING",''',
        '''    db.add(audit_log)
    db.commit()
    db.refresh(session)
    sync_bus.publish(entity="attendance", action="SUBMIT", session_id=session.id, class_id=entry.assignment.class_id if entry and entry.assignment else None)

    try:
        NotificationService.send_attendance_marking_notifications(
            db=db,
            session_id=session.id,
            action_type="ADVISOR_MARKING",'''
    )
]
patch_file("app/engines/attendance_engine.py", att_reps)

print("All mutation sync hooks successfully inserted!")
