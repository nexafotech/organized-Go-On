import os

def update_principal():
    path = os.path.join('mobile', 'lib', 'principal', 'screens', 'principal_dashboard_screen.dart')
    with open(path, 'r', encoding='utf-8', newline='') as f:
        content = f.read()

    if 'web_push_notification_card.dart' not in content:
        content = content.replace(
            "import 'package:flutter/material.dart';",
            "import 'package:flutter/foundation.dart';\nimport 'package:flutter/material.dart';\nimport '../../widgets/common/web_push_notification_card.dart';"
        )
        target = '        children: [\r\n          // College Attendance Banner'
        alt_target = '        children: [\n          // College Attendance Banner'
        replacement = '        children: [\r\n          if (kIsWeb) const WebPushNotificationCard(),\r\n          // College Attendance Banner'
        alt_replacement = '        children: [\n          if (kIsWeb) const WebPushNotificationCard(),\n          // College Attendance Banner'
        if target in content:
            content = content.replace(target, replacement, 1)
        elif alt_target in content:
            content = content.replace(alt_target, alt_replacement, 1)

        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(content)
        print('Updated principal_dashboard_screen.dart')

def update_student():
    path = os.path.join('mobile', 'lib', 'student', 'screens', 'student_dashboard_screen.dart')
    with open(path, 'r', encoding='utf-8', newline='') as f:
        content = f.read()

    if 'web_push_notification_card.dart' not in content:
        content = content.replace(
            "import 'package:flutter/material.dart';",
            "import 'package:flutter/foundation.dart';\nimport 'package:flutter/material.dart';\nimport '../../widgets/common/web_push_notification_card.dart';"
        )
        target = '                const SizedBox(height: AppSpacing.md),\r\n\r\n                // Mandatory Password Change Banner'
        alt_target = '                const SizedBox(height: AppSpacing.md),\n\n                // Mandatory Password Change Banner'
        replacement = '                const SizedBox(height: AppSpacing.md),\r\n\r\n                if (kIsWeb) const WebPushNotificationCard(),\r\n\r\n                // Mandatory Password Change Banner'
        alt_replacement = '                const SizedBox(height: AppSpacing.md),\n\n                if (kIsWeb) const WebPushNotificationCard(),\n\n                // Mandatory Password Change Banner'
        if target in content:
            content = content.replace(target, replacement, 1)
        elif alt_target in content:
            content = content.replace(alt_target, alt_replacement, 1)

        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(content)
        print('Updated student_dashboard_screen.dart')

if __name__ == '__main__':
    update_principal()
    update_student()
