import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:attendance_marker_mobile/core/theme/app_theme.dart';
import 'package:attendance_marker_mobile/models/app_update_model.dart';
import 'package:attendance_marker_mobile/services/app_update_service.dart';
import 'package:attendance_marker_mobile/services/app_version_service.dart';
import 'package:attendance_marker_mobile/widgets/update/app_update_banner.dart';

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
    AppVersionService.reset();
  });

  tearDown(() {
    AppUpdateService.resetMocks();
    AppVersionService.reset();
  });

  group('AppUpdateBanner 30-Second Auto-Dismissal Acceptance Tests', () {
    testWidgets('1 & 2 & 3: Displays banner immediately, remains for 30s, disappears after 30s + exit animation',
        (tester) async {
      AppUpdateService.mockUpdateCheckResult = const AppUpdateInfo(
        updateAvailable: false,
        versionName: '2.1.8',
        versionCode: 18,
      );

      await tester.pumpWidget(
        wrapWithTheme(
          const AppUpdateBanner(
            autoDismissDuration: Duration(seconds: 30),
            animationDuration: Duration(milliseconds: 250),
          ),
        ),
      );
      await tester.pump();

      // 1. Successful check displays banner immediately
      expect(find.text('Your app is up to date'), findsOneWidget);
      expect(find.text('Check'), findsOneWidget);
      expect(find.byIcon(Icons.verified_rounded), findsOneWidget);

      // 2. Remains visible at 29 seconds
      await tester.pump(const Duration(seconds: 29));
      expect(find.text('Your app is up to date'), findsOneWidget);

      // 3. At 30 seconds, timer fires and exit animation begins
      await tester.pump(const Duration(seconds: 1));
      expect(find.text('Your app is up to date'), findsOneWidget); // fading out

      // Advance through the 250ms exit animation
      await tester.pump(const Duration(milliseconds: 300));
      await tester.pumpAndSettle();

      // Banner is removed from the widget tree
      expect(find.text('Your app is up to date'), findsNothing);
      expect(find.text('Check'), findsNothing);
      expect(find.byIcon(Icons.verified_rounded), findsNothing);
    });

    testWidgets('4: Dashboard content moves into freed space correctly after dismissal',
        (tester) async {
      AppUpdateService.mockUpdateCheckResult = const AppUpdateInfo(
        updateAvailable: false,
        versionName: '2.1.8',
      );

      const contentKey = ValueKey('dashboard_content');

      await tester.pumpWidget(
        wrapWithTheme(
          Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: const [
              AppUpdateBanner(
                margin: EdgeInsets.only(bottom: 16),
                autoDismissDuration: Duration(seconds: 30),
                animationDuration: Duration(milliseconds: 250),
              ),
              Text('Dashboard Content', key: contentKey),
            ],
          ),
        ),
      );
      await tester.pump();

      final initialTop = tester.getTopLeft(find.byKey(contentKey)).dy;

      // Advance past 30 seconds plus animation
      await tester.pump(const Duration(seconds: 30));
      await tester.pump(const Duration(milliseconds: 300));
      await tester.pumpAndSettle();

      final finalTop = tester.getTopLeft(find.byKey(contentKey)).dy;

      // Content moved up into the space previously occupied by the banner
      expect(finalTop, lessThan(initialTop));
      expect(find.text('Your app is up to date'), findsNothing);
    });

    testWidgets('5 & 8: Tapping Check resets dismissal timer and prevents duplicate timers',
        (tester) async {
      AppUpdateService.mockUpdateCheckResult = const AppUpdateInfo(
        updateAvailable: false,
        versionName: '2.1.8',
      );

      await tester.pumpWidget(
        wrapWithTheme(
          const AppUpdateBanner(
            autoDismissDuration: Duration(seconds: 30),
            animationDuration: Duration(milliseconds: 250),
          ),
        ),
      );
      await tester.pump();

      expect(find.text('Your app is up to date'), findsOneWidget);

      // Advance 20 seconds (10 seconds remaining on original timer)
      await tester.pump(const Duration(seconds: 20));
      expect(find.text('Your app is up to date'), findsOneWidget);

      // User taps Check button at t = 20s
      await tester.tap(find.text('Check'));
      await tester.pump(); // starts check and resets timer
      await tester.pumpAndSettle();

      // At t = 35s (15s after tap, but 5s after the original 30s would have expired)
      await tester.pump(const Duration(seconds: 15));
      // Banner must STILL be visible because timer was reset to a fresh 30s!
      expect(find.text('Your app is up to date'), findsOneWidget);

      // Advance remaining 16 seconds (total 31s after tap)
      await tester.pump(const Duration(seconds: 16));
      await tester.pumpAndSettle();

      // Now dismissed
      expect(find.text('Your app is up to date'), findsNothing);
    });

    testWidgets('6: Failed version check does NOT show a false success state',
        (tester) async {
      AppUpdateService.mockCheckThrows = true;

      await tester.pumpWidget(
        wrapWithTheme(
          const AppUpdateBanner(),
        ),
      );
      await tester.pumpAndSettle();

      // Failed check must never display "Your app is up to date"
      expect(find.text('Your app is up to date'), findsNothing);
      expect(find.text('Check'), findsNothing);
    });

    testWidgets('7: An available update is NOT dismissed as if it were a success message',
        (tester) async {
      AppUpdateService.mockUpdateCheckResult = const AppUpdateInfo(
        updateAvailable: true,
        versionName: '2.3.0',
        versionCode: 50,
        releaseNotes: 'Critical security and speed enhancements.',
      );

      await tester.pumpWidget(
        wrapWithTheme(
          const AppUpdateBanner(
            autoDismissDuration: Duration(seconds: 30),
          ),
        ),
      );
      await tester.pump();

      expect(find.text('Update Available: v2.3.0'), findsOneWidget);
      expect(find.text('Update'), findsOneWidget);

      // Advance by 60 seconds (well past the 30s auto-dismissal threshold)
      await tester.pump(const Duration(seconds: 60));
      await tester.pumpAndSettle();

      // Update available banner remains permanently visible until acted upon
      expect(find.text('Update Available: v2.3.0'), findsOneWidget);
      expect(find.text('Update'), findsOneWidget);
    });

    testWidgets('9: Disposing the widget before dismissal does not produce timer exceptions',
        (tester) async {
      AppUpdateService.mockUpdateCheckResult = const AppUpdateInfo(
        updateAvailable: false,
        versionName: '2.1.8',
      );

      await tester.pumpWidget(
        wrapWithTheme(
          const AppUpdateBanner(
            autoDismissDuration: Duration(seconds: 30),
          ),
        ),
      );
      await tester.pump();

      expect(find.text('Your app is up to date'), findsOneWidget);

      // Advance partially to 10 seconds
      await tester.pump(const Duration(seconds: 10));

      // Navigate away / replace with another widget
      await tester.pumpWidget(
        wrapWithTheme(
          const Text('Another Screen'),
        ),
      );
      await tester.pumpAndSettle();

      // Advance past the 30 seconds
      await tester.pump(const Duration(seconds: 30));
      await tester.pumpAndSettle();

      expect(find.text('Another Screen'), findsOneWidget);
      // No unhandled timer exceptions or leaks occur
    });

    testWidgets('10a: Student dashboard banner setup auto-dismisses after 30s',
        (tester) async {
      AppUpdateService.mockUpdateCheckResult = const AppUpdateInfo(
        updateAvailable: false,
        versionName: '2.1.8',
      );

      await tester.pumpWidget(
        wrapWithTheme(
          const AppUpdateBanner(
            key: ValueKey('student_dashboard_banner'),
            margin: EdgeInsets.only(bottom: 16),
            autoDismissDuration: Duration(seconds: 30),
          ),
        ),
      );
      await tester.pump();
      expect(find.text('Your app is up to date'), findsOneWidget);

      await tester.pump(const Duration(seconds: 31));
      await tester.pumpAndSettle();
      expect(find.text('Your app is up to date'), findsNothing);
    });

    testWidgets('10b: Faculty dashboard banner setup auto-dismisses after 30s',
        (tester) async {
      AppUpdateService.mockUpdateCheckResult = const AppUpdateInfo(
        updateAvailable: false,
        versionName: '2.1.8',
      );

      await tester.pumpWidget(
        wrapWithTheme(
          const AppUpdateBanner(
            key: ValueKey('faculty_dashboard_banner'),
            margin: EdgeInsets.only(bottom: 16),
            autoDismissDuration: Duration(seconds: 30),
          ),
        ),
      );
      await tester.pump();
      expect(find.text('Your app is up to date'), findsOneWidget);

      await tester.pump(const Duration(seconds: 31));
      await tester.pumpAndSettle();
      expect(find.text('Your app is up to date'), findsNothing);
    });
  });
}
