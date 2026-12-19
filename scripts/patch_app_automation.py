import re

# 1. Patch main.dart
with open('mobile/lib/main.dart', 'r', encoding='utf-8') as f:
    main_code = f.read()

if 'automation_service.dart' not in main_code:
    main_code = "import 'core/services/automation_service.dart';\n" + main_code
    main_code = main_code.replace(
        'NotificationService().setNavigatorKey(appNavigatorKey);',
        'NotificationService().setNavigatorKey(appNavigatorKey);\n  AutomationService.init(appNavigatorKey);'
    )
    with open('mobile/lib/main.dart', 'w', encoding='utf-8') as f:
        f.write(main_code)
    print("main.dart patched")
else:
    print("main.dart already patched")

# 2. Patch PrincipalDashboardScreen
with open('mobile/lib/principal/screens/principal_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    prin_code = f.read()

if 'AutomationBridge' not in prin_code:
    prin_code = "import '../../core/services/automation_service.dart';\n" + prin_code
    
    # In initState
    old_init = "_tabController = TabController(length: 6, vsync: this);"
    new_init = """_tabController = TabController(length: 6, vsync: this);
    AutomationBridge.tabNotifier.addListener(_onAutomationTabChanged);
    AutomationBridge.featureNotifier.addListener(_onAutomationFeature);"""
    prin_code = prin_code.replace(old_init, new_init, 1)

    # In dispose
    old_disp = "super.dispose();"
    new_disp = """AutomationBridge.tabNotifier.removeListener(_onAutomationTabChanged);
    AutomationBridge.featureNotifier.removeListener(_onAutomationFeature);
    super.dispose();"""
    prin_code = prin_code.replace(old_disp, new_disp, 1)

    # Add handlers
    handlers = """
  void _onAutomationTabChanged() {
    final idx = AutomationBridge.tabNotifier.value;
    if (idx != null && idx >= 0 && idx < _tabController.length && mounted) {
      _tabController.animateTo(idx);
    }
  }

  void _onAutomationFeature() {
    final feat = AutomationBridge.featureNotifier.value;
    if (feat == null || !mounted) return;
    if (feat == 'NOTIFICATIONS') {
      _openNotificationsSheet(context);
    } else if (feat == 'PROFILE') {
      Navigator.of(context).push(MaterialPageRoute(builder: (_) => const PrincipalProfileScreen()));
    } else if (feat == 'HOLIDAYS') {
      HolidayManagementSheet.show(context);
    }
  }
"""
    prin_code = prin_code.replace("class _PrincipalDashboardScreenState extends State<PrincipalDashboardScreen> with SingleTickerProviderStateMixin {",
                                  "class _PrincipalDashboardScreenState extends State<PrincipalDashboardScreen> with SingleTickerProviderStateMixin {\n" + handlers, 1)

    with open('mobile/lib/principal/screens/principal_dashboard_screen.dart', 'w', encoding='utf-8') as f:
        f.write(prin_code)
    print("PrincipalDashboardScreen patched")
else:
    print("PrincipalDashboardScreen already patched")

# 3. Patch HodDashboardScreen
with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    hod_code = f.read()

if 'AutomationBridge' not in hod_code:
    hod_code = "import '../../core/services/automation_service.dart';\n" + hod_code
    
    # In initState of HodDashboardScreen
    old_hod_init = "super.initState();"
    new_hod_init = """super.initState();
    AutomationBridge.tabNotifier.addListener(_onAutomationTabChanged);
    AutomationBridge.featureNotifier.addListener(_onAutomationFeature);"""
    hod_code = hod_code.replace(old_hod_init, new_hod_init, 1)

    old_hod_disp = "super.dispose();"
    new_hod_disp = """AutomationBridge.tabNotifier.removeListener(_onAutomationTabChanged);
    AutomationBridge.featureNotifier.removeListener(_onAutomationFeature);
    super.dispose();"""
    hod_code = hod_code.replace(old_hod_disp, new_hod_disp, 1)

    hod_handlers = """
  void _onAutomationTabChanged() {
    final idx = AutomationBridge.tabNotifier.value;
    if (idx != null && idx >= 0 && idx < 5 && mounted) {
      setState(() {
        _currentNavIndex = idx;
      });
      _refreshSelectedTab(idx);
    }
  }

  void _onAutomationFeature() {
    final feat = AutomationBridge.featureNotifier.value;
    if (feat == null || !mounted) return;
    if (feat == 'SUBSTITUTION_SHEET') {
      _openSubstitutionSheet();
    } else if (feat == 'NOTIFICATIONS') {
      _openNotificationsSheet();
    } else if (feat == 'MESSAGES') {
      _openMessagesSheet();
    } else if (feat == 'PROFILE') {
      Navigator.of(context).push(MaterialPageRoute(builder: (_) => const HodProfileScreen()));
    }
  }
"""
    hod_code = hod_code.replace("class _HodDashboardScreenState extends State<HodDashboardScreen> {",
                                "class _HodDashboardScreenState extends State<HodDashboardScreen> {\n" + hod_handlers, 1)

    with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'w', encoding='utf-8') as f:
        f.write(hod_code)
    print("HodDashboardScreen patched")
else:
    print("HodDashboardScreen already patched")
