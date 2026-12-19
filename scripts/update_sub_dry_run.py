with open('app/api/admin.py', 'r', encoding='utf-8') as f:
    text = f.read()

old_call = """            savepoint = None
            if is_dry_run:
                savepoint = db.begin_nested()"""

new_call = """            savepoint = None
            if is_dry_run:
                savepoint = db.begin_nested()
            sub_dry_run = False if savepoint is not None else is_dry_run"""

text = text.replace(old_call, new_call)
text = text.replace('dry_run=is_dry_run', 'dry_run=sub_dry_run')

with open('app/api/admin.py', 'w', encoding='utf-8') as f:
    f.write(text)
print("Updated sub_dry_run in admin.py")
