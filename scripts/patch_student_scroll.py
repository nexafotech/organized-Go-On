with open("mobile/lib/student/screens/student_dashboard_screen.dart", "r", encoding="utf-8") as f:
    content = f.read()

# 1. Add _dashboardScrollController
old_decl = """class _StudentDashboardScreenState extends State<StudentDashboardScreen> {
  final GlobalKey<ScaffoldState> _scaffoldKey = GlobalKey<ScaffoldState>();
  int _currentIndex = 0;
  bool _showOnlyPast5Days = true;"""

new_decl = """class _StudentDashboardScreenState extends State<StudentDashboardScreen> {
  final GlobalKey<ScaffoldState> _scaffoldKey = GlobalKey<ScaffoldState>();
  final ScrollController _dashboardScrollController = ScrollController();
  int _currentIndex = 0;
  bool _showOnlyPast5Days = true;"""

assert old_decl in content, "old_decl not found"
content = content.replace(old_decl, new_decl)

# 2. Update _onAutomationFeature
old_feat = """  void _onAutomationFeature() {
    final feat = AutomationBridge.featureNotifier.value;
    if (feat == null || !mounted) return;
    if (feat == 'NOTIFICATIONS') {
      Navigator.push(
        context,
        MaterialPageRoute(builder: (_) => const FacultyNotificationHistoryScreen()),
      );
    } else if (feat == 'ENROLLMENT') {
      Navigator.push(
        context,
        MaterialPageRoute(builder: (_) => const BiometricEnrollmentScreen()),
      );
    }
  }"""

new_feat = """  void _onAutomationFeature() {
    final feat = AutomationBridge.featureNotifier.value;
    if (feat == null || !mounted) return;
    if (feat == 'NOTIFICATIONS') {
      Navigator.push(
        context,
        MaterialPageRoute(builder: (_) => const FacultyNotificationHistoryScreen()),
      );
    } else if (feat == 'ENROLLMENT') {
      Navigator.push(
        context,
        MaterialPageRoute(builder: (_) => const BiometricEnrollmentScreen()),
      );
    } else if (feat == 'SCROLL_ATTENDANCE') {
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
    } else if (feat == 'SCROLL_BOTTOM') {
      if (_dashboardScrollController.hasClients) {
        _dashboardScrollController.animateTo(
          _dashboardScrollController.position.maxScrollExtent,
          duration: const Duration(milliseconds: 400),
          curve: Curves.easeInOut,
        );
      }
    } else if (feat == 'SHOW_ALL_DAYS') {
      setState(() {
        _showOnlyPast5Days = false;
      });
    } else if (feat == 'SHOW_5_DAYS') {
      setState(() {
        _showOnlyPast5Days = true;
      });
    }
  }"""

assert old_feat in content, "old_feat not found"
content = content.replace(old_feat, new_feat)

# 3. Dispose controller
old_disp = """  @override
  void dispose() {
    AutomationBridge.tabNotifier.removeListener(_onAutomationTabChanged);
    AutomationBridge.featureNotifier.removeListener(_onAutomationFeature);
    NotificationService().stopInAppPolling();
    super.dispose();
  }"""

new_disp = """  @override
  void dispose() {
    AutomationBridge.tabNotifier.removeListener(_onAutomationTabChanged);
    AutomationBridge.featureNotifier.removeListener(_onAutomationFeature);
    _dashboardScrollController.dispose();
    NotificationService().stopInAppPolling();
    super.dispose();
  }"""

assert old_disp in content, "old_disp not found"
content = content.replace(old_disp, new_disp)

# 4. Attach controller to SingleChildScrollView
old_scroll = """          SingleChildScrollView(
            physics: const AlwaysScrollableScrollPhysics(),"""

new_scroll = """          SingleChildScrollView(
            controller: _dashboardScrollController,
            physics: const AlwaysScrollableScrollPhysics(),"""

assert old_scroll in content, "old_scroll not found"
content = content.replace(old_scroll, new_scroll)

with open("mobile/lib/student/screens/student_dashboard_screen.dart", "w", encoding="utf-8") as f:
    f.write(content)

print("Successfully patched student_dashboard_screen.dart with automation scroll support!")
