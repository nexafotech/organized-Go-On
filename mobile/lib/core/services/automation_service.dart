import 'dart:async';
import 'package:flutter/foundation.dart' show kDebugMode, kIsWeb;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import '../../services/auth_service.dart';
import '../../core/theme/theme_service.dart';
import '../../principal/screens/principal_dashboard_screen.dart';
import '../../hod/screens/hod_dashboard_screen.dart';
import '../../faculty/screens/faculty_dashboard_screen.dart';
import '../../student/screens/student_dashboard_screen.dart';
import '../../auth/screens/login_screen.dart';

class AutomationBridge {
  static final ValueNotifier<int?> tabNotifier = ValueNotifier<int?>(null);
  static final ValueNotifier<String?> featureNotifier = ValueNotifier<String?>(null);
}

class AutomationService {
  static const MethodChannel _channel =
      MethodChannel('com.aifaceattendance.mobile_app/automation');
  static GlobalKey<NavigatorState>? _navKey;

  static BuildContext? get context => _navKey?.currentContext;

  /// Security (B4): test automation intents are permitted only in debug builds.
  static bool get isAutomationEnabled => kDebugMode && !kIsWeb;

  static void init(GlobalKey<NavigatorState> navKey) {
    _navKey = navKey;
    if (!isAutomationEnabled) return;
    _channel.setMethodCallHandler(_handleNativeCall);

    WidgetsBinding.instance.addPostFrameCallback((_) async {
      try {
        final initial = await _channel.invokeMethod('getPendingAction');
        if (initial != null && initial is Map) {
          await handleAction(Map<String, dynamic>.from(initial));
        }
      } catch (e) {
        debugPrint('[AutomationService] Pending action error: $e');
      }
    });
  }

  static Future<dynamic> _handleNativeCall(MethodCall call) async {
    if (call.method == 'onAction') {
      final args = call.arguments != null && call.arguments is Map
          ? Map<String, dynamic>.from(call.arguments as Map)
          : <String, dynamic>{};
      await handleAction(args);
    }
  }

  static Future<void> handleAction(Map<String, dynamic> data) async {
    if (!isAutomationEnabled) return;
    final action = data['action']?.toString();
    debugPrint('[AutomationService] Received action: $action');
    final ctx = context;
    if (ctx == null) return;

    try {
      if (action == 'AUTO_LOGIN') {
        final user = data['user']?.toString() ?? '';
        final pass = data['pass']?.toString() ?? '';
        if (user.isEmpty || pass.isEmpty) return;
        final auth = Provider.of<AuthService>(ctx, listen: false);
        final loggedInUser = await auth.login(user, pass);
        if (loggedInUser != null) {
          if (loggedInUser.isPrincipal) {
            _navKey?.currentState?.pushAndRemoveUntil(
              MaterialPageRoute(builder: (_) => const PrincipalDashboardScreen()),
              (route) => false,
            );
          } else if (loggedInUser.isHod) {
            _navKey?.currentState?.pushAndRemoveUntil(
              MaterialPageRoute(builder: (_) => const HodDashboardScreen()),
              (route) => false,
            );
          } else if (loggedInUser.isFaculty) {
            _navKey?.currentState?.pushAndRemoveUntil(
              MaterialPageRoute(builder: (_) => const FacultyDashboardScreen()),
              (route) => false,
            );
          } else if (loggedInUser.isStudent) {
            _navKey?.currentState?.pushAndRemoveUntil(
              MaterialPageRoute(builder: (_) => const StudentDashboardScreen()),
              (route) => false,
            );
          }
        }
      } else if (action == 'SET_THEME') {
        final themeStr = data['theme']?.toString().toLowerCase();
        final themeService = Provider.of<ThemeService>(ctx, listen: false);
        if (themeStr == 'dark') {
          themeService.setThemeMode(ThemeMode.dark);
        } else if (themeStr == 'light') {
          themeService.setThemeMode(ThemeMode.light);
        }
      } else if (action == 'LOGOUT') {
        final auth = Provider.of<AuthService>(ctx, listen: false);
        await auth.logout();
        _navKey?.currentState?.pushAndRemoveUntil(
          MaterialPageRoute(builder: (_) => const LoginScreen()),
          (route) => false,
        );
      } else if (action == 'SET_TAB') {
        final tabRaw = data['tab'];
        final tabIndex = tabRaw is int ? tabRaw : int.tryParse(tabRaw?.toString() ?? '') ?? 0;
        AutomationBridge.tabNotifier.value = tabIndex;
      } else if (action == 'OPEN_FEATURE') {
        final feat = data['feature']?.toString();
        AutomationBridge.featureNotifier.value = null;
        AutomationBridge.featureNotifier.value = feat;
      } else if (action == 'BACK') {
        if (_navKey?.currentState?.canPop() == true) {
          _navKey?.currentState?.pop();
        }
      }
    } catch (e, stack) {
      debugPrint('[AutomationService] Error handling $action: $e\n$stack');
    }
  }
}
