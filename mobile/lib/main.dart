import 'core/services/automation_service.dart';
import 'dart:async';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:provider/provider.dart';
import 'core/theme/app_theme.dart';
import 'core/theme/theme_service.dart';
import 'services/auth_service.dart';
import 'services/student_service.dart';
import 'services/faculty_service.dart';
import 'services/biometric_enrollment_service.dart';
import 'services/admin_service.dart';
import 'services/hod_service.dart';
import 'services/principal_service.dart';
import 'services/notification_service.dart';
import 'services/app_version_service.dart';
import 'services/sync_service.dart';
import 'core/storage/app_preferences.dart';
import 'auth/screens/splash_screen.dart';
import 'auth/screens/login_screen.dart';
import 'widgets/widgets.dart';
import 'core/notifications/web_push_bridge.dart';
import 'core/config/api_config.dart';
import 'core/network/certificate_pinning.dart';
import 'faculty/screens/faculty_notification_history_screen.dart';

final GlobalKey<NavigatorState> appNavigatorKey = GlobalKey<NavigatorState>();

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  if (!kIsWeb && kReleaseMode && ApiConfig.environment == 'production') {
    CertificatePinningConfig.fromEnvironment().assertReleasePinsValid();
  }
  FlutterError.onError = (FlutterErrorDetails details) {
    FlutterError.presentError(details);
    debugPrint('FLUTTER_ERROR_EX: ${details.exceptionAsString()}');
    debugPrint('FLUTTER_ERROR_CONTEXT: ${details.context}');
    debugPrint('FLUTTER_ERROR_STACK: ${details.stack}');
  };

  // Restore saved theme preference before first frame to eliminate theme flash.
  // Default strictly to light theme on fresh installs or missing storage.
  final prefs = AppPreferencesService();
  ThemeMode initialThemeMode = ThemeMode.light;
  try {
    final savedTheme = await prefs.getThemeMode();
    if (savedTheme == 'dark') {
      initialThemeMode = ThemeMode.dark;
    } else {
      initialThemeMode = ThemeMode.light;
    }
  } catch (_) {
    initialThemeMode = ThemeMode.light;
  }

  // Clear any legacy pre-production custom backend overrides
  await prefs.purgeLegacyBackendOverrides();

  // SEC-007 / Pass 8: Purge ALL legacy plaintext token/backup keys from SharedPreferences
  // (and localStorage on Web) BEFORE any API call runs.
  await prefs.purgeLegacyPlaintextTokens();

  final authService = AuthService();
  await AppVersionService.init();

  // Pre-initialize Firebase and background messaging handler early for Android background isolate
  if (!kIsWeb) {
    try {
      await Firebase.initializeApp();
      FirebaseMessaging.onBackgroundMessage(firebaseMessagingBackgroundHandler);
    } catch (e) {
      debugPrint('[Go-On Notifications] Firebase pre-init note: $e');
    }
  }

  Widget initialScreen = const SplashScreen(minDisplayMs: 0);
  if (kIsWeb) {
    try {
      final uri = Uri.base;
      final viewParam = uri.queryParameters['view'];
      final themeParam = uri.queryParameters['theme'];
      if (themeParam == 'dark') {
        initialThemeMode = ThemeMode.dark;
      } else if (themeParam == 'light') {
        initialThemeMode = ThemeMode.light;
      }
      if (viewParam == 'login' || uri.queryParameters.containsKey('login')) {
        initialScreen = const LoginScreen();
      } else if (viewParam == 'notifications') {
        initialScreen = const FacultyNotificationHistoryScreen();
      } else if (viewParam == 'web_push_dialog') {
        initialScreen = const Scaffold(
          backgroundColor: Color(0xFF1E1612),
          body: Center(
            child: WebPushPermissionDialog(),
          ),
        );
      }
    } catch (_) {}
  }

  // Open the application immediately without artificial startup delay
  runApp(AttendanceMarkerApp(
    initialThemeMode: initialThemeMode,
    authService: authService,
    initialScreen: initialScreen,
  ));

  AuthService.onSessionExpiredNavigate = () {
    final nav = appNavigatorKey.currentState;
    if (nav != null) {
      nav.pushAndRemoveUntil(
        MaterialPageRoute(builder: (_) => const LoginScreen()),
        (route) => false,
      );
    }
  };

  // Initialize notification channels and push services asynchronously in the background
  // to avoid blocking Flutter engine startup and first-frame painting.
  NotificationService().setNavigatorKey(appNavigatorKey);
  AutomationService.init(appNavigatorKey);
  if (kIsWeb) {
    try {
      final uri = Uri.base;
      String? deepRoute = uri.queryParameters['route'];
      if ((deepRoute == null || deepRoute.isEmpty) && uri.fragment.isNotEmpty) {
        final cleanedFrag = uri.fragment.replaceFirst(RegExp(r'^/+'), '');
        if (cleanedFrag.isNotEmpty && cleanedFrag != 'login') {
          deepRoute = cleanedFrag;
        }
      }
      if (deepRoute != null && deepRoute.trim().isNotEmpty) {
        final deepData = <String, dynamic>{
          'route': deepRoute.trim().replaceFirst(RegExp(r'^/+'), ''),
          if (uri.queryParameters['notification_id'] != null)
            'notification_id': uri.queryParameters['notification_id'],
          if (uri.queryParameters['date'] != null)
            'date': uri.queryParameters['date'],
        };
        NotificationService().navigateForData(deepData);
      }
    } catch (_) {}

    WebPushBridge.registerNavigationHandler((data) {
      debugPrint('[GoOnWebPush] Navigation event received in Flutter: $data');
      final rawInner = data['notificationData'] is Map &&
              data['notificationData']['raw'] is Map
          ? Map<String, dynamic>.from(data['notificationData']['raw'] as Map)
          : (data['data'] is Map
              ? Map<String, dynamic>.from(data['data'] as Map)
              : <String, dynamic>{});
      final route = data['route'] ?? rawInner['route'];
      if (route != null) {
        rawInner['route'] = route;
      }
      NotificationService().navigateForData(rawInner);
    });
  }
  unawaited(NotificationService().initialize().catchError((e) {
    debugPrint('[Go-On Notifications] Background init note: $e');
  }));
}

class AttendanceMarkerApp extends StatelessWidget {
  final ThemeMode initialThemeMode;
  final AuthService? authService;
  final Widget? initialScreen;

  const AttendanceMarkerApp({
    Key? key,
    this.initialThemeMode = ThemeMode.light,
    this.authService,
    this.initialScreen,
  }) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider<ThemeService>(
          create: (_) => ThemeService(initialThemeMode: initialThemeMode),
        ),
        ChangeNotifierProvider<AuthService>.value(
          value: authService ?? AuthService(),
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
        ChangeNotifierProvider<HodService>(
          create: (_) => HodService(),
        ),
        ChangeNotifierProvider<PrincipalService>(
          create: (_) => PrincipalService(),
        ),
        ChangeNotifierProvider<NotificationService>.value(
          value: NotificationService(),
        ),
        ChangeNotifierProvider<SyncService>.value(
          value: SyncService(),
        ),
      ],
      child: Consumer<ThemeService>(
        builder: (context, themeService, _) {
          final isDark = themeService.isDarkMode;

          // Automatically start cross-panel synchronization heartbeat
          WidgetsBinding.instance.addPostFrameCallback((_) {
            try {
              final sync = Provider.of<SyncService>(context, listen: false);
              sync.start(
                authService: Provider.of<AuthService>(context, listen: false),
                hodService: Provider.of<HodService>(context, listen: false),
                principalService: Provider.of<PrincipalService>(context, listen: false),
                facultyService: Provider.of<FacultyService>(context, listen: false),
                studentService: Provider.of<StudentService>(context, listen: false),
                adminService: Provider.of<AdminService>(context, listen: false),
                notificationService: Provider.of<NotificationService>(context, listen: false),
              );
            } catch (e) {
              debugPrint('[Go-On Sync] PostFrame init note: ');
            }
          });

          return MaterialApp(
            title: 'Go-On',
            navigatorKey: appNavigatorKey,
            debugShowCheckedModeBanner: false,
            color:
                isDark ? AppColors.dark.background : AppColors.light.background,
            themeAnimationDuration: Duration.zero,
            theme: AppTheme.lightTheme,
            darkTheme: AppTheme.darkTheme,
            themeMode: themeService.themeMode,
            home: initialScreen ?? const SplashScreen(),
          );
        },
      ),
    );
  }
}
