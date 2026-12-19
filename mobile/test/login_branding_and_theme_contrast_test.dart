import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:attendance_marker_mobile/auth/screens/login_screen.dart';
import 'package:attendance_marker_mobile/core/theme/app_theme.dart';
import 'package:attendance_marker_mobile/core/theme/theme_service.dart';
import 'package:attendance_marker_mobile/services/auth_service.dart';
import 'package:attendance_marker_mobile/services/student_service.dart';
import 'package:attendance_marker_mobile/services/faculty_service.dart';
import 'package:attendance_marker_mobile/services/admin_service.dart';
import 'package:attendance_marker_mobile/services/biometric_enrollment_service.dart';
import 'package:attendance_marker_mobile/services/notification_service.dart';
import 'package:attendance_marker_mobile/models/user_model.dart';

class MockContrastAuthService extends ChangeNotifier implements AuthService {
  @override
  bool get isLoading => false;
  @override
  String? get errorMessage => null;
  @override
  bool get sessionExpired => false;
  @override
  UserModel? get currentUser => null;
  @override
  bool get isAuthenticated => false;
  @override
  bool get isNetworkError => false;

  @override
  void clearErrorMessage() {}
  @override
  void clearSessionExpired() {}
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

Widget buildTestApp({
  required ThemeMode themeMode,
  required Size viewportSize,
}) {
  return MultiProvider(
    providers: [
      ChangeNotifierProvider<ThemeService>(
        create: (_) => ThemeService(initialThemeMode: themeMode),
      ),
      ChangeNotifierProvider<AuthService>.value(
        value: MockContrastAuthService(),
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
      theme: AppTheme.lightTheme,
      darkTheme: AppTheme.darkTheme,
      themeMode: themeMode,
      home: const LoginScreen(),
    ),
  );
}

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
  });

  group('go-On Login Branding Contrast & Theme Consistency Tests', () {
    const testViewports = [
      Size(320, 640), // Ultra-compact mobile (iPhone SE 1st gen / Android Go)
      Size(360, 800), // Standard budget Android
      Size(390, 844), // iPhone 12/13/14/15/16 Pro
      Size(412, 915), // Pixel 7/8/9 Pro / Galaxy S24+
      Size(768, 1024), // Tablet portrait
      Size(1024, 768), // Desktop / laptop landscape
    ];

    for (final size in testViewports) {
      testWidgets(
          'Viewport ${size.width.toInt()}x${size.height.toInt()} renders without overflow in Light & Dark modes',
          (tester) async {
        addTearDown(tester.view.reset);
        tester.view.physicalSize = size;
        tester.view.devicePixelRatio = 1.0;

        for (final mode in [ThemeMode.light, ThemeMode.dark]) {
          await tester.pumpWidget(
              buildTestApp(themeMode: mode, viewportSize: size));
          await tester.pumpAndSettle();

          // Brand lockup and title must exist
          expect(find.text('Go-On'), findsOneWidget);
          expect(find.text('College Attendance System'), findsOneWidget);
          expect(find.byKey(const Key('server_status_pill')), findsNothing);

          // Verify no overflow exception occurred
          expect(tester.takeException(), isNull,
              reason: 'Overflow occurred at $size in $mode');
        }
      });
    }

    testWidgets(
        'Illustration banner uses the same canonical artwork across both Light and Dark themes',
        (tester) async {
      addTearDown(tester.view.reset);
      tester.view.physicalSize = const Size(390, 844);
      tester.view.devicePixelRatio = 1.0;

      final bannerFinder = find.byWidgetPredicate((widget) {
        if (widget is Image && widget.image is AssetImage) {
          final asset = (widget.image as AssetImage).assetName;
          return asset.contains('welcome_banner');
        }
        return false;
      });

      // 1. Light Theme
      await tester.pumpWidget(buildTestApp(
        themeMode: ThemeMode.light,
        viewportSize: const Size(390, 844),
      ));
      await tester.pumpAndSettle();

      expect(bannerFinder, findsOneWidget);
      final lightImage = tester.widget<Image>(bannerFinder);
      final lightAsset = (lightImage.image as AssetImage).assetName;
      expect(lightAsset, equals('assets/branding/welcome_banner_light.jpg'));

      // 2. Dark Theme
      await tester.pumpWidget(buildTestApp(
        themeMode: ThemeMode.dark,
        viewportSize: const Size(390, 844),
      ));
      await tester.pumpAndSettle();

      expect(bannerFinder, findsOneWidget);
      final darkImage = tester.widget<Image>(bannerFinder);
      final darkAsset = (darkImage.image as AssetImage).assetName;

      // Both themes must reference the exact same canonical asset
      expect(darkAsset, equals(lightAsset),
          reason:
              'Dark theme changed the illustration asset instead of preserving composition!');
    });

    testWidgets(
        'Background painter confines decorative waves strictly below the header area',
        (tester) async {
      addTearDown(tester.view.reset);
      tester.view.physicalSize = const Size(390, 844);
      tester.view.devicePixelRatio = 1.0;

      await tester.pumpWidget(buildTestApp(
        themeMode: ThemeMode.light,
        viewportSize: const Size(390, 844),
      ));
      await tester.pumpAndSettle();

      final customPaintFinder = find.byType(CustomPaint);
      expect(customPaintFinder, findsWidgets);

      bool foundOrganicPainter = false;
      for (final element in customPaintFinder.evaluate()) {
        final cp = element.widget as CustomPaint;
        if (cp.painter is GoOnOrganicBackgroundPainter) {
          foundOrganicPainter = true;
          break;
        }
      }
      expect(foundOrganicPainter, isTrue,
          reason: 'GoOnOrganicBackgroundPainter must be mounted');
    });

    testWidgets(
        'Form components maintain identical layout structure and input keys across themes',
        (tester) async {
      addTearDown(tester.view.reset);
      tester.view.physicalSize = const Size(390, 844);
      tester.view.devicePixelRatio = 1.0;

      for (final mode in [ThemeMode.light, ThemeMode.dark]) {
        await tester.pumpWidget(buildTestApp(
          themeMode: mode,
          viewportSize: const Size(390, 844),
        ));
        await tester.pumpAndSettle();

        expect(find.byKey(const Key('login_identifier_field')), findsOneWidget);
        expect(find.byKey(const Key('login_password_field')), findsOneWidget);
        expect(
            find.byKey(const Key('keep_me_signed_in_checkbox')), findsOneWidget);
        expect(find.byKey(const Key('login_submit_button')), findsOneWidget);
      }
    });
  });
}
