with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    content = f.read()

# Add import
if 'notification_bell_widget.dart' not in content:
    content = content.replace(
        "import 'hod_notifications_sheet.dart';",
        "import 'hod_notifications_sheet.dart';\nimport '../../widgets/common/notification_bell_widget.dart';"
    )

# Replace the Stack in actions
idx = content.find('actions: [')
if idx != -1:
    end_stack = content.find("IconButton(\n            key: const ValueKey('hod_messages_appbar_button')", idx)
    if end_stack != -1:
        replacement = (
            "actions: [\n"
            "          NotificationBellWidget(\n"
            "            key: const ValueKey('hod_notifications_appbar_button'),\n"
            "            count: unreadNotifs,\n"
            "            activeColor: colors.accent,\n"
            "            inactiveColor: colors.textPrimary,\n"
            "            badgeBorderColor: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),\n"
            "            onCustomTap: () => HodNotificationsSheet.show(context),\n"
            "          ),\n          "
        )
        content = content[:idx] + replacement + content[end_stack:]
        print('Successfully replaced bell with NotificationBellWidget')

with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'w', encoding='utf-8') as f:
    f.write(content)
print('Done!')
