import sys

path = r"app/api/admin.py"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

patches = [
    # students
    (
        '''        if not is_dry_run:
            _add_audit(db, current_user.id, "IMPORT_STUDENTS", f"Imported {res['imported']} students, skipped {res['skipped_existing']}")
            db.commit()''',
        '''        if not is_dry_run:
            _add_audit(db, current_user.id, "IMPORT_STUDENTS", f"Imported {res['imported']} students, skipped {res['skipped_existing']}")
            db.commit()
            sync_bus.publish(entity="students", action="IMPORT", count=res.get("imported", 0))'''
    ),
    # faculty
    (
        '''        if not is_dry_run:
            _add_audit(db, current_user.id, "IMPORT_FACULTY", f"Imported {res['imported']} faculty, skipped {res['skipped_existing']}")
            db.commit()''',
        '''        if not is_dry_run:
            _add_audit(db, current_user.id, "IMPORT_FACULTY", f"Imported {res['imported']} faculty, skipped {res['skipped_existing']}")
            db.commit()
            sync_bus.publish(entity="faculty", action="IMPORT", count=res.get("imported", 0))'''
    ),
    # classes
    (
        '''        if not is_dry_run:
            _add_audit(db, current_user.id, "IMPORT_CLASSES", f"Imported {res['imported']} class sections, skipped {res['skipped_existing']}")
            db.commit()''',
        '''        if not is_dry_run:
            _add_audit(db, current_user.id, "IMPORT_CLASSES", f"Imported {res['imported']} class sections, skipped {res['skipped_existing']}")
            db.commit()
            sync_bus.publish(entity="classes", action="IMPORT", count=res.get("imported", 0))'''
    ),
    # timetable
    (
        '''        if not is_dry_run:
            _add_audit(db, current_user.id, "IMPORT_TIMETABLE", f"Imported {res.get('imported', 0)} timetable entries, skipped {res.get('skipped_existing', 0)}")
            db.commit()''',
        '''        if not is_dry_run:
            _add_audit(db, current_user.id, "IMPORT_TIMETABLE", f"Imported {res.get('imported', 0)} timetable entries, skipped {res.get('skipped_existing', 0)}")
            db.commit()
            sync_bus.publish(entity="timetable", action="IMPORT", count=res.get("imported", 0))'''
    ),
]

applied = 0
for orig, repl in patches:
    if orig in text:
        text = text.replace(orig, repl, 1)
        applied += 1
    else:
        print("[!] Not found:\n", repr(orig[:50]))

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print(f"[+] Applied {applied}/{len(patches)} import sync_bus patches!")
