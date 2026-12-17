# Update splash_screen.dart
splash_path = "mobile/lib/auth/screens/splash_screen.dart"
with open(splash_path, "r", encoding="utf-8") as f:
    splash_text = f.read()

if "principal_dashboard_screen.dart" not in splash_text:
    splash_text = splash_text.replace(
        "import '../../hod/screens/hod_dashboard_screen.dart';",
        "import '../../hod/screens/hod_dashboard_screen.dart';\nimport '../../principal/screens/principal_dashboard_screen.dart';"
    )

splash_target = """    } else if (user.isStudent) {
      destination = const StudentDashboardScreen();
    } else if (user.isHod) {"""

splash_replacement = """    } else if (user.isStudent) {
      destination = const StudentDashboardScreen();
    } else if (user.isPrincipal) {
      destination = const PrincipalDashboardScreen();
    } else if (user.isHod) {"""

if splash_target in splash_text:
    splash_text = splash_text.replace(splash_target, splash_replacement, 1)
    print("splash_screen.dart updated with LF!")
else:
    splash_target_crlf = splash_target.replace("\n", "\r\n")
    splash_replacement_crlf = splash_replacement.replace("\n", "\r\n")
    if splash_target_crlf in splash_text:
        splash_text = splash_text.replace(splash_target_crlf, splash_replacement_crlf, 1)
        print("splash_screen.dart updated with CRLF!")

with open(splash_path, "w", encoding="utf-8") as f:
    f.write(splash_text)

# Update login_screen.dart
login_path = "mobile/lib/auth/screens/login_screen.dart"
with open(login_path, "r", encoding="utf-8") as f:
    login_text = f.read()

if "principal_dashboard_screen.dart" not in login_text:
    login_text = login_text.replace(
        "import '../../hod/screens/hod_dashboard_screen.dart';",
        "import '../../hod/screens/hod_dashboard_screen.dart';\nimport '../../principal/screens/principal_dashboard_screen.dart';"
    )

login_target = """      if (user != null) {
        if (user.isHod) {"""

login_replacement = """      if (user != null) {
        if (user.isPrincipal) {
          Navigator.of(context).pushReplacement(
            MaterialPageRoute(builder: (_) => const PrincipalDashboardScreen()),
          );
        } else if (user.isHod) {"""

if login_target in login_text:
    login_text = login_text.replace(login_target, login_replacement, 1)
    print("login_screen.dart updated with LF!")
else:
    login_target_crlf = login_target.replace("\n", "\r\n")
    login_replacement_crlf = login_replacement.replace("\n", "\r\n")
    if login_target_crlf in login_text:
        login_text = login_text.replace(login_target_crlf, login_replacement_crlf, 1)
        print("login_screen.dart updated with CRLF!")

with open(login_path, "w", encoding="utf-8") as f:
    f.write(login_text)

print("Flutter routing updated successfully!")
