import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

import 'package:attendance_marker_mobile/models/hod_models.dart';
import 'package:attendance_marker_mobile/models/principal_models.dart';
import 'package:attendance_marker_mobile/models/user_model.dart';
import 'package:attendance_marker_mobile/principal/screens/principal_dashboard_screen.dart';
import 'package:attendance_marker_mobile/services/auth_service.dart';
import 'package:attendance_marker_mobile/services/notification_service.dart';
import 'package:attendance_marker_mobile/services/principal_service.dart';

class _FakeAuth extends ChangeNotifier implements AuthService {
  @override
  UserModel? get currentUser => UserModel(
        id: 1,
        username: 'principal01',
        email: 'principal01@synthetic.local',
        role: 'principal',
        fullName: 'Synthetic Principal',
        isActive: true,
      );
  @override
  bool get isAuthenticated => true;
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakePrincipalService extends PrincipalService {
  final PrincipalDashboardData _data = PrincipalDashboardData.fromJson({
    'institution': 'Main Campus',
    'date': '2026-12-18',
    'metrics': {
      'total_students': 12,
      'total_faculty': 3,
      'total_departments': 1,
      'total_classes': 1,
      'today_attendance_rate': 83.3,
      'sessions_today_count': 2,
    },
    'departments': [],
    'alerts': {'shortage_classes_count': 0},
  });

  final PrincipalAttendanceSummary _summary = PrincipalAttendanceSummary.fromJson({
    'date': '2026-12-18',
    'summary': {
      'present_count': 10,
      'absent_count': 2,
      'attendance_rate': 83.3,
      'sessions_count': 2,
    },
    'classes': [],
  });

  @override
  PrincipalDashboardData? get dashboardData => _data;

  @override
  PrincipalAttendanceSummary? get attendanceSummary => _summary;

  @override
  bool get isLoading => false;

  @override
  String? get errorMessage => null;

  @override
  Future<PrincipalDashboardData?> fetchDashboard() async => _data;

  @override
  Future<List<PrincipalDepartmentItem>> fetchDepartments() async => const [];

  @override
  Future<PrincipalAttendanceSummary?> fetchAttendanceMonitoring({
    String? date,
    String? department,
    String? year,
    int? classId,
    String? status,
    double? threshold,
    String? search,
  }) async =>
      _summary;

  @override
  Future<List<CollegeAnnouncementModel>> fetchCommunications() async => const [];

  @override
  Future<List<SupportTicketModel>> fetchSupportTickets({String? status}) async => const [];
}

void main() {
  testWidgets('Principal Attendance tab labels policy-credited count as Present + OD (credited)', (tester) async {
    await tester.pumpWidget(
      MultiProvider(
        providers: [
          ChangeNotifierProvider<AuthService>.value(value: _FakeAuth()),
          ChangeNotifierProvider<PrincipalService>.value(value: _FakePrincipalService()),
          ChangeNotifierProvider<NotificationService>.value(value: NotificationService()),
        ],
        child: const MaterialApp(home: PrincipalDashboardScreen()),
      ),
    );
    await tester.pump(const Duration(milliseconds: 200));

    await tester.tap(find.text('Attendance').first);
    await tester.pumpAndSettle();

    expect(find.text('Present + OD (credited)'), findsOneWidget);
    expect(find.text('Present Today'), findsNothing);
    expect(find.text('10'), findsOneWidget);
  });
}
