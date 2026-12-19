import 'dart:async';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';

import 'package:attendance_marker_mobile/core/config/api_config.dart';
import 'package:attendance_marker_mobile/core/network/api_client.dart';
import 'package:attendance_marker_mobile/core/network/server_connectivity.dart';
import 'package:attendance_marker_mobile/core/storage/app_preferences.dart';
import 'package:attendance_marker_mobile/core/theme/app_theme.dart';
import 'package:attendance_marker_mobile/models/student_model.dart';
import 'package:attendance_marker_mobile/models/user_model.dart';
import 'package:attendance_marker_mobile/services/auth_service.dart';
import 'package:attendance_marker_mobile/services/student_service.dart';
import 'package:attendance_marker_mobile/student/screens/student_profile_screen.dart';
import 'package:attendance_marker_mobile/widgets/common/server_unreachable_view.dart';

class _FakeAuthService extends ChangeNotifier implements AuthService {
  UserModel? _user;

  @override
  UserModel? get currentUser => _user;
  @override
  bool get isAuthenticated => _user != null;
  @override
  bool get isLoading => false;
  @override
  String? get errorMessage => null;
  @override
  bool get isNetworkError => false;
  @override
  bool get sessionExpired => false;

  void setUser(UserModel? u) {
    _user = u;
    notifyListeners();
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeStudentService extends ChangeNotifier implements StudentService {
  StudentSummaryModel? _summary;
  bool _isLoading = false;
  bool _isNetworkError = false;
  String? _errorMessage;

  @override
  StudentSummaryModel? get summary => _summary;
  @override
  bool get isLoading => _isLoading;
  @override
  bool get isNetworkError => _isNetworkError;
  @override
  String? get errorMessage => _errorMessage;
  @override
  List<SubjectAttendanceModel> get subjects => [];
  @override
  List<TimetableItemModel> get timetable => [];
  @override
  List<DateWiseEntryModel> get dateWise => [];

  void setNetworkDown() {
    _summary = null;
    _isNetworkError = true;
    _errorMessage =
        "We're temporarily unable to connect. Please try again shortly.";
    notifyListeners();
  }

  void setMissingRecord() {
    _summary = null;
    _isNetworkError = false;
    _errorMessage = 'Student profile details unavailable';
    notifyListeners();
  }

  void setHealthy(StudentSummaryModel s) {
    _summary = s;
    _isNetworkError = false;
    _errorMessage = null;
    notifyListeners();
  }

  @override
  Future<void> fetchStudentSummary() async {
    notifyListeners();
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  Widget buildTestApp({
    required Widget child,
    ThemeMode themeMode = ThemeMode.light,
  }) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      theme: AppTheme.lightTheme,
      darkTheme: AppTheme.darkTheme,
      themeMode: themeMode,
      home: child,
    );
  }

  group('ServerConnectionFailureView UI Tests', () {
    testWidgets(
        'Renders minimal "Unable to Connect" state with Retry and zero developer UI',
        (tester) async {
      bool retryTapped = false;

      await tester.pumpWidget(buildTestApp(
        child: ServerConnectionFailureView(
          onRetry: () async {
            retryTapped = true;
          },
        ),
      ));
      await tester.pumpAndSettle();

      // 1. Minimal Heading & Friendly Message
      expect(find.text('Unable to Connect'), findsOneWidget);
      expect(
        find.text(
          "We're temporarily unable to connect. Please try again shortly.",
        ),
        findsOneWidget,
      );

      // 2. Developer & Connection Details UI permanently absent
      expect(find.text('Server Settings'), findsNothing);
      expect(find.text('Connection Details'), findsNothing);
      expect(find.text('Show technical details'), findsNothing);
      expect(find.byIcon(Icons.settings_ethernet_rounded), findsNothing);

      // 3. Clean Retry action
      final retryBtn = find.text('Retry');
      expect(retryBtn, findsOneWidget);
      await tester.tap(retryBtn);
      await tester.pump();
      expect(retryTapped, isTrue);
    });

    testWidgets(
        'Renders Back to Login action when unauthenticated callback provided and sanitizes raw error text',
        (tester) async {
      bool retryTapped = false;
      bool backToLoginTapped = false;

      await tester.pumpWidget(buildTestApp(
        child: ServerConnectionFailureView(
          message:
              'ClientException: Failed to fetch, uri=https://127.0.0.1:8000/health',
          onRetry: () async {
            retryTapped = true;
          },
          onSignInAgain: () {
            backToLoginTapped = true;
          },
        ),
      ));
      await tester.pumpAndSettle();

      expect(find.text('Unable to Connect'), findsOneWidget);
      expect(
        find.text(
            "We're temporarily unable to connect. Please try again shortly."),
        findsOneWidget,
      );
      expect(find.textContaining('ClientException'), findsNothing);
      expect(find.textContaining('127.0.0.1'), findsNothing);

      await tester.tap(find.text('Retry'));
      await tester.pump();
      expect(retryTapped, isTrue);

      await tester.tap(find.text('Back to Login'));
      await tester.pump();
      expect(backToLoginTapped, isTrue);
    });

    testWidgets('Shows loading indicator and disables taps during processing',
        (tester) async {
      int tapCount = 0;

      await tester.pumpWidget(buildTestApp(
        child: ServerConnectionFailureView(
          isRetrying: true,
          onRetry: () async {
            tapCount++;
          },
        ),
      ));
      await tester.pump();

      expect(find.byType(CircularProgressIndicator), findsOneWidget);

      // Attempt tap while loading
      await tester.tap(find.byType(ElevatedButton));
      await tester.pump();
      expect(tapCount, 0);
    });

    testWidgets('Dark theme renders comfortably without overflow',
        (tester) async {
      await tester.pumpWidget(buildTestApp(
        themeMode: ThemeMode.dark,
        child: ServerConnectionFailureView(
          onRetry: () async {},
        ),
      ));
      await tester.pumpAndSettle();

      expect(find.text('Unable to Connect'), findsOneWidget);
      final ex = tester.takeException();
        if (ex != null) {
          debugPrint('EX_DEBUG: ' + ex.toString());
        }
        expect(ex, isNull);
    });

    testWidgets('Responsive Layout: No overflow across multiple viewports',
        (tester) async {
      final viewports = [
        const Size(320, 480), // Small compact screen
        const Size(360, 640), // Standard small phone
        const Size(390, 844), // Samsung Galaxy S24
        const Size(412, 915), // Large Android
        const Size(768, 1024), // Tablet
      ];

      for (final size in viewports) {
        tester.view.physicalSize = size;
        tester.view.devicePixelRatio = 1.0;

        await tester.pumpWidget(buildTestApp(
          child: ServerConnectionFailureView(
            onRetry: () async {},
          ),
        ));
        await tester.pumpAndSettle();

        expect(find.text('Unable to Connect'), findsOneWidget);
        expect(tester.takeException(), isNull);
      }

      // Reset test viewport
      tester.view.resetPhysicalSize();
      tester.view.resetDevicePixelRatio();
    });
  });

  group('StudentProfileScreen Server-Down Integration Tests', () {
    testWidgets(
        'When server is down, Profile renders ServerConnectionFailureView and NOT misleading "Student profile details unavailable"',
        (tester) async {
      final fakeStudent = _FakeStudentService()..setNetworkDown();
      final fakeAuth = _FakeAuthService();

      await tester.pumpWidget(
        MultiProvider(
          providers: [
            ChangeNotifierProvider<StudentService>.value(value: fakeStudent),
            ChangeNotifierProvider<AuthService>.value(value: fakeAuth),
          ],
          child: MaterialApp(
            theme: AppTheme.lightTheme,
            home: const Scaffold(body: StudentProfileScreen()),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // MUST render clean minimal temporary error state without Server Settings
      expect(find.byType(ServerConnectionFailureView), findsOneWidget);
      expect(find.text('Unable to Connect'), findsOneWidget);
      expect(find.text('Retry'), findsOneWidget);
      expect(find.text('Server Settings'), findsNothing);
      expect(find.text('Connection Details'), findsNothing);

      // MUST NOT render the misleading empty-state message
      expect(find.text('Student profile details unavailable'), findsNothing);
    });

    testWidgets(
        'When server is reachable but student data is legitimately missing (404), renders profile missing state',
        (tester) async {
      final fakeStudent = _FakeStudentService()..setMissingRecord();
      final fakeAuth = _FakeAuthService();

      await tester.pumpWidget(
        MultiProvider(
          providers: [
            ChangeNotifierProvider<StudentService>.value(value: fakeStudent),
            ChangeNotifierProvider<AuthService>.value(value: fakeAuth),
          ],
          child: MaterialApp(
            theme: AppTheme.lightTheme,
            home: const Scaffold(body: StudentProfileScreen()),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Does NOT show server-down view
      expect(find.byType(ServerConnectionFailureView), findsNothing);

      // Shows genuine missing profile state
      expect(find.text('Student profile details unavailable'), findsOneWidget);
      expect(find.byIcon(Icons.person_off_outlined), findsOneWidget);
    });

    testWidgets(
        'When server is online with real data, renders student profile card',
        (tester) async {
      final sampleSummary = StudentSummaryModel(
        studentId: 13,
        fullName: 'Abishek A',
        registerNumber: '710021104001',
        department: 'Computer Science and Engineering',
        className: 'CSE-A',
        semester: '6',
        isActive: true,
        total: 100,
        present: 92,
        absent: 8,
        od: 0,
        halfDayPresent: 0,
        halfDayAbsent: 0,
        percentage: 92.0,
        calculationMode: 'strict',
        attendanceStatus: 'Good',
        minimumRequired: 75.0,
        belowMinimum: false,
        alertMessage: '',
      );

      final fakeStudent = _FakeStudentService()..setHealthy(sampleSummary);
      final fakeAuth = _FakeAuthService();

      await tester.pumpWidget(
        MultiProvider(
          providers: [
            ChangeNotifierProvider<StudentService>.value(value: fakeStudent),
            ChangeNotifierProvider<AuthService>.value(value: fakeAuth),
          ],
          child: MaterialApp(
            theme: AppTheme.lightTheme,
            home: const Scaffold(body: StudentProfileScreen()),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.byType(ServerConnectionFailureView), findsNothing);
      expect(find.text('Student profile details unavailable'), findsNothing);
      expect(find.text('Abishek A'), findsAtLeastNWidgets(1));
      expect(find.text('710021104001'), findsOneWidget);
    });
  });

  group('ServerConnectivityService Diagnostic Tests', () {
    test('200 OK identifies as connected and reachable', () async {
      final mockClient = MockClient((request) async {
        return http.Response('{"status": "ok"}', 200);
      });
      final service = ServerConnectivityService(client: mockClient);
      final result =
          await service.checkConnectivity(customBaseUrl: 'http://backend.test');

      expect(result.status, ServerConnectionStatus.connected);
      expect(result.isReachable, isTrue);
      expect(result.httpStatusCode, 200);
    });

    test('500 Internal Error identifies as serverError but reachable',
        () async {
      final mockClient = MockClient((request) async {
        return http.Response('{"detail": "Crash"}', 500);
      });
      final service = ServerConnectivityService(client: mockClient);
      final result =
          await service.checkConnectivity(customBaseUrl: 'http://backend.test');

      expect(result.status, ServerConnectionStatus.serverError);
      expect(result.isReachable, isTrue);
      expect(result.httpStatusCode, 500);
    });

    test('401 Unauthorized identifies as authRequired and requiresReauth',
        () async {
      final mockClient = MockClient((request) async {
        return http.Response('{"detail": "Not authenticated"}', 401);
      });
      final service = ServerConnectivityService(client: mockClient);
      final result =
          await service.checkConnectivity(customBaseUrl: 'http://backend.test');

      expect(result.status, ServerConnectionStatus.authRequired);
      expect(result.requiresReauth, isTrue);
      expect(result.httpStatusCode, 401);
    });

    test('403 Forbidden identifies as forbidden and requiresReauth', () async {
      final mockClient = MockClient((request) async {
        return http.Response('{"detail": "Account locked"}', 403);
      });
      final service = ServerConnectivityService(client: mockClient);
      final result =
          await service.checkConnectivity(customBaseUrl: 'http://backend.test');

      expect(result.status, ServerConnectionStatus.forbidden);
      expect(result.requiresReauth, isTrue);
      expect(result.httpStatusCode, 403);
    });

    test('404 Route Not Found identifies routeNotFound', () async {
      final mockClient = MockClient((request) async {
        return http.Response('{"detail": "Not found"}', 404);
      });
      final service = ServerConnectivityService(client: mockClient);
      final result =
          await service.checkConnectivity(customBaseUrl: 'http://backend.test');

      expect(result.status, ServerConnectionStatus.routeNotFound);
      expect(result.isReachable, isTrue);
      expect(result.httpStatusCode, 404);
    });

    test('TimeoutException identifies timedOut and unreachable', () async {
      final mockClient = MockClient((request) async {
        throw TimeoutException('Request timed out');
      });
      final service = ServerConnectivityService(client: mockClient);
      final result =
          await service.checkConnectivity(customBaseUrl: 'http://backend.test');

      expect(result.status, ServerConnectionStatus.timedOut);
      expect(result.isReachable, isFalse);
    });

    test('HandshakeException identifies tlsFailure and unreachable', () async {
      final mockClient = MockClient((request) async {
        throw const HandshakeException('Certificate untrusted');
      });
      final service = ServerConnectivityService(client: mockClient);
      final result = await service.checkConnectivity(
          customBaseUrl: 'https://backend.test');

      expect(result.status, ServerConnectionStatus.tlsFailure);
      expect(result.isReachable, isFalse);
    });

    test(
        'SocketException Connection Refused identifies connectionRefused and unreachable',
        () async {
      final mockClient = MockClient((request) async {
        throw const SocketException('OS Error: Connection refused',
            osError: OSError('Connection refused', 111));
      });
      final service = ServerConnectivityService(client: mockClient);
      final result =
          await service.checkConnectivity(customBaseUrl: 'http://backend.test');

      expect(result.status, ServerConnectionStatus.connectionRefused);
      expect(result.isReachable, isFalse);
    });
  });

  group('Production Backend Endpoint Security Tests', () {
    test('ApiConfig resolves strictly to production Catalyst HTTPS URL without localhost/LAN', () {
      const compiledOverride = String.fromEnvironment('API_BASE_URL');
      const url = ApiConfig.productionUrl;
      expect(url, 'https://goonapi.catalystappsail.in');
      expect(url.startsWith('https://'), isTrue);
      expect(url.contains('127.0.0.1'), isFalse);
      expect(url.contains('localhost'), isFalse);
      expect(url.contains('192.168.'), isFalse);
      expect(url.contains('10.0.2.2'), isFalse);
      expect(url.contains('trycloudflare'), isFalse);
      if (compiledOverride.isNotEmpty) {
        expect(ApiConfig.baseUrl, compiledOverride);
      } else if (ApiConfig.environment == 'production') {
        expect(ApiConfig.baseUrl, url);
      }
    });

    test('AppPreferencesService purges legacy custom backend URL overrides safely', () async {
      final prefs = AppPreferencesService();
      await prefs.purgeLegacyBackendOverrides();
      const compiledOverride = String.fromEnvironment('API_BASE_URL');
      final expected = compiledOverride.isNotEmpty
          ? compiledOverride
          : (ApiConfig.environment == 'development'
              ? ApiConfig.developmentUrl
              : ApiConfig.productionUrl);
      expect(ApiConfig.baseUrl, expected);
    });
  });
}
