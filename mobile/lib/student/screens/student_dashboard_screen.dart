import 'package:flutter/foundation.dart';
import 'dart:ui';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/theme/app_tokens.dart';
import '../../services/auth_service.dart';
import '../../services/student_service.dart';
import '../../services/sync_service.dart';
import '../../models/student_model.dart';
import '../../auth/screens/login_screen.dart';
import '../../auth/widgets/change_password_dialog.dart';
import '../../widgets/widgets.dart';
import '../../core/network/api_client.dart';
import '../../services/notification_service.dart';
import '../../services/app_update_service.dart';
import '../../widgets/update/app_update_banner.dart';
import '../../faculty/screens/faculty_notification_history_screen.dart';
import 'student_timetable_screen.dart';
import 'student_profile_screen.dart';
import 'student_attendance_report_screen.dart';
import 'biometric_enrollment_screen.dart';
import '../../core/services/automation_service.dart';

class StudentDashboardScreen extends StatefulWidget {
  const StudentDashboardScreen({Key? key}) : super(key: key);

  /// Filters backend daily attendance records strictly to the latest 5 calendar
  /// days (`[latestDate - 4 days .. latestDate]`), ignoring malformed or future
  /// dates (`> today`), sorting descending (most recent first), and preserving
  /// correct month/year boundaries and gap days without records.
  static List<DateWiseEntryModel> filterLatest5CalendarDays(
    List<DateWiseEntryModel> entries, {
    DateTime? now,
  }) {
    final clock = now ?? DateTime.now();
    final today = DateTime(clock.year, clock.month, clock.day);

    DateTime? _parseYmd(String raw) {
      final parts = raw.trim().split('-');
      if (parts.length != 3) return null;
      final y = int.tryParse(parts[0]);
      final m = int.tryParse(parts[1]);
      final d = int.tryParse(parts[2]);
      if (y == null || m == null || d == null) return null;
      final dt = DateTime(y, m, d);
      if (dt.year != y || dt.month != m || dt.day != d) return null;
      return dt;
    }

    final parsed = <({DateWiseEntryModel entry, DateTime date})>[];
    for (final e in entries) {
      final dt = _parseYmd(e.date);
      if (dt == null || dt.isAfter(today)) continue;
      parsed.add((entry: e, date: dt));
    }

    if (parsed.isEmpty) return const [];

    parsed.sort((a, b) => b.date.compareTo(a.date));
    final latestDate = parsed.first.date;
    final cutoffDate = DateTime(latestDate.year, latestDate.month, latestDate.day - 4);

    return parsed
        .where((item) => !item.date.isBefore(cutoffDate))
        .take(5)
        .map((item) => item.entry)
        .toList();
  }

  @override
  State<StudentDashboardScreen> createState() => _StudentDashboardScreenState();
}

class _StudentDashboardScreenState extends State<StudentDashboardScreen> {
  final GlobalKey<ScaffoldState> _scaffoldKey = GlobalKey<ScaffoldState>();
  final ScrollController _dashboardScrollController = ScrollController();
  final GlobalKey _attendanceSectionKey = GlobalKey();
  int _currentIndex = 0;
  String _dailyFilter = 'ALL'; // 'ALL', 'FULL', 'HALF', 'PARTIAL'

  void _onAutomationTabChanged() {
    final idx = AutomationBridge.tabNotifier.value;
    if (idx != null && idx >= 0 && idx < 4 && mounted) {
      setState(() {
        _currentIndex = idx;
      });
    }
  }

  void _onAutomationFeature() {
    final feat = AutomationBridge.featureNotifier.value;
    if (feat == null || !mounted) return;
    if (feat == 'NOTIFICATIONS') {
      Navigator.push(
        context,
        MaterialPageRoute(builder: (_) => const FacultyNotificationHistoryScreen()),
      );
    } else if (feat == 'ENROLLMENT') {
      Navigator.push(
        context,
        MaterialPageRoute(builder: (_) => const BiometricEnrollmentScreen()),
      );
    } else if (feat == 'SCROLL_ATTENDANCE') {
      debugPrint('[StudentDashboard] SCROLL_ATTENDANCE received. Clients: ${_dashboardScrollController.hasClients}');
      if (_attendanceSectionKey.currentContext != null) {
        Scrollable.ensureVisible(
          _attendanceSectionKey.currentContext!,
          duration: const Duration(milliseconds: 500),
          curve: Curves.easeInOut,
          alignment: 0.05,
        );
      } else if (_dashboardScrollController.hasClients) {
        _dashboardScrollController.animateTo(
          1550.0,
          duration: const Duration(milliseconds: 500),
          curve: Curves.easeInOut,
        );
      }
    } else if (feat == 'SCROLL_CARDS') {
      debugPrint('[StudentDashboard] SCROLL_CARDS received. Clients: ${_dashboardScrollController.hasClients}');
      if (_dashboardScrollController.hasClients) {
        _dashboardScrollController.animateTo(
          1700.0,
          duration: const Duration(milliseconds: 500),
          curve: Curves.easeInOut,
        );
      }
    } else if (feat == 'SCROLL_BOTTOM') {
      if (_dashboardScrollController.hasClients) {
        _dashboardScrollController.animateTo(
          _dashboardScrollController.position.maxScrollExtent,
          duration: const Duration(milliseconds: 400),
          curve: Curves.easeInOut,
        );
      }
    } else if (feat == 'SHOW_ALL_DAYS') {
      setState(() {
        _currentIndex = 1;
      });
    } else if (feat == 'SHOW_5_DAYS') {
      setState(() {
        _currentIndex = 0;
        _dailyFilter = 'ALL';
      });
    } else if (feat == 'FILTER_FULL') {
      setState(() {
        _dailyFilter = 'FULL';
      });
    } else if (feat == 'FILTER_HALF') {
      setState(() {
        _dailyFilter = 'HALF';
      });
    } else if (feat == 'FILTER_PARTIAL') {
      setState(() {
        _dailyFilter = 'PARTIAL';
      });
    } else if (feat == 'FILTER_ALL') {
      setState(() {
        _dailyFilter = 'ALL';
      });
    }
  }

  @override
  void initState() {
    super.initState();
    AutomationBridge.tabNotifier.addListener(_onAutomationTabChanged);
    AutomationBridge.featureNotifier.addListener(_onAutomationFeature);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final studentService = Provider.of<StudentService>(context, listen: false);
      studentService.loadDashboardData();
      try {
        final syncService = Provider.of<SyncService>(context, listen: false);
        syncService.start(
          authService: Provider.of<AuthService>(context, listen: false),
          studentService: studentService,
          notificationService: Provider.of<NotificationService>(context, listen: false),
        );
      } catch (_) {}
      final authService = Provider.of<AuthService>(context, listen: false);
      if (authService.currentUser?.forcePasswordChange == true) {
        ChangePasswordDialog.show(context, isMandatory: true);
      }
      try {
        final notifService =
            Provider.of<NotificationService>(context, listen: false);
        notifService.requestNotificationPermissions().then((granted) {
          if (mounted && authService.currentUser != null) {
            notifService.registerTokenWithBackend(ApiClient(),
                user: authService.currentUser);
          }
        });
        notifService.startInAppPolling(ApiClient());
      } catch (_) {
        // Safe fallback when running in test harness without NotificationService
      }
      _checkAppUpdate();
      AppUpdateBanner.checkPostUpdateNotice(context);
      if (kIsWeb) {
        Future.delayed(const Duration(milliseconds: 1200), () {
          if (mounted) WebPushPermissionDialog.showIfNeeded(context);
        });
      }
    });
  }


  bool _hasCheckedAppUpdate = false;

  Future<void> _checkAppUpdate() async {
    if (_hasCheckedAppUpdate || AppUpdateService.isDismissedForSession) return;
    _hasCheckedAppUpdate = true;
    try {
      final info = await AppUpdateService.checkForUpdate();
      if (info != null && info.updateAvailable && mounted) {
        await AppUpdateDialog.show(context, info);
      }
    } catch (_) {}
  }

  @override
  void dispose() {
    AutomationBridge.tabNotifier.removeListener(_onAutomationTabChanged);
    AutomationBridge.featureNotifier.removeListener(_onAutomationFeature);
    _dashboardScrollController.dispose();
    NotificationService().stopInAppPolling();
    super.dispose();
  }

  void _confirmLogout(BuildContext context) {
    final colors = context.colors;
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: colors.surfaceElevated,
        surfaceTintColor: Colors.transparent,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.dialog),
          side: BorderSide(color: colors.glassBorderStrong, width: 1.2),
        ),
        title: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(AppSpacing.xs),
              decoration: BoxDecoration(
                color: colors.errorBg,
                borderRadius: BorderRadius.circular(AppRadius.small),
              ),
              child: Icon(Icons.logout_rounded, color: colors.error, size: 20),
            ),
            const SizedBox(width: AppSpacing.sm),
            Text(
              'Confirm Sign Out',
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.bold,
                color: colors.textPrimary,
              ),
            ),
          ],
        ),
        content: Text(
          'Are you sure you want to sign out of your student account?',
          style: TextStyle(fontSize: 14, color: colors.textSecondary),
        ),
        actionsPadding: const EdgeInsets.symmetric(
            horizontal: AppSpacing.md, vertical: AppSpacing.sm),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child:
                Text('Cancel', style: TextStyle(color: colors.textSecondary)),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: colors.error,
              foregroundColor: Colors.white,
              elevation: 0,
              shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(AppRadius.pill)),
            ),
            onPressed: () async {
              Navigator.pop(ctx);
              final authService =
                  Provider.of<AuthService>(context, listen: false);
              await authService.logout();
              if (context.mounted) {
                Navigator.of(context).pushAndRemoveUntil(
                  MaterialPageRoute(builder: (_) => const LoginScreen()),
                  (route) => false,
                );
              }
            },
            child: const Text('Sign Out'),
          ),
        ],
      ),
    );
  }

  Widget _buildDashboardTab(StudentService studentService) {
    final colors = context.colors;
    final typography = context.typography;
    final summary = studentService.summary;

    if (studentService.isLoading && summary == null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.xl),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: const [
              LoadingSkeleton.card(height: 100),
              SizedBox(height: AppSpacing.md),
              LoadingSkeleton.card(height: 220),
            ],
          ),
        ),
      );
    }

    if (studentService.errorMessage != null && summary == null) {
      return ServerConnectionFailureView(
        isFullScreen: false,
        onRetry: () => studentService.loadDashboardData(),
      );
    }

    if (summary == null) {
      return Center(
        child: Text('No attendance data available',
            style: TextStyle(color: colors.textSecondary)),
      );
    }

    return RefreshIndicator(
      color: colors.primary,
      backgroundColor: colors.surface,
      onRefresh: () => studentService.loadDashboardData(),
      child: Stack(
        children: [
          // Apple Liquid Ambient Glow Backdrop (Blurred Orbs creating optical caustics behind glass)
          _buildLiquidAmbientCanvas(),

          SingleChildScrollView(
            controller: _dashboardScrollController,
            physics: const AlwaysScrollableScrollPhysics(),
            padding: const EdgeInsets.symmetric(
                horizontal: AppSpacing.md, vertical: AppSpacing.sm),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                // In-App Actionable Update Banner (Zero space when up-to-date)
                const AppUpdateBanner(
                  margin: EdgeInsets.only(bottom: AppSpacing.md),
                  showWhenUpToDate: false,
                ),
                // Student Profile Header Card (Upgraded Liquid Glass)
                Container(
                  decoration: BoxDecoration(
                    borderRadius: BorderRadius.circular(28),
                    boxShadow: AppGlass.shadow,
                  ),
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(28),
                    child: BackdropFilter(
                      filter: ImageFilter.blur(sigmaX: 20, sigmaY: 20),
                      child: Container(
                        padding: const EdgeInsets.all(AppSpacing.lg),
                        decoration: BoxDecoration(
                          gradient: LinearGradient(
                            begin: Alignment.topLeft,
                            end: Alignment.bottomRight,
                            colors: [
                              colors.glassSurfaceStrong,
                              colors.glassSurface,
                            ],
                          ),
                          borderRadius: BorderRadius.circular(28),
                          border: Border.all(
                            color: colors.glassBorderStrong,
                            width: 1.2,
                          ),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            // Top Row: Go-On Logo on Top-Left Corner, User Profile on Top-Right Corner
                            Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              crossAxisAlignment: CrossAxisAlignment.center,
                              children: [
                                // Top Left Corner: Go-On Logo (Pure Transparent PNG - Opens Menu Drawer on Click)
                                Tooltip(
                                  message: 'Open Navigation Menu',
                                  child: MouseRegion(
                                    cursor: SystemMouseCursors.click,
                                    child: GestureDetector(
                                      onTap: () {
                                        _scaffoldKey.currentState?.openDrawer();
                                      },
                                      child: const GoOnLogo(size: 48),
                                    ),
                                  ),
                                ),

                                // Top Right Corner: User Profile & Role Chip
                                Row(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    Container(
                                      padding: const EdgeInsets.symmetric(
                                          horizontal: 9, vertical: 3.5),
                                      margin: const EdgeInsets.only(right: 10),
                                      decoration: BoxDecoration(
                                        color: colors.accent
                                            .withValues(alpha: 0.12),
                                        borderRadius: AppRadius.pillBorder,
                                        border: Border.all(
                                            color: colors.accent
                                                .withValues(alpha: 0.3)),
                                      ),
                                      child: Text(
                                        'STUDENT',
                                        style: TextStyle(
                                          color: colors.accentStrong,
                                          fontSize: 10,
                                          fontWeight: FontWeight.bold,
                                          letterSpacing: 0.6,
                                        ),
                                      ),
                                    ),
                                    // Notification Bell with unread badge counter
                                    NotificationBellWidget(
                                      activeColor: colors.accent,
                                      inactiveColor: colors.textSecondary,
                                      badgeColor: colors.error,
                                      badgeBorderColor:
                                          colors.glassSurfaceStrong,
                                    ),
                                    const SizedBox(width: 4),
                                    UserAvatarWidget(
                                      avatarId: summary.avatarId,
                                      fallbackSeed:
                                          summary.registerNumber.isNotEmpty
                                              ? summary.registerNumber
                                              : summary.fullName,
                                      radius: 20,
                                      borderWidth: 1.5,
                                      borderColor: colors.borderStrong
                                          .withValues(alpha: 0.4),
                                      onTap: () {
                                        setState(() => _currentIndex = 3);
                                      },
                                    ),
                                  ],
                                ),
                              ],
                            ),
                            const SizedBox(height: 16),

                            // "Welcome Back!" Label
                            Text(
                              'Welcome Back!',
                              style: typography.bodyMedium.copyWith(
                                color: colors.textPrimary,
                                fontSize: 15,
                                fontWeight: FontWeight.bold,
                                letterSpacing: 0.2,
                              ),
                            ),
                            const SizedBox(height: 4),

                            // Student User Name in Caviar Dreams Font
                            Text(
                              summary.fullName,
                              style: TextStyle(
                                
                                color: colors.textPrimary,
                                fontSize: 28,
                                fontWeight: FontWeight.bold,
                                letterSpacing: 0.2,
                              ),
                            ),
                            const SizedBox(height: 8),

                            // Student Details (Reg No, Class, Department, Semester)
                            Wrap(
                              spacing: 12,
                              runSpacing: 4,
                              crossAxisAlignment: WrapCrossAlignment.center,
                              children: [
                                Row(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    Icon(Icons.badge_outlined,
                                        size: 14, color: colors.textMuted),
                                    const SizedBox(width: 4),
                                    Text(
                                      summary.registerNumber,
                                      style: TextStyle(
                                        color: colors.textSecondary,
                                        fontSize: 12,
                                        fontWeight: FontWeight.w600,
                                      ),
                                    ),
                                  ],
                                ),
                                if (summary.className != null &&
                                    summary.className!.isNotEmpty)
                                  ConstrainedBox(
                                    constraints: BoxConstraints(
                                        maxWidth:
                                            MediaQuery.sizeOf(context).width -
                                                120),
                                    child: Row(
                                      mainAxisSize: MainAxisSize.min,
                                      children: [
                                        Icon(Icons.school_outlined,
                                            size: 14, color: colors.textMuted),
                                        const SizedBox(width: 4),
                                        Flexible(
                                          child: Text(
                                            summary.className!,
                                            style: TextStyle(
                                              color: colors.textSecondary,
                                              fontSize: 12,
                                            ),
                                            overflow: TextOverflow.ellipsis,
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                if (summary.department != null &&
                                    summary.department!.isNotEmpty)
                                  ConstrainedBox(
                                    constraints: BoxConstraints(
                                        maxWidth:
                                            MediaQuery.sizeOf(context).width -
                                                120),
                                    child: Row(
                                      mainAxisSize: MainAxisSize.min,
                                      children: [
                                        Icon(Icons.apartment_rounded,
                                            size: 14, color: colors.textMuted),
                                        const SizedBox(width: 4),
                                        Flexible(
                                          child: Text(
                                            () {
                                              final rawSem = (summary.semester ?? '').trim();
                                              if (rawSem.isEmpty) return '${summary.department}';
                                              final semLabel = rawSem.toLowerCase().startsWith('sem')
                                                  ? rawSem
                                                  : 'Sem $rawSem';
                                              return '${summary.department} • $semLabel';
                                            }(),
                                            style: TextStyle(
                                              color: colors.textMuted,
                                              fontSize: 12,
                                            ),
                                            overflow: TextOverflow.ellipsis,
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                              ],
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: AppSpacing.md),


                // Mandatory Password Change Banner (if flagged by backend/admin)
                if (Provider.of<AuthService>(context)
                        .currentUser
                        ?.forcePasswordChange ==
                    true) ...[
                  GlassCard(
                    variant: GlassCardVariant.muted,
                    tint: colors.warning.withValues(alpha: 0.12),
                    borderColor: colors.warning.withValues(alpha: 0.6),
                    padding: const EdgeInsets.all(AppSpacing.md),
                    child: Row(
                      children: [
                        Icon(Icons.lock_reset_rounded,
                            color: colors.warning, size: 24),
                        const SizedBox(width: AppSpacing.sm),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                'Mandatory Password Update',
                                style: TextStyle(
                                  fontWeight: FontWeight.bold,
                                  color: colors.warning,
                                  fontSize: 13,
                                ),
                              ),
                              SizedBox(height: 2),
                              Text(
                                'Administration has requested you set a new password.',
                                style: TextStyle(
                                    color: colors.textSecondary, fontSize: 12),
                              ),
                            ],
                          ),
                        ),
                        ElevatedButton(
                          style: ElevatedButton.styleFrom(
                            backgroundColor: colors.warning,
                            foregroundColor: colors.onWarning,
                            minimumSize: const Size(80, 36),
                            padding: const EdgeInsets.symmetric(horizontal: 10),
                            elevation: 0,
                            shape: RoundedRectangleBorder(
                                borderRadius:
                                    BorderRadius.circular(AppRadius.small)),
                          ),
                          onPressed: () => ChangePasswordDialog.show(context,
                              isMandatory: true),
                          child: const Text('Update',
                              style: TextStyle(
                                  fontSize: 12, fontWeight: FontWeight.bold)),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: AppSpacing.md),
                ],

                // Interactive Overall Attendance Card with Concentric Rings Graph & Day-wise Calendar Heatmap Switch
                InteractiveAttendanceOverviewCard(
                  summary: summary,
                  dateWiseEntries: studentService.dateWise,
                  subjects: studentService.subjects,
                  timetable: studentService.timetable,
                ),

                const SizedBox(height: AppSpacing.lg),
                SubjectPetalChartCard(
                  subjects: studentService.subjects,
                  timetable: studentService.timetable,
                  dateWiseEntries: studentService.dateWise,
                  minimumRequired: summary.minimumRequired,
                ),

                const SizedBox(height: AppSpacing.lg),
                Builder(
                  builder: (context) {
                    final allEntries = studentService.dateWise;
                    final past5Entries =
                        StudentDashboardScreen.filterLatest5CalendarDays(
                      allEntries,
                    );

                    List<DateWiseEntryModel> filtered = past5Entries;
                    if (_dailyFilter == 'FULL') {
                      filtered = past5Entries.where((e) {
                        final nm = (e.dailyResult ?? '').toUpperCase();
                        return nm.contains('FULL') && nm.contains('PRESENT');
                      }).toList();
                    } else if (_dailyFilter == 'HALF') {
                      filtered = past5Entries.where((e) {
                        final nm = (e.dailyResult ?? '').toUpperCase();
                        return nm.contains('HALF');
                      }).toList();
                    } else if (_dailyFilter == 'PARTIAL') {
                      filtered = past5Entries.where((e) {
                        final nm = (e.dailyResult ?? '').toUpperCase();
                        return nm.contains('PARTIAL');
                      }).toList();
                    }

                    final displayEntries = filtered;
                    final hasOlderRecords =
                        allEntries.length > past5Entries.length;

                    return Column(
                      key: _attendanceSectionKey,
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        SectionHeader(
                          title: 'Daily Attendance History',
                          action: past5Entries.isNotEmpty
                              ? Container(
                                  padding: const EdgeInsets.symmetric(
                                      horizontal: 9, vertical: 3.5),
                                  decoration: BoxDecoration(
                                    color: colors.glassSurfaceSubtle,
                                    borderRadius: BorderRadius.circular(8),
                                    border: Border.all(
                                      color: colors.accent.withValues(alpha: 0.45),
                                      width: 1,
                                    ),
                                  ),
                                  child: Row(
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                      Icon(
                                        Icons.calendar_today_rounded,
                                        size: 11.5,
                                        color: colors.accent,
                                      ),
                                      const SizedBox(width: 5),
                                      Text(
                                        'Past 5 Days',
                                        style: TextStyle(
                                          fontSize: 11,
                                          fontWeight: FontWeight.w700,
                                          color: colors.accent,
                                        ),
                                      ),
                                    ],
                                  ),
                                )
                              : null,
                        ),
                        const SizedBox(height: 6),
                        // Authoritative Daily Attendance History Summary Bar (Latest 5 Calendar Days)
                        if (past5Entries.isNotEmpty)
                          Builder(builder: (context) {
                            int fDays = 0;
                            int hDays = 0;
                            int pDays = 0;
                            for (final e in past5Entries) {
                              final nm = (e.dailyResult ?? '').toUpperCase();
                              if (nm.contains('FULL') && nm.contains('PRESENT')) {
                                fDays++;
                              } else if (nm.contains('HALF')) {
                                hDays++;
                              } else if (nm.contains('PARTIAL')) {
                                pDays++;
                              }
                            }
                            return Container(
                              margin: const EdgeInsets.only(bottom: AppSpacing.sm),
                              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                              decoration: BoxDecoration(
                                color: colors.glassSurfaceStrong,
                                borderRadius: BorderRadius.circular(12),
                                border: Border.all(color: colors.glassBorderStrong, width: 1.1),
                              ),
                              child: Row(
                                children: [
                                  Expanded(
                                    child: InkWell(
                                      onTap: () => setState(() => _dailyFilter = 'ALL'),
                                      borderRadius: BorderRadius.circular(8),
                                      child: AnimatedContainer(
                                        duration: const Duration(milliseconds: 200),
                                        padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 3),
                                        decoration: BoxDecoration(
                                          color: _dailyFilter == 'ALL' ? colors.primary.withValues(alpha: 0.15) : Colors.transparent,
                                          borderRadius: BorderRadius.circular(8),
                                          border: Border.all(color: _dailyFilter == 'ALL' ? colors.primary : Colors.transparent, width: 1),
                                        ),
                                        child: FittedBox(
                                          fit: BoxFit.scaleDown,
                                          child: Column(
                                            children: [
                                              Text('${past5Entries.length}', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: _dailyFilter == 'ALL' ? colors.primary : colors.textPrimary)),
                                              const SizedBox(height: 1),
                                              Text('Last 5 Days', style: TextStyle(fontSize: 10, color: _dailyFilter == 'ALL' ? colors.primary : colors.textSecondary, fontWeight: FontWeight.w600)),
                                            ],
                                          ),
                                        ),
                                      ),
                                    ),
                                  ),
                                  Container(height: 20, width: 1, color: colors.border.withValues(alpha: 0.5)),
                                  Expanded(
                                    child: InkWell(
                                      onTap: () => setState(() => _dailyFilter = _dailyFilter == 'FULL' ? 'ALL' : 'FULL'),
                                      borderRadius: BorderRadius.circular(8),
                                      child: AnimatedContainer(
                                        duration: const Duration(milliseconds: 200),
                                        padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 3),
                                        decoration: BoxDecoration(
                                          color: _dailyFilter == 'FULL' ? colors.present.withValues(alpha: 0.15) : Colors.transparent,
                                          borderRadius: BorderRadius.circular(8),
                                          border: Border.all(color: _dailyFilter == 'FULL' ? colors.present : Colors.transparent, width: 1),
                                        ),
                                        child: FittedBox(
                                          fit: BoxFit.scaleDown,
                                          child: Column(
                                            children: [
                                              Text('$fDays', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: colors.present)),
                                              const SizedBox(height: 1),
                                              Text('Full Days', style: TextStyle(fontSize: 10, color: _dailyFilter == 'FULL' ? colors.present : colors.textSecondary, fontWeight: FontWeight.w600)),
                                            ],
                                          ),
                                        ),
                                      ),
                                    ),
                                  ),
                                  Container(height: 20, width: 1, color: colors.border.withValues(alpha: 0.5)),
                                  Expanded(
                                    child: InkWell(
                                      onTap: () => setState(() => _dailyFilter = _dailyFilter == 'HALF' ? 'ALL' : 'HALF'),
                                      borderRadius: BorderRadius.circular(8),
                                      child: AnimatedContainer(
                                        duration: const Duration(milliseconds: 200),
                                        padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 3),
                                        decoration: BoxDecoration(
                                          color: _dailyFilter == 'HALF' ? const Color(0xFF00B4D8).withValues(alpha: 0.15) : Colors.transparent,
                                          borderRadius: BorderRadius.circular(8),
                                          border: Border.all(color: _dailyFilter == 'HALF' ? const Color(0xFF00B4D8) : Colors.transparent, width: 1),
                                        ),
                                        child: FittedBox(
                                          fit: BoxFit.scaleDown,
                                          child: Column(
                                            children: [
                                              Text('$hDays', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: Color(0xFF00B4D8))),
                                              const SizedBox(height: 1),
                                              Text('Half Days', style: TextStyle(fontSize: 10, color: _dailyFilter == 'HALF' ? const Color(0xFF00B4D8) : colors.textSecondary, fontWeight: FontWeight.w600)),
                                            ],
                                          ),
                                        ),
                                      ),
                                    ),
                                  ),
                                  Container(height: 20, width: 1, color: colors.border.withValues(alpha: 0.5)),
                                  Expanded(
                                    child: InkWell(
                                      onTap: () => setState(() => _dailyFilter = _dailyFilter == 'PARTIAL' ? 'ALL' : 'PARTIAL'),
                                      borderRadius: BorderRadius.circular(8),
                                      child: AnimatedContainer(
                                        duration: const Duration(milliseconds: 200),
                                        padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 3),
                                        decoration: BoxDecoration(
                                          color: _dailyFilter == 'PARTIAL' ? colors.warning.withValues(alpha: 0.15) : Colors.transparent,
                                          borderRadius: BorderRadius.circular(8),
                                          border: Border.all(color: _dailyFilter == 'PARTIAL' ? colors.warning : Colors.transparent, width: 1),
                                        ),
                                        child: FittedBox(
                                          fit: BoxFit.scaleDown,
                                          child: Column(
                                            children: [
                                              Text('$pDays', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: colors.warning)),
                                              const SizedBox(height: 1),
                                              Text('Partial', style: TextStyle(fontSize: 10, color: _dailyFilter == 'PARTIAL' ? colors.warning : colors.textSecondary, fontWeight: FontWeight.w600)),
                                            ],
                                          ),
                                        ),
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                            );
                          }),
                        const SizedBox(height: AppSpacing.xs),
                        if (displayEntries.isEmpty)
                          GlassCard(
                            variant: GlassCardVariant.muted,
                            enableBlur: false,
                            padding: const EdgeInsets.all(AppSpacing.lg),
                            child: Center(
                              child: Text(
                                past5Entries.isEmpty
                                    ? 'No daily attendance records found.'
                                    : 'No attendance records match this filter in the past 5 days.',
                                style: TextStyle(color: colors.textSecondary),
                                textAlign: TextAlign.center,
                              ),
                            ),
                          )
                        else ...[
                          ...displayEntries
                              .map((entry) => _buildDateWiseCard(entry)),
                          if (hasOlderRecords)
                            Padding(
                              padding: const EdgeInsets.only(
                                  top: 4, bottom: AppSpacing.sm),
                              child: Center(
                                child: TextButton.icon(
                                  onPressed: () => setState(() => _currentIndex = 1),
                                  icon: Icon(
                                    Icons.history_rounded,
                                    size: 16,
                                    color: colors.accent,
                                  ),
                                  label: Text(
                                    'View Full History (${allEntries.length} Days)',
                                    style: TextStyle(
                                      fontSize: 12,
                                      fontWeight: FontWeight.w700,
                                      color: colors.accent,
                                    ),
                                  ),
                                ),
                              ),
                            ),
                        ],
                      ],
                    );
                  },
                ),

                // Adequate bottom clearance ensuring content scrolls completely above floating navigation bar
                const SizedBox(height: 110),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildLiquidAmbientCanvas() {
    return AppScaffold.buildLiquidAmbientCanvas(context);
  }

  Widget _buildDateWiseCard(DateWiseEntryModel entry) {
    final colors = context.colors;
    Color badgeColor = colors.textMuted;
    Color badgeBg = colors.surfaceMuted;
    final res = entry.dailyResult ?? 'NOT ENTERED';
    final normalized = res.replaceAll('_', ' ').trim().toUpperCase();

    if (normalized.contains('FULL') && normalized.contains('PRESENT')) {
      badgeColor = colors.present;
      badgeBg = colors.presentBg;
    } else if (normalized.contains('HALF') && normalized.contains('PRESENT')) {
      badgeColor = const Color(0xFF00B4D8);
      badgeBg = const Color(0xFF00B4D8).withValues(alpha: 0.15);
    } else if (normalized.contains('HALF') || normalized.contains('PARTIAL')) {
      badgeColor = colors.warning;
      badgeBg = colors.warningBg;
    } else if (normalized.contains('ABSENT')) {
      badgeColor = colors.absent;
      badgeBg = colors.absentBg;
    } else if (normalized.contains('OD') || normalized.contains('DUTY')) {
      badgeColor = colors.od;
      badgeBg = colors.odBg;
    }

    return GlassCard(
      variant: GlassCardVariant.standard,
      enableBlur: true,
      blur: 16,
      margin: const EdgeInsets.only(bottom: AppSpacing.sm),
      padding: EdgeInsets.zero,
      child: Material(
        color: Colors.transparent,
        child: Theme(
          data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
          child: ExpansionTile(
            tilePadding: const EdgeInsets.symmetric(
                horizontal: AppSpacing.md, vertical: 4),
            childrenPadding: const EdgeInsets.fromLTRB(
                AppSpacing.md, 0, AppSpacing.md, AppSpacing.md),
            title: Row(
              children: [
                Icon(Icons.event_note_rounded, size: 20, color: colors.primary),
                const SizedBox(width: 8),
                Text(
                  entry.date,
                  maxLines: 1,
                  style: TextStyle(
                      fontWeight: FontWeight.bold,
                      fontSize: 14,
                      color: colors.textPrimary),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Align(
                    alignment: Alignment.centerRight,
                    child: FittedBox(
                      fit: BoxFit.scaleDown,
                      alignment: Alignment.centerRight,
                      child: Container(
                        padding:
                            const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                        decoration: BoxDecoration(
                          color: badgeBg,
                          borderRadius: BorderRadius.circular(4),
                          border: Border.all(color: badgeColor, width: 1),
                        ),
                        child: Text(
                          res,
                          maxLines: 1,
                          softWrap: false,
                          style: TextStyle(
                              fontSize: 10,
                              fontWeight: FontWeight.bold,
                              color: badgeColor),
                        ),
                      ),
                    ),
                  ),
                ),
              ],
            ),
            subtitle: Padding(
              padding: const EdgeInsets.only(top: 4.0),
              child: Wrap(
                spacing: 12,
                runSpacing: 2,
                children: [
                  Text(
                    'Morning: ${entry.morningStatus ?? "N/A"}',
                    style: TextStyle(fontSize: 11, color: colors.textSecondary),
                  ),
                  Text(
                    'Afternoon: ${entry.afternoonStatus == "NOT ENTERED" ? "Not Held / Pending" : (entry.afternoonStatus ?? "N/A")}',
                    style: TextStyle(fontSize: 11, color: colors.textSecondary),
                  ),
                ],
              ),
            ),
            children: [
              Divider(height: 1, color: colors.border),
              const SizedBox(height: AppSpacing.xs),
              if (entry.periods.isEmpty)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 8.0),
                  child: Text('No individual period records found.',
                      style:
                          TextStyle(fontSize: 12, color: colors.textSecondary)),
                )
              else
                ...entry.periods.map((p) {
                  Color statusColor = colors.textMuted;
                  if (p.status == 'PRESENT') {
                    statusColor = colors.present;
                  } else if (p.status == 'ABSENT') {
                    statusColor = colors.absent;
                  } else if (p.status == 'OD') {
                    statusColor = colors.od;
                  }

                  return Padding(
                    padding: const EdgeInsets.symmetric(vertical: 4.0),
                    child: Row(
                      children: [
                        Container(
                          padding: const EdgeInsets.symmetric(
                              horizontal: 6, vertical: 2),
                          decoration: BoxDecoration(
                            color: colors.surfaceMuted,
                            borderRadius: BorderRadius.circular(4),
                          ),
                          child: Text(
                            'P${p.periodNumber ?? "?"}',
                            style: TextStyle(
                                fontWeight: FontWeight.bold,
                                fontSize: 11,
                                color: colors.primary),
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            p.subjectName ??
                                p.subjectCode ??
                                p.periodName ??
                                'Class Period',
                            style: TextStyle(
                                fontSize: 12, color: colors.textPrimary),
                            overflow: TextOverflow.ellipsis,
                          ),
                        ),
                        Container(
                          padding: const EdgeInsets.symmetric(
                              horizontal: 8, vertical: 2),
                          decoration: BoxDecoration(
                            color: statusColor.withValues(alpha: 0.15),
                            borderRadius: BorderRadius.circular(4),
                            border: Border.all(color: statusColor, width: 0.8),
                          ),
                          child: Text(
                            p.status == 'OD' &&
                                    p.odReason != null &&
                                    p.odReason!.isNotEmpty
                                ? 'OD (${p.odReason})'
                                : p.status,
                            style: TextStyle(
                                fontWeight: FontWeight.bold,
                                fontSize: 10,
                                color: statusColor),
                          ),
                        ),
                      ],
                    ),
                  );
                }),
              const SizedBox(height: AppSpacing.xs),
            ],
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    final studentService = Provider.of<StudentService>(context);

    final List<Widget> tabs = [
      _buildDashboardTab(studentService),
      const StudentAttendanceReportScreen(),
      const StudentTimetableScreen(),
      const StudentProfileScreen(),
    ];

    final screenWidth = MediaQuery.sizeOf(context).width;
    final isDesktopOrLaptop = screenWidth >= 900.0;

    final bottomNavWidget = Padding(
      padding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
      child: Container(
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(32),
          boxShadow: AppGlass.shadowFloating,
        ),
        child: ClipRRect(
          borderRadius: BorderRadius.circular(32),
          child: BackdropFilter(
            filter: ImageFilter.blur(sigmaX: 24, sigmaY: 24),
            child: Container(
              decoration: BoxDecoration(
                gradient: LinearGradient(
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                  colors: [
                    colors.glassSurfaceStrong,
                    colors.glassSurface,
                  ],
                ),
                borderRadius: BorderRadius.circular(32),
                border: Border.all(
                  color: colors.glassBorderStrong,
                  width: 1.2,
                ),
              ),
              child: BottomNavigationBar(
                currentIndex: _currentIndex,
                backgroundColor: Colors.transparent,
                elevation: 0,
                selectedItemColor: colors.primary,
                unselectedItemColor: colors.textMuted,
                type: BottomNavigationBarType.fixed,
                onTap: (idx) => setState(() => _currentIndex = idx),
                items: const [
                  BottomNavigationBarItem(
                    icon: Icon(Icons.dashboard_rounded),
                    label: 'Dashboard',
                  ),
                  BottomNavigationBarItem(
                    icon: Icon(Icons.assessment_rounded),
                    label: 'Attendance',
                  ),
                  BottomNavigationBarItem(
                    icon: Icon(Icons.calendar_today_rounded),
                    label: 'Timetable',
                  ),
                  BottomNavigationBarItem(
                    icon: Icon(Icons.person_rounded),
                    label: 'Profile',
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );

    return Scaffold(
      key: _scaffoldKey,
      backgroundColor: colors.background,
      drawer: _buildStudentDrawer(context, studentService),
      body: SafeArea(
        child: isDesktopOrLaptop
            ? Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 1080.0),
                  child: IndexedStack(
                    index: _currentIndex,
                    children: tabs,
                  ),
                ),
              )
            : IndexedStack(
                index: _currentIndex,
                children: tabs,
              ),
      ),
      bottomNavigationBar: isDesktopOrLaptop
          ? Align(
              alignment: Alignment.bottomCenter,
              heightFactor: 1.0,
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 580.0),
                child: bottomNavWidget,
              ),
            )
          : bottomNavWidget,
    );
  }

  Widget _buildStudentDrawer(
      BuildContext context, StudentService studentService) {
    final colors = context.colors;
    final summary = studentService.summary;
    final studentName =
        (summary?.fullName != null && summary!.fullName.isNotEmpty)
            ? summary.fullName
            : 'Student';
    final regNo =
        (summary?.registerNumber != null && summary!.registerNumber.isNotEmpty)
            ? summary.registerNumber
            : '2024CS101';
    final className =
        (summary?.className != null && summary!.className!.isNotEmpty)
            ? summary.className!
            : 'B.Tech Computer Science';

    return Drawer(
      backgroundColor: colors.glassSurfaceStrong,
      surfaceTintColor: Colors.transparent,
      child: BackdropFilter(
        filter: ImageFilter.blur(sigmaX: 20, sigmaY: 20),
        child: Column(
          children: [
            // Drawer Header with Frosted Pearl Liquid Glass & student credentials
            Container(
              width: double.infinity,
              padding: const EdgeInsets.fromLTRB(20, 50, 20, 24),
              decoration: BoxDecoration(
                gradient: LinearGradient(
                  colors: [
                    colors.glassSurfaceStrong,
                    colors.glassSurface,
                  ],
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                ),
                border: Border(
                  bottom: BorderSide(color: colors.glassBorderStrong),
                ),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    crossAxisAlignment: CrossAxisAlignment.center,
                    children: [
                      const GoOnLogo(size: 46),
                      Container(
                        padding: const EdgeInsets.symmetric(
                            horizontal: 10, vertical: 4),
                        decoration: BoxDecoration(
                          color: colors.accent.withValues(alpha: 0.15),
                          borderRadius: AppRadius.pillBorder,
                          border: Border.all(
                              color: colors.accent.withValues(alpha: 0.4)),
                        ),
                        child: Text(
                          'STUDENT PORTAL',
                          style: TextStyle(
                            color: colors.accentStrong,
                            fontSize: 10,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 0.6,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 18),
                  Text(
                    studentName,
                    style: TextStyle(
                      
                      fontSize: 22,
                      fontWeight: FontWeight.bold,
                      color: colors.textPrimary,
                      letterSpacing: 0.2,
                    ),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),
                  const SizedBox(height: 6),
                  Row(
                    children: [
                      Icon(Icons.badge_outlined,
                          size: 14, color: colors.textMuted),
                      const SizedBox(width: 5),
                      Text(
                        regNo,
                        style: TextStyle(
                          fontSize: 12,
                          color: colors.textSecondary,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                      const SizedBox(width: 10),
                      Container(
                        width: 3,
                        height: 3,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: colors.textMuted.withValues(alpha: 0.5),
                        ),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          className,
                          style: TextStyle(
                            fontSize: 12,
                            color: colors.textSecondary,
                          ),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),

            // Drawer Navigation Items
            Expanded(
              child: ListView(
                padding:
                    const EdgeInsets.symmetric(vertical: 12, horizontal: 8),
                children: [
                  _buildDrawerSectionHeader('MAIN NAVIGATION', colors),
                  _buildDrawerItem(
                    icon: Icons.dashboard_rounded,
                    title: 'Dashboard',
                    subtitle: 'Attendance overview & analytics',
                    isSelected: _currentIndex == 0,
                    colors: colors,
                    onTap: () {
                      Navigator.pop(context);
                      setState(() => _currentIndex = 0);
                    },
                  ),
                  _buildDrawerItem(
                    icon: Icons.assessment_rounded,
                    title: 'Attendance Report',
                    subtitle: 'Subject-wise breakdown',
                    isSelected: _currentIndex == 1,
                    colors: colors,
                    onTap: () {
                      Navigator.pop(context);
                      setState(() => _currentIndex = 1);
                    },
                  ),
                  _buildDrawerItem(
                    icon: Icons.calendar_today_rounded,
                    title: 'Class Timetable',
                    subtitle: 'Daily class schedule',
                    isSelected: _currentIndex == 2,
                    colors: colors,
                    onTap: () {
                      Navigator.pop(context);
                      setState(() => _currentIndex = 2);
                    },
                  ),
                  _buildDrawerItem(
                    icon: Icons.person_rounded,
                    title: 'Student Profile',
                    subtitle: 'Personal & academic information',
                    isSelected: _currentIndex == 3,
                    colors: colors,
                    onTap: () {
                      Navigator.pop(context);
                      setState(() => _currentIndex = 3);
                    },
                  ),
                  Builder(
                    builder: (context) {
                      NotificationService? notifService;
                      try {
                        notifService =
                            Provider.of<NotificationService>(context);
                      } catch (_) {
                        return const SizedBox.shrink();
                      }
                      final unread = notifService.unreadCount;
                      return _buildDrawerItem(
                        icon: unread > 0
                            ? Icons.notifications_active_rounded
                            : Icons.notifications_outlined,
                        title: 'Notifications',
                        subtitle: unread > 0
                            ? '$unread unread message${unread > 1 ? "s" : ""}'
                            : 'Alerts & announcements',
                        isSelected: false,
                        colors: colors,
                        onTap: () {
                          Navigator.pop(context);
                          Navigator.push(
                            context,
                            MaterialPageRoute(
                              builder: (_) =>
                                  const FacultyNotificationHistoryScreen(),
                            ),
                          );
                        },
                      );
                    },
                  ),
                  const SizedBox(height: 12),
                  Divider(
                      color: colors.border.withValues(alpha: 0.5), height: 1),
                  const SizedBox(height: 12),
                  _buildDrawerSectionHeader('STUDENT SERVICES', colors),
                  _buildDrawerItem(
                    icon: Icons.face_retouching_natural_rounded,
                    title: 'Biometric Face Enrollment',
                    subtitle: 'Register face for camera attendance',
                    isSelected: false,
                    colors: colors,
                    onTap: () {
                      final studentService =
                          Provider.of<StudentService>(context, listen: false);
                      Navigator.pop(context);
                      Navigator.push(
                        context,
                        MaterialPageRoute(
                          builder: (_) => const BiometricEnrollmentScreen(),
                        ),
                      ).then((_) {
                        if (mounted) {
                          studentService.loadDashboardData();
                        }
                      });
                    },
                  ),
                  _buildDrawerItem(
                    icon: Icons.lock_reset_rounded,
                    title: 'Change Password',
                    subtitle: 'Manage account security',
                    isSelected: false,
                    colors: colors,
                    onTap: () {
                      Navigator.pop(context);
                      ChangePasswordDialog.show(context);
                    },
                  ),
                ],
              ),
            ),

            // Drawer Footer with Logout
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
              decoration: BoxDecoration(
                border: Border(
                  top: BorderSide(color: colors.border),
                ),
              ),
              child: Row(
                children: [
                  Expanded(
                    child: InkWell(
                      borderRadius: BorderRadius.circular(14),
                      onTap: () {
                        Navigator.pop(context);
                        _confirmLogout(context);
                      },
                      child: Container(
                        padding: const EdgeInsets.symmetric(
                            vertical: 8, horizontal: 12),
                        decoration: BoxDecoration(
                          color: colors.error.withValues(alpha: 0.12),
                          borderRadius: BorderRadius.circular(14),
                          border: Border.all(
                            color: colors.error.withValues(alpha: 0.35),
                            width: 1,
                          ),
                        ),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(Icons.logout_rounded,
                                color: colors.error, size: 20),
                            const SizedBox(width: 8),
                            Flexible(
                              child: Text(
                                'Sign Out',
                                overflow: TextOverflow.ellipsis,
                                style: TextStyle(
                                  color: colors.error,
                                  fontSize: 13,
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  const AppVersionText(),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildDrawerSectionHeader(String title, AppColors colors) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 6),
      child: Text(
        title,
        style: TextStyle(
          color: colors.textMuted,
          fontSize: 11,
          fontWeight: FontWeight.w700,
          letterSpacing: 0.8,
        ),
      ),
    );
  }

  Widget _buildDrawerItem({
    required IconData icon,
    required String title,
    required String subtitle,
    required bool isSelected,
    required AppColors colors,
    required VoidCallback onTap,
  }) {
    return Container(
      margin: const EdgeInsets.symmetric(vertical: 3, horizontal: 8),
      decoration: BoxDecoration(
        color: isSelected
            ? colors.primary.withValues(alpha: 0.08)
            : Colors.transparent,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: isSelected
              ? colors.primary.withValues(alpha: 0.22)
              : Colors.transparent,
          width: 1.1,
        ),
      ),
      child: Material(
        color: Colors.transparent,
        child: ListTile(
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
          ),
          leading: Icon(
            icon,
            color: isSelected ? colors.primary : colors.textSecondary,
            size: 22,
          ),
          title: Text(
            title,
            style: TextStyle(
              color: isSelected ? colors.textPrimary : colors.textSecondary,
              fontSize: 14,
              fontWeight: isSelected ? FontWeight.bold : FontWeight.w500,
            ),
          ),
          subtitle: Text(
            subtitle,
            style: TextStyle(
              color: colors.textMuted,
              fontSize: 11,
            ),
          ),
          trailing: isSelected
              ? Container(
                  width: 7,
                  height: 7,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    color: colors.present,
                    boxShadow: [
                      BoxShadow(
                        color: colors.present.withValues(alpha: 0.4),
                        blurRadius: 6,
                      ),
                    ],
                  ),
                )
              : null,
          onTap: onTap,
          dense: true,
        ),
      ),
    );
  }
}
