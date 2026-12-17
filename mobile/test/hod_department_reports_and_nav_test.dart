import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

import 'package:attendance_marker_mobile/core/theme/app_theme.dart';
import 'package:attendance_marker_mobile/core/theme/theme_service.dart';
import 'package:attendance_marker_mobile/hod/screens/hod_dashboard_screen.dart';
import 'package:attendance_marker_mobile/hod/screens/hod_department_reports_screen.dart';
import 'package:attendance_marker_mobile/models/hod_models.dart';
import 'package:attendance_marker_mobile/models/user_model.dart';
import 'package:attendance_marker_mobile/services/auth_service.dart';
import 'package:attendance_marker_mobile/services/hod_service.dart';
import 'package:attendance_marker_mobile/utils/timezone_utils.dart';
import 'package:attendance_marker_mobile/widgets/timetable/weekly_matrix_timetable_view.dart';

class _TestAuthService extends ChangeNotifier implements AuthService {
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

class _TestReportsHodService extends ChangeNotifier implements HodService {
  _TestReportsHodService({this.overrideDashboardData});
  final HodDashboardData? overrideDashboardData;
  Map<String, dynamic>? overrideTodayAbsentees;
  final List<Map<String, dynamic>> facultyCalls = [];
  final List<Map<String, dynamic>> studentCalls = [];
  final List<Map<String, dynamic>> todayAbsCalls = [];

  final HodDashboardData _data = HodDashboardData(
    department: 'CSE Cyber Security',
    hodName: 'Dr. A. Meenakshi',
    employeeId: 'HOD_CSE01',
    metrics: HodDashboardMetrics(
      totalStudents: 118,
      totalFaculty: 9,
      totalClasses: 2,
      totalSubjects: 14,
      attendanceShortageAlerts: 2,
      pendingTicketsCount: 1,
      unreadTicketRepliesCount: 0,
      unreadNotificationsCount: 2,
      todayClassesCount: 1,
      pendingAttendanceCount: 0,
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
    unmarkedClassesCount: 0,
    unmarkedClasses: const [],
    facultyAbsencesToday: const [],
    activeSubstitutionsToday: const [],
    todayClassesCount: 1,
    todayClasses: [
      HodClassSessionItem(
        timetableEntryId: 101,
        classId: 4,
        className: 'II Year CSE Cyber Security - Class 1',
        subjectId: 44,
        subjectName: 'Network Security',
        subjectCode: 'NS',
        periodId: 2,
        periodNumber: 2,
        periodName: 'Period 2',
        startTime: '10:00',
        endTime: '10:50',
        scheduledFacultyName: 'Dr. Mathu',
        effectiveFacultyName: 'Dr. Mathu',
        isSubstituted: false,
        status: 'UPCOMING',
      ),
    ],
    todayAbsentees: const [],
    todayAbsenteesCount: 0,
    myTeaching: HodMyTeachingData(
      hasAssignments: true,
      facultyId: 13,
      facultyName: 'Dr. A. Meenakshi',
      department: 'CSE Cyber Security',
      todayClassesCount: 1,
      todayClasses: [
        HodTeachingClassItem(
          timetableEntryId: 101,
          periodNumber: 2,
          periodName: 'Period 2',
          startTime: '10:00',
          endTime: '10:50',
          subjectName: 'Network Security',
          subjectCode: 'NS',
          classId: 4,
          className: 'II Year CSE Cyber Security - Class 1',
          status: 'NOT_STARTED',
          dayOfWeek: 'FRIDAY',
        ),
      ],
      allAssignments: [
        HodTeachingAssignmentItem(
          assignmentId: 11,
          subjectId: 44,
          subjectName: 'Network Security',
          subjectCode: 'NS',
          classId: 4,
          className: 'II Year CSE Cyber Security - Class 1',
          academicYear: '2026-2027',
          department: 'CSE Cyber Security',
        ),
      ],
      weeklyTimetable: [
        {
          'id': 101,
          'day_of_week': 'Monday',
          'period_number': 1,
          'period_name': 'Period 1',
          'start_time': '09:10',
          'end_time': '10:00',
          'subject_name': 'Cryptography Basics',
          'subject_code': 'CB',
          'class_name': 'II Year CSE Cyber Security - Class 1',
          'type': 'Theory',
        },
        {
          'id': 102,
          'day_of_week': 'Wednesday',
          'period_number': 3,
          'period_name': 'Period 3',
          'start_time': '11:10',
          'end_time': '12:00',
          'subject_name': 'Cloud Security Architecture',
          'subject_code': 'CSA',
          'class_name': 'III Year CSE Cyber Security - Class 2',
          'type': 'Theory',
        },
      ],
    ),
  );

  @override
  HodDashboardData? get dashboardData => overrideDashboardData ?? _data;
  @override
  bool get isLoading => false;
  @override
  bool get isDashboardLoading => false;
  @override
  bool get hasAttemptedDashboardLoad => true;
  @override
  String? get dashboardError => null;
  @override
  String? get errorMessage => null;
  @override
  int? get dashboardStatusCode => 200;
  @override
  int get unreadNotifications => 2;
  @override
  List<HodStudentItem> get students => const [];
  @override
  int get totalStudents => 118;
  @override
  List<HodClassItem> get classes => [
        HodClassItem(
          id: 4,
          name: 'II Year CSE Cyber Security - Class 1',
          gradeLevel: 'II Year',
          studentCount: 63,
          advisorName: 'Santhiya',
        ),
      ];
  @override
  List<HodFacultyItem> get facultyList => const [];
  @override
  List<FacultySubstitutionModel> get substitutions => const [];
  @override
  List<SupportTicketModel> get tickets => [
        SupportTicketModel(
          id: 1,
          ticketNumber: 'GOON-2026-00011',
          category: 'Reports or Export Problem',
          priority: 'NORMAL',
          title: 'Biometric Sync Check',
          status: 'OPEN',
          unreadReplies: 0,
          updatedAt: '2026-12-03T10:00:00Z',
        ),
      ];
  @override
  bool get isTicketsLoading => false;
  @override
  Future<HodDashboardData?> fetchDashboard({int retries = 3}) async => overrideDashboardData ?? _data;
  @override
  Future<List<HodClassItem>> fetchClasses() async => classes;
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
      tickets;
  @override
  Future<List<Map<String, dynamic>>> fetchNotifications({bool unreadOnly = false}) async => const [];
  @override
  Future<List<DepartmentMessageItem>> fetchDepartmentMessages() async => const [];
  @override
  bool get isMessagesLoading => false;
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
  Future<Map<String, dynamic>?> fetchReportFilterOptions({int? classId}) async => {
        'department': 'CSE Cyber Security',
        'academic_years': ['2026-2027'],
        'years': ['II Year', 'III Year'],
        'semesters': ['3', '5'],
        'sections': ['Class 1', 'Class 2'],
        'classes': [
          {'id': 4, 'name': 'II Year CSE Cyber Security - Class 1', 'academic_year': '2026-2027', 'year_label': 'II Year', 'section': 'Class 1'},
          {'id': 5, 'name': 'III Year CSE Cyber Security - Class 2', 'academic_year': '2026-2027', 'year_label': 'III Year', 'section': 'Class 2'},
        ],
        'subjects': [
          {'id': 44, 'name': 'Network Security', 'code': 'NS'},
        ],
        'faculty': [
          {'id': 13, 'full_name': 'Dr. Mathu', 'employee_id': 'HOD_MATHU'},
          {'id': 5, 'full_name': 'Sivakumar', 'employee_id': 'FAC03'},
        ],
        'students': [
          {'id': 1, 'roll_number': '721025149001', 'full_name': 'ABINAYA B', 'class_id': 4, 'year': 'II Year', 'section': 'Class 1', 'academic_year': '2026-2027', 'semester': '3'},
        ],
        'attendance_statuses': ['All', 'Present', 'Absent', 'On-Duty', 'Pending'],
        'substitution_statuses': ['All Statuses', 'CONFIRMED', 'CANCELLED'],
      };

  @override
  Future<Map<String, dynamic>> fetchFacultyReportPreview({
    String reportType = 'attendance',
    String? fromDate,
    String? toDate,
    String? period,
    int? facultyId,
    int? originalFacultyId,
    int? substituteFacultyId,
    String? academicYear,
    int? classId,
    int? subjectId,
    String? status,
  }) async {
    facultyCalls.add({
      'report_type': reportType,
      'faculty_id': facultyId,
      'status': status,
    });
    if (reportType == 'substitutions') {
      return {
        'department': 'CSE Cyber Security',
        'from_date': fromDate ?? '2026-10-01',
        'to_date': toDate ?? '2026-10-31',
        'total_records': 1,
        'confirmed_count': 1,
        'cancelled_count': 0,
        'pending_count': 0,
        'records': [
          {
            'id': 10,
            'absent_faculty': 'Princy',
            'substitute_faculty': 'Santhiya',
            'subject_name': 'Data Structures',
            'class_name': 'II Year CSE Cyber Security - Class 1',
            'section': 'Class 1',
            'date': '2026-10-24',
            'period': 'Period 3',
            'start_time': '11:10',
            'end_time': '12:00',
            'reason': 'Official Leave Coverage',
            'status': 'CONFIRMED',
          },
        ],
      };
    }
    return {
      'department': 'CSE Cyber Security',
      'from_date': fromDate ?? '2026-12-01',
      'to_date': toDate ?? '2026-12-04',
      'summary': {
        'total_faculty': 1,
        'present_sessions': 5,
        'on_duty_sessions': 1,
        'absent_sessions': 1,
        'pending_sessions': 0,
        'average_attendance_percentage': 85.7,
      },
      'faculty_summaries': [
        {
          'faculty_name': 'Dr. Mathu',
          'employee_id': 'HOD_MATHU',
          'department': 'CSE Cyber Security',
          'total_working_days': 4,
          'present_days': 3,
          'absent_days': 1,
          'on_duty_days': 1,
          'total_sessions': 7,
          'present_sessions': 5,
          'on_duty_sessions': 1,
          'pending_sessions': 0,
          'attendance_percentage': 85.7,
          'dates_summary': '2026-12-01, 2026-12-02',
        },
      ],
      'records': [
        {
          'date': '2026-12-01',
          'faculty_name': 'Dr. Mathu',
          'employee_id': 'HOD_MATHU',
          'period': 'Period 1',
          'time_slot': '09:10 - 10:00',
          'class_name': 'II Year CSE Cyber Security - Class 1',
          'section': 'Class 1',
          'subject_name': 'Network Security',
          'status': 'PRESENT',
          'remarks': 'Conducted class (63 records)',
        },
      ],
    };
  }

  @override
  Future<Map<String, dynamic>> fetchStudentReportPreview({
    String period = 'today',
    String? fromDate,
    String? toDate,
    String? academicYear,
    String? year,
    int? classId,
    String? semester,
    String? section,
    int? studentId,
    String? status,
    bool below75Only = false,
    int? subjectId,
    String? search,
  }) async {
    studentCalls.add({
      'period': period,
      'below_75_only': below75Only,
      'status': status,
    });
    return {
      'department': 'CSE Cyber Security',
      'period': period,
      'from_date': fromDate ?? '2026-12-04',
      'to_date': toDate ?? '2026-12-04',
      'applied_filters': {'status': status ?? 'All'},
      'summary': {
        'total_students_in_scope': 1,
        'present_records': 1,
        'absent_records': 0,
        'od_records': 0,
        'pending_records': 1,
        'below_75_count': below75Only ? 1 : 0,
        'overall_attendance_percentage': 100.0,
      },
      'daily_summaries': [],
      'student_summaries': below75Only
          ? [
              {
                'idx': 1,
                'student_id': 1,
                'roll_number': '721025149001',
                'student_name': 'ABINAYA B',
                'class_name': 'II Year CSE Cyber Security - Class 1',
                'section': 'Class 1',
                'semester': '3',
                'total_eligible_sessions': 20,
                'attended_sessions': 12,
                'missed_sessions': 8,
                'pending_sessions': 0,
                'attendance_percentage': 60.0,
                'is_below_75': true,
                'status_label': 'Below 75%',
              },
            ]
          : [],
      'records': [
        {
          'roll_number': '721025149001',
          'student_name': 'ABINAYA B',
          'class_name': 'II Year CSE Cyber Security - Class 1',
          'section': 'Class 1',
          'subject_name': 'Network Security',
          'session_label': 'Period 1 (09:10-10:00)',
          'attendance_date': '2026-12-04',
          'attendance_time': '09:15 AM',
          'status': 'PRESENT',
          'marked_by': 'Dr. Mathu',
        },
      ],
    };
  }

  @override
  Future<Map<String, dynamic>> fetchTodayAbsenteesReport({
    String? academicYear,
    String? year,
    int? classId,
    String? semester,
    String? section,
    int? studentId,
    int? subjectId,
    String? search,
  }) async {
    todayAbsCalls.add({
      'class_id': classId,
      'year': year,
      'semester': semester,
      'section': section,
      'student_id': studentId,
      'search': search,
    });
    return overrideTodayAbsentees ??
        {
          'date': '2026-12-04',
          'weekday': 'Friday',
          'department': 'CSE Cyber Security',
          'status_case': 'ABSENTEES_FOUND',
          'message': '1 absent student(s) (1 session record(s)) in completed attendance today.',
          'summary': {
            'total_scheduled_sessions': 2,
            'completed_sessions_count': 1,
            'pending_sessions_count': 1,
            'absent_records_count': 1,
            'unique_absent_students_count': 1,
          },
          'absentees': [
            {
              'student_id': 2,
              'student_name': 'ABISHEK A',
              'roll_number': '721025149002',
              'class_id': 4,
              'class_name': 'II Year CSE Cyber Security - Class 1',
              'year': 'II Year',
              'section': 'Class 1',
              'semester': '3',
              'subject_name': 'Data Structures',
              'period_number': 1,
              'period_name': 'Period 1',
              'period_time': '09:10 - 10:00',
              'attendance_date': '2026-12-04',
              'faculty_name': 'Dr. Mathu',
              'submission_status': 'COMPLETED',
            },
          ],
          'completed_sessions': [
            {
              'session_id': 91,
              'class_id': 4,
              'class_name': 'II Year CSE Cyber Security - Class 1',
              'year': 'II Year',
              'section': 'Class 1',
              'subject_name': 'Data Structures',
              'period_number': 1,
              'period_name': 'Period 1',
              'period_time': '09:10 - 10:00',
              'attendance_date': '2026-12-04',
              'faculty_name': 'Dr. Mathu',
              'submission_status': 'COMPLETED',
              'present_count': 62,
              'absent_count': 1,
              'od_count': 0,
            },
          ],
          'pending_sessions': [
            {
              'class_id': 4,
              'class_name': 'II Year CSE Cyber Security - Class 1',
              'year': 'II Year',
              'section': 'Class 1',
              'subject_name': 'Digital Principles',
              'period_number': 2,
              'period_name': 'Period 2',
              'period_time': '10:00 - 10:50',
              'attendance_date': '2026-12-04',
              'assigned_faculty_name': 'Santhiya',
              'submission_status': 'PENDING',
              'message': "Faculty needs to update today's attendance.",
            },
          ],
        };
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

void main() {
  Widget _wrap({
    required _TestReportsHodService hodService,
    required _TestAuthService authService,
    ThemeMode mode = ThemeMode.light,
    Key? appKey,
  }) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider<ThemeService>(create: (_) => ThemeService()),
        ChangeNotifierProvider<AuthService>.value(value: authService),
        ChangeNotifierProvider<HodService>.value(value: hodService),
      ],
      child: MaterialApp(
        key: appKey,
        theme: AppTheme.lightTheme,
        darkTheme: AppTheme.darkTheme,
        themeMode: mode,
        home: const HodDashboardScreen(),
      ),
    );
  }

  testWidgets(
    'Navigation removes Support from bottom bar, moves Support & My Teaching (full week matrix) to Profile menu, and opens Department Reports page',
    (tester) async {
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      for (final size in const [Size(390, 844), Size(1280, 800)]) {
        for (final mode in const [ThemeMode.light, ThemeMode.dark]) {
          tester.view.physicalSize = size;
          tester.view.devicePixelRatio = 1.0;

          final hodService = _TestReportsHodService();
          final authService = _TestAuthService();

          await tester.pumpWidget(_wrap(
            hodService: hodService,
            authService: authService,
            mode: mode,
            appKey: ValueKey('app_${size}_$mode'),
          ));
          await tester.pumpAndSettle();

          final navBar = find.byType(NavigationBar);
          expect(navBar, findsOneWidget);
          expect(find.descendant(of: navBar, matching: find.text('Overview')), findsOneWidget);
          expect(find.descendant(of: navBar, matching: find.text('Students')), findsOneWidget);
          expect(find.descendant(of: navBar, matching: find.text('My Teaching')), findsOneWidget);
          expect(find.descendant(of: navBar, matching: find.text('Timetable')), findsOneWidget);
          expect(find.descendant(of: navBar, matching: find.text('Substitute')), findsOneWidget);
          expect(find.descendant(of: navBar, matching: find.text('Support')), findsNothing);

          // Profile menu must include Export Department Reports and Support (no duplicate My Teaching)
          await tester.tap(find.byTooltip('Profile & Settings'));
          await tester.pumpAndSettle();
          expect(find.text('Export Department Reports'), findsOneWidget);
          expect(find.descendant(of: find.byType(PopupMenuItem<String>), matching: find.text('My Teaching')), findsNothing);
          expect(find.text('Support'), findsOneWidget);

          // 1. Open Support from Profile menu
          await tester.tap(find.text('Support'));
          await tester.pumpAndSettle();
          expect(find.text('Support Tickets'), findsOneWidget);
          expect(find.text('GOON-2026-00011'), findsOneWidget);
          await tester.pageBack();
          await tester.pumpAndSettle();

          // 2. Open My Teaching from bottom NavigationBar -> Weekly Schedule renders WeeklyMatrixTimetableView
          await tester.tap(find.descendant(of: navBar, matching: find.text('My Teaching')));
          await tester.pumpAndSettle();
          await tester.tap(find.text('Weekly Schedule'));
          await tester.pumpAndSettle();
          expect(find.byType(WeeklyMatrixTimetableView), findsOneWidget);
          await tester.tap(find.descendant(of: navBar, matching: find.text('Overview')));
          await tester.pumpAndSettle();

          // 3. Open Export Department Reports -> opens dedicated HodDepartmentReportsScreen page
          await tester.tap(find.byTooltip('Profile & Settings'));
          await tester.pumpAndSettle();
          await tester.tap(find.text('Export Department Reports'));
          await tester.pumpAndSettle();
          expect(find.byType(HodDepartmentReportsScreen), findsOneWidget);
          expect(find.text('Department Reports'), findsOneWidget);
          expect(find.text('Faculty Details'), findsOneWidget);
          expect(find.text('Student Details'), findsOneWidget);
          await tester.drag(find.byType(ListView).last, const Offset(0, -450));
          await tester.pumpAndSettle();
          expect(find.textContaining('Dr. Mathu'), findsWidgets);

          // Switch to Substitutions
          await tester.drag(find.byType(ListView).last, const Offset(0, 450));
          await tester.pumpAndSettle();
          await tester.tap(find.byKey(const ValueKey('fac_type_substitutions')));
          await tester.pumpAndSettle();
          await tester.drag(find.byType(ListView).last, const Offset(0, -450));
          await tester.pumpAndSettle();
          expect(find.textContaining('Princy'), findsWidgets);
          expect(find.textContaining('Santhiya'), findsWidgets);

          // Switch to Student Details & Below 75%
          final stuListScrollable = find.descendant(
            of: find.byType(ListView).last,
            matching: find.byType(Scrollable),
          ).first;
          await tester.tap(find.byKey(const ValueKey('reports_tab_student')));
          await tester.pumpAndSettle();
          await tester.scrollUntilVisible(
            find.textContaining('ABINAYA B'),
            300.0,
            scrollable: stuListScrollable,
          );
          await tester.pumpAndSettle();
          expect(find.textContaining('ABINAYA B'), findsWidgets);

          final below75Finder = find.byKey(const ValueKey('stu_below_75_switch'));
          await tester.scrollUntilVisible(
            below75Finder,
            -300.0,
            scrollable: stuListScrollable,
          );
          await tester.pumpAndSettle();
          await tester.tap(below75Finder);
          await tester.pumpAndSettle();
          await tester.scrollUntilVisible(
            find.textContaining('60.0%'),
            300.0,
            scrollable: stuListScrollable,
          );
          await tester.pumpAndSettle();
          expect(find.textContaining('60.0%'), findsWidgets);

          await tester.pageBack();
          await tester.pumpAndSettle();
        }
      }
    },
  );

  testWidgets(
    'HOD awaiting attendance banner sorts chronologically, toggles full list, and highlights simultaneous live/ended-pending classes',
    (tester) async {
      tester.view.physicalSize = const Size(1280, 800);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      final unsortedUnmarked = [
        HodUnmarkedClass(entryId: 220, classId: 4, className: 'II Year - Class 1', periodId: 6, periodNumber: 6, periodName: 'Period 6', startTime: '14:30', endTime: '15:20', subjectName: 'DS', assignedFacultyName: 'Dr. Mathu'),
        HodUnmarkedClass(entryId: 215, classId: 4, className: 'II Year - Class 1', periodId: 1, periodNumber: 1, periodName: 'Period 1', startTime: '09:10', endTime: '10:00', subjectName: 'DPCO', assignedFacultyName: 'Lakshmi'),
        HodUnmarkedClass(entryId: 221, classId: 4, className: 'II Year - Class 1', periodId: 7, periodNumber: 7, periodName: 'Period 7', startTime: '15:20', endTime: '16:10', subjectName: 'FDS', assignedFacultyName: 'Santhiya'),
        HodUnmarkedClass(entryId: 216, classId: 4, className: 'II Year - Class 1', periodId: 2, periodNumber: 2, periodName: 'Period 2', startTime: '10:00', endTime: '10:50', subjectName: 'IKS', assignedFacultyName: 'Santhiya'),
        HodUnmarkedClass(entryId: 217, classId: 5, className: 'III Year - Class 2', periodId: 3, periodNumber: 3, periodName: 'Period 3', startTime: '11:10', endTime: '12:00', subjectName: 'ENT', assignedFacultyName: 'Showmiya'),
        HodUnmarkedClass(entryId: 218, classId: 5, className: 'III Year - Class 2', periodId: 4, periodNumber: 4, periodName: 'Period 4', startTime: '12:00', endTime: '12:50', subjectName: 'SDBMS', assignedFacultyName: 'Shankar'),
      ];

      final todayClasses = [
        HodClassSessionItem(timetableEntryId: 215, classId: 4, className: 'II Year - Class 1', subjectId: 1, subjectName: 'DPCO', periodId: 1, periodNumber: 1, periodName: 'Period 1', startTime: '09:10', endTime: '10:00', scheduledFacultyName: 'Lakshmi', effectiveFacultyName: 'Lakshmi', isSubstituted: false, status: 'COMPLETED', attendanceMarked: false),
        HodClassSessionItem(timetableEntryId: 217, classId: 4, className: 'II Year - Class 1', subjectId: 2, subjectName: 'DS Lab', periodId: 3, periodNumber: 3, periodName: 'Period 3', startTime: '11:10', endTime: '12:00', scheduledFacultyName: 'Showmiya', effectiveFacultyName: 'Showmiya', isSubstituted: false, status: 'IN_PROGRESS', attendanceMarked: false),
        HodClassSessionItem(timetableEntryId: 259, classId: 5, className: 'III Year - Class 2', subjectId: 3, subjectName: 'ENT', periodId: 3, periodNumber: 3, periodName: 'Period 3', startTime: '11:10', endTime: '12:00', scheduledFacultyName: 'Showmiya', effectiveFacultyName: 'Showmiya', isSubstituted: false, status: 'IN_PROGRESS', attendanceMarked: false),
      ];

      final hodData = HodDashboardData(
        department: 'CSE Cyber Security',
        hodName: 'Dr. Mathu',
        metrics: HodDashboardMetrics(totalStudents: 118, totalFaculty: 8, totalClasses: 2, totalSubjects: 10, attendanceShortageAlerts: 1, pendingTicketsCount: 0, unreadTicketRepliesCount: 0, unreadNotificationsCount: 0, todayClassesCount: 3, pendingAttendanceCount: 6),
        todayAttendance: HodTodayAttendance(date: '2026-12-03', weekday: 'Thursday', totalMarked: 0, presentCount: 0, absentCount: 0, odCount: 0, attendancePercentage: 0, attendanceRecorded: false),
        unmarkedClassesCount: 6,
        unmarkedClasses: unsortedUnmarked,
        facultyAbsencesToday: const [],
        activeSubstitutionsToday: const [],
        todayClasses: todayClasses,
        todayClassesCount: 3,
        pendingAttendanceCount: 6,
      );

      final hodService = _TestReportsHodService(overrideDashboardData: hodData);
      final authService = _TestAuthService();

      await tester.pumpWidget(_wrap(
        hodService: hodService,
        authService: authService,
        mode: ThemeMode.light,
        appKey: const ValueKey('app_logical_checks'),
      ));
      await tester.pumpAndSettle();

      // Header clearly indicates 4 of 6 shown + offers View all (6) button
      expect(find.text('6 Class(es) Awaiting Attendance Today'), findsOneWidget);
      expect(find.text('Showing 4 of 6 classes (2 more)'), findsOneWidget);
      expect(find.text('View all (6)'), findsOneWidget);

      // Chronological order puts Period 1..4 visible BEFORE Period 6 & Period 7
      expect(find.textContaining('Period 1 (09:10 - 10:00)'), findsOneWidget);
      expect(find.textContaining('Period 2 (10:00 - 10:50)'), findsOneWidget);
      expect(find.textContaining('Period 7 (15:20 - 16:10)'), findsNothing);

      // Expand to verify all 6 items show cleanly
      await tester.tap(find.byKey(const ValueKey('hod_unmarked_toggle')));
      await tester.pumpAndSettle();
      expect(find.text('Showing all 6 classes (chronological order)'), findsOneWidget);
      expect(find.text('Show fewer'), findsOneWidget);
      expect(find.textContaining('Period 6 (14:30 - 15:20)'), findsOneWidget);
      expect(find.textContaining('Period 7 (15:20 - 16:10)'), findsOneWidget);

      // Expand Today's Classes & check both Class 1 and Class 2 P3 show LIVE NOW, and unmarked ended P1 shows Ended • Pending
      final todayToggle = find.byKey(const ValueKey('hod_today_classes_toggle'));
      await tester.scrollUntilVisible(
        todayToggle,
        250.0,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.pumpAndSettle();
      await tester.tap(todayToggle);
      await tester.pumpAndSettle();
      expect(find.text('LIVE NOW'), findsNWidgets(2));
      expect(find.text('Ended • Pending'), findsOneWidget);
    },
  );

  testWidgets(
    'Department Reports Shortage (<75%) dropdown expands Today Absentees across Case A (absentees + pending), Case B (pending), and Case C (no absentees)',
    (tester) async {
      tester.view.physicalSize = const Size(1280, 900);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      final hodService = _TestReportsHodService();
      final authService = _TestAuthService();

      await tester.pumpWidget(
        MultiProvider(
          providers: [
            ChangeNotifierProvider<ThemeService>(create: (_) => ThemeService()),
            ChangeNotifierProvider<AuthService>.value(value: authService),
            ChangeNotifierProvider<HodService>.value(value: hodService),
          ],
          child: MaterialApp(
            theme: AppTheme.lightTheme,
            home: const HodDepartmentReportsScreen(
              department: 'CSE Cyber Security',
              initialCategory: HodReportCategory.student,
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Collapsed initially: option with downward arrow visible, expanded panel hidden
      final toggleFinder = find.byKey(const ValueKey('stu_shortage_dropdown_toggle'));
      expect(toggleFinder, findsOneWidget);
      expect(find.text('Shortage (<75%)'), findsOneWidget);
      expect(find.byKey(const ValueKey('stu_shortage_dropdown_arrow')), findsOneWidget);
      expect(find.byKey(const ValueKey('today_absentees_dropdown_section')), findsNothing);

      // Expand Case A: Completed session absentees + separate pending faculty update
      await tester.tap(toggleFinder);
      await tester.pumpAndSettle();

      expect(hodService.todayAbsCalls.length, 1);
      expect(find.byKey(const ValueKey('today_absentees_dropdown_section')), findsOneWidget);
      expect(find.text("Today's Absentees"), findsWidgets);
      expect(find.text('ABISHEK A'), findsWidgets);
      expect(find.text('721025149002'), findsWidgets);
      expect(find.text('Data Structures'), findsWidgets);
      expect(find.text('Dr. Mathu'), findsWidgets);
      expect(find.text('Completed'), findsWidgets);
      expect(find.textContaining('Digital Principles'), findsWidgets);
      expect(find.textContaining('Santhiya'), findsWidgets);
      expect(find.text('Pending'), findsWidgets);

      // Collapse again cleanly
      await tester.tap(toggleFinder);
      await tester.pumpAndSettle();
      expect(find.byKey(const ValueKey('today_absentees_dropdown_section')), findsNothing);

      // Case B: Faculty has NOT updated attendance yet -> must display prompt & zero fake absentees
      hodService.overrideTodayAbsentees = {
        'date': '2026-12-04',
        'weekday': 'Friday',
        'department': 'CSE Cyber Security',
        'status_case': 'PENDING_ATTENDANCE',
        'message': "Faculty needs to update today's attendance.",
        'summary': {
          'total_scheduled_sessions': 1,
          'completed_sessions_count': 0,
          'pending_sessions_count': 1,
          'absent_records_count': 0,
          'unique_absent_students_count': 0,
        },
        'absentees': [],
        'completed_sessions': [],
        'pending_sessions': [
          {
            'class_id': 4,
            'class_name': 'II Year CSE Cyber Security - Class 1',
            'year': 'II Year',
            'section': 'Class 1',
            'subject_name': 'Network Security',
            'period_number': 3,
            'period_name': 'Period 3',
            'period_time': '11:10 - 12:00',
            'attendance_date': '2026-12-04',
            'assigned_faculty_name': 'Showmiya',
            'submission_status': 'PENDING',
            'message': "Faculty needs to update today's attendance.",
          },
        ],
      };

      await tester.tap(toggleFinder);
      await tester.pumpAndSettle();
      expect(find.byKey(const ValueKey('today_abs_pending_banner')), findsOneWidget);
      expect(find.text("Faculty needs to update today's attendance."), findsWidgets);

      // Collapse & Switch to Case C: Completed with ZERO absentees
      await tester.tap(toggleFinder);
      await tester.pumpAndSettle();
      hodService.overrideTodayAbsentees = {
        'date': '2026-12-04',
        'weekday': 'Friday',
        'department': 'CSE Cyber Security',
        'status_case': 'NO_ABSENTEES',
        'message': 'No absentees recorded today.',
        'summary': {
          'total_scheduled_sessions': 1,
          'completed_sessions_count': 1,
          'pending_sessions_count': 0,
          'absent_records_count': 0,
          'unique_absent_students_count': 0,
        },
        'absentees': [],
        'completed_sessions': [
          {
            'session_id': 92,
            'class_id': 4,
            'class_name': 'II Year CSE Cyber Security - Class 1',
            'year': 'II Year',
            'section': 'Class 1',
            'subject_name': 'Data Structures',
            'period_number': 1,
            'period_name': 'Period 1',
            'period_time': '09:10 - 10:00',
            'attendance_date': '2026-12-04',
            'faculty_name': 'Dr. Mathu',
            'submission_status': 'COMPLETED',
            'present_count': 63,
            'absent_count': 0,
            'od_count': 0,
          },
        ],
        'pending_sessions': [],
      };

      await tester.tap(toggleFinder);
      await tester.pumpAndSettle();
      expect(find.byKey(const ValueKey('today_abs_none_banner')), findsOneWidget);
      expect(find.text('No absentees recorded today.'), findsOneWidget);
    },
  );

  test('DepartmentMessageItem parses backend naive UTC timestamps into accurate IST and relative time', () {
    final msg = DepartmentMessageItem.fromJson({
      'id': 501,
      'department': 'CSE Cyber Security',
      'title': 'Urgent Notice',
      'content': 'Sent at 12:02 AM IST',
      'priority': 'URGENT',
      'target_audience': 'ALL',
      'is_forwarded': false,
      'recipients_count': 63,
      'created_at': '2026-12-03T18:32:00', // 00:02 AM IST on Dec 04
    });

    final nowUtc = DateTime.utc(2026, 12, 3, 18, 32, 10);
    expect(msg.createdAt, isNotNull);
    expect(msg.createdAt!.isUtc, isTrue);
    expect(TimezoneUtils.formatRelativeTime(msg.createdAt!, clockNow: nowUtc), 'Just now');
    expect(TimezoneUtils.formatIstDateTime(msg.createdAt!), '04 Dec 2026, 12:02 AM IST');
  });
}
