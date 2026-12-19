import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:attendance_marker_mobile/auth/screens/login_screen.dart';
import 'package:attendance_marker_mobile/student/screens/student_dashboard_screen.dart';
import 'package:attendance_marker_mobile/faculty/screens/faculty_dashboard_screen.dart';
import 'package:attendance_marker_mobile/admin/screens/admin_student_face_screen.dart';
import 'package:attendance_marker_mobile/services/auth_service.dart';
import 'package:attendance_marker_mobile/services/student_service.dart';
import 'package:attendance_marker_mobile/services/faculty_service.dart';
import 'package:attendance_marker_mobile/services/admin_service.dart';
import 'package:attendance_marker_mobile/services/biometric_enrollment_service.dart';
import 'package:attendance_marker_mobile/services/notification_service.dart';
import 'package:attendance_marker_mobile/core/theme/theme_service.dart';
import 'package:attendance_marker_mobile/models/user_model.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:attendance_marker_mobile/core/theme/app_theme.dart';

class MockAuthService extends ChangeNotifier implements AuthService {
  bool _isLoading = false;
  String? _errorMessage;
  bool _sessionExpired = false;
  UserModel? _currentUser;

  @override
  bool get isLoading => _isLoading;
  @override
  String? get errorMessage => _errorMessage;
  @override
  bool get sessionExpired => _sessionExpired;
  @override
  UserModel? get currentUser => _currentUser;
  @override
  bool get isAuthenticated => _currentUser != null;
  @override
  bool get isNetworkError =>
      _errorMessage != null && _errorMessage!.contains('reach');

  void setLoading(bool val) {
    _isLoading = val;
    notifyListeners();
  }

  void setError(String? val) {
    _errorMessage = val;
    notifyListeners();
  }

  void setSessionExpired(bool val) {
    _sessionExpired = val;
    notifyListeners();
  }

  @override
  void clearErrorMessage() {
    _errorMessage = null;
    notifyListeners();
  }

  @override
  void clearSessionExpired() {
    _sessionExpired = false;
    notifyListeners();
  }

  @override
  Future<UserModel?> login(String identifier, String password) async {
    if (identifier == 'FAIL') {
      _errorMessage = 'Incorrect login ID or password.';
      notifyListeners();
      throw Exception('Login failed');
    }
    if (identifier == 'LOCKED') {
      _errorMessage =
          'Your account is temporarily locked. Please try again later or contact Admin.';
      notifyListeners();
      throw Exception('Account locked');
    }
    if (identifier == 'DISABLED') {
      _errorMessage = 'Your account is disabled. Please contact Admin.';
      notifyListeners();
      throw Exception('Account disabled');
    }
    if (identifier == 'NETWORK') {
      _errorMessage =
          "We're temporarily unable to connect. Please try again shortly.";
      notifyListeners();
      throw Exception('Network error');
    }
    if (identifier.toLowerCase().startsWith('fac') ||
        identifier.toLowerCase().contains('faculty')) {
      _currentUser = UserModel(
        id: 2,
        username: identifier,
        email: 'faculty@college.edu',
        role: 'FACULTY',
        isActive: true,
        fullName: 'Test Faculty',
      );
    } else if (identifier.toLowerCase().contains('admin')) {
      _currentUser = UserModel(
        id: 3,
        username: identifier,
        email: 'admin@college.edu',
        role: 'ADMIN',
        isActive: true,
        fullName: 'Test Admin',
      );
    } else {
      _currentUser = UserModel(
        id: 1,
        username: identifier,
        email: 'student@college.edu',
        role: 'STUDENT',
        isActive: true,
        fullName: 'Test Student',
      );
    }
    notifyListeners();
    return _currentUser;
  }

  @override
  Future<UserModel?> loginStudent(String identifier, String password) async =>
      login(identifier, password);

  @override
  Future<UserModel?> loginFaculty(
          String usernameOrEmail, String password) async =>
      login(usernameOrEmail, password);

  @override
  Future<UserModel?> restoreSession() async => _currentUser;

  @override
  Future<bool> changePassword(
          {required String currentPassword,
          required String newPassword}) async =>
      true;

  @override
  Future<void> logout() async {
    _currentUser = null;
    _sessionExpired = false;
    notifyListeners();
  }

  @override
  Future<Map<String, dynamic>> validateIdentifier(String identifier,
          {String role = 'FACULTY'}) async =>
      {
        'valid': true,
        'role': role,
        'message': 'Account recognized',
        'is_network_error': false,
      };

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
  });

  Widget createTestWidget(MockAuthService mockAuth) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider<ThemeService>(
          create: (_) => ThemeService(initialThemeMode: ThemeMode.light),
        ),
        ChangeNotifierProvider<AuthService>.value(
          value: mockAuth,
        ),
        ChangeNotifierProvider<StudentService>(
          create: (_) => StudentService(),
        ),
        ChangeNotifierProvider<FacultyService>(
          create: (_) => FacultyService(),
        ),
        ChangeNotifierProvider<BiometricEnrollmentService>(
          create: (_) => BiometricEnrollmentService(),
        ),
        ChangeNotifierProvider<AdminService>(
          create: (_) => AdminService(),
        ),
        ChangeNotifierProvider<NotificationService>.value(
          value: NotificationService(),
        ),
      ],
      child: const MaterialApp(
        home: LoginScreen(),
      ),
    );
  }

  group('Login UX Tests', () {
    testWidgets(
        'Renders single unified form without Student/Faculty selection tabs',
        (tester) async {
      final mockAuth = MockAuthService();
      await tester.pumpWidget(createTestWidget(mockAuth));

      // Student and Faculty tabs must NOT be present
      expect(find.text('STUDENT'), findsNothing);
      expect(find.text('FACULTY'), findsNothing);

      // Single neutral shared fields must be present
      expect(
          find.text('Register Number / Student ID / Username'), findsOneWidget);
      expect(find.text('Sign In'), findsOneWidget);
      expect(find.text('Keep me signed in'), findsOneWidget);
    });

    testWidgets('Single form shows validation error on empty submit',
        (tester) async {
      final mockAuth = MockAuthService();
      await tester.pumpWidget(createTestWidget(mockAuth));

      // Tap Sign In with empty fields
      await tester.tap(find.widgetWithText(ElevatedButton, 'Sign In'));
      await tester.pump();

      expect(
          find.text('Enter your register number or username'), findsOneWidget);
      expect(find.text('Please enter your password'), findsOneWidget);
    });

    testWidgets('Password visibility toggle toggles obscureText',
        (tester) async {
      final mockAuth = MockAuthService();
      await tester.pumpWidget(createTestWidget(mockAuth));

      // Initially password field is obscured
      final passField = find.byType(EditableText).last;
      EditableText editable = tester.widget(passField);
      expect(editable.obscureText, true);

      expect(find.byTooltip('Show password'), findsOneWidget);
      expect(tester.getSize(find.byKey(const Key('login_submit_button'))).height,
          greaterThanOrEqualTo(kMinInteractiveDimension));
      expect(tester.getSize(find.byKey(const Key('keep_me_signed_in_checkbox'))).height,
          greaterThanOrEqualTo(kMinInteractiveDimension));

      // Tap visibility toggle icon
      await tester.tap(find.byIcon(Icons.visibility));
      await tester.pump();

      editable = tester.widget(passField);
      expect(editable.obscureText, false);

      expect(find.byTooltip('Hide password'), findsOneWidget);
      // Tap again to hide
      await tester.tap(find.byIcon(Icons.visibility_off));
      await tester.pump();

      editable = tester.widget(passField);
      expect(editable.obscureText, true);
    });

    testWidgets('Keep me signed in checkbox toggles value', (tester) async {
      final mockAuth = MockAuthService();
      await tester.pumpWidget(createTestWidget(mockAuth));

      final checkboxFinder =
          find.byKey(const Key('keep_me_signed_in_checkbox'));
      expect(checkboxFinder, findsOneWidget);

      Checkbox cb = tester.widget(checkboxFinder);
      expect(cb.value, true);

      // Tap to toggle off
      await tester.tap(checkboxFinder);
      await tester.pumpAndSettle();

      cb = tester.widget(checkboxFinder);
      expect(cb.value, false);

      // Tap to toggle on
      await tester.tap(checkboxFinder);
      await tester.pumpAndSettle();

      cb = tester.widget(checkboxFinder);
      expect(cb.value, true);
    });

    testWidgets('Displays session expired banner when sessionExpired is true',
        (tester) async {
      final mockAuth = MockAuthService();
      mockAuth.setSessionExpired(true);

      await tester.pumpWidget(createTestWidget(mockAuth));
      await tester.pump();

      expect(find.text('Your session has expired. Please sign in again.'),
          findsOneWidget);
    });

    testWidgets(
        'Displays distinct error banners for 401, locked, disabled, and network failure',
        (tester) async {
      final mockAuth = MockAuthService();
      await tester.pumpWidget(createTestWidget(mockAuth));

      // 1. Wrong credentials
      await tester.enterText(find.byType(TextFormField).first, 'FAIL');
      await tester.enterText(find.byType(TextFormField).last, 'wrongpass');
      await tester.tap(find.widgetWithText(ElevatedButton, 'Sign In'));
      await tester.pump();
      expect(find.text('Incorrect login ID or password.'), findsOneWidget);

      // 2. Locked account
      await tester.enterText(find.byType(TextFormField).first, 'LOCKED');
      await tester.enterText(find.byType(TextFormField).last, 'wrongpass');
      await tester.tap(find.widgetWithText(ElevatedButton, 'Sign In'));
      await tester.pump();
      expect(
          find.text(
              'Your account is temporarily locked. Please try again later or contact Admin.'),
          findsOneWidget);

      // 3. Disabled account
      await tester.enterText(find.byType(TextFormField).first, 'DISABLED');
      await tester.enterText(find.byType(TextFormField).last, 'wrongpass');
      await tester.tap(find.widgetWithText(ElevatedButton, 'Sign In'));
      await tester.pump();
      expect(find.text('Your account is disabled. Please contact Admin.'),
          findsOneWidget);

      // 4. Network error - shows clean inline unavailable message without leaving login page
      await tester.enterText(find.byType(TextFormField).first, 'NETWORK');
      await tester.enterText(find.byType(TextFormField).last, 'wrongpass');
      await tester.tap(find.widgetWithText(ElevatedButton, 'Sign In'));
      await tester.pump();
      expect(
          find.text(
              "We're temporarily unable to connect. Please try again shortly."),
          findsOneWidget);
      expect(find.text('Server Settings'), findsNothing);
      expect(find.text('Connection Details'), findsNothing);
      expect(find.text('Show technical details'), findsNothing);
    });

    testWidgets('Disables login button during loading state', (tester) async {
      final mockAuth = MockAuthService();
      mockAuth.setLoading(true);

      await tester.pumpWidget(createTestWidget(mockAuth));
      await tester.pump();

      expect(find.byType(CircularProgressIndicator), findsOneWidget);
      final btn = find.byKey(const Key('login_submit_button'));
      final ElevatedButton btnWidget = tester.widget(btn);
      expect(btnWidget.onPressed, isNull);
    });

    testWidgets(
        'Server Connected status pill is removed for a clean automated login interface',
        (tester) async {
      final mockAuth = MockAuthService();
      await tester.pumpWidget(createTestWidget(mockAuth));

      expect(find.text('Server Connected'), findsNothing);
      expect(find.byIcon(Icons.wifi_rounded), findsNothing);
    });

    testWidgets(
        'Automatic role detection navigates to StudentDashboardScreen for student',
        (tester) async {
      final mockAuth = MockAuthService();
      await tester.pumpWidget(createTestWidget(mockAuth));

      await tester.enterText(find.byType(TextFormField).first, '23CY001');
      await tester.enterText(find.byType(TextFormField).last, 'pass123');
      await tester.tap(find.widgetWithText(ElevatedButton, 'Sign In'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 350));

      expect(find.byType(StudentDashboardScreen), findsOneWidget);
    });

    testWidgets(
        'Automatic role detection navigates to FacultyDashboardScreen for faculty',
        (tester) async {
      final mockAuth = MockAuthService();
      await tester.pumpWidget(createTestWidget(mockAuth));

      await tester.enterText(find.byType(TextFormField).first, 'FAC01');
      await tester.enterText(find.byType(TextFormField).last, 'pass123');
      await tester.tap(find.widgetWithText(ElevatedButton, 'Sign In'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 350));

      expect(find.byType(FacultyDashboardScreen), findsOneWidget);
    });

    testWidgets(
        'Automatic role detection navigates to AdminStudentFaceScreen for admin',
        (tester) async {
      final mockAuth = MockAuthService();
      await tester.pumpWidget(createTestWidget(mockAuth));

      await tester.enterText(find.byType(TextFormField).first, 'admin');
      await tester.enterText(find.byType(TextFormField).last, 'pass123');
      await tester.tap(find.widgetWithText(ElevatedButton, 'Sign In'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 350));

      expect(find.byType(AdminStudentFaceScreen), findsOneWidget);
    });

    testWidgets(
        'Login shows official Go-On branding at target phone sizes without overflow',
        (tester) async {
      final semantics = tester.ensureSemantics();
      try {
        addTearDown(tester.view.reset);
        addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);

        for (final scale in [1.0, 2.0]) {
          tester.platformDispatcher.textScaleFactorTestValue = scale;
          for (final size in const [
            Size(320, 640),
            Size(360, 800),
            Size(390, 844),
            Size(430, 932)
          ]) {
            tester.view.physicalSize = size;
            tester.view.devicePixelRatio = 1.0;
            await tester.pumpWidget(createTestWidget(MockAuthService()));
            await tester.pumpAndSettle();

            expect(find.text('Go-On'), findsOneWidget,
                reason: '$size @ $scale');
            expect(find.bySemanticsLabel('Go-On logo'), findsOneWidget,
                reason: '$size @ $scale');
            expect(find.text('AI Face Attendance'), findsNothing);
            final exc = tester.takeException();
            expect(exc, isNull, reason: 'overflow at $size @ $scale');
          }
        }
      } finally {
        semantics.dispose();
      }
    });

    testWidgets('Renders welcome heading and supporting text', (tester) async {
      final mockAuth = MockAuthService();
      await tester.pumpWidget(createTestWidget(mockAuth));
      await tester.pumpAndSettle();

      expect(find.text('Welcome to Go-On'), findsOneWidget);
      expect(
        find.text('Your campus, attendance and timetable — all in one place.'),
        findsOneWidget,
      );
      expect(find.text('Accounts are provisioned by college administration.'),
          findsOneWidget);
      expect(
          find.text('Need assistance? Contact College Admin'), findsOneWidget);
    });

    testWidgets(
        'Tapping Need assistance? Contact College Admin opens support dialog and dismisses',
        (tester) async {
      final mockAuth = MockAuthService();
      await tester.pumpWidget(createTestWidget(mockAuth));
      await tester.pumpAndSettle();

      await tester.tap(find.text('Need assistance? Contact College Admin'));
      await tester.pumpAndSettle();

      expect(find.text('College Account Support'), findsOneWidget);
      expect(find.text('Student Accounts'), findsOneWidget);
      expect(find.text('Faculty & Staff Accounts'), findsOneWidget);
      expect(find.text('Understood'), findsOneWidget);

      await tester.tap(find.text('Understood'));
      await tester.pumpAndSettle();

      expect(find.text('College Account Support'), findsNothing);
    });

    testWidgets(
        'Renders desktop two-column layout on wide screen (1024x768) without overflow',
        (tester) async {
      addTearDown(tester.view.reset);
      tester.view.physicalSize = const Size(1024, 768);
      tester.view.devicePixelRatio = 1.0;

      final mockAuth = MockAuthService();
      await tester.pumpWidget(createTestWidget(mockAuth));
      await tester.pumpAndSettle();

      expect(find.text('Welcome to Go-On'), findsOneWidget);
      expect(find.text('STUDENT'), findsNothing);
      expect(find.text('FACULTY'), findsNothing);
      expect(find.text('Sign In'), findsOneWidget);
      expect(
          find.text('Register Number / Student ID / Username'), findsOneWidget);
      expect(tester.takeException(), isNull);
    });

    testWidgets('Renders properly in dark theme without exceptions',
        (tester) async {
      final mockAuth = MockAuthService();
      await tester.pumpWidget(
        MultiProvider(
          providers: [
            ChangeNotifierProvider<ThemeService>(
              create: (_) => ThemeService(initialThemeMode: ThemeMode.dark),
            ),
            ChangeNotifierProvider<AuthService>.value(
              value: mockAuth,
            ),
            ChangeNotifierProvider<StudentService>(
              create: (_) => StudentService(),
            ),
            ChangeNotifierProvider<FacultyService>(
              create: (_) => FacultyService(),
            ),
            ChangeNotifierProvider<BiometricEnrollmentService>(
              create: (_) => BiometricEnrollmentService(),
            ),
            ChangeNotifierProvider<AdminService>(
              create: (_) => AdminService(),
            ),
            ChangeNotifierProvider<NotificationService>.value(
              value: NotificationService(),
            ),
          ],
          child: MaterialApp(
            theme: ThemeData.dark().copyWith(
              extensions: [AppColors.dark, AppTypography.standard],
            ),
            home: const LoginScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Welcome to Go-On'), findsOneWidget);
      expect(find.text('Sign In'), findsOneWidget);
      expect(tester.takeException(), isNull);
    });
  });
}
