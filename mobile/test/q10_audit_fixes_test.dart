import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:attendance_marker_mobile/core/network/api_client.dart';
import 'package:attendance_marker_mobile/core/storage/app_preferences.dart';
import 'package:attendance_marker_mobile/core/storage/secure_storage.dart';
import 'package:attendance_marker_mobile/core/theme/theme_service.dart';
import 'package:attendance_marker_mobile/models/student_model.dart';
import 'package:attendance_marker_mobile/models/user_model.dart';
import 'package:attendance_marker_mobile/services/auth_service.dart';
import 'package:attendance_marker_mobile/services/student_service.dart';
import 'package:attendance_marker_mobile/student/screens/student_attendance_report_screen.dart';

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    SecureStorageService.setInMemoryToken(null);
    AuthService.onSessionExpiredNavigate = null;
    ApiClient.globalOnUnauthorized = null;
    ApiClient.globalOnSessionInvalidated = null;
  });

  tearDown(() {
    SecureStorageService.setInMemoryToken(null);
    AuthService.simulateWebForTest = false;
    ApiClient.simulateWebCookieAuth = false;
    AuthService.onSessionExpiredNavigate = null;
    ApiClient.globalOnUnauthorized = null;
    ApiClient.globalOnSessionInvalidated = null;
  });

  group('Q10 Audit Fix Regression Tests', () {
    test('UX-001: First-time unauthenticated 401 does not set sessionExpired',
        () async {
      final client = ApiClient(
        httpClient: MockClient((_) async => http.Response(
              jsonEncode({'detail': 'Authentication credentials were not provided'}),
              401,
            )),
      );
      AuthService.simulateWebForTest = true;
      ApiClient.simulateWebCookieAuth = true;
      final auth = AuthService(apiClient: client);
      final user = await auth.restoreSession();

      expect(user, isNull);
      expect(auth.sessionExpired, isFalse);
      expect(auth.errorMessage, isNull);
    });

    test('UX-001: Genuine expired/revoked token still sets sessionExpired',
        () async {
      SecureStorageService.setInMemoryToken('expired_jwt_token');
      await AppPreferencesService().saveCachedUser(UserModel(
        id: 10,
        username: 'syn_stu01',
        email: 'syn_stu01@example.edu',
        role: 'student',
        isActive: true,
        fullName: 'Synth Student',
      ));

      final client = ApiClient(
        httpClient: MockClient((_) async => http.Response(
              jsonEncode({'detail': 'Invalid or expired session token'}),
              401,
            )),
      );
      final auth = AuthService(apiClient: client);
      final user = await auth.restoreSession();

      expect(user, isNull);
      expect(auth.sessionExpired, isTrue);
      expect(auth.errorMessage, contains('session has expired'));
    });

    test(
        'AUTH-401-STALE: Mid-session 401 invalidates active user and clears stale student summary',
        () async {
      SecureStorageService.setInMemoryToken('active_jwt_token');
      bool navigatedToLogin = false;
      AuthService.onSessionExpiredNavigate = () {
        navigatedToLogin = true;
      };

      final client = ApiClient(
        httpClient: MockClient((request) async {
          if (request.url.path.contains('/student/me')) {
            return http.Response(
              jsonEncode({'detail': 'Authentication credentials were not provided'}),
              401,
            );
          }
          return http.Response('{}', 200);
        }),
      );

      final auth = AuthService(apiClient: client);
      auth.setMockUser(UserModel(
        id: 10,
        username: 'syn_stu01',
        email: 'syn_stu01@example.edu',
        role: 'student',
        isActive: true,
        fullName: 'Synth Student',
      ));

      final studentService = StudentService(apiClient: client);
      studentService.setMockData(
        summary: StudentSummaryModel.fromJson({
          'student_id': 1,
          'full_name': 'Synth Student',
          'register_number': 'SYNCCSE201',
          'total': 78,
          'present': 78,
          'absent': 0,
          'od': 0,
          'percentage': 100.0,
          'attendance_status': 'OK',
        }),
      );
      expect(studentService.summary, isNotNull);

      await studentService.loadDashboardData();
      await Future<void>.delayed(Duration.zero);

      expect(studentService.lastStatusCode, equals(401));
      expect(studentService.summary, isNull);
      expect(auth.isAuthenticated, isFalse);
      expect(auth.sessionExpired, isTrue);
      expect(navigatedToLogin, isTrue);
    });

    testWidgets(
        'LOGIC-006: Student zero-session subject shows N/A and No Sessions instead of 0.0% Critical',
        (WidgetTester tester) async {
      final studentService = StudentService();
      studentService.setMockData(
        summary: StudentSummaryModel.fromJson({
          'student_id': 1,
          'full_name': 'Synth Student',
          'register_number': 'SYNCCSE201',
          'total': 78,
          'present': 78,
          'absent': 0,
          'od': 0,
          'percentage': 100.0,
          'attendance_status': 'OK',
        }),
        subjects: [
          SubjectAttendanceModel.fromJson({
            'subject_id': 99,
            'subject_code': 'SYN-CS301',
            'subject_name': 'Operating Systems',
            'total': 0,
            'present': 0,
            'absent': 0,
            'od': 0,
            'percentage': 0.0,
          }),
        ],
      );

      await tester.pumpWidget(
        MultiProvider(
          providers: [
            ChangeNotifierProvider<StudentService>.value(value: studentService),
            ChangeNotifierProvider<ThemeService>(create: (_) => ThemeService()),
          ],
          child: const MaterialApp(
            home: StudentAttendanceReportScreen(showAppBar: false),
          ),
        ),
      );
      await tester.pump();
      await tester.tap(find.text('Overall Attendance'));
      await tester.pumpAndSettle();

      expect(find.text('Operating Systems'), findsOneWidget);
      expect(find.text('No Sessions'), findsOneWidget);
      expect(find.text('N/A'), findsOneWidget);
      expect(find.text('Critical'), findsNothing);
    });
  });
}
