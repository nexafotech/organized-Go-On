import 'dart:io';
import 'package:flutter/foundation.dart' show kDebugMode;
import 'package:flutter_test/flutter_test.dart';
import 'package:attendance_marker_mobile/core/services/automation_service.dart';

void main() {
  test('B4: AutomationService allows automation only in debug non-web builds', () {
    expect(AutomationService.isAutomationEnabled, equals(kDebugMode));
  });

  test('B4: Native MainActivity and Flutter AutomationService both enforce debug guard', () {
    final kt = File('android/app/src/main/kotlin/com/aifaceattendance/mobile_app/MainActivity.kt')
        .readAsStringSync();
    expect(kt, contains('ApplicationInfo.FLAG_DEBUGGABLE'));
    expect(kt, contains('if (!isDebuggable) return'));

    final dart = File('lib/core/services/automation_service.dart').readAsStringSync();
    expect(dart, contains('if (!isAutomationEnabled) return;'));
  });
}
