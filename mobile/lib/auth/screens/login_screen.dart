import '../../models/user_model.dart';
import '../../hod/screens/hod_dashboard_screen.dart';
import '../../principal/screens/principal_dashboard_screen.dart';
import 'dart:async';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/storage/app_preferences.dart';
import '../../core/theme/app_theme.dart';
import '../../services/auth_service.dart';
import '../../services/notification_service.dart';
import '../../student/screens/student_dashboard_screen.dart';
import '../../faculty/screens/faculty_dashboard_screen.dart';
import '../../admin/screens/admin_student_face_screen.dart';
import '../../widgets/widgets.dart';
import '../../core/network/api_client.dart';
import '../../services/app_update_service.dart';


/// Connection health status for live indicator pill
enum BackendHealthState {
  connected,
  connecting,
  disconnected,
}

/// Custom painter that creates the fluid organic background waves and floating warm
/// beige circles seen in the Go-On design system reference.
class GoOnOrganicBackgroundPainter extends CustomPainter {
  final bool isDark;

  const GoOnOrganicBackgroundPainter({required this.isDark});

  @override
  void paint(Canvas canvas, Size size) {
    final waveColor =
        isDark ? const Color(0xFF231812) : const Color(0xFF351E13);
    final circleColor = isDark
        ? const Color(0xFF3A291E).withValues(alpha: 0.65)
        : const Color(0xFFDEC4A4).withValues(alpha: 0.85);

    final wavePaint = Paint()
      ..color = waveColor
      ..style = PaintingStyle.fill
      ..isAntiAlias = true;

    final circlePaint = Paint()
      ..color = circleColor
      ..style = PaintingStyle.fill
      ..isAntiAlias = true;

    // Top-left organic wave (on desktop viewports >= 768px, stays in corner margin)
    if (size.width >= 960) {
      final topPath = Path();
      topPath.moveTo(0, 0);
      topPath.lineTo(size.width * 0.28, 0);
      topPath.cubicTo(
        size.width * 0.22,
        size.height * 0.14,
        size.width * 0.10,
        size.height * 0.22,
        size.width * 0.06,
        size.height * 0.35,
      );
      topPath.cubicTo(
        size.width * 0.03,
        size.height * 0.42,
        0,
        size.height * 0.48,
        0,
        size.height * 0.50,
      );
      topPath.close();
      canvas.drawPath(topPath, wavePaint);

      // Top-left floating circles
      canvas.drawCircle(
        Offset(size.width * 0.045, size.height * 0.25),
        10,
        circlePaint,
      );
      canvas.drawCircle(
        Offset(size.width * 0.46, size.height * 0.16),
        16,
        circlePaint,
      );
    }

    // Bottom sweeping organic wave (confined strictly to the lower canvas)
    final bottomPath = Path();
    bottomPath.moveTo(0, size.height);
    bottomPath.lineTo(0, size.height * 0.82);
    bottomPath.cubicTo(
      size.width * 0.08,
      size.height * 0.77,
      size.width * 0.16,
      size.height * 0.88,
      size.width * 0.28,
      size.height * 0.92,
    );
    bottomPath.cubicTo(
      size.width * 0.42,
      size.height * 0.96,
      size.width * 0.58,
      size.height * 0.86,
      size.width * 0.72,
      size.height * 0.88,
    );
    bottomPath.cubicTo(
      size.width * 0.86,
      size.height * 0.90,
      size.width * 0.94,
      size.height * 0.82,
      size.width,
      size.height * 0.80,
    );
    bottomPath.lineTo(size.width, size.height);
    bottomPath.close();
    canvas.drawPath(bottomPath, wavePaint);

    // Floating warm tan/beige decorative accent circles
    // Confined strictly to lower/mid canvas to guarantee 0% collision with header & logo
    // Mid-right accent circle
    canvas.drawCircle(
      Offset(size.width * 0.92, size.height * 0.55),
      size.width > 600 ? 14 : 9,
      circlePaint,
    );
    // Bottom-left bubble
    canvas.drawCircle(
      Offset(size.width * 0.11, size.height * 0.94),
      size.width > 600 ? 20 : 12,
      circlePaint,
    );
    // Bottom right-center circle
    canvas.drawCircle(
      Offset(size.width * 0.60, size.height * 0.91),
      size.width > 600 ? 18 : 12,
      circlePaint,
    );
    // Far bottom-right dot
    canvas.drawCircle(
      Offset(size.width * 0.92, size.height * 0.90),
      size.width > 600 ? 14 : 10,
      circlePaint,
    );
  }

  @override
  bool shouldRepaint(covariant GoOnOrganicBackgroundPainter oldDelegate) =>
      oldDelegate.isDark != isDark;
}

class LoginScreen extends StatefulWidget {
  final BackendHealthState? initialHealthState;

  const LoginScreen({
    Key? key,
    this.initialHealthState,
  }) : super(key: key);

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final AppPreferencesService _prefsService = AppPreferencesService();

  final _identifierController = TextEditingController();
  final _passwordController = TextEditingController();
  final _formKey = GlobalKey<FormState>();

  bool _isPasswordVisible = false;
  bool _keepMeSignedIn = true;
  String? _localErrorMessage;

  late BackendHealthState _backendHealth;
  BackendHealthState get backendHealth => _backendHealth;

  @override
  void initState() {
    super.initState();
    final isTest =
        WidgetsBinding.instance.runtimeType.toString().contains('Test');
    _backendHealth = widget.initialHealthState ??
        (isTest ? BackendHealthState.connected : BackendHealthState.connecting);

    _loadSavedPreferences();
    _checkServerHealthBackground();
  }

  Future<void> _loadSavedPreferences() async {
    final keep = await _prefsService.getKeepMeSignedIn();
    if (mounted) {
      setState(() {
        _keepMeSignedIn = keep;
      });
    }
  }

  Future<void> _checkServerHealthBackground() async {
    try {
      final result = await ServerConnectivityService().checkConnectivity();
      if (!mounted) return;
      setState(() {
        if (result.isReachable && result.status == ServerConnectionStatus.connected) {
          _backendHealth = BackendHealthState.connected;
          _checkAppUpdateSilently();
        } else {
          _backendHealth = BackendHealthState.disconnected;
        }
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _backendHealth = BackendHealthState.disconnected;
      });
    }
  }

  void _navigateToDashboard(UserModel user) {
    if (user.isPrincipal) {
      Navigator.of(context).pushReplacement(
        MaterialPageRoute(builder: (_) => const PrincipalDashboardScreen()),
      );
    } else if (user.isHod) {
      Navigator.of(context).pushReplacement(
        MaterialPageRoute(builder: (_) => const HodDashboardScreen()),
      );
    } else if (user.isAdmin) {
      Navigator.of(context).pushReplacement(
        MaterialPageRoute(builder: (_) => const AdminStudentFaceScreen()),
      );
    } else if (user.isFaculty) {
      Navigator.of(context).pushReplacement(
        MaterialPageRoute(builder: (_) => const FacultyDashboardScreen()),
      );
    } else {
      Navigator.of(context).pushReplacement(
        MaterialPageRoute(builder: (_) => const StudentDashboardScreen()),
      );
    }
  }

  Future<void> _checkAppUpdateSilently() async {
    if (AppUpdateService.isDismissedForSession) return;
    try {
      final info = await AppUpdateService.checkForUpdate();
      if (info != null && info.updateAvailable && mounted) {
        AppUpdateDialog.show(context, info);
      }
    } catch (_) {}
  }

  @override
  void dispose() {
    _identifierController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  Future<void> _handleSignIn() async {
    final authService = Provider.of<AuthService>(context, listen: false);
    if (authService.isLoading) return;
    if (!_formKey.currentState!.validate()) return;

    setState(() => _localErrorMessage = null);
    authService.clearErrorMessage();

    try {
      final user = await authService.login(
        _identifierController.text.trim(),
        _passwordController.text,
      );

      if (!mounted) return;
      await _prefsService.saveKeepMeSignedIn(_keepMeSignedIn);

      if (user != null) {
        NotificationService().setAppReadyForNavigation(true);
        NotificationService().dispatchPendingDeepLink();
        _navigateToDashboard(user);
      }
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() {
        if (e.statusCode == 0) {
          _backendHealth = BackendHealthState.disconnected;
          _localErrorMessage = kTemporarilyUnavailableMessage;
        } else {
          _localErrorMessage = authService.errorMessage ?? e.message;
        }
      });
      if (e.statusCode == 0) {
        _checkServerHealthBackground();
      }
    } catch (_) {
      if (!mounted) return;
      setState(() {
        if (authService.isNetworkError) {
          _backendHealth = BackendHealthState.disconnected;
          _localErrorMessage = kTemporarilyUnavailableMessage;
        } else {
          _localErrorMessage = authService.errorMessage ??
              kTemporarilyUnavailableMessage;
        }
      });
      _checkServerHealthBackground();
    }
  }

  void _showAdminContactDialog() {
    final colors = context.colors;
    final typography = context.typography;

    showDialog(
      context: context,
      useRootNavigator: true,
      builder: (ctx) => AlertDialog(
        backgroundColor: colors.surfaceElevated,
        shape: RoundedRectangleBorder(
          borderRadius: AppRadius.dialogBorder,
          side: BorderSide(color: colors.glassBorderStrong),
        ),
        title: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(8),
              decoration: BoxDecoration(
                color: colors.heroChip,
                borderRadius: AppRadius.smallBorder,
              ),
              child: Icon(Icons.support_agent_rounded,
                  color: colors.primary, size: 22),
            ),
            const SizedBox(width: AppSpacing.sm),
            Expanded(
              child: Text(
                'College Account Support',
                style: typography.titleMedium.copyWith(
                  fontSize: 17,
                  fontWeight: FontWeight.bold,
                  color: colors.textPrimary,
                ),
              ),
            ),
          ],
        ),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Accounts in Go-On are provisioned by your college administration.',
                style: typography.bodyMedium.copyWith(
                  color: colors.textPrimary,
                  fontWeight: FontWeight.w600,
                ),
              ),
              const SizedBox(height: 12),
              _buildSupportCard(
                icon: Icons.school_rounded,
                title: 'Student Accounts',
                desc:
                    'Use your official Register Number (e.g. 23CY001) and assigned password. If you cannot sign in or need password recovery, please contact your Class Adviser or Department Head.',
                colors: colors,
              ),
              const SizedBox(height: 10),
              _buildSupportCard(
                icon: Icons.badge_rounded,
                title: 'Faculty & Staff Accounts',
                desc:
                    'Use your Employee ID or faculty username. For credential resets or department reassignments, contact the College IT Administrator or Exam Cell.',
                colors: colors,
              ),
            ],
          ),
        ),
        actions: [
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: colors.primary,
              foregroundColor: colors.onPrimary,
              shape: RoundedRectangleBorder(borderRadius: AppRadius.pillBorder),
            ),
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Understood',
                style: TextStyle(fontWeight: FontWeight.bold)),
          ),
        ],
      ),
    );
  }

  Widget _buildSupportCard({
    required IconData icon,
    required String title,
    required String desc,
    required AppColors colors,
  }) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: colors.surfaceMuted.withValues(alpha: 0.5),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: colors.border.withValues(alpha: 0.6)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 20, color: colors.accent),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: const TextStyle(
                      fontWeight: FontWeight.bold, fontSize: 13),
                ),
                const SizedBox(height: 3),
                Text(
                  desc,
                  style: TextStyle(
                      fontSize: 11.5,
                      color: colors.textSecondary,
                      height: 1.35),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    final typography = context.typography;
    final authService = Provider.of<AuthService>(context);
    final displayedError = _localErrorMessage ?? authService.errorMessage;

    return Scaffold(
      backgroundColor:
          colors.isDark ? const Color(0xFF191310) : const Color(0xFFFAF6ED),
      body: Stack(
        children: [
          Positioned.fill(
            child: IgnorePointer(
              child: CustomPaint(
                painter: GoOnOrganicBackgroundPainter(isDark: colors.isDark),
              ),
            ),
          ),
          SafeArea(
            child: LayoutBuilder(
              builder: (context, constraints) {
                if (constraints.maxWidth >= 768) {
                  return _buildDesktopLayout(
                      context, colors, typography, authService, displayedError);
                } else {
                  return _buildMobileLayout(
                      context, colors, typography, authService, displayedError);
                }
              },
            ),
          ),
        ],
      ),
    );
  }

  // ─────────────────────────────────────────────────────────────────────────
  // MOBILE / TABLET LAYOUT (< 768px)
  // ─────────────────────────────────────────────────────────────────────────
  Widget _buildMobileLayout(
    BuildContext context,
    AppColors colors,
    AppTypography typography,
    AuthService authService,
    String? displayedError,
  ) {
    final isDark = colors.isDark;

    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 440),
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: 16.0, vertical: 10.0),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              _buildTopUtilityRow(context, colors),
              const SizedBox(height: 14),
              _buildIllustrationBanner(context, colors, height: 180),
              const SizedBox(height: 16),
              _buildWelcomeHeader(context, colors, typography,
                  isLeftAligned: false),
              const SizedBox(height: 16),
              Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
                decoration: BoxDecoration(
                  color: isDark
                      ? const Color(0xFF221A16)
                      : const Color(0xFFFFFDF9),
                  borderRadius: BorderRadius.circular(24),
                  border: Border.all(
                    color: isDark
                        ? const Color(0xFF382A22)
                        : const Color(0xFFF0E5D8),
                    width: 1.0,
                  ),
                  boxShadow: [
                    BoxShadow(
                      color: const Color(0xFF351E13)
                          .withValues(alpha: isDark ? 0.3 : 0.07),
                      blurRadius: 24,
                      offset: const Offset(0, 8),
                    ),
                  ],
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    _buildFeedbackBanners(colors, authService, displayedError),
                    _buildSharedForm(colors, authService),
                    const SizedBox(height: 16),
                    Divider(
                      height: 1,
                      color: isDark
                          ? const Color(0xFF382A22)
                          : const Color(0xFFF0E5D8),
                    ),
                    const SizedBox(height: 14),
                    _buildAdminSupportFooter(colors, typography),
                  ],
                ),
              ),
              const SizedBox(height: 16),
            ],
          ),
        ),
      ),
    );
  }

  // ─────────────────────────────────────────────────────────────────────────
  // DESKTOP / LAPTOP LAYOUT (>= 768px)
  // ─────────────────────────────────────────────────────────────────────────
  Widget _buildDesktopLayout(
    BuildContext context,
    AppColors colors,
    AppTypography typography,
    AuthService authService,
    String? displayedError,
  ) {
    final isDark = colors.isDark;

    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 960),
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: 24.0, vertical: 16.0),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              // Left Column: Branding, Title, Subtitle, & Student Illustration
              Expanded(
                flex: 5,
                child: Padding(
                  padding: const EdgeInsets.only(right: 20.0),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      _buildBrandLockup(colors, isDesktop: true),
                      const SizedBox(height: 14),
                      _buildWelcomeHeader(context, colors, typography,
                          isLeftAligned: true, isDesktop: true),
                      const SizedBox(height: 14),
                      _buildIllustrationBanner(context, colors, height: 195),
                    ],
                  ),
                ),
              ),
              // Right Column: Elevated Cream Card
              Expanded(
                flex: 5,
                child: Container(
                  constraints: const BoxConstraints(maxWidth: 440),
                  padding:
                      const EdgeInsets.symmetric(horizontal: 24, vertical: 20),
                  decoration: BoxDecoration(
                    color: isDark
                        ? const Color(0xFF221A16)
                        : const Color(0xFFFFFDF9),
                    borderRadius: BorderRadius.circular(28),
                    border: Border.all(
                      color: isDark
                          ? const Color(0xFF382A22)
                          : const Color(0xFFF0E5D8),
                      width: 1.0,
                    ),
                    boxShadow: [
                      BoxShadow(
                        color: const Color(0xFF351E13)
                            .withValues(alpha: isDark ? 0.35 : 0.08),
                        blurRadius: 32,
                        offset: const Offset(0, 12),
                      ),
                    ],
                  ),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      _buildFeedbackBanners(
                          colors, authService, displayedError),
                      _buildSharedForm(colors, authService),
                      const SizedBox(height: 20),
                      Divider(
                        color: isDark
                            ? const Color(0xFF382A22)
                            : const Color(0xFFEFE6DA),
                        height: 1,
                      ),
                      const SizedBox(height: 16),
                      _buildAdminSupportFooter(colors, typography),
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  // ─────────────────────────────────────────────────────────────────────────
  // UI SUB-COMPONENTS
  // ─────────────────────────────────────────────────────────────────────────

  Widget _buildBrandLockup(AppColors colors, {bool isDesktop = false}) {
    final isDark = colors.isDark;
    return Container(
      padding: EdgeInsets.symmetric(
        horizontal: isDesktop ? 14 : 10,
        vertical: isDesktop ? 8 : 6,
      ),
      decoration: BoxDecoration(
        color: isDark
            ? const Color(0xFF261D18).withValues(alpha: 0.90)
            : const Color(0xFFFFFDF9).withValues(alpha: 0.92),
        borderRadius: BorderRadius.circular(isDesktop ? 22 : 18),
        border: Border.all(
          color: isDark ? const Color(0xFF3D2E24) : const Color(0xFFEADBCE),
          width: 1.0,
        ),
        boxShadow: [
          BoxShadow(
            color: const Color(0xFF351E13)
                .withValues(alpha: isDark ? 0.20 : 0.04),
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: FittedBox(
        fit: BoxFit.scaleDown,
        alignment: Alignment.centerLeft,
        child: Row(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.center,
          children: [
            GoOnLogoBadge(size: isDesktop ? 40 : 32),
            const SizedBox(width: 10),
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  GoOnBrand.name,
                  style: TextStyle(
                    fontFamily: AppTypography.fontDisplay,
                    fontSize: isDesktop ? 26 : 20,
                    fontWeight: FontWeight.w900,
                    color: isDark
                        ? const Color(0xFFFFF9F0)
                        : const Color(0xFF351E13),
                    letterSpacing: 0.3,
                  ),
                ),
                Text(
                  'College Attendance System',
                  style: TextStyle(
                    fontSize: isDesktop ? 13 : 11,
                    fontWeight: FontWeight.w500,
                    color: isDark
                        ? const Color(0xFFD9C7B8)
                        : const Color(0xFF78685C),
                    letterSpacing: 0.2,
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildTopUtilityRow(BuildContext context, AppColors colors) {
    return Align(
      alignment: Alignment.centerLeft,
      child: _buildBrandLockup(colors, isDesktop: false),
    );
  }

  Widget _buildIllustrationBanner(BuildContext context, AppColors colors,
      {double? height}) {
    final isDark = colors.isDark;
    // Standardize on the canonical campus banner across both light and dark themes
    // to preserve visual structure, composition, and brand identity.
    const bannerAsset = 'assets/branding/welcome_banner_light.jpg';

    return Container(
      height: height ?? 195,
      width: double.infinity,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(22),
        border: Border.all(
          color: isDark ? const Color(0xFF382A22) : const Color(0xFFEADBCE),
          width: 1.0,
        ),
        color: isDark ? const Color(0xFF221A16) : const Color(0xFFF7F1E3),
        boxShadow: [
          BoxShadow(
            color: isDark
                ? Colors.black.withValues(alpha: 0.35)
                : const Color(0xFF351E13).withValues(alpha: 0.06),
            blurRadius: 16,
            offset: const Offset(0, 6),
          ),
        ],
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(21),
        child: Stack(
          fit: StackFit.expand,
          children: [
            Image.asset(
              bannerAsset,
              fit: BoxFit.cover,
              alignment: Alignment.center,
              errorBuilder: (context, error, stackTrace) {
                return Container(
                  color: colors.hero,
                  child: Center(
                    child: GoOnLockup(
                      logoSize: 72,
                      fontSize: 24,
                      color: colors.onHero,
                    ),
                  ),
                );
              },
            ),
            Positioned.fill(
              child: DecoratedBox(
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    begin: Alignment.topCenter,
                    end: Alignment.bottomCenter,
                    colors: isDark
                        ? [
                            const Color(0xFF191310).withValues(alpha: 0.20),
                            Colors.transparent,
                            const Color(0xFF191310).withValues(alpha: 0.40),
                          ]
                        : [
                            Colors.white.withValues(alpha: 0.05),
                            Colors.transparent,
                            const Color(0xFF2B1A13).withValues(alpha: 0.08),
                          ],
                    stops: const [0.0, 0.45, 1.0],
                  ),
                ),
              ),
            ),
            if (isDark)
              Positioned.fill(
                child: DecoratedBox(
                  decoration: BoxDecoration(
                    color: const Color(0xFF221A16).withValues(alpha: 0.12),
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }

  Widget _buildWelcomeHeader(
      BuildContext context, AppColors colors, AppTypography typography,
      {bool isLeftAligned = false, bool isDesktop = false}) {
    final isDark = colors.isDark;

    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment:
          isLeftAligned ? CrossAxisAlignment.start : CrossAxisAlignment.center,
      children: [
        Text(
          'Welcome to Go-On',
          textAlign: isLeftAligned ? TextAlign.start : TextAlign.center,
          style: TextStyle(
            fontFamily: AppTypography.fontDisplay,
            fontSize: isDesktop ? 34 : 26,
            fontWeight: FontWeight.w900,
            color: isDark ? const Color(0xFFFFF9F0) : const Color(0xFF351E13),
            letterSpacing: -0.5,
          ),
        ),
        SizedBox(height: isDesktop ? 6 : 4),
        Text(
          'Your campus, attendance and timetable — all in one place.',
          textAlign: isLeftAligned ? TextAlign.start : TextAlign.center,
          style: TextStyle(
            fontSize: isDesktop ? 15 : 13,
            color: isDark ? const Color(0xFFD9C7B8) : const Color(0xFF78685C),
            fontWeight: FontWeight.w500,
            height: 1.35,
          ),
        ),
      ],
    );
  }

  Widget _buildFeedbackBanners(
    AppColors colors,
    AuthService authService,
    String? displayedError,
  ) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        // Session Expired Banner
        if (authService.sessionExpired) ...[
          Container(
            margin: const EdgeInsets.only(bottom: 12),
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
            decoration: BoxDecoration(
              color: colors.warningBg,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: colors.warning.withValues(alpha: 0.5)),
            ),
            child: Row(
              children: [
                Icon(Icons.warning_amber_rounded,
                    color: colors.warning, size: 18),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    'Your session has expired. Please sign in again.',
                    style: TextStyle(
                        color: colors.warning,
                        fontSize: 12,
                        fontWeight: FontWeight.w600),
                  ),
                ),
                IconButton(
                  icon: Icon(Icons.close, size: 16, color: colors.warning),
                  onPressed: () => authService.clearSessionExpired(),
                  padding: EdgeInsets.zero,
                  constraints: const BoxConstraints(),
                ),
              ],
            ),
          ),
        ],

        // Error State Banner
        if (displayedError != null && !authService.sessionExpired) ...[
          Container(
            margin: const EdgeInsets.only(bottom: 12),
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
            decoration: BoxDecoration(
              color: colors.errorBg,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: colors.error.withValues(alpha: 0.5)),
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(Icons.error_outline, color: colors.error, size: 18),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    displayedError,
                    style: TextStyle(
                        color: colors.error,
                        fontSize: 12,
                        fontWeight: FontWeight.w500),
                  ),
                ),
                if (displayedError == kTemporarilyUnavailableMessage &&
                    !authService.isLoading)
                  TextButton(
                    onPressed: _handleSignIn,
                    style: TextButton.styleFrom(
                      padding: const EdgeInsets.symmetric(horizontal: 8),
                      minimumSize: const Size(0, 24),
                      tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                      foregroundColor: colors.error,
                    ),
                    child: const Text(
                      'Retry',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                IconButton(
                  icon: Icon(Icons.close, size: 16, color: colors.error),
                  onPressed: () {
                    setState(() => _localErrorMessage = null);
                    authService.clearErrorMessage();
                  },
                  padding: EdgeInsets.zero,
                  constraints: const BoxConstraints(),
                ),
              ],
            ),
          ),
        ],
      ],
    );
  }

  Widget _buildSharedForm(AppColors colors, AuthService authService) {
    final isDark = colors.isDark;

    return Form(
      key: _formKey,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          TextFormField(
            key: const Key('login_identifier_field'),
            controller: _identifierController,
            enabled: !authService.isLoading,
            keyboardType: TextInputType.text,
            textCapitalization: TextCapitalization.none,
            cursorColor: isDark ? const Color(0xFFD9C7B8) : const Color(0xFF351E13),
            style: TextStyle(
              color: isDark ? const Color(0xFFFFF9F0) : const Color(0xFF22150F),
              fontSize: 14.5,
              fontWeight: FontWeight.w500,
            ),
            decoration: InputDecoration(
              labelText: 'Register Number / Student ID / Username',
              hintText: 'Register Number / Student ID',
              labelStyle: TextStyle(
                color: isDark ? const Color(0xFFD9C7B8) : const Color(0xFF78685C),
                fontSize: 12.2,
              ),
              hintStyle: TextStyle(
                color: isDark ? const Color(0xFFA8988B) : const Color(0xFF9E8E82),
                fontSize: 12.5,
              ),
              prefixIconConstraints: const BoxConstraints(minWidth: 40, minHeight: 36),
              prefixIcon: Icon(
                Icons.badge_outlined,
                size: 19,
                color:
                    isDark ? const Color(0xFFD9C7B8) : const Color(0xFF351E13),
              ),
              filled: true,
              fillColor:
                  isDark ? const Color(0xFF2C221C) : const Color(0xFFFBF6ED),
              contentPadding:
                  const EdgeInsets.symmetric(horizontal: 14, vertical: 13),
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(16),
                borderSide: BorderSide(
                  color: isDark
                      ? const Color(0xFF3D2E24)
                      : const Color(0xFFEADBCE),
                ),
              ),
              enabledBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(16),
                borderSide: BorderSide(
                  color: isDark
                      ? const Color(0xFF3D2E24)
                      : const Color(0xFFEADBCE),
                ),
              ),
              focusedBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(16),
                borderSide: BorderSide(
                  color: isDark
                      ? const Color(0xFFD9C7B8)
                      : const Color(0xFF351E13),
                  width: 1.8,
                ),
              ),
            ),
            validator: (v) => v == null || v.trim().isEmpty
                ? 'Enter your register number or username'
                : null,
          ),
          const SizedBox(height: 14),
          TextFormField(
            key: const Key('login_password_field'),
            controller: _passwordController,
            obscureText: !_isPasswordVisible,
            enabled: !authService.isLoading,
            cursorColor: isDark ? const Color(0xFFD9C7B8) : const Color(0xFF351E13),
            style: TextStyle(
              color: isDark ? const Color(0xFFFFF9F0) : const Color(0xFF22150F),
              fontSize: 14.5,
              fontWeight: FontWeight.w500,
            ),
            decoration: InputDecoration(
              labelText: 'Password',
              hintText: 'Password',
              labelStyle: TextStyle(
                color: isDark ? const Color(0xFFD9C7B8) : const Color(0xFF78685C),
                fontSize: 13,
              ),
              hintStyle: TextStyle(
                color: isDark ? const Color(0xFFA8988B) : const Color(0xFF9E8E82),
                fontSize: 13,
              ),
              prefixIcon: Icon(
                Icons.lock_outline_rounded,
                size: 20,
                color:
                    isDark ? const Color(0xFFD9C7B8) : const Color(0xFF351E13),
              ),
              filled: true,
              fillColor:
                  isDark ? const Color(0xFF2C221C) : const Color(0xFFFBF6ED),
              contentPadding:
                  const EdgeInsets.symmetric(horizontal: 14, vertical: 13),
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(16),
                borderSide: BorderSide(
                  color: isDark
                      ? const Color(0xFF3D2E24)
                      : const Color(0xFFEADBCE),
                ),
              ),
              enabledBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(16),
                borderSide: BorderSide(
                  color: isDark
                      ? const Color(0xFF3D2E24)
                      : const Color(0xFFEADBCE),
                ),
              ),
              focusedBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(16),
                borderSide: BorderSide(
                  color: isDark
                      ? const Color(0xFFD9C7B8)
                      : const Color(0xFF351E13),
                  width: 1.8,
                ),
              ),
              suffixIcon: IconButton(
                tooltip: _isPasswordVisible ? 'Hide password' : 'Show password',
                visualDensity: VisualDensity.standard,
                icon: Icon(
                  _isPasswordVisible ? Icons.visibility_off : Icons.visibility,
                  size: 20,
                  color: isDark
                      ? const Color(0xFFD9C7B8)
                      : const Color(0xFF351E13),
                ),
                onPressed: () =>
                    setState(() => _isPasswordVisible = !_isPasswordVisible),
              ),
            ),
            validator: (v) =>
                v == null || v.isEmpty ? 'Please enter your password' : null,
            textInputAction: TextInputAction.done,
            onFieldSubmitted: (_) => _handleSignIn(),
          ),
          // Keep me signed in option
          GestureDetector(
            onTap: authService.isLoading
                ? null
                : () => setState(() => _keepMeSignedIn = !_keepMeSignedIn),
            behavior: HitTestBehavior.opaque,
            child: Row(
              children: [
                SizedBox(
                  width: AppSize.minTouchTarget,
                  height: AppSize.minTouchTarget,
                  child: Checkbox(
                    key: const Key('keep_me_signed_in_checkbox'),
                    value: _keepMeSignedIn,
                    activeColor: isDark
                        ? const Color(0xFF3D281C)
                        : const Color(0xFF351E13),
                    checkColor: Colors.white,
                    onChanged: authService.isLoading
                        ? null
                        : (val) =>
                            setState(() => _keepMeSignedIn = val ?? true),
                    shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(5)),
                    side: BorderSide(
                      color: isDark
                          ? const Color(0xFF78685C)
                          : const Color(0xFF351E13),
                      width: 1.5,
                    ),
                  ),
                ),
                Expanded(
                  child: Text(
                    'Keep me signed in',
                    style: TextStyle(
                      fontSize: 13,
                      color: isDark
                          ? const Color(0xFFD9C7B8)
                          : const Color(0xFF351E13),
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 6),
          ElevatedButton(
            key: const Key('login_submit_button'),
            style: ButtonStyle(
              visualDensity: VisualDensity.standard,
              backgroundColor: WidgetStateProperty.resolveWith<Color>((states) {
                if (states.contains(WidgetState.disabled)) {
                  return isDark
                      ? const Color(0xFF2E2018)
                      : const Color(0xFF351E13).withValues(alpha: 0.50);
                }
                if (states.contains(WidgetState.pressed)) {
                  return isDark ? const Color(0xFF2C1C13) : const Color(0xFF1E110A);
                }
                if (states.contains(WidgetState.hovered) || states.contains(WidgetState.focused)) {
                  return isDark ? const Color(0xFF4A3224) : const Color(0xFF47281A);
                }
                return isDark ? const Color(0xFF3A2519) : const Color(0xFF351E13);
              }),
              foregroundColor: WidgetStateProperty.all(const Color(0xFFFFF9F0)),
              elevation: WidgetStateProperty.all(0),
              minimumSize: WidgetStateProperty.all(const Size(double.infinity, AppSize.minTouchTarget)),
              padding: WidgetStateProperty.all(const EdgeInsets.symmetric(vertical: 14)),
              shape: WidgetStateProperty.resolveWith<OutlinedBorder>((states) {
                return RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(16),
                  side: isDark
                      ? BorderSide(
                          color: states.contains(WidgetState.hovered) || states.contains(WidgetState.focused)
                              ? const Color(0xFF8A5D43)
                              : const Color(0xFF634330),
                          width: 1.2,
                        )
                      : BorderSide.none,
                );
              }),
            ),
            onPressed: authService.isLoading ? null : _handleSignIn,
            child: authService.isLoading
                ? SizedBox(
                    height: 20,
                    width: 20,
                    child: CircularProgressIndicator(
                      strokeWidth: 2.2,
                      valueColor: AlwaysStoppedAnimation<Color>(
                        const Color(0xFFFFF9F0),
                      ),
                    ),
                  )
                : Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Text(
                        'Sign In',
                        style: TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.bold,
                          color: const Color(0xFFFFF9F0),
                          letterSpacing: 0.2,
                        ),
                      ),
                      const SizedBox(width: 8),
                      Icon(Icons.arrow_forward_rounded,
                          size: 20,
                          color: const Color(0xFFFFF9F0)),
                    ],
                  ),
          ),
        ],
      ),
    );
  }

  Widget _buildAdminSupportFooter(AppColors colors, AppTypography typography) {
    final isDark = colors.isDark;

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Text(
          'Accounts are provisioned by college administration.',
          textAlign: TextAlign.center,
          style: TextStyle(
            color: isDark ? const Color(0xFFA8988B) : const Color(0xFF78685C),
            fontSize: 12,
            fontWeight: FontWeight.w400,
          ),
        ),
        const SizedBox(height: 4),
        Center(
          child: FittedBox(
            fit: BoxFit.scaleDown,
            child: TextButton.icon(
              onPressed: _showAdminContactDialog,
              style: TextButton.styleFrom(
                minimumSize: const Size(48, 48),
                tapTargetSize: MaterialTapTargetSize.padded,
                foregroundColor:
                    isDark ? const Color(0xFFE0A878) : const Color(0xFF7A3E1D),
                padding:
                    const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
              ),
              icon: const Icon(Icons.help_outline_rounded, size: 15),
              label: const Text(
                'Need assistance? Contact College Admin',
                style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600),
              ),
            ),
          ),
        ),
      ],
    );
  }
}

