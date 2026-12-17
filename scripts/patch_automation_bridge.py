#!/usr/bin/env python3
"""
scripts/patch_automation_bridge.py
Enhances AutomationBridge to support Faculty, Student, and Server URL configuration via ADB intent.
"""
import os

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# 1. Patch MainActivity.kt
main_kt_path = os.path.join(ROOT_DIR, "mobile", "android", "app", "src", "main", "kotlin", "com", "aifaceattendance", "mobile_app", "MainActivity.kt")
with open(main_kt_path, "r", encoding="utf-8") as f:
    kt_code = f.read()

old_kt_block = 'intent.getStringExtra("GOON_ROUTE")?.let { map["route"] = it }'
new_kt_block = '''intent.getStringExtra("GOON_ROUTE")?.let { map["route"] = it }
        intent.getStringExtra("GOON_URL")?.let { map["url"] = it }
        intent.getStringExtra("GOON_FEATURE")?.let { map["feature"] = it }'''

if old_kt_block in kt_code and 'map["url"]' not in kt_code:
    kt_code = kt_code.replace(old_kt_block, new_kt_block)
    with open(main_kt_path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(kt_code)
    print("[PASS] Patched MainActivity.kt")
else:
    print("[INFO] MainActivity.kt already contains url/feature handling or block not matched")

# 2. Patch automation_service.dart
auto_dart_path = os.path.join(ROOT_DIR, "mobile", "lib", "core", "services", "automation_service.dart")
auto_code = '''import 'dart:async';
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
import '../config/api_config.dart';
import '../storage/app_preferences.dart';

class AutomationBridge {
  static final ValueNotifier<int?> tabNotifier = ValueNotifier<int?>(null);
  static final ValueNotifier<String?> featureNotifier = ValueNotifier<String?>(null);
}

class AutomationService {
  static const MethodChannel _channel =
      MethodChannel('com.aifaceattendance.mobile_app/automation');
  static GlobalKey<NavigatorState>? _navKey;

  static BuildContext? get context => _navKey?.currentContext;

  static void init(GlobalKey<NavigatorState> navKey) {
    _navKey = navKey;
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
    final action = data['action']?.toString();
    debugPrint('[AutomationService] Received action: $action, data: $data');
    final ctx = context;
    if (ctx == null) return;

    try {
      if (action == 'SET_SERVER_URL') {
        final url = data['url']?.toString() ?? 'http://127.0.0.1:8000';
        ApiConfig.setBaseUrl(url);
        final prefs = AppPreferencesService();
        await prefs.saveCustomBackendUrl(url);
        debugPrint('[AutomationService] Set backend URL to: $url');
      } else if (action == 'AUTO_LOGIN') {
        final user = data['user']?.toString() ?? 'principal';
        final pass = data['pass']?.toString() ?? '12345678';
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
        AutomationBridge.featureNotifier.value = feat;
      }
    } catch (e, stack) {
      debugPrint('[AutomationService] Error handling $action: $e\\n$stack');
    }
  }
}
'''
with open(auto_dart_path, "w", encoding="utf-8", newline="\n") as f:
    f.write(auto_code)
print("[PASS] Updated mobile/lib/core/services/automation_service.dart")
