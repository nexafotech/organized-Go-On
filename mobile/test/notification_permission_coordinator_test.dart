import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:attendance_marker_mobile/services/notification_service.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() {
    SharedPreferences.setMockInitialValues({});
    NotificationService().resetPermissionStateForTest();
  });

  test('concurrent requestNotificationPermissions calls trigger only one OS request', () async {
    final svc = NotificationService();
    int callCount = 0;
    final completer = Completer<bool?>();
    svc.permissionCheckOverride = () async => false;
    svc.permissionRequestOverride = () {
      callCount++;
      return completer.future;
    };

    final f1 = svc.requestNotificationPermissions();
    final f2 = svc.requestNotificationPermissions();
    final f3 = svc.requestNotificationPermissions();

    await Future<void>.delayed(const Duration(milliseconds: 20));
    expect(callCount, 1);

    completer.complete(true);
    final results = await Future.wait([f1, f2, f3]);
    expect(results, [true, true, true]);
    expect(svc.permissionState, NotificationPermissionState.granted);
  });

  test('denial prevents automatic re-prompt until userInitiated=true, second denial marks permanentlyDenied', () async {
    final svc = NotificationService();
    int callCount = 0;
    svc.permissionCheckOverride = () async => false;
    svc.permissionRequestOverride = () async {
      callCount++;
      return false;
    };

    final first = await svc.requestNotificationPermissions();
    expect(first, isFalse);
    expect(callCount, 1);
    expect(svc.permissionState, NotificationPermissionState.denied);
    expect(svc.shouldShowPermissionNotice, isTrue);

    // Automatic repeat calls must NOT trigger OS prompt
    final secondAuto = await svc.requestNotificationPermissions(userInitiated: false);
    expect(secondAuto, isFalse);
    expect(callCount, 1);

    // Explicit user opt-in ("Enable notifications") triggers prompt; second denial -> permanentlyDenied
    final explicitRetry = await svc.requestNotificationPermissions(userInitiated: true);
    expect(explicitRetry, isFalse);
    expect(callCount, 2);
    expect(svc.permissionState, NotificationPermissionState.permanentlyDenied);
    expect(svc.isPermissionPermanentlyDenied, isTrue);
  });

  testWidgets('in-app notice renders Enable notifications on denial and Open settings on permanent denial', (tester) async {
    final svc = NotificationService();
    svc.permissionCheckOverride = () async => false;
    svc.permissionRequestOverride = () async => false;

    await svc.requestNotificationPermissions();
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ListenableBuilder(
            listenable: svc,
            builder: (_, __) => Text(
              svc.isPermissionPermanentlyDenied ? 'Open settings' : 'Enable notifications',
            ),
          ),
        ),
      ),
    );
    expect(find.text('Enable notifications'), findsOneWidget);

    await svc.requestNotificationPermissions(userInitiated: true);
    await tester.pump();
    expect(find.text('Open settings'), findsOneWidget);
  });
}
