with open("app/api/admin_settings.py", "r", encoding="utf-8") as f:
    code = f.read()

old_line = 'user_name = log.user.full_name if (log.user and log.user.full_name) else (log.user.username if log.user else "Administrator")'
new_line = 'user_name = log.user.username if log.user else "Administrator"'

code = code.replace(old_line, new_line)

with open("app/api/admin_settings.py", "w", encoding="utf-8") as f:
    f.write(code)

print("SUCCESS: admin_settings.py user_name fixed")
