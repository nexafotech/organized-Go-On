import '../../core/services/automation_service.dart';
import '../../models/hod_models.dart';
import '../../models/student_model.dart';

import 'hod_department_reports_screen.dart';
import 'hod_profile_screen.dart';

import 'dart:async';

import 'package:flutter/material.dart';

import 'package:provider/provider.dart';

import '../../core/theme/app_theme.dart';

import '../../core/theme/app_tokens.dart';

import '../../core/theme/theme_service.dart';

import '../../services/auth_service.dart';

import '../../services/hod_service.dart';

import '../../services/sync_service.dart';

import '../../auth/screens/login_screen.dart';

import '../../widgets/widgets.dart';


import 'package:flutter/foundation.dart';

import 'hod_substitution_sheet.dart';

import 'hod_support_detail_screen.dart';

import 'hod_student_detail_sheet.dart';
import 'hod_messages_sheet.dart';
import 'hod_notifications_sheet.dart';
import '../../services/notification_service.dart';
import '../../core/network/api_client.dart';
import '../../widgets/holiday/holiday_management_sheet.dart';
import '../../auth/widgets/change_password_dialog.dart';

import '../../core/utils/file_saver.dart';

import '../../faculty/screens/faculty_attendance_entry_screen.dart';

import '../../utils/timezone_utils.dart';



class HodDashboardScreen extends StatefulWidget {

  const HodDashboardScreen({Key? key}) : super(key: key);



  @override

  State<HodDashboardScreen> createState() => _HodDashboardScreenState();

}



class _HodDashboardScreenState extends State<HodDashboardScreen> {
  final ValueNotifier<int> _subRouteTick = ValueNotifier<int>(0);

  @override
  void setState(VoidCallback fn) {
    super.setState(fn);
    if (mounted) {
      _subRouteTick.value++;
    }
  }

  void _onAutomationTabChanged() {
    final idx = AutomationBridge.tabNotifier.value;
    if (idx != null && idx >= 0 && idx < 4 && mounted) {
      setState(() {
        _currentNavIndex = idx;
      });
      _refreshSelectedTab(idx);
    }
  }

  void _onAutomationFeature() {
    final feat = AutomationBridge.featureNotifier.value;
    if (feat == null || !mounted) return;
    if (feat == 'SUBSTITUTION_SHEET') {
      showModalBottomSheet(
        context: context,
        isScrollControlled: true,
        backgroundColor: Colors.transparent,
        builder: (_) => const HodSubstitutionSheet(),
      );
    } else if (feat == 'NOTIFICATIONS') {
      HodNotificationsSheet.show(context);
    } else if (feat == 'MESSAGES') {
      HodDepartmentMessagesSheet.show(context);
    } else if (feat == 'PROFILE') {
      Navigator.of(context).push(MaterialPageRoute(builder: (_) => const HodProfileScreen()));
    }
  }


  // Department Reports & Exports State

  bool _isTodayClassesExpanded = false;

  bool _attFiltersExpanded = true;

  int? _attReportClassId;

  DateTime _attReportFromDate = TimezoneUtils.todayIst();

  DateTime _attReportToDate = TimezoneUtils.todayIst();

  String _attReportYear = 'All Years';

  int? _attReportSubjectId;

  int? _attReportFacultyId;

  String _attReportStatus = 'All Statuses';

  final TextEditingController _attReportSearchController = TextEditingController();

  String? _attReportDateError;

  bool _isGeneratingAttPreview = false;

  Map<String, dynamic>? _attPreview;

  String? _attPreviewError;



  bool _subFiltersExpanded = true;

  int? _subReportClassId;

  DateTime? _subReportFromDate;

  DateTime? _subReportToDate;

  int? _subReportOriginalFacultyId;

  int? _subReportSubstituteFacultyId;

  int? _subReportSubjectId;

  String _subReportStatus = 'All Statuses';

  String? _subReportDateError;

  bool _isGeneratingSubPreview = false;

  Map<String, dynamic>? _subPreview;

  String? _subPreviewError;



  Map<String, dynamic>? _reportFilterOptions;

  List<Map<String, dynamic>> _filteredSubjectsForClass = [];



  int _currentNavIndex = 0;

  bool _isExporting = false;

  String _selectedTimetableDay = 'MONDAY';

  int? _selectedTimetableClassId;

  final TextEditingController _studentSearchController = TextEditingController();

  bool _isExportingStudents = false;

  String _studentSearchQuery = '';

  int? _selectedClassFilter;

  bool _shortageOnly = false;

  String _substitutionFilterScope = 'all';

  bool _isMyTeachingTimetable = false;

  bool _isDepartmentTimetable = true;

  bool _myTeachingWeeklyMatrix = true;

  bool _showAllUnmarkedClasses = false;



  static const List<String> _weekdays = [

    'MONDAY',

    'TUESDAY',

    'WEDNESDAY',

    'THURSDAY',

    'FRIDAY',

    'SATURDAY',

    'SUNDAY',

  ];



  @override

  void initState() {

    super.initState();
    AutomationBridge.tabNotifier.addListener(_onAutomationTabChanged);
    AutomationBridge.featureNotifier.addListener(_onAutomationFeature);

    _selectedTimetableDay = _getTodayWeekday();

    WidgetsBinding.instance.addPostFrameCallback((_) {

      final hodService = Provider.of<HodService>(context, listen: false);

      hodService.fetchDashboard();
      hodService.fetchDepartmentMessages();
      hodService.fetchNotifications();
      final authService = Provider.of<AuthService>(context, listen: false);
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
      if (kIsWeb) {
        Future.delayed(const Duration(milliseconds: 1200), () {
          if (mounted) WebPushPermissionDialog.showIfNeeded(context);
        });
      }

      hodService.fetchClasses().then((classes) {

        if (classes.isNotEmpty && mounted && _selectedTimetableClassId == null) {

          setState(() => _selectedTimetableClassId = classes.first.id);

        }

      });

      hodService.fetchStudents();

      hodService.fetchFaculty();

      hodService.fetchSubstitutions();

      hodService.fetchSupportTickets();

      _loadReportFilterOptions();

      try {

        final syncService = Provider.of<SyncService>(context, listen: false);

        syncService.start(
          authService: Provider.of<AuthService>(context, listen: false),
          hodService: hodService,
          notificationService: Provider.of<NotificationService>(context, listen: false),
        );

      } catch (_) {}

      if (authService.currentUser?.forcePasswordChange == true) {
        ChangePasswordDialog.show(context, isMandatory: true);
      }

    });

  }



  String _getTodayWeekday() {
    final now = TimezoneUtils.todayIst();
    const days = [
      'MONDAY',
      'TUESDAY',
      'WEDNESDAY',
      'THURSDAY',
      'FRIDAY',
      'SATURDAY',
      'SUNDAY'
    ];
    return days[now.weekday - 1];
  }



  void _refreshSelectedTab(int index) {

    final hodService = Provider.of<HodService>(context, listen: false);

    switch (index) {

      case 0:

        hodService.fetchDashboard();

        break;

      case 1:

        hodService.fetchStudents(

          classId: _selectedClassFilter,

          search: _studentSearchQuery,

          shortageOnly: _shortageOnly,

        );

        break;

      case 2:
        hodService.fetchDashboard();
        break;

      case 3:
        hodService.fetchTimetableEntries(
          dayOfWeek: _selectedTimetableDay,
          classId: _selectedTimetableClassId,
        );
        break;

      case 4:
        hodService.fetchSubstitutions(scope: _substitutionFilterScope);
        break;

    }

  }



  Future<void> _refreshData() async {

    final hodService = Provider.of<HodService>(context, listen: false);

    hodService.clearError();

    await Future.wait([

      hodService.fetchDashboard(),

      hodService.fetchStudents(

        classId: _selectedClassFilter,

        search: _studentSearchQuery,

        shortageOnly: _shortageOnly,

      ),

      hodService.fetchClasses(),

      hodService.fetchFaculty(),

      hodService.fetchSubstitutions(scope: _substitutionFilterScope),

      hodService.fetchSupportTickets(),
      hodService.fetchNotifications(),

    ]);

  }

  @override
  void dispose() {
    AutomationBridge.tabNotifier.removeListener(_onAutomationTabChanged);
    AutomationBridge.featureNotifier.removeListener(_onAutomationFeature);
    _studentSearchController.dispose();
    _attReportSearchController.dispose();
    _subRouteTick.dispose();
    NotificationService().stopInAppPolling();
    super.dispose();
  }

  @override

  Widget build(BuildContext context) {

    final colors = context.colors;

    final isDark = colors.isDark;

    final hodService = Provider.of<HodService>(context);

    final authService = Provider.of<AuthService>(context);

    NotificationService? notifService;
    try {
      notifService = Provider.of<NotificationService>(context);
    } catch (_) {}

    final notifUnread = notifService?.unreadCount ?? 0;
    final hodUnread = hodService.unreadNotifications;
    final unreadNotifs = notifUnread > hodUnread ? notifUnread : hodUnread;

    final user = authService.currentUser;

    final dept = user?.department ?? hodService.dashboardData?.department ?? 'Department';

    final screenWidth = MediaQuery.sizeOf(context).width;

    final isSmall = screenWidth < 500;
    final isCompactActions = screenWidth < 920;



    return Scaffold(

      backgroundColor: colors.background,

      appBar: AppBar(
        toolbarHeight: 64,


        backgroundColor: colors.surfaceElevated,

        elevation: 0,

        titleSpacing: isSmall ? 8 : NavigationToolbar.kMiddleSpacing,

        title: Row(

          mainAxisSize: MainAxisSize.min,

          children: [

            const GoOnLogoBadge(size: 26),

            const SizedBox(width: 8),

            Text(

              GoOnBrand.name,

              style: TextStyle(

                fontSize: 18,

                fontWeight: FontWeight.w800,

                color: colors.textPrimary,

              ),

            ),

            const SizedBox(width: 8),

            Container(

              padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2.5),

              decoration: BoxDecoration(

                color: colors.primary,

                borderRadius: BorderRadius.circular(8),

              ),

              child: Text(

                isSmall ? 'HOD' : 'HOD PORTAL',

                style: TextStyle(

                  fontSize: 10,

                  fontWeight: FontWeight.w800,

                  letterSpacing: 0.8,

                  color: colors.onPrimary,

                ),

              ),

            ),

          ],

        ),

        actions: [
          NotificationBellWidget(
            key: const ValueKey('hod_notifications_appbar_button'),
            count: unreadNotifs,
            activeColor: colors.accent,
            inactiveColor: colors.textPrimary,
            badgeBorderColor: colors.surfaceElevated,
            onCustomTap: () => HodNotificationsSheet.show(context),
          ),
          if (!isCompactActions) ...[
            IconButton(
              key: const ValueKey('hod_messages_appbar_button'),
              visualDensity: VisualDensity.compact,
              icon: Icon(Icons.campaign_outlined, color: colors.textPrimary),
              tooltip: 'Department Messages & Announcements',
              onPressed: () => HodDepartmentMessagesSheet.show(context),
            ),
            IconButton(
              key: const ValueKey('hod_holidays_appbar_button'),
              visualDensity: VisualDensity.compact,
              icon: Icon(Icons.event_available_outlined, color: colors.textPrimary),
              tooltip: 'Holiday Management',
              onPressed: () => HolidayManagementSheet.show(context),
            ),
            IconButton(
              icon: Icon(Icons.file_download_outlined, color: colors.textPrimary),
              tooltip: 'Export Department Reports',
              onPressed: () => _openDepartmentReportsPage(context, dept),
            ),
            IconButton(
              visualDensity: VisualDensity.compact,
              icon: Icon(Icons.refresh_rounded, color: colors.textPrimary),
              tooltip: 'Refresh Department Data',
              onPressed: _refreshData,
            ),
            IconButton(
              visualDensity: VisualDensity.compact,
              icon: Icon(
                isDark ? Icons.light_mode_rounded : Icons.dark_mode_rounded,
                color: colors.textPrimary,
              ),
              tooltip: isDark ? 'Switch to Light Theme' : 'Switch to Dark Theme',
              onPressed: () {
                Provider.of<ThemeService>(context, listen: false).toggleTheme();
              },
            ),
          ],
          PopupMenuButton<String>(
            tooltip: 'Profile & Settings',
            padding: EdgeInsets.zero,
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 10.0),
              child: UserAvatarWidget(
                avatarId: user?.avatarId,
                fallbackSeed: user?.fullName ?? user?.username ?? 'HOD',
                radius: 18,
                isFaculty: true,
                borderWidth: 1.5,
                borderColor: isDark ? colors.border : colors.primary.withValues(alpha: 0.35),
              ),
            ),

            color: colors.surfaceElevated,

            onSelected: (value) async {
              if (value == 'support') {
                _openSupportScreen(context);
              } else if (value == 'reports' || value == 'export') {
                _openDepartmentReportsPage(context, dept);
              } else if (value == 'notifications') {
                HodNotificationsSheet.show(context);
              } else if (value == 'messages') {
                HodDepartmentMessagesSheet.show(context);
              } else if (value == 'holidays') {
                HolidayManagementSheet.show(context);
              } else if (value == 'refresh') {
                _refreshData();
              } else if (value == 'theme') {
                Provider.of<ThemeService>(context, listen: false).toggleTheme();
              } else if (value == 'profile') {

                Navigator.of(context).push(

                  MaterialPageRoute(builder: (_) => const HodProfileScreen()),

                );

              } else if (value == 'sign_out') {

                await authService.logout();

                if (context.mounted) {

                  Navigator.of(context).pushReplacement(

                    MaterialPageRoute(builder: (_) => const LoginScreen()),

                  );

                }

              }

            },

            itemBuilder: (context) => [

              PopupMenuItem(

                enabled: false,

                child: Column(

                  crossAxisAlignment: CrossAxisAlignment.start,

                  children: [

                    Text(

                      user?.fullName ?? user?.username ?? 'HOD',

                      style: TextStyle(fontWeight: FontWeight.bold, color: colors.textPrimary),

                    ),

                    Text(

                      dept,

                      style: TextStyle(fontSize: 12, color: colors.textSecondary),

                    ),

                  ],

                ),

              ),

              const PopupMenuDivider(),

              if (isSmall) ...[
                const PopupMenuItem(
                  value: 'messages',
                  child: Row(
                    children: [
                      Icon(Icons.campaign_outlined, size: 18),
                      SizedBox(width: 8),
                      Expanded(child: Text('Department Messages', maxLines: 1, overflow: TextOverflow.ellipsis)),
                    ],
                  ),
                ),
                const PopupMenuItem(
                  value: 'holidays',
                  child: Row(
                    children: [
                      Icon(Icons.event_available_outlined, size: 18),
                      SizedBox(width: 8),
                      Expanded(child: Text('Holiday Management', maxLines: 1, overflow: TextOverflow.ellipsis)),
                    ],
                  ),
                ),
                const PopupMenuItem(
                  value: 'refresh',
                  child: Row(
                    children: [
                      Icon(Icons.refresh_rounded, size: 18),
                      SizedBox(width: 8),
                      Expanded(child: Text('Refresh Data', maxLines: 1, overflow: TextOverflow.ellipsis)),
                    ],
                  ),
                ),
                PopupMenuItem(
                  value: 'theme',
                  child: Row(
                    children: [
                      Icon(isDark ? Icons.light_mode_rounded : Icons.dark_mode_rounded, size: 18),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          isDark ? 'Switch to Light Theme' : 'Switch to Dark Theme',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                    ],
                  ),
                ),
                const PopupMenuDivider(),
              ],
              const PopupMenuItem(
                value: 'export',
                child: Row(
                  children: [
                    Icon(Icons.file_download_outlined, size: 18),
                    SizedBox(width: 8),
                    Expanded(child: Text('Export Department Reports', maxLines: 1, overflow: TextOverflow.ellipsis)),
                  ],
                ),
              ),
              const PopupMenuItem(
                value: 'support',
                child: Row(
                  children: [
                    Icon(Icons.headset_mic_outlined, size: 18),
                    SizedBox(width: 8),
                    Expanded(child: Text('Support', maxLines: 1, overflow: TextOverflow.ellipsis)),
                  ],
                ),
              ),
              const PopupMenuDivider(),
              PopupMenuItem(
                value: 'notifications',
                child: Row(
                  children: [
                    Icon(
                      unreadNotifs > 0 ? Icons.notifications_active_rounded : Icons.notifications_outlined,
                      size: 18,
                      color: unreadNotifs > 0 ? colors.accent : colors.textPrimary,
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'Notifications',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(color: colors.textPrimary),
                      ),
                    ),
                    if (unreadNotifs > 0)
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                        decoration: BoxDecoration(
                          color: colors.error,
                          borderRadius: BorderRadius.circular(10),
                        ),
                        child: Text(
                          '$unreadNotifs',
                          style: TextStyle(color: colors.onError, fontSize: 10, fontWeight: FontWeight.bold),
                        ),
                      ),
                  ],
                ),
              ),
              const PopupMenuDivider(),
              const PopupMenuItem(

                value: 'profile',

                child: Row(

                  children: [

                    Icon(Icons.person_outline, size: 18),

                    SizedBox(width: 8),

                    Expanded(child: Text('My Profile', maxLines: 1, overflow: TextOverflow.ellipsis)),

                  ],

                ),

              ),

              const PopupMenuDivider(),

              const PopupMenuItem(

                value: 'sign_out',

                child: Row(

                  children: [

                    Icon(Icons.logout_rounded, size: 18, color: Colors.red),

                    SizedBox(width: 8),

                    Expanded(
                      child: Text(
                        'Sign Out',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(color: Colors.red),
                      ),
                    ),

                  ],

                ),

              ),

            ],

          ),

          const SizedBox(width: 8),

        ],

      ),

      body: RefreshIndicator(

        onRefresh: _refreshData,

        color: colors.primary,

        child: _buildBody(colors, isDark, hodService),

      ),

      bottomNavigationBar: NavigationBarTheme(

        data: NavigationBarThemeData(

          labelTextStyle: WidgetStateProperty.resolveWith<TextStyle>((states) {

            final selected = states.contains(WidgetState.selected);

            return TextStyle(

              fontSize: 10.5,

              fontWeight: selected ? FontWeight.w700 : FontWeight.w500,

              color: selected

                  ? (isDark ? colors.primary : const Color(0xFF2B1A13))

                  : colors.textSecondary,

            );

          }),

        ),

        child: NavigationBar(

        selectedIndex: _currentNavIndex.clamp(0, 4),

        onDestinationSelected: (index) {

          setState(() {

            _currentNavIndex = index;

          });

          _refreshSelectedTab(index);

        },

        backgroundColor: colors.surfaceElevated,

        indicatorColor: colors.primary.withValues(alpha: isDark ? 0.25 : 0.15),

        labelBehavior: NavigationDestinationLabelBehavior.alwaysShow,

        destinations: [

          NavigationDestination(

            icon: const Icon(Icons.dashboard_outlined),

            selectedIcon: Icon(Icons.dashboard_rounded, color: isDark ? colors.primary : const Color(0xFF2B1A13)),

            label: 'Overview',

          ),

          NavigationDestination(

            icon: const Icon(Icons.people_outline_rounded),

            selectedIcon: Icon(Icons.people_rounded, color: isDark ? colors.primary : const Color(0xFF2B1A13)),

            label: 'Students',

          ),

          NavigationDestination(

            icon: const Icon(Icons.school_outlined),

            selectedIcon: Icon(Icons.school_rounded, color: isDark ? colors.primary : const Color(0xFF2B1A13)),

            label: 'My Teaching',

          ),

          NavigationDestination(

            icon: const Icon(Icons.calendar_today_outlined),

            selectedIcon: Icon(Icons.calendar_today_rounded, color: isDark ? colors.primary : const Color(0xFF2B1A13)),

            label: 'Timetable',

          ),

          NavigationDestination(

            icon: const Icon(Icons.swap_horiz_rounded),

            selectedIcon: Icon(Icons.swap_horizontal_circle_rounded, color: isDark ? colors.primary : const Color(0xFF2B1A13)),

            label: 'Substitute',

          ),

        ],

      ),

      ),

    );

  }



  Widget _buildBody(AppColors colors, bool isDark, HodService hodService) {

    switch (_currentNavIndex) {

      case 0:

        return _buildOverviewTab(colors, isDark, hodService);

      case 1:

        return _buildStudentsTab(colors, isDark, hodService);

      case 2:

        return _buildMyTeachingTab(colors, isDark, hodService);

      case 3:

        return _buildTimetableTab(colors, isDark, hodService);

      case 4:

        return _buildSubstitutionsTab(colors, isDark, hodService);

      default:

        return _buildOverviewTab(colors, isDark, hodService);

    }

  }



  // ───────────────────────────────────────────────────────────────────────────



  void _showTimetableEntryDetailModal(

    BuildContext context, {

    required String periodName,

    required String periodTime,

    required String className,

    required String subjectName,

    required String subjectCode,

    required String regularFaculty,

    required String effectiveFaculty,

    required String room,

    required String academicYear,

    required String dayOfWeek,

    required bool isSubstituted,

    Map<String, dynamic>? substitution,

    bool hasConflict = false,

    String? conflictDetail,

  }) {

    final colors = context.colors;

    final isDark = colors.isDark;



    showModalBottomSheet(

      context: context,

      isScrollControlled: true,

      backgroundColor: Colors.transparent,

      builder: (ctx) {

        return Container(

          decoration: BoxDecoration(

            color: isDark ? colors.surfaceElevated : Colors.white,

            borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),

          ),

          padding: EdgeInsets.fromLTRB(20, 12, 20, MediaQuery.of(ctx).padding.bottom + 20),

          child: Column(

            mainAxisSize: MainAxisSize.min,

            crossAxisAlignment: CrossAxisAlignment.start,

            children: [

              Center(

                child: Container(

                  width: 40,

                  height: 4,

                  decoration: BoxDecoration(

                    color: isDark ? Colors.white24 : Colors.black12,

                    borderRadius: BorderRadius.circular(2),

                  ),

                ),

              ),

              const SizedBox(height: 16),

              Row(

                mainAxisAlignment: MainAxisAlignment.spaceBetween,

                crossAxisAlignment: CrossAxisAlignment.start,

                children: [

                  Expanded(

                    child: Column(

                      crossAxisAlignment: CrossAxisAlignment.start,

                      children: [

                        Text(

                          subjectName.isNotEmpty ? subjectName : 'Scheduled Period',

                          style: TextStyle(

                            fontSize: 18,

                            fontWeight: FontWeight.bold,

                            color: colors.textPrimary,

                          ),

                        ),

                        if (subjectCode.isNotEmpty && subjectCode != '—')

                          Padding(

                            padding: const EdgeInsets.only(top: 4),

                            child: Container(

                              padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),

                              decoration: BoxDecoration(

                                color: isDark ? colors.surfaceElevated : colors.surfaceMuted,

                                borderRadius: BorderRadius.circular(6),

                              ),

                              child: Text(

                                subjectCode,

                                style: TextStyle(

                                  fontSize: 12,

                                  fontWeight: FontWeight.w700,

                                  color: colors.primary,

                                ),

                              ),

                            ),

                          ),

                      ],

                    ),

                  ),

                  Container(

                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),

                    decoration: BoxDecoration(

                      color: colors.primary,

                      borderRadius: BorderRadius.circular(8),

                    ),

                    child: Text(

                      className,

                      style: TextStyle(

                        fontSize: 12,

                        fontWeight: FontWeight.bold,

                        color: colors.onPrimary,

                      ),

                    ),

                  ),

                ],

              ),

              const SizedBox(height: 16),

              const Divider(height: 1),

              const SizedBox(height: 14),



              // Timetable Details Grid

              _buildDetailRow(colors, Icons.calendar_today_rounded, 'Day & Schedule', '$dayOfWeek • $periodName ($periodTime)'),

              const SizedBox(height: 10),

              _buildDetailRow(colors, Icons.meeting_room_rounded, 'Room / Venue', room.isNotEmpty && room != '—' ? 'Room $room' : 'Not assigned'),

              const SizedBox(height: 10),

              _buildDetailRow(

                colors,

                Icons.person_rounded,

                'Faculty Member',

                isSubstituted ? '$effectiveFaculty (Substitute)' : effectiveFaculty,

                isHighlight: isSubstituted,

              ),

              if (academicYear.isNotEmpty && academicYear != '—') ...[

                const SizedBox(height: 10),

                _buildDetailRow(colors, Icons.school_rounded, 'Academic Year', academicYear),

              ],



              // Substitution banner if applicable

              if (isSubstituted) ...[

                const SizedBox(height: 14),

                Container(

                  padding: const EdgeInsets.all(12),

                  decoration: BoxDecoration(

                    color: Colors.orange.withValues(alpha: 0.12),

                    borderRadius: BorderRadius.circular(10),

                    border: Border.all(color: Colors.orange.shade400),

                  ),

                  child: Column(

                    crossAxisAlignment: CrossAxisAlignment.start,

                    children: [

                      Row(

                        children: [

                          Icon(Icons.swap_horiz_rounded, size: 18, color: colors.warning),

                          const SizedBox(width: 6),

                          Text(

                            'Active Faculty Substitution',

                            style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.warning),

                          ),

                        ],

                      ),

                      const SizedBox(height: 6),

                      Text(

                        'Regular Faculty: $regularFaculty\nSubstitute: ${substitution?['substitute_faculty_name'] ?? effectiveFaculty}\nReason: ${substitution?['reason'] ?? "Official substitution"}',

                        style: TextStyle(fontSize: 12, color: colors.textPrimary),

                      ),

                    ],

                  ),

                ),

              ],



              // Conflict alert banner if applicable

              if (hasConflict) ...[

                const SizedBox(height: 14),

                Container(

                  padding: const EdgeInsets.all(12),

                  decoration: BoxDecoration(

                    color: Colors.red.withValues(alpha: 0.12),

                    borderRadius: BorderRadius.circular(10),

                    border: Border.all(color: Colors.red.shade400),

                  ),

                  child: Column(

                    crossAxisAlignment: CrossAxisAlignment.start,

                    children: [

                      Row(

                        children: [

                          Icon(Icons.warning_amber_rounded, size: 18, color: colors.error),

                          const SizedBox(width: 6),

                          Text(

                            'Timetable Conflict Alert',

                            style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.error),

                          ),

                        ],

                      ),

                      const SizedBox(height: 6),

                      Text(

                        conflictDetail ?? 'Faculty member has simultaneous assignments in this period.',

                        style: TextStyle(fontSize: 12, color: colors.textPrimary),

                      ),

                    ],

                  ),

                ),

              ],



              const SizedBox(height: 20),

              Row(

                children: [

                  Expanded(

                    child: OutlinedButton.icon(

                      onPressed: () {

                        Navigator.pop(ctx);

                        _openSubstitutionWizard(context);

                      },

                      icon: const Icon(Icons.swap_horiz_rounded, size: 16),

                      label: const Text('Arrange Substitute'),

                      style: OutlinedButton.styleFrom(

                        padding: const EdgeInsets.symmetric(vertical: 12),

                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),

                      ),

                    ),

                  ),

                  const SizedBox(width: 10),

                  ElevatedButton(

                    onPressed: () => Navigator.pop(ctx),

                    style: ElevatedButton.styleFrom(

                      backgroundColor: colors.primary,

                      foregroundColor: colors.onPrimary,

                      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),

                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),

                    ),

                    child: const Text('Close'),

                  ),

                ],

              ),

            ],

          ),

        );

      },

    );

  }



  Widget _buildDetailRow(AppColors colors, IconData icon, String label, String value, {bool isHighlight = false}) {

    return Row(

      crossAxisAlignment: CrossAxisAlignment.start,

      children: [

        Icon(icon, size: 18, color: isHighlight ? colors.warning : colors.textSecondary),

        const SizedBox(width: 10),

        SizedBox(

          width: 110,

          child: Text(

            label,

            style: TextStyle(fontSize: 12, color: colors.textSecondary),

          ),

        ),

        Expanded(

          child: Text(

            value,

            style: TextStyle(

              fontSize: 13,

              fontWeight: FontWeight.w600,

              color: isHighlight ? colors.warning : colors.textPrimary,

            ),

          ),

        ),

      ],

    );

  }



    // TAB 0: OVERVIEW

  // ───────────────────────────────────────────────────────────────────────────

  Widget _buildOverviewTab(AppColors colors, bool isDark, HodService hodService) {

    final data = hodService.dashboardData;

    // Show spinner if dashboard is currently loading or if first load attempt has not finished yet

    if (data == null && (hodService.isDashboardLoading || !hodService.hasAttemptedDashboardLoad)) {

      return const Center(child: CircularProgressIndicator());

    }



    if (data == null) {

      if (hodService.dashboardStatusCode == 401) {

        return Center(

          child: Padding(

            padding: const EdgeInsets.all(24.0),

            child: Column(

              mainAxisSize: MainAxisSize.min,

              children: [

                Icon(Icons.lock_clock_outlined, size: 56, color: colors.warning),

                const SizedBox(height: 16),

                Text(

                  'Session Expired',

                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: colors.textPrimary),

                ),

                const SizedBox(height: 8),

                Text(

                  'Your session has expired. Please sign in again to access the HOD dashboard.',

                  textAlign: TextAlign.center,

                  style: TextStyle(color: colors.textSecondary),

                ),

                const SizedBox(height: 20),

                ElevatedButton(

                  onPressed: () {

                    final authService = Provider.of<AuthService>(context, listen: false);

                    authService.logout();

                    Navigator.of(context).pushAndRemoveUntil(

                      MaterialPageRoute(builder: (_) => const LoginScreen()),

                      (route) => false,

                    );

                  },

                  child: const Text('Sign In Again'),

                ),

              ],

            ),

          ),

        );

      }



      return ServerConnectionFailureView(

        isFullScreen: true,

        title: 'Unable to Connect',

        message: "We're temporarily unable to connect. Please try again shortly.",

        retryButtonText: 'Retry',

        onRetry: _refreshData,

      );

    }



    final m = data.metrics;

    final att = data.todayAttendance;



    return ListView(

      padding: const EdgeInsets.fromLTRB(AppSpacing.md, AppSpacing.md, AppSpacing.md, 125),

      children: [

        // Welcome Header Card (High-Contrast Theme-Adaptive)
        Container(
          padding: const EdgeInsets.all(20),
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
              color: isDark ? colors.border : Colors.transparent,
              width: 1,
            ),
            boxShadow: [
              BoxShadow(
                color: Colors.black.withValues(alpha: isDark ? 0.35 : 0.12),
                blurRadius: 16,
                offset: const Offset(0, 5),
              ),
            ],
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Department of ${data.department}',
                          style: TextStyle(
                            fontSize: 19,
                            fontWeight: FontWeight.w800,
                            letterSpacing: -0.3,
                            color: colors.onHero,
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'HOD: ${data.hodName} (${data.employeeId ?? 'Admin'})',
                          style: TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.w500,
                            color: colors.onHeroSecondary,
                          ),
                        ),
                      ],
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                    decoration: BoxDecoration(
                      color: colors.heroChip,
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: Text(
                      att.weekday.toUpperCase(),
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 0.8,
                        color: colors.onHero,
                      ),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),

        const SizedBox(height: AppSpacing.md),

        // Section 1: Department Summary (First Major Section)

        Container(

          padding: const EdgeInsets.all(AppSpacing.md),

          decoration: BoxDecoration(

            color: colors.surface,

            borderRadius: BorderRadius.circular(16),

            border: Border.all(color: isDark ? colors.borderStrong : colors.border),

          ),

          child: Column(

            crossAxisAlignment: CrossAxisAlignment.start,

            children: [

              Row(

                children: [

                  Icon(Icons.analytics_rounded, size: 20, color: colors.primary),

                  const SizedBox(width: 8),

                  Expanded(
                    child: Text(

                      'Department Summary',

                      style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),

                    ),
                  ),

                  Container(

                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),

                    decoration: BoxDecoration(

                      color: colors.primary.withValues(alpha: isDark ? 0.16 : 0.10),

                      borderRadius: BorderRadius.circular(6),

                      border: Border.all(color: colors.primary.withValues(alpha: 0.25)),

                    ),

                    child: Text(

                      'AUTHORITATIVE',

                      style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: colors.primary),

                    ),

                  ),

                ],

              ),

              const SizedBox(height: 12),

              LayoutBuilder(
                builder: (ctx, constraints) {
                  final cols = constraints.maxWidth >= 680 ? 3 : (constraints.maxWidth < 300 ? 1 : 2);
                  final gap = 10.0;
                  final tileWidth = (constraints.maxWidth - (gap * (cols - 1))) / cols;
                  return Wrap(
                    spacing: gap,
                    runSpacing: gap,
                    children: [
                      SizedBox(
                        width: tileWidth,
                        child: _buildMetricCard(colors, isDark, Icons.school_rounded, '${m.totalStudents}', 'Registered Students', colors.info),
                      ),
                      SizedBox(
                        width: tileWidth,
                        child: _buildMetricCard(colors, isDark, Icons.person_rounded, '${m.totalFaculty}', 'Registered Faculty', isDark ? colors.success : const Color(0xFF0D9488)),
                      ),
                      SizedBox(
                        width: tileWidth,
                        child: _buildMetricCard(colors, isDark, Icons.class_rounded, '${m.totalClasses}', 'Distinct Classes', colors.accent),
                      ),
                      SizedBox(
                        width: tileWidth,
                        child: _buildMetricCard(colors, isDark, Icons.event_note_rounded, '${data.todayClasses.length}', "Today's Classes", colors.primary),
                      ),
                      SizedBox(
                        width: tileWidth,
                        child: _buildMetricCard(
                          colors,
                          isDark,
                          Icons.pending_actions_rounded,
                          '${data.unmarkedClassesCount}',
                          'Pending Attendance',
                          data.unmarkedClassesCount > 0 ? colors.warning : colors.present,
                        ),
                      ),
                      SizedBox(
                        width: tileWidth,
                        child: _buildMetricCard(
                          colors,
                          isDark,
                          Icons.fact_check_rounded,
                          '${att.attendancePercentage}%',
                          'Calculated Attendance',
                          att.attendancePercentage >= 75 ? colors.present : colors.absent,
                        ),
                      ),
                    ],
                  );
                },
              ),

            ],

          ),

        ),

        const SizedBox(height: AppSpacing.md),

        // Section 2: Attendance Status Summary (Immediately after Department Summary)
        _buildAttendanceStatusSummarySection(colors, isDark, att),

        const SizedBox(height: AppSpacing.md),

        // Unmarked Classes Warning Alert (sorted chronologically, transparently expandable)
        if (data.unmarkedClasses.isNotEmpty) ...[
          Builder(
            builder: (context) {
              final sortedUnmarked = List<HodUnmarkedClass>.from(data.unmarkedClasses)
                ..sort((a, b) {
                  final pCmp = a.resolvedPeriodNumber.compareTo(b.resolvedPeriodNumber);
                  if (pCmp != 0) return pCmp;
                  final tCmp = a.startTime.compareTo(b.startTime);
                  if (tCmp != 0) return tCmp;
                  return a.className.compareTo(b.className);
                });
              final totalUnmarked = sortedUnmarked.length;
              final visibleUnmarked = (_showAllUnmarkedClasses || totalUnmarked <= 4)
                  ? sortedUnmarked
                  : sortedUnmarked.take(4).toList();
              final hiddenCount = totalUnmarked - visibleUnmarked.length;

              return Container(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: colors.warningBg,
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: colors.warning.withValues(alpha: 0.55), width: 1.2),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Icon(Icons.warning_amber_rounded, color: colors.warning, size: 22),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                '$totalUnmarked Class(es) Awaiting Attendance Today',
                                style: TextStyle(
                                  fontSize: 14,
                                  fontWeight: FontWeight.bold,
                                  color: colors.warning,
                                ),
                              ),
                              if (totalUnmarked > 4)
                                Text(
                                  _showAllUnmarkedClasses
                                      ? 'Showing all $totalUnmarked classes (chronological order)'
                                      : 'Showing ${visibleUnmarked.length} of $totalUnmarked classes ($hiddenCount more)',
                                  style: TextStyle(
                                    fontSize: 11,
                                    color: colors.textSecondary,
                                  ),
                                ),
                            ],
                          ),
                        ),
                        if (totalUnmarked > 4)
                          TextButton(
                            key: const ValueKey('hod_unmarked_toggle'),
                            style: TextButton.styleFrom(
                              visualDensity: VisualDensity.compact,
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                            ),
                            onPressed: () => setState(() => _showAllUnmarkedClasses = !_showAllUnmarkedClasses),
                            child: Text(
                              _showAllUnmarkedClasses ? 'Show fewer' : 'View all ($totalUnmarked)',
                              style: TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.bold,
                                color: colors.warning,
                              ),
                            ),
                          ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    ...visibleUnmarked.map((uc) => Padding(
                          padding: const EdgeInsets.only(top: 4),
                          child: Text(
                            '• ${uc.periodName} (${uc.startTime} - ${uc.endTime}): ${uc.className} — ${uc.subjectName} (${uc.assignedFacultyName})',
                            style: TextStyle(
                              fontSize: 12,
                              color: colors.textPrimary,
                            ),
                          ),
                        )),
                  ],
                ),
              );
            },
          ),
          const SizedBox(height: AppSpacing.md),
        ],

        // ─────────────────────────────────────────────────────────────────────

        // Section: Today's Classes (Collapsible Chronological IST Schedule)

        // ─────────────────────────────────────────────────────────────────────

        Builder(
          builder: (context) {
            final totalToday = data.todayClasses.length;
            final liveCount = data.todayClasses.where((c) => c.status == 'IN_PROGRESS').length;
            final upcomingCount = data.todayClasses.where((c) => c.status == 'UPCOMING' || c.status == 'SCHEDULED').length;
            final summaryLine = totalToday == 0
                ? 'No classes scheduled for ${att.weekday}'
                : liveCount > 0
                    ? '$totalToday classes scheduled • $liveCount live now'
                    : upcomingCount > 0
                        ? '$totalToday classes scheduled • $upcomingCount upcoming'
                        : '$totalToday classes scheduled for ${att.weekday}';

            return Container(
              padding: const EdgeInsets.all(AppSpacing.md),
              decoration: BoxDecoration(
                color: colors.surface,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: isDark ? colors.borderStrong : colors.border),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Material(
                    color: Colors.transparent,
                    child: InkWell(
                      key: const ValueKey('hod_today_classes_toggle'),
                      borderRadius: BorderRadius.circular(12),
                      onTap: () => setState(() => _isTodayClassesExpanded = !_isTodayClassesExpanded),
                      child: Padding(
                        padding: const EdgeInsets.symmetric(vertical: 2),
                        child: Row(
                          children: [
                            Container(
                              padding: const EdgeInsets.all(7),
                              decoration: BoxDecoration(
                                color: colors.primary.withValues(alpha: isDark ? 0.18 : 0.12),
                                shape: BoxShape.circle,
                              ),
                              child: Icon(Icons.schedule_rounded, color: colors.primary, size: 18),
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    "Today's Classes",
                                    style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
                                  ),
                                  const SizedBox(height: 2),
                                  Text(
                                    summaryLine,
                                    style: TextStyle(fontSize: 12, color: colors.textSecondary),
                                    maxLines: 2,
                                    overflow: TextOverflow.ellipsis,
                                  ),
                                ],
                              ),
                            ),
                            const SizedBox(width: 8),
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                              decoration: BoxDecoration(
                                color: colors.primary.withValues(alpha: isDark ? 0.16 : 0.10),
                                borderRadius: BorderRadius.circular(8),
                                border: Border.all(color: colors.primary.withValues(alpha: 0.25)),
                              ),
                              child: Text(
                                totalToday > 0 ? '$totalToday Scheduled' : '0 Classes',
                                style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: colors.primary),
                              ),
                            ),
                            const SizedBox(width: 6),
                            Tooltip(
                              message: _isTodayClassesExpanded ? "Collapse Today's Classes" : "Expand Today's Classes",
                              child: Container(
                                width: 32,
                                height: 32,
                                decoration: BoxDecoration(
                                  color: colors.surfaceMuted,
                                  shape: BoxShape.circle,
                                  border: Border.all(color: colors.borderStrong),
                                ),
                                child: AnimatedRotation(
                                  turns: _isTodayClassesExpanded ? 0.5 : 0.0,
                                  duration: const Duration(milliseconds: 220),
                                  curve: Curves.easeInOut,
                                  child: Icon(
                                    Icons.keyboard_arrow_down_rounded,
                                    size: 22,
                                    color: colors.textPrimary,
                                  ),
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                  AnimatedSize(
                    duration: const Duration(milliseconds: 220),
                    curve: Curves.easeInOut,
                    alignment: Alignment.topCenter,
                    child: !_isTodayClassesExpanded
                        ? const SizedBox.shrink()
                        : Padding(
                      padding: const EdgeInsets.only(top: 12),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Expanded(
                                child: Text(
                                  'Chronological timetable for ${att.weekday} (Local College IST)',
                                  style: TextStyle(fontSize: 12, color: colors.textSecondary),
                                ),
                              ),
                              TextButton(
                                style: TextButton.styleFrom(
                                  visualDensity: VisualDensity.compact,
                                  padding: const EdgeInsets.symmetric(horizontal: 6),
                                ),
                                onPressed: () {
                                  setState(() {
                                    _isDepartmentTimetable = true;
                                    _isMyTeachingTimetable = false;
                                    _selectedTimetableDay = _getTodayWeekday();
                                    _currentNavIndex = 3;
                                  });
                                },
                                child: Text(
                                  'Timetable >',
                                  style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: colors.link),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 10),
                          if (data.todayClasses.isEmpty)
                            Container(
                              width: double.infinity,
                              padding: const EdgeInsets.symmetric(vertical: 20, horizontal: 16),
                              alignment: Alignment.center,
                              decoration: BoxDecoration(
                                color: colors.surfaceElevated,
                                borderRadius: BorderRadius.circular(12),
                                border: Border.all(color: colors.border),
                              ),
                              child: Column(
                                children: [
                                  Icon(Icons.event_available_rounded, size: 42, color: colors.textMuted),
                                  const SizedBox(height: 8),
                                  Text(
                                    'No Classes Scheduled Today',
                                    style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: colors.textPrimary),
                                  ),
                                  const SizedBox(height: 4),
                                  Text(
                                    'There are no classes scheduled for this department on ${att.weekday}. Academic periods run Monday through Saturday.',
                                    textAlign: TextAlign.center,
                                    style: TextStyle(fontSize: 13, color: colors.textSecondary),
                                  ),
                                  const SizedBox(height: 12),
                                  OutlinedButton.icon(
                                    onPressed: () {
                                      setState(() {
                                        _isDepartmentTimetable = true;
                                        _isMyTeachingTimetable = false;
                                        _selectedTimetableDay = 'MONDAY';
                                        _currentNavIndex = 3;
                                      });
                                    },
                                    icon: const Icon(Icons.calendar_month_rounded, size: 16),
                                    label: const Text('View Full Department Timetable'),
                                  ),
                                ],
                              ),
                            )
                          else
                            Builder(
                              builder: (context) {
                                final hasAnyInProgress = data.todayClasses.any((c) => c.status == 'IN_PROGRESS');
                                int? nextUpcomingPeriod;
                                for (final c in data.todayClasses) {
                                  if (c.status == 'UPCOMING' || c.status == 'SCHEDULED') {
                                    nextUpcomingPeriod = c.periodNumber;
                                    break;
                                  }
                                }

                                return Column(
                                  children: List.generate(data.todayClasses.length, (idx) {
                                    final item = data.todayClasses[idx];
                                    final isLive = item.status == 'IN_PROGRESS';
                                    final isNext = !hasAnyInProgress &&
                                        !isLive &&
                                        (item.status == 'UPCOMING' || item.status == 'SCHEDULED') &&
                                        nextUpcomingPeriod != null &&
                                        item.periodNumber == nextUpcomingPeriod;
                                    final isUnmarkedCompleted = item.status == 'COMPLETED' && item.attendanceMarked == false;

                                    Color borderCol = colors.borderStrong;
                                    if (isLive) borderCol = colors.present;
                                    else if (isNext) borderCol = colors.info;
                                    else if (isUnmarkedCompleted) borderCol = colors.warning.withValues(alpha: 0.6);
                                    else if (item.isSubstituted) borderCol = colors.warning;

                                    return Container(
                                      margin: EdgeInsets.only(bottom: idx == data.todayClasses.length - 1 ? 0 : 10),
                                      decoration: BoxDecoration(
                                        color: colors.surfaceElevated,
                                        borderRadius: BorderRadius.circular(12),
                                        border: Border.all(color: borderCol, width: isLive || isNext ? 1.5 : 1.0),
                                      ),
                                      child: InkWell(
                                        borderRadius: BorderRadius.circular(12),
                                        onTap: () {
                                          _showTimetableEntryDetailModal(
                                            context,
                                            periodName: item.periodName,
                                            periodTime: '${item.startTime} - ${item.endTime}',
                                            className: item.className,
                                            subjectName: item.subjectName,
                                            subjectCode: item.subjectCode,
                                            regularFaculty: item.scheduledFacultyName,
                                            effectiveFaculty: item.effectiveFacultyName,
                                            room: item.room ?? '—',
                                            academicYear: item.academicYear,
                                            dayOfWeek: att.weekday,
                                            isSubstituted: item.isSubstituted,
                                            substitution: item.substituteFacultyName != null
                                                ? {
                                                    'substitute_faculty_name': item.substituteFacultyName,
                                                    'absent_faculty_name': item.scheduledFacultyName,
                                                    'reason': 'Official Substitution',
                                                  }
                                                : null,
                                            hasConflict: item.hasConflict,
                                            conflictDetail: item.conflictDetail,
                                          );
                                        },
                                        child: Padding(
                                          padding: const EdgeInsets.all(12),
                                          child: Column(
                                            crossAxisAlignment: CrossAxisAlignment.start,
                                            children: [
                                              Row(
                                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                                children: [
                                                  Flexible(
                                                    child: Row(
                                                      mainAxisSize: MainAxisSize.min,
                                                      children: [
                                                        Container(
                                                          padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2.5),
                                                          decoration: BoxDecoration(
                                                            color: colors.primary,
                                                            borderRadius: BorderRadius.circular(6),
                                                          ),
                                                          child: Text(
                                                            'P${item.periodNumber}',
                                                            style: TextStyle(
                                                              fontSize: 11,
                                                              fontWeight: FontWeight.bold,
                                                              color: colors.onPrimary,
                                                            ),
                                                          ),
                                                        ),
                                                        const SizedBox(width: 6),
                                                        Flexible(
                                                          child: Text(
                                                            '${item.periodName} (${item.startTime} - ${item.endTime})',
                                                            style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12, color: colors.textPrimary),
                                                            overflow: TextOverflow.ellipsis,
                                                          ),
                                                        ),
                                                      ],
                                                    ),
                                                  ),
                                                  const SizedBox(width: 6),
                                                  if (isLive)
                                                    Container(
                                                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                                      decoration: BoxDecoration(
                                                        color: colors.present,
                                                        borderRadius: BorderRadius.circular(10),
                                                      ),
                                                      child: Row(
                                                        mainAxisSize: MainAxisSize.min,
                                                        children: [
                                                          Icon(Icons.circle, size: 6, color: colors.onSuccess),
                                                          const SizedBox(width: 4),
                                                          Text('LIVE NOW', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: colors.onSuccess)),
                                                        ],
                                                      ),
                                                    )
                                                  else if (isNext)
                                                    Container(
                                                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                                      decoration: BoxDecoration(
                                                        color: colors.info,
                                                        borderRadius: BorderRadius.circular(10),
                                                      ),
                                                      child: Text('NEXT CLASS', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: colors.onInfo)),
                                                    )
                                                  else if (item.status == 'CANCELLED')
                                                    Container(
                                                      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                                                      decoration: BoxDecoration(
                                                        color: colors.surfaceMuted,
                                                        borderRadius: BorderRadius.circular(6),
                                                        border: Border.all(color: colors.border),
                                                      ),
                                                      child: Text(
                                                        item.isHoliday ? 'Holiday' : 'Cancelled',
                                                        style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: colors.textSecondary),
                                                      ),
                                                    )
                                                  else if (item.status == 'COMPLETED')
                                                    Container(
                                                      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                                                      decoration: BoxDecoration(
                                                        color: isUnmarkedCompleted
                                                            ? colors.warningBg
                                                            : (item.attendanceMarked == true ? colors.presentBg : colors.surfaceMuted),
                                                        borderRadius: BorderRadius.circular(6),
                                                        border: Border.all(
                                                          color: isUnmarkedCompleted
                                                              ? colors.warning.withValues(alpha: 0.45)
                                                              : (item.attendanceMarked == true ? colors.present.withValues(alpha: 0.45) : colors.border),
                                                        ),
                                                      ),
                                                      child: Text(
                                                        isUnmarkedCompleted
                                                            ? 'Ended • Pending'
                                                            : (item.attendanceMarked == true ? 'Marked' : 'Completed'),
                                                        style: TextStyle(
                                                          fontSize: 10,
                                                          fontWeight: FontWeight.bold,
                                                          color: isUnmarkedCompleted
                                                              ? colors.warning
                                                              : (item.attendanceMarked == true ? colors.present : colors.textSecondary),
                                                        ),
                                                      ),
                                                    )
                                                  else
                                                    Container(
                                                      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                                                      decoration: BoxDecoration(
                                                        color: colors.infoBg,
                                                        borderRadius: BorderRadius.circular(6),
                                                      ),
                                                      child: Text(
                                                        'Upcoming',
                                                        style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: colors.info),
                                                      ),
                                                    ),
                                                ],
                                              ),
                                              const SizedBox(height: 6),
                                              Text(
                                                item.className,
                                                style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: colors.primary),
                                              ),
                                              const SizedBox(height: 2),
                                              Text(
                                                item.subjectCode.isNotEmpty && item.subjectCode != '—'
                                                    ? '${item.subjectCode} • ${item.subjectName}'
                                                    : item.subjectName,
                                                style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: colors.textPrimary),
                                              ),
                                              const SizedBox(height: 6),
                                              Row(
                                                children: [
                                                  Icon(
                                                    item.isSubstituted ? Icons.swap_horiz_rounded : Icons.person_rounded,
                                                    size: 14,
                                                    color: item.isSubstituted ? colors.warning : colors.textSecondary,
                                                  ),
                                                  const SizedBox(width: 4),
                                                  Expanded(
                                                    child: Text(
                                                      item.isSubstituted
                                                          ? 'Substitute: ${item.effectiveFacultyName}'
                                                          : 'Faculty: ${item.effectiveFacultyName}',
                                                      style: TextStyle(
                                                        fontSize: 12,
                                                        fontWeight: item.isSubstituted ? FontWeight.bold : FontWeight.normal,
                                                        color: item.isSubstituted ? colors.warning : colors.textSecondary,
                                                      ),
                                                      overflow: TextOverflow.ellipsis,
                                                    ),
                                                  ),
                                                  if (item.room != null && item.room!.isNotEmpty && item.room != '—')
                                                    Container(
                                                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1.5),
                                                      decoration: BoxDecoration(
                                                        color: colors.surfaceMuted,
                                                        borderRadius: BorderRadius.circular(4),
                                                        border: Border.all(color: colors.border),
                                                      ),
                                                      child: Text(
                                                        'Room ${item.room}',
                                                        style: TextStyle(fontSize: 10, fontWeight: FontWeight.w600, color: colors.textSecondary),
                                                      ),
                                                    ),
                                                ],
                                              ),
                                            ],
                                          ),
                                        ),
                                      ),
                                    );
                                  }),
                                );
                              },
                            ),
                        ],
                      ),
                    ),
                  ),
                ],
              ),
            );
          },
        ),

        const SizedBox(height: AppSpacing.md),

        // Today's Absentees Section (Replaced Detailed Attendance Records)
        _buildTodaysAbsenteesSection(colors, isDark, data, hodService),

      ],

    );

  }

  Widget _buildTodaysAbsenteesSection(
    AppColors colors,
    bool isDark,
    HodDashboardData data,
    HodService hodService,
  ) {
    List<HodTodayAbsentee> absentees = data.todayAbsentees;
    bool isRecorded = data.todayAttendance.attendanceRecorded;
    bool isLoading = false;
    String? errorMsg;
    try {
      absentees = hodService.todayAbsentees;
      isRecorded = hodService.todayAttendanceRecorded;
      isLoading = hodService.isAbsenteesLoading;
      errorMsg = hodService.absenteesError;
    } catch (_) {
      // Fall back gracefully when tests provide partial mocks
    }

    final badgeBg = !isRecorded
        ? colors.infoBg
        : (absentees.isEmpty ? colors.presentBg : colors.absentBg);
    final badgeFg = !isRecorded
        ? colors.info
        : (absentees.isEmpty ? colors.present : colors.absent);
    final badgeText = !isRecorded
        ? 'Pending'
        : '${absentees.length} Absent';

    return Container(
      padding: const EdgeInsets.all(AppSpacing.md),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: AppRadius.cardBorder,
        border: Border.all(color: isDark ? colors.borderStrong : colors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(7),
                decoration: BoxDecoration(
                  color: badgeBg,
                  shape: BoxShape.circle,
                ),
                child: Icon(Icons.person_off_rounded, size: 18, color: badgeFg),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      "Today's Absentees",
                      style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      '${data.department} • ${data.todayAttendance.date}',
                      style: TextStyle(fontSize: 12, color: colors.textSecondary),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ],
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: badgeBg,
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: badgeFg.withValues(alpha: 0.3)),
                ),
                child: Text(
                  badgeText,
                  style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: badgeFg),
                ),
              ),
              const SizedBox(width: 4),
              IconButton(
                tooltip: "Refresh Today's Absentees",
                visualDensity: VisualDensity.compact,
                icon: Icon(Icons.refresh_rounded, size: 18, color: colors.textSecondary),
                onPressed: isLoading
                    ? null
                    : () {
                        try {
                          hodService.fetchTodayAbsentees();
                        } catch (_) {}
                      },
              ),
            ],
          ),
          const SizedBox(height: 12),
          if (isLoading && absentees.isEmpty)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 18),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  SizedBox(
                    width: 18,
                    height: 18,
                    child: CircularProgressIndicator(strokeWidth: 2, color: colors.primary),
                  ),
                  const SizedBox(width: 10),
                  Text("Checking today's absentees...", style: TextStyle(fontSize: 13, color: colors.textSecondary)),
                ],
              ),
            )
          else if (errorMsg != null && absentees.isEmpty)
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: colors.errorBg,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: colors.error.withValues(alpha: 0.35)),
              ),
              child: Row(
                children: [
                  Icon(Icons.error_outline_rounded, color: colors.error, size: 20),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      "Unable to load today's absentees.",
                      style: TextStyle(fontSize: 13, color: colors.textPrimary, fontWeight: FontWeight.w500),
                    ),
                  ),
                  TextButton(
                    onPressed: () {
                      try {
                        hodService.fetchTodayAbsentees();
                      } catch (_) {}
                    },
                    child: Text('Retry', style: TextStyle(color: colors.error, fontWeight: FontWeight.bold)),
                  ),
                ],
              ),
            )
          else if (!isRecorded)
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: colors.infoBg,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: colors.info.withValues(alpha: 0.3)),
              ),
              child: Row(
                children: [
                  Icon(Icons.hourglass_empty_rounded, color: colors.info, size: 22),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Attendance has not yet been recorded today.',
                          style: TextStyle(fontSize: 13.5, fontWeight: FontWeight.w700, color: colors.textPrimary),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          'Absentees will appear here automatically once faculty submit today’s attendance.',
                          style: TextStyle(fontSize: 12, color: colors.textSecondary),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            )
          else if (absentees.isEmpty)
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: colors.presentBg,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: colors.present.withValues(alpha: 0.35)),
              ),
              child: Row(
                children: [
                  Icon(Icons.check_circle_outline_rounded, color: colors.present, size: 22),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'No students are absent today.',
                          style: TextStyle(fontSize: 13.5, fontWeight: FontWeight.w700, color: colors.textPrimary),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          'All marked department students are present or on duty.',
                          style: TextStyle(fontSize: 12, color: colors.textSecondary),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            )
          else
            Column(
              children: List.generate(absentees.length, (idx) {
                final student = absentees[idx];
                final initials = student.studentName.trim().isNotEmpty
                    ? student.studentName.trim().split(RegExp(r'\s+')).take(2).map((w) => w[0].toUpperCase()).join()
                    : '?';
                return Container(
                  margin: EdgeInsets.only(bottom: idx == absentees.length - 1 ? 0 : 8),
                  decoration: BoxDecoration(
                    color: colors.surfaceElevated,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: colors.border),
                  ),
                  child: InkWell(
                    borderRadius: BorderRadius.circular(12),
                    onTap: () {
                      showModalBottomSheet(
                        context: context,
                        isScrollControlled: true,
                        builder: (_) => HodStudentDetailSheet(studentId: student.studentId),
                      );
                    },
                    child: Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                      child: Row(
                        children: [
                          CircleAvatar(
                            radius: 18,
                            backgroundColor: colors.absentBg,
                            child: Text(
                              initials,
                              style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: colors.absent),
                            ),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  student.studentName,
                                  style: TextStyle(fontSize: 13.5, fontWeight: FontWeight.w700, color: colors.textPrimary),
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                ),
                                const SizedBox(height: 2),
                                Text(
                                  '${student.rollNumber} • ${student.className}',
                                  style: TextStyle(fontSize: 12, color: colors.textSecondary),
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                ),
                              ],
                            ),
                          ),
                          const SizedBox(width: 8),
                          Flexible(
                            flex: 0,
                            child: Container(
                              constraints: const BoxConstraints(maxWidth: 145),
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                              decoration: BoxDecoration(
                                color: colors.absentBg,
                                borderRadius: BorderRadius.circular(8),
                                border: Border.all(color: colors.absent.withValues(alpha: 0.3)),
                              ),
                              child: Text(
                                student.statusLabel,
                                style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: colors.absent),
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                );
              }),
            ),
        ],
      ),
    );
  }




  Widget _buildMyTeachingTab(AppColors colors, bool isDark, HodService hodService) {
    final data = hodService.dashboardData;
    if (data == null) {
      return const Center(child: CircularProgressIndicator());
    }
    return DefaultTabController(
      length: 2,
      child: Column(
        children: [
          Container(
            color: colors.surfaceElevated,
            child: TabBar(
              labelColor: colors.primary,
              unselectedLabelColor: colors.textSecondary,
              indicatorColor: colors.primary,
              tabs: const [
                Tab(icon: Icon(Icons.today_rounded, size: 18), text: 'Today'),
                Tab(icon: Icon(Icons.view_week_rounded, size: 18), text: 'Weekly Schedule'),
              ],
            ),
          ),
          Expanded(
            child: TabBarView(
              children: [
                Builder(
                  builder: (tabCtx) => RefreshIndicator(
                    onRefresh: _refreshData,
                    color: colors.primary,
                    child: ListView(
                      padding: const EdgeInsets.all(AppSpacing.md),
                      children: [
                        _buildMyTeachingSection(
                          data,
                          colors,
                          isDark,
                          onOpenWeeklyTimetable: () => DefaultTabController.of(tabCtx).animateTo(1),
                        ),
                      ],
                    ),
                  ),
                ),
                _buildMyTeachingTimetableView(colors, isDark, hodService),
              ],
            ),
          ),
        ],
      ),
    );
  }

  void _openMyTeachingScreen(BuildContext rootCtx) {
    Navigator.of(rootCtx).push(
      MaterialPageRoute(
        builder: (_) => ValueListenableBuilder<int>(
          valueListenable: _subRouteTick,
          builder: (routeCtx, _, __) {
            final colors = routeCtx.colors;
            final isDark = colors.isDark;
            final hodService = Provider.of<HodService>(routeCtx);
            final data = hodService.dashboardData;

            return DefaultTabController(
              length: 2,
              child: Scaffold(
                backgroundColor: colors.background,
                appBar: AppBar(
                  title: const Text(
                    'My Teaching',
                    style: TextStyle(fontWeight: FontWeight.bold),
                  ),
                  backgroundColor: colors.surfaceElevated,
                  foregroundColor: colors.textPrimary,
                  elevation: 0,
                  actions: [
                    IconButton(
                      icon: const Icon(Icons.refresh_rounded),
                      tooltip: 'Refresh My Teaching',
                      onPressed: _refreshData,
                    ),
                  ],
                  bottom: TabBar(
                    labelColor: colors.primary,
                    unselectedLabelColor: colors.textSecondary,
                    indicatorColor: colors.primary,
                    tabs: const [
                      Tab(icon: Icon(Icons.today_rounded, size: 18), text: 'Today'),
                      Tab(icon: Icon(Icons.view_week_rounded, size: 18), text: 'Weekly Schedule'),
                    ],
                  ),
                ),
                body: data == null
                    ? const Center(child: CircularProgressIndicator())
                    : TabBarView(
                        children: [
                          Builder(
                            builder: (tabCtx) => RefreshIndicator(
                              onRefresh: _refreshData,
                              color: colors.primary,
                              child: ListView(
                                padding: const EdgeInsets.all(AppSpacing.md),
                                children: [
                                  _buildMyTeachingSection(
                                    data,
                                    colors,
                                    isDark,
                                    onOpenWeeklyTimetable: () => DefaultTabController.of(tabCtx).animateTo(1),
                                  ),
                                ],
                              ),
                            ),
                          ),
                          _buildMyTeachingTimetableView(colors, isDark, hodService),
                        ],
                      ),
              ),
            );
          },
        ),
      ),
    );
  }

  void _openSupportScreen(BuildContext rootCtx) {
    final hodService = Provider.of<HodService>(rootCtx, listen: false);
    hodService.fetchSupportTickets();
    Navigator.of(rootCtx).push(
      MaterialPageRoute(
        builder: (_) => ValueListenableBuilder<int>(
          valueListenable: _subRouteTick,
          builder: (routeCtx, _, __) {
            final colors = routeCtx.colors;
            final isDark = colors.isDark;
            final svc = Provider.of<HodService>(routeCtx);

            return Scaffold(
              backgroundColor: colors.background,
              appBar: AppBar(
                title: const Text(
                  'Support',
                  style: TextStyle(fontWeight: FontWeight.bold),
                ),
                backgroundColor: colors.surfaceElevated,
                foregroundColor: colors.textPrimary,
                elevation: 0,
                actions: [
                  IconButton(
                    icon: const Icon(Icons.refresh_rounded),
                    tooltip: 'Refresh Tickets',
                    onPressed: () => svc.fetchSupportTickets(),
                  ),
                ],
              ),
              body: _buildSupportTab(colors, isDark, svc),
            );
          },
        ),
      ),
    );
  }

  void _openDepartmentReportsPage(BuildContext rootCtx, String department) {
    Navigator.of(rootCtx).push(
      MaterialPageRoute(
        builder: (_) => HodDepartmentReportsScreen(department: department),
      ),
    );
  }

  // Legacy bottom-sheet fallback retained only for compatibility reference
  // ignore: unused_element
  void _showExportSheet(BuildContext context) {

    final colors = context.colors;

    showModalBottomSheet(

      context: context,

      backgroundColor: colors.surface,

      shape: const RoundedRectangleBorder(

        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),

      ),

      builder: (ctx) => SafeArea(

        child: Padding(

          padding: const EdgeInsets.all(20.0),

          child: Column(

            mainAxisSize: MainAxisSize.min,

            crossAxisAlignment: CrossAxisAlignment.start,

            children: [

              Row(

                children: [

                  Icon(Icons.file_download_outlined, color: colors.textPrimary),

                  const SizedBox(width: 10),

                  Text(

                    'Export Department Reports',

                    style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: colors.textPrimary),

                  ),

                ],

              ),

              const SizedBox(height: 16),

              ListTile(

                contentPadding: EdgeInsets.zero,

                leading: CircleAvatar(

                  backgroundColor: colors.presentBg,

                  child: Icon(Icons.table_chart, color: colors.present),

                ),

                title: const Text('Department Attendance (Excel)'),

                subtitle: const Text('Detailed student attendance list in .xlsx format'),

                trailing: const Icon(Icons.arrow_forward_ios, size: 14),

                onTap: () {

                  Navigator.pop(ctx);

                  _downloadReport(context, 'attendance', 'excel');

                },

              ),

              const Divider(),

              ListTile(

                contentPadding: EdgeInsets.zero,

                leading: CircleAvatar(

                  backgroundColor: colors.absentBg,

                  child: Icon(Icons.picture_as_pdf, color: colors.absent),

                ),

                title: const Text('Department Attendance (PDF)'),

                subtitle: const Text('Official formatted attendance report document'),

                trailing: const Icon(Icons.arrow_forward_ios, size: 14),

                onTap: () {

                  Navigator.pop(ctx);

                  _downloadReport(context, 'attendance', 'pdf');

                },

              ),

              const Divider(),

              ListTile(

                contentPadding: EdgeInsets.zero,

                leading: CircleAvatar(

                  backgroundColor: colors.selectedBg,

                  child: Icon(Icons.swap_horiz, color: colors.accent),

                ),

                title: const Text('Substitution History (PDF)'),

                subtitle: const Text('Faculty leave and substitute arrangements report'),

                trailing: const Icon(Icons.arrow_forward_ios, size: 14),

                onTap: () {

                  Navigator.pop(ctx);

                  _downloadReport(context, 'substitutions', 'pdf');

                },

              ),

            ],

          ),

        ),

      ),

    );

  }



  void _downloadReport(BuildContext context, String type, String format) async {

    if (_isExporting) return;

    setState(() {

      _isExporting = true;

    });



    final hodService = Provider.of<HodService>(context, listen: false);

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

      final bytes = await hodService.downloadReportBytes(

        type: type,

        format: format,

        date: TimezoneUtils.todayIst().toIso8601String().substring(0, 10),

      );

      if (!mounted) return;



      if (bytes != null && bytes.isNotEmpty) {

        final ext = format == 'excel' ? 'xlsx' : 'pdf';

        final mimeType = format == 'excel'

            ? 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'

            : 'application/pdf';

        final dateStr = TimezoneUtils.todayIst().toIso8601String().substring(0, 10);

        final fileName = 'Go-On_${type}_report_$dateStr.$ext';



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

          content: Text('Failed to generate report or department dataset is empty.'),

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



  Widget _buildMetricCard(AppColors colors, bool isDark, IconData icon, String value, String label, Color accent) {

    return Container(

      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 12),

      decoration: BoxDecoration(

        color: colors.surfaceElevated,

        borderRadius: BorderRadius.circular(14),

        border: Border.all(color: isDark ? colors.border : const Color(0xFFDCCFBF), width: 1.0),

      ),

      child: Row(

        children: [

          Container(

            padding: const EdgeInsets.all(8),

            decoration: BoxDecoration(

              color: accent.withValues(alpha: 0.15),

              shape: BoxShape.circle,

            ),

            child: Icon(icon, color: accent, size: 18),

          ),

          const SizedBox(width: 10),

          Expanded(

            child: Column(

              crossAxisAlignment: CrossAxisAlignment.start,

              children: [

                Text(

                  value,

                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: colors.textPrimary),

                ),

                Text(

                  label,

                  style: TextStyle(fontSize: 11, height: 1.2, color: colors.textSecondary),

                  maxLines: 2,

                  overflow: TextOverflow.ellipsis,

                ),

              ],

            ),

          ),

        ],

      ),

    );

  }



  Widget _buildAttendanceStatusSummarySection(
    AppColors colors,
    bool isDark,
    HodTodayAttendance att,
  ) {
    final periodLabel = att.date.isNotEmpty
        ? 'Today • ${att.weekday}, ${att.date}'
        : 'Today • ${att.weekday}';
    final rateColor = att.attendanceRecorded
        ? (att.attendancePercentage >= 75 ? colors.present : colors.absent)
        : colors.info;

    return Container(
      padding: const EdgeInsets.all(AppSpacing.md),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: AppRadius.cardBorder,
        border: Border.all(color: isDark ? colors.borderStrong : colors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(7),
                decoration: BoxDecoration(
                  color: colors.primary.withValues(alpha: isDark ? 0.18 : 0.10),
                  shape: BoxShape.circle,
                ),
                child: Icon(Icons.pie_chart_outline_rounded, size: 18, color: colors.primary),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Attendance Status Summary',
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.bold,
                        color: colors.textPrimary,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      periodLabel,
                      style: TextStyle(
                        fontSize: 12,
                        color: colors.textSecondary,
                      ),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
                decoration: BoxDecoration(
                  color: rateColor.withValues(alpha: isDark ? 0.18 : 0.12),
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: rateColor.withValues(alpha: 0.3)),
                ),
                child: Text(
                  att.attendanceRecorded ? '${att.attendancePercentage}%' : 'Pending',
                  style: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.bold,
                    color: rateColor,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          IntrinsicHeight(
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Expanded(
                  child: _buildAttendanceStatusTile(
                    colors: colors,
                    isDark: isDark,
                    icon: Icons.check_circle_rounded,
                    count: '${att.presentCount}',
                    label: 'Present',
                    accentColor: colors.present,
                    tintColor: colors.presentBg,
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: _buildAttendanceStatusTile(
                    colors: colors,
                    isDark: isDark,
                    icon: Icons.cancel_rounded,
                    count: '${att.absentCount}',
                    label: 'Absent',
                    accentColor: colors.absent,
                    tintColor: colors.absentBg,
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: _buildAttendanceStatusTile(
                    colors: colors,
                    isDark: isDark,
                    icon: Icons.badge_rounded,
                    count: '${att.odCount}',
                    label: 'On-Duty',
                    accentColor: colors.warning,
                    tintColor: colors.warningBg,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildAttendanceStatusTile({
    required AppColors colors,
    required bool isDark,
    required IconData icon,
    required String count,
    required String label,
    required Color accentColor,
    required Color tintColor,
  }) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 12),
      decoration: BoxDecoration(
        color: isDark
            ? tintColor.withValues(alpha: 0.22)
            : tintColor.withValues(alpha: 0.65),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(
          color: accentColor.withValues(alpha: isDark ? 0.35 : 0.24),
        ),
      ),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Container(
            padding: const EdgeInsets.all(7),
            decoration: BoxDecoration(
              color: accentColor.withValues(alpha: isDark ? 0.22 : 0.14),
              shape: BoxShape.circle,
            ),
            child: Icon(icon, size: 18, color: accentColor),
          ),
          const SizedBox(height: 8),
          FittedBox(
            fit: BoxFit.scaleDown,
            child: Text(
              count,
              maxLines: 1,
              style: TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.w800,
                color: accentColor,
              ),
            ),
          ),
          const SizedBox(height: 3),
          Text(
            label,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 12,
              fontWeight: FontWeight.w600,
              color: colors.textSecondary,
            ),
          ),
        ],
      ),
    );
  }



  // ───────────────────────────────────────────────────────────────────────────

// ───────────────────────────────────────────────────────────────────────────

  // MY TEACHING SECTION (HOD Personal Teaching Duty)

  // ───────────────────────────────────────────────────────────────────────────

  Widget _buildMyTeachingSection(
    HodDashboardData data,
    AppColors colors,
    bool isDark, {
    VoidCallback? onOpenWeeklyTimetable,
  }) {

    final teaching = data.myTeaching;

    final hasAssignments = teaching != null && teaching.hasAssignments;

    final todayClasses = teaching?.todayClasses ?? [];

    final currentClass = teaching?.currentClass;

    final upcomingClass = teaching?.upcomingClass;



    return Container(

      decoration: BoxDecoration(

        color: isDark ? colors.surfaceElevated : Colors.white,

        borderRadius: BorderRadius.circular(16),

        border: Border.all(

          color: currentClass != null ? Colors.green.shade400 : (isDark ? colors.border : const Color(0xFFDCCFBF)),

          width: currentClass != null ? 1.5 : 1.0,

        ),

        boxShadow: [

          BoxShadow(

            color: Colors.black.withValues(alpha: 0.04),

            blurRadius: 8,

            offset: const Offset(0, 2),

          ),

        ],

      ),

      child: Column(

        crossAxisAlignment: CrossAxisAlignment.start,

        children: [

          // Section Header

          Padding(

            padding: const EdgeInsets.all(AppSpacing.md),            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Expanded(
                  child: Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.all(8),
                        decoration: BoxDecoration(
                          color: isDark ? colors.surfaceElevated : colors.surfaceMuted,
                          shape: BoxShape.circle,
                        ),
                        child: Icon(
                          Icons.school_rounded,
                          color: colors.textPrimary,
                          size: 20,
                        ),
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
                                Text(
                                  'My Teaching',
                                  style: TextStyle(
                                    fontSize: 16,
                                    fontWeight: FontWeight.w800,
                                    color: colors.textPrimary,
                                  ),
                                ),
                                Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                                  decoration: BoxDecoration(
                                    color: todayClasses.isNotEmpty ? colors.infoBg : (isDark ? colors.surfaceMuted : const Color(0xFFF1EAE1)),
                                    borderRadius: BorderRadius.circular(6),
                                  ),
                                  child: Text(
                                    todayClasses.isNotEmpty ? '${todayClasses.length} TODAY' : 'NO CLASSES TODAY',
                                    style: TextStyle(
                                      fontSize: 10,
                                      fontWeight: FontWeight.bold,
                                      color: todayClasses.isNotEmpty ? colors.info : colors.textSecondary,
                                    ),
                                  ),
                                ),
                              ],
                            ),
                            Text(
                              hasAssignments
                                  ? '${teaching.allAssignments.length} assigned subject(s) in ${data.department}'
                                  : 'Personal teaching assignments & attendance',
                              style: TextStyle(fontSize: 11, color: colors.textSecondary),
                              overflow: TextOverflow.ellipsis,
                              maxLines: 2,
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 8),
                TextButton.icon(
                  onPressed: () {
                    if (onOpenWeeklyTimetable != null) {
                      onOpenWeeklyTimetable();
                    } else {
                      setState(() {
                        _isMyTeachingTimetable = true;
                        _currentNavIndex = 3; // Timetable tab
                      });
                    }
                  },
                  icon: const Icon(Icons.calendar_month_rounded, size: 15),
                  label: const Text('Timetable', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
                  style: TextButton.styleFrom(
                    foregroundColor: colors.textPrimary,
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                    visualDensity: VisualDensity.compact,
                  ),
                ),
              ],
            ),
          ),

          const Divider(height: 1),



          // Body: Empty State or Class Cards

          if (!hasAssignments)

            Padding(

              padding: const EdgeInsets.all(20.0),

              child: Center(

                child: Column(

                  children: [

                    Icon(Icons.menu_book_rounded, size: 40, color: colors.textSecondary.withValues(alpha: 0.6)),

                    const SizedBox(height: 8),

                    Text(

                      'No teaching sessions are assigned to you.',

                      textAlign: TextAlign.center,

                      style: TextStyle(fontSize: 14, fontWeight: FontWeight.bold, color: colors.textPrimary),

                    ),

                    const SizedBox(height: 4),

                    Text(

                      'You are not currently assigned to teach any classes or subjects in ${data.department}. Classes can be configured via Admin settings.',

                      textAlign: TextAlign.center,

                      style: TextStyle(fontSize: 12, color: colors.textSecondary),

                    ),

                  ],

                ),

              ),

            )

          else if (todayClasses.isEmpty)

            Padding(

              padding: const EdgeInsets.all(16.0),

              child: Center(

                child: Column(

                  children: [

                    Icon(Icons.event_available_rounded, size: 36, color: colors.textSecondary.withValues(alpha: 0.6)),

                    const SizedBox(height: 8),

                    Text(

                      'No Classes Scheduled Today (${data.todayAttendance.weekday})',

                      style: TextStyle(fontSize: 14, fontWeight: FontWeight.bold, color: colors.textPrimary),

                    ),

                    const SizedBox(height: 4),

                    Text(

                      'You have ${teaching.allAssignments.length} teaching assignment(s), but none on today\'s timetable.',

                      style: TextStyle(fontSize: 12, color: colors.textSecondary),

                    ),

                    const SizedBox(height: 10),

                    OutlinedButton.icon(

                      onPressed: () {
                        if (onOpenWeeklyTimetable != null) {
                          onOpenWeeklyTimetable();
                        } else {
                          setState(() {
                            _isMyTeachingTimetable = true;
                            _currentNavIndex = 2;
                          });
                        }
                      },

                      icon: const Icon(Icons.view_week_rounded, size: 14),

                      label: const Text('View Full Week Schedule', style: TextStyle(fontSize: 12)),

                      style: OutlinedButton.styleFrom(

                        foregroundColor: colors.textPrimary,

                        side: BorderSide(color: isDark ? colors.borderStrong : colors.border),

                      ),

                    ),

                  ],

                ),

              ),

            )

          else ...[

            // 1. Current Ongoing Class Live Card (if any)

            if (currentClass != null) ...[

              Container(

                margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),

                padding: const EdgeInsets.all(12),

                decoration: BoxDecoration(

                  color: colors.presentBg,

                  borderRadius: BorderRadius.circular(12),

                  border: Border.all(color: colors.present.withValues(alpha: 0.55), width: 1.2),

                ),

                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Row(
                      children: [
                        Container(
                          padding: const EdgeInsets.all(8),
                          decoration: BoxDecoration(
                            color: colors.present.withValues(alpha: 0.16),
                            shape: BoxShape.circle,
                          ),
                          child: Icon(Icons.sensors_rounded, color: colors.present, size: 20),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Wrap(
                                spacing: 6,
                                runSpacing: 4,
                                crossAxisAlignment: WrapCrossAlignment.center,
                                children: [
                                  Container(
                                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                    decoration: BoxDecoration(
                                      color: colors.present,
                                      borderRadius: BorderRadius.circular(4),
                                    ),
                                    child: Text(
                                      'CURRENT CLASS IN PROGRESS',
                                      style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.bold, color: colors.onSuccess),
                                    ),
                                  ),
                                  Text(
                                    '${currentClass.periodName} (${TimezoneUtils.format24hTo12h(currentClass.startTime)} - ${TimezoneUtils.format24hTo12h(currentClass.endTime)})',
                                    style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: colors.textSecondary),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 4),
                              Text(
                                '${currentClass.subjectName} (${currentClass.subjectCode})',
                                style: TextStyle(fontSize: 14, fontWeight: FontWeight.bold, color: colors.textPrimary),
                              ),
                              Text(
                                currentClass.className,
                                style: TextStyle(fontSize: 12, color: colors.textSecondary),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    ElevatedButton.icon(
                      onPressed: currentClass.canMarkAttendance
                          ? () => _openAttendanceEntry(currentClass, currentClass.date ?? data.todayAttendance.date)
                          : null,
                      icon: const Icon(Icons.fact_check_rounded, size: 15),
                      label: Text(
                        currentClass.attendanceMarked || currentClass.status == 'COMPLETED' ? 'View / Update Attendance' : 'Mark Attendance',
                        style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold),
                      ),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: colors.primary,
                        foregroundColor: colors.onPrimary,
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
                      ),
                    ),
                  ],
                ),

              ),

            ],



            // 2. Next Upcoming Class Preview (if upcoming exists and not ongoing)

            if (upcomingClass != null && currentClass == null) ...[

              Container(

                margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),

                padding: const EdgeInsets.all(12),

                decoration: BoxDecoration(

                  color: isDark ? colors.infoBg : const Color(0xFFE3F2FD),

                  borderRadius: BorderRadius.circular(12),

                  border: Border.all(color: colors.info.withValues(alpha: 0.45), width: 1.0),

                ),

                child: Row(

                  children: [

                    Container(

                      padding: const EdgeInsets.all(8),

                      decoration: BoxDecoration(

                        color: colors.info.withValues(alpha: 0.16),

                        shape: BoxShape.circle,

                      ),

                      child: Icon(Icons.schedule_rounded, color: colors.info, size: 18),

                    ),

                    const SizedBox(width: 10),

                    Expanded(

                      child: Column(

                        crossAxisAlignment: CrossAxisAlignment.start,

                        children: [

                          Row(

                            children: [

                              Container(

                                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),

                                decoration: BoxDecoration(

                                  color: colors.info,

                                  borderRadius: BorderRadius.circular(4),

                                ),

                                child: Text(

                                  'NEXT UPCOMING CLASS',

                                  style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.bold, color: colors.onInfo),

                                ),

                              ),

                              const SizedBox(width: 6),

                              Text(

                                '${upcomingClass.periodName} (${TimezoneUtils.format24hTo12h(upcomingClass.startTime)})',

                                style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: colors.textSecondary),

                              ),

                            ],

                          ),

                          const SizedBox(height: 3),

                          Text(

                            '${upcomingClass.subjectName} (${upcomingClass.subjectCode}) — ${upcomingClass.className}',

                            style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: colors.textPrimary),

                          ),

                        ],

                      ),

                    ),

                  ],

                ),

              ),

            ],



            // 3. Today's Period Cards List

            Padding(

              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),

              child: Column(

                crossAxisAlignment: CrossAxisAlignment.start,

                children: [

                  Padding(

                    padding: const EdgeInsets.only(bottom: 6, top: 4),

                    child: Text(

                      'TODAY\'S SCHEDULE (${data.todayAttendance.weekday})',

                      style: TextStyle(

                        fontSize: 11,

                        fontWeight: FontWeight.bold,

                        letterSpacing: 0.8,

                        color: colors.textSecondary,

                      ),

                    ),

                  ),

                  ...todayClasses.map((tc) => _buildTeachingClassCard(tc, data.todayAttendance.date, colors, isDark)),

                ],

              ),

            ),

          ],

        ],

      ),

    );

  }



  Widget _buildTeachingClassCard(

    HodTeachingClassItem tc,

    String dateStr,

    AppColors colors,

    bool isDark,

  ) {

    Color statusColor;

    String statusLabel;

    IconData statusIcon;



    if (tc.isSubstitutedOut) {

      statusColor = Colors.orange;

      statusLabel = 'Substituted: ${tc.substituteFacultyName ?? "Assigned"}';

      statusIcon = Icons.swap_horiz_rounded;

    } else if (tc.status == 'COMPLETED') {

      statusColor = Colors.green;

      statusLabel = 'Completed';

      statusIcon = Icons.check_circle_rounded;

    } else if (tc.status == 'IN_PROGRESS') {

      statusColor = colors.warning;

      statusLabel = 'In Progress';

      statusIcon = Icons.timelapse_rounded;

    } else {

      statusColor = colors.textMuted;

      statusLabel = 'Scheduled';

      statusIcon = Icons.schedule_rounded;

    }



    return Container(

      margin: const EdgeInsets.only(bottom: 8),

      padding: const EdgeInsets.all(12),

      decoration: BoxDecoration(

        color: isDark ? colors.surfaceMuted : const Color(0xFFFAF7F3),

        borderRadius: BorderRadius.circular(12),

        border: Border.all(color: colors.border),

      ),

      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [

          // Period & Time Badge

          Container(

            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),

            decoration: BoxDecoration(

              color: isDark ? colors.surfaceElevated : const Color(0xFF2B1A13).withValues(alpha: 0.08),

              borderRadius: BorderRadius.circular(8),

            ),

            child: Column(

              children: [

                Text(

                  tc.periodName,

                  style: TextStyle(

                    fontSize: 12,

                    fontWeight: FontWeight.bold,

                    color: colors.textPrimary,

                  ),

                ),

                Text(

                  TimezoneUtils.format24hTo12h(tc.startTime),

                  style: TextStyle(fontSize: 10, color: colors.textSecondary),

                ),

              ],

            ),

          ),

          const SizedBox(width: 12),



          // Subject & Class Details

          Expanded(

            child: Column(

              crossAxisAlignment: CrossAxisAlignment.start,

              children: [

                Row(

                  children: [

                    Flexible(

                      child: Text(

                        tc.subjectName,

                        style: TextStyle(

                          fontSize: 14,

                          fontWeight: FontWeight.bold,

                          color: colors.textPrimary,

                        ),

                        maxLines: 1,

                        overflow: TextOverflow.ellipsis,

                      ),

                    ),

                    const SizedBox(width: 6),

                    Container(

                      padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1),

                      decoration: BoxDecoration(

                        color: isDark ? colors.surfaceElevated : colors.surfaceMuted,

                        borderRadius: BorderRadius.circular(4),

                      ),

                      child: Text(

                        tc.subjectCode,

                        style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: colors.textPrimary),

                      ),

                    ),

                  ],

                ),

                const SizedBox(height: 2),

                Text(

                  tc.className,

                  style: TextStyle(fontSize: 12, color: colors.textSecondary),

                  maxLines: 1,

                  overflow: TextOverflow.ellipsis,

                ),

                const SizedBox(height: 4),

                Wrap(
                  spacing: 6,
                  runSpacing: 4,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(statusIcon, size: 13, color: statusColor),
                        const SizedBox(width: 4),
                        Flexible(
                          child: Text(
                            statusLabel,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: statusColor),
                          ),
                        ),
                      ],
                    ),
                    if (tc.isSubstituteDuty)
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                        decoration: BoxDecoration(
                          color: colors.selectedBg,
                          borderRadius: BorderRadius.circular(4),
                        ),
                        child: Text(
                          'Covering for ${tc.originalFacultyName ?? "Faculty"}',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.bold, color: colors.accent),
                        ),
                      ),
                  ],
                ),

              ],

            ),

          ),

        ],

      ),

      const SizedBox(height: 8),

      // Action Button

      if (tc.canMarkAttendance)

        Align(
          alignment: Alignment.centerRight,
          child: ElevatedButton.icon(
            onPressed: () => _openAttendanceEntry(tc, tc.date ?? dateStr),
            icon: Icon(
              tc.attendanceMarked || tc.status == 'COMPLETED'
                  ? Icons.edit_note_rounded
                  : Icons.fact_check_rounded,
              size: 14,
            ),
            label: Text(
              tc.attendanceMarked ? 'View / Update' : 'Mark Attendance',
              style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.bold),
            ),
            style: ElevatedButton.styleFrom(
              backgroundColor: tc.attendanceMarked
                  ? colors.surfaceElevated
                  : colors.primary,
              foregroundColor: tc.attendanceMarked
                  ? colors.textPrimary
                  : colors.onPrimary,
              side: tc.attendanceMarked ? BorderSide(color: colors.borderStrong) : null,
              elevation: 0,
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            ),
          ),
        )

      else

        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            if (tc.lockReason != null && tc.lockReason!.isNotEmpty)
              Expanded(
                child: Text(
                  tc.lockReason!,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(fontSize: 11, color: colors.textMuted),
                ),
              )
            else
              const Spacer(),
            const SizedBox(width: 8),
            Tooltip(
              message: tc.lockReason ?? 'Attendance not available for this session',
              child: ElevatedButton.icon(
                onPressed: null,
                icon: const Icon(Icons.lock_outline_rounded, size: 13),
                label: const Text(
                  'Mark Attendance',
                  style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold),
                ),
                style: ElevatedButton.styleFrom(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                ),
              ),
            ),
          ],
        ),

    ],

  ),

);

  }



  Future<void> _openAttendanceEntry(HodTeachingClassItem tc, String dateStr) async {

    await Navigator.of(context).push(

      MaterialPageRoute(

        builder: (_) => FacultyAttendanceEntryScreen(

          timetableEntryId: tc.timetableEntryId,

          date: dateStr,

          dayOfWeek: tc.dayOfWeek,

          periodName: tc.periodName,

          periodTime: '${TimezoneUtils.format24hTo12h(tc.startTime)} - ${TimezoneUtils.format24hTo12h(tc.endTime)}',

          subjectCode: tc.subjectCode,

          subjectName: tc.subjectName,

          className: tc.className,

        ),

      ),

    );

    if (mounted) {

      await _refreshData();

    }

  }



  // TAB 1: STUDENTS & CLASSES

  // ───────────────────────────────────────────────────────────────────────────

  Widget _buildStudentsTab(AppColors colors, bool isDark, HodService hodService) {
    final students = hodService.students;
    final classes = hodService.classes;

    return Column(
      children: [
        // Filter bar
        Padding(
          padding: const EdgeInsets.all(AppSpacing.sm),
          child: Column(
            children: [
              TextField(
                controller: _studentSearchController,
                decoration: InputDecoration(
                  hintText: 'Search student by name or roll number...',
                  prefixIcon: const Icon(Icons.search),
                  suffixIcon: _studentSearchController.text.isNotEmpty
                      ? IconButton(
                          icon: const Icon(Icons.clear, size: 18),
                          onPressed: () {
                            _studentSearchController.clear();
                            setState(() => _studentSearchQuery = '');
                            hodService.fetchStudents(
                              search: '',
                              classId: _selectedClassFilter,
                              shortageOnly: _shortageOnly,
                            );
                          },
                        )
                      : null,
                  filled: true,
                  fillColor: colors.surfaceElevated,
                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide.none),
                  contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                ),
                onChanged: (val) {
                  _studentSearchQuery = val;
                  setState(() {});
                  hodService.fetchStudents(
                    search: val,
                    classId: _selectedClassFilter,
                    shortageOnly: _shortageOnly,
                  );
                },
              ),
              const SizedBox(height: 8),
              Row(
                children: [
                  Expanded(
                    child: Semantics(
                      label: 'Filter Class',
                      child: DropdownButtonFormField<int?>(
                        initialValue: _selectedClassFilter,
                        isExpanded: true,
                        decoration: InputDecoration(
                          filled: true,
                          fillColor: colors.surfaceElevated,
                          border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide.none),
                          enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide.none),
                          focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide(color: colors.primary.withValues(alpha: 0.45), width: 1.2)),
                          contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                        ),
                      items: [
                        const DropdownMenuItem<int?>(
                          value: null,
                          child: Text('All Department Classes', overflow: TextOverflow.ellipsis),
                        ),
                        ...classes.map(
                          (c) => DropdownMenuItem<int?>(
                            value: c.id,
                            child: Text(c.name, overflow: TextOverflow.ellipsis),
                          ),
                        ),
                      ],
                      onChanged: (val) {
                        setState(() => _selectedClassFilter = val);
                        hodService.fetchStudents(
                          classId: val,
                          search: _studentSearchController.text,
                          shortageOnly: _shortageOnly,
                        );
                      },
                    ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  FilterChip(
                    label: const Text('Shortage (<75%)'),
                    selected: _shortageOnly,
                    selectedColor: colors.absentBg,
                    checkmarkColor: colors.absent,
                    side: BorderSide(
                      color: _shortageOnly ? colors.absent.withValues(alpha: 0.5) : colors.borderStrong,
                    ),
                    labelStyle: TextStyle(
                      fontSize: 12,
                      fontWeight: _shortageOnly ? FontWeight.w700 : FontWeight.w500,
                      color: _shortageOnly ? colors.absent : colors.textPrimary,
                    ),
                    onSelected: (val) {
                      setState(() => _shortageOnly = val);
                      hodService.fetchStudents(
                        classId: _selectedClassFilter,
                        search: _studentSearchController.text,
                        shortageOnly: val,
                      );
                    },
                  ),
                ],
              ),
            ],
          ),
        ),

        // Scope, Count & Export Controls Banner
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
          child: LayoutBuilder(
            builder: (ctx, constraints) {
              final activeClassName = _selectedClassFilter == null
                  ? 'All Classes'
                  : classes.firstWhere(
                      (c) => c.id == _selectedClassFilter,
                      orElse: () => HodClassItem(id: 0, name: 'Class', advisorName: '', studentCount: 0),
                    ).name;

              final countText = _selectedClassFilter == null
                  ? 'All Classes (${hodService.totalStudents} total)'
                  : '$activeClassName (${hodService.totalStudents} students)';

              final isNarrow = constraints.maxWidth < 600;

              return Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Expanded(
                        child: Wrap(
                          crossAxisAlignment: WrapCrossAlignment.center,
                          spacing: 8,
                          children: [
                            Text(
                              countText,
                              style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: colors.textSecondary),
                            ),
                            if (_shortageOnly)
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                decoration: BoxDecoration(
                                  color: colors.absentBg,
                                  borderRadius: BorderRadius.circular(4),
                                  border: Border.all(color: colors.absent.withValues(alpha: 0.35)),
                                ),
                                child: Text('Shortage Alert', style: TextStyle(fontSize: 10, color: colors.absent, fontWeight: FontWeight.bold)),
                              ),
                          ],
                        ),
                      ),
                      if (!isNarrow)
                        Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            OutlinedButton.icon(
                              onPressed: (_isExportingStudents || students.isEmpty)
                                  ? null
                                  : () => _downloadStudentsList('excel'),
                              icon: const Icon(Icons.table_chart, size: 14, color: Color(0xFF16A34A)),
                              label: const Text('Export Excel (.xlsx)', style: TextStyle(fontSize: 11)),
                              style: OutlinedButton.styleFrom(
                                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                                side: BorderSide(color: isDark ? colors.borderStrong : const Color(0xFF16A34A)),
                                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                              ),
                            ),
                            const SizedBox(width: 8),
                            ElevatedButton.icon(
                              onPressed: (_isExportingStudents || students.isEmpty)
                                  ? null
                                  : () => _downloadStudentsList('pdf'),
                              icon: const Icon(Icons.picture_as_pdf, size: 14),
                              label: const Text('Export PDF', style: TextStyle(fontSize: 11)),
                              style: ElevatedButton.styleFrom(
                                backgroundColor: colors.primary,
                                foregroundColor: colors.onPrimary,
                                disabledBackgroundColor: isDark ? colors.surfaceTint : colors.border,
                                disabledForegroundColor: isDark ? colors.textSecondary : colors.textMuted,
                                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                              ),
                            ),
                          ],
                        ),
                    ],
                  ),
                  if (isNarrow) ...[
                    const SizedBox(height: 6),
                    Row(
                      children: [
                        Expanded(
                          child: OutlinedButton.icon(
                            onPressed: (_isExportingStudents || students.isEmpty)
                                ? null
                                : () => _downloadStudentsList('excel'),
                            icon: const Icon(Icons.table_chart, size: 14, color: Color(0xFF16A34A)),
                            label: const Text('Export Excel (.xlsx)', style: TextStyle(fontSize: 11)),
                            style: OutlinedButton.styleFrom(
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
                              side: BorderSide(color: isDark ? colors.borderStrong : const Color(0xFF16A34A)),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                            ),
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: ElevatedButton.icon(
                            onPressed: (_isExportingStudents || students.isEmpty)
                                ? null
                                : () => _downloadStudentsList('pdf'),
                            icon: const Icon(Icons.picture_as_pdf, size: 14),
                            label: const Text('Export PDF', style: TextStyle(fontSize: 11)),
                            style: ElevatedButton.styleFrom(
                              backgroundColor: colors.primary,
                              foregroundColor: colors.onPrimary,
                              disabledBackgroundColor: isDark ? colors.surfaceTint : colors.border,
                              disabledForegroundColor: isDark ? colors.textSecondary : colors.textMuted,
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ],
                ],
              );
            },
          ),
        ),

        // Students List
        Expanded(
          child: hodService.isStudentsLoading
              ? const Center(child: CircularProgressIndicator())
              : students.isEmpty
                  ? Center(
                      child: Text('No students found matching filters.', style: TextStyle(color: colors.textSecondary)),
                    )
                  : ListView.separated(
                      padding: const EdgeInsets.fromLTRB(AppSpacing.sm, 4, AppSpacing.sm, 125),
                      itemCount: students.length,
                      separatorBuilder: (_, __) => const SizedBox(height: 6),
                      itemBuilder: (context, index) {
                        final s = students[index];
                        return ListTile(
                          tileColor: colors.surfaceElevated,
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                          leading: CircleAvatar(
                            backgroundColor: s.isShortage ? colors.absentBg : colors.presentBg,
                            child: Text(
                              '${s.attendancePercentage.toInt()}%',
                              style: TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.bold,
                                color: s.isShortage ? colors.absent : colors.present,
                              ),
                            ),
                          ),
                          title: Text(s.fullName, style: TextStyle(fontWeight: FontWeight.bold, color: colors.textPrimary)),
                          subtitle: Text('${s.rollNumber} • ${s.className}', style: TextStyle(fontSize: 12, color: colors.textSecondary)),
                          trailing: const Icon(Icons.chevron_right_rounded),
                          onTap: () {
                            showModalBottomSheet(
                              context: context,
                              isScrollControlled: true,
                              builder: (_) => HodStudentDetailSheet(studentId: s.id),
                            );
                          },
                        );
                      },
                    ),
        ),
      ],
    );
  }

  // ───────────────────────────────────────────────────────────────────────────

  Widget _buildTimetableTab(AppColors colors, bool isDark, HodService hodService) {

    final classes = hodService.classes;

    final myTeaching = hodService.dashboardData?.myTeaching;

    final currentClassId = _selectedTimetableClassId ?? (classes.isNotEmpty ? classes.first.id : null);

    final selectedClassObj = classes.firstWhere(

      (c) => c.id == currentClassId,

      orElse: () => HodClassItem(id: 0, name: 'All Classes', advisorName: '', studentCount: 0),

    );



    return Column(

      children: [

        // ─────────────────────────────────────────────────────────────────────

        // 1. Prominent Timetable View Mode Selector

        // ─────────────────────────────────────────────────────────────────────

        Container(

          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),

          decoration: BoxDecoration(

            color: colors.surfaceElevated,

            border: Border(bottom: BorderSide(color: colors.border)),

          ),

          child: Row(

            children: [

              Expanded(

                child: ChoiceChip(

                  showCheckmark: false,

                  visualDensity: VisualDensity.compact,

                  padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 2),

                  avatar: Icon(

                    Icons.domain_rounded,

                    size: 15,

                    color: (_isDepartmentTimetable && !_isMyTeachingTimetable)

                        ? colors.onPrimary
                        : colors.textSecondary,

                  ),

                  label: Center(

                    child: Text(

                      'Dept (${classes.length})',

                      overflow: TextOverflow.ellipsis,

                    ),

                  ),

                  selected: _isDepartmentTimetable && !_isMyTeachingTimetable,

                  selectedColor: colors.primary,

                  labelStyle: TextStyle(

                    fontSize: 11,

                    fontWeight: FontWeight.bold,

                    color: (_isDepartmentTimetable && !_isMyTeachingTimetable)

                        ? colors.onPrimary
                        : colors.textPrimary,

                  ),

                  onSelected: (val) {

                    if (val) {

                      setState(() {

                        _isDepartmentTimetable = true;

                        _isMyTeachingTimetable = false;

                      });

                    }

                  },

                ),

              ),

              const SizedBox(width: 6),

              Expanded(

                child: ChoiceChip(

                  showCheckmark: false,

                  visualDensity: VisualDensity.compact,

                  padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 2),

                  avatar: Icon(

                    Icons.school_rounded,

                    size: 15,

                    color: (!_isDepartmentTimetable && !_isMyTeachingTimetable)

                        ? colors.onPrimary
                        : colors.textSecondary,

                  ),

                  label: const Center(

                    child: Text(

                      'By Class',

                      overflow: TextOverflow.ellipsis,

                    ),

                  ),

                  selected: !_isDepartmentTimetable && !_isMyTeachingTimetable,

                  selectedColor: colors.primary,

                  labelStyle: TextStyle(

                    fontSize: 11,

                    fontWeight: FontWeight.bold,

                    color: (!_isDepartmentTimetable && !_isMyTeachingTimetable)

                        ? colors.onPrimary
                        : colors.textPrimary,

                  ),

                  onSelected: (val) {

                    if (val) {

                      setState(() {

                        _isDepartmentTimetable = false;

                        _isMyTeachingTimetable = false;

                      });

                    }

                  },

                ),

              ),

              if (myTeaching != null && (myTeaching.allAssignments.isNotEmpty || _isMyTeachingTimetable)) ...[

                const SizedBox(width: 6),

                ChoiceChip(

                  showCheckmark: false,

                  visualDensity: VisualDensity.compact,

                  padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 2),

                  avatar: Icon(

                    Icons.person_pin_rounded,

                    size: 15,

                    color: _isMyTeachingTimetable

                        ? colors.onPrimary
                        : colors.textSecondary,

                  ),

                  label: Text('Mine (${myTeaching.allAssignments.length})'),

                  selected: _isMyTeachingTimetable,

                  selectedColor: colors.primary,

                  labelStyle: TextStyle(

                    fontSize: 11,

                    fontWeight: FontWeight.bold,

                    color: _isMyTeachingTimetable

                        ? colors.onPrimary
                        : colors.textPrimary,

                  ),

                  onSelected: (val) {

                    if (val) {

                      setState(() {

                        _isMyTeachingTimetable = true;

                      });

                    }

                  },

                ),

              ],

            ],

          ),

        ),



        // Route to respective sub-view

        if (_isMyTeachingTimetable)

          Expanded(child: _buildMyTeachingTimetableView(colors, isDark, hodService))

        else if (_isDepartmentTimetable)

          Expanded(child: _buildDepartmentTimetableView(colors, isDark, hodService, classes))

        else

          Expanded(child: _buildIndividualClassTimetableView(colors, isDark, hodService, classes, currentClassId, selectedClassObj)),

      ],

    );

  }



  // ───────────────────────────────────────────────────────────────────────────

  // VIEW A: Department Timetable (Combined Grid Across All Department Classes)

  // ───────────────────────────────────────────────────────────────────────────

  Widget _buildDepartmentTimetableView(

    AppColors colors,

    bool isDark,

    HodService hodService,

    List<HodClassItem> classes,

  ) {

    final todayWeekday = _getTodayWeekday();



    return Column(

      children: [

        // Weekday Selector Bar

        Container(

          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),

          decoration: BoxDecoration(

            color: isDark ? colors.surfaceMuted : Colors.white,

            border: Border(bottom: BorderSide(color: colors.border)),

          ),

          child: Row(
            children: _weekdays.map((day) {
              final isSelected = day == _selectedTimetableDay;
              final isToday = day == todayWeekday;
              return Expanded(
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 2),
                  child: ChoiceChip(
                    showCheckmark: false,
                    visualDensity: VisualDensity.compact,
                    materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
                    labelPadding: const EdgeInsets.symmetric(horizontal: 2),
                    padding: const EdgeInsets.symmetric(horizontal: 2, vertical: 2),
                    label: FittedBox(
                      fit: BoxFit.scaleDown,
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          if (isToday) ...[
                            const Icon(Icons.circle, size: 7, color: Colors.green),
                            const SizedBox(width: 3),
                          ],
                          Text(day.substring(0, 3)),
                        ],
                      ),
                    ),
                    selected: isSelected,
                    selectedColor: colors.primary,
                    labelStyle: TextStyle(
                      fontSize: 11.5,
                      fontWeight: FontWeight.bold,
                      color: isSelected ? colors.onPrimary : colors.textPrimary,
                    ),
                    onSelected: (val) {
                      if (val) setState(() => _selectedTimetableDay = day);
                    },
                  ),
                ),
              );
            }).toList(),
          ),

        ),



        // Info Banner

        Container(

          margin: const EdgeInsets.fromLTRB(12, 8, 12, 4),

          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),

          decoration: BoxDecoration(

            color: colors.surfaceElevated,

            borderRadius: BorderRadius.circular(10),

            border: Border.all(color: colors.border),

          ),

          child: Row(

            mainAxisAlignment: MainAxisAlignment.spaceBetween,

            children: [

              Expanded(
                child: Row(

                  children: [

                    Icon(Icons.calendar_today_rounded, size: 16, color: colors.primary),

                    const SizedBox(width: 8),

                    Flexible(
                      child: Text(

                        '$_selectedTimetableDay • All Classes Combined',

                        style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.textPrimary),

                        overflow: TextOverflow.ellipsis,

                      ),
                    ),

                  ],

                ),
              ),

              const SizedBox(width: 8),

              Container(

                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),

                decoration: BoxDecoration(

                  color: colors.primary,

                  borderRadius: BorderRadius.circular(6),

                ),

                child: Text(

                  '${classes.length} Classes',

                  style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: colors.onPrimary),

                ),

              ),

            ],

          ),

        ),



        // Timetable Content

        Expanded(

          child: _selectedTimetableDay == 'SUNDAY'

              ? Center(

                  child: Padding(

                    padding: const EdgeInsets.all(24.0),

                    child: Column(

                      mainAxisSize: MainAxisSize.min,

                      children: [

                        Icon(Icons.wb_sunny_rounded, size: 54, color: Colors.orange.withValues(alpha: 0.6)),

                        const SizedBox(height: 12),

                        Text(

                          'Sunday — Weekend',

                          style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),

                        ),

                        const SizedBox(height: 6),

                        Text(

                          'No academic periods scheduled for Sunday.\nSelect Monday through Saturday to view department schedules.',

                          textAlign: TextAlign.center,

                          style: TextStyle(fontSize: 13, color: colors.textSecondary),

                        ),

                        const SizedBox(height: 14),

                        ElevatedButton.icon(

                          onPressed: () => setState(() => _selectedTimetableDay = 'MONDAY'),

                          icon: const Icon(Icons.arrow_forward_rounded, size: 16),

                          label: const Text('View Monday Timetable'),

                          style: ElevatedButton.styleFrom(

                            backgroundColor: colors.primary,

                            foregroundColor: colors.onPrimary,

                          ),

                        ),

                      ],

                    ),

                  ),

                )

              : FutureBuilder<List<Map<String, dynamic>>>(

                  future: hodService.fetchTimetable(dayOfWeek: _selectedTimetableDay),

                  builder: (context, snapshot) {

                    if (snapshot.connectionState == ConnectionState.waiting) {

                      return const Center(child: CircularProgressIndicator());

                    }

                    if (snapshot.hasError) {

                      return Center(

                        child: Text('Error loading timetable: ${snapshot.error}', style: TextStyle(color: colors.error)),

                      );

                    }

                    final entries = snapshot.data ?? [];

                    if (entries.isEmpty) {

                      return Center(

                        child: Padding(

                          padding: const EdgeInsets.all(24.0),

                          child: Column(

                            mainAxisSize: MainAxisSize.min,

                            children: [

                              Icon(Icons.event_busy_rounded, size: 48, color: colors.textSecondary),

                              const SizedBox(height: 12),

                              Text(

                                'No department classes scheduled on $_selectedTimetableDay.',

                                textAlign: TextAlign.center,

                                style: TextStyle(color: colors.textSecondary, fontSize: 14),

                              ),

                            ],

                          ),

                        ),

                      );

                    }



                    // Group entries by period (number or time)

                    final Map<String, List<Map<String, dynamic>>> periodGroups = {};

                    for (final e in entries) {

                      final pKey = '${e['period_number'] ?? 0}_${e['start_time']}';

                      periodGroups.putIfAbsent(pKey, () => []).add(e);

                    }



                    final sortedKeys = periodGroups.keys.toList()

                      ..sort((a, b) {

                        final aP = int.tryParse(a.split('_').first) ?? 0;

                        final bP = int.tryParse(b.split('_').first) ?? 0;

                        return aP.compareTo(bP);

                      });



                    return ListView.builder(

                      padding: const EdgeInsets.fromLTRB(12, 8, 12, 100),

                      itemCount: sortedKeys.length,

                      itemBuilder: (context, pIdx) {

                        final key = sortedKeys[pIdx];

                        final classEntries = periodGroups[key]!;

                        final firstEntry = classEntries.first;

                        final pNum = firstEntry['period_number'] ?? (pIdx + 1);

                        final pName = firstEntry['period_name'] ?? 'Period $pNum';

                        final sTime = firstEntry['start_time'] ?? '';

                        final eTime = firstEntry['end_time'] ?? '';



                        final hasAnyConflict = classEntries.any((ce) => ce['has_conflict'] == true);



                        return Container(

                          margin: const EdgeInsets.only(bottom: 12),

                          decoration: BoxDecoration(

                            color: isDark ? colors.surfaceElevated : Colors.white,

                            borderRadius: BorderRadius.circular(14),

                            border: Border.all(

                              color: hasAnyConflict

                                  ? Colors.red.shade400

                                  : (isDark ? colors.border : const Color(0xFFE5DDD2)),

                              width: hasAnyConflict ? 1.5 : 1.0,

                            ),

                            boxShadow: [

                              BoxShadow(

                                color: Colors.black.withValues(alpha: 0.04),

                                blurRadius: 6,

                                offset: const Offset(0, 2),

                              ),

                            ],

                          ),

                          child: Column(

                            crossAxisAlignment: CrossAxisAlignment.start,

                            children: [

                              // Period Header Bar

                              Container(

                                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),

                                decoration: BoxDecoration(

                                  color: isDark ? colors.surfaceMuted : const Color(0xFFF1EAE1),

                                  borderRadius: const BorderRadius.vertical(top: Radius.circular(13)),

                                ),

                                child: Row(

                                  mainAxisAlignment: MainAxisAlignment.spaceBetween,

                                  children: [

                                    Expanded(

                                      child: Row(

                                        children: [

                                          Container(

                                            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),

                                            decoration: BoxDecoration(

                                              color: colors.primary,

                                              borderRadius: BorderRadius.circular(6),

                                            ),

                                            child: Text(

                                              'Period $pNum',

                                              style: TextStyle(

                                                fontSize: 11,

                                                fontWeight: FontWeight.bold,

                                                color: colors.onPrimary,

                                              ),

                                            ),

                                          ),

                                          const SizedBox(width: 8),

                                          Flexible(

                                            child: Text(

                                              '$pName ($sTime - $eTime)',

                                              overflow: TextOverflow.ellipsis,

                                              style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.textPrimary),

                                            ),

                                          ),

                                        ],

                                      ),

                                    ),

                                    const SizedBox(width: 8),

                                    Container(

                                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),

                                      decoration: BoxDecoration(

                                        color: colors.surfaceElevated,

                                        borderRadius: BorderRadius.circular(6),

                                      ),

                                      child: Text(

                                        '${classEntries.length} Classes',

                                        style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: colors.textSecondary),

                                      ),

                                    ),

                                  ],

                                ),

                              ),



                              // Simultaneous Classes in this Period

                              Padding(

                                padding: const EdgeInsets.all(10),

                                child: Column(

                                  children: classEntries.map((ce) {

                                    final isSub = ce['is_substituted'] == true;

                                    final hasConflict = ce['has_conflict'] == true;

                                    final subInfo = ce['substitution'] as Map<String, dynamic>?;



                                    return Container(

                                      margin: const EdgeInsets.only(bottom: 8),

                                      decoration: BoxDecoration(

                                        color: colors.surfaceElevated,

                                        borderRadius: BorderRadius.circular(10),

                                        border: Border.all(

                                          color: hasConflict

                                              ? Colors.red.shade400

                                              : (isSub ? Colors.orange.shade400 : (isDark ? colors.border : const Color(0xFFE8E0D5))),

                                          width: hasConflict || isSub ? 1.5 : 1.0,

                                        ),

                                      ),

                                      child: InkWell(

                                        borderRadius: BorderRadius.circular(10),

                                        onTap: () {

                                          _showTimetableEntryDetailModal(

                                            context,

                                            periodName: pName,

                                            periodTime: '$sTime - $eTime',

                                            className: ce['class_name'] ?? '—',

                                            subjectName: ce['subject_name'] ?? '—',

                                            subjectCode: ce['subject_code'] ?? '—',

                                            regularFaculty: ce['regular_faculty'] ?? '—',

                                            effectiveFaculty: ce['effective_faculty'] ?? '—',

                                            room: ce['room'] ?? '—',

                                            academicYear: ce['academic_year'] ?? '—',

                                            dayOfWeek: _selectedTimetableDay,

                                            isSubstituted: isSub,

                                            substitution: subInfo,

                                            hasConflict: hasConflict,

                                            conflictDetail: ce['conflict_detail'] as String?,

                                          );

                                        },

                                        child: Padding(

                                          padding: const EdgeInsets.all(12),

                                          child: Column(

                                            crossAxisAlignment: CrossAxisAlignment.start,

                                            children: [

                                              Row(

                                                mainAxisAlignment: MainAxisAlignment.spaceBetween,

                                                children: [

                                                  Flexible(
                                                    child: Container(

                                                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),

                                                      decoration: BoxDecoration(

                                                        color: isDark ? colors.selectedBg : const Color(0xFF4A3428),

                                                        borderRadius: BorderRadius.circular(6),

                                                        border: isDark ? Border.all(color: colors.accent.withValues(alpha: 0.35)) : null,

                                                      ),

                                                      child: Text(

                                                        ce['class_name'] ?? '—',

                                                        overflow: TextOverflow.ellipsis,

                                                        style: TextStyle(

                                                          fontSize: 11,

                                                          color: isDark ? colors.textPrimary : colors.onHero,

                                                          fontWeight: FontWeight.bold,

                                                        ),

                                                      ),

                                                    ),
                                                  ),

                                                  if (ce['room'] != null && ce['room'].toString().isNotEmpty && ce['room'] != '—') ...[

                                                    const SizedBox(width: 6),

                                                    Container(

                                                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),

                                                      decoration: BoxDecoration(

                                                        color: colors.surfaceMuted,

                                                        borderRadius: BorderRadius.circular(4),

                                                        border: Border.all(color: colors.border),

                                                      ),

                                                      child: Text(

                                                        'Room ${ce['room']}',

                                                        style: TextStyle(fontSize: 10, fontWeight: FontWeight.w600, color: colors.textSecondary),

                                                      ),

                                                    ),

                                                  ],

                                                ],

                                              ),

                                              const SizedBox(height: 6),

                                              Text(

                                                ce['subject_code'] != null && ce['subject_code'].toString().isNotEmpty && ce['subject_code'] != '—'

                                                    ? '${ce['subject_code']} • ${ce['subject_name']}'

                                                    : '${ce['subject_name']}',

                                                style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: colors.textPrimary),

                                              ),

                                              const SizedBox(height: 6),

                                              Row(

                                                children: [

                                                  Icon(

                                                    isSub ? Icons.swap_horiz_rounded : Icons.person_rounded,

                                                    size: 14,

                                                    color: isSub ? colors.warning : colors.textSecondary,

                                                  ),

                                                  const SizedBox(width: 4),

                                                  Expanded(

                                                    child: Text(

                                                      isSub ? 'Substitute: ${ce['effective_faculty']}' : 'Faculty: ${ce['effective_faculty']}',

                                                      style: TextStyle(

                                                        fontSize: 12,

                                                        fontWeight: isSub ? FontWeight.bold : FontWeight.normal,

                                                        color: isSub ? colors.warning : colors.textSecondary,

                                                      ),

                                                      overflow: TextOverflow.ellipsis,

                                                    ),

                                                  ),

                                                  Icon(Icons.chevron_right_rounded, size: 16, color: colors.textSecondary),

                                                ],

                                              ),

                                              if (hasConflict) ...[

                                                const SizedBox(height: 6),

                                                Container(

                                                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),

                                                  decoration: BoxDecoration(

                                                    color: colors.errorBg,

                                                    borderRadius: BorderRadius.circular(6),

                                                    border: Border.all(color: colors.error.withValues(alpha: 0.45), width: 0.8),

                                                  ),

                                                  child: Row(

                                                    children: [

                                                      Icon(Icons.warning_amber_rounded, size: 14, color: colors.error),

                                                      const SizedBox(width: 6),

                                                      Expanded(

                                                        child: Text(

                                                          ce['conflict_detail'] ?? 'Simultaneous assignment conflict.',

                                                          style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: colors.error),

                                                        ),

                                                      ),

                                                    ],

                                                  ),

                                                ),

                                              ],

                                            ],

                                          ),

                                        ),

                                      ),

                                    );

                                  }).toList(),

                                ),

                              ),

                            ],

                          ),

                        );

                      },

                    );

                  },

                ),

        ),

      ],

    );

  }



  // ───────────────────────────────────────────────────────────────────────────

  // VIEW B: Individual Class Timetable (Filterable by Class in HOD Department)

  // ───────────────────────────────────────────────────────────────────────────

  Widget _buildIndividualClassTimetableView(

    AppColors colors,

    bool isDark,

    HodService hodService,

    List<HodClassItem> classes,

    int? currentClassId,

    HodClassItem selectedClassObj,

  ) {

    final todayWeekday = _getTodayWeekday();



    return Column(

      children: [

        // 1. Class Picker Bar (Only department classes)

        Container(

          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),

          decoration: BoxDecoration(

            color: colors.surfaceElevated,

            border: Border(bottom: BorderSide(color: colors.border)),

          ),

          child: Column(

            crossAxisAlignment: CrossAxisAlignment.start,

            children: [

              Row(

                mainAxisAlignment: MainAxisAlignment.spaceBetween,

                children: [

                  Row(

                    children: [

                      Icon(Icons.class_rounded, size: 16, color: colors.primary),

                      const SizedBox(width: 6),

                      Text(

                        'SELECT CLASS:',

                        style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, letterSpacing: 0.8, color: colors.primary),

                      ),

                    ],

                  ),

                  TextButton.icon(

                    style: TextButton.styleFrom(visualDensity: VisualDensity.compact, padding: const EdgeInsets.symmetric(horizontal: 6)),

                    onPressed: () {

                      setState(() {

                        _isDepartmentTimetable = true;

                      });

                    },

                    icon: const Icon(Icons.arrow_back_rounded, size: 12),

                    label: const Text('Department View', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold)),

                  ),

                ],

              ),

              const SizedBox(height: 6),

              SingleChildScrollView(

                scrollDirection: Axis.horizontal,

                child: Row(

                  children: classes.map((c) {

                    final isClassSelected = c.id == currentClassId;

                    return Padding(

                      padding: const EdgeInsets.only(right: 8),

                      child: ChoiceChip(

                        avatar: Icon(

                          Icons.school_rounded,

                          size: 16,

                          color: isClassSelected ? colors.onPrimary : colors.textSecondary,

                        ),

                        label: Text(c.name),

                        selected: isClassSelected,

                        selectedColor: colors.primary,

                        labelStyle: TextStyle(

                          fontSize: 12,

                          fontWeight: FontWeight.bold,

                          color: isClassSelected ? colors.onPrimary : colors.textPrimary,

                        ),

                        onSelected: (val) {

                          if (val) {

                            setState(() => _selectedTimetableClassId = c.id);

                          }

                        },

                      ),

                    );

                  }).toList(),

                ),

              ),

            ],

          ),

        ),



        // 2. Active Class Banner

        Container(

          margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),

          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),

          decoration: BoxDecoration(

            color: isDark ? colors.surfaceMuted : Colors.white,

            borderRadius: BorderRadius.circular(10),

            border: Border.all(color: colors.border),

          ),

          child: Row(

            mainAxisAlignment: MainAxisAlignment.spaceBetween,

            children: [

              Expanded(

                child: Row(

                  children: [

                    Icon(Icons.menu_book_rounded, size: 18, color: colors.primary),

                    const SizedBox(width: 8),

                    Expanded(

                      child: Text(

                        selectedClassObj.name.isNotEmpty ? selectedClassObj.name : 'Authorized Class Schedule',

                        style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.textPrimary),

                        overflow: TextOverflow.ellipsis,

                      ),

                    ),

                  ],

                ),

              ),

              Container(

                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),

                decoration: BoxDecoration(

                  color: colors.primary,

                  borderRadius: BorderRadius.circular(6),

                ),

                child: Text(

                  _selectedTimetableDay,

                  style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: colors.onPrimary),

                ),

              ),

            ],

          ),

        ),



        // 3. Weekday selector

        Container(

          height: 46,

          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),

          child: ListView.builder(

            scrollDirection: Axis.horizontal,

            itemCount: _weekdays.length,

            itemBuilder: (context, i) {

              final day = _weekdays[i];

              final isSelected = day == _selectedTimetableDay;

              final isToday = day == todayWeekday;

              return Padding(

                padding: const EdgeInsets.only(right: 6),

                child: ChoiceChip(

                  avatar: isToday ? const Icon(Icons.circle, size: 7, color: Colors.green) : null,

                  label: Text(day.substring(0, 3)),

                  selected: isSelected,

                  selectedColor: colors.primary,

                  labelStyle: TextStyle(

                    color: isSelected ? colors.onPrimary : colors.textPrimary,

                    fontWeight: FontWeight.bold,

                  ),

                  onSelected: (val) {

                    if (val) setState(() => _selectedTimetableDay = day);

                  },

                ),

              );

            },

          ),

        ),



        // 4. Timetable entries for that weekday & class

        Expanded(

          child: _selectedTimetableDay == 'SUNDAY'

              ? Center(

                  child: Padding(

                    padding: const EdgeInsets.all(24.0),

                    child: Column(

                      mainAxisSize: MainAxisSize.min,

                      children: [

                        Icon(Icons.wb_sunny_rounded, size: 48, color: Colors.orange.withValues(alpha: 0.6)),

                        const SizedBox(height: 12),

                        Text('Sunday — No Classes Scheduled', style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: colors.textPrimary)),

                        const SizedBox(height: 6),

                        Text('Classes resume on Monday.', style: TextStyle(fontSize: 13, color: colors.textSecondary)),

                      ],

                    ),

                  ),

                )

              : FutureBuilder<List<Map<String, dynamic>>>(

                  future: hodService.fetchTimetable(

                    dayOfWeek: _selectedTimetableDay,

                    classId: currentClassId,

                  ),

                  builder: (context, snapshot) {

                    if (snapshot.connectionState == ConnectionState.waiting) {

                      return const Center(child: CircularProgressIndicator());

                    }

                    if (snapshot.hasError) {

                      return Center(

                        child: Text('Error loading timetable: ${snapshot.error}', style: TextStyle(color: colors.error)),

                      );

                    }

                    final entries = snapshot.data ?? [];

                    if (entries.isEmpty) {

                      return Center(

                        child: Padding(

                          padding: const EdgeInsets.all(24.0),

                          child: Column(

                            mainAxisSize: MainAxisSize.min,

                            children: [

                              Icon(Icons.event_busy_rounded, size: 48, color: colors.textSecondary),

                              const SizedBox(height: 12),

                              Text(

                                'No timetable sessions scheduled for ${selectedClassObj.name} on $_selectedTimetableDay.',

                                textAlign: TextAlign.center,

                                style: TextStyle(color: colors.textSecondary, fontSize: 14),

                              ),

                            ],

                          ),

                        ),

                      );

                    }



                    return ListView.separated(

                      padding: const EdgeInsets.fromLTRB(12, 8, 12, 100),

                      itemCount: entries.length,

                      separatorBuilder: (_, __) => const SizedBox(height: 8),

                      itemBuilder: (context, i) {

                        final e = entries[i];

                        final isSub = e['is_substituted'] == true;

                        final hasConflict = e['has_conflict'] == true;

                        final pNumber = e['period_number'] ?? (i + 1);

                        final pName = e['period_name'] ?? 'Period $pNumber';

                        final sTime = e['start_time'] ?? '';

                        final eTime = e['end_time'] ?? '';

                        final subInfo = e['substitution'] as Map<String, dynamic>?;



                        return Container(

                          decoration: BoxDecoration(

                            color: colors.surfaceElevated,

                            borderRadius: BorderRadius.circular(12),

                            border: Border.all(

                              color: hasConflict

                                  ? Colors.red.shade400

                                  : (isSub ? Colors.orange.shade600 : (isDark ? colors.border : const Color(0xFFDCCFBF))),

                              width: hasConflict || isSub ? 1.5 : 1.0,

                            ),

                          ),

                          child: InkWell(

                            borderRadius: BorderRadius.circular(12),

                            onTap: () {

                              _showTimetableEntryDetailModal(

                                context,

                                periodName: pName,

                                periodTime: '$sTime - $eTime',

                                className: e['class_name'] ?? selectedClassObj.name,

                                subjectName: e['subject_name'] ?? '—',

                                subjectCode: e['subject_code'] ?? '—',

                                regularFaculty: e['regular_faculty'] ?? '—',

                                effectiveFaculty: e['effective_faculty'] ?? '—',

                                room: e['room'] ?? '—',

                                academicYear: e['academic_year'] ?? '—',

                                dayOfWeek: _selectedTimetableDay,

                                isSubstituted: isSub,

                                substitution: subInfo,

                                hasConflict: hasConflict,

                                conflictDetail: e['conflict_detail'] as String?,

                              );

                            },

                            child: Padding(

                              padding: const EdgeInsets.all(12),

                              child: Column(

                                crossAxisAlignment: CrossAxisAlignment.start,

                                children: [

                                  Row(

                                    mainAxisAlignment: MainAxisAlignment.spaceBetween,

                                    children: [

                                      Flexible(
                                        child: Row(

                                          mainAxisSize: MainAxisSize.min,

                                          children: [

                                            Container(

                                              padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),

                                              decoration: BoxDecoration(

                                                color: colors.primary,

                                                borderRadius: BorderRadius.circular(6),

                                              ),

                                              child: Text(

                                                'P$pNumber',

                                                style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: colors.onPrimary),

                                              ),

                                            ),

                                            const SizedBox(width: 8),

                                            Flexible(
                                              child: Text(

                                                '$pName ($sTime - $eTime)',

                                                overflow: TextOverflow.ellipsis,

                                                style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: colors.textPrimary),

                                              ),
                                            ),

                                          ],

                                        ),
                                      ),

                                      if (e['room'] != null && e['room'].toString().isNotEmpty && e['room'] != '—') ...[

                                        const SizedBox(width: 6),

                                        Container(

                                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),

                                          decoration: BoxDecoration(

                                            color: isDark ? colors.surfaceMuted : const Color(0xFF4A3428),

                                            borderRadius: BorderRadius.circular(6),

                                            border: isDark ? Border.all(color: colors.border) : null,

                                          ),

                                          child: Text(

                                            'Room ${e['room']}',

                                            style: TextStyle(fontSize: 10, color: isDark ? colors.textSecondary : colors.onHero, fontWeight: FontWeight.bold),

                                          ),

                                        ),

                                      ],

                                    ],

                                  ),

                                  const SizedBox(height: 6),

                                  Text(

                                    e['subject_code'] != null && e['subject_code'].toString().isNotEmpty && e['subject_code'] != '—'

                                        ? '${e['subject_code']} • ${e['subject_name']}'

                                        : '${e['subject_name']}',

                                    style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600, color: colors.textPrimary),

                                  ),

                                  const SizedBox(height: 6),

                                  Row(

                                    children: [

                                      Icon(

                                        isSub ? Icons.swap_horiz_rounded : Icons.person_rounded,

                                        size: 15,

                                        color: isSub ? colors.warning : colors.textSecondary,

                                      ),

                                      const SizedBox(width: 4),

                                      Expanded(

                                        child: Text(

                                          isSub ? 'Substitute: ${e['effective_faculty']}' : 'Faculty: ${e['effective_faculty']}',

                                          style: TextStyle(

                                            fontSize: 12,

                                            fontWeight: isSub ? FontWeight.bold : FontWeight.normal,

                                            color: isSub ? colors.warning : colors.textSecondary,

                                          ),

                                          overflow: TextOverflow.ellipsis,

                                        ),

                                      ),

                                      Icon(Icons.chevron_right_rounded, size: 16, color: colors.textSecondary),

                                    ],

                                  ),

                                  if (hasConflict) ...[

                                    const SizedBox(height: 6),

                                    Container(

                                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),

                                      decoration: BoxDecoration(

                                        color: colors.errorBg,

                                        borderRadius: BorderRadius.circular(6),

                                        border: Border.all(color: colors.error.withValues(alpha: 0.45), width: 0.8),

                                      ),

                                      child: Row(

                                        children: [

                                          Icon(Icons.warning_amber_rounded, size: 14, color: colors.error),

                                          const SizedBox(width: 6),

                                          Expanded(

                                            child: Text(

                                              e['conflict_detail'] ?? 'Simultaneous assignment conflict.',

                                              style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: colors.error),

                                            ),

                                          ),

                                        ],

                                      ),

                                    ),

                                  ],

                                ],

                              ),

                            ),

                          ),

                        );

                      },

                    );

                  },

                ),

        ),

      ],

    );

  }



    List<TimetableItemModel> _toMatrixItems(List<Map<String, dynamic>> raw) {
      return raw.map((item) {
        final copy = Map<String, dynamic>.from(item);
        if ((copy['faculty_name'] == null || copy['faculty_name'].toString().trim().isEmpty) &&
            copy['class_name'] != null) {
          copy['faculty_name'] = copy['class_name'];
        }
        return TimetableItemModel.fromJson(copy);
      }).toList();
    }

    Widget _buildMyTeachingTimetableView(AppColors colors, bool isDark, HodService hodService) {

    final teaching = hodService.dashboardData?.myTeaching;

    final weekly = teaching?.weeklyTimetable ?? [];

    final selectedDaySlots = weekly.where((s) {

      final dayStr = (s['day_of_week'] as String? ?? '').toUpperCase();

      return dayStr == _selectedTimetableDay.toUpperCase();

    }).toList();



    return Column(

      children: [

        // Staff-Portal style Entire Week Matrix vs By Day Agenda Toggle Bar
        Container(
          width: double.infinity,
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          decoration: BoxDecoration(
            color: colors.surfaceElevated,
            border: Border(bottom: BorderSide(color: colors.border)),
          ),
          child: Wrap(
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 8,
            runSpacing: 6,
            children: [
              Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  ChoiceChip(
                    key: const ValueKey('my_teaching_mode_matrix'),
                    avatar: const Icon(Icons.grid_view_rounded, size: 15),
                    label: const Text('Entire Week', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                    selected: _myTeachingWeeklyMatrix,
                    selectedColor: colors.primary,
                    labelStyle: TextStyle(color: _myTeachingWeeklyMatrix ? colors.onPrimary : colors.textPrimary),
                    onSelected: (_) => setState(() => _myTeachingWeeklyMatrix = true),
                  ),
                  const SizedBox(width: 8),
                  ChoiceChip(
                    key: const ValueKey('my_teaching_mode_day'),
                    avatar: const Icon(Icons.view_day_outlined, size: 15),
                    label: const Text('By Day', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                    selected: !_myTeachingWeeklyMatrix,
                    selectedColor: colors.primary,
                    labelStyle: TextStyle(color: !_myTeachingWeeklyMatrix ? colors.onPrimary : colors.textPrimary),
                    onSelected: (_) => setState(() => _myTeachingWeeklyMatrix = false),
                  ),
                ],
              ),
              Text(
                '${weekly.length} Weekly Period${weekly.length == 1 ? '' : 's'}',
                style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: colors.textSecondary),
              ),
            ],
          ),
        ),

        if (_myTeachingWeeklyMatrix)
          Expanded(
            child: weekly.isEmpty
                ? Center(
                    child: Padding(
                      padding: const EdgeInsets.all(24.0),
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(Icons.event_available_rounded, size: 48, color: colors.textSecondary.withValues(alpha: 0.6)),
                          const SizedBox(height: 12),
                          Text(
                            'No weekly teaching classes assigned yet.',
                            textAlign: TextAlign.center,
                            style: TextStyle(fontSize: 14, color: colors.textSecondary),
                          ),
                        ],
                      ),
                    ),
                  )
                : WeeklyMatrixTimetableView(
                    items: _toMatrixItems(weekly),
                    title: 'My Teaching Schedule',
                    subtitle: 'Entire Week Matrix',
                    showHeader: false,
                  ),
          )
        else ...[

        // Day Selector Bar

        Container(

          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),

          decoration: BoxDecoration(

            color: isDark ? colors.surfaceMuted : Colors.white,

            border: Border(bottom: BorderSide(color: colors.border)),

          ),

          child: SingleChildScrollView(

            scrollDirection: Axis.horizontal,

            child: Row(

              children: _weekdays.map((day) {

                final isSelected = day == _selectedTimetableDay;

                final isToday = day == _getTodayWeekday();

                final countForDay = weekly.where((s) => (s['day_of_week'] as String? ?? '').toUpperCase() == day).length;

                return Padding(

                  padding: const EdgeInsets.only(right: 8),

                  child: ChoiceChip(

                    avatar: isToday

                        ? const Icon(Icons.circle, size: 8, color: Colors.green)

                        : null,

                    label: Text('$day ($countForDay)'),

                    selected: isSelected,

                    selectedColor: colors.primary,

                    labelStyle: TextStyle(

                      fontSize: 12,

                      fontWeight: FontWeight.bold,

                      color: isSelected ? colors.onPrimary : colors.textPrimary,

                    ),

                    onSelected: (val) {

                      if (val) setState(() => _selectedTimetableDay = day);

                    },

                  ),

                );

              }).toList(),

            ),

          ),

        ),



        // Classes for selected day

        Expanded(

          child: selectedDaySlots.isEmpty

              ? Center(

                  child: Padding(

                    padding: const EdgeInsets.all(24.0),

                    child: Column(

                      mainAxisSize: MainAxisSize.min,

                      children: [

                        Icon(Icons.event_available_rounded, size: 48, color: colors.textSecondary.withValues(alpha: 0.6)),

                        const SizedBox(height: 12),

                        Text(

                          'No teaching classes scheduled for ${_selectedTimetableDay.toUpperCase()}.',

                          textAlign: TextAlign.center,

                          style: TextStyle(fontSize: 14, color: colors.textSecondary),

                        ),

                      ],

                    ),

                  ),

                )

              : ListView.builder(

                  padding: const EdgeInsets.fromLTRB(12, 12, 12, 125),

                  itemCount: selectedDaySlots.length,

                  itemBuilder: (context, index) {

                    final item = selectedDaySlots[index];

                    final pName = item['period_name'] as String? ?? 'Period ${item['period_number']}';

                    final sTime = item['start_time'] as String? ?? '';

                    final eTime = item['end_time'] as String? ?? '';

                    final subName = item['subject_name'] as String? ?? '';

                    final subCode = item['subject_code'] as String? ?? '';

                    final clsName = item['class_name'] as String? ?? '';

                    final isToday = _selectedTimetableDay.toUpperCase() == _getTodayWeekday();

                    final teId = item['id'] as int? ?? 0;



                    return Container(

                      margin: const EdgeInsets.only(bottom: 10),

                      padding: const EdgeInsets.all(14),

                      decoration: BoxDecoration(

                        color: isDark ? colors.surfaceElevated : Colors.white,

                        borderRadius: BorderRadius.circular(12),

                        border: Border.all(color: colors.border),

                        boxShadow: [

                          BoxShadow(

                            color: Colors.black.withValues(alpha: 0.03),

                            blurRadius: 6,

                            offset: const Offset(0, 2),

                          ),

                        ],

                      ),

                      child: Row(

                        children: [

                          Container(

                            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),

                            decoration: BoxDecoration(

                              color: isDark ? colors.surfaceElevated : colors.surfaceMuted,

                              borderRadius: BorderRadius.circular(10),

                            ),

                            child: Column(

                              children: [

                                Text(

                                  pName,

                                  style: TextStyle(

                                    fontSize: 12,

                                    fontWeight: FontWeight.bold,

                                    color: colors.textPrimary,

                                  ),

                                ),

                                Text(

                                  '${TimezoneUtils.format24hTo12h(sTime)} - ${TimezoneUtils.format24hTo12h(eTime)}',

                                  style: TextStyle(fontSize: 10, color: colors.textSecondary),

                                ),

                              ],

                            ),

                          ),

                          const SizedBox(width: 12),

                          Expanded(

                            child: Column(

                              crossAxisAlignment: CrossAxisAlignment.start,

                              children: [

                                Wrap(
                                  crossAxisAlignment: WrapCrossAlignment.center,
                                  spacing: 6,
                                  runSpacing: 4,
                                  children: [
                                    Text(
                                      subName,
                                      style: TextStyle(fontSize: 14, fontWeight: FontWeight.bold, color: colors.textPrimary),
                                    ),
                                    Container(
                                      padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1),
                                      decoration: BoxDecoration(
                                        color: isDark ? colors.surfaceElevated : colors.surfaceMuted,
                                        borderRadius: BorderRadius.circular(4),
                                      ),
                                      child: Text(
                                        subCode,
                                        style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: colors.textPrimary),
                                      ),
                                    ),
                                  ],
                                ),

                                const SizedBox(height: 3),

                                Text(

                                  clsName,

                                  style: TextStyle(fontSize: 12, color: colors.textSecondary),

                                ),

                                if (item['is_substituted_out'] == true) ...[

                                  const SizedBox(height: 4),

                                  Text(

                                    'Substituted: ${item['substitute_faculty_name'] ?? "Assigned"}',

                                    style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Colors.orange),

                                  ),

                                ],

                              ],

                            ),

                          ),

                          if (isToday && item['is_substituted_out'] != true) ...[

                            ElevatedButton.icon(

                              onPressed: () async {

                                final todayDateStr = hodService.dashboardData?.todayAttendance.date ?? '';

                                await Navigator.of(context).push(

                                  MaterialPageRoute(

                                    builder: (_) => FacultyAttendanceEntryScreen(

                                      timetableEntryId: teId,

                                      date: todayDateStr,

                                      dayOfWeek: _selectedTimetableDay,

                                      periodName: pName,

                                      periodTime: '${TimezoneUtils.format24hTo12h(sTime)} - ${TimezoneUtils.format24hTo12h(eTime)}',

                                      subjectCode: subCode,

                                      subjectName: subName,

                                      className: clsName,

                                    ),

                                  ),

                                );

                                if (mounted) {

                                  _refreshData();

                                }

                              },

                              icon: const Icon(Icons.fact_check_rounded, size: 13),

                              label: const Text('Mark', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold)),

                              style: ElevatedButton.styleFrom(

                                backgroundColor: colors.primary,

                                foregroundColor: colors.onPrimary,

                                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),

                              ),

                            ),

                          ],

                        ],

                      ),

                    );

                  },

                ),

        ),

        ],

      ],

    );

  }



  // ───────────────────────────────────────────────────────────────────────────

  Widget _buildSubstitutionsTab(AppColors colors, bool isDark, HodService hodService) {

    final subs = hodService.substitutions;



    return Column(

      children: [

        // Action Bar

        Padding(

          padding: const EdgeInsets.all(AppSpacing.sm),

          child: SizedBox(

            width: double.infinity,

            child: Wrap(

              alignment: WrapAlignment.spaceBetween,

              crossAxisAlignment: WrapCrossAlignment.center,

              spacing: 8,

              runSpacing: 6,

              children: [

                Text('Substitutions', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: colors.textPrimary)),

                ElevatedButton.icon(

                  onPressed: () => _openSubstitutionWizard(context),

                  icon: const Icon(Icons.add_rounded, size: 18),

                  label: const Text('New Substitution'),

                  style: ElevatedButton.styleFrom(

                    backgroundColor: colors.primary,

                    foregroundColor: colors.onPrimary,

                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),

                  ),

                ),

              ],

            ),

          ),

        ),



        // Scope Filter Chips

        Padding(

          padding: const EdgeInsets.symmetric(horizontal: AppSpacing.sm),

          child: SingleChildScrollView(

            scrollDirection: Axis.horizontal,

            child: Row(

              children: [

                _buildScopeChip('all', 'All', colors),

                const SizedBox(width: 6),

                _buildScopeChip('today', 'Today', colors),

                const SizedBox(width: 6),

                _buildScopeChip('upcoming', 'Upcoming', colors),

                const SizedBox(width: 6),

                _buildScopeChip('past', 'Past', colors),

                const SizedBox(width: 6),

                _buildScopeChip('cancelled', 'Cancelled', colors),

              ],

            ),

          ),

        ),

        const SizedBox(height: 8),



        // Substitutions list

        Expanded(

          child: hodService.isSubstitutionsLoading && subs.isEmpty

              ? const Center(child: CircularProgressIndicator())

              : subs.isEmpty

              ? Center(

                  child: Text('No substitutions recorded for this scope.', style: TextStyle(color: colors.textSecondary)),

                )

              : ListView.separated(

                  padding: const EdgeInsets.fromLTRB(AppSpacing.sm, AppSpacing.sm, AppSpacing.sm, 125),

                  itemCount: subs.length,

                  separatorBuilder: (_, __) => const SizedBox(height: 8),

                  itemBuilder: (context, i) {

                    final s = subs[i];

                    final isConfirmed = s.status == 'CONFIRMED';

                    return Container(

                      padding: const EdgeInsets.all(12),

                      decoration: BoxDecoration(

                        color: colors.surfaceElevated,

                        borderRadius: BorderRadius.circular(14),

                        border: Border.all(color: colors.border),

                      ),

                      child: Column(

                        crossAxisAlignment: CrossAxisAlignment.start,

                        children: [

                          Row(

                            mainAxisAlignment: MainAxisAlignment.spaceBetween,

                            children: [

                              Expanded(

                                child: Text(

                                  '${s.date} • ${s.periodName}',

                                  overflow: TextOverflow.ellipsis,

                                  style: TextStyle(fontWeight: FontWeight.bold, color: colors.textPrimary),

                                ),

                              ),

                              const SizedBox(width: 8),

                              Container(

                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),

                                decoration: BoxDecoration(

                                  color: isConfirmed ? colors.presentBg : colors.absentBg,

                                  borderRadius: BorderRadius.circular(6),

                                  border: Border.all(
                                    color: (isConfirmed ? colors.present : colors.absent).withValues(alpha: 0.35),
                                  ),

                                ),

                                child: Text(

                                  s.status,

                                  style: TextStyle(

                                    fontSize: 11,

                                    fontWeight: FontWeight.bold,

                                    color: isConfirmed ? colors.present : colors.absent,

                                  ),

                                ),

                              ),

                            ],

                          ),

                          const SizedBox(height: 6),

                          Text('${s.className} — ${s.subjectName}', style: TextStyle(fontSize: 13, color: colors.textPrimary)),

                          const SizedBox(height: 4),

                          Text('Absent: ${s.absentFacultyName}', style: TextStyle(fontSize: 12, color: colors.textSecondary)),

                          Text('Substitute: ${s.substituteFacultyName}', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: isDark ? colors.textPrimary : colors.primary)),

                          if (s.reason != null && s.reason!.isNotEmpty)

                            Padding(

                              padding: const EdgeInsets.only(top: 4),

                              child: Text('Reason: ${s.reason}', style: TextStyle(fontSize: 11, fontStyle: FontStyle.italic, color: colors.textSecondary)),

                            ),

                          if (isConfirmed) ...[

                            const SizedBox(height: 8),

                            Align(

                              alignment: Alignment.centerRight,

                              child: TextButton.icon(

                                onPressed: () => _confirmCancelSubstitution(context, s.id),

                                icon: const Icon(Icons.cancel_outlined, size: 16, color: Colors.red),

                                label: const Text('Cancel Substitution', style: TextStyle(color: Colors.red, fontSize: 12)),

                              ),

                            ),

                          ],

                        ],

                      ),

                    );

                  },

                ),

        ),

      ],

    );

  }



  Widget _buildScopeChip(String scope, String label, AppColors colors) {

    final isSelected = _substitutionFilterScope == scope;

    return ChoiceChip(

      label: Text(label, style: TextStyle(fontSize: 11, color: isSelected ? colors.onPrimary : colors.textPrimary)),

      selected: isSelected,

      selectedColor: colors.primary,

      onSelected: (val) {

        if (val) {

          setState(() => _substitutionFilterScope = scope);

          Provider.of<HodService>(context, listen: false).fetchSubstitutions(scope: scope);

        }

      },

    );

  }



  void _openSubstitutionWizard(BuildContext context) {

    showModalBottomSheet(

      context: context,

      isScrollControlled: true,

      backgroundColor: Colors.transparent,

      builder: (_) => const HodSubstitutionSheet(),

    );

  }



  Future<void> _confirmCancelSubstitution(BuildContext context, int subId) async {

    final reasonController = TextEditingController(text: 'Faculty resumed duty');

    final confirmed = await showDialog<bool>(

      context: context,

      builder: (ctx) {
        final colors = ctx.colors;
        return AlertDialog(

        title: const Text('Cancel Substitution?'),

        content: Column(

          mainAxisSize: MainAxisSize.min,

          children: [

            const Text('Are you sure you want to cancel this substitution? Regular faculty schedule will resume.'),

            const SizedBox(height: 12),

            TextField(

              controller: reasonController,

              decoration: const InputDecoration(labelText: 'Cancellation Reason', border: OutlineInputBorder()),

            ),

          ],

        ),

        actions: [

          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('No')),

          ElevatedButton(

            onPressed: () => Navigator.pop(ctx, true),

            style: ElevatedButton.styleFrom(
              backgroundColor: colors.error,
              foregroundColor: colors.onError,
            ),

            child: const Text('Yes, Cancel'),

          ),

        ],

      );
      },

    );



    if (confirmed == true && context.mounted) {

      final success = await Provider.of<HodService>(context, listen: false).cancelSubstitution(

        substitutionId: subId,

        reason: reasonController.text,

      );

      if (context.mounted) {

        ScaffoldMessenger.of(context).showSnackBar(

          SnackBar(content: Text(success ? 'Substitution cancelled.' : 'Failed to cancel substitution.')),

        );

      }

    }

  }



  // ───────────────────────────────────────────────────────────────────────────

  // TAB 4: SUPPORT & HELPDESK (Critical)

  // ───────────────────────────────────────────────────────────────────────────

  Widget _buildSupportTab(AppColors colors, bool isDark, HodService hodService) {

    final tickets = hodService.tickets;



    return Column(

      children: [

        Padding(

          padding: const EdgeInsets.all(AppSpacing.sm),

          child: SizedBox(

            width: double.infinity,

            child: Wrap(

              alignment: WrapAlignment.spaceBetween,

              crossAxisAlignment: WrapCrossAlignment.center,

              spacing: 8,

              runSpacing: 6,

              children: [

                Text('Support Tickets', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: colors.textPrimary)),

                ElevatedButton.icon(

                  onPressed: () => _openRaiseTicketModal(context),

                  icon: const Icon(Icons.add_comment_rounded, size: 18),

                  label: const Text('Raise Ticket'),

                  style: ElevatedButton.styleFrom(

                    backgroundColor: colors.primary,

                    foregroundColor: colors.onPrimary,

                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),

                  ),

                ),

              ],

            ),

          ),

        ),



        Expanded(

          child: hodService.isTicketsLoading && tickets.isEmpty

              ? const Center(child: CircularProgressIndicator())

              : tickets.isEmpty

              ? Center(

                  child: Text('No support tickets raised yet.', style: TextStyle(color: colors.textSecondary)),

                )

              : ListView.separated(

                  padding: const EdgeInsets.fromLTRB(AppSpacing.sm, AppSpacing.sm, AppSpacing.sm, 125),

                  itemCount: tickets.length,

                  separatorBuilder: (_, __) => const SizedBox(height: 8),

                  itemBuilder: (context, i) {

                    final t = tickets[i];

                    return ListTile(

                      tileColor: colors.surfaceElevated,

                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),

                      title: Wrap(

                        spacing: 8,

                        runSpacing: 4,

                        crossAxisAlignment: WrapCrossAlignment.center,

                        children: [

                          Text(t.ticketNumber, style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13, color: isDark ? colors.textPrimary : colors.primary)),

                          Container(

                            padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),

                            decoration: BoxDecoration(

                              color: _getTicketStatusColor(t.status).withValues(alpha: 0.15),

                              borderRadius: BorderRadius.circular(6),

                            ),

                            child: Text(

                              t.status,

                              style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: _getTicketStatusColor(t.status)),

                            ),

                          ),

                          if (t.unreadReplies > 0) ...[

                            const SizedBox(width: 6),

                            Container(

                              padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),

                              decoration: BoxDecoration(color: colors.error, borderRadius: BorderRadius.circular(8)),

                              child: Text('${t.unreadReplies} New', style: TextStyle(fontSize: 10.5, color: colors.onError, fontWeight: FontWeight.bold)),

                            ),

                          ],

                        ],

                      ),

                      subtitle: Padding(

                        padding: const EdgeInsets.only(top: 4),

                        child: Text('${t.title} • ${t.category}', maxLines: 1, overflow: TextOverflow.ellipsis),

                      ),

                      trailing: const Icon(Icons.chevron_right_rounded),

                      onTap: () {

                        Navigator.of(context).push(

                          MaterialPageRoute(builder: (_) => HodSupportDetailScreen(ticketId: t.id)),

                        );

                      },

                    );

                  },

                ),

        ),

      ],

    );

  }



  Color _getTicketStatusColor(String status) {

    switch (status.toUpperCase()) {

      case 'NEW':

        return Colors.blue;

      case 'OPEN':

      case 'IN_PROGRESS':

        return Colors.orange;

      case 'WAITING_FOR_HOD':

        return Colors.purple;

      case 'RESOLVED':

        return Colors.green;

      case 'CLOSED':

        return Colors.grey;

      default:

        return Colors.blueGrey;

    }

  }



  void _openRaiseTicketModal(BuildContext context) {

    final colors = context.colors;

    final titleController = TextEditingController();

    final descController = TextEditingController();

    String category = 'General Query';

    String priority = 'NORMAL';



    showModalBottomSheet(

      context: context,

      isScrollControlled: true,

      backgroundColor: colors.surface,

      shape: const RoundedRectangleBorder(

        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),

      ),

      builder: (ctx) => StatefulBuilder(

        builder: (context, setModalState) => Padding(

          padding: EdgeInsets.only(

            left: 16,

            right: 16,

            top: 20,

            bottom: MediaQuery.of(ctx).viewInsets.bottom + 20,

          ),

          child: Column(

            mainAxisSize: MainAxisSize.min,

            crossAxisAlignment: CrossAxisAlignment.start,

            children: [

              Text(

                'Raise Support Ticket to Super Admin',

                style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: colors.textPrimary),

              ),

              const SizedBox(height: 14),

              TextField(

                controller: titleController,

                style: TextStyle(color: colors.textPrimary),

                decoration: InputDecoration(

                  labelText: 'Ticket Title *',

                  labelStyle: TextStyle(color: colors.textSecondary),

                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),

                ),

              ),

              const SizedBox(height: 10),

              DropdownButtonFormField<String>(

                initialValue: category,
                isExpanded: true,

                dropdownColor: colors.surface,

                style: TextStyle(color: colors.textPrimary),

                decoration: InputDecoration(

                  labelText: 'Category',

                  labelStyle: TextStyle(color: colors.textSecondary),

                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),

                ),

                items: const [

                  DropdownMenuItem(value: 'Technical Issue', child: Text('Technical Issue')),

                  DropdownMenuItem(value: 'Attendance Problem', child: Text('Attendance Problem')),

                  DropdownMenuItem(value: 'Timetable or Faculty Substitution Problem', child: Text('Timetable / Substitution')),

                  DropdownMenuItem(value: 'Data Correction Request', child: Text('Data Correction')),

                  DropdownMenuItem(value: 'General Query', child: Text('General Query')),

                  DropdownMenuItem(value: 'Other', child: Text('Other')),

                ],

                onChanged: (val) {

                  if (val != null) setModalState(() => category = val);

                },

              ),

              const SizedBox(height: 10),

              DropdownButtonFormField<String>(

                initialValue: priority,
                isExpanded: true,

                dropdownColor: colors.surface,

                style: TextStyle(color: colors.textPrimary),

                decoration: InputDecoration(

                  labelText: 'Priority Level',

                  labelStyle: TextStyle(color: colors.textSecondary),

                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),

                ),

                items: const [

                  DropdownMenuItem(value: 'LOW', child: Text('Low')),

                  DropdownMenuItem(value: 'NORMAL', child: Text('Normal')),

                  DropdownMenuItem(value: 'HIGH', child: Text('High')),

                  DropdownMenuItem(value: 'URGENT', child: Text('Urgent')),

                ],

                onChanged: (val) {

                  if (val != null) setModalState(() => priority = val);

                },

              ),

              const SizedBox(height: 10),

              TextField(

                controller: descController,

                maxLines: 4,

                style: TextStyle(color: colors.textPrimary),

                decoration: InputDecoration(

                  labelText: 'Problem Description / Requirement *',

                  labelStyle: TextStyle(color: colors.textSecondary),

                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),

                ),

              ),

              const SizedBox(height: 14),

              SizedBox(

                width: double.infinity,

                child: ElevatedButton(

                  onPressed: () async {

                    if (titleController.text.trim().isEmpty || descController.text.trim().isEmpty) {

                      ScaffoldMessenger.of(ctx).showSnackBar(

                        const SnackBar(content: Text('Please enter both title and description')),

                      );

                      return;

                    }

                    Navigator.pop(ctx);

                    final ref = await Provider.of<HodService>(context, listen: false).createSupportTicket(

                      title: titleController.text.trim(),

                      description: descController.text.trim(),

                      category: category,

                      priority: priority,

                    );

                    if (context.mounted && ref != null) {

                      ScaffoldMessenger.of(context).showSnackBar(

                        SnackBar(content: Text('Ticket created: $ref')),

                      );

                    }

                  },

                  style: ElevatedButton.styleFrom(

                    backgroundColor: colors.primary,

                    foregroundColor: colors.onPrimary,

                    padding: const EdgeInsets.symmetric(vertical: 14),

                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),

                  ),

                  child: const Text('Submit Ticket to Super Admin', style: TextStyle(fontWeight: FontWeight.bold)),

                ),

              ),

            ],

          ),

        ),

      ),

    );

  }





  // ─────────────────────────────────────────────────────────────────────────

  // Department Reports & Exports State, Methods & Widgets

  // ─────────────────────────────────────────────────────────────────────────



  Future<void> _loadReportFilterOptions({int? forClassId}) async {

    final hodService = Provider.of<HodService>(context, listen: false);

    if (forClassId != null) {

      final opts = await hodService.fetchReportFilterOptions(classId: forClassId);

      if (mounted && opts != null) {

        setState(() {

          _filteredSubjectsForClass = List<Map<String, dynamic>>.from(opts['subjects'] ?? []);

        });

      }

      return;

    }



    final opts = await hodService.fetchReportFilterOptions();

    if (mounted && opts != null) {

      setState(() {

        _reportFilterOptions = opts;

        _filteredSubjectsForClass = List<Map<String, dynamic>>.from(opts['subjects'] ?? []);

      });

      _generateAttendanceReportPreview();

      _generateSubstitutionsReportPreview();

    }

  }



  Future<void> _generateAttendanceReportPreview() async {

    if (_attReportToDate.isBefore(_attReportFromDate)) {

      setState(() => _attReportDateError = 'To Date cannot be earlier than From Date.');

      return;

    }



    setState(() {

      _attReportDateError = null;

      _isGeneratingAttPreview = true;

      _attPreviewError = null;

    });



    final hodService = Provider.of<HodService>(context, listen: false);

    final fromStr = "${_attReportFromDate.year}-${_attReportFromDate.month.toString().padLeft(2, '0')}-${_attReportFromDate.day.toString().padLeft(2, '0')}";

    final toStr = "${_attReportToDate.year}-${_attReportToDate.month.toString().padLeft(2, '0')}-${_attReportToDate.day.toString().padLeft(2, '0')}";



    final res = await hodService.fetchAttendanceReportPreview(

      fromDate: fromStr,

      toDate: toStr,

      classId: _attReportClassId,

      year: _attReportYear,

      subjectId: _attReportSubjectId,

      facultyId: _attReportFacultyId,

      status: _attReportStatus,

      search: _attReportSearchController.text,

    );



    if (mounted) {

      setState(() {

        _isGeneratingAttPreview = false;

        if (res != null) {

          _attPreview = res;

          _attPreviewError = null;

        } else {

          _attPreviewError = 'Failed to load attendance report preview.';

        }

      });

    }

  }



  void _clearAttendanceReportFilters() {

    setState(() {

      _attReportClassId = null;

      _attReportFromDate = TimezoneUtils.todayIst();

      _attReportToDate = TimezoneUtils.todayIst();

      _attReportYear = 'All Years';

      _attReportSubjectId = null;

      _attReportFacultyId = null;

      _attReportStatus = 'All Statuses';

      _attReportSearchController.clear();

      _attReportDateError = null;

      if (_reportFilterOptions != null) {

        _filteredSubjectsForClass = List<Map<String, dynamic>>.from(_reportFilterOptions!['subjects'] ?? []);

      }

    });

    _generateAttendanceReportPreview();

  }



  Future<void> _downloadStudentsList(String format) async {
    if (_isExportingStudents) return;
    final hodService = Provider.of<HodService>(context, listen: false);
    if (hodService.students.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('No student records found matching current filters to export.')),
      );
      return;
    }

    setState(() => _isExportingStudents = true);

    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Row(
        children: [
          const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)),
          const SizedBox(width: 12),
          Text('Generating $format student list report...'),
        ],
      ),
      duration: const Duration(seconds: 2),
    ));

    try {
      final bytes = await hodService.downloadStudentsListBytes(
        format: format,
        classId: _selectedClassFilter,
        search: _studentSearchController.text,
        shortageOnly: _shortageOnly,
      );

      if (!mounted) return;

      if (bytes != null && bytes.isNotEmpty) {
        final ext = format == 'excel' ? 'xlsx' : 'pdf';
        final mimeType = format == 'excel'
            ? 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            : 'application/pdf';
        final todayStr = TimezoneUtils.todayIst().toIso8601String().substring(0, 10);
        final scopeLabel = _selectedClassFilter != null ? 'Class_${_selectedClassFilter}' : 'All_Classes';
        final fileName = 'Go-On_Department_Students_${scopeLabel}_$todayStr.$ext';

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
          content: Text('Failed to generate export or no matching student records found.'),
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
      if (mounted) setState(() => _isExportingStudents = false);
    }
  }

  Future<void> _downloadAttendanceReport(String format) async {

    if (_isExporting) return;

    if (_attReportToDate.isBefore(_attReportFromDate)) {

      ScaffoldMessenger.of(context).showSnackBar(

        const SnackBar(content: Text('Invalid date range: To Date cannot be earlier than From Date.')),

      );

      return;

    }



    setState(() => _isExporting = true);

    final hodService = Provider.of<HodService>(context, listen: false);

    final fromStr = "${_attReportFromDate.year}-${_attReportFromDate.month.toString().padLeft(2, '0')}-${_attReportFromDate.day.toString().padLeft(2, '0')}";

    final toStr = "${_attReportToDate.year}-${_attReportToDate.month.toString().padLeft(2, '0')}-${_attReportToDate.day.toString().padLeft(2, '0')}";



    ScaffoldMessenger.of(context).showSnackBar(SnackBar(

      content: Row(

        children: [

          const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)),

          const SizedBox(width: 12),

          Text('Generating filtered $format attendance report...'),

        ],

      ),

      duration: const Duration(seconds: 2),

    ));



    try {

      final bytes = await hodService.downloadReportBytes(

        type: 'attendance',

        format: format,

        fromDate: fromStr,

        toDate: toStr,

        classId: _attReportClassId,

        year: _attReportYear,

        subjectId: _attReportSubjectId,

        facultyId: _attReportFacultyId,

        status: _attReportStatus,

        search: _attReportSearchController.text,

      );



      if (!mounted) return;



      if (bytes != null && bytes.isNotEmpty) {

        final ext = format == 'excel' ? 'xlsx' : 'pdf';

        final mimeType = format == 'excel'

            ? 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'

            : 'application/pdf';

        final dateLabel = fromStr == toStr ? fromStr : '${fromStr}_to_$toStr';

        final fileName = 'Go-On_Department_Attendance_$dateLabel.$ext';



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

          content: Text('Failed to generate report or no matching records found.'),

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

      if (mounted) setState(() => _isExporting = false);

    }

  }



  Future<void> _generateSubstitutionsReportPreview() async {

    if (_subReportFromDate != null && _subReportToDate != null && _subReportToDate!.isBefore(_subReportFromDate!)) {

      setState(() => _subReportDateError = 'To Date cannot be earlier than From Date.');

      return;

    }



    setState(() {

      _subReportDateError = null;

      _isGeneratingSubPreview = true;

      _subPreviewError = null;

    });



    final hodService = Provider.of<HodService>(context, listen: false);

    final fromStr = _subReportFromDate != null

        ? "${_subReportFromDate!.year}-${_subReportFromDate!.month.toString().padLeft(2, '0')}-${_subReportFromDate!.day.toString().padLeft(2, '0')}"

        : null;

    final toStr = _subReportToDate != null

        ? "${_subReportToDate!.year}-${_subReportToDate!.month.toString().padLeft(2, '0')}-${_subReportToDate!.day.toString().padLeft(2, '0')}"

        : null;



    final res = await hodService.fetchSubstitutionsReportPreview(

      fromDate: fromStr,

      toDate: toStr,

      classId: _subReportClassId,

      originalFacultyId: _subReportOriginalFacultyId,

      substituteFacultyId: _subReportSubstituteFacultyId,

      subjectId: _subReportSubjectId,

      status: _subReportStatus,

    );



    if (mounted) {

      setState(() {

        _isGeneratingSubPreview = false;

        if (res != null) {

          _subPreview = res;

          _subPreviewError = null;

        } else {

          _subPreviewError = 'Failed to load substitutions preview.';

        }

      });

    }

  }



  void _clearSubstitutionsReportFilters() {

    setState(() {

      _subReportClassId = null;

      _subReportFromDate = null;

      _subReportToDate = null;

      _subReportOriginalFacultyId = null;

      _subReportSubstituteFacultyId = null;

      _subReportSubjectId = null;

      _subReportStatus = 'All Statuses';

      _subReportDateError = null;

    });

    _generateSubstitutionsReportPreview();

  }



  Future<void> _downloadSubstitutionsReport(String format) async {

    if (_isExporting) return;

    if (_subReportFromDate != null && _subReportToDate != null && _subReportToDate!.isBefore(_subReportFromDate!)) {

      ScaffoldMessenger.of(context).showSnackBar(

        const SnackBar(content: Text('Invalid date range: To Date cannot be earlier than From Date.')),

      );

      return;

    }



    setState(() => _isExporting = true);

    final hodService = Provider.of<HodService>(context, listen: false);

    final fromStr = _subReportFromDate != null

        ? "${_subReportFromDate!.year}-${_subReportFromDate!.month.toString().padLeft(2, '0')}-${_subReportFromDate!.day.toString().padLeft(2, '0')}"

        : null;

    final toStr = _subReportToDate != null

        ? "${_subReportToDate!.year}-${_subReportToDate!.month.toString().padLeft(2, '0')}-${_subReportToDate!.day.toString().padLeft(2, '0')}"

        : null;



    ScaffoldMessenger.of(context).showSnackBar(SnackBar(

      content: Row(

        children: [

          const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)),

          const SizedBox(width: 12),

          Text('Generating filtered $format substitutions report...'),

        ],

      ),

      duration: const Duration(seconds: 2),

    ));



    try {

      final bytes = await hodService.downloadReportBytes(

        type: 'substitutions',

        format: format,

        fromDate: fromStr,

        toDate: toStr,

        classId: _subReportClassId,

        originalFacultyId: _subReportOriginalFacultyId,

        substituteFacultyId: _subReportSubstituteFacultyId,

        subjectId: _subReportSubjectId,

        status: _subReportStatus,

      );



      if (!mounted) return;



      if (bytes != null && bytes.isNotEmpty) {

        final ext = format == 'excel' ? 'xlsx' : 'pdf';

        final mimeType = format == 'excel'

            ? 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'

            : 'application/pdf';

        final todayStr = TimezoneUtils.todayIst().toIso8601String().substring(0, 10);

        final fileName = 'Go-On_Faculty_Substitutions_$todayStr.$ext';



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

          content: Text('Failed to generate report or no substitution records found.'),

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

      if (mounted) setState(() => _isExporting = false);

    }

  }



  // ignore: unused_element
  Widget _buildDepartmentReportsSection(AppColors colors, bool isDark, String department) {

    return Column(

      crossAxisAlignment: CrossAxisAlignment.start,

      children: [

        Row(

          children: [

            Container(

              padding: const EdgeInsets.all(8),

              decoration: BoxDecoration(

                color: colors.primary.withValues(alpha: isDark ? 0.2 : 0.1),

                borderRadius: BorderRadius.circular(10),

              ),

              child: Icon(Icons.analytics_outlined, color: colors.textPrimary, size: 20),

            ),

            const SizedBox(width: 10),

            Expanded(

              child: Column(

                crossAxisAlignment: CrossAxisAlignment.start,

                children: [

                  Text(

                    'Department Reports & Exports',

                    style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),

                  ),

                  const SizedBox(height: 2),

                  Text(

                    'Configure filters, inspect live previews, and export authoritative reports for $department.',

                    style: TextStyle(fontSize: 12, color: colors.textSecondary),

                  ),

                ],

              ),

            ),

          ],

        ),

        const SizedBox(height: 14),



        // 1. Department Attendance Log Card

        _buildAttendanceReportCard(colors, isDark, department),

        const SizedBox(height: 16),



        // 2. Faculty Substitution History Card

        _buildSubstitutionReportCard(colors, isDark, department),

      ],

    );

  }



  Widget _buildAttendanceReportCard(AppColors colors, bool isDark, String department) {

    final classesList = List<Map<String, dynamic>>.from(_reportFilterOptions?['classes'] ?? []);

    final yearsList = List<String>.from(_reportFilterOptions?['years'] ?? ['All Years', '1st Year', '2nd Year', '3rd Year', '4th Year']);

    if (!yearsList.contains('All Years')) yearsList.insert(0, 'All Years');

    final facultyList = List<Map<String, dynamic>>.from(_reportFilterOptions?['faculty'] ?? []);

    final statusList = ['All Statuses', 'Present', 'Absent'];



    return Container(

      padding: const EdgeInsets.all(16),

      decoration: BoxDecoration(

        color: colors.surface,

        borderRadius: BorderRadius.circular(16),

        border: Border.all(color: colors.border),

        boxShadow: [

          BoxShadow(

            color: Colors.black.withValues(alpha: isDark ? 0.2 : 0.04),

            blurRadius: 8,

            offset: const Offset(0, 2),

          ),

        ],

      ),

      child: Column(

        crossAxisAlignment: CrossAxisAlignment.start,

        children: [

          // Card Header with Title and Filter Toggle

          Row(

            children: [

              CircleAvatar(

                radius: 20,

                backgroundColor: colors.primary.withValues(alpha: isDark ? 0.2 : 0.1),

                child: Icon(Icons.calendar_today_rounded, size: 20, color: isDark ? colors.textPrimary : colors.primary),

              ),

              const SizedBox(width: 12),

              Expanded(

                child: Column(

                  crossAxisAlignment: CrossAxisAlignment.start,

                  children: [

                    Text(

                      'Department Attendance Log',

                      style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),

                    ),

                    const SizedBox(height: 2),

                    Text(

                      'Authoritative attendance records for classes in $department.',

                      style: TextStyle(fontSize: 12, color: colors.textSecondary),

                    ),

                  ],

                ),

              ),

              TextButton.icon(

                onPressed: () => setState(() => _attFiltersExpanded = !_attFiltersExpanded),

                icon: Icon(_attFiltersExpanded ? Icons.tune : Icons.filter_alt_outlined, size: 16),

                label: Text(_attFiltersExpanded ? 'Hide Filters' : 'Filter Attendance Report'),

                style: TextButton.styleFrom(

                  foregroundColor: colors.textPrimary,

                  textStyle: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600),

                ),

              ),

            ],

          ),



          // Collapsible Filter Panel

          if (_attFiltersExpanded) ...[

            const SizedBox(height: 14),

            Container(

              padding: const EdgeInsets.all(14),

              decoration: BoxDecoration(

                color: isDark ? colors.surfaceMuted : const Color(0xFFFFF8F0).withValues(alpha: 0.5),

                borderRadius: BorderRadius.circular(12),

                border: Border.all(color: colors.border),

              ),

              child: Column(

                crossAxisAlignment: CrossAxisAlignment.start,

                children: [

                  Row(

                    children: [

                      Icon(Icons.filter_list, size: 16, color: colors.textSecondary),

                      const SizedBox(width: 6),

                      Flexible(

                        child: Text(

                          'Filter Attendance Report',

                          style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: colors.textPrimary),

                        ),

                      ),

                    ],

                  ),

                  const SizedBox(height: 12),



                  // Filter Row 1: Class/Section & Year of Study

                  LayoutBuilder(

                    builder: (ctx, constraints) {

                      final isNarrow = constraints.maxWidth < 600;

                      return Wrap(

                        spacing: 12,

                        runSpacing: 12,

                        children: [

                          // Class/Section

                          SizedBox(

                            width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 12) / 2,

                            child: Column(

                              crossAxisAlignment: CrossAxisAlignment.start,

                              children: [

                                Text('Class / Section', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),

                                const SizedBox(height: 4),

                                Container(

                                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),

                                  decoration: BoxDecoration(

                                    border: Border.all(color: colors.border),

                                    borderRadius: BorderRadius.circular(8),

                                    color: colors.surface,

                                  ),

                                  child: DropdownButtonHideUnderline(

                                    child: DropdownButton<int?>(

                                      isExpanded: true,

                                      value: _attReportClassId,

                                      hint: const Text('All Classes / Sections'),

                                      items: [

                                        const DropdownMenuItem<int?>(

                                          value: null,

                                          child: Text('All Classes / Sections'),

                                        ),

                                        ...classesList.map((c) => DropdownMenuItem<int?>(

                                          value: c['id'] as int,

                                          child: Text(c['name'] as String, overflow: TextOverflow.ellipsis),

                                        )),

                                      ],

                                      onChanged: (val) {

                                        setState(() {

                                          _attReportClassId = val;

                                          _attReportSubjectId = null; // Reset subject on class change

                                        });

                                        _loadReportFilterOptions(forClassId: val);

                                        _generateAttendanceReportPreview();

                                      },

                                    ),

                                  ),

                                ),

                              ],

                            ),

                          ),



                          // Year of Study

                          SizedBox(

                            width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 12) / 2,

                            child: Column(

                              crossAxisAlignment: CrossAxisAlignment.start,

                              children: [

                                Text('Year of Study', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),

                                const SizedBox(height: 4),

                                Container(

                                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),

                                  decoration: BoxDecoration(

                                    border: Border.all(color: colors.border),

                                    borderRadius: BorderRadius.circular(8),

                                    color: colors.surface,

                                  ),

                                  child: DropdownButtonHideUnderline(

                                    child: DropdownButton<String>(

                                      isExpanded: true,

                                      value: yearsList.contains(_attReportYear) ? _attReportYear : 'All Years',

                                      items: yearsList.map((y) => DropdownMenuItem<String>(

                                        value: y,

                                        child: Text(y),

                                      )).toList(),

                                      onChanged: (val) {

                                        if (val != null) {

                                          setState(() => _attReportYear = val);

                                          _generateAttendanceReportPreview();

                                        }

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

                  const SizedBox(height: 12),



                  // Filter Row 2: Date Range Controls (From Date & To Date)

                  LayoutBuilder(

                    builder: (ctx, constraints) {

                      final isNarrow = constraints.maxWidth < 600;

                      return Wrap(

                        spacing: 12,

                        runSpacing: 12,

                        children: [

                          // From Date

                          SizedBox(

                            width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 12) / 2,

                            child: Column(

                              crossAxisAlignment: CrossAxisAlignment.start,

                              children: [

                                Text('From Date', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),

                                const SizedBox(height: 4),

                                OutlinedButton.icon(

                                  style: OutlinedButton.styleFrom(

                                    alignment: Alignment.centerLeft,

                                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),

                                    side: BorderSide(color: colors.border),

                                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),

                                    backgroundColor: colors.surface,

                                  ),

                                  icon: Icon(Icons.calendar_month, size: 16, color: colors.primary),

                                  label: Text(

                                    "${_attReportFromDate.year}-${_attReportFromDate.month.toString().padLeft(2, '0')}-${_attReportFromDate.day.toString().padLeft(2, '0')}",

                                    style: TextStyle(fontWeight: FontWeight.w600, color: colors.textPrimary),

                                  ),

                                  onPressed: () async {

                                    final picked = await showDatePicker(

                                      context: context,

                                      initialDate: _attReportFromDate,

                                      firstDate: DateTime(2025),

                                      lastDate: DateTime(2030),

                                    );

                                    if (picked != null) {

                                      setState(() {

                                        _attReportFromDate = picked;

                                        if (_attReportToDate.isBefore(_attReportFromDate)) {

                                          _attReportDateError = 'To Date cannot be earlier than From Date.';

                                        } else {

                                          _attReportDateError = null;

                                        }

                                      });

                                      if (_attReportDateError == null) _generateAttendanceReportPreview();

                                    }

                                  },

                                ),

                              ],

                            ),

                          ),



                          // To Date

                          SizedBox(

                            width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 12) / 2,

                            child: Column(

                              crossAxisAlignment: CrossAxisAlignment.start,

                              children: [

                                Text('To Date', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),

                                const SizedBox(height: 4),

                                OutlinedButton.icon(

                                  style: OutlinedButton.styleFrom(

                                    alignment: Alignment.centerLeft,

                                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),

                                    side: BorderSide(color: _attReportDateError != null ? const Color(0xFFDC2626) : colors.border),

                                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),

                                    backgroundColor: colors.surface,

                                  ),

                                  icon: Icon(Icons.calendar_month, size: 16, color: _attReportDateError != null ? const Color(0xFFDC2626) : colors.primary),

                                  label: Text(

                                    "${_attReportToDate.year}-${_attReportToDate.month.toString().padLeft(2, '0')}-${_attReportToDate.day.toString().padLeft(2, '0')}",

                                    style: TextStyle(

                                      fontWeight: FontWeight.w600,

                                      color: _attReportDateError != null ? const Color(0xFFDC2626) : colors.textPrimary,

                                    ),

                                  ),

                                  onPressed: () async {

                                    final picked = await showDatePicker(

                                      context: context,

                                      initialDate: _attReportToDate,

                                      firstDate: DateTime(2025),

                                      lastDate: DateTime(2030),

                                    );

                                    if (picked != null) {

                                      setState(() {

                                        _attReportToDate = picked;

                                        if (_attReportToDate.isBefore(_attReportFromDate)) {

                                          _attReportDateError = 'To Date cannot be earlier than From Date.';

                                        } else {

                                          _attReportDateError = null;

                                        }

                                      });

                                      if (_attReportDateError == null) _generateAttendanceReportPreview();

                                    }

                                  },

                                ),

                              ],

                            ),

                          ),

                        ],

                      );

                    },

                  ),



                  // Date Validation Error Alert

                  if (_attReportDateError != null) ...[

                    const SizedBox(height: 8),

                    Container(

                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),

                      decoration: BoxDecoration(

                        color: const Color(0xFFDC2626).withValues(alpha: 0.1),

                        borderRadius: BorderRadius.circular(8),

                        border: Border.all(color: const Color(0xFFDC2626).withValues(alpha: 0.3)),

                      ),

                      child: Row(

                        children: [

                          const Icon(Icons.error_outline, size: 16, color: Color(0xFFDC2626)),

                          const SizedBox(width: 8),

                          Expanded(

                            child: Text(

                              _attReportDateError!,

                              style: const TextStyle(fontSize: 12, color: Color(0xFFDC2626), fontWeight: FontWeight.bold),

                            ),

                          ),

                        ],

                      ),

                    ),

                  ],

                  const SizedBox(height: 12),



                  // Filter Row 3: Subject & Faculty

                  LayoutBuilder(

                    builder: (ctx, constraints) {

                      final isNarrow = constraints.maxWidth < 600;

                      return Wrap(

                        spacing: 12,

                        runSpacing: 12,

                        children: [

                          // Subject

                          SizedBox(

                            width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 12) / 2,

                            child: Column(

                              crossAxisAlignment: CrossAxisAlignment.start,

                              children: [

                                Text('Subject', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),

                                const SizedBox(height: 4),

                                Container(

                                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),

                                  decoration: BoxDecoration(

                                    border: Border.all(color: colors.border),

                                    borderRadius: BorderRadius.circular(8),

                                    color: colors.surface,

                                  ),

                                  child: DropdownButtonHideUnderline(

                                    child: DropdownButton<int?>(

                                      isExpanded: true,

                                      value: _attReportSubjectId,

                                      hint: const Text('All Subjects'),

                                      items: [

                                        const DropdownMenuItem<int?>(

                                          value: null,

                                          child: Text('All Subjects'),

                                        ),

                                        ..._filteredSubjectsForClass.map((s) => DropdownMenuItem<int?>(

                                          value: s['id'] as int,

                                          child: Text("${s['code'] != null && s['code'] != '' ? '[${s['code']}] ' : ''}${s['name']}", overflow: TextOverflow.ellipsis),

                                        )),

                                      ],

                                      onChanged: (val) {

                                        setState(() => _attReportSubjectId = val);

                                        _generateAttendanceReportPreview();

                                      },

                                    ),

                                  ),

                                ),

                              ],

                            ),

                          ),



                          // Faculty

                          SizedBox(

                            width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 12) / 2,

                            child: Column(

                              crossAxisAlignment: CrossAxisAlignment.start,

                              children: [

                                Text('Faculty Member', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),

                                const SizedBox(height: 4),

                                Container(

                                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),

                                  decoration: BoxDecoration(

                                    border: Border.all(color: colors.border),

                                    borderRadius: BorderRadius.circular(8),

                                    color: colors.surface,

                                  ),

                                  child: DropdownButtonHideUnderline(

                                    child: DropdownButton<int?>(

                                      isExpanded: true,

                                      value: _attReportFacultyId,

                                      hint: const Text('All Faculty'),

                                      items: [

                                        const DropdownMenuItem<int?>(

                                          value: null,

                                          child: Text('All Faculty'),

                                        ),

                                        ...facultyList.map((f) => DropdownMenuItem<int?>(

                                          value: f['id'] as int,

                                          child: Text(f['full_name'] as String, overflow: TextOverflow.ellipsis),

                                        )),

                                      ],

                                      onChanged: (val) {

                                        setState(() => _attReportFacultyId = val);

                                        _generateAttendanceReportPreview();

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

                  const SizedBox(height: 12),



                  // Filter Row 4: Attendance Status & Student Search

                  LayoutBuilder(

                    builder: (ctx, constraints) {

                      final isNarrow = constraints.maxWidth < 600;

                      return Wrap(

                        spacing: 12,

                        runSpacing: 12,

                        children: [

                          // Status

                          SizedBox(

                            width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 12) / 2,

                            child: Column(

                              crossAxisAlignment: CrossAxisAlignment.start,

                              children: [

                                Text('Attendance Status', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),

                                const SizedBox(height: 4),

                                Container(

                                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),

                                  decoration: BoxDecoration(

                                    border: Border.all(color: colors.border),

                                    borderRadius: BorderRadius.circular(8),

                                    color: colors.surface,

                                  ),

                                  child: DropdownButtonHideUnderline(

                                    child: DropdownButton<String>(

                                      isExpanded: true,

                                      value: statusList.contains(_attReportStatus) ? _attReportStatus : 'All Statuses',

                                      items: statusList.map((st) => DropdownMenuItem<String>(

                                        value: st,

                                        child: Text(st),

                                      )).toList(),

                                      onChanged: (val) {

                                        if (val != null) {

                                          setState(() => _attReportStatus = val);

                                          _generateAttendanceReportPreview();

                                        }

                                      },

                                    ),

                                  ),

                                ),

                              ],

                            ),

                          ),



                          // Student Search

                          SizedBox(

                            width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 12) / 2,

                            child: Column(

                              crossAxisAlignment: CrossAxisAlignment.start,

                              children: [

                                Text('Student Search', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),

                                const SizedBox(height: 4),

                                TextField(

                                  controller: _attReportSearchController,

                                  decoration: InputDecoration(

                                    hintText: 'Search student name or reg number...',

                                    hintStyle: TextStyle(fontSize: 12, color: colors.textSecondary),

                                    prefixIcon: Icon(Icons.search, size: 16, color: colors.textSecondary),

                                    suffixIcon: _attReportSearchController.text.isNotEmpty

                                        ? IconButton(

                                            icon: const Icon(Icons.clear, size: 16),

                                            onPressed: () {

                                              _attReportSearchController.clear();

                                              setState(() {});

                                              _generateAttendanceReportPreview();

                                            },

                                          )

                                        : null,

                                    contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 10),

                                    border: OutlineInputBorder(borderRadius: BorderRadius.circular(8), borderSide: BorderSide(color: colors.border)),

                                    enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(8), borderSide: BorderSide(color: colors.border)),

                                    fillColor: colors.surface,

                                    filled: true,

                                  ),

                                  style: TextStyle(fontSize: 13, color: colors.textPrimary),

                                  onChanged: (val) => setState(() {}),

                                  onSubmitted: (val) => _generateAttendanceReportPreview(),

                                ),

                              ],

                            ),

                          ),

                        ],

                      );

                    },

                  ),

                  const SizedBox(height: 14),



                  // Filter Action Buttons

                  Wrap(

                    spacing: 8,

                    runSpacing: 8,

                    children: [

                      ElevatedButton.icon(

                        onPressed: _isGeneratingAttPreview ? null : _generateAttendanceReportPreview,

                        icon: _isGeneratingAttPreview

                            ? SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: colors.onPrimary))

                            : const Icon(Icons.filter_list, size: 16),

                        label: const Text('Apply Filters / Preview'),

                        style: ElevatedButton.styleFrom(

                          backgroundColor: colors.primary,

                          foregroundColor: colors.onPrimary,

                          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),

                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),

                        ),

                      ),

                      const SizedBox(width: 8),

                      OutlinedButton.icon(

                        onPressed: _clearAttendanceReportFilters,

                        icon: const Icon(Icons.refresh, size: 16),

                        label: const Text('Clear Filters'),

                        style: OutlinedButton.styleFrom(

                          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),

                          side: BorderSide(color: colors.border),

                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),

                        ),

                      ),

                    ],

                  ),

                ],

              ),

            ),

          ],



          // Live Preview Section

          const SizedBox(height: 16),

          if (_isGeneratingAttPreview) ...[

            const Center(

              child: Padding(

                padding: EdgeInsets.symmetric(vertical: 24),

                child: CircularProgressIndicator(),

              ),

            ),

          ] else if (_attPreviewError != null) ...[

            Container(

              padding: const EdgeInsets.all(12),

              decoration: BoxDecoration(

                color: const Color(0xFFDC2626).withValues(alpha: 0.1),

                borderRadius: BorderRadius.circular(10),

                border: Border.all(color: const Color(0xFFDC2626).withValues(alpha: 0.3)),

              ),

              child: Row(

                children: [

                  const Icon(Icons.error_outline, color: Color(0xFFDC2626)),

                  const SizedBox(width: 10),

                  Expanded(child: Text(_attPreviewError!, style: const TextStyle(color: Color(0xFFDC2626)))),

                ],

              ),

            ),

          ] else if (_attPreview != null) ...[

            _buildAttendancePreviewDetails(colors, isDark),

          ],



          // Card Footer Export Buttons

          const SizedBox(height: 16),

          const Divider(height: 1),

          const SizedBox(height: 12),

          SizedBox(

            width: double.infinity,

            child: Wrap(

              alignment: WrapAlignment.end,

              spacing: 10,

              runSpacing: 8,

              children: [

                OutlinedButton.icon(

                  onPressed: _isExporting ? null : () => _downloadAttendanceReport('excel'),

                  icon: const Icon(Icons.table_chart, size: 16, color: Color(0xFF16A34A)),

                  label: const Text('Export Excel (.xlsx)'),

                  style: OutlinedButton.styleFrom(

                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),

                    side: BorderSide(color: isDark ? colors.borderStrong : const Color(0xFF16A34A)),

                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),

                  ),

                ),

                ElevatedButton.icon(

                  onPressed: _isExporting ? null : () => _downloadAttendanceReport('pdf'),

                  icon: const Icon(Icons.picture_as_pdf, size: 16),

                  label: const Text('Export PDF'),

                  style: ElevatedButton.styleFrom(

                    backgroundColor: colors.primary,

                    foregroundColor: colors.onPrimary,

                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),

                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),

                  ),

                ),

              ],

            ),

          ),

        ],

      ),

    );

  }



  Widget _buildAttendancePreviewDetails(AppColors colors, bool isDark) {

    final preview = _attPreview!;

    final totalStudents = preview['total_students'] ?? 0;

    final totalSessions = preview['total_sessions'] ?? 0;

    final presentCount = preview['present_count'] ?? 0;

    final absentCount = preview['absent_count'] ?? 0;

    final attendanceRate = preview['attendance_rate'] ?? 0.0;

    final recordsCount = preview['records_count'] ?? 0;

    final classSummaries = List<Map<String, dynamic>>.from(preview['class_summaries'] ?? []);



    return Column(

      crossAxisAlignment: CrossAxisAlignment.start,

      children: [

        // Active Filter Summary Chips

        Wrap(

          spacing: 6,

          runSpacing: 6,

          children: [

            Chip(

              backgroundColor: colors.surfaceMuted,

              label: Text("Range: ${preview['from_date']} to ${preview['to_date']}", style: const TextStyle(fontSize: 11)),

              avatar: const Icon(Icons.date_range, size: 14),

            ),

            Chip(

              backgroundColor: colors.surfaceMuted,

              label: Text("Class: ${preview['class_name']}", style: const TextStyle(fontSize: 11)),

              avatar: const Icon(Icons.class_outlined, size: 14),

            ),

            Chip(

              backgroundColor: colors.surfaceMuted,

              label: Text("Year: ${preview['year']}", style: const TextStyle(fontSize: 11)),

              avatar: const Icon(Icons.layers, size: 14),

            ),

            if (preview['subject_name'] != 'All Subjects')

              Chip(

                backgroundColor: colors.surfaceMuted,

                label: Text("Subject: ${preview['subject_name']}", style: const TextStyle(fontSize: 11)),

                avatar: const Icon(Icons.book, size: 14),

              ),

            if (preview['faculty_name'] != 'All Faculty')

              Chip(

                backgroundColor: colors.surfaceMuted,

                label: Text("Faculty: ${preview['faculty_name']}", style: const TextStyle(fontSize: 11)),

                avatar: const Icon(Icons.person, size: 14),

              ),

            if (preview['status'] != 'All Statuses')

              Chip(

                backgroundColor: colors.surfaceMuted,

                label: Text("Status: ${preview['status']}", style: const TextStyle(fontSize: 11)),

                avatar: const Icon(Icons.check_circle_outline, size: 14),

              ),

            if (preview['search'] != null && preview['search'].toString().isNotEmpty)

              Chip(

                backgroundColor: colors.surfaceMuted,

                label: Text("Search: ${preview['search']}", style: const TextStyle(fontSize: 11)),

                avatar: const Icon(Icons.search, size: 14),

              ),

          ],

        ),

        const SizedBox(height: 12),



        // KPI Summary Metric Cards Row

        LayoutBuilder(

          builder: (ctx, constraints) {

            final isNarrow = constraints.maxWidth < 650;

            final cardWidth = isNarrow ? (constraints.maxWidth - 12) / 2 : (constraints.maxWidth - 48) / 5;

            return Wrap(

              spacing: 8,

              runSpacing: 8,

              children: [

                _buildSmallKpiCard('Total Students', '$totalStudents', Icons.people, colors.textPrimary, colors, cardWidth),

                _buildSmallKpiCard('Sessions Held', '$totalSessions', Icons.event_available, colors.textPrimary, colors, cardWidth),

                _buildSmallKpiCard('Present Marks', '$presentCount', Icons.check_circle, const Color(0xFF16A34A), colors, cardWidth),

                _buildSmallKpiCard('Absent Marks', '$absentCount', Icons.cancel, const Color(0xFFDC2626), colors, cardWidth),

                _buildSmallKpiCard('Attendance Rate', '$attendanceRate%', Icons.pie_chart, const Color(0xFF16A34A), colors, cardWidth),

              ],

            );

          },

        ),

        const SizedBox(height: 16),



        // Class Summaries Breakdown Table

        if (classSummaries.isNotEmpty) ...[

          Text('Class Performance Breakdown', style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: colors.textPrimary)),

          const SizedBox(height: 8),

          SingleChildScrollView(

            scrollDirection: Axis.horizontal,

            child: DataTable(

              headingRowColor: WidgetStateProperty.all(isDark ? colors.surfaceMuted : const Color(0xFF2B1A13).withValues(alpha: 0.05)),

              columnSpacing: 18,

              columns: const [

                DataColumn(label: Text('Class Name', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12))),

                DataColumn(label: Text('Year', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12))),

                DataColumn(label: Text('Enrolled', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12))),

                DataColumn(label: Text('Sessions', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12))),

                DataColumn(label: Text('Present', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12))),

                DataColumn(label: Text('Absent', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12))),

                DataColumn(label: Text('Rate', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12))),

                DataColumn(label: Text('Status', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12))),

              ],

              rows: classSummaries.map((cs) => DataRow(

                cells: [

                  DataCell(Text(cs['class_name'] ?? '—', style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 12))),

                  DataCell(Text(cs['year'] ?? '—', style: const TextStyle(fontSize: 12))),

                  DataCell(Text('${cs['enrolled'] ?? 0}', style: const TextStyle(fontSize: 12))),

                  DataCell(Text('${cs['sessions'] ?? 0}', style: const TextStyle(fontSize: 12))),

                  DataCell(Text('${cs['present'] ?? 0}', style: const TextStyle(color: Color(0xFF16A34A), fontWeight: FontWeight.bold, fontSize: 12))),

                  DataCell(Text('${cs['absent'] ?? 0}', style: const TextStyle(color: Color(0xFFDC2626), fontWeight: FontWeight.bold, fontSize: 12))),

                  DataCell(Text('${cs['rate'] ?? "0%" }', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 12))),

                  DataCell(Container(

                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),

                    decoration: BoxDecoration(

                      color: (cs['present'] ?? 0) > 0 ? const Color(0xFF16A34A).withValues(alpha: 0.1) : Colors.grey.withValues(alpha: 0.1),

                      borderRadius: BorderRadius.circular(4),

                    ),

                    child: Text(

                      cs['status'] ?? '—',

                      style: TextStyle(

                        fontSize: 11,

                        fontWeight: FontWeight.w600,

                        color: (cs['present'] ?? 0) > 0 ? const Color(0xFF16A34A) : Colors.grey,

                      ),

                    ),

                  )),

                ],

              )).toList(),

            ),

          ),

          const SizedBox(height: 16),

        ],



        // Summary notice when class summaries are empty (Detailed Attendance Records table removed)

        if (classSummaries.isEmpty)
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: colors.surfaceMuted,
              borderRadius: BorderRadius.circular(10),
              border: Border.all(color: colors.border),
            ),
            child: Row(
              children: [
                Icon(Icons.info_outline_rounded, size: 18, color: colors.primary),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    recordsCount > 0
                        ? '$recordsCount matching attendance records are ready for full Excel or PDF export.'
                        : 'No matching attendance summaries found for the selected filters.',
                    style: TextStyle(fontSize: 12.5, color: colors.textSecondary),
                  ),
                ),
              ],
            ),
          ),

      ],

    );

  }



  Widget _buildSubstitutionReportCard(AppColors colors, bool isDark, String department) {

    final classesList = List<Map<String, dynamic>>.from(_reportFilterOptions?['classes'] ?? []);

    final subjectsList = List<Map<String, dynamic>>.from(_reportFilterOptions?['subjects'] ?? []);

    final facultyList = List<Map<String, dynamic>>.from(_reportFilterOptions?['faculty'] ?? []);

    final subStatuses = ['All Statuses', 'CONFIRMED', 'CANCELLED', 'PENDING'];



    return Container(

      padding: const EdgeInsets.all(16),

      decoration: BoxDecoration(

        color: colors.surface,

        borderRadius: BorderRadius.circular(16),

        border: Border.all(color: colors.border),

        boxShadow: [

          BoxShadow(

            color: Colors.black.withValues(alpha: isDark ? 0.2 : 0.04),

            blurRadius: 8,

            offset: const Offset(0, 2),

          ),

        ],

      ),

      child: Column(

        crossAxisAlignment: CrossAxisAlignment.start,

        children: [

          // Header with Title and Toggle

          Row(

            children: [

              CircleAvatar(

                radius: 20,

                backgroundColor: colors.primary.withValues(alpha: isDark ? 0.2 : 0.1),

                child: Icon(Icons.swap_horiz_rounded, size: 20, color: isDark ? colors.textPrimary : colors.primary),

              ),

              const SizedBox(width: 12),

              Expanded(

                child: Column(

                  crossAxisAlignment: CrossAxisAlignment.start,

                  children: [

                    Text(

                      'Faculty Substitution History',

                      style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: colors.textPrimary),

                    ),

                    const SizedBox(height: 2),

                    Text(

                      'Official record of temporary faculty substitutions and coverages.',

                      style: TextStyle(fontSize: 12, color: colors.textSecondary),

                    ),

                  ],

                ),

              ),

              TextButton.icon(

                onPressed: () => setState(() => _subFiltersExpanded = !_subFiltersExpanded),

                icon: Icon(_subFiltersExpanded ? Icons.tune : Icons.filter_alt_outlined, size: 16),

                label: Text(_subFiltersExpanded ? 'Hide Filters' : 'Filter Substitution History'),

                style: TextButton.styleFrom(

                  foregroundColor: colors.textPrimary,

                  textStyle: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600),

                ),

              ),

            ],

          ),



          // Collapsible Filter Panel

          if (_subFiltersExpanded) ...[

            const SizedBox(height: 14),

            Container(

              padding: const EdgeInsets.all(14),

              decoration: BoxDecoration(

                color: isDark ? colors.surfaceMuted : const Color(0xFFFFF8F0).withValues(alpha: 0.5),

                borderRadius: BorderRadius.circular(12),

                border: Border.all(color: colors.border),

              ),

              child: Column(

                crossAxisAlignment: CrossAxisAlignment.start,

                children: [

                  Row(

                    children: [

                      Icon(Icons.filter_list, size: 16, color: colors.textSecondary),

                      const SizedBox(width: 6),

                      Flexible(

                        child: Text(

                          'Filter Substitution History',

                          style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: colors.textPrimary),

                        ),

                      ),

                    ],

                  ),

                  const SizedBox(height: 12),



                  // Filter Row 1: Class & Subject

                  LayoutBuilder(

                    builder: (ctx, constraints) {

                      final isNarrow = constraints.maxWidth < 600;

                      return Wrap(

                        spacing: 12,

                        runSpacing: 12,

                        children: [

                          // Class

                          SizedBox(

                            width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 12) / 2,

                            child: Column(

                              crossAxisAlignment: CrossAxisAlignment.start,

                              children: [

                                Text('Class / Section', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),

                                const SizedBox(height: 4),

                                Container(

                                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),

                                  decoration: BoxDecoration(

                                    border: Border.all(color: colors.border),

                                    borderRadius: BorderRadius.circular(8),

                                    color: colors.surface,

                                  ),

                                  child: DropdownButtonHideUnderline(

                                    child: DropdownButton<int?>(

                                      isExpanded: true,

                                      value: _subReportClassId,

                                      hint: const Text('All Classes'),

                                      items: [

                                        const DropdownMenuItem<int?>(

                                          value: null,

                                          child: Text('All Classes'),

                                        ),

                                        ...classesList.map((c) => DropdownMenuItem<int?>(

                                          value: c['id'] as int,

                                          child: Text(c['name'] as String, overflow: TextOverflow.ellipsis),

                                        )),

                                      ],

                                      onChanged: (val) {

                                        setState(() => _subReportClassId = val);

                                        _generateSubstitutionsReportPreview();

                                      },

                                    ),

                                  ),

                                ),

                              ],

                            ),

                          ),



                          // Subject

                          SizedBox(

                            width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 12) / 2,

                            child: Column(

                              crossAxisAlignment: CrossAxisAlignment.start,

                              children: [

                                Text('Subject', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),

                                const SizedBox(height: 4),

                                Container(

                                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),

                                  decoration: BoxDecoration(

                                    border: Border.all(color: colors.border),

                                    borderRadius: BorderRadius.circular(8),

                                    color: colors.surface,

                                  ),

                                  child: DropdownButtonHideUnderline(

                                    child: DropdownButton<int?>(

                                      isExpanded: true,

                                      value: _subReportSubjectId,

                                      hint: const Text('All Subjects'),

                                      items: [

                                        const DropdownMenuItem<int?>(

                                          value: null,

                                          child: Text('All Subjects'),

                                        ),

                                        ...subjectsList.map((s) => DropdownMenuItem<int?>(

                                          value: s['id'] as int,

                                          child: Text("${s['code'] != null && s['code'] != '' ? '[${s['code']}] ' : ''}${s['name']}", overflow: TextOverflow.ellipsis),

                                        )),

                                      ],

                                      onChanged: (val) {

                                        setState(() => _subReportSubjectId = val);

                                        _generateSubstitutionsReportPreview();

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

                  const SizedBox(height: 12),



                  // Filter Row 2: Date Range

                  LayoutBuilder(

                    builder: (ctx, constraints) {

                      final isNarrow = constraints.maxWidth < 600;

                      return Wrap(

                        spacing: 12,

                        runSpacing: 12,

                        children: [

                          // From Date

                          SizedBox(

                            width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 12) / 2,

                            child: Column(

                              crossAxisAlignment: CrossAxisAlignment.start,

                              children: [

                                Text('From Date', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),

                                const SizedBox(height: 4),

                                OutlinedButton.icon(

                                  style: OutlinedButton.styleFrom(

                                    alignment: Alignment.centerLeft,

                                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),

                                    side: BorderSide(color: colors.border),

                                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),

                                    backgroundColor: colors.surface,

                                  ),

                                  icon: Icon(Icons.calendar_month, size: 16, color: colors.primary),

                                  label: Text(

                                    _subReportFromDate != null

                                        ? "${_subReportFromDate!.year}-${_subReportFromDate!.month.toString().padLeft(2, '0')}-${_subReportFromDate!.day.toString().padLeft(2, '0')}"

                                        : "All Recorded Dates",

                                    style: TextStyle(fontWeight: FontWeight.w600, color: colors.textPrimary),

                                  ),

                                  onPressed: () async {

                                    final picked = await showDatePicker(

                                      context: context,

                                      initialDate: _subReportFromDate ?? TimezoneUtils.todayIst(),

                                      firstDate: DateTime(2025),

                                      lastDate: DateTime(2030),

                                    );

                                    if (picked != null) {

                                      setState(() {

                                        _subReportFromDate = picked;

                                        if (_subReportToDate != null && _subReportToDate!.isBefore(_subReportFromDate!)) {

                                          _subReportDateError = 'To Date cannot be earlier than From Date.';

                                        } else {

                                          _subReportDateError = null;

                                        }

                                      });

                                      if (_subReportDateError == null) _generateSubstitutionsReportPreview();

                                    }

                                  },

                                ),

                              ],

                            ),

                          ),



                          // To Date

                          SizedBox(

                            width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 12) / 2,

                            child: Column(

                              crossAxisAlignment: CrossAxisAlignment.start,

                              children: [

                                Text('To Date', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),

                                const SizedBox(height: 4),

                                OutlinedButton.icon(

                                  style: OutlinedButton.styleFrom(

                                    alignment: Alignment.centerLeft,

                                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),

                                    side: BorderSide(color: _subReportDateError != null ? const Color(0xFFDC2626) : colors.border),

                                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),

                                    backgroundColor: colors.surface,

                                  ),

                                  icon: Icon(Icons.calendar_month, size: 16, color: _subReportDateError != null ? const Color(0xFFDC2626) : colors.primary),

                                  label: Text(

                                    _subReportToDate != null

                                        ? "${_subReportToDate!.year}-${_subReportToDate!.month.toString().padLeft(2, '0')}-${_subReportToDate!.day.toString().padLeft(2, '0')}"

                                        : "All Recorded Dates",

                                    style: TextStyle(

                                      fontWeight: FontWeight.w600,

                                      color: _subReportDateError != null ? const Color(0xFFDC2626) : colors.textPrimary,

                                    ),

                                  ),

                                  onPressed: () async {

                                    final picked = await showDatePicker(

                                      context: context,

                                      initialDate: _subReportToDate ?? TimezoneUtils.todayIst(),

                                      firstDate: DateTime(2025),

                                      lastDate: DateTime(2030),

                                    );

                                    if (picked != null) {

                                      setState(() {

                                        _subReportToDate = picked;

                                        if (_subReportFromDate != null && _subReportToDate!.isBefore(_subReportFromDate!)) {

                                          _subReportDateError = 'To Date cannot be earlier than From Date.';

                                        } else {

                                          _subReportDateError = null;

                                        }

                                      });

                                      if (_subReportDateError == null) _generateSubstitutionsReportPreview();

                                    }

                                  },

                                ),

                              ],

                            ),

                          ),

                        ],

                      );

                    },

                  ),



                  // Date Validation Error

                  if (_subReportDateError != null) ...[

                    const SizedBox(height: 8),

                    Container(

                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),

                      decoration: BoxDecoration(

                        color: const Color(0xFFDC2626).withValues(alpha: 0.1),

                        borderRadius: BorderRadius.circular(8),

                        border: Border.all(color: const Color(0xFFDC2626).withValues(alpha: 0.3)),

                      ),

                      child: Row(

                        children: [

                          const Icon(Icons.error_outline, size: 16, color: Color(0xFFDC2626)),

                          const SizedBox(width: 8),

                          Expanded(

                            child: Text(

                              _subReportDateError!,

                              style: const TextStyle(fontSize: 12, color: Color(0xFFDC2626), fontWeight: FontWeight.bold),

                            ),

                          ),

                        ],

                      ),

                    ),

                  ],

                  const SizedBox(height: 12),



                  // Filter Row 3: Original Faculty & Substitute Faculty

                  LayoutBuilder(

                    builder: (ctx, constraints) {

                      final isNarrow = constraints.maxWidth < 600;

                      return Wrap(

                        spacing: 12,

                        runSpacing: 12,

                        children: [

                          // Original Faculty

                          SizedBox(

                            width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 12) / 2,

                            child: Column(

                              crossAxisAlignment: CrossAxisAlignment.start,

                              children: [

                                Text('Original Faculty Member', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),

                                const SizedBox(height: 4),

                                Container(

                                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),

                                  decoration: BoxDecoration(

                                    border: Border.all(color: colors.border),

                                    borderRadius: BorderRadius.circular(8),

                                    color: colors.surface,

                                  ),

                                  child: DropdownButtonHideUnderline(

                                    child: DropdownButton<int?>(

                                      isExpanded: true,

                                      value: _subReportOriginalFacultyId,

                                      hint: const Text('All Faculty'),

                                      items: [

                                        const DropdownMenuItem<int?>(

                                          value: null,

                                          child: Text('All Faculty'),

                                        ),

                                        ...facultyList.map((f) => DropdownMenuItem<int?>(

                                          value: f['id'] as int,

                                          child: Text(f['full_name'] as String, overflow: TextOverflow.ellipsis),

                                        )),

                                      ],

                                      onChanged: (val) {

                                        setState(() => _subReportOriginalFacultyId = val);

                                        _generateSubstitutionsReportPreview();

                                      },

                                    ),

                                  ),

                                ),

                              ],

                            ),

                          ),



                          // Substitute Faculty

                          SizedBox(

                            width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 12) / 2,

                            child: Column(

                              crossAxisAlignment: CrossAxisAlignment.start,

                              children: [

                                Text('Substitute Faculty Member', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),

                                const SizedBox(height: 4),

                                Container(

                                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),

                                  decoration: BoxDecoration(

                                    border: Border.all(color: colors.border),

                                    borderRadius: BorderRadius.circular(8),

                                    color: colors.surface,

                                  ),

                                  child: DropdownButtonHideUnderline(

                                    child: DropdownButton<int?>(

                                      isExpanded: true,

                                      value: _subReportSubstituteFacultyId,

                                      hint: const Text('All Substitute Faculty'),

                                      items: [

                                        const DropdownMenuItem<int?>(

                                          value: null,

                                          child: Text('All Substitute Faculty'),

                                        ),

                                        ...facultyList.map((f) => DropdownMenuItem<int?>(

                                          value: f['id'] as int,

                                          child: Text(f['full_name'] as String, overflow: TextOverflow.ellipsis),

                                        )),

                                      ],

                                      onChanged: (val) {

                                        setState(() => _subReportSubstituteFacultyId = val);

                                        _generateSubstitutionsReportPreview();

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

                  const SizedBox(height: 12),



                  // Filter Row 4: Substitution Status

                  LayoutBuilder(

                    builder: (ctx, constraints) {

                      final isNarrow = constraints.maxWidth < 600;

                      return SizedBox(

                        width: isNarrow ? constraints.maxWidth : (constraints.maxWidth - 12) / 2,

                        child: Column(

                          crossAxisAlignment: CrossAxisAlignment.start,

                          children: [

                            Text('Substitution Status', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: colors.textSecondary)),

                            const SizedBox(height: 4),

                            Container(

                              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),

                              decoration: BoxDecoration(

                                border: Border.all(color: colors.border),

                                borderRadius: BorderRadius.circular(8),

                                color: colors.surface,

                              ),

                              child: DropdownButtonHideUnderline(

                                child: DropdownButton<String>(

                                  isExpanded: true,

                                  value: subStatuses.contains(_subReportStatus) ? _subReportStatus : 'All Statuses',

                                  items: subStatuses.map((st) => DropdownMenuItem<String>(

                                    value: st,

                                    child: Text(st),

                                  )).toList(),

                                  onChanged: (val) {

                                    if (val != null) {

                                      setState(() => _subReportStatus = val);

                                      _generateSubstitutionsReportPreview();

                                    }

                                  },

                                ),

                              ),

                            ),

                          ],

                        ),

                      );

                    },

                  ),

                  const SizedBox(height: 14),



                  // Filter Action Buttons

                  Wrap(

                    spacing: 8,

                    runSpacing: 8,

                    children: [

                      ElevatedButton.icon(

                        onPressed: _isGeneratingSubPreview ? null : _generateSubstitutionsReportPreview,

                        icon: _isGeneratingSubPreview

                            ? SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: colors.onPrimary))

                            : const Icon(Icons.filter_list, size: 16),

                        label: const Text('Apply Filters / Preview'),

                        style: ElevatedButton.styleFrom(

                          backgroundColor: colors.primary,

                          foregroundColor: colors.onPrimary,

                          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),

                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),

                        ),

                      ),

                      const SizedBox(width: 8),

                      OutlinedButton.icon(

                        onPressed: _clearSubstitutionsReportFilters,

                        icon: const Icon(Icons.refresh, size: 16),

                        label: const Text('Clear Filters'),

                        style: OutlinedButton.styleFrom(

                          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),

                          side: BorderSide(color: colors.border),

                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),

                        ),

                      ),

                    ],

                  ),

                ],

              ),

            ),

          ],



          // Live Preview Section

          const SizedBox(height: 16),

          if (_isGeneratingSubPreview) ...[

            const Center(

              child: Padding(

                padding: EdgeInsets.symmetric(vertical: 24),

                child: CircularProgressIndicator(),

              ),

            ),

          ] else if (_subPreviewError != null) ...[

            Container(

              padding: const EdgeInsets.all(12),

              decoration: BoxDecoration(

                color: const Color(0xFFDC2626).withValues(alpha: 0.1),

                borderRadius: BorderRadius.circular(10),

                border: Border.all(color: const Color(0xFFDC2626).withValues(alpha: 0.3)),

              ),

              child: Row(

                children: [

                  const Icon(Icons.error_outline, color: Color(0xFFDC2626)),

                  const SizedBox(width: 10),

                  Expanded(child: Text(_subPreviewError!, style: const TextStyle(color: Color(0xFFDC2626)))),

                ],

              ),

            ),

          ] else if (_subPreview != null) ...[

            _buildSubstitutionPreviewDetails(colors, isDark),

          ],



          // Card Footer Export Buttons

          const SizedBox(height: 16),

          const Divider(height: 1),

          const SizedBox(height: 12),

          SizedBox(

            width: double.infinity,

            child: Wrap(

              alignment: WrapAlignment.end,

              spacing: 10,

              runSpacing: 8,

              children: [

                OutlinedButton.icon(

                  onPressed: _isExporting ? null : () => _downloadSubstitutionsReport('excel'),

                  icon: const Icon(Icons.table_chart, size: 16, color: Color(0xFF16A34A)),

                  label: const Text('Export Excel (.xlsx)'),

                  style: OutlinedButton.styleFrom(

                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),

                    side: BorderSide(color: isDark ? colors.borderStrong : const Color(0xFF16A34A)),

                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),

                  ),

                ),

                ElevatedButton.icon(

                  onPressed: _isExporting ? null : () => _downloadSubstitutionsReport('pdf'),

                  icon: const Icon(Icons.picture_as_pdf, size: 16),

                  label: const Text('Export PDF'),

                  style: ElevatedButton.styleFrom(

                    backgroundColor: colors.primary,

                    foregroundColor: colors.onPrimary,

                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),

                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),

                  ),

                ),

              ],

            ),

          ),

        ],

      ),

    );

  }



  Widget _buildSubstitutionPreviewDetails(AppColors colors, bool isDark) {

    final preview = _subPreview!;

    final recordsCount = preview['records_count'] ?? 0;

    final records = List<Map<String, dynamic>>.from(preview['records'] ?? []);



    return Column(

      crossAxisAlignment: CrossAxisAlignment.start,

      children: [

        // Summary Chips

        Wrap(

          spacing: 6,

          runSpacing: 6,

          children: [

            Chip(

              backgroundColor: colors.surfaceMuted,

              label: Text("Total Records: $recordsCount", style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold)),

              avatar: const Icon(Icons.format_list_numbered, size: 14),

            ),

            Chip(

              backgroundColor: colors.surfaceMuted,

              label: Text("Class: ${preview['class_name']}", style: const TextStyle(fontSize: 11)),

              avatar: const Icon(Icons.class_outlined, size: 14),

            ),

            if (preview['original_faculty_name'] != 'All Faculty')

              Chip(

                backgroundColor: colors.surfaceMuted,

                label: Text("Absent: ${preview['original_faculty_name']}", style: const TextStyle(fontSize: 11)),

                avatar: const Icon(Icons.person_off, size: 14),

              ),

            if (preview['substitute_faculty_name'] != 'All Substitute Faculty')

              Chip(

                backgroundColor: colors.surfaceMuted,

                label: Text("Substitute: ${preview['substitute_faculty_name']}", style: const TextStyle(fontSize: 11)),

                avatar: const Icon(Icons.person, size: 14),

              ),

            if (preview['status'] != 'All Statuses')

              Chip(

                backgroundColor: colors.surfaceMuted,

                label: Text("Status: ${preview['status']}", style: const TextStyle(fontSize: 11)),

                avatar: const Icon(Icons.flag, size: 14),

              ),

          ],

        ),

        const SizedBox(height: 12),



        // Table

        if (records.isEmpty) ...[

          Container(

            width: double.infinity,

            padding: const EdgeInsets.all(20),

            decoration: BoxDecoration(

              color: isDark ? colors.surfaceMuted : Colors.grey.withValues(alpha: 0.05),

              borderRadius: BorderRadius.circular(8),

              border: Border.all(color: colors.border),

            ),

            child: Column(

              children: [

                Icon(Icons.search_off, size: 36, color: colors.textSecondary),

                const SizedBox(height: 6),

                Text('No faculty substitution records found matching current filters.', style: TextStyle(fontSize: 13, color: colors.textSecondary)),

              ],

            ),

          ),

        ] else ...[

          SingleChildScrollView(

            scrollDirection: Axis.horizontal,

            child: DataTable(

              headingRowColor: WidgetStateProperty.all(isDark ? colors.surfaceMuted : const Color(0xFF2B1A13).withValues(alpha: 0.05)),

              columnSpacing: 14,

              columns: const [

                DataColumn(label: Text('#', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 11))),

                DataColumn(label: Text('Date', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 11))),

                DataColumn(label: Text('Period', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 11))),

                DataColumn(label: Text('Class', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 11))),

                DataColumn(label: Text('Subject', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 11))),

                DataColumn(label: Text('Absent Faculty', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 11))),

                DataColumn(label: Text('Substitute Faculty', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 11))),

                DataColumn(label: Text('Status', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 11))),

                DataColumn(label: Text('Reason', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 11))),

              ],

              rows: records.map((r) {

                final st = (r['status'] ?? '').toString().toUpperCase();

                Color stColor = Colors.grey;

                if (st == 'CONFIRMED') stColor = const Color(0xFF16A34A);

                else if (st == 'CANCELLED') stColor = const Color(0xFFDC2626);

                else if (st == 'PENDING') stColor = const Color(0xFFF59E0B);



                return DataRow(

                  cells: [

                    DataCell(Text('${r['id']}', style: const TextStyle(fontSize: 11))),

                    DataCell(Text(r['date'] ?? '—', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 11))),

                    DataCell(Text('P${r['period_number'] ?? "—"}', style: const TextStyle(fontSize: 11))),

                    DataCell(Text(r['class_name'] ?? '—', style: const TextStyle(fontSize: 11))),

                    DataCell(Text(r['subject_name'] ?? '—', style: const TextStyle(fontSize: 11))),

                    DataCell(Text(r['original_faculty_name'] ?? '—', style: const TextStyle(fontSize: 11))),

                    DataCell(Text(r['substitute_faculty_name'] ?? '—', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold))),

                    DataCell(Container(

                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),

                      decoration: BoxDecoration(

                        color: stColor.withValues(alpha: 0.1),

                        borderRadius: BorderRadius.circular(4),

                      ),

                      child: Text(

                        st,

                        style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: stColor),

                      ),

                    )),

                    DataCell(Text(r['reason'] ?? '—', style: const TextStyle(fontSize: 11))),

                  ],

                );

              }).toList(),

            ),

          ),

        ],

      ],

    );

  }



  Widget _buildSmallKpiCard(String label, String value, IconData icon, Color valColor, AppColors colors, double width) {

    return Container(

      width: width,

      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 10),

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

              Icon(icon, size: 14, color: valColor),

              const SizedBox(width: 4),

              Expanded(

                child: Text(

                  label,

                  style: TextStyle(fontSize: 11, color: colors.textSecondary),

                  overflow: TextOverflow.ellipsis,

                ),

              ),

            ],

          ),

          const SizedBox(height: 4),

          Text(

            value,

            style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: valColor),

          ),

        ],

      ),

    );

  }



}

