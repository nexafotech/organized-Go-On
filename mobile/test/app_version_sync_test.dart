import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:attendance_marker_mobile/services/app_version_service.dart';
import 'package:attendance_marker_mobile/services/app_update_service.dart';
import 'package:attendance_marker_mobile/widgets/common/app_version_text.dart';
import 'package:attendance_marker_mobile/core/theme/app_theme.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() {
    AppVersionService.reset();
  });

  tearDown(() {
    AppVersionService.reset();
  });

  group('AppVersionService Unit Tests', () {
    test('Default initial state returns fallback version', () {
      expect(AppVersionService.versionName, '2.2.21');
      expect(AppVersionService.versionCode, 41);
      expect(AppVersionService.versionDisplay, 'Go-On v2.2.21');
      expect(AppVersionService.fullVersionDisplay, 'Go-On Attendance v2.2.21 (Build 41)');
      expect(AppVersionService.packageName, 'com.aifaceattendance.mobile_app');
    });

    test('setMockVersion updates properties and notifies listeners', () {
      String? emitted;
      AppVersionService.versionNotifier.addListener(() {
        emitted = AppVersionService.versionNotifier.value;
      });

      AppVersionService.setMockVersion(
        versionName: '2.1.8',
        versionCode: 18,
      );

      expect(AppVersionService.versionName, '2.1.8');
      expect(AppVersionService.versionCode, 18);
      expect(AppVersionService.versionDisplay, 'Go-On v2.1.8');
      expect(AppVersionService.fullVersionDisplay, 'Go-On Attendance v2.1.8 (Build 18)');
      expect(emitted, 'Go-On v2.1.8');
    });

    test('Semantic version comparison logic', () {
      expect(AppVersionService.compareSemanticVersions('2.1.8', '2.1.7'), greaterThan(0));
      expect(AppVersionService.compareSemanticVersions('2.1.7', '2.1.8'), lessThan(0));
      expect(AppVersionService.compareSemanticVersions('2.1.8', '2.1.8'), equals(0));

      // Major and minor differences
      expect(AppVersionService.compareSemanticVersions('3.0.0', '2.9.9'), greaterThan(0));
      expect(AppVersionService.compareSemanticVersions('2.2.0', '2.1.9'), greaterThan(0));

      // Prefixes and suffixes
      expect(AppVersionService.compareSemanticVersions('v2.1.8', '2.1.7'), greaterThan(0));
      expect(AppVersionService.compareSemanticVersions('2.1.8+18', '2.1.7+17'), greaterThan(0));
      expect(AppVersionService.compareSemanticVersions('v2.1.8+18', '2.1.8'), equals(0));

      // isVersionNewer helper
      expect(AppVersionService.isVersionNewer('2.1.8', '2.1.7'), isTrue);
      expect(AppVersionService.isVersionNewer('2.1.7', '2.1.7'), isFalse);
      expect(AppVersionService.isVersionNewer('2.1.6', '2.1.7'), isFalse);
    });

    test('AppUpdateService delegates to AppVersionService for version metadata', () {
      AppVersionService.setMockVersion(
        versionName: '2.1.8',
        versionCode: 18,
      );

      expect(AppUpdateService.currentVersionName, '2.1.8');
      expect(AppUpdateService.currentVersionCode, 18);
    });
  });

  group('AppVersionText Widget Tests', () {
    testWidgets('Renders standard format by default', (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.lightTheme,
          home: const Scaffold(
            body: AppVersionText(),
          ),
        ),
      );

      expect(find.text('Go-On v2.2.21'), findsOneWidget);
    });

    testWidgets('Renders detailed format for profile screens', (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.lightTheme,
          home: const Scaffold(
            body: AppVersionText(
              format: AppVersionFormat.detailed,
              fontSize: 11.5,
            ),
          ),
        ),
      );

      expect(
        find.text('Go-On Attendance v2.2.21 (Build 41)'),
        findsOneWidget,
      );
    });

    testWidgets('Renders short and raw formats correctly', (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.lightTheme,
          home: const Scaffold(
            body: Column(
              children: [
                AppVersionText(format: AppVersionFormat.short),
                AppVersionText(format: AppVersionFormat.raw),
              ],
            ),
          ),
        ),
      );

      expect(find.text('v2.2.21'), findsOneWidget);
      expect(find.text('2.2.21'), findsOneWidget);
    });

    testWidgets('Dynamic synchronization: updates UI reactively without rebuilding parent', (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.lightTheme,
          home: const Scaffold(
            body: Column(
              children: [
                AppVersionText(format: AppVersionFormat.standard),
                AppVersionText(format: AppVersionFormat.detailed),
              ],
            ),
          ),
        ),
      );

      expect(find.text('Go-On v2.2.21'), findsOneWidget);
      expect(find.text('Go-On Attendance v2.2.21 (Build 41)'), findsOneWidget);

      // Simulate app update installation and version refresh
      AppVersionService.setMockVersion(
        versionName: '2.3.0',
        versionCode: 42,
      );

      await tester.pump();

      // Verified both widgets updated synchronously
      expect(find.text('Go-On v2.3.0'), findsOneWidget);
      expect(find.text('Go-On Attendance v2.3.0 (Build 42)'), findsOneWidget);
      expect(find.text('Go-On v2.2.21'), findsNothing);
    });

    testWidgets('Student and Faculty portals render identical version badge', (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.lightTheme,
          home: const Scaffold(
            body: Column(
              children: [
                // Simulating Student Drawer version pill
                AppVersionText(),
                // Simulating Faculty Drawer version pill
                AppVersionText(),
              ],
            ),
          ),
        ),
      );

      // Both instances must find the same consistent version
      expect(find.text('Go-On v2.2.21'), findsNWidgets(2));

      // After dynamic update
      AppVersionService.setMockVersion(versionName: '2.3.0', versionCode: 42);
      await tester.pump();

      expect(find.text('Go-On v2.3.0'), findsNWidgets(2));
    });

    testWidgets('Applies custom typography and theme colors cleanly', (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.lightTheme,
          home: const Scaffold(
            body: AppVersionText(
              fontSize: 12,
              fontWeight: FontWeight.w700,
              color: Colors.red,
            ),
          ),
        ),
      );

      final textFinder = find.text('Go-On v2.2.21');
      expect(textFinder, findsOneWidget);

      final textWidget = tester.widget<Text>(textFinder);
      expect(textWidget.style?.fontSize, 12);
      expect(textWidget.style?.fontWeight, FontWeight.w700);
      expect(textWidget.style?.color, Colors.red);
    });
  });
}
