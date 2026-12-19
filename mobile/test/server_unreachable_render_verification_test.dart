import 'dart:io';
import 'dart:ui' as ui;
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

import 'package:attendance_marker_mobile/core/theme/app_theme.dart';
import 'package:attendance_marker_mobile/models/student_model.dart';
import 'package:attendance_marker_mobile/models/user_model.dart';
import 'package:attendance_marker_mobile/services/auth_service.dart';
import 'package:attendance_marker_mobile/services/student_service.dart';
import 'package:attendance_marker_mobile/student/screens/student_profile_screen.dart';
import 'package:attendance_marker_mobile/widgets/common/server_unreachable_view.dart';

class _FakeAuthService extends ChangeNotifier implements AuthService {
  @override
  UserModel? get currentUser => UserModel(
        id: 13,
        username: '710021104001',
        email: 'student@college.edu',
        role: 'STUDENT',
        isActive: true,
        fullName: 'Abishek A',
      );
  @override
  bool get isAuthenticated => true;
  @override
  bool get isLoading => false;
  @override
  String? get errorMessage => null;
  @override
  bool get isNetworkError => false;
  @override
  bool get sessionExpired => false;

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeStudentService extends ChangeNotifier implements StudentService {
  @override
  bool get isLoading => false;
  @override
  bool get isNetworkError => true;
  @override
  String? get errorMessage =>
      'Unable to reach the server. Check your connection or server address.';
  @override
  StudentSummaryModel? get summary => null;
  @override
  List<SubjectAttendanceModel> get subjects => [];
  @override
  List<TimetableItemModel> get timetable => [];
  @override
  List<DateWiseEntryModel> get dateWise => [];

  @override
  Future<void> fetchStudentSummary() async {
    notifyListeners();
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('Capture pixel-perfect rendered screenshots for visual verification',
      (tester) async {
    Directory('../reports/screenshots').createSync(recursive: true);

    // 1. Fullscreen Server Can't Be Reached (Light Mode - Reference View)
    final fullscreenLightKey = GlobalKey();
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1.0;

    await tester.pumpWidget(
      MaterialApp(
        debugShowCheckedModeBanner: false,
        theme: AppTheme.lightTheme,
        home: RepaintBoundary(
          key: fullscreenLightKey,
          child: ServerConnectionFailureView(
            isFullScreen: true,
            onRetry: () async {},
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    await tester.runAsync(() async {
      final boundary = fullscreenLightKey.currentContext?.findRenderObject()
          as RenderRepaintBoundary?;
      if (boundary != null) {
        final image = await boundary.toImage(pixelRatio: 1.0);
        final byteData =
            await image.toByteData(format: ui.ImageByteFormat.png);
        if (byteData != null) {
          File('../reports/screenshots/server_unreachable_fullscreen_light.png')
              .writeAsBytesSync(byteData.buffer.asUint8List());
          print('Saved server_unreachable_fullscreen_light.png');
        }
      }
    });

    // 2. Fullscreen Server Can't Be Reached (Dark Mode)
    final fullscreenDarkKey = GlobalKey();
    await tester.pumpWidget(
      MaterialApp(
        debugShowCheckedModeBanner: false,
        theme: AppTheme.darkTheme,
        home: RepaintBoundary(
          key: fullscreenDarkKey,
          child: ServerConnectionFailureView(
            isFullScreen: true,
            onRetry: () async {},
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    await tester.runAsync(() async {
      final boundary = fullscreenDarkKey.currentContext?.findRenderObject()
          as RenderRepaintBoundary?;
      if (boundary != null) {
        final image = await boundary.toImage(pixelRatio: 1.0);
        final byteData =
            await image.toByteData(format: ui.ImageByteFormat.png);
        if (byteData != null) {
          File('../reports/screenshots/server_unreachable_fullscreen_dark.png')
              .writeAsBytesSync(byteData.buffer.asUint8List());
          print('Saved server_unreachable_fullscreen_dark.png');
        }
      }
    });

    // 3. Student Profile Screen in Server-Down Tab State (Fixing Image 1)
    final profileTabKey = GlobalKey();
    await tester.pumpWidget(
      MultiProvider(
        providers: [
          ChangeNotifierProvider<StudentService>.value(
              value: _FakeStudentService()),
          ChangeNotifierProvider<AuthService>.value(value: _FakeAuthService()),
        ],
        child: MaterialApp(
          debugShowCheckedModeBanner: false,
          theme: AppTheme.lightTheme,
          home: Scaffold(
            body: RepaintBoundary(
              key: profileTabKey,
              child: const StudentProfileScreen(),
            ),
            bottomNavigationBar: BottomNavigationBar(
              currentIndex: 3,
              type: BottomNavigationBarType.fixed,
              items: const [
                BottomNavigationBarItem(
                    icon: Icon(Icons.dashboard_rounded), label: 'Dashboard'),
                BottomNavigationBarItem(
                    icon: Icon(Icons.bar_chart_rounded), label: 'Attendance'),
                BottomNavigationBarItem(
                    icon: Icon(Icons.calendar_month_rounded),
                    label: 'Timetable'),
                BottomNavigationBarItem(
                    icon: Icon(Icons.person_rounded), label: 'Profile'),
              ],
            ),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    await tester.runAsync(() async {
      final boundary = profileTabKey.currentContext?.findRenderObject()
          as RenderRepaintBoundary?;
      if (boundary != null) {
        final image = await boundary.toImage(pixelRatio: 1.0);
        final byteData =
            await image.toByteData(format: ui.ImageByteFormat.png);
        if (byteData != null) {
          File('../reports/screenshots/student_profile_server_down_tab.png')
              .writeAsBytesSync(byteData.buffer.asUint8List());
          print('Saved student_profile_server_down_tab.png');
        }
      }
    });

    // Reset viewport
    tester.view.resetPhysicalSize();
    tester.view.resetDevicePixelRatio();
  });
}
