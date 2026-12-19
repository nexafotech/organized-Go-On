import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:attendance_marker_mobile/models/notification_model.dart';
import 'package:attendance_marker_mobile/services/notification_service.dart';
import 'package:attendance_marker_mobile/widgets/common/notification_toast.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  SharedPreferences.setMockInitialValues({});

  group('NotificationService Channel and Configuration Tests', () {
    test('Notification channels are defined with correct importance', () {
      expect(NotificationService.channelNextClass.id, 'GO_ON_NEXT_CLASS');
      expect(NotificationService.channelNextClass.importance, Importance.max);
      expect(NotificationService.channelNextClass.playSound, isTrue);

      expect(NotificationService.channelAttendance.id, 'GO_ON_ATTENDANCE');
      expect(NotificationService.channelAttendance.importance, Importance.max);

      expect(NotificationService.channelAdmin.id, 'GO_ON_ADMIN');
      expect(NotificationService.channelAdmin.importance, Importance.max);

      expect(NotificationService.channelAccount.id, 'GO_ON_ACCOUNT');
      expect(NotificationService.channelAccount.importance,
          Importance.max);

      expect(NotificationService.channelGeneral.id, 'GO_ON_GENERAL');
      expect(NotificationService.channelGeneral.importance,
          Importance.max);
    });

    test('Singleton instance is consistent and initial state is clean', () {
      final s1 = NotificationService();
      final s2 = NotificationService();
      expect(identical(s1, s2), isTrue);
      expect(s1.currentFcmToken, isNull);
    });

    test('All required channels cover Go-On notification architecture', () {
      final channelIds = [
        NotificationService.channelNextClass.id,
        NotificationService.channelAttendance.id,
        NotificationService.channelAdmin.id,
        NotificationService.channelAccount.id,
        NotificationService.channelGeneral.id,
      ];
      expect(channelIds, contains('GO_ON_NEXT_CLASS'));
      expect(channelIds, contains('GO_ON_ATTENDANCE'));
      expect(channelIds, contains('GO_ON_ADMIN'));
      expect(channelIds, contains('GO_ON_ACCOUNT'));
      expect(channelIds, contains('GO_ON_GENERAL'));
    });

    test('showLocalNotification suppresses blank message body', () async {
      final service = NotificationService();
      final emptyItem = NotificationItem.fromJson({
        'id': 99991,
        'user_id': 1,
        'title': 'Go-On',
        'body': '   ',
        'notification_type': 'ATTENDANCE',
        'channel_id': 'GO_ON_ATTENDANCE',
      });

      // Should complete cleanly without throwing and without registering in displayed tray
      await service.showLocalNotification(emptyItem);
      expect(service.knownNotificationIds.contains(99991), isFalse);
    });

    test('showLocalNotification registers and deduplicates non-empty notifications', () async {
      final service = NotificationService();
      final validItem = NotificationItem.fromJson({
        'id': 99992,
        'user_id': 1,
        'title': 'Attendance Update',
        'body': 'Marked Present for CSE301',
        'notification_type': 'ATTENDANCE',
        'channel_id': 'GO_ON_ATTENDANCE',
      });

      await service.showLocalNotification(validItem);
      // In web/unit test environment where flutter_local_notifications plugin is stubbed,
      // it cleanly tracks known ID without throwing
      expect(service.knownNotificationIds.contains(99992), isTrue);
    });

    testWidgets('showInAppMessagePopup displays floating overlay banner and handles OPEN',
        (WidgetTester tester) async {
      bool opened = false;
      final navKey = GlobalKey<NavigatorState>();

      await tester.pumpWidget(
        MaterialApp(
          navigatorKey: navKey,
          home: const Scaffold(body: Center(child: Text('Home'))),
        ),
      );

      final ctx = navKey.currentContext!;
      NotificationToast.showInAppMessagePopup(
        ctx,
        overlay: navKey.currentState!.overlay,
        senderName: 'Admin Notice',
        title: 'Urgent Update',
        message: 'Attendance closes in 5 minutes',
        onOpen: () {
          opened = true;
        },
        duration: const Duration(seconds: 4),
      );

      await tester.pump();
      expect(find.text('Admin Notice'), findsOneWidget);
      expect(find.text('Urgent Update'), findsOneWidget);
      expect(find.text('Attendance closes in 5 minutes'), findsOneWidget);

      await tester.tap(find.text('OPEN'));
      await tester.pump();
      expect(opened, isTrue);
      expect(find.text('Urgent Update'), findsNothing);
    });

    testWidgets(
        'foreground RemoteMessage is not dropped when lifecycleState is null and surfaces in-app banner',
        (WidgetTester tester) async {
      final service = NotificationService();
      service.clearUserData();
      final navKey = GlobalKey<NavigatorState>();
      service.setNavigatorKey(navKey);

      await tester.pumpWidget(
        MaterialApp(
          navigatorKey: navKey,
          home: const Scaffold(body: Center(child: Text('Dashboard'))),
        ),
      );

      const msg = RemoteMessage(
        messageId: '0:test-fg-123',
        data: {
          'id': '45678',
          'title': 'xr',
          'body': 'inlSanthiya',
          'channel_id': 'go_on_admin',
          'route': 'notifications',
        },
        notification: RemoteNotification(
          title: 'xr',
          body: 'inlSanthiya',
        ),
      );

      service.handleForegroundMessageForTest(msg);
      await tester.pump();

      expect(service.knownNotificationIds.contains(45678), isTrue);
      expect(find.text('Admin Notice'), findsOneWidget);
      expect(find.text('xr'), findsOneWidget);
      expect(find.text('inlSanthiya'), findsOneWidget);

      // Advance past auto-dismiss timer so no pending timers remain
      await tester.pump(const Duration(seconds: 7));
      expect(find.text('xr'), findsNothing);
    });

    testWidgets(
        'showInAppMessagePopup resolves Navigator overlay even when overlay param is omitted',
        (WidgetTester tester) async {
      final navKey = GlobalKey<NavigatorState>();
      await tester.pumpWidget(
        MaterialApp(
          navigatorKey: navKey,
          home: const Scaffold(body: Center(child: Text('Root'))),
        ),
      );

      NotificationToast.showInAppMessagePopup(
        navKey.currentContext!,
        senderName: 'College Announcement With Long Sender Name',
        title: 'Broadcast Alert',
        message: 'Check live attendance status now',
        onOpen: () {},
        duration: const Duration(seconds: 4),
      );

      await tester.pump();
      expect(find.text('Broadcast Alert'), findsOneWidget);
      expect(find.text('Check live attendance status now'), findsOneWidget);
      expect(tester.takeException(), isNull);

      await tester.pump(const Duration(seconds: 5));
      expect(find.text('Broadcast Alert'), findsNothing);
    });

    test('buildAndroidNotificationDetails sets heads-up max priority and public visibility', () {
      final adminDetails = NotificationService.buildAndroidNotificationDetails(
        NotificationService.channelAdmin,
        title: 'Holiday Notice',
        body: 'Classes suspended tomorrow.',
      );
      expect(adminDetails.importance, Importance.max);
      expect(adminDetails.priority, Priority.max);
      expect(adminDetails.visibility, NotificationVisibility.public);
      expect(adminDetails.category, AndroidNotificationCategory.message);
      expect(adminDetails.ticker, 'Holiday Notice');
      expect(adminDetails.styleInformation, isA<BigTextStyleInformation>());

      final nextClassDetails = NotificationService.buildAndroidNotificationDetails(
        NotificationService.channelNextClass,
        title: 'Next Class',
        body: 'Period 2 starts in 10 mins.',
      );
      expect(nextClassDetails.category, AndroidNotificationCategory.reminder);
    });

    test('showLocalNotification deduplicates broadcast copies sharing title/body signature',
        () async {
      final service = NotificationService();
      service.clearUserData();

      final firstCopy = NotificationItem.fromJson({
        'id': 70001,
        'user_id': 1,
        'title': 'Exam Schedule',
        'body': 'Model exam starts Monday at 9 AM.',
        'notification_type': 'ADMIN',
        'channel_id': 'GO_ON_ADMIN',
      });
      final secondCopy = NotificationItem.fromJson({
        'id': 70002,
        'user_id': 1,
        'title': 'Exam Schedule',
        'body': 'Model exam starts Monday at 9 AM.',
        'notification_type': 'ADMIN',
        'channel_id': 'GO_ON_ADMIN',
      });

      await service.showLocalNotification(firstCopy);
      await service.showLocalNotification(secondCopy);

      // First claimed its tray slot; second with identical signature is also marked known without duplicate show
      expect(service.knownNotificationIds.contains(70001), isTrue);
      expect(service.knownNotificationIds.contains(70002), isTrue);
    });
  });
}
