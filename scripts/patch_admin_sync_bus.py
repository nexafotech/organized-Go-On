import sys

path = r"app/api/admin.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

patches = [
    # 1. create_faculty
    (
        '''    _add_audit(db, current_user.id, "CREATE_FACULTY",
               f"Created faculty: {data.full_name} (employee_id={data.employee_id}, username={data.username})")
    db.commit()
    db.refresh(faculty)''',
        '''    _add_audit(db, current_user.id, "CREATE_FACULTY",
               f"Created faculty: {data.full_name} (employee_id={data.employee_id}, username={data.username})")
    db.commit()
    db.refresh(faculty)
    sync_bus.publish(entity="faculty", action="CREATE", entity_id=faculty.id, department=faculty.department)'''
    ),
    # 2. disable_faculty
    (
        '''    _add_audit(db, current_user.id, "DISABLE_FACULTY", f"Disabled faculty: {faculty.full_name} (ID {faculty_id})")
    db.commit()
    return {"message": f"Faculty {faculty.full_name} disabled successfully", "faculty_id": faculty_id, "is_active": False}''',
        '''    _add_audit(db, current_user.id, "DISABLE_FACULTY", f"Disabled faculty: {faculty.full_name} (ID {faculty_id})")
    db.commit()
    sync_bus.publish(entity="faculty", action="DISABLE", entity_id=faculty.id, department=faculty.department)
    return {"message": f"Faculty {faculty.full_name} disabled successfully", "faculty_id": faculty_id, "is_active": False}'''
    ),
    # 3. enable_faculty
    (
        '''    _add_audit(db, current_user.id, "ENABLE_FACULTY", f"Enabled faculty: {faculty.full_name} (ID {faculty_id})")
    db.commit()
    return {"message": f"Faculty {faculty.full_name} enabled successfully", "faculty_id": faculty_id, "is_active": True}''',
        '''    _add_audit(db, current_user.id, "ENABLE_FACULTY", f"Enabled faculty: {faculty.full_name} (ID {faculty_id})")
    db.commit()
    sync_bus.publish(entity="faculty", action="ENABLE", entity_id=faculty.id, department=faculty.department)
    return {"message": f"Faculty {faculty.full_name} enabled successfully", "faculty_id": faculty_id, "is_active": True}'''
    ),
    # 4. toggle_faculty_active
    (
        '''    action = "ENABLE_FACULTY" if user.is_active else "DISABLE_FACULTY"
    _add_audit(db, current_user.id, action, f"Faculty ID {faculty_id} ({faculty.full_name}) active status set to {user.is_active}")
    db.commit()
    return {"message": f"Faculty {'enabled' if user.is_active else 'disabled'} successfully", "faculty_id": faculty_id, "is_active": user.is_active}''',
        '''    action = "ENABLE_FACULTY" if user.is_active else "DISABLE_FACULTY"
    _add_audit(db, current_user.id, action, f"Faculty ID {faculty_id} ({faculty.full_name}) active status set to {user.is_active}")
    db.commit()
    sync_bus.publish(entity="faculty", action="UPDATE", entity_id=faculty.id, department=faculty.department)
    return {"message": f"Faculty {'enabled' if user.is_active else 'disabled'} successfully", "faculty_id": faculty_id, "is_active": user.is_active}'''
    ),
    # 5. delete_faculty
    (
        '''    _add_audit(db, current_user.id, "DELETE_FACULTY", f"Removed faculty profile #{faculty.id} ({faculty.full_name})", target=faculty.employee_id)
    db.commit()
    return {"message": f"Faculty '{faculty.full_name}' removed successfully.", "faculty_id": faculty.id}''',
        '''    _add_audit(db, current_user.id, "DELETE_FACULTY", f"Removed faculty profile #{faculty.id} ({faculty.full_name})", target=faculty.employee_id)
    dept_to_pub = faculty.department
    db.commit()
    sync_bus.publish(entity="faculty", action="DELETE", entity_id=faculty_id, department=dept_to_pub)
    return {"message": f"Faculty '{faculty.full_name}' removed successfully.", "faculty_id": faculty.id}'''
    ),
    # 6. disable_student
    (
        '''    _add_audit(db, current_user.id, "DISABLE_STUDENT", f"Disabled student: {student.full_name} (ID {student_id})")
    db.commit()
    return {"message": f"Student {student.full_name} disabled successfully", "student_id": student_id, "is_active": False}''',
        '''    _add_audit(db, current_user.id, "DISABLE_STUDENT", f"Disabled student: {student.full_name} (ID {student_id})")
    db.commit()
    sync_bus.publish(entity="students", action="DISABLE", entity_id=student.id, department=student.department, class_id=student.class_id)
    return {"message": f"Student {student.full_name} disabled successfully", "student_id": student_id, "is_active": False}'''
    ),
    # 7. enable_student
    (
        '''    _add_audit(db, current_user.id, "ENABLE_STUDENT", f"Enabled student: {student.full_name} (ID {student_id})")
    db.commit()
    return {"message": f"Student {student.full_name} enabled successfully", "student_id": student_id, "is_active": True}''',
        '''    _add_audit(db, current_user.id, "ENABLE_STUDENT", f"Enabled student: {student.full_name} (ID {student_id})")
    db.commit()
    sync_bus.publish(entity="students", action="ENABLE", entity_id=student.id, department=student.department, class_id=student.class_id)
    return {"message": f"Student {student.full_name} enabled successfully", "student_id": student_id, "is_active": True}'''
    ),
    # 8. toggle_student_active
    (
        '''    action = "ENABLE_STUDENT" if student.is_active else "DISABLE_STUDENT"
    _add_audit(db, current_user.id, action, f"Student ID {student_id} ({student.full_name}) active status set to {student.is_active}")
    db.commit()
    return {"message": f"Student {'enabled' if student.is_active else 'disabled'} successfully", "student_id": student_id, "is_active": student.is_active}''',
        '''    action = "ENABLE_STUDENT" if student.is_active else "DISABLE_STUDENT"
    _add_audit(db, current_user.id, action, f"Student ID {student_id} ({student.full_name}) active status set to {student.is_active}")
    db.commit()
    sync_bus.publish(entity="students", action="UPDATE", entity_id=student.id, department=student.department, class_id=student.class_id)
    return {"message": f"Student {'enabled' if student.is_active else 'disabled'} successfully", "student_id": student_id, "is_active": student.is_active}'''
    ),
    # 9. create_class
    (
        '''    _add_audit(db, current_user.id, "CREATE_CLASS", f"Created class: {data.name}")
    db.commit()
    db.refresh(new_class)''',
        '''    _add_audit(db, current_user.id, "CREATE_CLASS", f"Created class: {data.name}")
    db.commit()
    db.refresh(new_class)
    sync_bus.publish(entity="classes", action="CREATE", entity_id=new_class.id)'''
    ),
    # 10. remove_class_advisor
    (
        '''    target_class.class_advisor_id = None
    _add_audit(db, current_user.id, "REMOVE_CLASS_ADVISOR", f"Removed class advisor from class {target_class.name} (ID {class_id})")
    db.commit()''',
        '''    target_class.class_advisor_id = None
    _add_audit(db, current_user.id, "REMOVE_CLASS_ADVISOR", f"Removed class advisor from class {target_class.name} (ID {class_id})")
    db.commit()
    sync_bus.publish(entity="class_advisors", action="REMOVE", class_id=class_id)'''
    ),
    # 11. delete_class
    (
        '''    _add_audit(db, current_user.id, "DELETE_CLASS", f"Deleted class: {target_class.name} (ID {class_id})")
    db.delete(target_class)
    db.commit()''',
        '''    _add_audit(db, current_user.id, "DELETE_CLASS", f"Deleted class: {target_class.name} (ID {class_id})")
    db.delete(target_class)
    db.commit()
    sync_bus.publish(entity="classes", action="DELETE", entity_id=class_id)'''
    ),
    # 12. create_subject
    (
        '''    _add_audit(db, current_user.id, "CREATE_SUBJECT", f"Created subject: {data.name} ({data.code})")
    db.commit()
    db.refresh(new_subject)''',
        '''    _add_audit(db, current_user.id, "CREATE_SUBJECT", f"Created subject: {data.name} ({data.code})")
    db.commit()
    db.refresh(new_subject)
    sync_bus.publish(entity="subjects", action="CREATE", entity_id=new_subject.id)'''
    ),
    # 13. delete_subject
    (
        '''    _add_audit(db, current_user.id, "DELETE_SUBJECT", f"Deleted subject: {target_subject.name} (ID {subject_id})")
    db.delete(target_subject)
    db.commit()''',
        '''    _add_audit(db, current_user.id, "DELETE_SUBJECT", f"Deleted subject: {target_subject.name} (ID {subject_id})")
    db.delete(target_subject)
    db.commit()
    sync_bus.publish(entity="subjects", action="DELETE", entity_id=subject_id)'''
    ),
    # 14. create_period
    (
        '''    _add_audit(db, current_user.id, "CREATE_PERIOD", f"Created period: {data.name} (order {data.order_index})")
    db.commit()
    db.refresh(new_period)''',
        '''    _add_audit(db, current_user.id, "CREATE_PERIOD", f"Created period: {data.name} (order {data.order_index})")
    db.commit()
    db.refresh(new_period)
    sync_bus.publish(entity="periods", action="CREATE", entity_id=new_period.id)
    sync_bus.publish(entity="timetable", action="UPDATE")'''
    ),
    # 15. delete_period
    (
        '''    _add_audit(db, current_user.id, "DELETE_PERIOD", f"Deleted period ID {period_id}")
    db.delete(period)
    db.commit()''',
        '''    _add_audit(db, current_user.id, "DELETE_PERIOD", f"Deleted period ID {period_id}")
    db.delete(period)
    db.commit()
    sync_bus.publish(entity="periods", action="DELETE", entity_id=period_id)
    sync_bus.publish(entity="timetable", action="UPDATE")'''
    ),
    # 16. create_assignment
    (
        '''    _add_audit(db, current_user.id, "CREATE_ASSIGNMENT",
               f"Assigned faculty #{data.faculty_id} to subject #{data.subject_id} for class #{data.class_id}")
    db.commit()
    db.refresh(assignment)''',
        '''    _add_audit(db, current_user.id, "CREATE_ASSIGNMENT",
               f"Assigned faculty #{data.faculty_id} to subject #{data.subject_id} for class #{data.class_id}")
    db.commit()
    db.refresh(assignment)
    sync_bus.publish(entity="timetable", action="ASSIGNMENT_CREATE", entity_id=assignment.id, class_id=assignment.class_id)'''
    ),
    # 17. update_assignment
    (
        '''    _add_audit(db, current_user.id, "UPDATE_ASSIGNMENT", f"Updated faculty assignment #{assignment_id}")
    db.commit()
    db.refresh(assignment)''',
        '''    _add_audit(db, current_user.id, "UPDATE_ASSIGNMENT", f"Updated faculty assignment #{assignment_id}")
    db.commit()
    db.refresh(assignment)
    sync_bus.publish(entity="timetable", action="ASSIGNMENT_UPDATE", entity_id=assignment.id, class_id=assignment.class_id)'''
    ),
    # 18. delete_assignment
    (
        '''    _add_audit(db, current_user.id, "DELETE_ASSIGNMENT", f"Deleted assignment #{assignment_id}")
    db.commit()''',
        '''    _add_audit(db, current_user.id, "DELETE_ASSIGNMENT", f"Deleted assignment #{assignment_id}")
    db.commit()
    sync_bus.publish(entity="timetable", action="ASSIGNMENT_DELETE", entity_id=assignment_id)'''
    ),
    # 19. create_timetable_entry
    (
        '''    _add_audit(db, current_user.id, "CREATE_TIMETABLE_ENTRY",
               f"Added timetable entry: {entry.day_of_week} P{entry.period_id} Assignment #{entry.assignment_id}")
    db.commit()
    db.refresh(entry)''',
        '''    _add_audit(db, current_user.id, "CREATE_TIMETABLE_ENTRY",
               f"Added timetable entry: {entry.day_of_week} P{entry.period_id} Assignment #{entry.assignment_id}")
    db.commit()
    db.refresh(entry)
    sync_bus.publish(entity="timetable", action="CREATE", entity_id=entry.id)'''
    ),
    # 20. update_timetable_entry
    (
        '''    _add_audit(db, current_user.id, "UPDATE_TIMETABLE_ENTRY",
               f"Updated timetable entry #{entry_id}: {entry.day_of_week} P{entry.period_id} Assignment #{entry.assignment_id}")
    db.commit()
    db.refresh(entry)''',
        '''    _add_audit(db, current_user.id, "UPDATE_TIMETABLE_ENTRY",
               f"Updated timetable entry #{entry_id}: {entry.day_of_week} P{entry.period_id} Assignment #{entry.assignment_id}")
    db.commit()
    db.refresh(entry)
    sync_bus.publish(entity="timetable", action="UPDATE", entity_id=entry.id)'''
    ),
    # 21. delete_timetable_entry
    (
        '''    _add_audit(db, current_user.id, "DELETE_TIMETABLE_ENTRY",
               f"Deleted timetable entry #{entry_id}: {entry.day_of_week} P{entry.period_id}")
    db.commit()''',
        '''    _add_audit(db, current_user.id, "DELETE_TIMETABLE_ENTRY",
               f"Deleted timetable entry #{entry_id}: {entry.day_of_week} P{entry.period_id}")
    db.commit()
    sync_bus.publish(entity="timetable", action="DELETE", entity_id=entry_id)'''
    ),
    # 22. move_timetable_entry
    (
        '''    _add_audit(db, current_user.id, "MOVE_TIMETABLE_ENTRY",
               f"Moved entry #{entry_id} from {orig_day} P{orig_p} to {entry.day_of_week} P{entry.period_id}")
    db.commit()
    db.refresh(entry)''',
        '''    _add_audit(db, current_user.id, "MOVE_TIMETABLE_ENTRY",
               f"Moved entry #{entry_id} from {orig_day} P{orig_p} to {entry.day_of_week} P{entry.period_id}")
    db.commit()
    db.refresh(entry)
    sync_bus.publish(entity="timetable", action="MOVE", entity_id=entry.id)'''
    ),
    # 23. duplicate_timetable_entry
    (
        '''    _add_audit(db, current_user.id, "DUPLICATE_TIMETABLE_ENTRY",
               f"Duplicated entry #{entry_id} to {new_entry.day_of_week} P{new_entry.period_id} (new #{new_entry.id})")
    db.commit()
    db.refresh(new_entry)''',
        '''    _add_audit(db, current_user.id, "DUPLICATE_TIMETABLE_ENTRY",
               f"Duplicated entry #{entry_id} to {new_entry.day_of_week} P{new_entry.period_id} (new #{new_entry.id})")
    db.commit()
    db.refresh(new_entry)
    sync_bus.publish(entity="timetable", action="DUPLICATE", entity_id=new_entry.id)'''
    ),
    # 24. reset_dev_timetable
    (
        '''    _add_audit(db, current_user.id, "RESET_DEV_TIMETABLE",
               f"Reset timetable to default development schedule ({len(created_entries)} entries)")
    db.commit()''',
        '''    _add_audit(db, current_user.id, "RESET_DEV_TIMETABLE",
               f"Reset timetable to default development schedule ({len(created_entries)} entries)")
    db.commit()
    sync_bus.publish(entity="timetable", action="RESET")'''
    ),
    # 25. update_class
    (
        '''    _add_audit(db, current_user.id, "UPDATE_CLASS", f"Updated class #{class_id}: {target_class.name}")
    db.commit()
    db.refresh(target_class)''',
        '''    _add_audit(db, current_user.id, "UPDATE_CLASS", f"Updated class #{class_id}: {target_class.name}")
    db.commit()
    db.refresh(target_class)
    sync_bus.publish(entity="classes", action="UPDATE", entity_id=class_id)'''
    ),
    # 26. update_subject
    (
        '''    _add_audit(db, current_user.id, "UPDATE_SUBJECT", f"Updated subject #{subject_id}: {subj.name} ({subj.code})")
    db.commit()
    db.refresh(subj)''',
        '''    _add_audit(db, current_user.id, "UPDATE_SUBJECT", f"Updated subject #{subject_id}: {subj.name} ({subj.code})")
    db.commit()
    db.refresh(subj)
    sync_bus.publish(entity="subjects", action="UPDATE", entity_id=subject_id)'''
    ),
    # 27. update_period
    (
        '''    _add_audit(db, current_user.id, "UPDATE_PERIOD", f"Updated period #{period_id}: {p.name}")
    db.commit()
    db.refresh(p)''',
        '''    _add_audit(db, current_user.id, "UPDATE_PERIOD", f"Updated period #{period_id}: {p.name}")
    db.commit()
    db.refresh(p)
    sync_bus.publish(entity="periods", action="UPDATE", entity_id=period_id)
    sync_bus.publish(entity="timetable", action="UPDATE")'''
    ),
]

success_count = 0
for target, replacement in patches:
    if target in text:
        text = text.replace(target, replacement, 1)
        success_count += 1
    else:
        print(f"[!] Warning: target not found:\n{target[:60]}...")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print(f"[+] Successfully applied {success_count}/{len(patches)} sync_bus patches to app/api/admin.py!")
