with open("tests/test_attendance_policy_redesign.py", "r", encoding="utf-8") as f:
    c = f.read()

c = c.replace(
    'create_access_token(subject=admin.username, role="ADMIN")',
    'create_access_token(subject=str(admin.id), role="ADMIN")'
)

with open("tests/test_attendance_policy_redesign.py", "w", encoding="utf-8") as f:
    f.write(c)

print("SUCCESS: updated subject in test_attendance_policy_redesign.py")
