import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:attendance_marker_mobile/models/app_update_model.dart';
import 'package:attendance_marker_mobile/services/app_update_service.dart';
import 'package:attendance_marker_mobile/widgets/update/app_update_dialog.dart';
import 'package:attendance_marker_mobile/widgets/update/app_update_banner.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('AppUpdateInfo Model Tests', () {
    test('Correctly deserializes from JSON', () {
      final json = {
        'update_available': true,
        'version_name': '2.1.8',
        'version_code': 18,
        'min_supported_version_code': 15,
        'is_mandatory': true,
        'release_notes': '• Improved biometric face capture\n• Bug fixes',
        'file_size_bytes': 36175872, // ~34.5 MB
        'sha256_checksum': 'a1b2c3d4e5f6',
        'download_url': '/api/v1/app-updates/download/18',
        'published_at': '2026-10-22T10:00:00Z',
      };

      final info = AppUpdateInfo.fromJson(json);

      expect(info.updateAvailable, isTrue);
      expect(info.versionName, '2.1.8');
      expect(info.versionCode, 18);
      expect(info.minSupportedVersionCode, 15);
      expect(info.isMandatory, isTrue);
      expect(info.releaseNotes, contains('Improved biometric face capture'));
      expect(info.fileSizeBytes, 36175872);
      expect(info.fileSizeFormatted, '34.5 MB');
      expect(info.sha256Checksum, 'a1b2c3d4e5f6');
      expect(info.downloadUrl, '/api/v1/app-updates/download/18');
      expect(info.publishedAt, isNotNull);
    });

    test('Serializes back to JSON preserving fields', () {
      const info = AppUpdateInfo(
        updateAvailable: false,
        versionName: '2.1.7',
        versionCode: 17,
        minSupportedVersionCode: 1,
        isMandatory: false,
        releaseNotes: 'None',
        fileSizeBytes: 1048576,
        sha256Checksum: 'abcdef',
        downloadUrl: '/test',
      );

      final map = info.toJson();
      expect(map['update_available'], isFalse);
      expect(map['version_name'], '2.1.7');
      expect(map['version_code'], 17);
      expect(map['is_mandatory'], isFalse);
      expect(info.fileSizeFormatted, '1.0 MB');
    });

    test('CancelToken functions as expected', () {
      final token = CancelToken();
      expect(token.isCancelled, isFalse);
      token.cancel();
      expect(token.isCancelled, isTrue);
    });
  });

  group('AppUpdateDialog Widget Tests', () {
    testWidgets('Renders optional update prompt matching 8-step reference design',
        (tester) async {
      const updateInfo = AppUpdateInfo(
        updateAvailable: true,
        versionName: '2.1.8',
        versionCode: 18,
        minSupportedVersionCode: 1,
        isMandatory: false,
        releaseNotes: '• Biometric face movement animation\n• Bug fixes',
        fileSizeBytes: 35000000,
        sha256Checksum: '350d278b1234',
        downloadUrl: '/api/v1/app-updates/download/18',
      );

      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: AppUpdateDialog(updateInfo: updateInfo),
          ),
        ),
      );

      await tester.pumpAndSettle();

      // Header icon and title
      expect(find.byIcon(Icons.rocket_launch_rounded), findsOneWidget);
      expect(find.text('New Update Available!'), findsOneWidget);

      // Version pills
      expect(find.text('v${AppUpdateService.currentVersionName}'), findsOneWidget);
      expect(find.text('v2.1.8'), findsOneWidget);

      // What's New box and notes
      expect(find.text("WHAT'S NEW"), findsOneWidget);
      expect(find.textContaining('Biometric face movement animation'), findsOneWidget);

      // Actions
      expect(find.text('Later'), findsOneWidget);
      expect(find.text('Download & Install'), findsOneWidget);
    });

    testWidgets('Mandatory update renders Required badge and hides Later button',
        (tester) async {
      const updateInfo = AppUpdateInfo(
        updateAvailable: true,
        versionName: '2.2.0',
        versionCode: 20,
        minSupportedVersionCode: 19,
        isMandatory: true,
        releaseNotes: '• Critical security update',
        fileSizeBytes: 30000000,
        sha256Checksum: 'abcdef123456',
        downloadUrl: '/api/v1/app-updates/download/20',
      );

      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: AppUpdateDialog(updateInfo: updateInfo),
          ),
        ),
      );

      await tester.pumpAndSettle();

      expect(find.text('Required'), findsOneWidget);
      expect(find.text('Later'), findsNothing);
      expect(find.text('Download & Install'), findsOneWidget);
    });

    testWidgets('Up-to-date confirmation dialog renders correctly',
        (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Builder(
            builder: (context) => Scaffold(
              body: Center(
                child: ElevatedButton(
                  onPressed: () => AppUpdateDialog.showUpToDate(context),
                  child: const Text('Check'),
                ),
              ),
            ),
          ),
        ),
      );

      // Tap button to launch dialog
      await tester.tap(find.text('Check'));
      await tester.pumpAndSettle();

      expect(find.text("You're Up to Date!"), findsOneWidget);
      expect(find.byIcon(Icons.verified_rounded), findsOneWidget);
      expect(find.text('Great'), findsOneWidget);

      // Dismiss dialog
      await tester.tap(find.text('Great'));
      await tester.pumpAndSettle();
      expect(find.text("You're Up to Date!"), findsNothing);
    });
  });

  group('AppUpdateBanner Widget Tests', () {
    testWidgets('Displays up to date banner and auto-dismisses after 30s (no permanent Check button)',
        (tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: AppUpdateBanner(),
          ),
        ),
      );

      await tester.pumpAndSettle();

      // Displays up-to-date banner upon verification
      expect(find.text('Your app is up to date'), findsOneWidget);

      // After 30 seconds, automatically dismisses and reclaims space
      await tester.pump(const Duration(seconds: 30));
      await tester.pumpAndSettle();

      expect(find.text('Your app is up to date'), findsNothing);
      expect(find.text('Check'), findsNothing);
    });
  });
}
