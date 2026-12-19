import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:attendance_marker_mobile/core/network/api_client.dart';
import 'package:attendance_marker_mobile/core/theme/app_theme.dart';
import 'package:attendance_marker_mobile/hod/screens/hod_notifications_sheet.dart';
import 'package:attendance_marker_mobile/services/hod_service.dart';
import 'package:attendance_marker_mobile/services/notification_service.dart';

class FakeHodService extends ChangeNotifier implements HodService {
  final List<Map<String, dynamic>> serverNotifications = [
    {
      'id': 101,
      'title': 'Campus Wide Announcement: Semester Exams Schedule',
      'body': 'The final semester timetable has been published.',
      'channel_id': 'GO_ON_ADMIN',
      'is_read': true,
      'is_pinned': false,
      'created_at': DateTime.now().toUtc().toIso8601String(),
    },
    {
      'id': 102,
      'title': 'College Announcement: Symposium Registration',
      'body': 'Registration for CyberCrypt 2026 is now open.',
      'channel_id': 'GO_ON_ADMIN',
      'is_read': false,
      'is_pinned': false,
      'created_at': DateTime.now().toUtc().toIso8601String(),
    },
  ];

  @override
  int get unreadNotifications =>
      serverNotifications.where((n) => n['is_read'] == false).length;

  @override
  Future<List<Map<String, dynamic>>> fetchNotifications(
      {bool unreadOnly = false}) async {
    if (unreadOnly) {
      return serverNotifications
          .where((n) => n['is_read'] == false)
          .map((e) => Map<String, dynamic>.from(e))
          .toList();
    }
    return serverNotifications
        .map((e) => Map<String, dynamic>.from(e))
        .toList();
  }

  @override
  Future<bool> deleteNotification(int notifId, {bool wasUnread = false}) async {
    serverNotifications.removeWhere((n) => n['id'] == notifId);
    notifyListeners();
    return true;
  }

  @override
  Future<void> markNotificationRead(int notifId) async {
    final idx = serverNotifications.indexWhere((n) => n['id'] == notifId);
    if (idx != -1) serverNotifications[idx]['is_read'] = true;
    notifyListeners();
  }

  @override
  Future<void> markAllNotificationsRead() async {
    for (final n in serverNotifications) {
      n['is_read'] = true;
    }
    notifyListeners();
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class FakeNotificationService extends ChangeNotifier
    implements NotificationService {
  @override
  bool get shouldShowPermissionNotice => false;
  @override
  bool get isPermissionPermanentlyDenied => false;
  @override
  void dismissPermissionNotice() {}
  @override
  Future<bool> openNotificationSettings() async => false;
  @override
  Future<bool> requestNotificationPermissions({bool userInitiated = false}) async => true;

  @override
  int get unreadCount => 0;

  @override
  Future<int> refreshUnreadCount(ApiClient apiClient) async => 0;

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

void main() {
  Widget buildTestApp(FakeHodService hodService, {bool dark = false}) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider<HodService>.value(value: hodService),
        ChangeNotifierProvider<NotificationService>.value(
            value: FakeNotificationService()),
      ],
      child: MaterialApp(
        theme: dark ? AppTheme.darkTheme : AppTheme.lightTheme,
        home: const Scaffold(
          body: HodNotificationsSheet(),
        ),
      ),
    );
  }

  testWidgets('HOD notifications show delete button, confirm dialog, cancel & delete',
      (WidgetTester tester) async {
    final fakeHod = FakeHodService();
    await tester.pumpWidget(buildTestApp(fakeHod));
    await tester.pumpAndSettle();

    // Verify initial counts and both notifications visible
    expect(find.text('All (2)'), findsOneWidget);
    expect(find.text('Unread Only (1)'), findsOneWidget);
    expect(find.text('1 Unread'), findsOneWidget);
    expect(find.byKey(const ValueKey('hod_notif_delete_101')), findsOneWidget);
    expect(find.byKey(const ValueKey('hod_notif_delete_102')), findsOneWidget);

    // Tap delete on unread notification 102 -> confirmation dialog appears with title
    await tester.tap(find.byKey(const ValueKey('hod_notif_delete_102')));
    await tester.pumpAndSettle();

    expect(find.text('Delete Notification?'), findsOneWidget);
    expect(find.text('College Announcement: Symposium Registration'),
        findsNWidgets(2)); // once in card, once in dialog

    // Tap Cancel -> notification 102 is preserved
    await tester.tap(find.text('Cancel'));
    await tester.pumpAndSettle();

    expect(find.text('All (2)'), findsOneWidget);
    expect(find.text('Unread Only (1)'), findsOneWidget);
    expect(fakeHod.serverNotifications.length, 2);

    // Tap delete on 102 again and confirm Delete
    await tester.tap(find.byKey(const ValueKey('hod_notif_delete_102')));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(ElevatedButton, 'Delete'));
    await tester.pumpAndSettle();

    // Verify immediate UI & count updates
    expect(find.text('All (1)'), findsOneWidget);
    expect(find.text('Unread Only (0)'), findsOneWidget);
    expect(find.text('All Caught Up'), findsOneWidget);
    expect(find.byKey(const ValueKey('hod_notif_delete_102')), findsNothing);
    expect(fakeHod.serverNotifications.length, 1);

    // Delete remaining read notification 101
    await tester.tap(find.byKey(const ValueKey('hod_notif_delete_101')));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(ElevatedButton, 'Delete'));
    await tester.pumpAndSettle();

    expect(find.text('All (0)'), findsOneWidget);
    expect(find.text('No notifications received yet'), findsOneWidget);
    expect(fakeHod.serverNotifications.isEmpty, isTrue);
  });

  testWidgets('HOD notifications delete renders cleanly in dark theme',
      (WidgetTester tester) async {
    final fakeHod = FakeHodService();
    await tester.pumpWidget(buildTestApp(fakeHod, dark: true));
    await tester.pumpAndSettle();

    expect(find.byKey(const ValueKey('hod_notif_delete_101')), findsOneWidget);
    await tester.tap(find.byKey(const ValueKey('hod_notif_delete_101')));
    await tester.pumpAndSettle();
    expect(find.text('Delete Notification?'), findsOneWidget);
  });
}
