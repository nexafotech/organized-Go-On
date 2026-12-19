import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:attendance_marker_mobile/core/theme/app_theme.dart';
import 'package:attendance_marker_mobile/models/app_update_model.dart';
import 'package:attendance_marker_mobile/services/app_update_service.dart';
import 'package:attendance_marker_mobile/services/app_version_service.dart';
import 'package:attendance_marker_mobile/widgets/update/app_update_banner.dart';
import 'package:attendance_marker_mobile/widgets/update/app_update_dialog.dart';

Widget wrapWithTheme(Widget child) {
  return MaterialApp(
    theme: AppTheme.lightTheme,
    home: Scaffold(body: child),
  );
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() {
    AppUpdateService.resetMocks();
    AppVersionService.reset();
  });

  tearDown(() {
    AppUpdateService.resetMocks();
    AppVersionService.reset();
  });

  group('Version Detection & Strict Comparison Acceptance Tests', () {
    test('Case A: App is already up to date (installed: 19/v2.1.9, candidate: 19/v2.1.9)', () {
      AppVersionService.setMockVersion(versionName: '2.1.9', versionCode: 19);

      final isNewer = AppVersionService.isReleaseNewer(
        installedVersionName: '2.1.9',
        installedVersionCode: 19,
        candidateVersionName: '2.1.9',
        candidateVersionCode: 19,
      );

      expect(isNewer, isFalse);
    });

    test('Case B: Candidate is strictly newer (installed: 18/v2.1.8, candidate: 19/v2.1.9)', () {
      AppVersionService.setMockVersion(versionName: '2.1.8', versionCode: 18);

      final isNewer = AppVersionService.isReleaseNewer(
        installedVersionName: '2.1.8',
        installedVersionCode: 18,
        candidateVersionName: '2.1.9',
        candidateVersionCode: 19,
      );

      expect(isNewer, isTrue);
    });

    test('Case D: Server advertises installed version as update -> Client defensively rejects', () async {
      AppVersionService.setMockVersion(versionName: '2.1.9', versionCode: 19);

      // Server returns update_available: true, but candidate code matches installed code
      AppUpdateService.mockUpdateCheckResult = const AppUpdateInfo(
        updateAvailable: true,
        versionName: '2.1.9',
        versionCode: 19,
        downloadUrl: '/api/v1/app-updates/download/19',
      );

      final result = await AppUpdateService.checkForUpdate(
        clientVersionCode: 19,
        clientVersionName: '2.1.9',
      );

      expect(result, isNotNull);
      expect(result!.updateAvailable, isFalse,
          reason: 'Client must defensively reject candidate with equal version code');
    });

    testWidgets('Dashboard banner renders SizedBox.shrink (0 reserved space) when up to date',
        (tester) async {
      AppVersionService.setMockVersion(versionName: '2.1.9', versionCode: 19);

      AppUpdateService.mockUpdateCheckResult = const AppUpdateInfo(
        updateAvailable: false,
        versionName: '2.1.9',
        versionCode: 19,
      );

      const contentKey = ValueKey('dashboard_body');

      await tester.pumpWidget(
        wrapWithTheme(
          Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: const [
              AppUpdateBanner(
                margin: EdgeInsets.only(bottom: 16),
                showWhenUpToDate: false,
              ),
              Text('Dashboard Body', key: contentKey),
            ],
          ),
        ),
      );

      await tester.pump();

      // No update banner text is rendered
      expect(find.text('Update Available: v2.1.9'), findsNothing);
      expect(find.text('Your app is up to date'), findsNothing);

      // Content takes top position with zero layout offset
      final topY = tester.getTopLeft(find.byKey(contentKey)).dy;
      expect(topY, 0.0);
    });

    testWidgets('Dashboard banner renders actionable card when strictly newer release exists',
        (tester) async {
      AppVersionService.setMockVersion(versionName: '2.1.8', versionCode: 18);

      AppUpdateService.mockUpdateCheckResult = const AppUpdateInfo(
        updateAvailable: true,
        versionName: '2.1.9',
        versionCode: 19,
        releaseNotes: 'Fixed update banner and dialog behavior',
      );

      await tester.pumpWidget(
        wrapWithTheme(
          const AppUpdateBanner(
            margin: EdgeInsets.only(bottom: 16),
            showWhenUpToDate: false,
          ),
        ),
      );

      await tester.pump();

      expect(find.text('Update Available: v2.1.9'), findsOneWidget);
      expect(find.text('Update'), findsOneWidget);
    });

    testWidgets('AppUpdateDialog.show defensively aborts when candidate is not newer',
        (tester) async {
      AppVersionService.setMockVersion(versionName: '2.1.9', versionCode: 19);

      const candidateInfo = AppUpdateInfo(
        updateAvailable: true,
        versionName: '2.1.9',
        versionCode: 19,
      );

      await tester.pumpWidget(
        MaterialApp(
          home: Builder(
            builder: (context) => Scaffold(
              body: Center(
                child: ElevatedButton(
                  onPressed: () => AppUpdateDialog.show(context, candidateInfo),
                  child: const Text('Trigger Dialog'),
                ),
              ),
            ),
          ),
        ),
      );

      await tester.tap(find.text('Trigger Dialog'));
      await tester.pumpAndSettle();

      // Dialog must NOT be displayed
      expect(find.text('New Update Available!'), findsNothing);
      expect(find.text('v2.1.9 → v2.1.9'), findsNothing);
      expect(find.text('Download & Install'), findsNothing);
    });
  });
}
