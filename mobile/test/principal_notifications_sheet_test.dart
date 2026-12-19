import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:attendance_marker_mobile/core/network/api_client.dart';
import 'package:attendance_marker_mobile/core/theme/app_theme.dart';
import 'package:attendance_marker_mobile/principal/screens/principal_notifications_sheet.dart';
import 'package:attendance_marker_mobile/services/notification_service.dart';
import 'package:attendance_marker_mobile/services/principal_service.dart';

class FakePrincipalService extends ChangeNotifier implements PrincipalService {
  final List<Map<String, dynamic>> _items = [
    {
      'id': 201,
      'title': 'Campus Wide Announcement: Semester Exams Schedule',
      'body': 'The final semester timetable has been published. Check your daily schedules.',
      'channel_id': 'GO_ON_ADMIN',
      'is_read': true,
      'is_pinned': false,
      'created_at': DateTime.now().toUtc().toIso8601String(),
    },
    {
      'id': 202,
      'title': 'Campus Network Infrastructure Upgrade',
      'body': 'Scheduled fiber maintenance this evening from 7 PM to 10 PM.',
      'channel_id': 'GO_ON_ADMIN',
      'is_read': false,
      'is_pinned': false,
      'created_at': DateTime.now().toUtc().toIso8601String(),
    },
  ];

  @override
  List<Map<String, dynamic>> get notifications => _items;

  @override
  int get unreadNotifications =>
      _items.where((n) => n['is_read'] == false).length;

  @override
  Future<List<Map<String, dynamic>>> fetchNotifications() async {
    notifyListeners();
    return _items;
  }

  @override
  Future<bool> markNotificationRead(int notifId) async {
    final idx = _items.indexWhere((n) => n['id'] == notifId);
    if (idx != -1) _items[idx]['is_read'] = true;
    notifyListeners();
    return true;
  }

  @override
  Future<bool> markAllNotificationsRead() async {
    for (final n in _items) {
      n['is_read'] = true;
    }
    notifyListeners();
    return true;
  }

  @override
  Future<bool> deleteNotification(int notifId) async {
    _items.removeWhere((n) => n['id'] == notifId);
    notifyListeners();
    return true;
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
  Future<bool> markAsRead(ApiClient apiClient, int id) async => true;

  @override
  Future<int> markAllAsRead(ApiClient apiClient) async => 0;

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

void main() {
  Widget buildTestApp(FakePrincipalService service, {bool dark = false}) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider<PrincipalService>.value(value: service),
        ChangeNotifierProvider<NotificationService>.value(
            value: FakeNotificationService()),
      ],
      child: MaterialApp(
        theme: dark ? AppTheme.darkTheme : AppTheme.lightTheme,
        home: const Scaffold(
          body: PrincipalNotificationsSheet(),
        ),
      ),
    );
  }

  testWidgets(
      'Principal notifications open details on tap, mark read, filter, and delete with confirmation',
      (WidgetTester tester) async {
    final fakePrincipal = FakePrincipalService();
    await tester.pumpWidget(buildTestApp(fakePrincipal));
    await tester.pumpAndSettle();

    expect(find.text('All (2)'), findsOneWidget);
    expect(find.text('Unread Only (1)'), findsOneWidget);
    expect(find.text('1 Unread'), findsOneWidget);

    // Tap unread notification card 202 -> opens details dialog & marks read
    await tester.tap(find.byKey(const ValueKey('principal_notif_card_202')));
    await tester.pumpAndSettle();

    expect(find.text('Close'), findsOneWidget);
    expect(find.text('All Caught Up'), findsOneWidget);

    await tester.tap(find.text('Close'));
    await tester.pumpAndSettle();

    // Delete notification 202 -> confirmation dialog -> Cancel preserves
    await tester.tap(find.byKey(const ValueKey('principal_notif_delete_202')));
    await tester.pumpAndSettle();
    expect(find.text('Delete Notification?'), findsOneWidget);

    await tester.tap(find.text('Cancel'));
    await tester.pumpAndSettle();
    expect(find.text('All (2)'), findsOneWidget);

    // Confirm Delete -> removes notification 202
    await tester.tap(find.byKey(const ValueKey('principal_notif_delete_202')));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(ElevatedButton, 'Delete'));
    await tester.pumpAndSettle();

    expect(find.text('All (1)'), findsOneWidget);
    expect(find.byKey(const ValueKey('principal_notif_card_202')), findsNothing);
  });

  testWidgets('Principal notifications render cleanly in dark theme',
      (WidgetTester tester) async {
    final fakePrincipal = FakePrincipalService();
    await tester.pumpWidget(buildTestApp(fakePrincipal, dark: true));
    await tester.pumpAndSettle();

    expect(find.byKey(const ValueKey('principal_notif_card_201')), findsOneWidget);
    expect(find.byKey(const ValueKey('principal_notif_delete_201')), findsOneWidget);
  });
}
