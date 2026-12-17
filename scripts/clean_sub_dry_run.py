with open('app/api/admin.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Replace the top ones
text = text.replace("import_students(db, items, dry_run=sub_dry_run)", "import_students(db, items, dry_run=is_dry_run)")
text = text.replace("import_faculty(db, items, dry_run=sub_dry_run)", "import_faculty(db, items, dry_run=is_dry_run)")
text = text.replace("admin_import_classes(payload, dry_run=sub_dry_run", "admin_import_classes(payload, dry_run=is_dry_run")
text = text.replace("import_subjects(db, items, dry_run=sub_dry_run)", "import_subjects(db, items, dry_run=is_dry_run)")
text = text.replace("import_class_sections(db, items, dry_run=sub_dry_run)", "import_class_sections(db, items, dry_run=is_dry_run)")
text = text.replace("import_timetable(db, payload, dry_run=sub_dry_run)", "import_timetable(db, payload, dry_run=is_dry_run)")

with open('app/api/admin.py', 'w', encoding='utf-8') as f:
    f.write(text)

print("Cleaned up sub_dry_run across admin.py.")
