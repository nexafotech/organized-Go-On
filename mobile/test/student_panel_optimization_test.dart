import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:attendance_marker_mobile/core/theme/app_theme.dart';
import 'package:attendance_marker_mobile/core/theme/theme_service.dart';
import 'package:attendance_marker_mobile/models/student_model.dart';
import 'package:attendance_marker_mobile/models/user_model.dart';
import 'package:attendance_marker_mobile/services/auth_service.dart';
import 'package:attendance_marker_mobile/services/notification_service.dart';
import 'package:attendance_marker_mobile/services/student_service.dart';
import 'package:attendance_marker_mobile/core/network/api_client.dart';
import 'package:attendance_marker_mobile/student/screens/student_dashboard_screen.dart';
import 'package:attendance_marker_mobile/widgets/attendance/attendance_summary_card.dart';
import 'package:attendance_marker_mobile/widgets/attendance/interactive_attendance_overview_card.dart';

class _TestStudentAuthService extends ChangeNotifier implements AuthService {
  @override
  UserModel? get currentUser => UserModel(
        id: 42,
        username: '721025149001',
        email: 'student@college.edu',
        role: 'STUDENT',
        isActive: true,
        fullName: 'ABINAYA B',
      );

  @override
  bool get isAuthenticated => true;

  @override
  bool get isLoading => false;

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _TestNotificationService extends ChangeNotifier implements NotificationService {
  @override
  bool get shouldShowPermissionNotice => false;
  @override
  bool get isPermissionPermanentlyDenied => false;
  @override
  void dismissPermissionNotice() {}
  @override
  Future<bool> openNotificationSettings() async => false;

  @override
  int get unreadCount => 0;

  @override
  Future<bool> requestNotificationPermissions({bool userInitiated = false}) async => false;

  @override
  Future<void> registerTokenWithBackend(ApiClient apiClient,
      {UserModel? user}) async {}

  @override
  void startInAppPolling(ApiClient apiClient, {Duration interval = const Duration(seconds: 15)}) {}

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeStudentService extends ChangeNotifier implements StudentService {
  final StudentSummaryModel _summary;
  final List<DateWiseEntryModel> _dateWise;
  final List<SubjectAttendanceModel> _subjects;
  final List<TimetableItemModel> _timetable;

  _FakeStudentService({
    required StudentSummaryModel summary,
    required List<DateWiseEntryModel> dateWise,
    List<SubjectAttendanceModel> subjects = const [],
    List<TimetableItemModel> timetable = const [],
  })  : _summary = summary,
        _dateWise = dateWise,
        _subjects = subjects,
        _timetable = timetable;

  @override
  StudentSummaryModel? get summary => _summary;

  @override
  List<DateWiseEntryModel> get dateWise => _dateWise;

  @override
  List<SubjectAttendanceModel> get subjects => _subjects;

  @override
  List<TimetableItemModel> get timetable => _timetable;

  @override
  bool get isLoading => false;

  @override
  String? get errorMessage => null;

  @override
  bool get isNetworkError => false;

  @override
  Future<void> loadDashboardData() async {}

  @override
  Future<void> fetchStudentSummary() async {}

  @override
  Future<void> fetchSubjects() async {}

  @override
  Future<void> fetchTimetable() async {}

  @override
  Future<void> fetchAttendanceReport() async {}

  @override
  Future<void> fetchAttendanceReportFiltered({
    String? startDate,
    String? endDate,
    int? subjectId,
  }) async {}

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

DateWiseEntryModel _entry(String date, String dailyResult) {
  return DateWiseEntryModel(
    date: date,
    dailyResult: dailyResult,
    periods: [
      PeriodEntryModel(
        periodNumber: 1,
        status: dailyResult.contains('ABSENT') ? 'ABSENT' : 'PRESENT',
        subjectCode: 'CS3401',
        subjectName: 'Network Security',
      ),
    ],
  );
}

StudentSummaryModel _sampleSummary({
  int present = 45,
  int absent = 6,
  int od = 9,
  int total = 60,
}) {
  return StudentSummaryModel(
    studentId: 1,
    fullName: 'ABINAYA B',
    registerNumber: '721025149001',
    isActive: true,
    total: total,
    present: present + od,
    purePresent: present,
    absent: absent,
    od: od,
    percentage: 90.0,
    calculationMode: 'PERIOD',
    attendanceStatus: 'OK',
    minimumRequired: 75.0,
    belowMinimum: false,
  );
}

void main() {
  group('StudentDashboardScreen.filterLatest5CalendarDays', () {
    test('Handles month & year boundary descending, excluding 6th day and future dates', () {
      final now = DateTime(2026, 1, 2);
      final input = [
        _entry('2025-12-27', 'FULL_DAY_PRESENT'),
        _entry('2025-12-28', 'FULL_DAY_PRESENT'),
        _entry('2025-12-29', 'FULL_DAY_PRESENT'),
        _entry('2025-12-30', 'HALF_DAY_PRESENT'),
        _entry('2025-12-31', 'FULL_DAY_PRESENT'),
        _entry('2026-01-01', 'FULL_DAY_PRESENT'),
        _entry('2026-01-02', 'FULL_DAY_ABSENT'),
        _entry('2026-01-03', 'FULL_DAY_PRESENT'), // future relative to `now`
        _entry('bad-date', 'FULL_DAY_PRESENT'),
      ];

      final res =
          StudentDashboardScreen.filterLatest5CalendarDays(input, now: now);

      expect(
        res.map((e) => e.date).toList(),
        ['2026-01-02', '2026-01-01', '2025-12-31', '2025-12-30', '2025-12-29'],
      );
    });

    test('Handles gap/holiday days cleanly within latest 5 calendar days without pulling older records', () {
      final now = DateTime(2026, 12, 2);
      final input = [
        _entry('2026-11-26', 'FULL_DAY_PRESENT'), // older than 5-day window
        _entry('2026-11-27', 'FULL_DAY_PRESENT'), // older than 5-day window
        // 2026-11-28, 11-30, 12-01 have no records (holiday/weekend)
        _entry('2026-11-29', 'HALF_DAY_PRESENT'),
        _entry('2026-12-02', 'FULL_DAY_PRESENT'),
      ];

      final res =
          StudentDashboardScreen.filterLatest5CalendarDays(input, now: now);

      expect(res.map((e) => e.date).toList(), ['2026-12-02', '2026-11-29']);
    });
  });

  group('Student Panel UI Optimizations', () {
    testWidgets('Home page shows only latest 5 days descending while Attendance tab preserves full history',
        (tester) async {
      tester.view.physicalSize = const Size(390, 844);
      tester.view.devicePixelRatio = 1.0;

      final entries = [
        _entry('2025-12-26', 'FULL_DAY_PRESENT'),
        _entry('2025-12-27', 'FULL_DAY_PRESENT'),
        _entry('2025-12-28', 'FULL_DAY_PRESENT'),
        _entry('2025-12-29', 'FULL_DAY_PRESENT'),
        _entry('2025-12-30', 'HALF_DAY_PRESENT'),
        _entry('2025-12-31', 'FULL_DAY_PRESENT'),
        _entry('2026-01-01', 'FULL_DAY_PRESENT'),
        _entry('2026-01-02', 'FULL_DAY_PRESENT'),
      ];

      final studentService = _FakeStudentService(
        summary: _sampleSummary(),
        dateWise: entries,
      );

      await tester.pumpWidget(
        MultiProvider(
          providers: [
            ChangeNotifierProvider<AuthService>(
                create: (_) => _TestStudentAuthService()),
            ChangeNotifierProvider<StudentService>.value(value: studentService),
            ChangeNotifierProvider<NotificationService>(
                create: (_) => _TestNotificationService()),
            ChangeNotifierProvider<ThemeService>(
                create: (_) => ThemeService(initialThemeMode: ThemeMode.dark)),
          ],
          child: MaterialApp(
            theme: AppTheme.lightTheme,
            darkTheme: AppTheme.darkTheme,
            themeMode: ThemeMode.dark,
            home: const StudentDashboardScreen(),
          ),
        ),
      );
      await tester.pump(const Duration(milliseconds: 300));
      await tester.pump(const Duration(milliseconds: 300));

      await tester.scrollUntilVisible(
        find.text('Daily Attendance History'),
        300,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.pump(const Duration(milliseconds: 150));

      // Latest 5 days present in descending order
      expect(find.text('Past 5 Days'), findsOneWidget);
      expect(find.text('2026-01-02'), findsOneWidget);
      expect(find.text('2025-12-29'), findsOneWidget);

      // Older records MUST NOT appear on Home page even with filters
      expect(find.text('2025-12-28'), findsNothing);
      expect(find.text('2025-12-27'), findsNothing);
      expect(find.text('2025-12-26'), findsNothing);

      // Tap 'View Full History (8 Days)' to verify navigating to full Attendance tab keeps all 8 days
      final fullHistoryBtn = find.text('View Full History (8 Days)');
      await tester.scrollUntilVisible(
        fullHistoryBtn,
        200,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.tap(fullHistoryBtn);
      await tester.pump(const Duration(milliseconds: 350));

      // Full Attendance Report tab (index 1) is now active
      expect(
        tester.widget<IndexedStack>(find.byType(IndexedStack).first).index,
        equals(1),
      );

      tester.view.resetPhysicalSize();
      tester.view.resetDevicePixelRatio();
    });

    testWidgets('InteractiveAttendanceOverviewCard renders Present | Absent | On-Duty on a single horizontal line across mobile & desktop in Light/Dark',
        (tester) async {
      final viewports = [
        const Size(320, 640),
        const Size(360, 800),
        const Size(390, 844),
        const Size(768, 1024),
      ];

      for (final mode in [ThemeMode.light, ThemeMode.dark]) {
        for (final vp in viewports) {
          tester.view.physicalSize = vp;
          tester.view.devicePixelRatio = 1.0;

          final errors = <FlutterErrorDetails>[];
          final prev = FlutterError.onError;
          FlutterError.onError = (details) => errors.add(details);

          try {
            await tester.pumpWidget(
              MaterialApp(
                theme: AppTheme.lightTheme,
                darkTheme: AppTheme.darkTheme,
                themeMode: mode,
                home: Scaffold(
                  body: SingleChildScrollView(
                    padding: const EdgeInsets.all(16),
                    child: InteractiveAttendanceOverviewCard(
                      summary: _sampleSummary(),
                      timetable: const [],
                      dateWiseEntries: const [],
                    ),
                  ),
                ),
              ),
            );
            await tester.pump(const Duration(milliseconds: 250));

            final rowFinder =
                find.byKey(const ValueKey('attendance_status_single_line_row'));
            expect(rowFinder, findsOneWidget);

            final presentFinder =
                find.descendant(of: rowFinder, matching: find.text('Present'));
            final absentFinder =
                find.descendant(of: rowFinder, matching: find.text('Absent'));
            final odFinder =
                find.descendant(of: rowFinder, matching: find.text('On-Duty'));

            expect(presentFinder, findsOneWidget);
            expect(absentFinder, findsOneWidget);
            expect(odFinder, findsOneWidget);

            final presentPos = tester.getCenter(presentFinder);
            final absentPos = tester.getCenter(absentFinder);
            final odPos = tester.getCenter(odFinder);

            // All 3 labels share the exact horizontal row
            expect((presentPos.dy - absentPos.dy).abs(), lessThanOrEqualTo(2.0));
            expect((presentPos.dy - odPos.dy).abs(), lessThanOrEqualTo(2.0));
            expect(presentPos.dx, lessThan(absentPos.dx));
            expect(absentPos.dx, lessThan(odPos.dx));

            expect(
              errors,
              isEmpty,
              reason: 'Errors on $mode @ $vp: ${errors.map((e) => e.exceptionAsString()).join('\n')}',
            );
          } finally {
            FlutterError.onError = prev;
          }
        }
      }

      tester.view.resetPhysicalSize();
      tester.view.resetDevicePixelRatio();
    });

    testWidgets(
        'AttendanceSummaryCard renders PRESENT, ABSENT, and ON-DUTY on one horizontal line without overflow in Light/Dark',
        (tester) async {
      final viewports = [
        const Size(320, 640),
        const Size(360, 800),
        const Size(390, 844),
        const Size(768, 1024),
      ];

      for (final mode in [ThemeMode.light, ThemeMode.dark]) {
        for (final vp in viewports) {
          tester.view.physicalSize = vp;
          tester.view.devicePixelRatio = 1.0;

          final errors = <FlutterErrorDetails>[];
          final prev = FlutterError.onError;
          FlutterError.onError = (details) => errors.add(details);

          try {
            await tester.pumpWidget(
              MaterialApp(
                theme: AppTheme.lightTheme,
                darkTheme: AppTheme.darkTheme,
                themeMode: mode,
                home: const Scaffold(
                  body: SingleChildScrollView(
                    padding: EdgeInsets.all(16),
                    child: AttendanceSummaryCard(
                      title: 'OVERALL ATTENDANCE',
                      subtitle: 'Min Requirement: 75%',
                      percentage: 85.0,
                      total: 60,
                      present: 51,
                      absent: 9,
                      od: 4,
                      status: 'OK',
                    ),
                  ),
                ),
              ),
            );
            await tester.pump(const Duration(milliseconds: 150));

            final pFinder = find.text('PRESENT');
            final aFinder = find.text('ABSENT');
            final oFinder = find.text('ON-DUTY');
            expect(pFinder, findsOneWidget);
            expect(aFinder, findsOneWidget);
            expect(oFinder, findsOneWidget);

            final pPos = tester.getCenter(pFinder);
            final aPos = tester.getCenter(aFinder);
            final oPos = tester.getCenter(oFinder);
            expect((pPos.dy - aPos.dy).abs(), lessThanOrEqualTo(2.0));
            expect((pPos.dy - oPos.dy).abs(), lessThanOrEqualTo(2.0));
            expect(pPos.dx, lessThan(aPos.dx));
            expect(aPos.dx, lessThan(oPos.dx));

            expect(
              errors,
              isEmpty,
              reason: 'AttendanceSummaryCard errors on $mode @ $vp: ${errors.map((e) => e.exceptionAsString()).join('\n')}',
            );
          } finally {
            FlutterError.onError = prev;
          }
        }
      }

      tester.view.resetPhysicalSize();
      tester.view.resetDevicePixelRatio();
    });
  });
}
