with open('app/api/admin.py', 'r', encoding='utf-8') as f:
    text = f.read()

target = """            res_cls = import_class_sections(db, payload["classes"], dry_run=sub_dry_run)
            res_sub = import_subjects(db, payload["subjects"], dry_run=sub_dry_run)"""

replacement = """            res_cls = import_class_sections(db, payload["classes"], dry_run=is_dry_run)
            res_sub = import_subjects(db, payload["subjects"], dry_run=is_dry_run)"""

text = text.replace(target, replacement)

with open('app/api/admin.py', 'w', encoding='utf-8') as f:
    f.write(text)
print("Fixed lines in app/api/admin.py")
