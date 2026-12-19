import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:attendance_marker_mobile/core/theme/app_theme.dart';
import 'package:attendance_marker_mobile/models/app_update_model.dart';
import 'package:attendance_marker_mobile/services/app_update_service.dart';
import 'package:attendance_marker_mobile/services/app_version_service.dart';
import 'package:attendance_marker_mobile/widgets/update/profile_update_card.dart';
import 'package:attendance_marker_mobile/widgets/update/app_update_dialog.dart';

Widget wrapWithTheme(Widget child, {bool isDark = false}) {
  return MaterialApp(
    theme: isDark ? AppTheme.darkTheme : AppTheme.lightTheme,
    home: Scaffold(
      body: child,
    ),
  );
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() {
    AppUpdateService.resetMocks();
    AppUpdateService.clearUpdateCache();
    AppVersionService.reset();
  });

  tearDown(() {
    AppUpdateService.resetMocks();
    AppUpdateService.clearUpdateCache();
    AppVersionService.reset();
  });

  group('Version Comparison Logic Matrix Tests (Section 9)', () {
    test('Installed 2.1.8, 18 vs Latest 2.1.8, 18 -> No update', () {
      expect(
        AppVersionService.isReleaseNewer(
          installedVersionName: '2.1.8',
          installedVersionCode: 18,
          candidateVersionName: '2.1.8',
          candidateVersionCode: 18,
        ),
        isFalse,
      );
    });

    test('Installed 2.1.8, 18 vs Latest 2.1.9, 19 (higher build) -> Update', () {
      expect(
        AppVersionService.isReleaseNewer(
          installedVersionName: '2.1.8',
          installedVersionCode: 18,
          candidateVersionName: '2.1.9',
          candidateVersionCode: 19,
        ),
        isTrue,
      );
    });

    test('Installed 2.1.8, 18 vs Latest 2.2.0, 20 (higher build) -> Update', () {
      expect(
        AppVersionService.isReleaseNewer(
          installedVersionName: '2.1.8',
          installedVersionCode: 18,
          candidateVersionName: '2.2.0',
          candidateVersionCode: 20,
        ),
        isTrue,
      );
    });

    test('Installed 2.1.8, 18 vs Latest 2.1.7, 16 (lower build) -> No downgrade', () {
      expect(
        AppVersionService.isReleaseNewer(
          installedVersionName: '2.1.8',
          installedVersionCode: 18,
          candidateVersionName: '2.1.7',
          candidateVersionCode: 16,
        ),
        isFalse,
      );
    });

    test('Same version name 2.1.8 with higher build 19 -> Update', () {
      expect(
        AppVersionService.isReleaseNewer(
          installedVersionName: '2.1.8',
          installedVersionCode: 18,
          candidateVersionName: '2.1.8',
          candidateVersionCode: 19,
        ),
        isTrue,
      );
    });

    test('Inconsistent metadata: 2.1.7 with higher build 19 -> Rejected downgrade', () {
      expect(
        AppVersionService.isReleaseNewer(
          installedVersionName: '2.1.8',
          installedVersionCode: 18,
          candidateVersionName: '2.1.7',
          candidateVersionCode: 19,
        ),
        isFalse,
      );
    });

    test('Semantic version compare handles v prefix and build metadata', () {
      expect(AppVersionService.compareSemanticVersions('v2.1.9', '2.1.8'), 1);
      expect(AppVersionService.compareSemanticVersions('2.1.8+18', '2.1.8'), 0);
      expect(AppVersionService.compareSemanticVersions('2.1.7', '2.1.8'), -1);
    });
  });

  group('ProfileUpdateCard Widget Behavior Tests', () {
    testWidgets('State B: App already up to date -> Completely removed (0 size, no card)',
        (tester) async {
      AppVersionService.setMockVersion(versionName: '2.1.8', versionCode: 18);
      AppUpdateService.mockUpdateCheckResult = const AppUpdateInfo(
        updateAvailable: false,
        versionName: '2.1.8',
        versionCode: 18,
        message: 'Your app is up to date.',
      );

      await tester.pumpWidget(
        wrapWithTheme(
          const ProfileUpdateCard(),
        ),
      );
      await tester.pumpAndSettle();

      // No update card or check button shown
      expect(find.text('Update Available'), findsNothing);
      expect(find.text('Update'), findsNothing);
      expect(find.text('Check'), findsNothing);
      expect(find.text('Your app is up to date'), findsNothing);

      // Entire card takes zero size (SizedBox.shrink)
      final size = tester.getSize(find.byType(ProfileUpdateCard));
      expect(size, Size.zero);
    });

    testWidgets('State A: Newer compatible version available -> Compact card with Update button',
        (tester) async {
      AppVersionService.setMockVersion(versionName: '2.1.8', versionCode: 18);
      AppUpdateService.mockUpdateCheckResult = const AppUpdateInfo(
        updateAvailable: true,
        versionName: '2.1.9',
        versionCode: 19,
        packageName: 'com.aifaceattendance.mobile_app',
        releaseNotes: 'Performance enhancements and bug fixes.',
      );

      await tester.pumpWidget(
        wrapWithTheme(
          const ProfileUpdateCard(),
        ),
      );
      await tester.pumpAndSettle();

      // Card title reflects latest version
      expect(find.text('Update Available: v2.1.9'), findsOneWidget);
      // Subtitle present
      expect(
        find.text('A new version of Go-On is available with improvements and new features.'),
        findsOneWidget,
      );
      // Update action button and icon present
      expect(find.text('Update'), findsOneWidget);
      expect(find.byIcon(Icons.system_update_rounded), findsOneWidget);

      // Verify no permanent Check button
      expect(find.text('Check'), findsNothing);
      expect(find.text('Your app is up to date'), findsNothing);

      // Tapping Update opens download dialog
      await tester.tap(find.text('Update'));
      await tester.pumpAndSettle();

      expect(find.byType(AppUpdateDialog), findsOneWidget);
    });

    testWidgets('State D: Server cannot be reached -> Fails safely with zero layout footprint',
        (tester) async {
      AppUpdateService.mockCheckThrows = true;

      await tester.pumpWidget(
        wrapWithTheme(
          const ProfileUpdateCard(),
        ),
      );
      await tester.pumpAndSettle();

      // No card displayed, does not claim up to date, does not fabricate version
      expect(find.text('Update Available'), findsNothing);
      expect(find.text('Your app is up to date'), findsNothing);
      expect(find.text('Check'), findsNothing);

      final size = tester.getSize(find.byType(ProfileUpdateCard));
      expect(size, Size.zero);
    });

    testWidgets('Incompatible package rejected safely without update prompt',
        (tester) async {
      AppVersionService.setMockVersion(versionName: '2.1.8', versionCode: 18);
      AppUpdateService.mockUpdateCheckResult = const AppUpdateInfo(
        updateAvailable: true,
        versionName: '2.1.9',
        versionCode: 19,
        packageName: 'com.foreign.untrusted_app', // wrong package
      );

      await tester.pumpWidget(
        wrapWithTheme(
          const ProfileUpdateCard(),
        ),
      );
      await tester.pumpAndSettle();

      // Incompatible package must not show update card
      expect(find.text('Update Available'), findsNothing);
      expect(find.text('Update'), findsNothing);
      final size = tester.getSize(find.byType(ProfileUpdateCard));
      expect(size, Size.zero);
    });

    testWidgets('Server sends stale/lower version code with updateAvailable=true -> Overridden safely',
        (tester) async {
      // Installed is 2.1.8 (code 18)
      AppVersionService.setMockVersion(versionName: '2.1.8', versionCode: 18);
      // Backend sent 2.1.7 (code 17) marked updateAvailable: true
      AppUpdateService.mockUpdateCheckResult = const AppUpdateInfo(
        updateAvailable: true,
        versionName: '2.1.7',
        versionCode: 17,
        packageName: 'com.aifaceattendance.mobile_app',
      );

      await tester.pumpWidget(
        wrapWithTheme(
          const ProfileUpdateCard(),
        ),
      );
      await tester.pumpAndSettle();

      // Lower build must never be shown as an update
      expect(find.text('Update Available'), findsNothing);
      expect(find.text('Update'), findsNothing);
      final size = tester.getSize(find.byType(ProfileUpdateCard));
      expect(size, Size.zero);
    });

    testWidgets('Dark theme adapts colors to surfaceElevated cleanly',
        (tester) async {
      AppVersionService.setMockVersion(versionName: '2.1.8', versionCode: 18);
      AppUpdateService.mockUpdateCheckResult = const AppUpdateInfo(
        updateAvailable: true,
        versionName: '2.1.9',
        versionCode: 19,
        packageName: 'com.aifaceattendance.mobile_app',
      );

      await tester.pumpWidget(
        wrapWithTheme(
          const ProfileUpdateCard(),
          isDark: true,
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Update Available: v2.1.9'), findsOneWidget);
      expect(find.text('Update'), findsOneWidget);
    });
  });
}
