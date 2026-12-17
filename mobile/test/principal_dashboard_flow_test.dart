import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:attendance_marker_mobile/models/user_model.dart';
import 'package:attendance_marker_mobile/models/principal_models.dart';
import 'package:attendance_marker_mobile/models/hod_models.dart';
import 'package:attendance_marker_mobile/services/principal_service.dart';
import 'package:attendance_marker_mobile/services/auth_service.dart';
import 'package:attendance_marker_mobile/core/theme/theme_service.dart';
import 'package:attendance_marker_mobile/core/theme/app_theme.dart';
import 'package:attendance_marker_mobile/principal/screens/principal_dashboard_screen.dart';

class MockPrincipalAuthService extends ChangeNotifier implements AuthService {
  final UserModel _user = UserModel(
    id: 101,
    username: 'principal_main',
    email: 'principal@campus.edu',
    role: 'PRINCIPAL',
    isActive: true,
    fullName: 'Dr. K. S. Balasubramanian',
    department: 'Main Campus',
    employeeId: 'PRIN-MC-01',
  );

  @override
  UserModel? get currentUser => _user;
  @override
  bool get isAuthenticated => true;
  @override
  bool get isLoading => false;
  @override
  String? get errorMessage => null;
  @override
  bool get sessionExpired => false;
  @override
  bool get isNetworkError => false;

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class MockPrincipalService extends ChangeNotifier implements PrincipalService {
  PrincipalDashboardData? _dashboardData;
  List<PrincipalDepartmentItem> _departments = [];
  PrincipalAttendanceSummary? _attendanceSummary;
  List<CollegeAnnouncementModel> _announcements = [];
  List<SupportTicketModel> _tickets = [];
  List<Map<String, dynamic>> _notifications = [];

  MockPrincipalService() {
    _dashboardData = PrincipalDashboardData(
      institution: 'Main Campus',
      date: '2026-10-22',
      metrics: PrincipalDashboardMetrics(
        totalStudents: 1450,
        totalFaculty: 85,
        totalDepartments: 6,
        totalClasses: 36,
        overallAttendanceRate: 88.5,
        todaySessionsCount: 42,
        pendingApprovalsCount: 2,
        openTicketsCount: 1,
        unreadNotificationsCount: 1,
      ),
      departments: [
        DepartmentSummaryItem(
          department: 'Computer Science',
          hodName: 'Dr. S. Ramesh',
          facultyCount: 22,
          studentCount: 380,
          classCount: 8,
          todayAttendanceRate: 91.2,
        ),
        DepartmentSummaryItem(
          department: 'Mechanical Engineering',
          hodName: 'Dr. V. Anand',
          facultyCount: 18,
          studentCount: 290,
          classCount: 6,
          todayAttendanceRate: 84.0,
        ),
      ],
      shortageClassesCount: 1,
    );

    _departments = [
      PrincipalDepartmentItem(
        department: 'Computer Science',
        hodName: 'Dr. S. Ramesh',
        facultyCount: 22,
        studentCount: 380,
        classCount: 8,
        attendanceRate: 91.2,
      ),
    ];


    _tickets = [
      SupportTicketModel(
        id: 5,
        ticketNumber: 'PRIN-2026-00001',
        title: 'Auditorium Booking Conflict',
        category: 'Technical Issue',
        priority: 'HIGH',
        status: 'NEW',
        unreadReplies: 1,
      ),
    ];
  }

  @override
  bool get isLoading => false;
  @override
  String? get errorMessage => null;
  @override
  PrincipalDashboardData? get dashboardData => _dashboardData;
  @override
  List<PrincipalDepartmentItem> get departments => _departments;
  @override
  PrincipalAttendanceSummary? get attendanceSummary => _attendanceSummary;
  @override
  List<CollegeAnnouncementModel> get announcements => _announcements;
  @override
  List<SupportTicketModel> get tickets => _tickets;
  @override
  List<Map<String, dynamic>> get notifications => _notifications;
  @override
  int get unreadNotifications => 1;
  @override
  int get openTicketsCount => 1;

  @override
  Future<PrincipalDashboardData?> fetchDashboard() async => _dashboardData;
  @override
  Future<List<PrincipalDepartmentItem>> fetchDepartments() async => _departments;
  @override
  Future<PrincipalAttendanceSummary?> fetchAttendanceMonitoring({
    String? date,
    String? department,
    String? year,
    int? classId,
    String? status,
    String? search,
    double? threshold,
  }) async => _attendanceSummary;
  @override
  Future<List<CollegeAnnouncementModel>> fetchCommunications() async => _announcements;
  @override
  Future<List<SupportTicketModel>> fetchSupportTickets({String? status}) async => _tickets;

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

void main() {
  testWidgets('Principal Dashboard renders college metrics, department summaries, and tabs', (WidgetTester tester) async {
    tester.view.physicalSize = const Size(1280, 800);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(() {
      tester.view.resetPhysicalSize();
      tester.view.resetDevicePixelRatio();
    });

    final auth = MockPrincipalAuthService();
    final principalService = MockPrincipalService();
    final theme = ThemeService();

    await tester.pumpWidget(
      MultiProvider(
        providers: [
          ChangeNotifierProvider<AuthService>.value(value: auth),
          ChangeNotifierProvider<PrincipalService>.value(value: principalService),
          ChangeNotifierProvider<ThemeService>.value(value: theme),
        ],
        child: MaterialApp(
          theme: AppTheme.lightTheme,
          darkTheme: AppTheme.darkTheme,
          home: const PrincipalDashboardScreen(),
        ),
      ),
    );

    await tester.pumpAndSettle();

    // Verify Title & Subtitle
    expect(find.text('Main Campus'), findsOneWidget);
    expect(find.textContaining('PRINCIPAL'), findsOneWidget);

    // Verify Metrics
    expect(find.text('Total Students'), findsOneWidget);
    expect(find.text('1450'), findsOneWidget);
    expect(find.text('Total Faculty'), findsOneWidget);
    expect(find.text('85'), findsOneWidget);

    // Verify Department Summary Tile
    expect(find.text('Computer Science'), findsOneWidget);

    // Verify Tabs
    expect(find.text('Overview'), findsOneWidget);
    expect(find.text('Departments'), findsNWidgets(2)); // KPI label + Tab label
    expect(find.text('Attendance'), findsOneWidget);
    expect(find.text('Approvals'), findsNothing);
    expect(find.text('Reports'), findsOneWidget);
    expect(find.text('Announcements'), findsOneWidget);
    expect(find.text('Support'), findsOneWidget);
  });
}
