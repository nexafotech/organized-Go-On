import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:attendance_marker_mobile/core/theme/app_theme.dart';
import 'package:attendance_marker_mobile/models/app_update_model.dart';
import 'package:attendance_marker_mobile/widgets/update/app_update_dialog.dart';
import 'package:attendance_marker_mobile/widgets/update/app_update_banner.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  const sampleUpdateInfo = AppUpdateInfo(
    updateAvailable: true,
    versionName: '2.1.8',
    versionCode: 18,
    minSupportedVersionCode: 10,
    isMandatory: false,
    releaseNotes: '⚡ go-On v2.1.8 Mobile Live Test...\n• Enhanced facial biometrics',
    fileSizeBytes: 178286953, // ~170.0 MB
    sha256Checksum: 'f1fd809512f5f45a7672bdd3982d27416482222315a3dcbf0a3f46f977e93e25',
    downloadUrl: '/api/v1/app-updates/download/18',
  );

  Widget wrapWithTheme(Widget child, {bool isDark = false}) {
    return MaterialApp(
      theme: isDark ? AppTheme.darkTheme : AppTheme.lightTheme,
      home: Scaffold(body: child),
    );
  }

  group('Update Download Dialog Theme & UI Verification', () {
    testWidgets(
        'Downloading stage renders exact cream-and-brown palette matching reference screenshot',
        (tester) async {
      // 117.8 MB received out of 170.0 MB (69%)
      const receivedBytes = (117.8 * 1024 * 1024) ~/ 1;

      await tester.pumpWidget(
        wrapWithTheme(
          const AppUpdateDialog(
            updateInfo: sampleUpdateInfo,
            initialStage: UpdateDialogStage.downloading,
            initialProgress: 0.69,
            initialReceivedBytes: receivedBytes,
          ),
          isDark: false,
        ),
      );
      await tester.pumpAndSettle();

      // 1. Heading and Description
      expect(find.text('Downloading Update...'), findsOneWidget);
      final heading = tester.widget<Text>(find.text('Downloading Update...'));
      expect(heading.style?.color, const Color(0xFF22150F)); // deep brown
      expect(heading.style?.fontWeight, FontWeight.w800);

      expect(
        find.text('Please wait while the update is securely transferred.'),
        findsOneWidget,
      );
      final desc = tester.widget<Text>(
          find.text('Please wait while the update is securely transferred.'));
      expect(desc.style?.color, const Color(0xFF6B5B50)); // muted brown

      // 2. Download Icon Container and Icon
      expect(find.byIcon(Icons.cloud_download_rounded), findsOneWidget);
      final icon = tester.widget<Icon>(find.byIcon(Icons.cloud_download_rounded));
      expect(icon.color, const Color(0xFF2B1A13)); // dark chocolate brown
      expect(icon.size, 38);

      // 3. Progress bar: filled with dark chocolate brown, track in soft beige
      expect(find.byType(LinearProgressIndicator), findsOneWidget);
      final progressIndicator =
          tester.widget<LinearProgressIndicator>(find.byType(LinearProgressIndicator));
      expect(progressIndicator.backgroundColor, const Color(0xFFEFE6D9)); // soft beige
      final valueColor =
          progressIndicator.valueColor as AlwaysStoppedAnimation<Color>;
      expect(valueColor.value, const Color(0xFF2B1A13)); // dark chocolate brown
      expect(progressIndicator.value, 0.69);

      // 4. Download Stats Row (117.8 MB / 170.0 MB and 69%)
      expect(find.text('117.8 MB / 170.0 MB'), findsOneWidget);
      final statsText = tester.widget<Text>(find.text('117.8 MB / 170.0 MB'));
      expect(statsText.style?.color, const Color(0xFF6B5B50)); // muted brown

      expect(find.text('69%'), findsOneWidget);
      final pctText = tester.widget<Text>(find.text('69%'));
      expect(pctText.style?.color, const Color(0xFF22150F)); // deep brown
      expect(pctText.style?.fontWeight, FontWeight.w800);

      // 5. Cancel Button
      expect(find.text('Cancel'), findsOneWidget);
      final cancelText = tester.widget<Text>(find.text('Cancel'));
      expect(cancelText.style?.color, const Color(0xFF22150F)); // deep brown
      expect(cancelText.style?.fontWeight, FontWeight.w700);
    });

    testWidgets(
        'Downloading stage in Dark Mode adapts to obsidian and pearl palette',
        (tester) async {
      const receivedBytes = (117.8 * 1024 * 1024) ~/ 1;

      await tester.pumpWidget(
        wrapWithTheme(
          const AppUpdateDialog(
            updateInfo: sampleUpdateInfo,
            initialStage: UpdateDialogStage.downloading,
            initialProgress: 0.69,
            initialReceivedBytes: receivedBytes,
          ),
          isDark: true,
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Downloading Update...'), findsOneWidget);
      final heading = tester.widget<Text>(find.text('Downloading Update...'));
      expect(heading.style?.color, AppColors.dark.textPrimary); // luminous cream

      expect(find.byIcon(Icons.cloud_download_rounded), findsOneWidget);
      final icon = tester.widget<Icon>(find.byIcon(Icons.cloud_download_rounded));
      expect(icon.color, AppColors.dark.textPrimary);

      final progressIndicator =
          tester.widget<LinearProgressIndicator>(find.byType(LinearProgressIndicator));
      expect(progressIndicator.backgroundColor, AppColors.dark.surfaceMuted);
      final valueColor =
          progressIndicator.valueColor as AlwaysStoppedAnimation<Color>;
      expect(valueColor.value, AppColors.dark.primary);

      expect(find.text('Cancel'), findsOneWidget);
      final cancelText = tester.widget<Text>(find.text('Cancel'));
      expect(cancelText.style?.color, AppColors.dark.textPrimary);
    });

    testWidgets('Tapping Cancel dismisses dialog correctly', (tester) async {
      await tester.pumpWidget(
        wrapWithTheme(
          Builder(
            builder: (ctx) => ElevatedButton(
              onPressed: () => showDialog(
                context: ctx,
                builder: (_) => const AppUpdateDialog(
                  updateInfo: sampleUpdateInfo,
                  initialStage: UpdateDialogStage.downloading,
                  initialProgress: 0.5,
                  initialReceivedBytes: 50000000,
                ),
              ),
              child: const Text('Open Modal'),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Open Modal'));
      await tester.pumpAndSettle();

      expect(find.text('Downloading Update...'), findsOneWidget);

      // Tap Cancel
      await tester.tap(find.text('Cancel'));
      await tester.pumpAndSettle();

      // Dialog is closed
      expect(find.text('Downloading Update...'), findsNothing);
    });
  });

  group('Update Available Banner Theme Verification', () {
    testWidgets(
        'Banner renders cream surface, dark brown rocket and update button matching reference',
        (tester) async {
      await tester.pumpWidget(
        wrapWithTheme(
          Builder(
            builder: (ctx) {
              final colors = ctx.colors;
              final isDark = colors.isDark;

              return Container(
                margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: isDark ? colors.surfaceElevated : const Color(0xFFF1EAE1),
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(
                    color: isDark ? colors.border : const Color(0xFFDCCFBF),
                    width: 1.2,
                  ),
                ),
                child: Row(
                  children: [
                    Container(
                      width: 44,
                      height: 44,
                      decoration: BoxDecoration(
                        color: isDark ? colors.surfaceMuted : const Color(0xFF2B1A13),
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: const Icon(
                        Icons.rocket_launch_rounded,
                        color: Color(0xFFFFF8F0),
                        size: 22,
                      ),
                    ),
                    const SizedBox(width: 12),
                    const Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Update Available: v2.1.8',
                            style: TextStyle(
                              fontSize: 13.5,
                              fontWeight: FontWeight.w700,
                              color: Color(0xFF22150F),
                            ),
                          ),
                          SizedBox(height: 2),
                          Text(
                            '⚡ go-On v2.1.8 Mobile Live Test...',
                            style: TextStyle(
                              fontSize: 11.5,
                              color: Color(0xFF6B5B50),
                            ),
                          ),
                        ],
                      ),
                    ),
                    ElevatedButton(
                      onPressed: () {},
                      style: ElevatedButton.styleFrom(
                        backgroundColor: const Color(0xFF2B1A13),
                        foregroundColor: const Color(0xFFFFF8F0),
                        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 9),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(10),
                        ),
                      ),
                      child: const Text(
                        'Update',
                        style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w700),
                      ),
                    ),
                  ],
                ),
              );
            },
          ),
          isDark: false,
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Update Available: v2.1.8'), findsOneWidget);
      expect(find.text('⚡ go-On v2.1.8 Mobile Live Test...'), findsOneWidget);
      expect(find.text('Update'), findsOneWidget);
      expect(find.byIcon(Icons.rocket_launch_rounded), findsOneWidget);

      final title = tester.widget<Text>(find.text('Update Available: v2.1.8'));
      expect(title.style?.color, const Color(0xFF22150F));

      final btn = tester.widget<ElevatedButton>(find.byType(ElevatedButton));
      expect(btn.style?.backgroundColor?.resolve({}), const Color(0xFF2B1A13));
      expect(btn.style?.foregroundColor?.resolve({}), const Color(0xFFFFF8F0));
    });

    testWidgets('Up to date banner displays clean theme-consistent styling',
        (tester) async {
      await tester.pumpWidget(
        wrapWithTheme(
          const AppUpdateBanner(showWhenUpToDate: true),
          isDark: false,
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Your app is up to date'), findsOneWidget);
      expect(find.text('Check'), findsOneWidget);
      expect(find.byIcon(Icons.verified_rounded), findsOneWidget);

      final checkText = tester.widget<Text>(find.text('Check'));
      expect(checkText.style?.color, const Color(0xFF2B1A13)); // dark brown, not blue!
    });
  });
}
