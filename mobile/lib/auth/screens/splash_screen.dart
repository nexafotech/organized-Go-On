import '../../hod/screens/hod_dashboard_screen.dart';
import '../../principal/screens/principal_dashboard_screen.dart';
import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import '../../core/network/server_connectivity.dart';
import '../../models/user_model.dart';
import '../../services/auth_service.dart';
import '../../services/notification_service.dart';
import '../../services/app_update_service.dart';
import '../../widgets/update/app_update_dialog.dart';
import '../../student/screens/student_dashboard_screen.dart';
import '../../faculty/screens/faculty_dashboard_screen.dart';
import '../../admin/screens/admin_student_face_screen.dart';
import '../../widgets/common/server_unreachable_view.dart';
import 'login_screen.dart';

class SplashScreen extends StatefulWidget {
  final int minDisplayMs;

  const SplashScreen({
    Key? key,
    this.minDisplayMs = 0,
  }) : super(key: key);

  @override
  State<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends State<SplashScreen> {
  bool _hasNavigated = false;
  bool _isServerUnreachable = false;
  bool _isCheckingConnection = false;
  Timer? _displayTimer;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _checkAuthentication();
    });
  }

  @override
  void dispose() {
    _displayTimer?.cancel();
    super.dispose();
  }

  Future<void> _checkAuthentication() async {
    if (_hasNavigated) return;

    // Check for mandatory updates first before proceeding into dashboards
    try {
      final updateInfo = await AppUpdateService.checkForUpdate();
      if (updateInfo != null && updateInfo.updateAvailable && updateInfo.isMandatory && mounted) {
        await AppUpdateDialog.show(context, updateInfo);
      }
    } catch (_) {
      // Continue startup if update check encounters network or config error
    }

    final authService = Provider.of<AuthService>(context, listen: false);

    UserModel? user;
    try {
      user = await authService.restoreSession();
    } catch (_) {
      user = null;
    }

    if (!mounted) return;

    if (widget.minDisplayMs > 0 && !_isServerUnreachable) {
      _displayTimer?.cancel();
      _displayTimer = Timer(Duration(milliseconds: widget.minDisplayMs), () {
        if (!mounted) return;
        _onAuthResolved(user, authService);
      });
    } else {
      _onAuthResolved(user, authService);
    }
  }

  Future<void> _onAuthResolved(UserModel? user, AuthService authService) async {
    if (_hasNavigated || !mounted) return;

    if (user != null) {
      _navigateSafely(user);
    } else {
      final hasToken = await authService.hasStoredToken();
      if (hasToken && authService.isNetworkError) {
        if (!mounted) return;
        setState(() {
          _isServerUnreachable = true;
        });
      } else {
        _navigateSafely(null);
      }
    }
  }

  Future<void> _retryConnection() async {
    if (_isCheckingConnection) return;
    setState(() {
      _isCheckingConnection = true;
    });

    final connectivity = ServerConnectivityService();
    final result = await connectivity.checkConnectivity();

    if (!mounted) return;

    if (result.isReachable) {
      setState(() {
        _isServerUnreachable = false;
        _isCheckingConnection = false;
      });
      await _checkAuthentication();
    } else {
      setState(() {
        _isCheckingConnection = false;
      });
    }
  }

  void _navigateSafely(UserModel? user) {
    if (_hasNavigated || !mounted) return;
    _hasNavigated = true;

    Widget destination;
    if (user == null) {
      destination = const LoginScreen();
    } else if (user.isStudent) {
      destination = const StudentDashboardScreen();
    } else if (user.isPrincipal) {
      destination = const PrincipalDashboardScreen();
    } else if (user.isHod) {
      destination = const HodDashboardScreen();
    } else if (user.isAdmin) {
      destination = const AdminStudentFaceScreen();
    } else if (user.isFaculty) {
      destination = const FacultyDashboardScreen();
    } else {
      destination = const LoginScreen();
    }

    Navigator.of(context).pushReplacement(
      PageRouteBuilder(
        pageBuilder: (_, __, ___) => destination,
        transitionsBuilder: (_, animation, __, child) {
          return FadeTransition(opacity: animation, child: child);
        },
        transitionDuration: const Duration(milliseconds: 200),
      ),
    ).then((_) {
      NotificationService().setAppReadyForNavigation(true);
      NotificationService().dispatchPendingDeepLink();
    });
  }

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final backgroundColor = isDark ? const Color(0xFF04050A) : Colors.white;

    if (_isServerUnreachable) {
      return AnnotatedRegion<SystemUiOverlayStyle>(
        value: SystemUiOverlayStyle(
          statusBarColor: Colors.transparent,
          statusBarIconBrightness: isDark ? Brightness.light : Brightness.dark,
          systemNavigationBarColor: backgroundColor,
          systemNavigationBarIconBrightness:
              isDark ? Brightness.light : Brightness.dark,
        ),
        child: ServerConnectionFailureView(
          title: 'Unable to Connect',
          message: "We're temporarily unable to connect. Please try again shortly.",
          retryButtonText: 'Retry',
          backToLoginText: 'Back to Login',
          isRetrying: _isCheckingConnection,
          onRetry: _retryConnection,
          onSignInAgain: () => _navigateSafely(null),
        ),
      );
    }

    return AnnotatedRegion<SystemUiOverlayStyle>(
      value: SystemUiOverlayStyle(
        statusBarColor: Colors.transparent,
        statusBarIconBrightness: isDark ? Brightness.light : Brightness.dark,
        systemNavigationBarColor: backgroundColor,
        systemNavigationBarIconBrightness:
            isDark ? Brightness.light : Brightness.dark,
      ),
      child: Scaffold(
        backgroundColor: backgroundColor,
        body: SizedBox.expand(
          child: SafeArea(
            child: Image.asset(
              isDark
                  ? 'assets/branding/go_on_splash_dark.png'
                  : 'assets/branding/go_on_splash.png',
              fit: BoxFit.contain,
              filterQuality: FilterQuality.high,
              errorBuilder: (context, error, stackTrace) {
                return Center(
                  child: Image.asset(
                    'assets/branding/go_on_logo.png',
                    width: 140,
                    height: 140,
                    fit: BoxFit.contain,
                  ),
                );
              },
            ),
          ),
        ),
      ),
    );
  }
}
