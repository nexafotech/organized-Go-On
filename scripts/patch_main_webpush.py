p = 'mobile/lib/main.dart'
txt = open(p, 'r', encoding='utf-8').read()

import_target = "import 'core/config/api_config.dart';"
import_replacement = """import 'core/config/api_config.dart';
import 'core/notifications/web_push_bridge.dart';
import 'widgets/common/web_push_permission_dialog.dart';
import 'faculty/screens/faculty_notification_history_screen.dart';"""

assert import_target in txt
txt = txt.replace(import_target, import_replacement, 1)

query_target = """      } else if (viewParam == 'login' || uri.queryParameters.containsKey('login')) {
        initialScreen = const LoginScreen();
      }"""

query_replacement = """      } else if (viewParam == 'login' || uri.queryParameters.containsKey('login')) {
        initialScreen = const LoginScreen();
      } else if (viewParam == 'notifications') {
        initialScreen = const FacultyNotificationHistoryScreen();
      } else if (viewParam == 'web_push_dialog') {
        initialScreen = const Scaffold(
          backgroundColor: Color(0xFF1E1612),
          body: Center(
            child: WebPushPermissionDialog(),
          ),
        );
      }"""

assert query_target in txt
txt = txt.replace(query_target, query_replacement, 1)

nav_target = """  NotificationService().setNavigatorKey(appNavigatorKey);
  AutomationService.init(appNavigatorKey);"""

nav_replacement = """  NotificationService().setNavigatorKey(appNavigatorKey);
  AutomationService.init(appNavigatorKey);
  if (kIsWeb) {
    WebPushBridge.registerNavigationHandler((data) {
      debugPrint('[GoOnWebPush] Navigation event received in Flutter: $data');
      final route = data['route'] ?? (data['data'] != null ? data['data']['route'] : null);
      final payload = Map<String, dynamic>.from(data['data'] ?? {'route': route});
      NotificationService().navigateForData(payload);
    });
  }"""

assert nav_target in txt
txt = txt.replace(nav_target, nav_replacement, 1)

open(p, 'w', encoding='utf-8').write(txt)
print('Updated main.dart successfully')
