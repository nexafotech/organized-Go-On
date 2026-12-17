# 1. principal_dashboard_screen.dart
with open("mobile/lib/principal/screens/principal_dashboard_screen.dart", "r", encoding="utf-8") as f:
    s = f.read()

s = s.replace(
    "style: const TextStyle(color: Colors.white, fontSize: (metrics != null && metrics.todaySessionsCount > 0) ? 32 : 24, fontWeight: FontWeight.bold),",
    "style: TextStyle(color: Colors.white, fontSize: (metrics != null && metrics.todaySessionsCount > 0) ? 32 : 24, fontWeight: FontWeight.bold),"
)

with open("mobile/lib/principal/screens/principal_dashboard_screen.dart", "w", encoding="utf-8") as f:
    f.write(s)

# 2. principal_profile_screen.dart
with open("mobile/lib/principal/screens/principal_profile_screen.dart", "r", encoding="utf-8") as f:
    s = f.read()

s = s.replace("import '../../widgets/avatar/avatar_picker_sheet.dart';\n", "")
with open("mobile/lib/principal/screens/principal_profile_screen.dart", "w", encoding="utf-8") as f:
    f.write(s)

# 3. hod_profile_screen.dart
with open("mobile/lib/hod/screens/hod_profile_screen.dart", "r", encoding="utf-8") as f:
    s = f.read()

s = s.replace("import '../../widgets/avatar/avatar_picker_sheet.dart';\n", "")
with open("mobile/lib/hod/screens/hod_profile_screen.dart", "w", encoding="utf-8") as f:
    f.write(s)

print("Fixed the 3 issues!")
