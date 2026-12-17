import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:attendance_marker_mobile/models/user_model.dart';
import 'package:attendance_marker_mobile/models/hod_models.dart';
import 'package:attendance_marker_mobile/services/hod_service.dart';
import 'package:attendance_marker_mobile/services/auth_service.dart';
import 'package:attendance_marker_mobile/core/theme/theme_service.dart';
import 'package:attendance_marker_mobile/core/theme/app_theme.dart';
import 'package:attendance_marker_mobile/hod/screens/hod_dashboard_screen.dart';

class MockAuthService extends ChangeNotifier implements AuthService {
  final UserModel _user = UserModel(
    id: 99,
    username: 'hod_cyber',
    email: 'hod@college.edu',
    role: 'HOD',
    isActive: true,
    fullName: 'Dr. Eleanor Vance',
    department: 'CSE Cyber Security',
    employeeId: 'HOD-CSE-01',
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

class MockHodService extends ChangeNotifier implements HodService {
  HodDashboardData? _dashboardData;
  List<HodStudentItem> _students = [];
  List<HodClassItem> _classes = [];
  List<HodFacultyItem> _facultyList = [];
  List<FacultySubstitutionModel> _substitutions = [];
  List<SupportTicketModel> _tickets = [];

  MockHodService() {
    _dashboardData = HodDashboardData(
      department: 'CSE Cyber Security',
      hodName: 'Dr. Eleanor Vance',
      employeeId: 'HOD-CSE-01',
      metrics: HodDashboardMetrics(
        totalStudents: 120,
        totalFaculty: 8,
        totalClasses: 4,
        totalSubjects: 12,
        attendanceShortageAlerts: 3,
        pendingTicketsCount: 1,
        unreadTicketRepliesCount: 1,
        unreadNotificationsCount: 2,
      ),
      todayAttendance: HodTodayAttendance(
        date: '2026-10-22',
        weekday: 'Thursday',
        totalMarked: 45,
        presentCount: 40,
        absentCount: 4,
        odCount: 1,
        attendancePercentage: 91.1,
      ),
      unmarkedClassesCount: 1,
      unmarkedClasses: [
        HodUnmarkedClass(
          entryId: 101,
          classId: 1,
          className: 'II Year CSE Cyber Security - Class 1',
          periodId: 2,
          periodName: 'Period 2 (10:00 - 10:50)',
          startTime: '10:00',
          endTime: '10:50',
          subjectName: 'Network Defense',
          assignedFacultyName: 'Prof. Alice Smith',
        ),
      ],
      facultyAbsencesToday: ['Prof. Alice Smith'],
      activeSubstitutionsToday: [
        {
          'id': 1,
          'period_name': 'Period 2',
          'class_name': 'Class 1',
          'subject_name': 'Network Defense',
          'absent_faculty_name': 'Prof. Alice Smith',
          'substitute_faculty_name': 'Prof. Bob Jones',
        }
      ],
    );

    _students = [
      HodStudentItem(
        id: 1,
        rollNumber: 'CS26001',
        fullName: 'Alexander Wright',
        email: 'alex@college.edu',
        className: 'II Year CSE - Class 1',
        attendancePercentage: 92.5,
        totalClasses: 40,
        attendedClasses: 37,
        isShortage: false,
      ),
      HodStudentItem(
        id: 2,
        rollNumber: 'CS26002',
        fullName: 'Catherine Bell',
        email: 'cat@college.edu',
        className: 'II Year CSE - Class 1',
        attendancePercentage: 68.0,
        totalClasses: 40,
        attendedClasses: 27,
        isShortage: true,
      ),
    ];

    _classes = [
      HodClassItem(id: 1, name: 'II Year CSE - Class 1', studentCount: 60, advisorName: 'Prof. Alice Smith'),
      HodClassItem(id: 2, name: 'III Year CSE - Class 2', studentCount: 60, advisorName: 'Prof. Bob Jones'),
    ];

    _facultyList = [
      HodFacultyItem(
        id: 1,
        employeeId: 'EMP01',
        fullName: 'Prof. Alice Smith',
        department: 'CSE Cyber Security',
        workloadPeriodsPerWeek: 12,
        assignedSubjects: ['Network Defense'],
        assignedClasses: ['II Year CSE - Class 1'],
      ),
      HodFacultyItem(
        id: 2,
        employeeId: 'EMP02',
        fullName: 'Prof. Bob Jones',
        department: 'CSE Cyber Security',
        workloadPeriodsPerWeek: 14,
        assignedSubjects: ['Cryptography'],
        assignedClasses: ['III Year CSE - Class 2'],
      ),
    ];

    _substitutions = [
      FacultySubstitutionModel(
        id: 1,
        date: '2026-10-22',
        periodId: 2,
        periodName: 'Period 2',
        classId: 1,
        className: 'Class 1',
        subjectId: 10,
        subjectName: 'Network Defense',
        absentFacultyId: 1,
        absentFacultyName: 'Prof. Alice Smith',
        substituteFacultyId: 2,
        substituteFacultyName: 'Prof. Bob Jones',
        reason: 'Symposium attendance',
        status: 'CONFIRMED',
      ),
    ];

    _tickets = [
      SupportTicketModel(
        id: 1,
        ticketNumber: 'GOON-2026-00001',
        title: 'Need 5 Lab Terminals',
        category: 'HARDWARE',
        priority: 'HIGH',
        status: 'IN_PROGRESS',
        unreadReplies: 1,
        updatedAt: '2026-10-22T10:00:00Z',
      ),
    ];
  }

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
  bool get isMessagesLoading => false;
  @override
  bool get hasAttemptedDashboardLoad => true;
  @override
  String? get dashboardError => null;
  @override
  int? get dashboardStatusCode => 200;
  @override
  HodMyTeachingData? get myTeaching => _dashboardData?.myTeaching;
  @override
  String? get errorMessage => null;
  @override
  HodDashboardData? get dashboardData => _dashboardData;
  @override
  bool get isAbsenteesLoading => false;
  @override
  String? get absenteesError => null;
  @override
  List<HodTodayAbsentee> get todayAbsentees => _dashboardData?.todayAbsentees ?? const [];
  @override
  bool get todayAttendanceRecorded => _dashboardData?.todayAttendance.attendanceRecorded ?? false;
  @override
  Future<List<HodTodayAbsentee>> fetchTodayAbsentees() async => todayAbsentees;

  @override
  List<HodStudentItem> get students => _students;
  @override
  int get totalStudents => _students.length;
  @override
  List<HodClassItem> get classes => _classes;
  @override
  List<HodFacultyItem> get facultyList => _facultyList;
  @override
  List<FacultySubstitutionModel> get substitutions => _substitutions;
  @override
  List<SupportTicketModel> get tickets => _tickets;
  @override
  int get unreadNotifications => 0;
  @override
  List<DepartmentMessageItem> get departmentMessages => [];

  @override
  Future<List<DepartmentMessageItem>> fetchDepartmentMessages() async {
    return [];
  }

  @override
  Future<List<Map<String, dynamic>>> fetchNotifications({bool unreadOnly = false}) async {
    return [];
  }

  @override
  Future<Map<String, dynamic>?> fetchReportFilterOptions({int? classId}) async {
    return {};
  }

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
  }) async {
    return null;
  }

  @override
  Future<Map<String, dynamic>?> fetchSubstitutionsReportPreview({
    String? fromDate,
    String? toDate,
    int? classId,
    int? originalFacultyId,
    int? substituteFacultyId,
    int? subjectId,
    String? status,
  }) async {
    return null;
  }

  @override
  Future<HodDashboardData?> fetchDashboard({int retries = 3}) async {
    notifyListeners();
    return _dashboardData;
  }

  @override
  Future<List<HodStudentItem>> fetchStudents({
    int? classId,
    String? search,
    String? semester,
    bool shortageOnly = false,
    int page = 1,
    int pageSize = 50,
  }) async {
    notifyListeners();
    return _students;
  }

  @override
  Future<List<HodClassItem>> fetchClasses() async {
    notifyListeners();
    return _classes;
  }

  @override
  Future<List<HodFacultyItem>> fetchFaculty({String? search}) async {
    notifyListeners();
    return _facultyList;
  }

  @override
  Future<List<FacultySubstitutionModel>> fetchSubstitutions({
    String? scope,
    String? date,
    int? facultyId,
    int? classId,
  }) async {
    notifyListeners();
    return _substitutions;
  }

  @override
  Future<List<SupportTicketModel>> fetchSupportTickets({
    String? status,
    String? priority,
    String? category,
    String? search,
  }) async {
    notifyListeners();
    return _tickets;
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

void main() {
  test('UserModel isHod correctly identifies HOD role', () {
    final hod = UserModel(
      id: 1,
      username: 'hod_user',
      email: 'hod@college.edu',
      role: 'HOD',
      isActive: true,
      fullName: 'Dr. Test HOD',
      department: 'CSE Cyber Security',
    );
    expect(hod.isHod, isTrue);
    expect(hod.isAdmin, isFalse);
    expect(hod.isFaculty, isFalse);
    expect(hod.isStudent, isFalse);
  });

  testWidgets('HodDashboardScreen renders overview, metrics, and navigation tabs', (WidgetTester tester) async {
    tester.view.physicalSize = const Size(1080, 2400);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(() => tester.view.resetPhysicalSize());

    final mockHod = MockHodService();
    final mockAuth = MockAuthService();

    await tester.pumpWidget(
      MultiProvider(
        providers: [
          ChangeNotifierProvider<AuthService>.value(value: mockAuth),
          ChangeNotifierProvider<HodService>.value(value: mockHod),
          ChangeNotifierProvider<ThemeService>(create: (_) => ThemeService()),
        ],
        child: MaterialApp(
          theme: AppTheme.lightTheme,
          home: const HodDashboardScreen(),
        ),
      ),
    );

    // Initial pump & settle
    await tester.pumpAndSettle();

    // Verify HOD Title & Header
    expect(find.text('HOD PORTAL'), findsOneWidget);
    expect(find.textContaining('CSE Cyber Security'), findsWidgets);
    expect(find.textContaining('Dr. Eleanor Vance'), findsWidgets);

    // Verify Metric KPI cards
    expect(find.text('Registered Students'), findsWidgets);
    expect(find.text('120'), findsOneWidget);
    expect(find.text('Registered Faculty'), findsOneWidget);
    expect(find.text('8'), findsOneWidget);

    // Verify Unmarked Classes Alert
    expect(find.textContaining('Awaiting Attendance Today'), findsOneWidget);

    // Verify Navigation Bar Tabs
    final navBar = find.byType(NavigationBar);
    expect(navBar, findsOneWidget);
    expect(find.descendant(of: navBar, matching: find.text('Overview')), findsOneWidget);
    expect(find.descendant(of: navBar, matching: find.text('Students')), findsOneWidget);
    expect(find.descendant(of: navBar, matching: find.text('Timetable')), findsOneWidget);
    expect(find.descendant(of: navBar, matching: find.text('Substitute')), findsOneWidget);
    expect(find.descendant(of: navBar, matching: find.text('Support')), findsNothing);

    // Tap Students Tab
    await tester.tap(find.descendant(of: navBar, matching: find.text('Students')));
    await tester.pumpAndSettle();

    // Verify Students roster renders
    expect(find.text('Alexander Wright'), findsOneWidget);
    expect(find.text('Catherine Bell'), findsOneWidget);
    expect(find.textContaining('CS26001'), findsOneWidget);

    // Tap Substitute Tab
    await tester.tap(find.descendant(of: navBar, matching: find.text('Substitute')));
    await tester.pumpAndSettle();

    // Verify Substitution list renders
    expect(find.text('New Substitution'), findsOneWidget);
    expect(find.textContaining('Prof. Alice Smith'), findsWidgets);
    expect(find.textContaining('Prof. Bob Jones'), findsWidgets);

    // Open Support from Profile Dropdown Menu (moved from NavigationBar)
    await tester.tap(find.byTooltip('Profile & Settings'));
    await tester.pumpAndSettle();
    expect(find.text('Support'), findsOneWidget);
    await tester.tap(find.text('Support'));
    await tester.pumpAndSettle();

    // Verify Support Tickets list renders
    expect(find.text('Support Tickets'), findsOneWidget);
    expect(find.textContaining('Need 5 Lab Terminals'), findsOneWidget);
    expect(find.text('GOON-2026-00001'), findsOneWidget);
  });
}
