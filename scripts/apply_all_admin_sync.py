import sys

path = r"app/api/admin.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

replacements = [
    # create_assignment (unassigned_existing)
    (
        '''        db.commit()\n        db.refresh(unassigned_existing)\n        assignment = unassigned_existing\n    else:''',
        '''        db.commit()\n        db.refresh(unassigned_existing)\n        sync_bus.publish(entity="timetable", action="ASSIGNMENT_CREATE", entity_id=unassigned_existing.id, class_id=unassigned_existing.class_id)\n        assignment = unassigned_existing\n    else:'''
    ),
    # create_assignment (new)
    (
        '''        db.commit()\n        db.refresh(assignment)\n\n    auth_names = [f.full_name for f in assignment.all_authorized_faculty]''',
        '''        db.commit()\n        db.refresh(assignment)\n        sync_bus.publish(entity="timetable", action="ASSIGNMENT_CREATE", entity_id=assignment.id, class_id=assignment.class_id)\n\n    auth_names = [f.full_name for f in assignment.all_authorized_faculty]'''
    ),
    # update_assignment
    (
        '''    db.commit()\n    db.refresh(a)\n\n    auth_names = [f.full_name for f in a.all_authorized_faculty]''',
        '''    db.commit()\n    db.refresh(a)\n    sync_bus.publish(entity="timetable", action="ASSIGNMENT_UPDATE", entity_id=a.id, class_id=a.class_id)\n\n    auth_names = [f.full_name for f in a.all_authorized_faculty]'''
    ),
    # delete_assignment
    (
        '''    db.delete(a)\n    db.commit()\n    return {"message": "Assignment deleted successfully"}''',
        '''    db.delete(a)\n    db.commit()\n    sync_bus.publish(entity="timetable", action="ASSIGNMENT_DELETE", entity_id=assignment_id)\n    return {"message": "Assignment deleted successfully"}'''
    ),
    # create_timetable_entry
    (
        '''    db.commit()\n    db.refresh(entry)\n\n    return _build_timetable_out(entry)''',
        '''    db.commit()\n    db.refresh(entry)\n    sync_bus.publish(entity="timetable", action="CREATE", entity_id=entry.id)\n\n    return _build_timetable_out(entry)'''
    ),
    # update_timetable_entry
    (
        '''    _add_audit(\n        db, current_user.id, "UPDATE_TIMETABLE_ENTRY",\n        f"Updated timetable entry #{entry_id}: old: [{old_snapshot}] -> new: [{new_snapshot}]"\n    )\n    db.commit()\n    db.refresh(entry)''',
        '''    _add_audit(\n        db, current_user.id, "UPDATE_TIMETABLE_ENTRY",\n        f"Updated timetable entry #{entry_id}: old: [{old_snapshot}] -> new: [{new_snapshot}]"\n    )\n    db.commit()\n    db.refresh(entry)\n    sync_bus.publish(entity="timetable", action="UPDATE", entity_id=entry.id)'''
    ),
    # delete_timetable_entry
    (
        '''    db.delete(entry)\n    db.commit()\n    return {"message": "Timetable entry deleted successfully", "deleted_id": entry_id}''',
        '''    db.delete(entry)\n    db.commit()\n    sync_bus.publish(entity="timetable", action="DELETE", entity_id=entry_id)\n    return {"message": "Timetable entry deleted successfully", "deleted_id": entry_id}'''
    ),
    # move_timetable_entry
    (
        '''    _add_audit(\n        db, current_user.id, "MOVE_TIMETABLE_ENTRY",\n        f"Moved timetable entry #{entry_id} from [{old_slot}] to [{target_day} Period {data.target_period_id}]"\n    )\n    db.commit()\n    db.refresh(entry)''',
        '''    _add_audit(\n        db, current_user.id, "MOVE_TIMETABLE_ENTRY",\n        f"Moved timetable entry #{entry_id} from [{old_slot}] to [{target_day} Period {data.target_period_id}]"\n    )\n    db.commit()\n    db.refresh(entry)\n    sync_bus.publish(entity="timetable", action="MOVE", entity_id=entry.id)'''
    ),
    # duplicate_timetable_entry
    (
        '''    _add_audit(\n        db, current_user.id, "DUPLICATE_TIMETABLE_ENTRY",\n        f"Duplicated timetable entry #{entry_id} to new entry #{new_entry.id} on [{target_day} Period {data.target_period_id}]"\n    )\n    db.commit()\n    db.refresh(new_entry)''',
        '''    _add_audit(\n        db, current_user.id, "DUPLICATE_TIMETABLE_ENTRY",\n        f"Duplicated timetable entry #{entry_id} to new entry #{new_entry.id} on [{target_day} Period {data.target_period_id}]"\n    )\n    db.commit()\n    db.refresh(new_entry)\n    sync_bus.publish(entity="timetable", action="DUPLICATE", entity_id=new_entry.id)'''
    ),
    # reset_dev_timetable
    (
        '''    _add_audit(\n        db, current_user.id, "RESET_DEV_TIMETABLE",\n        f"Reset temporary development timetable for {target_label} (Created: {res['created_slots']}, Skipped: {res['skipped_existing']})"\n    )\n    db.commit()\n    return res''',
        '''    _add_audit(\n        db, current_user.id, "RESET_DEV_TIMETABLE",\n        f"Reset temporary development timetable for {target_label} (Created: {res['created_slots']}, Skipped: {res['skipped_existing']})"\n    )\n    db.commit()\n    sync_bus.publish(entity="timetable", action="RESET")\n    return res'''
    ),
    # update_class
    (
        '''    _add_audit(db, current_user.id, "UPDATE_CLASS", f"Updated class ID {class_id} to name={data.name}")\n    db.commit()\n    db.refresh(cs)''',
        '''    _add_audit(db, current_user.id, "UPDATE_CLASS", f"Updated class ID {class_id} to name={data.name}")\n    db.commit()\n    db.refresh(cs)\n    sync_bus.publish(entity="classes", action="UPDATE", entity_id=class_id)'''
    ),
    # update_subject
    (
        '''    _add_audit(db, current_user.id, "UPDATE_SUBJECT", f"Updated subject ID {subject_id} to code={code}")\n    db.commit()\n    db.refresh(sub)''',
        '''    _add_audit(db, current_user.id, "UPDATE_SUBJECT", f"Updated subject ID {subject_id} to code={code}")\n    db.commit()\n    db.refresh(sub)\n    sync_bus.publish(entity="subjects", action="UPDATE", entity_id=subject_id)'''
    ),
    # update_period
    (
        '''    _add_audit(db, current_user.id, "UPDATE_PERIOD", f"Updated period {period_id} to number={data.period_number}")\n    db.commit()\n    db.refresh(p)''',
        '''    _add_audit(db, current_user.id, "UPDATE_PERIOD", f"Updated period {period_id} to number={data.period_number}")\n    db.commit()\n    db.refresh(p)\n    sync_bus.publish(entity="periods", action="UPDATE", entity_id=period_id)\n    sync_bus.publish(entity="timetable", action="UPDATE")'''
    ),
]

success = 0
for orig, repl in replacements:
    if orig in text:
        text = text.replace(orig, repl, 1)
        success += 1
    else:
        print(f"[!] Target not found:\n{repr(orig[:60])}")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print(f"[+] Successfully applied {success}/{len(replacements)} sync_bus patches to app/api/admin.py!")
