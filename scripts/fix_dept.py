with open("mobile/lib/hod/screens/hod_dashboard_screen.dart", "r", encoding="utf-8") as f:
    text = f.read()

text = text.replace('classes in $dept.', 'classes in ${data.department}.')

with open("mobile/lib/hod/screens/hod_dashboard_screen.dart", "w", encoding="utf-8") as f:
    f.write(text)

print("Fixed line 518")
