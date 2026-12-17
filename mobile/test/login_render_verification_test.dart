import 'dart:io';
import 'dart:ui' as ui;
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:attendance_marker_mobile/auth/screens/login_screen.dart';
import 'package:attendance_marker_mobile/services/auth_service.dart';
import 'package:attendance_marker_mobile/services/student_service.dart';
import 'package:attendance_marker_mobile/services/faculty_service.dart';
import 'package:attendance_marker_mobile/services/admin_service.dart';
import 'package:attendance_marker_mobile/services/biometric_enrollment_service.dart';
import 'package:attendance_marker_mobile/services/notification_service.dart';
import 'package:attendance_marker_mobile/core/theme/theme_service.dart';
import 'package:attendance_marker_mobile/core/theme/app_theme.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'login_ux_test.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  SharedPreferences.setMockInitialValues({});

  Widget buildApp(
      {required Size size,
      ThemeMode mode = ThemeMode.light,
      required GlobalKey boundaryKey}) {
    final mockAuth = MockAuthService();
    return RepaintBoundary(
      key: boundaryKey,
      child: MultiProvider(
        providers: [
          ChangeNotifierProvider<ThemeService>(
            create: (_) => ThemeService(initialThemeMode: mode),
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
          debugShowCheckedModeBanner: false,
          theme: ThemeData.light().copyWith(
            extensions: [AppColors.light, AppTypography.standard],
          ),
          darkTheme: ThemeData.dark().copyWith(
            extensions: [AppColors.dark, AppTypography.standard],
          ),
          themeMode: mode,
          home: const LoginScreen(),
        ),
      ),
    );
  }

  testWidgets('Capture Desktop and Mobile Render Previews', (tester) async {
    final outDir = Directory('../reports/screenshots');
    if (!outDir.existsSync()) outDir.createSync(recursive: true);

    // 1. Desktop Light
    final desktopKey = GlobalKey();
    tester.view.physicalSize = const Size(1024, 682);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.reset);

    await tester.pumpWidget(buildApp(
        size: const Size(1024, 682),
        mode: ThemeMode.light,
        boundaryKey: desktopKey));
    await tester.pumpAndSettle();

    await tester.runAsync(() async {
      final element = tester.element(find.byType(LoginScreen));
      await precacheImage(
          const AssetImage('assets/branding/welcome_banner_light.jpg'),
          element);
      await precacheImage(
          const AssetImage('assets/branding/welcome_banner_dark.jpg'), element);
    });
    await tester.pumpAndSettle();

    await tester.runAsync(() async {
      final boundary = desktopKey.currentContext?.findRenderObject()
          as RenderRepaintBoundary?;
      if (boundary != null) {
        final image = await boundary.toImage(pixelRatio: 1.0);
        final byteData = await image.toByteData(format: ui.ImageByteFormat.png);
        if (byteData != null) {
          File('../reports/screenshots/login_desktop_preview.png')
              .writeAsBytesSync(byteData.buffer.asUint8List());
        }
      }
    });

    // 2. Mobile Light
    final mobileKey = GlobalKey();
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1.0;

    await tester.pumpWidget(buildApp(
        size: const Size(390, 844),
        mode: ThemeMode.light,
        boundaryKey: mobileKey));
    await tester.pumpAndSettle();

    await tester.runAsync(() async {
      final boundary =
          mobileKey.currentContext?.findRenderObject() as RenderRepaintBoundary?;
      if (boundary != null) {
        final image = await boundary.toImage(pixelRatio: 1.0);
        final byteData = await image.toByteData(format: ui.ImageByteFormat.png);
        if (byteData != null) {
          File('../reports/screenshots/login_mobile_preview.png')
              .writeAsBytesSync(byteData.buffer.asUint8List());
        }
      }
    });

    // 3. Desktop Dark
    final desktopDarkKey = GlobalKey();
    tester.view.physicalSize = const Size(1024, 682);
    tester.view.devicePixelRatio = 1.0;

    await tester.pumpWidget(buildApp(
        size: const Size(1024, 682),
        mode: ThemeMode.dark,
        boundaryKey: desktopDarkKey));
    await tester.pumpAndSettle();

    await tester.runAsync(() async {
      final boundary = desktopDarkKey.currentContext?.findRenderObject()
          as RenderRepaintBoundary?;
      if (boundary != null) {
        final image = await boundary.toImage(pixelRatio: 1.0);
        final byteData = await image.toByteData(format: ui.ImageByteFormat.png);
        if (byteData != null) {
          File('../reports/screenshots/login_desktop_dark.png')
              .writeAsBytesSync(byteData.buffer.asUint8List());
        }
      }
    });

    // 4. Mobile Dark
    final mobileDarkKey = GlobalKey();
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1.0;

    await tester.pumpWidget(buildApp(
        size: const Size(390, 844),
        mode: ThemeMode.dark,
        boundaryKey: mobileDarkKey));
    await tester.pumpAndSettle();

    await tester.runAsync(() async {
      final boundary =
          mobileDarkKey.currentContext?.findRenderObject() as RenderRepaintBoundary?;
      if (boundary != null) {
        final image = await boundary.toImage(pixelRatio: 1.0);
        final byteData = await image.toByteData(format: ui.ImageByteFormat.png);
        if (byteData != null) {
          File('../reports/screenshots/login_mobile_dark.png')
              .writeAsBytesSync(byteData.buffer.asUint8List());
        }
      }
    });
  });
}
