import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:attendance_marker_mobile/core/theme/app_theme.dart';
import 'package:attendance_marker_mobile/core/theme/theme_service.dart';
import 'package:attendance_marker_mobile/hod/screens/hod_dashboard_screen.dart';
import 'package:attendance_marker_mobile/models/hod_models.dart';
import 'package:attendance_marker_mobile/models/user_model.dart';
import 'package:attendance_marker_mobile/services/auth_service.dart';
import 'package:attendance_marker_mobile/services/hod_service.dart';

class _ReorgTestAuthService extends ChangeNotifier implements AuthService {
  final UserModel _user = UserModel(
    id: 101,
    username: 'hod_cse',
    email: 'hod_cse@goon.edu',
    role: 'HOD',
    isActive: true,
    fullName: 'Dr. A. Meenakshi',
    department: 'CSE Cyber Security',
    employeeId: 'HOD_CSE01',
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

class _ReorgTestHodService extends ChangeNotifier implements HodService {
  final HodDashboardData _data = HodDashboardData(
    department: 'CSE Cyber Security',
    hodName: 'Dr. A. Meenakshi',
    employeeId: 'HOD_CSE01',
    metrics: HodDashboardMetrics(
      totalStudents: 118,
      totalFaculty: 9,
      totalClasses: 2,
      totalSubjects: 14,
      attendanceShortageAlerts: 3,
      pendingTicketsCount: 1,
      unreadTicketRepliesCount: 0,
      unreadNotificationsCount: 4,
      todayClassesCount: 2,
      pendingAttendanceCount: 1,
    ),
    todayAttendance: HodTodayAttendance(
      date: '2026-12-04',
      weekday: 'Friday',
      totalMarked: 118,
      presentCount: 96,
      absentCount: 15,
      odCount: 7,
      attendancePercentage: 87.3,
      attendanceRecorded: true,
      absentStudentsCount: 15,
    ),
    unmarkedClassesCount: 1,
    unmarkedClasses: [
      HodUnmarkedClass(
        entryId: 10,
        classId: 1,
        className: 'II Year CSE Cyber Security - Class 1',
        periodId: 2,
        periodName: 'Period 2',
        startTime: '10:00',
        endTime: '10:50',
        subjectName: 'Foundations of Data Science',
        assignedFacultyName: 'Santhiya',
      ),
    ],
    facultyAbsencesToday: const [],
    activeSubstitutionsToday: const [],
    todayClassesCount: 1,
    todayClasses: [
      HodClassSessionItem(
        timetableEntryId: 10,
        classId: 1,
        className: 'II Year CSE Cyber Security - Class 1',
        subjectId: 1,
        subjectName: 'Foundations of Data Science',
        subjectCode: 'FDS',
        periodId: 2,
        periodNumber: 2,
        periodName: 'Period 2',
        startTime: '10:00',
        endTime: '10:50',
        scheduledFacultyName: 'Santhiya',
        effectiveFacultyName: 'Santhiya',
        isSubstituted: false,
        status: 'UPCOMING',
      ),
    ],
    todayAbsentees: const [],
    todayAbsenteesCount: 0,
    myTeaching: HodMyTeachingData(
      hasAssignments: true,
      facultyId: 50,
      facultyName: 'Dr. A. Meenakshi',
      department: 'CSE Cyber Security',
      todayClassesCount: 1,
      todayClasses: [
        HodTeachingClassItem(
          timetableEntryId: 901,
          classId: 1,
          className: 'II Year CSE Cyber Security - Class 1',
          subjectId: 33,
          subjectName: 'Network Security',
          subjectCode: 'NS',
          periodId: 4,
          periodNumber: 4,
          periodName: 'Period 4',
          startTime: '11:50',
          endTime: '12:40',
          status: 'NOT_STARTED',
          dayOfWeek: 'FRIDAY',
        ),
      ],
      allAssignments: [
        HodTeachingAssignmentItem(
          assignmentId: 1,
          subjectId: 33,
          subjectName: 'Network Security',
          subjectCode: 'NS',
          classId: 1,
          className: 'II Year CSE Cyber Security - Class 1',
          academicYear: '2026-2027',
          department: 'CSE Cyber Security',
        ),
      ],
      weeklyTimetable: [
        {
          'id': 900,
          'day_of_week': 'MONDAY',
          'period_number': 1,
          'period_name': 'Period 1',
          'start_time': '09:10',
          'end_time': '10:00',
          'subject_name': 'Cryptography Basics',
          'subject_code': 'CB',
          'class_name': 'II Year CSE Cyber Security - Class 1',
        },
        {
          'id': 901,
          'day_of_week': 'WEDNESDAY',
          'period_number': 3,
          'period_name': 'Period 3',
          'start_time': '11:10',
          'end_time': '12:00',
          'subject_name': 'Cloud Security Architecture',
          'subject_code': 'CSA',
          'class_name': 'III Year CSE Cyber Security - Class 1',
        },
        {
          'id': 902,
          'day_of_week': 'FRIDAY',
          'period_number': 4,
          'period_name': 'Period 4',
          'start_time': '11:50',
          'end_time': '12:40',
          'subject_name': 'Network Security',
          'subject_code': 'NS',
          'class_name': 'II Year CSE Cyber Security - Class 1',
        },
      ],
    ),
  );

  @override
  bool get isLoading => false;
  @override
  bool get isDashboardLoading => false;
  @override
  bool get isStudentsLoading => false;
  @override
  bool get isFacultyLoading => false;
  @override
  bool get isClassesLoading => false;
  @override
  bool get isSubstitutionsLoading => false;
  @override
  bool get isTicketsLoading => false;
  @override
  bool get isProfileLoading => false;
  @override
  bool get isAbsenteesLoading => false;
  @override
  bool get hasAttemptedDashboardLoad => true;
  @override
  String? get dashboardError => null;
  @override
  int? get dashboardStatusCode => null;
  @override
  String? get errorMessage => null;
  @override
  String? get absenteesError => null;
  @override
  HodDashboardData? get dashboardData => _data;
  @override
  List<HodTodayAbsentee> get todayAbsentees => const [];
  @override
  bool get todayAttendanceRecorded => true;
  @override
  List<HodStudentItem> get students => const [];
  @override
  int get totalStudents => 118;
  @override
  List<HodFacultyItem> get facultyList => const [];
  @override
  List<HodClassItem> get classes => const [];
  @override
  List<FacultySubstitutionModel> get substitutions => const [];
  @override
  List<SupportTicketModel> get tickets => const [];
  @override
  List<DepartmentMessageItem> get departmentMessages => const [];
  @override
  bool get isMessagesLoading => false;
  @override
  int get unreadNotifications => 4;
  @override
  HodMyTeachingData? get myTeaching => _data.myTeaching;

  @override
  Future<HodDashboardData?> fetchDashboard({int retries = 3}) async => _data;
  @override
  Future<List<HodStudentItem>> fetchStudents({
    int? classId,
    String? search,
    String? semester,
    bool shortageOnly = false,
    int page = 1,
    int pageSize = 100,
  }) async =>
      const [];
  @override
  Future<List<HodFacultyItem>> fetchFaculty({String? search}) async => const [];
  @override
  Future<List<HodClassItem>> fetchClasses() async => const [];
  @override
  Future<List<FacultySubstitutionModel>> fetchSubstitutions({
    String scope = 'all',
    int? facultyId,
    int? classId,
    String? date,
  }) async =>
      const [];
  @override
  Future<List<SupportTicketModel>> fetchSupportTickets({
    String? status,
    String? category,
    String? priority,
    String? search,
  }) async =>
      const [];
  @override
  Future<List<DepartmentMessageItem>> fetchDepartmentMessages() async => const [];
  @override
  Future<List<Map<String, dynamic>>> fetchNotifications({bool unreadOnly = false}) async =>
      const [];
  @override
  Future<Map<String, dynamic>?> fetchReportFilterOptions({int? classId}) async =>
      const {};
  @override
  Future<Map<String, dynamic>?> fetchAttendanceReportPreview({
    String? fromDate,
    String? toDate,
    int? classId,
    String? year,
    int? subjectId,
    int? facultyId,
    String? status,
    String? search,
  }) async =>
      null;
  @override
  Future<Map<String, dynamic>?> fetchSubstitutionsReportPreview({
    String? fromDate,
    String? toDate,
    int? classId,
    int? originalFacultyId,
    int? substituteFacultyId,
    int? subjectId,
    String? status,
  }) async =>
      null;
  @override
  Future<List<HodTimetableEntry>> fetchTimetableEntries({
    String? dayOfWeek,
    int? classId,
    int? facultyId,
    String? date,
  }) async =>
      const [];
  @override
  Future<List<HodTodayAbsentee>> fetchTodayAbsentees() async => const [];
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

Widget _wrapHod({
  required HodService hodService,
  required AuthService authService,
  ThemeMode themeMode = ThemeMode.light,
}) {
  return MultiProvider(
    providers: [
      ChangeNotifierProvider<AuthService>.value(value: authService),
      ChangeNotifierProvider<HodService>.value(value: hodService),
      ChangeNotifierProvider<ThemeService>(
        create: (_) => ThemeService(initialThemeMode: themeMode),
      ),
    ],
    child: MaterialApp(
      theme: AppTheme.lightTheme,
      darkTheme: AppTheme.darkTheme,
      themeMode: themeMode,
      home: const HodDashboardScreen(),
    ),
  );
}

void main() {
  testWidgets(
      'HOD Home Page order, one-row Attendance Status Summary, removed sections, and Profile -> My Teaching Weekly Schedule',
      (WidgetTester tester) async {
    for (final mode in [ThemeMode.light, ThemeMode.dark]) {
      for (final size in [
        const Size(360, 800),
        const Size(390, 844),
        const Size(1440, 900),
      ]) {
        tester.view.physicalSize = size;
        tester.view.devicePixelRatio = 1.0;

        final errors = <FlutterErrorDetails>[];
        final prevOnError = FlutterError.onError;
        FlutterError.onError = (d) => errors.add(d);

        try {
          await tester.pumpWidget(
            _wrapHod(
              hodService: _ReorgTestHodService(),
              authService: _ReorgTestAuthService(),
              themeMode: mode,
            ),
          );
          await tester.pumpAndSettle();
        } finally {
          FlutterError.onError = prevOnError;
        }
        expect(errors, isEmpty, reason: 'Overflow/layout error on $mode @ $size');

        // 1. Department Summary appears FIRST, Attendance Status Summary immediately SECOND
        final deptInfoY = tester.getTopLeft(find.text('Department of CSE Cyber Security')).dy;
        final deptSummaryY = tester.getTopLeft(find.text('Department Summary')).dy;
        final attSummaryY = tester.getTopLeft(find.text('Attendance Status Summary')).dy;
        expect(deptInfoY, lessThan(deptSummaryY));
        expect(deptSummaryY, lessThan(attSummaryY));

        // Verify date/period representation & one horizontal row for Present | Absent | On-Duty
        expect(find.text('Today • Friday, 2026-12-04'), findsOneWidget);
        final presentLabel = find.text('Present');
        final absentLabel = find.text('Absent');
        final onDutyLabel = find.text('On-Duty');
        expect(presentLabel, findsOneWidget);
        expect(absentLabel, findsOneWidget);
        expect(onDutyLabel, findsOneWidget);

        final pCenter = tester.getCenter(presentLabel);
        final aCenter = tester.getCenter(absentLabel);
        final oCenter = tester.getCenter(onDutyLabel);
        expect((pCenter.dy - aCenter.dy).abs(), lessThan(2.0),
            reason: 'Present and Absent must sit on one horizontal row ($mode @ $size)');
        expect((aCenter.dy - oCenter.dy).abs(), lessThan(2.0),
            reason: 'Absent and On-Duty must sit on one horizontal row ($mode @ $size)');
        expect(pCenter.dx, lessThan(aCenter.dx));
        expect(aCenter.dx, lessThan(oCenter.dx));
        expect(find.text('96'), findsOneWidget);
        expect(find.text('15'), findsOneWidget);
        expect(find.text('7'), findsOneWidget);

        // 2. Removed sections MUST NOT appear on Home Page body
        final homeBody = find.byType(RefreshIndicator);
        expect(find.descendant(of: homeBody, matching: find.text('My Teaching')), findsNothing);
        expect(find.text('Quick Department Actions'), findsNothing);
        expect(find.text('Assign Substitute'), findsNothing);
        expect(find.text('Raise Ticket'), findsNothing);
        expect(find.text('Department Messages & Announcements'), findsNothing);
        expect(find.text('Department Messages'), findsNothing);
        expect(find.text('Department Reports & Exports'), findsNothing);
        expect(find.text('Department Attendance Log'), findsNothing);
        expect(find.text('Faculty Substitution History'), findsNothing);
      }
    }

    // Verify Profile Dropdown -> My Teaching -> Today & Weekly Schedule flow
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(() {
      tester.view.resetPhysicalSize();
      tester.view.resetDevicePixelRatio();
    });

    await tester.pumpWidget(
      _wrapHod(
        hodService: _ReorgTestHodService(),
        authService: _ReorgTestAuthService(),
      ),
    );
    await tester.pumpAndSettle();

    // Open profile dropdown menu (My Teaching must NOT be duplicated in Profile menu; Support stays)
    await tester.tap(find.byTooltip('Profile & Settings'));
    await tester.pumpAndSettle();
    expect(find.text('Export Department Reports'), findsOneWidget);
    expect(find.text('Support'), findsOneWidget);
    expect(find.descendant(of: find.byType(PopupMenuItem<String>), matching: find.text('My Teaching')), findsNothing);
    // Dismiss popup menu
    await tester.tapAt(const Offset(10, 10));
    await tester.pumpAndSettle();

    // Navigate to My Teaching via bottom NavigationBar (between Students and Timetable)
    await tester.tap(find.descendant(of: find.byType(NavigationBar), matching: find.text('My Teaching')));
    await tester.pumpAndSettle();
    expect(find.text('Network Security'), findsWidgets);
    expect(find.text('NS'), findsWidgets);
    expect(find.text('Weekly Schedule'), findsOneWidget);

    // Switch to Weekly Schedule tab: verifies Entire Week Grid default + By Day toggle
    await tester.tap(find.text('Weekly Schedule'));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('my_teaching_mode_matrix')), findsOneWidget);
    expect(find.textContaining('Weekly Period'), findsOneWidget);

    await tester.tap(find.byKey(const ValueKey('my_teaching_mode_day')));
    await tester.pumpAndSettle();
    final mondayFinder = find.textContaining('MONDAY');
    await tester.ensureVisible(mondayFinder);
    await tester.tap(mondayFinder);
    await tester.pumpAndSettle();
    expect(find.text('Cryptography Basics'), findsOneWidget);

    final wednesdayFinder = find.textContaining('WEDNESDAY');
    await tester.ensureVisible(wednesdayFinder);
    await tester.tap(wednesdayFinder);
    await tester.pumpAndSettle();
    expect(find.text('Cloud Security Architecture'), findsOneWidget);
  });
}
