path = 'app/api/admin_faculty_accountability.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

target = """            tt = sess.timetable_entry
            assign = tt.assignment if tt else None
            class_sec = assign.class_section if assign else None
            period = tt.period if tt else None
            c_id = class_sec.id if class_sec else 0
            p_id = period.id if period else 0"""

replacement = """            tt = sess.timetable_entry
            assign = tt.assignment if tt else None
            class_sec = assign.class_section if assign else None
            subject = assign.subject if assign else None
            period = tt.period if tt else None

            # Must be an actual academic class session with a class or subject
            if not class_sec and not subject:
                continue

            c_id = class_sec.id if class_sec else 0
            p_id = period.id if period else 0"""

assert target in content, "target not found"
content = content.replace(target, replacement, 1)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Updated Part B in admin_faculty_accountability.py!")
