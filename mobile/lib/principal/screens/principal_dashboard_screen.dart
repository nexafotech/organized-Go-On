import '../../core/services/automation_service.dart';
import 'principal_profile_screen.dart';
import '../../core/network/api_client.dart';
import '../../services/notification_service.dart';
import '../../utils/timezone_utils.dart';
import 'dart:async';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/theme/app_tokens.dart';
import '../../core/theme/theme_service.dart';
import '../../services/auth_service.dart';
import '../../services/principal_service.dart';
import '../../services/sync_service.dart';
import '../../auth/screens/login_screen.dart';
import '../../models/principal_models.dart';
import '../../widgets/widgets.dart';
import '../../core/utils/file_saver.dart';
import 'principal_support_detail_screen.dart';
import 'principal_notifications_sheet.dart';
import '../../widgets/holiday/holiday_management_sheet.dart';
import '../../auth/widgets/change_password_dialog.dart';

class PrincipalDashboardScreen extends StatefulWidget {
  const PrincipalDashboardScreen({Key? key}) : super(key: key);

  @override
  State<PrincipalDashboardScreen> createState() => _PrincipalDashboardScreenState();
}

class _PrincipalDashboardScreenState extends State<PrincipalDashboardScreen> with SingleTickerProviderStateMixin {

  void _onAutomationTabChanged() {
    final idx = AutomationBridge.tabNotifier.value;
    if (idx != null && idx >= 0 && idx < _tabController.length && mounted) {
      _tabController.animateTo(idx);
    }
  }

  void _onAutomationFeature() {
    final feat = AutomationBridge.featureNotifier.value;
    if (feat == null || !mounted) return;
    if (feat == 'NOTIFICATIONS') {
      _openNotificationsSheet(context);
    } else if (feat == 'PROFILE') {
      Navigator.of(context).push(MaterialPageRoute(builder: (_) => const PrincipalProfileScreen()));
    } else if (feat == 'HOLIDAYS') {
      HolidayManagementSheet.show(context);
    }
  }

  late TabController _tabController;
  bool _isExporting = false;

  // Department expansion cache & search
  final Map<String, Map<String, dynamic>> _deptDetailsCache = {};
  final Set<String> _loadingDepts = {};
  final Map<String, String> _deptStudentSearchQuery = {};
  final Set<String> _expandedDeptFaculty = {};
  final Set<String> _expandedDeptStudents = {};

  // Attendance tab multi-criteria filters
  String _selectedAttendanceDept = 'All Departments';
  String _selectedAttendanceYear = 'All Years';
  int? _selectedAttendanceClassId;
  String _selectedAttendanceStatus = 'All Statuses';
  double _selectedShortageThreshold = 75.0;
  DateTime _selectedAttendanceDate = TimezoneUtils.todayIst();
  final TextEditingController _attendanceSearchController = TextEditingController();
  final Set<int> _expandedClassIds = {};
  final Set<int> _expandedAttendanceLogs = {};
  final Set<int> _loadingClassRosters = {};

  // Module 5: Custom Attendance Report State
  String _customReportScope = 'college'; // 'college', 'department', 'class'
  String _customReportDept = 'All Departments';
  int? _customReportClassId;
  String _customReportYear = 'All Years';
  String _customReportStatus = 'All Statuses';
  DateTime _customReportFromDate = TimezoneUtils.todayIst();
  DateTime _customReportToDate = TimezoneUtils.todayIst();
  String? _customReportDateError;
  bool _isGeneratingCustomPreview = false;
  Map<String, dynamic>? _customReportOptions;
  Map<String, dynamic>? _customReportPreview;
  String? _customReportPreviewError;
  bool _hasInitialReportLoad = false;
  int _lastSyncVersionSeen = 0;

  void _onSyncChanged() {
    if (!mounted) return;
    final ver = SyncService().lastVersion;
    if (ver != _lastSyncVersionSeen) {
      _lastSyncVersionSeen = ver;
      final openDepts = _deptDetailsCache.keys.toList();
      _deptDetailsCache.clear();
      _applyAttendanceFilters();
      for (final dept in openDepts) {
        _loadDeptDetail(dept);
      }
    }
  }

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 6, vsync: this);
    _lastSyncVersionSeen = SyncService().lastVersion;
    SyncService().addListener(_onSyncChanged);
    AutomationBridge.tabNotifier.addListener(_onAutomationTabChanged);
    AutomationBridge.featureNotifier.addListener(_onAutomationFeature);
    _tabController.addListener(() {
      if (!_tabController.indexIsChanging) {
        setState(() {});
        _refreshSelectedTab(_tabController.index);
      }
    });

    WidgetsBinding.instance.addPostFrameCallback((_) {
      _loadInitialData();
      final authService = Provider.of<AuthService>(context, listen: false);
      if (authService.currentUser?.forcePasswordChange == true) {
        ChangePasswordDialog.show(context, isMandatory: true);
      }
      if (kIsWeb) {
        Future.delayed(const Duration(milliseconds: 1200), () {
          if (mounted) WebPushPermissionDialog.showIfNeeded(context);
        });
      }
    });
  }

  void _loadInitialData() {
    final ps = Provider.of<PrincipalService>(context, listen: false);
    final authService = Provider.of<AuthService>(context, listen: false);
    ps.fetchDashboard();
    ps.fetchDepartments();
    _applyAttendanceFilters();
    ps.fetchCommunications();
    ps.fetchSupportTickets();
    try {
      final notifService = Provider.of<NotificationService>(context, listen: false);
      notifService.requestNotificationPermissions().then((_) {
        if (mounted && authService.currentUser != null) {
          notifService.registerTokenWithBackend(ApiClient(), user: authService.currentUser);
        }
      });
      notifService.startInAppPolling(ApiClient());
      notifService.refreshUnreadCount(ApiClient());
    } catch (_) {}
    try {
      final syncService = Provider.of<SyncService>(context, listen: false);
      syncService.start(
        authService: authService,
        principalService: ps,
        notificationService: Provider.of<NotificationService>(context, listen: false),
      );
    } catch (_) {}
  }

  void _applyAttendanceFilters() {
    final ps = Provider.of<PrincipalService>(context, listen: false);
    final dateStr = '${_selectedAttendanceDate.year.toString().padLeft(4, '0')}-${_selectedAttendanceDate.month.toString().padLeft(2, '0')}-${_selectedAttendanceDate.day.toString().padLeft(2, '0')}';
    ps.fetchAttendanceMonitoring(
      date: dateStr,
      department: _selectedAttendanceDept != 'All Departments' ? _selectedAttendanceDept : null,
      year: _selectedAttendanceYear != 'All Years' ? _selectedAttendanceYear : null,
      classId: _selectedAttendanceClassId,
      status: _selectedAttendanceStatus != 'All Statuses' ? _selectedAttendanceStatus : null,
      search: _attendanceSearchController.text.trim().isNotEmpty ? _attendanceSearchController.text.trim() : null,
      threshold: _selectedShortageThreshold,
    );
  }

  void _clearAttendanceFilters() {
    setState(() {
      _selectedAttendanceDept = 'All Departments';
      _selectedAttendanceYear = 'All Years';
      _selectedAttendanceClassId = null;
      _selectedAttendanceStatus = 'All Statuses';
      _selectedShortageThreshold = 75.0;
      _attendanceSearchController.clear();
      _selectedAttendanceDate = TimezoneUtils.todayIst();
    });
    _applyAttendanceFilters();
  }

  void _loadDeptDetail(String deptName) async {
    if (_loadingDepts.contains(deptName)) return;
    setState(() {
      _loadingDepts.add(deptName);
    });
    final ps = Provider.of<PrincipalService>(context, listen: false);
    final detail = await ps.fetchDepartmentDetail(deptName);
    if (mounted) {
      setState(() {
        _loadingDepts.remove(deptName);
        if (detail != null) {
          _deptDetailsCache[deptName] = detail;
        }
      });
    }
  }

  void _refreshSelectedTab(int index) {
    final ps = Provider.of<PrincipalService>(context, listen: false);
    switch (index) {
      case 0:
        ps.fetchDashboard();
        break;
      case 1:
        ps.fetchDepartments();
        break;
      case 2:
        _applyAttendanceFilters();
        break;
      case 3:
        // Reports tab - on-demand exports
        _initReportsTab();
        break;
      case 4:
        ps.fetchCommunications();
        break;
      case 5:
        ps.fetchSupportTickets();
        break;
    }
  }

  Future<void> _refreshAll() async {
    final ps = Provider.of<PrincipalService>(context, listen: false);
    final openDepts = _deptDetailsCache.keys.toList();
    _deptDetailsCache.clear();
    await Future.wait([
      ps.fetchDashboard(),
      ps.fetchDepartments(),
      ps.fetchCommunications(),
      ps.fetchSupportTickets(),
    ]);
    _applyAttendanceFilters();
    for (final dept in openDepts) {
      _loadDeptDetail(dept);
    }
  }

  @override
  void dispose() {
    SyncService().removeListener(_onSyncChanged);
    _tabController.dispose();
    _attendanceSearchController.dispose();
    AutomationBridge.tabNotifier.removeListener(_onAutomationTabChanged);
    AutomationBridge.featureNotifier.removeListener(_onAutomationFeature);
    NotificationService().stopInAppPolling();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    final isDark = colors.isDark;
    final authService = Provider.of<AuthService>(context);
    final principalService = Provider.of<PrincipalService>(context);
    final user = authService.currentUser;
    final screenWidth = MediaQuery.sizeOf(context).width;
    final isSmall = screenWidth < 500;

    return Scaffold(
      backgroundColor: colors.background,
      appBar: AppBar(
        toolbarHeight: 68,
        titleSpacing: isSmall ? 8 : NavigationToolbar.kMiddleSpacing,
        title: Row(
          children: [
            const GoOnLogoBadge(size: 26),
            const SizedBox(width: 8),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Row(
                    children: [
                      Flexible(
                        child: Text(
                          principalService.dashboardData?.institution ?? 'Main Campus',
                          style: const TextStyle(fontSize: 15, fontWeight: FontWeight.bold),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                      const SizedBox(width: 6),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                        decoration: BoxDecoration(
                          color: isDark ? colors.surfaceMuted : colors.primary.withValues(alpha: 0.12),
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: Text(
                          isSmall ? 'PRINCIPAL' : 'PRINCIPAL PORTAL',
                          style: TextStyle(
                            fontSize: 10.5,
                            fontWeight: FontWeight.w800,
                            letterSpacing: 0.6,
                            color: isDark ? colors.textPrimary : colors.primary,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 2),
                  Text(
                    user?.fullName ?? user?.username ?? "Principal",
                    style: TextStyle(
                      fontSize: 12.0,
                      fontWeight: FontWeight.w500,
                      color: colors.textSecondary,
                    ),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),
                ],
              ),
            ),
          ],
        ),
        actions: [
          if (!isSmall) ...[
            IconButton(
              key: const ValueKey('principal_holidays_appbar_button'),
              visualDensity: VisualDensity.compact,
              icon: const Icon(Icons.event_available_outlined),
              tooltip: 'Holiday Management',
              onPressed: () => HolidayManagementSheet.show(context),
            ),
            IconButton(
              visualDensity: VisualDensity.compact,
              icon: const Icon(Icons.refresh_rounded),
              tooltip: 'Refresh College Data',
              onPressed: _refreshAll,
            ),
          ],
          // Notifications Action with unread badge (Module 8)
          Builder(
            builder: (context) {
              int? authNotifUnread;
              int liveNotifUnread = 0;
              try {
                final ns = Provider.of<NotificationService>(context);
                authNotifUnread = NotificationService.readAuthoritativeUnread(ns);
                liveNotifUnread = ns.unreadCount;
              } catch (_) {}
              final combinedUnread = authNotifUnread ??
                  (principalService.unreadNotifications > 0
                      ? principalService.unreadNotifications
                      : liveNotifUnread);
              return IconButton(
                visualDensity: VisualDensity.compact,
                icon: Badge(
                  isLabelVisible: combinedUnread > 0,
                  label: Text(
                    combinedUnread > 99 ? '99+' : '$combinedUnread',
                    style: const TextStyle(color: Colors.white, fontSize: 9.5, fontWeight: FontWeight.bold),
                  ),
                  backgroundColor: const Color(0xFFE65100),
                  offset: const Offset(4, -4),
                  child: const Icon(Icons.notifications_outlined, size: 24),
                ),
                tooltip: 'Institutional Notifications',
                onPressed: () => _openNotificationsSheet(context),
              );
            },
          ),
          if (!isSmall)
            IconButton(
              visualDensity: VisualDensity.compact,
              icon: Icon(isDark ? Icons.light_mode_outlined : Icons.dark_mode_outlined),
              tooltip: isDark ? 'Switch to Light Theme' : 'Switch to Dark Theme',
              onPressed: () {
                Provider.of<ThemeService>(context, listen: false).toggleTheme();
              },
            ),
          // User Avatar Menu (combines Profile and More Menu)
          PopupMenuButton<String>(
            tooltip: 'Profile & Settings',
            padding: EdgeInsets.zero,
            child: Padding(
              padding: const EdgeInsets.only(left: 4.0, right: 12.0),
              child: UserAvatarWidget(
                avatarId: user?.avatarId,
                fallbackSeed: user?.username ?? user?.fullName ?? 'principal',
                radius: 18,
                isFaculty: true,
                borderWidth: 1.5,
                borderColor: isDark ? colors.border : colors.primary.withValues(alpha: 0.35),
              ),
            ),
            color: isDark ? colors.surfaceElevated : colors.surface,
            onSelected: (val) {
              if (val == 'holidays') {
                HolidayManagementSheet.show(context);
              } else if (val == 'refresh') {
                _refreshAll();
              } else if (val == 'theme') {
                Provider.of<ThemeService>(context, listen: false).toggleTheme();
              } else if (val == 'profile') {
                Navigator.of(context).push(
                  MaterialPageRoute(builder: (_) => const PrincipalProfileScreen()),
                );
              } else if (val == 'preferences') {
                _openPreferencesDialog(context);
              } else if (val == 'audit') {
                _openAuditTrailDialog(context);
              } else if (val == 'logout') {
                _handleLogout(context);
              }
            },
            itemBuilder: (ctx) => [
              PopupMenuItem(
                enabled: false,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      user?.fullName ?? user?.username ?? 'Principal',
                      style: TextStyle(fontWeight: FontWeight.bold, color: colors.textPrimary),
                    ),
                    Text(
                      principalService.dashboardData?.institution ?? 'Campus',
                      style: TextStyle(fontSize: 12, color: colors.textSecondary),
                    ),
                  ],
                ),
              ),
              const PopupMenuDivider(),
              if (isSmall) ...[
                const PopupMenuItem(
                  value: 'holidays',
                  child: Row(children: [Icon(Icons.event_available_outlined, size: 18), SizedBox(width: 8), Text('Holiday Management')]),
                ),
                const PopupMenuItem(
                  value: 'refresh',
                  child: Row(children: [Icon(Icons.refresh_rounded, size: 18), SizedBox(width: 8), Text('Refresh College Data')]),
                ),
                PopupMenuItem(
                  value: 'theme',
                  child: Row(children: [Icon(isDark ? Icons.light_mode_outlined : Icons.dark_mode_outlined, size: 18), const SizedBox(width: 8), Text(isDark ? 'Switch to Light Theme' : 'Switch to Dark Theme')]),
                ),
                const PopupMenuDivider(),
              ],
              const PopupMenuItem(
                value: 'profile',
                child: Row(children: [Icon(Icons.person_outline, size: 18), SizedBox(width: 8), Text('My Profile')]),
              ),
              const PopupMenuItem(
                value: 'preferences',
                child: Row(children: [Icon(Icons.tune, size: 18), SizedBox(width: 8), Text('My Preferences')]),
              ),
              const PopupMenuDivider(),
              const PopupMenuItem(
                value: 'logout',
                child: Row(children: [Icon(Icons.logout, size: 18, color: Colors.red), SizedBox(width: 8), Text('Sign Out', style: TextStyle(color: Colors.red))]),
              ),
            ],
          ),
          const SizedBox(width: 6),
        ],
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(62),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 1100),
              child: TabBar(
                controller: _tabController,
                isScrollable: true,
                tabAlignment: TabAlignment.start,
                labelPadding: const EdgeInsets.symmetric(horizontal: 10),
                indicatorColor: colors.primary,
                labelColor: colors.primary,
                unselectedLabelColor: colors.textSecondary,
                tabs: [
                  const Tab(icon: Icon(Icons.dashboard_outlined), text: 'Overview'),
                  const Tab(icon: Icon(Icons.corporate_fare_outlined), text: 'Departments'),
                  const Tab(icon: Icon(Icons.how_to_reg_outlined), text: 'Attendance'),
                  const Tab(icon: Icon(Icons.picture_as_pdf_outlined), text: 'Reports'),
                  const Tab(icon: Icon(Icons.campaign_outlined), text: 'Announcements'),
                  Tab(
                    icon: Badge(
                      isLabelVisible: principalService.openTicketsCount > 0,
                      label: Text('${principalService.openTicketsCount}'),
                      child: const Icon(Icons.headset_mic_outlined),
                    ),
                    text: 'Support',
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
      body: principalService.isLoading && principalService.dashboardData == null
          ? const Center(child: CircularProgressIndicator())
          : Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 1100),
                child: TabBarView(
                  controller: _tabController,
                  children: [
                    _buildOverviewTab(context, principalService),
                    _buildDepartmentsTab(context, principalService),
                    _buildAttendanceTab(context, principalService),
                    _buildReportsTab(context, principalService),
                    _buildAnnouncementsTab(context, principalService),
                    _buildSupportTab(context, principalService),
                  ],
                ),
              ),
            ),
    );
  }

  // ─────────────────────────────────────────────────────────────────────────
  // Module 1: Overview (College Dashboard)
  // ─────────────────────────────────────────────────────────────────────────
  Widget _buildOverviewTab(BuildContext context, PrincipalService service) {
    final colors = context.colors;
    final data = service.dashboardData;
    final metrics = data?.metrics;

    if (data == null && service.errorMessage != null) {
      return ServerConnectionFailureView(
        isFullScreen: true,
        onRetry: _refreshAll,
      );
    }

    return RefreshIndicator(
      onRefresh: _refreshAll,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // College Attendance Hero Banner (High-Contrast Theme-Adaptive)
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 20),
            decoration: BoxDecoration(
              gradient: LinearGradient(
                colors: [
                  colors.hero,
                  colors.heroRaised,
                ],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
              borderRadius: BorderRadius.circular(18),
              border: Border.all(
                color: colors.isDark ? colors.border : Colors.transparent,
                width: 1,
              ),
              boxShadow: [
                BoxShadow(
                  color: Colors.black.withValues(alpha: colors.isDark ? 0.35 : 0.12),
                  blurRadius: 16,
                  offset: const Offset(0, 5),
                ),
              ],
            ),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                        decoration: BoxDecoration(
                          color: colors.heroChip,
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: Text(
                          "COLLEGE TODAY'S ATTENDANCE",
                          style: TextStyle(
                            color: colors.onHero,
                            fontSize: 10.5,
                            fontWeight: FontWeight.w800,
                            letterSpacing: 0.8,
                          ),
                        ),
                      ),
                      const SizedBox(height: 10),
                      Text(
                        (metrics != null && metrics.todaySessionsCount > 0)
                            ? '${metrics.overallAttendanceRate.toStringAsFixed(1)}%'
                            : (metrics != null ? 'No Sessions Today' : '--'),
                        style: TextStyle(
                          color: colors.onHero,
                          fontSize: 30,
                          fontWeight: FontWeight.w800,
                          letterSpacing: -0.6,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        '${metrics?.todaySessionsCount ?? 0} class sessions held across campus today',
                        style: TextStyle(
                          color: colors.onHeroSecondary,
                          fontSize: 13,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                    ],
                  ),
                ),
                Container(
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: colors.heroChip,
                    shape: BoxShape.circle,
                  ),
                  child: Icon(Icons.school_rounded, color: colors.onHero, size: 36),
                ),
              ],
            ),
          ),
          const SizedBox(height: 18),

          // 4 Main Executive KPI Cards
          GridView.count(
            crossAxisCount: MediaQuery.of(context).size.width > 900 ? 4 : 2,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            crossAxisSpacing: 14,
            mainAxisSpacing: 14,
            childAspectRatio: MediaQuery.of(context).size.width > 900
                ? 1.85
                : (MediaQuery.of(context).size.width > 600 ? 2.45 : 1.38),
            children: [
              _buildMetricCard(context, 'Total Students', '${metrics?.totalStudents ?? 0}', Icons.groups_rounded, const Color(0xFF0284C7), 'Active Enrolled'),
              _buildMetricCard(context, 'Total Faculty', '${metrics?.totalFaculty ?? 0}', Icons.badge_rounded, const Color(0xFF7C3AED), 'Teaching & Staff'),
              _buildMetricCard(context, 'Departments', '${metrics?.totalDepartments ?? 0}', Icons.apartment_rounded, const Color(0xFF16A34A), 'Academic Wings'),
              _buildMetricCard(context, 'Class Sections', '${metrics?.totalClasses ?? 0}', Icons.class_outlined, const Color(0xFFE65100), 'Active Batches'),
            ],
          ),
          const SizedBox(height: 22),

          // Alerts & Action Required
          if ((data?.shortageClassesCount ?? 0) > 0)
            Container(
              margin: const EdgeInsets.only(bottom: 20),
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: const Color(0xFFE65100).withValues(alpha: 0.1),
                border: Border.all(color: const Color(0xFFE65100).withValues(alpha: 0.3)),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Row(
                children: [
                  const Icon(Icons.warning_amber_rounded, color: Color(0xFFE65100), size: 28),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Executive Alerts Requiring Attention',
                          style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14, color: Color(0xFFE65100)),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          '${data?.shortageClassesCount ?? 0} classes below 75% attendance threshold',
                          style: TextStyle(fontSize: 12, color: colors.textSecondary),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),

          // Department Breakdown Section
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Expanded(
                child: Text(
                  'Department Summaries',
                  style: TextStyle(fontSize: 17, fontWeight: FontWeight.bold, color: colors.textPrimary),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              TextButton.icon(
                onPressed: () => _tabController.animateTo(1),
                icon: const Icon(Icons.arrow_forward_rounded, size: 16),
                label: const Text('View All'),
                style: TextButton.styleFrom(
                  visualDensity: VisualDensity.compact,
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),

          if (data?.departments.isEmpty ?? true)
            Container(
              padding: const EdgeInsets.symmetric(vertical: 36, horizontal: 16),
              decoration: BoxDecoration(
                color: colors.surface,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: colors.border),
              ),
              child: Center(
                child: Column(
                  children: [
                    Icon(Icons.corporate_fare_outlined, size: 40, color: colors.textSecondary.withValues(alpha: 0.5)),
                    const SizedBox(height: 10),
                    Text('No department data available.', style: TextStyle(color: colors.textSecondary, fontSize: 14)),
                  ],
                ),
              ),
            )
          else
            ...data!.departments.map((d) => _buildDepartmentSummaryTile(context, d, hasSessionsToday: (metrics?.todaySessionsCount ?? 0) > 0)),
        ],
      ),
    );
  }

  Widget _buildMetricCard(BuildContext context, String label, String value, IconData icon, Color accent, String subtitle) {
    final colors = context.colors;
    final isDark = colors.isDark;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: colors.border.withValues(alpha: isDark ? 0.6 : 0.8)),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: isDark ? 0.25 : 0.04),
            blurRadius: 10,
            offset: const Offset(0, 3),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              Expanded(
                child: Text(
                  label,
                  style: TextStyle(
                    color: colors.textSecondary,
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                  ),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              const SizedBox(width: 6),
              Container(
                padding: const EdgeInsets.all(7),
                decoration: BoxDecoration(
                  color: accent.withValues(alpha: isDark ? 0.22 : 0.12),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Icon(icon, color: accent, size: 19),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            value,
            style: TextStyle(
              color: colors.textPrimary,
              fontSize: 28,
              fontWeight: FontWeight.w800,
              letterSpacing: -0.6,
              height: 1.1,
            ),
          ),
          const Spacer(),
          Row(
            children: [
              Container(
                width: 6,
                height: 6,
                decoration: BoxDecoration(
                  color: accent,
                  shape: BoxShape.circle,
                ),
              ),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  subtitle,
                  style: TextStyle(
                    color: colors.textSecondary.withValues(alpha: 0.85),
                    fontSize: 11.5,
                    fontWeight: FontWeight.w500,
                  ),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildDeptStatChip(IconData icon, String text, AppColors colors) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 14, color: colors.textSecondary),
        const SizedBox(width: 5),
        Text(
          text,
          style: TextStyle(
            fontSize: 12,
            fontWeight: FontWeight.w600,
            color: colors.textPrimary,
          ),
        ),
      ],
    );
  }

  Widget _buildDepartmentSummaryTile(BuildContext context, DepartmentSummaryItem d, {bool hasSessionsToday = true}) {
    final colors = context.colors;
    final isDark = colors.isDark;
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: colors.border.withValues(alpha: isDark ? 0.6 : 0.8)),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: isDark ? 0.25 : 0.04),
            blurRadius: 10,
            offset: const Offset(0, 3),
          ),
        ],
      ),
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          borderRadius: BorderRadius.circular(16),
          onTap: () {
            _tabController.animateTo(1);
            _openDepartmentDetailSheet(context, d.department);
          },
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  crossAxisAlignment: CrossAxisAlignment.center,
                  children: [
                    Container(
                      width: 42,
                      height: 42,
                      decoration: BoxDecoration(
                        color: colors.primary.withValues(alpha: isDark ? 0.18 : 0.10),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(
                          color: colors.primary.withValues(alpha: isDark ? 0.35 : 0.18),
                          width: 1,
                        ),
                      ),
                      child: Icon(Icons.apartment_rounded, color: isDark ? colors.primary : colors.heroRaised, size: 22),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            d.department,
                            style: TextStyle(
                              fontWeight: FontWeight.bold,
                              fontSize: 15,
                              color: colors.textPrimary,
                              letterSpacing: -0.2,
                            ),
                          ),
                          const SizedBox(height: 3),
                          Row(
                            children: [
                              Icon(Icons.person_pin_rounded, size: 14, color: colors.textSecondary),
                              const SizedBox(width: 4),
                              Expanded(
                                child: Text(
                                  'HOD: ${d.hodName}',
                                  style: TextStyle(
                                    fontSize: 12,
                                    color: colors.textSecondary,
                                    fontWeight: FontWeight.w500,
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
                    const SizedBox(width: 6),
                    // Attendance / Activity Status Pill
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
                      decoration: BoxDecoration(
                        color: !hasSessionsToday
                            ? (isDark ? colors.surfaceElevated : colors.surfaceMuted)
                            : (d.todayAttendanceRate >= 75.0 ? const Color(0xFF16A34A) : const Color(0xFFE65100)).withValues(alpha: isDark ? 0.22 : 0.14),
                        borderRadius: BorderRadius.circular(8),
                        border: Border.all(
                          color: !hasSessionsToday
                              ? colors.border
                              : (d.todayAttendanceRate >= 75.0 ? const Color(0xFF16A34A) : const Color(0xFFE65100)).withValues(alpha: 0.4),
                        ),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(
                            !hasSessionsToday
                                ? Icons.event_available_outlined
                                : (d.todayAttendanceRate >= 75.0 ? Icons.check_circle_rounded : Icons.info_outline_rounded),
                            size: 12,
                            color: !hasSessionsToday
                                ? colors.textSecondary
                                : (d.todayAttendanceRate >= 75.0 ? const Color(0xFF16A34A) : const Color(0xFFE65100)),
                          ),
                          const SizedBox(width: 4),
                          Text(
                            !hasSessionsToday ? 'No Sessions Today' : '${d.todayAttendanceRate.toStringAsFixed(1)}% Active',
                            style: TextStyle(
                              color: !hasSessionsToday
                                  ? colors.textSecondary
                                  : (d.todayAttendanceRate >= 75.0 ? const Color(0xFF16A34A) : const Color(0xFFE65100)),
                              fontSize: 11,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                // Metrics chips bar
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  decoration: BoxDecoration(
                    color: isDark ? colors.surfaceElevated.withValues(alpha: 0.5) : colors.surfaceMuted.withValues(alpha: 0.5),
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: Wrap(
                    spacing: 14,
                    runSpacing: 6,
                    children: [
                      _buildDeptStatChip(Icons.badge_outlined, '${d.facultyCount} Faculty', colors),
                      _buildDeptStatChip(Icons.groups_outlined, '${d.studentCount} ${d.studentCount == 1 ? 'Student' : 'Students'}', colors),
                      _buildDeptStatChip(Icons.school_outlined, '${d.classCount} ${d.classCount == 1 ? 'Class' : 'Classes'}', colors),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  // ─────────────────────────────────────────────────────────────────────────
  // Module 2: Department Oversight
  // ─────────────────────────────────────────────────────────────────────────
  Widget _buildDepartmentsTab(BuildContext context, PrincipalService service) {
    final colors = context.colors;
    final depts = service.departments;

    return RefreshIndicator(
      onRefresh: () => service.fetchDepartments(),
      child: depts.isEmpty
          ? Center(child: Text('No departments registered.', style: TextStyle(color: colors.textSecondary)))
          : ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: depts.length,
              itemBuilder: (context, index) {
                final d = depts[index];
                final isExpanded = _deptDetailsCache.containsKey(d.department);
                final isLoading = _loadingDepts.contains(d.department);
                final detail = _deptDetailsCache[d.department];

                return Card(
                  margin: const EdgeInsets.only(bottom: 12),
                  color: colors.surface,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                    side: BorderSide(color: colors.border),
                  ),
                  child: ExpansionTile(
                    onExpansionChanged: (expanded) {
                      if (expanded && !isExpanded) {
                        _loadDeptDetail(d.department);
                      }
                    },
                    leading: CircleAvatar(
                      backgroundColor: (colors.isDark ? colors.primary : colors.hero).withValues(alpha: 0.15),
                      child: Text('${index + 1}', style: TextStyle(color: colors.textPrimary, fontWeight: FontWeight.bold)),
                    ),
                    title: Text(d.department, style: TextStyle(fontWeight: FontWeight.bold, color: colors.textPrimary)),
                    subtitle: Text('HOD: ${d.hodName}  •  Overall Attendance: ${d.attendanceRate}%', style: TextStyle(color: colors.textSecondary, fontSize: 12)),
                    children: [
                      Padding(
                        padding: const EdgeInsets.all(16.0),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              mainAxisAlignment: MainAxisAlignment.spaceAround,
                              children: [
                                _buildDetailPill('Faculty', '${d.facultyCount}', colors),
                                _buildDetailPill('Students', '${d.studentCount}', colors),
                                _buildDetailPill('Classes', '${d.classCount}', colors),
                                _buildDetailPill('Attendance', '${d.attendanceRate}%', colors),
                              ],
                            ),
                            const Divider(height: 24),
                            // HOD details box
                            Container(
                              padding: const EdgeInsets.all(12),
                              decoration: BoxDecoration(
                                color: colors.surfaceElevated,
                                borderRadius: BorderRadius.circular(8),
                                border: Border.all(color: colors.border),
                              ),
                              child: Row(
                                children: [
                                  CircleAvatar(
                                    radius: 18,
                                    backgroundColor: colors.primary.withValues(alpha: 0.15),
                                    child: Icon(Icons.person, color: colors.textPrimary, size: 20),
                                  ),
                                  const SizedBox(width: 12),
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        Text('Head of Department: ${d.hodName}', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.textPrimary)),
                                        if (d.hodEmail != null || d.hodPhone != null)
                                          Text('${d.hodEmail ?? ""} ${d.hodPhone != null ? "• " + d.hodPhone! : ""}', style: TextStyle(fontSize: 11, color: colors.textSecondary)),
                                      ],
                                    ),
                                  ),
                                ],
                              ),
                            ),
                            const SizedBox(height: 16),
                            if (isLoading)
                              const Center(
                                child: Padding(
                                  padding: EdgeInsets.symmetric(vertical: 20.0),
                                  child: CircularProgressIndicator(strokeWidth: 2.5),
                                ),
                              )
                            else if (detail != null) ...[
                              // ── REAL FACULTY MEMBERS LIST ──
                              Wrap(
                                alignment: WrapAlignment.spaceBetween,
                                crossAxisAlignment: WrapCrossAlignment.center,
                                spacing: 8,
                                runSpacing: 4,
                                children: [
                                  Text(
                                    'Faculty Members (${(detail['faculty'] as List? ?? []).length})',
                                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14, color: colors.textPrimary),
                                  ),
                                  Text('Assigned subjects & sections', style: TextStyle(fontSize: 11, color: colors.textSecondary)),
                                ],
                              ),
                              const SizedBox(height: 8),
                               if ((detail['faculty'] as List? ?? []).isEmpty)
                                 Padding(
                                   padding: const EdgeInsets.symmetric(vertical: 8),
                                   child: Text('No faculty members assigned to this department.', style: TextStyle(color: colors.textSecondary, fontStyle: FontStyle.italic)),
                                 )
                               else ...[
                                 ...(() {
                                   final facAll = (detail['faculty'] as List? ?? []);
                                   final isExpandedFac = _expandedDeptFaculty.contains(d.department);
                                   return (isExpandedFac ? facAll : facAll.take(8)).map((f) {
                                     final assignedSubjs = (f['assigned_subjects'] as List? ?? []).cast<String>();
                                     final assignedClasses = (f['assigned_classes'] as List? ?? []).cast<String>();
                                     return Container(
                                       margin: const EdgeInsets.only(bottom: 8),
                                       padding: const EdgeInsets.all(10),
                                       decoration: BoxDecoration(
                                         color: colors.surfaceElevated,
                                         borderRadius: BorderRadius.circular(8),
                                         border: Border.all(color: colors.border),
                                       ),
                                       child: Column(
                                         crossAxisAlignment: CrossAxisAlignment.start,
                                         children: [
                                           Row(
                                             children: [
                                               CircleAvatar(
                                                 radius: 14,
                                                 backgroundColor: (colors.isDark ? colors.primary : colors.hero).withValues(alpha: 0.14),
                                                 child: Text((f['full_name'] as String? ?? 'F').substring(0, 1), style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: colors.textPrimary)),
                                               ),
                                               const SizedBox(width: 8),
                                               Expanded(
                                                 child: Text(
                                                   f['full_name'] ?? '',
                                                   style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13, color: colors.textPrimary),
                                                 ),
                                               ),
                                               Container(
                                                 padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                                 decoration: BoxDecoration(
                                                   color: (f['role'] == 'HOD' ? const Color(0xFF7C3AED) : colors.primary).withValues(alpha: 0.15),
                                                   borderRadius: BorderRadius.circular(4),
                                                 ),
                                                 child: Text(
                                                   f['role'] ?? 'FACULTY',
                                                   style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: f['role'] == 'HOD' ? const Color(0xFF7C3AED) : colors.textPrimary),
                                                 ),
                                               ),
                                             ],
                                           ),
                                           const SizedBox(height: 4),
                                           Text(
                                             'ID: ${f['employee_id']} • Phone: ${f['phone'] ?? "—"} • Email: ${f['email'] ?? "—"}',
                                             style: TextStyle(fontSize: 11, color: colors.textSecondary),
                                           ),
                                           if (assignedSubjs.isNotEmpty || assignedClasses.isNotEmpty) ...[
                                             const SizedBox(height: 6),
                                             Wrap(
                                               spacing: 6,
                                               runSpacing: 4,
                                               children: [
                                                 ...assignedSubjs.map((s) => Container(
                                                   padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                                   decoration: BoxDecoration(
                                                     color: const Color(0xFF0284C7).withValues(alpha: 0.1),
                                                     borderRadius: BorderRadius.circular(4),
                                                     border: Border.all(color: const Color(0xFF0284C7).withValues(alpha: 0.3)),
                                                   ),
                                                   child: Text(s, style: const TextStyle(fontSize: 10, color: Color(0xFF0284C7), fontWeight: FontWeight.w500)),
                                                 )),
                                                 ...assignedClasses.map((cl) => Container(
                                                   padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                                   decoration: BoxDecoration(
                                                     color: const Color(0xFF16A34A).withValues(alpha: 0.1),
                                                     borderRadius: BorderRadius.circular(4),
                                                     border: Border.all(color: const Color(0xFF16A34A).withValues(alpha: 0.3)),
                                                   ),
                                                   child: Text(cl, style: const TextStyle(fontSize: 10, color: Color(0xFF16A34A), fontWeight: FontWeight.w500)),
                                                 )),
                                               ],
                                             ),
                                           ],
                                         ],
                                       ),
                                     );
                                   });
                                 }()),
                                 if ((detail['faculty'] as List? ?? []).length > 8)
                                   Align(
                                     alignment: Alignment.centerLeft,
                                     child: TextButton(
                                       style: TextButton.styleFrom(visualDensity: VisualDensity.compact),
                                       onPressed: () {
                                         setState(() {
                                           if (_expandedDeptFaculty.contains(d.department)) {
                                             _expandedDeptFaculty.remove(d.department);
                                           } else {
                                             _expandedDeptFaculty.add(d.department);
                                           }
                                         });
                                       },
                                       child: Text(
                                         _expandedDeptFaculty.contains(d.department)
                                             ? 'Show fewer faculty'
                                             : 'Show all ${(detail['faculty'] as List? ?? []).length} faculty (+${(detail['faculty'] as List? ?? []).length - 8} more)',
                                         style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600, color: colors.link),
                                       ),
                                     ),
                                   ),
                               ],
                              const Divider(height: 24),
                              // ── REAL ENROLLED STUDENTS LIST ──
                              Row(
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  Text(
                                    'Enrolled Students (${(detail['students'] as List? ?? []).length})',
                                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14, color: colors.textPrimary),
                                  ),
                                  Container(
                                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                    decoration: BoxDecoration(
                                      color: const Color(0xFF16A34A).withValues(alpha: 0.12),
                                      borderRadius: BorderRadius.circular(4),
                                    ),
                                    child: const Text('Enrolled & Verified', style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: Color(0xFF16A34A))),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 8),
                              // Student search field inside expanded card
                              TextField(
                                decoration: InputDecoration(
                                  hintText: 'Search student by name or roll number...',
                                  hintStyle: TextStyle(fontSize: 12, color: colors.textSecondary),
                                  prefixIcon: Icon(Icons.search, size: 18, color: colors.textSecondary),
                                  isDense: true,
                                  filled: true,
                                  fillColor: colors.surfaceElevated,
                                  contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(8), borderSide: BorderSide(color: colors.border)),
                                  enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(8), borderSide: BorderSide(color: colors.border)),
                                ),
                                style: TextStyle(fontSize: 12, color: colors.textPrimary),
                                onChanged: (q) {
                                  setState(() {
                                    _deptStudentSearchQuery[d.department] = q;
                                  });
                                },
                              ),
                              const SizedBox(height: 8),
                              Builder(
                                builder: (_) {
                                  final query = (_deptStudentSearchQuery[d.department] ?? '').toLowerCase();
                                  final stus = (detail['students'] as List? ?? []).where((s) {
                                    if (query.isEmpty) return true;
                                    final name = (s['full_name'] as String? ?? '').toLowerCase();
                                    final roll = (s['roll_number'] as String? ?? '').toLowerCase();
                                    return name.contains(query) || roll.contains(query);
                                  }).toList();

                                  if (stus.isEmpty) {
                                    return Padding(
                                      padding: const EdgeInsets.symmetric(vertical: 8),
                                      child: Text('No students match "$query".', style: TextStyle(color: colors.textSecondary, fontStyle: FontStyle.italic)),
                                    );
                                  }

                                  final isExpandedStu = _expandedDeptStudents.contains(d.department);
                                  final visibleStus = isExpandedStu ? stus : stus.take(10).toList();
                                  return Column(
                                    crossAxisAlignment: CrossAxisAlignment.start,
                                    children: [
                                      if (query.isNotEmpty)
                                        Padding(
                                          padding: const EdgeInsets.only(bottom: 6),
                                          child: Text(
                                            'Matching "${_deptStudentSearchQuery[d.department]}": ${stus.length} student(s)',
                                            style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: colors.textSecondary),
                                          ),
                                        ),
                                      ...visibleStus.map((s) {
                                        final statusTxt = (s['enrollment_status'] ?? 'Active').toString();
                                        final isActiveStu = statusTxt.toLowerCase() == 'active';
                                        return Container(
                                          margin: const EdgeInsets.only(bottom: 6),
                                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                                          decoration: BoxDecoration(
                                            color: colors.surfaceElevated,
                                            borderRadius: BorderRadius.circular(6),
                                            border: Border.all(color: colors.border),
                                          ),
                                          child: Row(
                                            children: [
                                              Container(
                                                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                                decoration: BoxDecoration(
                                                  color: (colors.isDark ? colors.primary : colors.hero).withValues(alpha: 0.12),
                                                  borderRadius: BorderRadius.circular(4),
                                                ),
                                                child: Text(
                                                  s['roll_number'] ?? '',
                                                  style: TextStyle(fontFamily: 'monospace', fontSize: 11, fontWeight: FontWeight.bold, color: colors.textPrimary),
                                                ),
                                              ),
                                              const SizedBox(width: 10),
                                              Expanded(
                                                child: Column(
                                                  crossAxisAlignment: CrossAxisAlignment.start,
                                                  children: [
                                                    Text(s['full_name'] ?? '', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 12, color: colors.textPrimary)),
                                                    Text('${s['class_name']} • ${s['year']}', style: TextStyle(fontSize: 10, color: colors.textSecondary)),
                                                  ],
                                                ),
                                              ),
                                              Container(
                                                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                                decoration: BoxDecoration(
                                                  color: (isActiveStu ? const Color(0xFF16A34A) : colors.error).withValues(alpha: 0.15),
                                                  borderRadius: BorderRadius.circular(4),
                                                ),
                                                child: Text(
                                                  isActiveStu ? 'ACTIVE' : 'INACTIVE',
                                                  style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: isActiveStu ? const Color(0xFF16A34A) : colors.error),
                                                ),
                                              ),
                                            ],
                                          ),
                                        );
                                      }),
                                      if (stus.length > 10)
                                        TextButton(
                                          style: TextButton.styleFrom(visualDensity: VisualDensity.compact),
                                          onPressed: () {
                                            setState(() {
                                              if (isExpandedStu) {
                                                _expandedDeptStudents.remove(d.department);
                                              } else {
                                                _expandedDeptStudents.add(d.department);
                                              }
                                            });
                                          },
                                          child: Text(
                                            isExpandedStu
                                                ? 'Show fewer students'
                                                : 'Show all ${stus.length} students (+${stus.length - 10} more)',
                                            style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600, color: colors.link),
                                          ),
                                        ),
                                    ],
                                  );
                                },
                              ),
                            ],
                            const SizedBox(height: 16),
                            // Action buttons row with high contrast
                            Row(
                              children: [
                                Expanded(
                                  child: OutlinedButton.icon(
                                    onPressed: () => _downloadReport(context, 'attendance', 'pdf', department: d.department),
                                    icon: const Icon(Icons.picture_as_pdf, size: 15, color: Color(0xFFDC2626)),
                                    label: const FittedBox(
                                      fit: BoxFit.scaleDown,
                                      child: Text('Export Dept PDF'),
                                    ),
                                    style: OutlinedButton.styleFrom(
                                      foregroundColor: colors.textPrimary,
                                      side: BorderSide(color: colors.border),
                                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 10),
                                      visualDensity: VisualDensity.compact,
                                    ),
                                  ),
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: ElevatedButton.icon(
                                    onPressed: () => _openDepartmentDetailSheet(context, d.department),
                                    icon: const Icon(Icons.open_in_new, size: 15),
                                    label: const FittedBox(
                                      fit: BoxFit.scaleDown,
                                      child: Text('Full Detail Sheet'),
                                    ),
                                    style: ElevatedButton.styleFrom(
                                      backgroundColor: colors.isDark ? colors.primary : colors.hero,
                                      foregroundColor: colors.isDark ? colors.onPrimary : colors.onHero,
                                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 10),
                                      visualDensity: VisualDensity.compact,
                                    ),
                                  ),
                                ),
                              ],
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                );
              },
            ),
    );
  }

  Widget _buildDetailPill(String title, String value, dynamic colors) {
    return Column(
      children: [
        Text(value, style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16, color: colors.textPrimary)),
        Text(title, style: TextStyle(fontSize: 11, color: colors.textSecondary)),
      ],
    );
  }

  void _openDepartmentDetailSheet(BuildContext context, String deptName) async {
    final ps = Provider.of<PrincipalService>(context, listen: false);
    final detail = _deptDetailsCache[deptName] ?? await ps.fetchDepartmentDetail(deptName);
    if (!mounted || detail == null) return;

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(20))),
      builder: (ctx) {
        final facultyList = (detail['faculty'] as List? ?? []);
        final classList = (detail['classes'] as List? ?? []);
        final studentList = (detail['students'] as List? ?? []);
        return DraggableScrollableSheet(
          expand: false,
          initialChildSize: 0.75,
          maxChildSize: 0.95,
          minChildSize: 0.4,
          builder: (_, controller) {
            return ListView(
              controller: controller,
              padding: const EdgeInsets.all(20),
              children: [
                Center(
                  child: Container(width: 40, height: 4, decoration: BoxDecoration(color: Colors.grey[400], borderRadius: BorderRadius.circular(2))),
                ),
                const SizedBox(height: 12),
                Text('Department of $deptName', style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                const SizedBox(height: 16),
                Text('Faculty Members (${facultyList.length})', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
                const SizedBox(height: 8),
                ...facultyList.map((f) => ListTile(
                  dense: true,
                  leading: const Icon(Icons.person),
                  title: Text(f['full_name'] ?? ''),
                  subtitle: Text('ID: ${f['employee_id']} • Phone: ${f['phone'] ?? "—"} • Role: ${f['role'] ?? "FACULTY"}'),
                )),
                const Divider(height: 24),
                Text('Class Sections (${classList.length})', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
                const SizedBox(height: 8),
                ...classList.map((c) => ListTile(
                  dense: true,
                  leading: const Icon(Icons.class_outlined),
                  title: Text(c['name'] ?? ''),
                  subtitle: Text('${c['year'] ?? '—'} • ${c['student_count'] ?? 0} Students'),
                )),
                const Divider(height: 24),
                Text('Enrolled Students (${studentList.length})', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
                const SizedBox(height: 8),
                ...() {
                  bool modalShowAll = false;
                  return [
                    StatefulBuilder(
                      builder: (ctx, setModalState) {
                        final visibleModal = modalShowAll ? studentList : studentList.take(20).toList();
                        return Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            ...visibleModal.map((s) {
                              final statusTxt = (s['enrollment_status'] ?? 'Active').toString();
                              final isActiveStu = statusTxt.toLowerCase() == 'active';
                              return ListTile(
                                dense: true,
                                leading: const Icon(Icons.school, size: 18),
                                title: Text(s['full_name'] ?? ''),
                                subtitle: Text('${s['roll_number']} • ${s['class_name']}'),
                                trailing: Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                  decoration: BoxDecoration(
                                    color: (isActiveStu ? const Color(0xFF16A34A) : Colors.red).withValues(alpha: 0.15),
                                    borderRadius: BorderRadius.circular(4),
                                  ),
                                  child: Text(
                                    isActiveStu ? 'ACTIVE' : 'INACTIVE',
                                    style: TextStyle(
                                      color: isActiveStu ? const Color(0xFF16A34A) : Colors.red,
                                      fontSize: 10,
                                      fontWeight: FontWeight.bold,
                                    ),
                                  ),
                                ),
                              );
                            }),
                            if (studentList.length > 20)
                              TextButton(
                                onPressed: () => setModalState(() => modalShowAll = !modalShowAll),
                                child: Text(
                                  modalShowAll
                                      ? 'Show fewer students'
                                      : 'Show all ${studentList.length} students (+${studentList.length - 20} more)',
                                  style: const TextStyle(fontWeight: FontWeight.w600),
                                ),
                              ),
                          ],
                        );
                      },
                    ),
                  ];
                }(),
              ],
            );
          },
        );
      },
    );
  }

  // ─────────────────────────────────────────────────────────────────────────
  // Module 3: Attendance & Academic Monitoring
  // ─────────────────────────────────────────────────────────────────────────
  Widget _buildAttendanceTab(BuildContext context, PrincipalService service) {
    final colors = context.colors;
    final summary = service.attendanceSummary;
    final deptsSet = service.departments.map((d) => d.department).toSet();
    if (summary?.departmentGroups != null) {
      for (final dg in summary!.departmentGroups) {
        if (dg.department.trim().isNotEmpty) {
          deptsSet.add(dg.department.trim());
        }
      }
    }
    final depts = deptsSet.toList()..sort();
    final dgroups = summary?.departmentGroups ?? [];

    return RefreshIndicator(
      onRefresh: () async {
        _applyAttendanceFilters();
      },
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // ── 3-CARD STAT KPI GRID (No Late Today) ──
          LayoutBuilder(
            builder: (context, constraints) {
              if (constraints.maxWidth > 600) {
                return Row(
                  children: [
                    Expanded(child: _buildAttendanceMetric('Present + OD (credited)', '${summary?.presentCount ?? 0}', const Color(0xFF16A34A), Icons.check_circle_outline, colors)),
                    const SizedBox(width: 12),
                    Expanded(child: _buildAttendanceMetric('Absent Today', '${summary?.absentCount ?? 0}', const Color(0xFFDC2626), Icons.cancel_outlined, colors)),
                    const SizedBox(width: 12),
                    Expanded(child: _buildAttendanceMetric(
                      'Overall Rate',
                      (summary != null && summary.totalMarkedRecords > 0)
                          ? '${summary.attendanceRate.toStringAsFixed(1)}%'
                          : (summary != null ? 'No Records' : '--'),
                      colors.primary,
                      Icons.analytics_outlined,
                      colors,
                    )),
                  ],
                );
              }
              return Column(
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: _buildAttendanceMetric('Present + OD (credited)', '${summary?.presentCount ?? 0}', const Color(0xFF16A34A), Icons.check_circle_outline, colors),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: _buildAttendanceMetric('Absent Today', '${summary?.absentCount ?? 0}', const Color(0xFFDC2626), Icons.cancel_outlined, colors),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  _buildAttendanceMetric(
                    'Overall Rate',
                    (summary != null && summary.totalMarkedRecords > 0)
                        ? '${summary.attendanceRate.toStringAsFixed(1)}%'
                        : (summary != null ? 'No Records' : '--'),
                    colors.primary,
                    Icons.analytics_outlined,
                    colors,
                  ),
                ],
              );
            },
          ),
          const SizedBox(height: 20),

          // ── ATTENDANCE SHORTAGE ALERT HEADER & COUNT BADGE ──
          Wrap(
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 8,
            runSpacing: 6,
            children: [
              Text(
                'Attendance Shortage Alert (<${_selectedShortageThreshold.toInt()}% Threshold)',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: (summary?.shortageStudents.isEmpty ?? true ? const Color(0xFF16A34A) : const Color(0xFFDC2626)).withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(
                    color: (summary?.shortageStudents.isEmpty ?? true ? const Color(0xFF16A34A) : const Color(0xFFDC2626)).withValues(alpha: 0.3),
                  ),
                ),
                child: Text(
                  () {
                    final tot = summary?.shortageTotalCount ?? (summary?.shortageStudents.length ?? 0);
                    return '$tot ${tot == 1 ? "Student" : "Students"}';
                  }(),
                  style: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.bold,
                    color: (summary?.shortageStudents.isEmpty ?? true ? const Color(0xFF16A34A) : const Color(0xFFDC2626)),
                  ),
                ),
              ),
              if (summary != null && summary.shortageStudents.isNotEmpty)
                Text(
                  'Showing ${summary.shortageStudents.length} of ${summary.shortageTotalCount}',
                  style: TextStyle(fontSize: 11, color: colors.textSecondary, fontWeight: FontWeight.w500),
                ),
            ],
          ),
          const SizedBox(height: 10),

          // ── CLEAR FILTER PANEL IMMEDIATELY ABOVE STUDENT SHORTAGE LIST ──
          Card(
            color: colors.surface,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(14),
              side: BorderSide(color: colors.border),
            ),
            child: Padding(
              padding: const EdgeInsets.all(16.0),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Icon(Icons.filter_list, size: 20, color: colors.primary),
                      const SizedBox(width: 8),
                      Text('Shortage Filters', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14, color: colors.textPrimary)),
                      const Spacer(),
                      // Active filter indicator badge
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                        decoration: BoxDecoration(
                          color: colors.primary.withValues(alpha: 0.14),
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: Text(
                          'Rule: < ${_selectedShortageThreshold.toInt()}%',
                          style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: colors.primary),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 14),

                  // Filter Controls: Department, Year of Study, Class, Rule
                  Builder(
                    builder: (context) {
                      // Compute dependent filtered classes
                      final allClasses = summary?.classes ?? [];
                      final filteredClasses = allClasses.where((c) {
                        if (_selectedAttendanceDept != 'All Departments') {
                          if (c.department.toLowerCase() != _selectedAttendanceDept.toLowerCase()) {
                            return false;
                          }
                        }
                        if (_selectedAttendanceYear != 'All Years') {
                          int? filterYear;
                          final yLow = _selectedAttendanceYear.toLowerCase();
                          if (yLow.contains('4') || yLow.contains('iv')) {
                            filterYear = 4;
                          } else if (yLow.contains('3') || yLow.contains('iii')) {
                            filterYear = 3;
                          } else if (yLow.contains('2') || yLow.contains('ii')) {
                            filterYear = 2;
                          } else if (yLow.contains('1') || yLow.contains('i')) {
                            filterYear = 1;
                          }

                          int? classYear;
                          final cName = c.className.toLowerCase();
                          final cYear = c.year.toLowerCase();
                          if (cName.contains('iv') || cName.contains('4') || cYear.contains('iv') || cYear.contains('4')) {
                            classYear = 4;
                          } else if (cName.contains('iii') || cName.contains('3') || cYear.contains('iii') || cYear.contains('3')) {
                            classYear = 3;
                          } else if (cName.contains('ii') || cName.contains('2') || cYear.contains('ii') || cYear.contains('2')) {
                            classYear = 2;
                          } else if (cName.contains('i') || cName.contains('1') || cYear.contains('i') || cYear.contains('1')) {
                            classYear = 1;
                          }

                          if (filterYear != null && classYear != null && classYear != filterYear) {
                            return false;
                          }
                        }
                        return true;
                      }).toList();

                      final deptDropdown = DropdownButtonFormField<String>(
                        key: ValueKey('dept_'),
                        initialValue: _selectedAttendanceDept,
                        isExpanded: true,
                        decoration: InputDecoration(
                          labelText: 'Department',
                          isDense: true,
                          border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
                          contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                        ),
                        items: ['All Departments', ...depts].map((d) => DropdownMenuItem(value: d, child: Text(d, style: const TextStyle(fontSize: 12), overflow: TextOverflow.ellipsis))).toList(),
                        onChanged: (val) {
                          if (val != null) {
                            setState(() {
                              _selectedAttendanceDept = val;
                              _selectedAttendanceClassId = null;
                            });
                            _applyAttendanceFilters();
                          }
                        },
                      );

                      final yearDropdown = DropdownButtonFormField<String>(
                        key: ValueKey('year_'),
                        initialValue: _selectedAttendanceYear,
                        isExpanded: true,
                        decoration: InputDecoration(
                          labelText: 'Year of Study',
                          isDense: true,
                          border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
                          contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                        ),
                        items: ['All Years', 'Year 1', 'Year 2', 'Year 3', 'Year 4'].map((y) => DropdownMenuItem(value: y, child: Text(y, style: const TextStyle(fontSize: 12)))).toList(),
                        onChanged: (val) {
                          if (val != null) {
                            setState(() {
                              _selectedAttendanceYear = val;
                              _selectedAttendanceClassId = null;
                            });
                            _applyAttendanceFilters();
                          }
                        },
                      );

                      final classDropdown = DropdownButtonFormField<int?>(
                        key: ValueKey('class_\_\_'),
                        initialValue: _selectedAttendanceClassId,
                        isExpanded: true,
                        decoration: InputDecoration(
                          labelText: 'Class / Section',
                          isDense: true,
                          border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
                          contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                        ),
                        items: [
                          const DropdownMenuItem<int?>(value: null, child: Text('All Classes/Sections', style: TextStyle(fontSize: 12))),
                          ...filteredClasses.map((c) => DropdownMenuItem<int?>(
                            value: c.classId,
                            child: Text(c.className, style: const TextStyle(fontSize: 12), overflow: TextOverflow.ellipsis),
                          )),
                        ],
                        onChanged: (val) {
                          setState(() {
                            _selectedAttendanceClassId = val;
                          });
                          _applyAttendanceFilters();
                        },
                      );

                      final threshDropdown = DropdownButtonFormField<double>(
                        key: ValueKey('thresh_'),
                        initialValue: _selectedShortageThreshold,
                        isExpanded: true,
                        decoration: InputDecoration(
                          labelText: 'Attendance Rule',
                          isDense: true,
                          border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
                          contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                        ),
                        items: const [
                          DropdownMenuItem(value: 70.0, child: Text('< 70% Attendance', style: TextStyle(fontSize: 12))),
                          DropdownMenuItem(value: 75.0, child: Text('< 75% (Default)', style: TextStyle(fontSize: 12))),
                          DropdownMenuItem(value: 80.0, child: Text('< 80% Attendance', style: TextStyle(fontSize: 12))),
                          DropdownMenuItem(value: 85.0, child: Text('< 85% Attendance', style: TextStyle(fontSize: 12))),
                          DropdownMenuItem(value: 90.0, child: Text('< 90% Attendance', style: TextStyle(fontSize: 12))),
                        ],
                        onChanged: (val) {
                          if (val != null) {
                            setState(() {
                              _selectedShortageThreshold = val;
                            });
                            _applyAttendanceFilters();
                          }
                        },
                      );

                      final isMobile = MediaQuery.of(context).size.width < 650;

                      return Column(
                        children: [
                          if (isMobile) ...[
                            deptDropdown,
                            const SizedBox(height: 10),
                            yearDropdown,
                            const SizedBox(height: 10),
                            classDropdown,
                            const SizedBox(height: 10),
                            threshDropdown,
                          ] else ...[
                            Row(
                              children: [
                                Expanded(child: deptDropdown),
                                const SizedBox(width: 10),
                                Expanded(child: yearDropdown),
                              ],
                            ),
                            const SizedBox(height: 10),
                            Row(
                              children: [
                                Expanded(child: classDropdown),
                                const SizedBox(width: 10),
                                Expanded(child: threshDropdown),
                              ],
                            ),
                          ],
                          const SizedBox(height: 10),

                          // Filter Row 3: Student Search & Date Picker
                          Row(
                            children: [
                              // Date Picker button
                              OutlinedButton.icon(
                                onPressed: () async {
                                  final picked = await showDatePicker(
                                    context: context,
                                    initialDate: _selectedAttendanceDate,
                                    firstDate: DateTime(2025),
                                    lastDate: DateTime(2030),
                                  );
                                  if (picked != null) {
                                    setState(() {
                                      _selectedAttendanceDate = picked;
                                    });
                                    _applyAttendanceFilters();
                                  }
                                },
                                icon: const Icon(Icons.calendar_month, size: 16),
                                label: Text(
                                  '${_selectedAttendanceDate.year}-${_selectedAttendanceDate.month.toString().padLeft(2, '0')}-${_selectedAttendanceDate.day.toString().padLeft(2, '0')}',
                                  style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold),
                                ),
                                style: OutlinedButton.styleFrom(
                                  foregroundColor: colors.textPrimary,
                                  side: BorderSide(color: colors.border),
                                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 12),
                                ),
                              ),
                              const SizedBox(width: 10),
                              // Student Search text field
                              Expanded(
                                child: TextField(
                                  controller: _attendanceSearchController,
                                  decoration: InputDecoration(
                                    hintText: 'Search student name / roll...',
                                    hintStyle: TextStyle(fontSize: 12, color: colors.textSecondary),
                                    prefixIcon: Icon(Icons.search, size: 18, color: colors.textSecondary),
                                    suffixIcon: _attendanceSearchController.text.isNotEmpty
                                        ? IconButton(
                                            icon: const Icon(Icons.clear, size: 16),
                                            onPressed: () {
                                              _attendanceSearchController.clear();
                                              _applyAttendanceFilters();
                                            },
                                          )
                                        : null,
                                    isDense: true,
                                    border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
                                    contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                                  ),
                                  style: TextStyle(fontSize: 12, color: colors.textPrimary),
                                  onChanged: (val) => setState(() {}),
                                  onSubmitted: (_) => _applyAttendanceFilters(),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 12),

                          // Action buttons: Reset & Apply
                          Row(
                            mainAxisAlignment: MainAxisAlignment.end,
                            children: [
                              OutlinedButton.icon(
                                onPressed: _clearAttendanceFilters,
                                icon: const Icon(Icons.refresh, size: 15),
                                label: const Text('Reset Filters'),
                                style: OutlinedButton.styleFrom(
                                  foregroundColor: colors.textSecondary,
                                  visualDensity: VisualDensity.compact,
                                ),
                              ),
                              const SizedBox(width: 8),
                              ElevatedButton.icon(
                                onPressed: _applyAttendanceFilters,
                                icon: const Icon(Icons.check, size: 15),
                                label: const Text('Apply'),
                                style: ElevatedButton.styleFrom(
                                  backgroundColor: colors.isDark ? colors.primary : colors.hero,
                                  foregroundColor: colors.isDark ? colors.onPrimary : colors.onHero,
                                  visualDensity: VisualDensity.compact,
                                ),
                              ),
                            ],
                          ),
                        ],
                      );
                    },
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),

          // ── STUDENT SHORTAGE LIST (< THRESHOLD) ──
          if (summary?.shortageStudents.isEmpty ?? true)
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: colors.surface,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: colors.border),
              ),
              child: Center(
                child: Column(
                  children: [
                    const Icon(Icons.verified_user_outlined, color: Color(0xFF16A34A), size: 36),
                    const SizedBox(height: 8),
                    Text(
                      'All enrolled students in the selected scope meet the ${_selectedShortageThreshold.toInt()}% attendance threshold.',
                      textAlign: TextAlign.center,
                      style: TextStyle(color: colors.textPrimary, fontWeight: FontWeight.bold, fontSize: 13),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'No attendance shortages found for the current filter criteria.',
                      style: TextStyle(color: colors.textSecondary, fontSize: 11),
                    ),
                  ],
                ),
              ),
            )
          else ...[
            ...summary!.shortageStudents.map((s) => Card(
              color: colors.surface,
              margin: const EdgeInsets.only(bottom: 8),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(10),
                side: BorderSide(color: colors.border),
              ),
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    CircleAvatar(
                      radius: 18,
                      backgroundColor: const Color(0xFFDC2626).withValues(alpha: 0.12),
                      child: const Icon(Icons.priority_high, color: Color(0xFFDC2626), size: 18),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            '${s.fullName} (${s.rollNumber})',
                            style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.textPrimary),
                          ),
                          const SizedBox(height: 3),
                          Text(
                            '${s.department} · ${s.yearOfStudy} · ${s.className}',
                            style: TextStyle(color: colors.textSecondary, fontSize: 11, fontWeight: FontWeight.w500),
                          ),
                          const SizedBox(height: 3),
                          Text(
                            'Attended ${s.attendedSessions}/${s.totalSessions} sessions · Cumulative: ${s.attendanceRate}%',
                            style: TextStyle(color: colors.textSecondary, fontSize: 11),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(width: 8),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                      decoration: BoxDecoration(
                        color: const Color(0xFFDC2626).withValues(alpha: 0.12),
                        borderRadius: BorderRadius.circular(6),
                      ),
                      child: Text(
                        '${s.attendanceRate}%',
                        style: const TextStyle(fontWeight: FontWeight.bold, color: Color(0xFFDC2626), fontSize: 13),
                      ),
                    ),
                  ],
                ),
              ),
            )),
            if (summary.shortageStudents.length < summary.shortageTotalCount)
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton.icon(
                  onPressed: () {
                    final dateStr = '${_selectedAttendanceDate.year.toString().padLeft(4, '0')}-${_selectedAttendanceDate.month.toString().padLeft(2, '0')}-${_selectedAttendanceDate.day.toString().padLeft(2, '0')}';
                    service.fetchAttendanceMonitoring(
                      date: dateStr,
                      department: _selectedAttendanceDept != 'All Departments' ? _selectedAttendanceDept : null,
                      year: _selectedAttendanceYear != 'All Years' ? _selectedAttendanceYear : null,
                      classId: _selectedAttendanceClassId,
                      status: _selectedAttendanceStatus != 'All Statuses' ? _selectedAttendanceStatus : null,
                      search: _attendanceSearchController.text.trim().isNotEmpty ? _attendanceSearchController.text.trim() : null,
                      threshold: _selectedShortageThreshold,
                    );
                  },
                  icon: const Icon(Icons.unfold_more, size: 16),
                  label: Text(
                    'Showing ${summary.shortageStudents.length} of ${summary.shortageTotalCount} — Load all ${summary.shortageTotalCount} shortage students',
                    style: TextStyle(fontWeight: FontWeight.w600, color: colors.link),
                  ),
                ),
              ),
          ],
          const SizedBox(height: 24),

          // ── DEPARTMENT / CLASS ATTENDANCE BREAKDOWN ──
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 8,
            runSpacing: 8,
            children: [
              Text(
                'Department / Class Today\'s Attendance',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
              ),
              Wrap(
                spacing: 8,
                runSpacing: 6,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(
                      color: (colors.isDark ? colors.primary : colors.hero).withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      '${_selectedAttendanceDate.year}-${_selectedAttendanceDate.month.toString().padLeft(2, '0')}-${_selectedAttendanceDate.day.toString().padLeft(2, '0')}',
                      style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: colors.textPrimary),
                    ),
                  ),
                  const SizedBox(width: 8),
                  ElevatedButton.icon(
                    onPressed: () => _downloadReport(
                      context,
                      'attendance',
                      'pdf',
                      department: _selectedAttendanceDept != 'All Departments' ? _selectedAttendanceDept : null,
                      year: _selectedAttendanceYear != 'All Years' ? _selectedAttendanceYear : null,
                      classId: _selectedAttendanceClassId,
                      status: _selectedAttendanceStatus != 'All Statuses' ? _selectedAttendanceStatus : null,
                      search: _attendanceSearchController.text.trim().isNotEmpty ? _attendanceSearchController.text.trim() : null,
                    ),
                    icon: const Icon(Icons.picture_as_pdf, size: 15),
                    label: const Text('Export PDF'),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: colors.isDark ? colors.primary : colors.hero,
                      foregroundColor: colors.isDark ? colors.onPrimary : colors.onHero,
                      visualDensity: VisualDensity.compact,
                    ),
                  ),
                ],
              ),
            ],
          ),
          const SizedBox(height: 10),

          if (dgroups.isEmpty)
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: colors.surface,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: colors.border),
              ),
              child: Center(
                child: Column(
                  children: [
                    Icon(Icons.event_busy, size: 40, color: colors.textSecondary),
                    const SizedBox(height: 8),
                    Text('No class attendance records match your filter criteria.', style: TextStyle(fontWeight: FontWeight.bold, color: colors.textPrimary)),
                    const SizedBox(height: 4),
                    Text('Try selecting a different date or clearing the filters above.', style: TextStyle(fontSize: 12, color: colors.textSecondary)),
                  ],
                ),
              ),
            )
          else
            ...dgroups.map((dg) => Card(
              margin: const EdgeInsets.only(bottom: 14),
              color: colors.surface,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(14),
                side: BorderSide(color: colors.border),
              ),
              child: Padding(
                padding: const EdgeInsets.all(16.0),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // Department header row
                    Row(
                      children: [
                        CircleAvatar(
                          radius: 18,
                          backgroundColor: colors.primary.withValues(alpha: 0.14),
                          child: Icon(Icons.business, size: 18, color: colors.primary),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(dg.department, style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: colors.textPrimary)),
                              const SizedBox(height: 2),
                              Text('HOD: ${dg.hodName} • Enrolled: ${dg.totalEnrolled}', style: TextStyle(fontSize: 11, color: colors.textSecondary)),
                            ],
                          ),
                        ),
                        if (dg.attendanceRate != null)
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                            decoration: BoxDecoration(
                              color: const Color(0xFF16A34A).withValues(alpha: 0.12),
                              borderRadius: BorderRadius.circular(6),
                            ),
                            child: Text(
                              '${dg.attendanceRate!.toStringAsFixed(1)}%',
                              style: const TextStyle(fontWeight: FontWeight.bold, color: Color(0xFF16A34A), fontSize: 13),
                            ),
                          ),
                      ],
                    ),
                    const SizedBox(height: 12),
                    const Divider(height: 1),
                    const SizedBox(height: 12),

                    // Class list inside department
                    ...dg.classes.map((c) {
                      final isClassExpanded = _expandedClassIds.contains(c.classId);
                      return Container(
                        margin: const EdgeInsets.only(bottom: 10),
                        decoration: BoxDecoration(
                          color: colors.background,
                          borderRadius: BorderRadius.circular(10),
                          border: Border.all(color: colors.border),
                        ),
                        child: Column(
                          children: [
                            InkWell(
                              borderRadius: BorderRadius.circular(10),
                              onTap: () {
                                setState(() {
                                  if (isClassExpanded) {
                                    _expandedClassIds.remove(c.classId);
                                  } else {
                                    _expandedClassIds.add(c.classId);
                                  }
                                });
                              },
                              child: Padding(
                                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                                child: Row(
                                  children: [
                                    Expanded(
                                      child: Column(
                                        crossAxisAlignment: CrossAxisAlignment.start,
                                        children: [
                                          Wrap(
                                            spacing: 8,
                                            runSpacing: 4,
                                            crossAxisAlignment: WrapCrossAlignment.center,
                                            children: [
                                              Text(c.className, style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.textPrimary)),
                                              Container(
                                                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1),
                                                decoration: BoxDecoration(
                                                  color: colors.primary.withValues(alpha: 0.14),
                                                  borderRadius: BorderRadius.circular(4),
                                                ),
                                                child: Text(c.year, style: TextStyle(fontSize: 10, color: colors.primary, fontWeight: FontWeight.w600)),
                                              ),
                                            ],
                                          ),
                                          const SizedBox(height: 4),
                                          Text(
                                            'Enrolled: ${c.totalEnrolled}   Sessions: ${c.sessionsTodayCount}   Present + OD (credited): ${c.presentCount}   Absent: ${c.absentCount}',
                                            style: TextStyle(fontSize: 11, color: colors.textSecondary),
                                          ),
                                        ],
                                      ),
                                    ),
                                    Column(
                                      crossAxisAlignment: CrossAxisAlignment.end,
                                      children: [
                                        if (c.attendancePercentage != null)
                                          Text(
                                            '${c.attendancePercentage!.toStringAsFixed(1)}%',
                                            style: TextStyle(
                                              fontWeight: FontWeight.bold,
                                              fontSize: 13,
                                              color: c.attendancePercentage! >= 75.0 ? const Color(0xFF16A34A) : const Color(0xFFDC2626),
                                            ),
                                          ),
                                        const SizedBox(height: 2),
                                        Container(
                                          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                          decoration: BoxDecoration(
                                            color: (c.statusLabel == 'Completed'
                                                    ? colors.present
                                                    : (c.statusLabel == 'No sessions today' ? colors.textMuted : colors.warning))
                                                .withValues(alpha: 0.14),
                                            borderRadius: BorderRadius.circular(4),
                                          ),
                                          child: Text(
                                            c.statusLabel,
                                            style: TextStyle(
                                              fontSize: 10,
                                              fontWeight: FontWeight.bold,
                                              color: c.statusLabel == 'Completed'
                                                  ? colors.present
                                                  : (c.statusLabel == 'No sessions today' ? colors.textMuted : colors.warning),
                                            ),
                                          ),
                                        ),
                                      ],
                                    ),
                                    const SizedBox(width: 6),
                                    Icon(isClassExpanded ? Icons.keyboard_arrow_up : Icons.keyboard_arrow_down, size: 18, color: colors.textSecondary),
                                  ],
                                ),
                              ),
                            ),
                            // Detailed student roster if expanded
                            if (isClassExpanded) ...[
                              const Divider(height: 1),
                              Padding(
                                padding: const EdgeInsets.all(12.0),
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Row(
                                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                      children: [
                                        Expanded(
                                          child: Text(
                                            c.studentsTruncated && !_expandedAttendanceLogs.contains(c.classId)
                                                ? 'Student Attendance Log (${c.studentsTotal} total · showing ${c.students.length < 15 ? c.students.length : 15})'
                                                : 'Student Attendance Log (${c.studentsTotal})',
                                            style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12, color: colors.textPrimary),
                                          ),
                                        ),
                                        if (c.lastUpdatedTime != null)
                                          Text('Updated: ${c.lastUpdatedTime}', style: TextStyle(fontSize: 10, color: colors.textSecondary)),
                                      ],
                                    ),
                                    const SizedBox(height: 8),
                                    if (c.students.isEmpty)
                                      Padding(
                                        padding: const EdgeInsets.symmetric(vertical: 4),
                                        child: Text('No student logs recorded for this class today.', style: TextStyle(fontSize: 11, color: colors.textSecondary, fontStyle: FontStyle.italic)),
                                      )
                                     else ...[
                                       ...(_expandedAttendanceLogs.contains(c.classId) ? c.students : c.students.take(15)).map((st) {
                                         final isPres = st.status == 'PRESENT' || st.status == 'OD';
                                         final isAbs = st.status == 'ABSENT';
                                         return Container(
                                           margin: const EdgeInsets.only(bottom: 4),
                                           padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                           decoration: BoxDecoration(
                                             color: colors.surface,
                                             borderRadius: BorderRadius.circular(4),
                                           ),
                                           child: Row(
                                             children: [
                                               Text(st.rollNumber, style: TextStyle(fontFamily: 'monospace', fontSize: 10, fontWeight: FontWeight.bold, color: colors.textPrimary)),
                                               const SizedBox(width: 8),
                                               Expanded(child: Text(st.fullName, style: TextStyle(fontSize: 11, color: colors.textPrimary))),
                                               Container(
                                                 padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1),
                                                 decoration: BoxDecoration(
                                                   color: (isPres ? colors.present : (isAbs ? colors.error : colors.textMuted)).withValues(alpha: 0.15),
                                                   borderRadius: BorderRadius.circular(3),
                                                 ),
                                                 child: Text(
                                                   st.status,
                                                   style: TextStyle(
                                                     fontSize: 10.5,
                                                     fontWeight: FontWeight.bold,
                                                     color: isPres ? colors.present : (isAbs ? colors.error : colors.textMuted),
                                                   ),
                                                 ),
                                               ),
                                             ],
                                           ),
                                         );
                                       }),
                                       if (c.studentsTotal > 15)
                                         Align(
                                           alignment: Alignment.centerLeft,
                                           child: TextButton(
                                             style: TextButton.styleFrom(visualDensity: VisualDensity.compact),
                                             onPressed: _loadingClassRosters.contains(c.classId)
                                                 ? null
                                                 : () async {
                                                     if (_expandedAttendanceLogs.contains(c.classId)) {
                                                       setState(() {
                                                         _expandedAttendanceLogs.remove(c.classId);
                                                       });
                                                       return;
                                                     }
                                                     if (c.studentsTruncated) {
                                                       setState(() {
                                                         _loadingClassRosters.add(c.classId);
                                                       });
                                                       final dateStr = '${_selectedAttendanceDate.year.toString().padLeft(4, '0')}-${_selectedAttendanceDate.month.toString().padLeft(2, '0')}-${_selectedAttendanceDate.day.toString().padLeft(2, '0')}';
                                                       await service.fetchFullClassAttendanceStudents(
                                                         classId: c.classId,
                                                         date: dateStr,
                                                         status: _selectedAttendanceStatus != 'All Statuses' ? _selectedAttendanceStatus : null,
                                                         search: _attendanceSearchController.text.trim().isNotEmpty ? _attendanceSearchController.text.trim() : null,
                                                       );
                                                       if (!mounted) return;
                                                       setState(() {
                                                         _loadingClassRosters.remove(c.classId);
                                                         _expandedAttendanceLogs.add(c.classId);
                                                       });
                                                     } else {
                                                       setState(() {
                                                         _expandedAttendanceLogs.add(c.classId);
                                                       });
                                                     }
                                                   },
                                             child: Text(
                                               _loadingClassRosters.contains(c.classId)
                                                   ? 'Loading all ${c.studentsTotal} student logs...'
                                                   : (_expandedAttendanceLogs.contains(c.classId)
                                                       ? 'Show fewer logs'
                                                       : 'Show all ${c.studentsTotal} student logs (+${c.studentsTotal - 15} more)'),
                                               style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: colors.link),
                                             ),
                                           ),
                                         ),
                                     ],
                                  ],
                                ),
                              ),
                            ],
                          ],
                        ),
                      );
                    }),
                  ],
                ),
              ),
            )),

          const SizedBox(height: 20),
          // Unmarked / Missing Sessions
          Text('Missing / Incomplete Class Sessions Today', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary)),
          const SizedBox(height: 8),
          if (summary?.missingSessions.isEmpty ?? true)
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(color: colors.surface, borderRadius: BorderRadius.circular(12), border: Border.all(color: colors.border)),
              child: const Center(child: Text('All scheduled class sessions for today are completed.')),
            )
          else
            ...summary!.missingSessions.map((m) => Card(
              color: colors.surface,
              margin: const EdgeInsets.only(bottom: 8),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10), side: BorderSide(color: colors.border)),
              child: ListTile(
                dense: true,
                leading: const Icon(Icons.schedule, color: Colors.orange),
                title: Text('${m.subject} • ${m.period}'),
                subtitle: Text('Faculty: ${m.faculty} • Department: ${m.department}'),
              ),
            )),
        ],
      ),
    );
  }

  Widget _buildAttendanceMetric(String label, String value, Color accent, IconData icon, dynamic colors) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: colors.border),
      ),
      child: Row(
        children: [
          CircleAvatar(
            radius: 18,
            backgroundColor: accent.withValues(alpha: 0.12),
            child: Icon(icon, color: accent, size: 19),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Text(
                  label,
                  style: TextStyle(fontSize: 11.5, color: colors.textSecondary),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
                const SizedBox(height: 2),
                Text(
                  value,
                  style: TextStyle(fontSize: 19, fontWeight: FontWeight.bold, color: colors.textPrimary),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  // ─────────────────────────────────────────────────────────────────────────
  // Module 5: Reports & Exports
  // ─────────────────────────────────────────────────────────────────────────
  Widget _buildReportsTab(BuildContext context, PrincipalService service) {
    final colors = context.colors;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        _buildReportCard(
          context,
          'College-Wide Attendance Report',
          'Generate and export institutional attendance summaries across all departments for official auditing.',
          Icons.calendar_today,
          () => _downloadReport(context, 'attendance', 'excel'),
          () => _downloadReport(context, 'attendance', 'pdf'),
          colors,
        ),
        const SizedBox(height: 16),
        _buildReportCard(
          context,
          'Department Comparative Performance Summary',
          'High-level oversight of departmental student counts, faculty workloads, and overall attendance rates.',
          Icons.insights,
          () => _downloadReport(context, 'departments', 'excel'),
          () => _downloadReport(context, 'departments', 'pdf'),
          colors,
        ),
        // Custom Attendance Report with selection controls, preview, and exports
        _buildCustomReportSection(context, colors, isDark),
      ],
    );
  }
  // ─────────────────────────────────────────────────────────────────────────
  // Module 5: Custom Attendance Report Methods & Widgets
  // ─────────────────────────────────────────────────────────────────────────

  void _initReportsTab() {
    if (!_hasInitialReportLoad) {
      _hasInitialReportLoad = true;
      _loadReportOptions();
      _generateCustomReportPreview();
    }
  }

  Future<void> _loadReportOptions() async {
    
    final ps = Provider.of<PrincipalService>(context, listen: false);
    final opts = await ps.fetchReportOptions();
    if (mounted && opts != null) {
      setState(() {
        _customReportOptions = opts;
        
        if (opts["default_from_date"] != null) {
          final d = DateTime.tryParse(opts["default_from_date"]);
          if (d != null) _customReportFromDate = d;
        }
        if (opts["default_to_date"] != null) {
          final d = DateTime.tryParse(opts["default_to_date"]);
          if (d != null) _customReportToDate = d;
        }
      });
    } else if (mounted) {
      
    }
  }

  Future<void> _generateCustomReportPreview() async {
    if (_customReportToDate.isBefore(_customReportFromDate)) {
      setState(() => _customReportDateError = "To Date cannot be earlier than From Date.");
      return;
    }
    setState(() {
      _customReportDateError = null;
      _isGeneratingCustomPreview = true;
      _customReportPreviewError = null;
    });

    final ps = Provider.of<PrincipalService>(context, listen: false);
    final fromStr = "${_customReportFromDate.year}-${_customReportFromDate.month.toString().padLeft(2, '0')}-${_customReportFromDate.day.toString().padLeft(2, '0')}";
    final toStr = "${_customReportToDate.year}-${_customReportToDate.month.toString().padLeft(2, '0')}-${_customReportToDate.day.toString().padLeft(2, '0')}";

    final deptParam = (_customReportScope == "college") ? "All Departments" : _customReportDept;
    final classIdParam = (_customReportScope == "class") ? _customReportClassId : null;

    final res = await ps.fetchCustomReportPreview(
      fromDate: fromStr,
      toDate: toStr,
      department: deptParam,
      year: _customReportYear,
      classId: classIdParam,
      status: _customReportStatus,
    );

    if (mounted) {
      setState(() {
        _isGeneratingCustomPreview = false;
        if (res != null) {
          _customReportPreview = res;
          _customReportPreviewError = null;
        } else {
          _customReportPreviewError = ps.errorMessage ?? "Failed to load report preview.";
        }
      });
    }
  }

  Future<void> _downloadCustomReport(String format) async {
    if (_isExporting) return;
    if (_customReportToDate.isBefore(_customReportFromDate)) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text("Invalid date range: To Date cannot be earlier than From Date.")),
      );
      return;
    }

    setState(() => _isExporting = true);
    final ps = Provider.of<PrincipalService>(context, listen: false);

    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Row(
        children: [
          const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)),
          const SizedBox(width: 12),
          Text("Generating custom $format report..."),
        ],
      ),
      duration: const Duration(seconds: 2),
    ));

    final fromStr = "${_customReportFromDate.year}-${_customReportFromDate.month.toString().padLeft(2, '0')}-${_customReportFromDate.day.toString().padLeft(2, '0')}";
    final toStr = "${_customReportToDate.year}-${_customReportToDate.month.toString().padLeft(2, '0')}-${_customReportToDate.day.toString().padLeft(2, '0')}";
    final deptParam = (_customReportScope == "college") ? "All Departments" : _customReportDept;
    final classIdParam = (_customReportScope == "class") ? _customReportClassId : null;

    try {
      final bytes = await ps.downloadCustomReportBytes(
        format: format,
        fromDate: fromStr,
        toDate: toStr,
        department: deptParam,
        year: _customReportYear,
        classId: classIdParam,
        status: _customReportStatus,
      );

      if (!mounted) return;

      if (bytes != null && bytes.isNotEmpty) {
        final ext = format == "excel" ? "xlsx" : "pdf";
        final mimeType = format == "excel"
            ? "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            : "application/pdf";
        final dateTag = fromStr == toStr ? fromStr : "${fromStr}_to_$toStr";
        final fileName = "Go-On_custom_attendance_${dateTag}.$ext";

        final saveResult = await saveFile(bytes, fileName, mimeType: mimeType);
        if (!mounted) return;

        if (saveResult.success) {
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            backgroundColor: const Color(0xFF16A34A),
            content: Text("Report successfully downloaded: ${saveResult.fileName}"),
          ));
        } else {
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            backgroundColor: const Color(0xFFDC2626),
            content: Text("Failed to save report: ${saveResult.errorMessage ?? 'Unknown error'}"),
          ));
        }
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text("Failed to download report: Empty response")),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text("Export error: $e")));
      }
    } finally {
      if (mounted) setState(() => _isExporting = false);
    }
  }

  void _resetCustomReportFilters() {
    setState(() {
      _customReportScope = "college";
      _customReportDept = "All Departments";
      _customReportClassId = null;
      _customReportYear = "All Years";
      _customReportStatus = "All Statuses";
      _customReportFromDate = TimezoneUtils.todayIst();
      _customReportToDate = TimezoneUtils.todayIst();
      _customReportDateError = null;
    });
    _generateCustomReportPreview();
  }

  Widget _buildCustomReportSection(BuildContext context, dynamic colors, bool isDark) {
    final opts = _customReportOptions;
    final deptsList = (opts?["departments"] as List? ?? ["All Departments"]).map((e) => e.toString()).toList();
    final allRawClasses = (opts?["classes"] as List? ?? []);

    // Filter classes belonging to selected department
    final filteredClasses = allRawClasses.where((c) {
      if (_customReportDept == "All Departments") return true;
      return (c["department"]?.toString() ?? "") == _customReportDept;
    }).toList();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SizedBox(height: 24),
        Row(
          children: [
            Container(
              padding: const EdgeInsets.all(8),
              decoration: BoxDecoration(
                color: (colors.isDark ? colors.primary : colors.hero).withValues(alpha: 0.12),
                borderRadius: BorderRadius.circular(10),
              ),
              child: Icon(Icons.tune, color: colors.textPrimary, size: 20),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    "Custom Attendance Report",
                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: 18, color: colors.textPrimary),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    "Configure scope, department, class, year of study, and date range for tailored exports.",
                    style: TextStyle(fontSize: 13, color: colors.textSecondary),
                  ),
                ],
              ),
            ),
          ],
        ),
        const SizedBox(height: 16),

        // Controls Card
        Card(
          color: colors.surface,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14), side: BorderSide(color: colors.border)),
          child: Padding(
            padding: const EdgeInsets.all(18.0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // 1. Scope Selector
                Text("Report Scope", style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.textSecondary)),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 10,
                  runSpacing: 8,
                  children: [
                    ChoiceChip(
                      label: const Text("College-Wide"),
                      selected: _customReportScope == "college",
                      avatar: Icon(
                        Icons.account_balance,
                        size: 16,
                        color: _customReportScope == "college"
                            ? colors.onPrimary
                            : colors.textSecondary,
                      ),
                      onSelected: (val) {
                        if (val) {
                          setState(() {
                            _customReportScope = "college";
                            _customReportDept = "All Departments";
                            _customReportClassId = null;
                          });
                        }
                      },
                    ),
                    ChoiceChip(
                      label: const Text("Specific Department"),
                      selected: _customReportScope == "department",
                      avatar: Icon(
                        Icons.business,
                        size: 16,
                        color: _customReportScope == "department"
                            ? colors.onPrimary
                            : colors.textSecondary,
                      ),
                      onSelected: (val) {
                        if (val) {
                          setState(() {
                            _customReportScope = "department";
                            _customReportClassId = null;
                            if (_customReportDept == "All Departments" && deptsList.length > 1) {
                              _customReportDept = deptsList[1];
                            }
                          });
                        }
                      },
                    ),
                    ChoiceChip(
                      label: const Text("Specific Class / Section"),
                      selected: _customReportScope == "class",
                      avatar: Icon(
                        Icons.class_outlined,
                        size: 16,
                        color: _customReportScope == "class"
                            ? colors.onPrimary
                            : colors.textSecondary,
                      ),
                      onSelected: (val) {
                        if (val) {
                          setState(() {
                            _customReportScope = "class";
                            if (_customReportDept == "All Departments" && deptsList.length > 1) {
                              _customReportDept = deptsList[1];
                            }
                          });
                        }
                      },
                    ),
                  ],
                ),
                const SizedBox(height: 16),

                // 2. Selectors Grid (Department, Class, Year, Status)
                LayoutBuilder(
                  builder: (ctx, constraints) {
                    final isNarrow = constraints.maxWidth < 600;
                    final bool deptDisabled = _customReportScope == "college";
                    final bool classDisabled = _customReportScope != "class";
                    final Color dropBg = isDark ? colors.surfaceElevated : colors.surface;
                    return Wrap(
                      spacing: 12,
                      runSpacing: 12,
                      children: [
                        // Department Dropdown
                        SizedBox(
                          width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 36) / 4,
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text("Department", style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: deptDisabled ? colors.disabledText : colors.textSecondary)),
                              const SizedBox(height: 6),
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                                decoration: BoxDecoration(
                                  color: deptDisabled ? colors.surfaceMuted.withValues(alpha: 0.7) : Colors.transparent,
                                  border: Border.all(color: deptDisabled ? colors.border : colors.borderStrong),
                                  borderRadius: BorderRadius.circular(10),
                                ),
                                child: DropdownButtonHideUnderline(
                                  child: DropdownButton<String>(
                                    isExpanded: true,
                                    dropdownColor: dropBg,
                                    style: TextStyle(fontSize: 14, color: deptDisabled ? colors.disabledText : colors.textPrimary),
                                    disabledHint: Text(
                                      deptsList.contains(_customReportDept) ? _customReportDept : deptsList.first,
                                      overflow: TextOverflow.ellipsis,
                                      style: TextStyle(fontSize: 14, color: colors.disabledText),
                                    ),
                                    iconEnabledColor: colors.textSecondary,
                                    iconDisabledColor: colors.disabledText,
                                    value: deptsList.contains(_customReportDept) ? _customReportDept : deptsList.first,
                                    items: deptsList.map((d) => DropdownMenuItem(value: d, child: Text(d, overflow: TextOverflow.ellipsis))).toList(),
                                    onChanged: deptDisabled ? null : (val) {
                                      if (val != null) {
                                        setState(() {
                                          _customReportDept = val;
                                          _customReportClassId = null; // Clear invalid class on dept change
                                        });
                                      }
                                    },
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ),

                        // Class / Section Dropdown
                        SizedBox(
                          width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 36) / 4,
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text("Class / Section", style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: classDisabled ? colors.disabledText : colors.textSecondary)),
                              const SizedBox(height: 6),
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                                decoration: BoxDecoration(
                                  color: classDisabled ? colors.surfaceMuted.withValues(alpha: 0.7) : Colors.transparent,
                                  border: Border.all(color: classDisabled ? colors.border : colors.borderStrong),
                                  borderRadius: BorderRadius.circular(10),
                                ),
                                child: DropdownButtonHideUnderline(
                                  child: DropdownButton<int?>(
                                    isExpanded: true,
                                    dropdownColor: dropBg,
                                    style: TextStyle(fontSize: 14, color: classDisabled ? colors.disabledText : colors.textPrimary),
                                    disabledHint: Text(
                                      "All Classes / Sections",
                                      overflow: TextOverflow.ellipsis,
                                      style: TextStyle(fontSize: 14, color: colors.disabledText),
                                    ),
                                    iconEnabledColor: colors.textSecondary,
                                    iconDisabledColor: colors.disabledText,
                                    value: _customReportClassId,
                                    items: [
                                      const DropdownMenuItem<int?>(value: null, child: Text("All Classes / Sections")),
                                      ...filteredClasses.map((c) => DropdownMenuItem<int?>(
                                        value: c["id"] as int,
                                        child: Text(c["name"]?.toString() ?? "Class ${c['id']}", overflow: TextOverflow.ellipsis),
                                      )),
                                    ],
                                    onChanged: classDisabled ? null : (val) {
                                      setState(() => _customReportClassId = val);
                                    },
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ),

                        // Year of Study Dropdown
                        SizedBox(
                          width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 36) / 4,
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text("Year of Study", style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),
                              const SizedBox(height: 6),
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                                decoration: BoxDecoration(
                                  border: Border.all(color: colors.borderStrong),
                                  borderRadius: BorderRadius.circular(10),
                                ),
                                child: DropdownButtonHideUnderline(
                                  child: DropdownButton<String>(
                                    isExpanded: true,
                                    dropdownColor: dropBg,
                                    style: TextStyle(fontSize: 14, color: colors.textPrimary),
                                    value: _customReportYear,
                                    items: const [
                                      DropdownMenuItem(value: "All Years", child: Text("All Years")),
                                      DropdownMenuItem(value: "1st Year", child: Text("1st Year")),
                                      DropdownMenuItem(value: "2nd Year", child: Text("2nd Year")),
                                      DropdownMenuItem(value: "3rd Year", child: Text("3rd Year")),
                                      DropdownMenuItem(value: "4th Year", child: Text("4th Year")),
                                    ],
                                    onChanged: (val) {
                                      if (val != null) setState(() => _customReportYear = val);
                                    },
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ),

                        // Attendance Status Dropdown
                        SizedBox(
                          width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 36) / 4,
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text("Attendance Status", style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),
                              const SizedBox(height: 6),
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                                decoration: BoxDecoration(
                                  border: Border.all(color: colors.borderStrong),
                                  borderRadius: BorderRadius.circular(10),
                                ),
                                child: DropdownButtonHideUnderline(
                                  child: DropdownButton<String>(
                                    isExpanded: true,
                                    dropdownColor: dropBg,
                                    style: TextStyle(fontSize: 14, color: colors.textPrimary),
                                    value: _customReportStatus,
                                    items: const [
                                      DropdownMenuItem(value: "All Statuses", child: Text("All Statuses")),
                                      DropdownMenuItem(value: "Present", child: Text("Present Only")),
                                      DropdownMenuItem(value: "Absent", child: Text("Absent Only")),
                                    ],
                                    onChanged: (val) {
                                      if (val != null) setState(() => _customReportStatus = val);
                                    },
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    );
                  },
                ),
                const SizedBox(height: 16),

                // 3. Date Range Selector
                Row(
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text("From Date", style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),
                          const SizedBox(height: 6),
                          OutlinedButton.icon(
                            style: OutlinedButton.styleFrom(
                              alignment: Alignment.centerLeft,
                              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 12),
                              side: BorderSide(color: colors.border),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                            ),
                            icon: Icon(Icons.calendar_month, size: 15, color: colors.primary),
                            label: FittedBox(
                              fit: BoxFit.scaleDown,
                              alignment: Alignment.centerLeft,
                              child: Text(
                                "${_customReportFromDate.year}-${_customReportFromDate.month.toString().padLeft(2, '0')}-${_customReportFromDate.day.toString().padLeft(2, '0')}",
                                maxLines: 1,
                                style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13, color: colors.textPrimary),
                              ),
                            ),
                            onPressed: () async {
                              final picked = await showDatePicker(
                                context: context,
                                initialDate: _customReportFromDate,
                                firstDate: DateTime(2025),
                                lastDate: DateTime(2030),
                              );
                              if (picked != null) {
                                setState(() {
                                  _customReportFromDate = picked;
                                  if (_customReportToDate.isBefore(_customReportFromDate)) {
                                    _customReportDateError = "To Date cannot be earlier than From Date.";
                                  } else {
                                    _customReportDateError = null;
                                  }
                                });
                              }
                            },
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text("To Date", style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),
                          const SizedBox(height: 6),
                          OutlinedButton.icon(
                            style: OutlinedButton.styleFrom(
                              alignment: Alignment.centerLeft,
                              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 12),
                              side: BorderSide(color: colors.border),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                            ),
                            icon: Icon(Icons.calendar_month, size: 15, color: colors.primary),
                            label: FittedBox(
                              fit: BoxFit.scaleDown,
                              alignment: Alignment.centerLeft,
                              child: Text(
                                "${_customReportToDate.year}-${_customReportToDate.month.toString().padLeft(2, '0')}-${_customReportToDate.day.toString().padLeft(2, '0')}",
                                maxLines: 1,
                                style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13, color: colors.textPrimary),
                              ),
                            ),
                            onPressed: () async {
                              final picked = await showDatePicker(
                                context: context,
                                initialDate: _customReportToDate,
                                firstDate: DateTime(2025),
                                lastDate: DateTime(2030),
                              );
                              if (picked != null) {
                                setState(() {
                                  _customReportToDate = picked;
                                  if (_customReportToDate.isBefore(_customReportFromDate)) {
                                    _customReportDateError = "To Date cannot be earlier than From Date.";
                                  } else {
                                    _customReportDateError = null;
                                  }
                                });
                              }
                            },
                          ),
                        ],
                      ),
                    ),
                  ],
                ),

                // Date Error Warning
                if (_customReportDateError != null) ...[
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      const Icon(Icons.error_outline, size: 16, color: Color(0xFFDC2626)),
                      const SizedBox(width: 6),
                      Text(_customReportDateError!, style: const TextStyle(fontSize: 12, color: Color(0xFFDC2626), fontWeight: FontWeight.w600)),
                    ],
                  ),
                ],
                const SizedBox(height: 18),

                // Action Buttons (Generate Preview & Reset)
                LayoutBuilder(
                  builder: (ctx, btnConstraints) {
                    final isNarrowBtn = btnConstraints.maxWidth < 500;
                    final previewBtn = ElevatedButton.icon(
                      style: ElevatedButton.styleFrom(
                        backgroundColor: isDark ? colors.primary : colors.hero,
                        foregroundColor: isDark ? colors.onPrimary : colors.onHero,
                        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 11),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                        visualDensity: VisualDensity.compact,
                      ),
                      onPressed: (_isGeneratingCustomPreview || _customReportDateError != null)
                          ? null
                          : _generateCustomReportPreview,
                      icon: _isGeneratingCustomPreview
                          ? SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: isDark ? colors.onPrimary : colors.onHero))
                          : const Icon(Icons.visibility_outlined, size: 17),
                      label: FittedBox(
                        fit: BoxFit.scaleDown,
                        child: Text(_isGeneratingCustomPreview ? "Generating..." : "Generate Preview"),
                      ),
                    );
                    final resetBtn = OutlinedButton.icon(
                      style: OutlinedButton.styleFrom(
                        foregroundColor: colors.textPrimary,
                        side: BorderSide(color: colors.border),
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 11),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                        visualDensity: VisualDensity.compact,
                      ),
                      onPressed: _resetCustomReportFilters,
                      icon: const Icon(Icons.restart_alt, size: 17),
                      label: const FittedBox(
                        fit: BoxFit.scaleDown,
                        child: Text("Reset Filters"),
                      ),
                    );
                    if (isNarrowBtn) {
                      return Row(
                        children: [
                          Expanded(flex: 3, child: previewBtn),
                          const SizedBox(width: 10),
                          Expanded(flex: 2, child: resetBtn),
                        ],
                      );
                    }
                    return Row(
                      children: [
                        previewBtn,
                        const SizedBox(width: 12),
                        resetBtn,
                      ],
                    );
                  },
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 18),

        // Preview Area
        _buildPreviewDisplay(context, colors, isDark),
      ],
    );
  }

  Widget _buildPreviewDisplay(BuildContext context, dynamic colors, bool isDark) {
    if (_isGeneratingCustomPreview) {
      return Card(
        color: colors.surface,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14), side: BorderSide(color: colors.border)),
        child: const Padding(
          padding: EdgeInsets.all(40.0),
          child: Center(
            child: Column(
              children: [
                CircularProgressIndicator(),
                SizedBox(height: 14),
                Text("Retrieving authoritative attendance records and computing preview..."),
              ],
            ),
          ),
        ),
      );
    }

    if (_customReportPreviewError != null) {
      return Card(
        color: colors.surface,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14), side: BorderSide(color: colors.border)),
        child: Padding(
          padding: const EdgeInsets.all(24.0),
          child: Column(
            children: [
              const Icon(Icons.warning_amber_rounded, size: 36, color: Color(0xFFDC2626)),
              const SizedBox(height: 10),
              Text(_customReportPreviewError!, style: TextStyle(color: colors.textPrimary, fontWeight: FontWeight.bold)),
              const SizedBox(height: 12),
              ElevatedButton(onPressed: _generateCustomReportPreview, child: const Text("Retry Preview")),
            ],
          ),
        ),
      );
    }

    final p = _customReportPreview;
    if (p == null) {
      return const SizedBox.shrink();
    }

    final records = (p["records"] as List? ?? []);
    final summaries = (p["class_summaries"] as List? ?? []);
    final totalStudents = p["total_students"] ?? 0;
    final totalSessions = p["total_sessions"] ?? 0;
    final presentCount = p["present_count"] ?? 0;
    final absentCount = p["absent_count"] ?? 0;
    final attRate = p["attendance_rate"] ?? 0.0;
    final fromDate = p["from_date"] ?? "";
    final toDate = p["to_date"] ?? "";
    final dateDisplay = (fromDate == toDate) ? fromDate : "$fromDate to $toDate";

    return Card(
      color: colors.surface,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14), side: BorderSide(color: colors.border)),
      child: Padding(
        padding: EdgeInsets.all(MediaQuery.of(context).size.width < 600 ? 14.0 : 18.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Preview Header
            LayoutBuilder(
              builder: (ctx, constraints) {
                final isNarrow = constraints.maxWidth < 700;
                final titleWidget = Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Container(
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(
                        color: const Color(0xFF16A34A).withValues(alpha: 0.12),
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: const Icon(Icons.fact_check_outlined, color: Color(0xFF16A34A), size: 20),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Wrap(
                            crossAxisAlignment: WrapCrossAlignment.center,
                            spacing: 8,
                            runSpacing: 4,
                            children: [
                              Text("Report Preview", style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16, color: colors.textPrimary)),
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                                decoration: BoxDecoration(
                                  color: colors.primary.withValues(alpha: 0.1),
                                  borderRadius: BorderRadius.circular(8),
                                ),
                                child: Text(
                                  "${records.length} Records",
                                  style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: colors.primary),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 4),
                          Text(
                            "$dateDisplay • ${p['department']} • ${p['class_name']} • ${p['year']}",
                            style: TextStyle(fontSize: 11.5, color: colors.textSecondary, height: 1.3),
                          ),
                        ],
                      ),
                    ),
                  ],
                );

                final excelBtn = OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(
                    foregroundColor: colors.textPrimary,
                    side: BorderSide(color: colors.border),
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 10),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                    visualDensity: VisualDensity.compact,
                  ),
                  onPressed: records.isEmpty ? null : () => _downloadCustomReport("excel"),
                  icon: const Icon(Icons.table_chart, size: 16, color: Color(0xFF16A34A)),
                  label: const Text("Excel (.xlsx)", style: TextStyle(fontWeight: FontWeight.w600)),
                );
                final pdfBtn = ElevatedButton.icon(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: isDark ? colors.primary : colors.hero,
                    foregroundColor: isDark ? colors.onPrimary : colors.onHero,
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 10),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                    visualDensity: VisualDensity.compact,
                  ),
                  onPressed: records.isEmpty ? null : () => _downloadCustomReport("pdf"),
                  icon: const Icon(Icons.picture_as_pdf, size: 16),
                  label: const Text("Export PDF", style: TextStyle(fontWeight: FontWeight.w600)),
                );

                if (isNarrow) {
                  return Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      titleWidget,
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          Expanded(child: excelBtn),
                          const SizedBox(width: 10),
                          Expanded(child: pdfBtn),
                        ],
                      ),
                    ],
                  );
                }

                return Row(
                  children: [
                    Expanded(child: titleWidget),
                    const SizedBox(width: 16),
                    Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        excelBtn,
                        const SizedBox(width: 10),
                        pdfBtn,
                      ],
                    ),
                  ],
                );
              },
            ),            const SizedBox(height: 16),

            // KPI Summary Metrics
            LayoutBuilder(
              builder: (ctx, constraints) {
                final isNarrow = constraints.maxWidth < 600;
                if (isNarrow) {
                  final halfWidth = (constraints.maxWidth - 10) / 2;
                  return Column(
                    children: [
                      Wrap(
                        spacing: 10,
                        runSpacing: 10,
                        children: [
                          _buildPreviewMetricTile("Total Students", "$totalStudents", Icons.people_outline, colors.textPrimary, halfWidth, colors),
                          _buildPreviewMetricTile("Class Sessions", "$totalSessions", Icons.event_note, colors.textPrimary, halfWidth, colors),
                          _buildPreviewMetricTile("Present + OD (credited)", "$presentCount", Icons.check_circle_outline, const Color(0xFF16A34A), halfWidth, colors),
                          _buildPreviewMetricTile("Absent Marks", "$absentCount", Icons.cancel_outlined, const Color(0xFFDC2626), halfWidth, colors),
                        ],
                      ),
                      const SizedBox(height: 10),
                      Container(
                        width: double.infinity,
                        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                        decoration: BoxDecoration(
                          color: colors.primary.withValues(alpha: 0.07),
                          borderRadius: BorderRadius.circular(10),
                          border: Border.all(color: colors.primary.withValues(alpha: 0.25)),
                        ),
                        child: Row(
                          children: [
                            Icon(Icons.pie_chart_outline, size: 18, color: colors.primary),
                            const SizedBox(width: 8),
                            Expanded(
                              child: Text(
                                "Attendance Rate",
                                style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600, color: colors.textPrimary),
                              ),
                            ),
                            Text(
                              "$attRate%",
                              style: TextStyle(fontSize: 19, fontWeight: FontWeight.bold, color: colors.primary),
                            ),
                          ],
                        ),
                      ),
                    ],
                  );
                }
                final cardWidth = (constraints.maxWidth - 40) / 5;
                return Wrap(
                  spacing: 10,
                  runSpacing: 10,
                  children: [
                    _buildPreviewMetricTile("Total Students", "$totalStudents", Icons.people_outline, colors.textPrimary, cardWidth, colors),
                    _buildPreviewMetricTile("Class Sessions", "$totalSessions", Icons.event_note, colors.textPrimary, cardWidth, colors),
                    _buildPreviewMetricTile("Present + OD (credited)", "$presentCount", Icons.check_circle_outline, const Color(0xFF16A34A), cardWidth, colors),
                    _buildPreviewMetricTile("Absent Marks", "$absentCount", Icons.cancel_outlined, const Color(0xFFDC2626), cardWidth, colors),
                    _buildPreviewMetricTile("Attendance Rate", "$attRate%", Icons.pie_chart_outline, colors.primary, cardWidth, colors),
                  ],
                );
              },
            ),
            const SizedBox(height: 18),

            // Empty State
            if (records.isEmpty) ...[
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(32),
                decoration: BoxDecoration(
                  color: isDark ? colors.surfaceElevated : const Color(0xFFFBF9F7),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: colors.border),
                ),
                child: Column(
                  children: [
                    Icon(Icons.folder_open_outlined, size: 48, color: colors.textSecondary),
                    const SizedBox(height: 12),
                    Text(
                      "No attendance records matched the specified criteria for this date range.",
                      style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14, color: colors.textPrimary),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      "Try selecting a different date range, department, or clearing the class filter.",
                      style: TextStyle(fontSize: 12, color: colors.textSecondary),
                    ),
                  ],
                ),
              ),
            ] else ...[
              // Summary Table / Cards by Class
              if (summaries.isNotEmpty) ...[
                Text("Class Performance Breakdown", style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14, color: colors.textPrimary)),
                const SizedBox(height: 8),
                LayoutBuilder(
                  builder: (ctx, tConstraints) {
                    if (tConstraints.maxWidth < 600) {
                      return Column(
                        children: summaries.map((s) {
                          final statusStr = s["status"]?.toString() ?? "";
                          final isCompleted = statusStr == "Completed";
                          final isNoSess = statusStr.contains("No sessions");
                          final statusColor = isCompleted
                              ? colors.present
                              : (isNoSess ? colors.textSecondary : colors.warning);
                          return Container(
                            width: double.infinity,
                            margin: const EdgeInsets.only(bottom: 10),
                            padding: const EdgeInsets.all(12),
                            decoration: BoxDecoration(
                              color: isDark ? colors.surfaceElevated : const Color(0xFFFAF7F3),
                              borderRadius: BorderRadius.circular(10),
                              border: Border.all(color: colors.border),
                            ),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Expanded(
                                      child: Column(
                                        crossAxisAlignment: CrossAxisAlignment.start,
                                        children: [
                                          Text(
                                            s["class_name"]?.toString() ?? "",
                                            style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13.5, color: colors.textPrimary),
                                          ),
                                          const SizedBox(height: 2),
                                          Text(
                                            "${s['department'] ?? ''} • ${s['year'] ?? ''}",
                                            style: TextStyle(fontSize: 11.5, color: colors.textSecondary),
                                          ),
                                        ],
                                      ),
                                    ),
                                    const SizedBox(width: 8),
                                    Container(
                                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                      decoration: BoxDecoration(
                                        color: statusColor.withValues(alpha: 0.12),
                                        borderRadius: BorderRadius.circular(6),
                                      ),
                                      child: Text(
                                        statusStr,
                                        style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w600, color: statusColor),
                                      ),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 10),
                                Wrap(
                                  spacing: 14,
                                  runSpacing: 10,
                                  children: [
                                    _buildMiniStat("Enrolled", "${s['enrolled']}", colors.textPrimary, colors),
                                    _buildMiniStat("Sessions", "${s['sessions']}", colors.textPrimary, colors),
                                    _buildMiniStat("Present", "${s['present']}", colors.present, colors),
                                    _buildMiniStat("Absent", "${s['absent']}", colors.absent, colors),
                                    _buildMiniStat("Rate", "${s['rate']}", colors.primary, colors),
                                  ],
                                ),
                              ],
                            ),
                          );
                        }).toList(),
                      );
                    }
                    return SingleChildScrollView(
                      scrollDirection: Axis.horizontal,
                      child: DataTable(
                        headingRowColor: WidgetStateProperty.all(isDark ? colors.surfaceElevated : const Color(0xFFF3ECE6)),
                        dataRowMinHeight: 38,
                        dataRowMaxHeight: 44,
                        columnSpacing: 18,
                        columns: const [
                          DataColumn(label: Text("Department", style: TextStyle(fontWeight: FontWeight.bold))),
                          DataColumn(label: Text("Class / Section", style: TextStyle(fontWeight: FontWeight.bold))),
                          DataColumn(label: Text("Year", style: TextStyle(fontWeight: FontWeight.bold))),
                          DataColumn(label: Text("Enrolled", style: TextStyle(fontWeight: FontWeight.bold))),
                          DataColumn(label: Text("Sessions", style: TextStyle(fontWeight: FontWeight.bold))),
                          DataColumn(label: Text("Present", style: TextStyle(fontWeight: FontWeight.bold))),
                          DataColumn(label: Text("Absent", style: TextStyle(fontWeight: FontWeight.bold))),
                          DataColumn(label: Text("Rate (%)", style: TextStyle(fontWeight: FontWeight.bold))),
                          DataColumn(label: Text("Status", style: TextStyle(fontWeight: FontWeight.bold))),
                        ],
                        rows: summaries.map((s) {
                          final statusStr = s["status"]?.toString() ?? "";
                          final isCompleted = statusStr == "Completed";
                          final isNoSess = statusStr.contains("No sessions");
                          return DataRow(
                            cells: [
                              DataCell(Text(s["department"]?.toString() ?? "")),
                              DataCell(Text(s["class_name"]?.toString() ?? "")),
                              DataCell(Text(s["year"]?.toString() ?? "")),
                              DataCell(Text("${s['enrolled']}")),
                              DataCell(Text("${s['sessions']}")),
                              DataCell(Text("${s['present']}", style: const TextStyle(color: Color(0xFF16A34A), fontWeight: FontWeight.bold))),
                              DataCell(Text("${s['absent']}", style: const TextStyle(color: Color(0xFFDC2626), fontWeight: FontWeight.bold))),
                              DataCell(Text("${s['rate']}", style: const TextStyle(fontWeight: FontWeight.bold))),
                              DataCell(Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                decoration: BoxDecoration(
                                color: isCompleted
                                    ? colors.present.withValues(alpha: 0.14)
                                    : (isNoSess ? colors.textMuted.withValues(alpha: 0.14) : colors.warning.withValues(alpha: 0.14)),
                                borderRadius: BorderRadius.circular(6),
                              ),
                              child: Text(
                                statusStr,
                                style: TextStyle(
                                  fontSize: 11,
                                  fontWeight: FontWeight.w600,
                                  color: isCompleted
                                      ? colors.present
                                      : (isNoSess ? colors.textSecondary : colors.warning),
                                ),
                              ),
                            )),
                          ],
                        );
                      }).toList(),
                    ),
                  );
                },
              ),
              ] else ...[
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: isDark ? colors.surfaceElevated : const Color(0xFFFAF7F3),
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(color: colors.border),
                  ),
                  child: Row(
                    children: [
                      Icon(Icons.summarize_outlined, size: 18, color: colors.primary),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          "Summary metrics aggregated across ${records.length} attendance records. Use Excel (.xlsx) or Export PDF above to download the full report.",
                          style: TextStyle(fontSize: 12, color: colors.textSecondary),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ],
          ],
        ),
      ),
    );
  }

  Widget _buildMiniStat(String label, String value, Color color, dynamic colors) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: TextStyle(fontSize: 10, color: colors.textSecondary)),
        const SizedBox(height: 1),
        Text(value, style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: color)),
      ],
    );
  }

  Widget _buildPreviewMetricTile(String title, String value, IconData icon, Color color, double width, dynamic colors) {
    return Container(
      width: width,
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: colors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, size: 16, color: color),
              const SizedBox(width: 6),
              Expanded(child: Text(title, style: TextStyle(fontSize: 11, color: colors.textSecondary), overflow: TextOverflow.ellipsis)),
            ],
          ),
          const SizedBox(height: 6),
          Text(value, style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: color)),
        ],
      ),
    );
  }


  Widget _buildReportCard(
    BuildContext context,
    String title,
    String description,
    IconData icon,
    VoidCallback onExcel,
    VoidCallback onPdf,
    dynamic colors,
  ) {
    return Card(
      color: colors.surface,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14), side: BorderSide(color: colors.border)),
      child: Padding(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                CircleAvatar(backgroundColor: (colors.isDark ? colors.primary : colors.hero).withValues(alpha: 0.12), child: Icon(icon, color: colors.textPrimary)),
                const SizedBox(width: 12),
                Expanded(child: Text(title, style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16, color: colors.textPrimary))),
              ],
            ),
            const SizedBox(height: 8),
            Text(description, style: TextStyle(fontSize: 13, color: colors.textSecondary)),
            const SizedBox(height: 16),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: onExcel,
                    icon: const Icon(Icons.table_chart, size: 16, color: Color(0xFF16A34A)),
                    label: const FittedBox(
                      fit: BoxFit.scaleDown,
                      child: Text('Excel (.xlsx)'),
                    ),
                    style: OutlinedButton.styleFrom(
                      foregroundColor: colors.textPrimary,
                      side: BorderSide(color: colors.border),
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 10),
                      visualDensity: VisualDensity.compact,
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: ElevatedButton.icon(
                    onPressed: onPdf,
                    icon: const Icon(Icons.picture_as_pdf, size: 16),
                    label: const FittedBox(
                      fit: BoxFit.scaleDown,
                      child: Text('Export PDF'),
                    ),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: colors.isDark ? colors.primary : colors.hero,
                      foregroundColor: colors.isDark ? colors.onPrimary : colors.onHero,
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 10),
                      visualDensity: VisualDensity.compact,
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  void _downloadReport(
    BuildContext context,
    String type,
    String format, {
    String? department,
    String? year,
    int? classId,
    String? status,
    String? search,
    String? date,
  }) async {
    if (_isExporting) return;
    setState(() {
      _isExporting = true;
    });

    final ps = Provider.of<PrincipalService>(context, listen: false);
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Row(
        children: [
          const SizedBox(
            width: 16,
            height: 16,
            child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
          ),
          const SizedBox(width: 12),
          Text('Generating $format report for $type...'),
        ],
      ),
      duration: const Duration(seconds: 2),
    ));

    try {
      final dateStr = date ?? (type == 'attendance' ? '${_selectedAttendanceDate.year.toString().padLeft(4, '0')}-${_selectedAttendanceDate.month.toString().padLeft(2, '0')}-${_selectedAttendanceDate.day.toString().padLeft(2, '0')}' : null);
      final bytes = await ps.downloadReportBytes(
        type: type,
        format: format,
        date: dateStr,
        department: department,
        year: year,
        classId: classId,
        status: status,
        search: search,
      );
      if (!mounted) return;

      if (bytes != null && bytes.isNotEmpty) {
        final ext = format == 'excel' ? 'xlsx' : 'pdf';
        final mimeType = format == 'excel'
            ? 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            : 'application/pdf';
        final fileName = 'Go-On_${type}_report_${dateStr ?? DateTime.now().toIso8601String().substring(0, 10)}.$ext';

        final saveResult = await saveFile(bytes, fileName, mimeType: mimeType);
        if (!mounted) return;

        if (saveResult.success) {
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            backgroundColor: const Color(0xFF16A34A),
            duration: const Duration(seconds: 5),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '${format.toUpperCase()} generated: ${saveResult.fileName}',
                  style: const TextStyle(fontWeight: FontWeight.bold, color: Colors.white),
                ),
                const SizedBox(height: 2),
                Text(
                  'Saved to: ${saveResult.destinationDisplay}',
                  style: const TextStyle(fontSize: 11, color: Colors.white70),
                ),
              ],
            ),
            action: saveResult.canOpen
                ? SnackBarAction(
                    label: 'OPEN',
                    textColor: Colors.yellowAccent,
                    onPressed: () => openFile(saveResult, mimeType: mimeType),
                  )
                : null,
          ));
        } else {
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            content: Text('Failed to save file: ${saveResult.errorMessage ?? "Unknown error"}'),
            backgroundColor: const Color(0xFFDC2626),
          ));
        }
      } else {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
          content: Text('Failed to generate report or dataset is empty.'),
          backgroundColor: Color(0xFFDC2626),
        ));
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
          content: Text('Export error: $e'),
          backgroundColor: const Color(0xFFDC2626),
        ));
      }
    } finally {
      if (mounted) {
        setState(() {
          _isExporting = false;
        });
      }
    }
  }

  // ─────────────────────────────────────────────────────────────────────────
  // Module 6: Communications & Announcements
  // ─────────────────────────────────────────────────────────────────────────
  Widget _buildAnnouncementsTab(BuildContext context, PrincipalService service) {
    final colors = context.colors;
    final isDark = colors.isDark;
    final announcements = service.announcements;

    return Scaffold(
      backgroundColor: Colors.transparent,
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _openCreateAnnouncementDialog(context),
        icon: const Icon(Icons.add),
        label: const Text('Publish Announcement'),
        backgroundColor: colors.primary,
        foregroundColor: isDark ? colors.onPrimary : Colors.white,
      ),
      body: RefreshIndicator(
        onRefresh: () => service.fetchCommunications(),
        child: announcements.isEmpty
            ? Center(child: Text('No announcements published yet.', style: TextStyle(color: colors.textSecondary)))
            : ListView.builder(
                padding: const EdgeInsets.only(left: 16, right: 16, top: 16, bottom: 92),
                itemCount: announcements.length,
                itemBuilder: (context, index) {
                  final a = announcements[index];
                  return Card(
                    margin: const EdgeInsets.only(bottom: 12),
                    color: colors.surface,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12), side: BorderSide(color: colors.border)),
                    child: Padding(
                      padding: const EdgeInsets.all(16.0),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Expanded(
                                child: Text(a.title, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                              ),
                              const SizedBox(width: 8),
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                decoration: BoxDecoration(
                                  color: (a.priority == 'URGENT' ? const Color(0xFFDC2626) : colors.primary).withValues(alpha: 0.12),
                                  borderRadius: BorderRadius.circular(6),
                                ),
                                child: Text(a.priority, style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: a.priority == 'URGENT' ? const Color(0xFFDC2626) : colors.primary)),
                              ),
                            ],
                          ),
                          const SizedBox(height: 6),
                          Text(a.content, style: TextStyle(fontSize: 13, color: colors.textPrimary)),
                          const SizedBox(height: 8),
                          Text('Target: ${a.targetAudience}  •  Posted: ${a.createdAt != null && a.createdAt!.isNotEmpty ? TimezoneUtils.formatIstDateTime(a.createdAt) : ""}', style: TextStyle(fontSize: 11, color: colors.textSecondary)),
                        ],
                      ),
                    ),
                  );
                },
              ),
      ),
    );
  }

  void _openCreateAnnouncementDialog(BuildContext context) {
    final titleController = TextEditingController();
    final contentController = TextEditingController();
    String priority = 'NORMAL';
    String audience = 'ALL';

    showDialog(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          title: const Text('Publish College Announcement'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextField(controller: titleController, decoration: const InputDecoration(labelText: 'Title *')),
                const SizedBox(height: 12),
                TextField(controller: contentController, maxLines: 3, decoration: const InputDecoration(labelText: 'Content *')),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  initialValue: priority,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'Priority'),
                  items: const [
                    DropdownMenuItem(value: 'NORMAL', child: Text('Normal', overflow: TextOverflow.ellipsis)),
                    DropdownMenuItem(value: 'IMPORTANT', child: Text('Important', overflow: TextOverflow.ellipsis)),
                    DropdownMenuItem(value: 'URGENT', child: Text('Urgent', overflow: TextOverflow.ellipsis)),
                  ],
                  onChanged: (val) => setDialogState(() => priority = val ?? 'NORMAL'),
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  initialValue: audience,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'Target Audience'),
                  items: const [
                    DropdownMenuItem(value: 'ALL', child: Text('All (College-wide)', overflow: TextOverflow.ellipsis)),
                    DropdownMenuItem(value: 'HOD', child: Text('HODs Only', overflow: TextOverflow.ellipsis)),
                    DropdownMenuItem(value: 'FACULTY', child: Text('Faculty & Staff', overflow: TextOverflow.ellipsis)),
                    DropdownMenuItem(value: 'STUDENTS', child: Text('Students', overflow: TextOverflow.ellipsis)),
                  ],
                  onChanged: (val) => setDialogState(() => audience = val ?? 'ALL'),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
            ElevatedButton(
              onPressed: () async {
                final t = titleController.text.trim();
                final c = contentController.text.trim();
                if (t.isEmpty || c.isEmpty) return;
                final ps = Provider.of<PrincipalService>(context, listen: false);
                final ok = await ps.createAnnouncement(title: t, content: c, priority: priority, targetAudience: audience);
                if (!mounted) return;
                if (ok) {
                  Navigator.pop(ctx);
                  ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Announcement published successfully!')));
                } else {
                  ScaffoldMessenger.of(ctx).showSnackBar(
                    SnackBar(content: Text(ps.errorMessage ?? 'Failed to publish announcement')),
                  );
                }
              },
              child: const Text('Publish'),
            ),
          ],
        ),
      ),
    );
  }

  // ─────────────────────────────────────────────────────────────────────────
  // Module 7: Support & Helpdesk
  // ─────────────────────────────────────────────────────────────────────────
  Widget _buildSupportTab(BuildContext context, PrincipalService service) {
    final colors = context.colors;
    final isDark = colors.isDark;
    final tickets = service.tickets;

    return Scaffold(
      backgroundColor: Colors.transparent,
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _openCreateTicketDialog(context),
        icon: const Icon(Icons.add),
        label: const Text('New Support Ticket'),
        backgroundColor: colors.primary,
        foregroundColor: isDark ? colors.onPrimary : Colors.white,
      ),
      body: RefreshIndicator(
        onRefresh: () => service.fetchSupportTickets(),
        child: tickets.isEmpty
            ? Center(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.headset_mic_outlined, size: 48, color: colors.textMuted),
                    const SizedBox(height: 12),
                    Text('No support tickets submitted yet.', style: TextStyle(color: colors.textSecondary)),
                  ],
                ),
              )
            : ListView.builder(
                padding: const EdgeInsets.only(left: 16, right: 16, top: 16, bottom: 80),
                itemCount: tickets.length,
                itemBuilder: (context, index) {
                  final t = tickets[index];

                  return Card(
                    margin: const EdgeInsets.only(bottom: 12),
                    color: colors.surface,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12), side: BorderSide(color: colors.border)),
                    child: InkWell(
                      borderRadius: BorderRadius.circular(12),
                      onTap: () {
                        Navigator.push(
                          context,
                          MaterialPageRoute(
                            builder: (_) => PrincipalSupportDetailScreen(ticketId: t.id),
                          ),
                        ).then((_) => service.fetchSupportTickets());
                      },
                      child: Padding(
                        padding: const EdgeInsets.all(14),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                CircleAvatar(
                                  radius: 14,
                                  backgroundColor: colors.primary.withValues(alpha: 0.12),
                                  child: Icon(Icons.confirmation_number_outlined, size: 16, color: colors.primary),
                                ),
                                const SizedBox(width: 8),
                                Text(t.ticketNumber, style: TextStyle(fontWeight: FontWeight.bold, color: colors.primary, fontSize: 13)),
                                const SizedBox(width: 8),
                                if (t.unreadReplies > 0)
                                  Container(
                                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                    decoration: BoxDecoration(color: const Color(0xFFE65100), borderRadius: BorderRadius.circular(4)),
                                    child: Text('${t.unreadReplies} New', style: const TextStyle(color: Colors.white, fontSize: 10, fontWeight: FontWeight.bold)),
                                  ),
                                const Spacer(),
                                Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                  decoration: BoxDecoration(
                                    color: _getStatusColor(t.status).withValues(alpha: 0.15),
                                    borderRadius: BorderRadius.circular(6),
                                  ),
                                  child: Text(
                                    t.status.replaceAll('_', ' '),
                                    style: TextStyle(color: _getStatusColor(t.status), fontWeight: FontWeight.bold, fontSize: 11),
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: 10),
                            Text(
                              t.title,
                              style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14),
                            ),
                            const SizedBox(height: 6),
                            Row(
                              children: [
                                Icon(Icons.category_outlined, size: 13, color: colors.textSecondary),
                                const SizedBox(width: 4),
                                Text(t.category, style: TextStyle(fontSize: 11, color: colors.textSecondary)),
                                const SizedBox(width: 14),
                                Icon(Icons.flag_outlined, size: 13, color: colors.textSecondary),
                                const SizedBox(width: 4),
                                Text('Priority: ${t.priority}', style: TextStyle(fontSize: 11, color: colors.textSecondary)),
                              ],
                            ),
                          ],
                        ),
                      ),
                    ),
                  );
                },
              ),
      ),
    );
  }

  void _openCreateTicketDialog(BuildContext context) {
    final colors = context.colors;
    final isDark = colors.isDark;
    final titleController = TextEditingController();
    final descController = TextEditingController();
    String category = 'Technical Issue';
    String priority = 'NORMAL';

    showDialog(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          title: const Text('Create Principal Support Ticket'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextField(controller: titleController, decoration: const InputDecoration(labelText: 'Title *')),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  initialValue: category,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'Category'),
                  items: const [
                    DropdownMenuItem(value: 'Technical Issue', child: Text('Technical Issue', overflow: TextOverflow.ellipsis)),
                    DropdownMenuItem(value: 'Feature Request', child: Text('Feature Request', overflow: TextOverflow.ellipsis)),
                    DropdownMenuItem(value: 'Data Correction Request', child: Text('Data Correction Request', overflow: TextOverflow.ellipsis)),
                    DropdownMenuItem(value: 'Access or Permission Issue', child: Text('Access or Permission Issue', overflow: TextOverflow.ellipsis)),
                    DropdownMenuItem(value: 'Attendance or Academic Issue', child: Text('Attendance or Academic Issue', overflow: TextOverflow.ellipsis)),
                    DropdownMenuItem(value: 'Reports or Export Problem', child: Text('Reports or Export Problem', overflow: TextOverflow.ellipsis)),
                    DropdownMenuItem(value: 'Notification Problem', child: Text('Notification Problem', overflow: TextOverflow.ellipsis)),
                    DropdownMenuItem(value: 'General Query', child: Text('General Query', overflow: TextOverflow.ellipsis)),
                    DropdownMenuItem(value: 'Other', child: Text('Other', overflow: TextOverflow.ellipsis)),
                  ],
                  onChanged: (val) => setDialogState(() => category = val ?? 'Technical Issue'),
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  initialValue: priority,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'Priority'),
                  items: const [
                    DropdownMenuItem(value: 'LOW', child: Text('Low', overflow: TextOverflow.ellipsis)),
                    DropdownMenuItem(value: 'NORMAL', child: Text('Normal', overflow: TextOverflow.ellipsis)),
                    DropdownMenuItem(value: 'HIGH', child: Text('High', overflow: TextOverflow.ellipsis)),
                    DropdownMenuItem(value: 'URGENT', child: Text('Urgent', overflow: TextOverflow.ellipsis)),
                  ],
                  onChanged: (val) => setDialogState(() => priority = val ?? 'NORMAL'),
                ),
                const SizedBox(height: 12),
                TextField(controller: descController, maxLines: 4, decoration: const InputDecoration(labelText: 'Detailed Description *')),
              ],
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
            ElevatedButton(
              onPressed: () async {
                final t = titleController.text.trim();
                final d = descController.text.trim();
                if (t.isEmpty || d.isEmpty) {
                  ScaffoldMessenger.of(ctx).showSnackBar(
                    const SnackBar(content: Text('Please enter both title and description')),
                  );
                  return;
                }
                final ps = Provider.of<PrincipalService>(context, listen: false);
                final num = await ps.createSupportTicket(title: t, description: d, category: category, priority: priority);
                if (!mounted) return;
                if (num != null) {
                  Navigator.pop(ctx);
                  ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Support Ticket $num submitted to Super Admin!')));
                } else {
                  ScaffoldMessenger.of(ctx).showSnackBar(
                    SnackBar(content: Text(ps.errorMessage ?? 'Failed to submit support ticket')),
                  );
                }
              },
              style: ElevatedButton.styleFrom(
                backgroundColor: colors.primary,
                foregroundColor: isDark ? colors.onPrimary : Colors.white,
              ),
              child: const Text('Submit Ticket'),
            ),
          ],
        ),
      ),
    );
  }

  // ─────────────────────────────────────────────────────────────────────────
  // Module 8: Notifications Sheet
  // ─────────────────────────────────────────────────────────────────────────
  void _openNotificationsSheet(BuildContext context) {
    PrincipalNotificationsSheet.show(
      context,
      onNavigateRoute: (route, data) {
        if (!mounted) return;
        if (route.contains('support')) {
          _tabController.animateTo(5);
        } else if (route.contains('holiday')) {
          HolidayManagementSheet.show(context);
        } else if (route.contains('announcement') || route.contains('admin')) {
          _tabController.animateTo(4);
        } else if (route.contains('attendance')) {
          _tabController.animateTo(2);
        }
      },
    );
  }

  // ─────────────────────────────────────────────────────────────────────────
  // Module 9: Audit Trail Dialog
  // ─────────────────────────────────────────────────────────────────────────
  void _openAuditTrailDialog(BuildContext context) async {
    final ps = Provider.of<PrincipalService>(context, listen: false);
    final logs = await ps.fetchAuditLogs();

    if (!mounted) return;
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Activity Audit Trail'),
        content: Container(
          constraints: const BoxConstraints(maxWidth: 500),
          width: double.maxFinite,
          height: 400,
          child: logs.isEmpty
              ? const Center(child: Text('No activity records found.'))
              : ListView.builder(
                  itemCount: logs.length,
                  itemBuilder: (_, index) {
                    final l = logs[index];
                    return ListTile(
                      dense: true,
                      leading: const Icon(Icons.history, size: 18),
                      title: Text(l.action, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
                      subtitle: Text('${l.details}\n${l.createdAt != null && l.createdAt!.isNotEmpty ? TimezoneUtils.formatIstDateTime(l.createdAt) : ""}', style: const TextStyle(fontSize: 11)),
                    );
                  },
                ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Close')),
        ],
      ),
    );
  }

  // ─────────────────────────────────────────────────────────────────────────
  // Module 10: My Preferences Dialog
  // ─────────────────────────────────────────────────────────────────────────
  void _openPreferencesDialog(BuildContext context) async {
    final ps = Provider.of<PrincipalService>(context, listen: false);
    final pref = await ps.fetchPreferences();

    if (!mounted) return;
    bool emailAlerts = pref?.emailAlerts ?? true;
    bool dailyDigest = pref?.dailyDigest ?? true;
    int threshold = pref?.shortageThreshold ?? 75;

    showDialog(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          title: const Text('My Preferences'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              SwitchListTile(
                title: const Text('Email Notifications'),
                subtitle: const Text('Receive security and ticket alerts'),
                value: emailAlerts,
                onChanged: (val) => setDialogState(() => emailAlerts = val),
              ),
              SwitchListTile(
                title: const Text('Daily Executive Digest'),
                subtitle: const Text('Morning summary of campus attendance'),
                value: dailyDigest,
                onChanged: (val) => setDialogState(() => dailyDigest = val),
              ),
              ListTile(
                title: const Text('Shortage Alert Threshold'),
                subtitle: Text('Flag students below $threshold% attendance'),
                trailing: DropdownButton<int>(
                  value: threshold,
                  items: const [
                    DropdownMenuItem(value: 70, child: Text('70%')),
                    DropdownMenuItem(value: 75, child: Text('75%')),
                    DropdownMenuItem(value: 80, child: Text('80%')),
                  ],
                  onChanged: (val) => setDialogState(() => threshold = val ?? 75),
                ),
              ),
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
            ElevatedButton(
              onPressed: () async {
                final ok = await ps.updatePreferences(
                  emailAlerts: emailAlerts,
                  dailyDigest: dailyDigest,
                  shortageThreshold: threshold,
                );
                if (!mounted) return;
                if (ok) {
                  Navigator.pop(ctx);
                  ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Preferences updated!')));
                } else {
                  ScaffoldMessenger.of(ctx).showSnackBar(
                    SnackBar(content: Text(ps.errorMessage ?? 'Failed to update preferences')),
                  );
                }
              },
              child: const Text('Save'),
            ),
          ],
        ),
      ),
    );
  }

  void _handleLogout(BuildContext context) async {
    final confirm = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Sign Out'),
        content: const Text('Are you sure you want to sign out of the Principal Portal?'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          ElevatedButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: ElevatedButton.styleFrom(backgroundColor: Colors.red, foregroundColor: Colors.white),
            child: const Text('Sign Out'),
          ),
        ],
      ),
    );

    if (confirm == true && mounted) {
      await Provider.of<AuthService>(context, listen: false).logout();
      if (mounted) {
        Navigator.of(context).pushAndRemoveUntil(
          MaterialPageRoute(builder: (_) => const LoginScreen()),
          (route) => false,
        );
      }
    }
  }

  Color _getStatusColor(String status) {
    switch (status.toUpperCase()) {
      case 'NEW':
        return const Color(0xFFE65100);
      case 'OPEN':
      case 'IN_PROGRESS':
        return const Color(0xFF0284C7);
      case 'WAITING_FOR_PRINCIPAL':
        return const Color(0xFF7C3AED);
      case 'RESOLVED':
        return const Color(0xFF16A34A);
      case 'CLOSED':
      default:
        return const Color(0xFF64748B);
    }
  }
}
