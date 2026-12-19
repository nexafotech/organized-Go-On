# 1. Update app/api/principal.py
with open("app/api/principal.py", "r", encoding="utf-8") as f:
    text = f.read()

if "import io\n" not in text:
    text = "import io\n" + text

text = text.replace("AttendanceStatus.EXCUSED", "AttendanceStatus.OD")
text = text.replace('excused_count = sum(1 for r in records if r.status == AttendanceStatus.EXCUSED)', 'excused_count = sum(1 for r in records if r.status == AttendanceStatus.OD)')

with open("app/api/principal.py", "w", encoding="utf-8") as f:
    f.write(text)
print("Updated app/api/principal.py")

# 2. Update tests/test_principal_admin_complete.py
with open("tests/test_principal_admin_complete.py", "r", encoding="utf-8") as f:
    text = f.read()

text = text.replace('register_number=f"REG-{user.username}",\n', '')
text = text.replace('register_number=f"REG-{user.username}",\r\n', '')

with open("tests/test_principal_admin_complete.py", "w", encoding="utf-8") as f:
    f.write(text)
print("Updated tests/test_principal_admin_complete.py")
