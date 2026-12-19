with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

old_handler = """  void _onAutomationFeature() {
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
  }"""

new_handler = """  void _onAutomationFeature() {
    final feat = AutomationBridge.featureNotifier.value;
    if (feat == null || !mounted) return;
    if (feat == 'SUBSTITUTION_SHEET') {
      showModalBottomSheet(
        context: context,
        isScrollControlled: true,
        backgroundColor: Colors.transparent,
        builder: (_) => const HodSubstitutionSheet(),
      );
    } else if (feat == 'NOTIFICATIONS') {
      HodNotificationsSheet.show(context);
    } else if (feat == 'MESSAGES') {
      HodDepartmentMessagesSheet.show(context);
    } else if (feat == 'PROFILE') {
      Navigator.of(context).push(MaterialPageRoute(builder: (_) => const HodProfileScreen()));
    }
  }"""

if old_handler in text:
    text = text.replace(old_handler, new_handler)
    if 'hod_substitution_sheet.dart' not in text:
        text = "import 'hod_substitution_sheet.dart';\nimport 'hod_messages_sheet.dart';\n" + text
    with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Fixed HodDashboardScreen sheet handlers")
else:
    print("old_handler not found")
