with open("mobile/lib/student/screens/student_dashboard_screen.dart", "r", encoding="utf-8") as f:
    content = f.read()

old_code = """    } else if (feat == 'SCROLL_ATTENDANCE') {
      if (_dashboardScrollController.hasClients) {
        _dashboardScrollController.animateTo(
          820.0,
          duration: const Duration(milliseconds: 400),
          curve: Curves.easeInOut,
        );
      }
    } else if (feat == 'SCROLL_CARDS') {
      if (_dashboardScrollController.hasClients) {
        _dashboardScrollController.animateTo(
          1400.0,
          duration: const Duration(milliseconds: 400),
          curve: Curves.easeInOut,
        );
      }
    }"""

new_code = """    } else if (feat == 'SCROLL_ATTENDANCE') {
      debugPrint('[StudentDashboard] SCROLL_ATTENDANCE received. Clients: ${_dashboardScrollController.hasClients}');
      if (_dashboardScrollController.hasClients) {
        _dashboardScrollController.animateTo(
          1150.0,
          duration: const Duration(milliseconds: 500),
          curve: Curves.easeInOut,
        );
      }
    } else if (feat == 'SCROLL_CARDS') {
      debugPrint('[StudentDashboard] SCROLL_CARDS received. Clients: ${_dashboardScrollController.hasClients}');
      if (_dashboardScrollController.hasClients) {
        _dashboardScrollController.animateTo(
          1700.0,
          duration: const Duration(milliseconds: 500),
          curve: Curves.easeInOut,
        );
      }
    }"""

assert old_code in content, "old_code not found in student_dashboard_screen.dart"
content = content.replace(old_code, new_code)

with open("mobile/lib/student/screens/student_dashboard_screen.dart", "w", encoding="utf-8") as f:
    f.write(content)

print("Patched student_dashboard_screen.dart with debug logging and tuned offsets")
