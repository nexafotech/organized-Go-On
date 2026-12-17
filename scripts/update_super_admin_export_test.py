with open("tests/test_super_admin_exports.py", "r", encoding="utf-8") as f:
    code = f.read()

target = '''PAGES = [
    "dashboard",
    "students",
    "faculty",
    "attendance",
    "sessions",
    "biometrics",
    "academic",
    "timetable",
    "assignments",
    "users",
    "settings",
    "notifications",
    "bulk-import",
    "password-control",
    "audit",
    "advisors",
    "app-updates",
]'''

replacement = '''PAGES = [
    "dashboard",
    "students",
    "faculty",
    "attendance",
    "sessions",
    "biometrics",
    "academic",
    "timetable",
    "assignments",
    "users",
    "settings",
    "notifications",
    "bulk-import",
    "password-control",
    "audit",
    "advisors",
    "app-updates",
    "faculty-accountability",
    "principal-management",
    "hod-management",
    "support-tickets",
]'''

if target in code:
    code = code.replace(target, replacement)
    with open("tests/test_super_admin_exports.py", "w", encoding="utf-8", newline="\r\n") as f:
        f.write(code)
    print("Updated tests/test_super_admin_exports.py")
else:
    print("Target not found in tests/test_super_admin_exports.py")
