import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:attendance_marker_mobile/core/theme/app_theme.dart';
import 'package:attendance_marker_mobile/core/theme/theme_service.dart';
import 'package:attendance_marker_mobile/models/user_model.dart';
import 'package:attendance_marker_mobile/models/hod_models.dart';
import 'package:attendance_marker_mobile/services/auth_service.dart';
import 'package:attendance_marker_mobile/services/hod_service.dart';
import 'package:attendance_marker_mobile/hod/screens/hod_dashboard_screen.dart';

class _TestHodAuthService extends ChangeNotifier implements AuthService {
  final UserModel _user = UserModel(
    id: 99,
    username: 'hod_cyber',
    email: 'hod@college.edu',
    role: 'HOD',
    isActive: true,
    fullName: 'Mathu HOD',
    department: 'CSE Cyber Security',
    employeeId: 'HOD-CYB-01',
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

class _ConfigurableHodService extends ChangeNotifier implements HodService {
  HodDashboardData _data;
  bool _absLoading = false;
  String? _absError;

  _ConfigurableHodService(this._data);

  void setAbsenteesState({
    bool? loading,
    String? error,
    bool? recorded,
    List<HodTodayAbsentee>? absentees,
  }) {
    if (loading != null) _absLoading = loading;
    _absError = error;
    final att = _data.todayAttendance;
    final newAbs = absentees ?? _data.todayAbsentees;
    final rec = recorded ?? att.attendanceRecorded;
    _data = HodDashboardData(
      department: _data.department,
      hodName: _data.hodName,
      employeeId: _data.employeeId,
      metrics: _data.metrics,
      todayAttendance: HodTodayAttendance(
        date: att.date,
        weekday: att.weekday,
        totalMarked: rec ? 10 : 0,
        presentCount: rec ? (10 - newAbs.length) : 0,
        absentCount: newAbs.length,
        odCount: 0,
        attendancePercentage: rec ? 90.0 : 0.0,
        attendanceRecorded: rec,
        absentStudentsCount: newAbs.length,
      ),
      unmarkedClassesCount: _data.unmarkedClassesCount,
      unmarkedClasses: _data.unmarkedClasses,
      facultyAbsencesToday: _data.facultyAbsencesToday,
      activeSubstitutionsToday: _data.activeSubstitutionsToday,
      todayClasses: _data.todayClasses,
      todayClassesCount: _data.todayClasses.length,
      todayAbsentees: newAbs,
      todayAbsenteesCount: newAbs.length,
    );
    notifyListeners();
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
  bool get isAbsenteesLoading => _absLoading;
  @override
  bool get hasAttemptedDashboardLoad => true;
  @override
  String? get dashboardError => null;
  @override
  int? get dashboardStatusCode => null;
  @override
  String? get errorMessage => null;
  @override
  String? get absenteesError => _absError;
  @override
  HodDashboardData? get dashboardData => _data;
  @override
  List<HodTodayAbsentee> get todayAbsentees => _data.todayAbsentees;
  @override
  bool get todayAttendanceRecorded => _data.todayAttendance.attendanceRecorded;
  @override
  List<HodStudentItem> get students => [
        HodStudentItem(
          id: 1,
          rollNumber: '721025149001',
          fullName: 'ABINAYA B',
          classId: 1,
          className: 'II Year CSE Cyber Security - Class 1',
          attendancePercentage: 79.0,
          totalClasses: 20,
          attendedClasses: 16,
          isShortage: false,
        ),
        HodStudentItem(
          id: 2,
          rollNumber: '721025149002',
          fullName: 'ABISHEK A',
          classId: 1,
          className: 'II Year CSE Cyber Security - Class 1',
          attendancePercentage: 68.0,
          totalClasses: 20,
          attendedClasses: 14,
          isShortage: true,
        ),
      ];
  @override
  int get totalStudents => 2;
  @override
  List<HodClassItem> get classes => [
        HodClassItem(
          id: 1,
          name: 'II Year CSE Cyber Security - Class 1',
          advisorName: 'Faculty One',
          studentCount: 63,
        ),
      ];
  @override
  List<HodFacultyItem> get facultyList => [];
  @override
  List<FacultySubstitutionModel> get substitutions => [
        FacultySubstitutionModel(
          id: 1,
          date: '2026-12-02',
          periodId: 1,
          periodName: 'Period 1',
          classId: 1,
          className: 'II Year CSE Cyber Security - Class 1',
          subjectId: 1,
          subjectName: 'Cyber Defense',
          absentFacultyId: 10,
          absentFacultyName: 'Prof. Alpha',
          substituteFacultyId: 11,
          substituteFacultyName: 'Prof. Beta',
          status: 'CONFIRMED',
          reason: 'Official duty',
        ),
      ];
  @override
  List<SupportTicketModel> get tickets => [
        SupportTicketModel(
          id: 1,
          ticketNumber: 'HOD-2026-001',
          title: 'Projector Issue',
          category: 'Infrastructure',
          priority: 'HIGH',
          status: 'OPEN',
          unreadReplies: 2,
        ),
      ];
  @override
  int get unreadNotifications => 2;
  @override
  List<DepartmentMessageItem> get departmentMessages => [];
  @override
  bool get isMessagesLoading => false;
  @override
  HodMyTeachingData? get myTeaching => null;

  @override
  Future<HodDashboardData?> fetchDashboard({int retries = 2}) async => _data;
  @override
  Future<List<HodTodayAbsentee>> fetchTodayAbsentees() async => _data.todayAbsentees;
  @override
  Future<List<DepartmentMessageItem>> fetchDepartmentMessages() async => [];
  @override
  Future<List<Map<String, dynamic>>> fetchNotifications({bool unreadOnly = false}) async => [];
  @override
  Future<Map<String, dynamic>?> fetchReportFilterOptions({int? classId}) async => {};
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
  Future<List<HodStudentItem>> fetchStudents({
    int? classId,
    String? search,
    String? semester,
    bool shortageOnly = false,
    int page = 1,
    int pageSize = 100,
  }) async =>
      students;
  @override
  Future<List<HodClassItem>> fetchClasses() async => classes;
  @override
  Future<List<HodFacultyItem>> fetchFaculty({String? search}) async => [];
  @override
  Future<List<FacultySubstitutionModel>> fetchSubstitutions({
    String scope = 'all',
    int? facultyId,
    int? classId,
    String? date,
  }) async =>
      substitutions;
  @override
  Future<List<SupportTicketModel>> fetchSupportTickets({
    String? status,
    String? category,
    String? priority,
    String? search,
  }) async =>
      tickets;
  @override
  Future<List<Map<String, dynamic>>> fetchTimetable({
    String? dayOfWeek,
    int? classId,
    int? facultyId,
    String? date,
  }) async =>
      [
        {
          'id': 1,
          'day_of_week': dayOfWeek ?? 'MONDAY',
          'period_id': 1,
          'period_number': 1,
          'period_name': 'Period 1',
          'start_time': '09:00',
          'end_time': '09:50',
          'class_id': 1,
          'class_name': 'II Year CSE Cyber Security - Class 1',
          'subject_id': 1,
          'subject_name': 'Network Security Lab',
          'subject_code': 'CS3401',
          'regular_faculty': 'Prof. Alpha',
          'effective_faculty': 'Prof. Alpha',
          'is_substituted': false,
          'room': 'Lab 2',
          'has_conflict': false,
        }
      ];
  @override
  Future<List<HodTimetableEntry>> fetchTimetableEntries({
    String? dayOfWeek,
    int? classId,
    int? facultyId,
    String? date,
  }) async =>
      [
        HodTimetableEntry(
          id: 1,
          dayOfWeek: 'MONDAY',
          periodId: 1,
          periodName: 'Period 1',
          periodNumber: 1,
          startTime: '09:00',
          endTime: '09:50',
          classId: 1,
          className: 'II Year CSE Cyber Security - Class 1',
          subjectId: 1,
          subjectName: 'Network Security Lab',
          subjectCode: 'CS3401',
          regularFaculty: 'Prof. Alpha',
          effectiveFaculty: 'Prof. Alpha',
          room: 'Lab 2',
        ),
      ];
  @override
  void clearError() {}
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

HodDashboardData _sampleData({
  bool recorded = true,
  List<HodTodayAbsentee> absentees = const [],
}) {
  return HodDashboardData(
    department: 'CSE Cyber Security',
    hodName: 'Mathu',
    employeeId: 'HOD-01',
    metrics: HodDashboardMetrics(
      totalStudents: 118,
      totalFaculty: 10,
      totalClasses: 2,
      totalSubjects: 12,
      attendanceShortageAlerts: 3,
      pendingTicketsCount: 1,
      unreadTicketRepliesCount: 1,
      unreadNotificationsCount: 2,
      todayClassesCount: 2,
    ),
    todayAttendance: HodTodayAttendance(
      date: '2026-12-02',
      weekday: 'Wednesday',
      totalMarked: recorded ? 63 : 0,
      presentCount: recorded ? (63 - absentees.length) : 0,
      absentCount: absentees.length,
      odCount: 0,
      attendancePercentage: recorded ? 95.2 : 0.0,
      attendanceRecorded: recorded,
      absentStudentsCount: absentees.length,
    ),
    unmarkedClassesCount: 0,
    unmarkedClasses: const [],
    facultyAbsencesToday: const [],
    activeSubstitutionsToday: const [],
    todayClassesCount: 2,
    todayAbsentees: absentees,
    todayAbsenteesCount: absentees.length,
    todayClasses: [
      HodClassSessionItem(
        timetableEntryId: 10,
        classId: 1,
        className: 'II Year CSE Cyber Security - Class 1',
        subjectId: 1,
        subjectName: 'Cryptography & Network Security',
        subjectCode: 'CS3402',
        periodId: 1,
        periodNumber: 1,
        periodName: 'Period 1',
        startTime: '09:00',
        endTime: '09:50',
        scheduledFacultyName: 'Prof. Alpha',
        effectiveFacultyName: 'Prof. Alpha',
        isSubstituted: false,
        status: 'COMPLETED',
        room: 'C-201',
      ),
      HodClassSessionItem(
        timetableEntryId: 11,
        classId: 2,
        className: 'III Year CSE Cyber Security - Class 1',
        subjectId: 2,
        subjectName: 'Ethical Hacking',
        subjectCode: 'CS3501',
        periodId: 2,
        periodNumber: 2,
        periodName: 'Period 2',
        startTime: '10:00',
        endTime: '10:50',
        scheduledFacultyName: 'Prof. Alpha',
        effectiveFacultyName: 'Prof. Beta',
        substituteFacultyName: 'Prof. Beta',
        isSubstituted: true,
        status: 'UPCOMING',
        room: 'Lab 1',
      ),
    ],
  );
}

void main() {
  testWidgets(
      "Today's Classes starts collapsed and expands/collapses smoothly, while Today's Absentees shows unrecorded, zero, error, and populated states without Detailed Attendance Records",
      (tester) async {
    tester.view.physicalSize = const Size(412, 915);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(() {
      tester.view.resetPhysicalSize();
      tester.view.resetDevicePixelRatio();
    });

    final service = _ConfigurableHodService(
      _sampleData(recorded: false, absentees: const []),
    );

    await tester.pumpWidget(
      MultiProvider(
        providers: [
          ChangeNotifierProvider<AuthService>(create: (_) => _TestHodAuthService()),
          ChangeNotifierProvider<HodService>.value(value: service),
          ChangeNotifierProvider<ThemeService>(
              create: (_) => ThemeService(initialThemeMode: ThemeMode.dark)),
        ],
        child: MaterialApp(
          theme: AppTheme.lightTheme,
          darkTheme: AppTheme.darkTheme,
          themeMode: ThemeMode.dark,
          home: const HodDashboardScreen(),
        ),
      ),
    );
    await tester.pump(const Duration(milliseconds: 300));
    await tester.pump(const Duration(milliseconds: 300));

    // Detailed Attendance Records removed
    expect(find.textContaining('Detailed Attendance Record'), findsNothing);

    // Scroll Today's Classes into view on compact mobile viewport
    await tester.scrollUntilVisible(
      find.text("Today's Classes"),
      250,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.pump(const Duration(milliseconds: 150));

    // Today's Classes collapsed initially: title + summary visible, period details hidden
    expect(find.text("Today's Classes"), findsAtLeastNWidgets(2));
    expect(find.text('2 classes scheduled • 1 upcoming'), findsOneWidget);
    expect(find.text('CS3402 • Cryptography & Network Security'), findsNothing);

    // Tap Today's Classes expand/collapse toggle -> expands details
    final toggle = find.byKey(const ValueKey('hod_today_classes_toggle'));
    await tester.ensureVisible(toggle);
    await tester.tap(toggle);
    await tester.pump(const Duration(milliseconds: 350));
    expect(find.text('CS3402 • Cryptography & Network Security'), findsOneWidget);

    // Tap toggle again -> collapses details
    await tester.ensureVisible(toggle);
    await tester.tap(toggle);
    await tester.pump(const Duration(milliseconds: 350));
    expect(find.text('CS3402 • Cryptography & Network Security'), findsNothing);

    // State 1: Attendance not yet recorded today
    await tester.scrollUntilVisible(
      find.text("Today's Absentees"),
      250,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.pump(const Duration(milliseconds: 150));
    expect(find.text("Today's Absentees"), findsOneWidget);
    expect(find.text('Attendance has not yet been recorded today.'), findsOneWidget);

    // State 2: Attendance recorded, 0 absentees
    service.setAbsenteesState(recorded: true, absentees: const []);
    await tester.pump(const Duration(milliseconds: 200));
    expect(find.text('No students are absent today.'), findsOneWidget);

    // State 3: Real absent students present
    service.setAbsenteesState(
      recorded: true,
      absentees: [
        HodTodayAbsentee(
          studentId: 2,
          studentName: 'ABISHEK A',
          rollNumber: '721025149002',
          classId: 1,
          className: 'II Year CSE Cyber Security - Class 1',
          absentPeriodsCount: 2,
          periods: const ['P1', 'P2'],
          status: 'ABSENT',
          statusLabel: 'Absent (2 periods: P1, P2)',
        ),
      ],
    );
    await tester.pump(const Duration(milliseconds: 200));
    await tester.scrollUntilVisible(
      find.text('ABISHEK A'),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('ABISHEK A'), findsOneWidget);
    expect(find.textContaining('721025149002'), findsOneWidget);
    expect(find.text('Absent (2 periods: P1, P2)'), findsOneWidget);

    // State 4: Error state with Retry button when list is empty
    service.setAbsenteesState(
      recorded: false,
      absentees: const [],
      error: 'Network timeout',
    );
    await tester.pump(const Duration(milliseconds: 200));
    await tester.scrollUntilVisible(
      find.text("Unable to load today's absentees."),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text("Unable to load today's absentees."), findsOneWidget);
    expect(find.text('Retry'), findsOneWidget);
  });

  testWidgets('HOD all tabs render cleanly across mobile, tablet, and desktop in both Light and Dark themes',
      (tester) async {
    final viewports = [
      const Size(360, 800),
      const Size(390, 844),
      const Size(768, 1024),
      const Size(1440, 900),
    ];

    for (final mode in [ThemeMode.dark, ThemeMode.light]) {
      for (final vp in viewports) {
        tester.view.physicalSize = vp;
        tester.view.devicePixelRatio = 1.0;

        final errors = <FlutterErrorDetails>[];
        final prev = FlutterError.onError;
        FlutterError.onError = (details) => errors.add(details);

        try {
          final service = _ConfigurableHodService(
            _sampleData(
              recorded: true,
              absentees: [
                HodTodayAbsentee(
                  studentId: 2,
                  studentName: 'ABISHEK A',
                  rollNumber: '721025149002',
                  className: 'II Year CSE Cyber Security - Class 1',
                  statusLabel: 'Absent (P1)',
                ),
              ],
            ),
          );

          await tester.pumpWidget(
            MultiProvider(
              providers: [
                ChangeNotifierProvider<AuthService>(create: (_) => _TestHodAuthService()),
                ChangeNotifierProvider<HodService>.value(value: service),
                ChangeNotifierProvider<ThemeService>(
                    create: (_) => ThemeService(initialThemeMode: mode)),
              ],
              child: MaterialApp(
                theme: AppTheme.lightTheme,
                darkTheme: AppTheme.darkTheme,
                themeMode: mode,
                home: const HodDashboardScreen(),
              ),
            ),
          );
          await tester.pump(const Duration(milliseconds: 250));
          expect(
            errors,
            isEmpty,
            reason: 'Initial errors on $mode @ $vp: ${errors.map((e) => e.exceptionAsString()).join('\n')}',
          );

          final navBar = find.byType(NavigationBar);
          for (final tab in ['Students', 'Timetable', 'Substitute', 'Overview']) {
            await tester.tap(find.descendant(of: navBar, matching: find.text(tab)));
            await tester.pump(const Duration(milliseconds: 250));
            expect(
              errors,
              isEmpty,
              reason: 'Errors on $mode @ $vp after tapping $tab: ${errors.map((e) => e.exceptionAsString()).join('\n')}',
            );
          }
        } finally {
          FlutterError.onError = prev;
        }
      }
    }

    tester.view.resetPhysicalSize();
    tester.view.resetDevicePixelRatio();
  });
}
