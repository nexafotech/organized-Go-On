import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:attendance_marker_mobile/core/theme/app_theme.dart';
import 'package:attendance_marker_mobile/core/theme/theme_service.dart';
import 'package:attendance_marker_mobile/models/user_model.dart';
import 'package:attendance_marker_mobile/models/principal_models.dart';
import 'package:attendance_marker_mobile/models/hod_models.dart';
import 'package:attendance_marker_mobile/services/auth_service.dart';
import 'package:attendance_marker_mobile/services/principal_service.dart';
import 'package:attendance_marker_mobile/principal/screens/principal_dashboard_screen.dart';
import 'package:attendance_marker_mobile/widgets/holiday/holiday_management_sheet.dart';

class _MockAuthService extends ChangeNotifier implements AuthService {
  final UserModel _user = UserModel(
    id: 1,
    username: 'principal',
    email: 'principal@campus.edu',
    role: 'PRINCIPAL',
    isActive: true,
    fullName: 'Dr. K. S. Ramanathan',
    department: 'Main Campus',
    employeeId: 'PRIN-01',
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

class _MockPrincipalService extends ChangeNotifier implements PrincipalService {
  @override
  bool get isLoading => false;
  @override
  String? get errorMessage => null;

  @override
  PrincipalDashboardData? get dashboardData => PrincipalDashboardData(
        institution: 'Main Campus',
        date: '2026-10-24',
        metrics: PrincipalDashboardMetrics(
          totalStudents: 179,
          totalFaculty: 22,
          totalDepartments: 3,
          totalClasses: 2,
          overallAttendanceRate: 92.4,
          todaySessionsCount: 4,
          pendingApprovalsCount: 0,
          openTicketsCount: 1,
          unreadNotificationsCount: 2,
        ),
        departments: [
          DepartmentSummaryItem(
            department: 'CSE Cyber Security',
            hodName: 'Mathu',
            facultyCount: 10,
            studentCount: 118,
            classCount: 2,
            todayAttendanceRate: 99.5,
          ),
        ],
        shortageClassesCount: 0,
      );

  @override
  List<PrincipalDepartmentItem> get departments => [
        PrincipalDepartmentItem(
          department: 'CSE Cyber Security',
          hodName: 'Mathu',
          facultyCount: 10,
          studentCount: 118,
          classCount: 2,
          attendanceRate: 99.5,
        ),
      ];

  @override
  PrincipalAttendanceSummary? get attendanceSummary =>
      PrincipalAttendanceSummary(
        date: '2026-10-24',
        totalMarkedRecords: 190,
        presentCount: 189,
        lateCount: 0,
        absentCount: 1,
        excusedCount: 0,
        attendanceRate: 99.5,
        totalEnrolled: 174,
        totalScheduledSessions: 4,
        completedSessions: 4,
        shortageStudents: const [],
        missingSessions: const [],
      );
  @override
  List<CollegeAnnouncementModel> get announcements => [];
  @override
  List<SupportTicketModel> get tickets => [];
  @override
  List<Map<String, dynamic>> get notifications => [];
  @override
  int get unreadNotifications => 0;
  @override
  int get openTicketsCount => 1;

  @override
  Future<PrincipalDashboardData?> fetchDashboard() async => dashboardData;
  @override
  Future<List<PrincipalDepartmentItem>> fetchDepartments() async => departments;
  @override
  Future<PrincipalAttendanceSummary?> fetchAttendanceMonitoring({
    String? date,
    String? department,
    String? year,
    int? classId,
    String? status,
    String? search,
    double? threshold,
  }) async =>
      attendanceSummary;
  @override
  Future<List<CollegeAnnouncementModel>> fetchCommunications() async => [];
  @override
  Future<List<SupportTicketModel>> fetchSupportTickets({String? status}) async =>
      [];
  @override
  Future<List<Map<String, dynamic>>> fetchNotifications(
          {bool unreadOnly = false}) async =>
      [];
  @override
  Future<Map<String, dynamic>?> fetchReportOptions() async => {
        'departments': ['All Departments', 'CSE Cyber Security'],
        'classes': [
          {'id': 1, 'name': 'II Year CSE Cyber Security - Class 1', 'department': 'CSE Cyber Security'}
        ],
        'default_from_date': '2026-10-24',
        'default_to_date': '2026-10-24',
      };
  @override
  Future<Map<String, dynamic>?> fetchCustomReportPreview({
    required String fromDate,
    required String toDate,
    String? department,
    String? year,
    int? classId,
    String? status,
    String? search,
  }) async =>
      {
        'from_date': fromDate,
        'to_date': toDate,
        'department': department ?? 'All Departments',
        'class_name': 'All Classes',
        'year': year ?? 'All Years',
        'total_students': 174,
        'total_sessions': 4,
        'present_count': 189,
        'absent_count': 1,
        'attendance_rate': 99.5,
        'class_summaries': [
          {
            'department': 'CSE Cyber Security',
            'class_name': 'II Year CSE Cyber Security - Class 1',
            'year': 'II Year',
            'enrolled': 119,
            'sessions': 4,
            'present': 189,
            'absent': 1,
            'rate': '99.5%',
            'status': 'Completed',
          }
        ],
        'records': [
          {
            'id': 1,
            'roll_number': '721025149001',
            'student_name': 'ABINAYA B',
            'class_name': 'II Year CSE Cyber Security - Class 1',
            'subject': 'Cyber Defense',
            'date': '2026-10-24',
            'status': 'PRESENT',
            'marked_by': 'Faculty',
            'marked_at': '09:30',
          }
        ],
      };

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

void main() {
  test('Semantic theme tokens preserve readable light and dark polarity', () {
    expect(AppColors.dark.isDark, isTrue);
    expect(AppColors.light.isDark, isFalse);
    expect(AppColors.dark.primary.computeLuminance(),
        greaterThan(AppColors.dark.onPrimary.computeLuminance()));
    expect(AppColors.light.onPrimary.computeLuminance(),
        greaterThan(AppColors.light.primary.computeLuminance()));
    expect(AppColors.dark.textMuted.computeLuminance(), greaterThan(0.25));
    expect(AppColors.dark.disabledText.computeLuminance(), greaterThan(0.20));
    expect(AppColors.dark.warning.computeLuminance(),
        greaterThan(AppColors.dark.onWarning.computeLuminance()));
    expect(AppTheme.darkTheme.datePickerTheme.backgroundColor,
        equals(AppColors.dark.surfaceElevated));
    expect(AppTheme.darkTheme.chipTheme.secondaryLabelStyle?.color,
        equals(AppColors.dark.onPrimary));
  });

  testWidgets(
      'Principal Reports tab hides Detailed Student Attendance Logs in dark mode without overflow',
      (WidgetTester tester) async {
    tester.view.physicalSize = const Size(412, 915);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(() {
      tester.view.resetPhysicalSize();
      tester.view.resetDevicePixelRatio();
    });

    final errors = <FlutterErrorDetails>[];
    final prevHandler = FlutterError.onError;
    FlutterError.onError = (details) {
      errors.add(details);
    };
    try {
      await tester.pumpWidget(
        MultiProvider(
          providers: [
            ChangeNotifierProvider<AuthService>(create: (_) => _MockAuthService()),
            ChangeNotifierProvider<PrincipalService>(
                create: (_) => _MockPrincipalService()),
            ChangeNotifierProvider<ThemeService>(
                create: (_) => ThemeService(initialThemeMode: ThemeMode.dark)),
          ],
          child: MaterialApp(
            theme: AppTheme.lightTheme,
            darkTheme: AppTheme.darkTheme,
            themeMode: ThemeMode.dark,
            home: const PrincipalDashboardScreen(),
          ),
        ),
      );
      await tester.pump(const Duration(milliseconds: 300));
      await tester.pump(const Duration(milliseconds: 300));

      // Tap Reports tab (ensure visible on narrow mobile tab bar)
      final reportsTab = find.text('Reports');
      await tester.ensureVisible(reportsTab);
      await tester.pump(const Duration(milliseconds: 100));
      await tester.tap(reportsTab);
      await tester.pump(const Duration(milliseconds: 300));
      await tester.pump(const Duration(milliseconds: 400));

      expect(find.textContaining('Report Preview'), findsOneWidget);
      expect(find.text('Class Performance Breakdown'), findsOneWidget);
      expect(find.textContaining('Detailed Student Attendance Logs'), findsNothing);
      expect(errors, isEmpty, reason: errors.map((e) => e.exceptionAsString()).join('\n'));
    } finally {
      FlutterError.onError = prevHandler;
    }
  });

  testWidgets(
      'HolidayManagementSheet renders without overflow on compact portrait and landscape dark viewports',
      (WidgetTester tester) async {
    final viewports = [
      const Size(360, 760),
      const Size(740, 360),
    ];

    for (final vp in viewports) {
      await tester.binding.setSurfaceSize(vp);
      final errors = <FlutterErrorDetails>[];
      final prevHandler = FlutterError.onError;
      FlutterError.onError = (details) => errors.add(details);

      await tester.pumpWidget(
        MultiProvider(
          providers: [
            ChangeNotifierProvider<ThemeService>(
                create: (_) => ThemeService(initialThemeMode: ThemeMode.dark)),
          ],
          child: MaterialApp(
            theme: AppTheme.lightTheme,
            darkTheme: AppTheme.darkTheme,
            themeMode: ThemeMode.dark,
            home: const Scaffold(
              body: HolidayManagementSheet(),
            ),
          ),
        ),
      );
      await tester.pump(const Duration(milliseconds: 300));
      expect(find.text('Holiday Management'), findsOneWidget);
      expect(errors, isEmpty, reason: 'Unexpected overflow/error on viewport $vp');
      FlutterError.onError = prevHandler;
    }
    await tester.binding.setSurfaceSize(null);
  });
}
