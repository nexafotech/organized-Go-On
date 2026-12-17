import '../widgets/common/notification_toast.dart';
import 'dart:async';
import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/widgets.dart';
import '../core/network/api_client.dart';
import '../core/notifications/web_push_bridge.dart';
import 'hod_service.dart';
import 'principal_service.dart';
import 'faculty_service.dart';
import 'student_service.dart';
import 'admin_service.dart';
import 'notification_service.dart';
import 'auth_service.dart';

/// Centralized Cross-Session Data Synchronization Service for Go-On.
/// Ensures that updates made in one admin panel (Super Admin, Principal, HOD, Faculty)
/// propagate quickly and reliably to all other connected panels without requiring manual page refreshes.
class SyncService extends ChangeNotifier with WidgetsBindingObserver {
  static final SyncService _instance = SyncService._internal();
  factory SyncService() => _instance;
  SyncService._internal();

  final ApiClient _apiClient = ApiClient();
  Timer? _pollTimer;
  int _lastVersion = 0;
  String? _bootId;
  bool _hasBaseline = false;
  bool _isSyncing = false;
  bool _hasStarted = false;

  HodService? _hodService;
  PrincipalService? _principalService;
  FacultyService? _facultyService;
  StudentService? _studentService;
  AdminService? _adminService;
  NotificationService? _notificationService;
  AuthService? _authService;

  int get lastVersion => _lastVersion;
  bool get isSyncing => _isSyncing;

  String get _currentRole =>
      (_authService?.currentUser?.role ?? '').trim().toUpperCase();
  bool get _isAuthKnownAndUnauthenticated =>
      _authService != null && !_authService!.isAuthenticated;
  AdminService? get _scopedAdminService =>
      (_authService == null || _currentRole == 'ADMIN') ? _adminService : null;
  HodService? get _scopedHodService =>
      (_authService == null || _currentRole == 'HOD') ? _hodService : null;
  PrincipalService? get _scopedPrincipalService =>
      (_authService == null || _currentRole == 'PRINCIPAL')
          ? _principalService
          : null;
  FacultyService? get _scopedFacultyService =>
      (_authService == null || _currentRole == 'FACULTY')
          ? _facultyService
          : null;
  StudentService? get _scopedStudentService =>
      (_authService == null || _currentRole == 'STUDENT')
          ? _studentService
          : null;
  FacultyService? get _scopedAdvisorService =>
      (_authService == null ||
              (_currentRole == 'FACULTY' &&
                  (_authService!.currentUser?.isClassAdvisor ?? false)))
          ? _facultyService
          : null;

  /// Attaches references to role-based services to trigger targeted data refreshes
  void attachServices({
    AuthService? authService,
    HodService? hodService,
    PrincipalService? principalService,
    FacultyService? facultyService,
    StudentService? studentService,
    AdminService? adminService,
    NotificationService? notificationService,
  }) {
    if (authService != null) _authService = authService;
    if (hodService != null) _hodService = hodService;
    if (principalService != null) _principalService = principalService;
    if (facultyService != null) _facultyService = facultyService;
    if (studentService != null) _studentService = studentService;
    if (adminService != null) _adminService = adminService;
    if (notificationService != null) _notificationService = notificationService;
  }

  /// Starts the synchronization heartbeat
  void start({
    AuthService? authService,
    HodService? hodService,
    PrincipalService? principalService,
    FacultyService? facultyService,
    StudentService? studentService,
    AdminService? adminService,
    NotificationService? notificationService,
  }) {
    attachServices(
      authService: authService,
      hodService: hodService,
      principalService: principalService,
      facultyService: facultyService,
      studentService: studentService,
      adminService: adminService,
      notificationService: notificationService,
    );

    if (_hasStarted) return;
    _hasStarted = true;
    WidgetsBinding.instance.addObserver(this);

    _authService?.removeListener(_onAuthChanged);
    _authService?.addListener(_onAuthChanged);

    if (!_isAuthKnownAndUnauthenticated) {
      syncNow();
      _startPollingTimer();
    }
  }

  void _onAuthChanged() {
    if (_isAuthKnownAndUnauthenticated) {
      _pollTimer?.cancel();
      _pollTimer = null;
      _hasBaseline = false;
      _lastVersion = 0;
      _bootId = null;
      _notificationService?.stopInAppPolling();
    } else if (_hasStarted) {
      syncNow();
      _startPollingTimer();
    }
  }

  void _startPollingTimer() {
    if (_pollTimer?.isActive ?? false) return;
    _pollTimer?.cancel();
    _pollTimer = Timer.periodic(const Duration(milliseconds: 2000), (_) {
      syncNow();
    });
  }

  /// Stops synchronization
  void stop() {
    _authService?.removeListener(_onAuthChanged);
    _pollTimer?.cancel();
    _pollTimer = null;
    if (_hasStarted) {
      WidgetsBinding.instance.removeObserver(this);
    }
    _hasStarted = false;
    _hasBaseline = false;
    _lastVersion = 0;
    _bootId = null;
  }

  void _refreshActiveRoleSnapshot() {
    if (_isAuthKnownAndUnauthenticated) return;
    _scopedHodService?.fetchDashboard();
    _scopedHodService?.fetchTodayAbsentees();
    _scopedHodService?.fetchStudents();
    _scopedHodService?.fetchFaculty();
    _scopedHodService?.fetchSubstitutions();
    _scopedHodService?.fetchSupportTickets();
    _scopedHodService?.fetchDepartmentMessages();
    _scopedHodService?.fetchNotifications();
    _scopedPrincipalService?.fetchDashboard();
    _scopedPrincipalService?.fetchDepartments();
    _scopedPrincipalService?.fetchAttendanceMonitoring();
    _scopedPrincipalService?.fetchCommunications();
    _scopedPrincipalService?.fetchSupportTickets();
    _scopedPrincipalService?.fetchNotifications();
    _scopedFacultyService?.loadDashboardData();
    _scopedFacultyService?.fetchSchedule();
    _scopedAdvisorService?.fetchClassAdvisorTimetable();
    _scopedStudentService?.loadDashboardData();
    _scopedStudentService?.fetchAttendanceReport();
    _scopedAdminService?.fetchSummary();
    _scopedAdminService?.fetchStudents();
    _scopedAdminService?.fetchClasses();
    _scopedAdminService?.fetchEligibleFaculty();
    _notificationService?.pollInAppNow();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      // Reconnected or resumed from background: catch up immediately and ensure FCM token is registered
      syncNow();
      if (!_isAuthKnownAndUnauthenticated) {
        _notificationService?.syncOnAppResumed(
          _apiClient,
          user: _authService?.currentUser,
        );
      }
    }
  }

  /// Performs an instant synchronization check against the backend
  Future<void> syncNow() async {
    if (_isSyncing) return;
    if (_isAuthKnownAndUnauthenticated) return;
    _isSyncing = true;

    try {
      final res = await _apiClient.get('/api/v1/sync/status?last_version=$_lastVersion');
      if (res is Map<String, dynamic>) {
        final remoteBootId = res['boot_id']?.toString();
        final globalVer = res['global_version'] as int? ?? _lastVersion;
        final events = res['events'] as List<dynamic>? ?? [];

        if (!_hasBaseline) {
          // Baseline on initial handshake: initState already fetched fresh data.
          _hasBaseline = true;
          _lastVersion = globalVer;
          _bootId = remoteBootId;
          return;
        }

        final bootChanged = remoteBootId != null &&
            remoteBootId.isNotEmpty &&
            _bootId != null &&
            remoteBootId != _bootId;
        final versionRegressed = globalVer < _lastVersion;
        if (remoteBootId != null && remoteBootId.isNotEmpty) {
          _bootId = remoteBootId;
        }

        if (bootChanged || versionRegressed) {
          _lastVersion = globalVer;
          _notificationService?.syncOnAppResumed(
            _apiClient,
            user: _authService?.currentUser,
            forceTokenSync: true,
          );
          _refreshActiveRoleSnapshot();
          notifyListeners();
          return;
        }

        if (events.isNotEmpty) {
          final seenEntities = <String>{};
          for (final rawEvt in events) {
            if (rawEvt is Map<String, dynamic>) {
              final entity = (rawEvt['entity'] as String? ?? '').toLowerCase();
              if (entity == 'support_tickets' || seenEntities.add(entity)) {
                _dispatchSyncEvent(rawEvt);
              }
            }
          }
        }
        _lastVersion = globalVer;
      }
    } catch (e) {
      // Silently catch transient network connectivity issues
    } finally {
      _isSyncing = false;
    }
  }

  /// Dispatches targeted service refreshes based on the mutated entity
  void _dispatchSyncEvent(Map<String, dynamic> evt) {
    if (_isAuthKnownAndUnauthenticated) return;
    final entity = (evt['entity'] as String? ?? '').toLowerCase();
    final action = evt['action'] as String? ?? '';
    debugPrint('[SyncService] Processing mutation event: $entity.$action (v${evt['id']})');

    switch (entity) {
      case 'substitutions':
        _scopedHodService?.fetchSubstitutions();
        _scopedHodService?.fetchTodayAbsentees();
        _scopedHodService?.fetchDashboard();
        _scopedFacultyService?.fetchSchedule();
        _scopedFacultyService?.loadDashboardData();
        _scopedAdvisorService?.fetchClassAdvisorTimetable();
        _scopedStudentService?.fetchTimetable();
        _scopedPrincipalService?.fetchDashboard();
        break;

      case 'attendance':
        _scopedHodService?.fetchDashboard();
        _scopedHodService?.fetchTodayAbsentees();
        _scopedPrincipalService?.fetchDashboard();
        _scopedPrincipalService?.fetchDepartments();
        _scopedPrincipalService?.fetchAttendanceMonitoring();
        _scopedFacultyService?.loadDashboardData();
        _scopedAdvisorService?.fetchClassAdvisorTimetable();
        _scopedStudentService?.loadDashboardData();
        _scopedStudentService?.fetchAttendanceReport();
        break;

      case 'timetable':
        _scopedHodService?.fetchTimetableEntries();
        _scopedHodService?.fetchDashboard();
        _scopedFacultyService?.fetchSchedule();
        _scopedFacultyService?.loadDashboardData();
        _scopedAdvisorService?.fetchClassAdvisorTimetable();
        _scopedStudentService?.fetchTimetable();
        _scopedStudentService?.loadDashboardData();
        break;

      case 'students':
        _scopedHodService?.fetchStudents();
        _scopedHodService?.fetchDashboard();
        _scopedPrincipalService?.fetchDashboard();
        _scopedPrincipalService?.fetchDepartments();
        _scopedStudentService?.loadDashboardData();
        _scopedAdminService?.fetchSummary();
        _scopedAdminService?.fetchStudents();
        break;

      case 'faculty':
        _scopedHodService?.fetchFaculty();
        _scopedHodService?.fetchDashboard();
        _scopedPrincipalService?.fetchDashboard();
        _scopedPrincipalService?.fetchDepartments();
        _scopedFacultyService?.loadDashboardData();
        _scopedAdminService?.fetchEligibleFaculty();
        _scopedAdminService?.fetchClasses();
        break;

      case 'support_tickets':
        _scopedHodService?.fetchSupportTickets();
        _scopedPrincipalService?.fetchSupportTickets();
        final action = (evt['action'] as String?)?.toUpperCase();
        if (action == 'REPLY' || action == 'CREATE') {
          final title = evt['ticket_title'] ?? evt['title'] ?? 'Support Message';
          final msg = evt['message'] ?? evt['body'] ?? '';
          final sender = evt['sender_name'] ?? 'Super Admin';
          final ticketId = int.tryParse(evt['ticket_id']?.toString() ?? evt['entity_id']?.toString() ?? '');
          if (kIsWeb) {
            if (msg.toString().isNotEmpty) {
              WebPushBridge.showSystemNotification(
                title: title.toString(),
                body: msg.toString(),
                tag: 'goon-ticket-${ticketId ?? DateTime.now().millisecondsSinceEpoch}',
                route: 'support_tickets',
                data: {
                  'route': 'support_tickets',
                  if (ticketId != null) 'ticket_id': ticketId,
                },
              ).then((webRes) {
                if (webRes['shown'] != true) {
                  final ctx = NotificationService().navigatorKey?.currentContext;
                  if (ctx != null && ctx.mounted) {
                    NotificationToast.showInAppMessagePopup(
                      ctx,
                      overlay: NotificationService().navigatorKey?.currentState?.overlay,
                      senderName: sender.toString(),
                      title: title.toString(),
                      message: msg.toString(),
                      onOpen: () {
                        if (ticketId != null) {
                          NotificationService().navigateForData({
                            'route': 'support_tickets',
                            'ticket_id': ticketId,
                          });
                        }
                      },
                    );
                  }
                }
              });
            }
          } else {
            final ctx = NotificationService().navigatorKey?.currentContext;
            if (ctx != null && msg.toString().isNotEmpty) {
              NotificationToast.showInAppMessagePopup(
                ctx,
                overlay: NotificationService().navigatorKey?.currentState?.overlay,
                senderName: sender.toString(),
                title: title.toString(),
                message: msg.toString(),
                onOpen: () {
                  if (ticketId != null) {
                    NotificationService().navigateForData({
                      'route': 'support_tickets',
                      'ticket_id': ticketId,
                    });
                  }
                },
              );
            }
          }
        }
        break;

      case 'classes':
        _scopedHodService?.fetchDashboard();
        _scopedHodService?.fetchClasses();
        _scopedPrincipalService?.fetchDashboard();
        _scopedPrincipalService?.fetchDepartments();
        _scopedHodService?.fetchTimetableEntries();
        _scopedFacultyService?.loadDashboardData();
        _scopedStudentService?.loadDashboardData();
        _scopedAdminService?.fetchClasses();
        break;

      case 'subjects':
        _scopedHodService?.fetchDashboard();
        _scopedPrincipalService?.fetchDashboard();
        _scopedHodService?.fetchTimetableEntries();
        _scopedFacultyService?.fetchSchedule();
        _scopedStudentService?.loadDashboardData();
        break;

      case 'periods':
        _scopedHodService?.fetchDashboard();
        _scopedPrincipalService?.fetchDashboard();
        _scopedHodService?.fetchTimetableEntries();
        _scopedFacultyService?.fetchSchedule();
        _scopedAdvisorService?.fetchClassAdvisorTimetable();
        _scopedStudentService?.fetchTimetable();
        break;

      case 'policies':
      case 'attendance_policy':
        _scopedHodService?.fetchDashboard();
        _scopedPrincipalService?.fetchDashboard();
        _scopedStudentService?.loadDashboardData();
        _scopedStudentService?.fetchAttendanceReport();
        break;

      case 'departments':
        _scopedPrincipalService?.fetchDashboard();
        _scopedPrincipalService?.fetchDepartments();
        _scopedHodService?.fetchDashboard();
        break;

      case 'class_advisors':
        _scopedAdvisorService?.fetchClassAdvisorTimetable();
        _scopedFacultyService?.loadDashboardData();
        _scopedHodService?.fetchDashboard();
        _scopedAdminService?.fetchClasses();
        break;

      case 'holidays':
        _scopedStudentService?.loadDashboardData();
        _scopedFacultyService?.loadDashboardData();
        _scopedAdvisorService?.fetchClassAdvisorTimetable();
        _scopedHodService?.fetchDashboard();
        _scopedPrincipalService?.fetchDashboard();
        break;

      case 'biometrics':
        _scopedStudentService?.loadDashboardData();
        _scopedHodService?.fetchStudents();
        _scopedHodService?.fetchDashboard();
        _scopedPrincipalService?.fetchDashboard();
        _scopedAdminService?.fetchSummary();
        _scopedAdminService?.fetchStudents();
        break;

      case 'announcements':
        _scopedStudentService?.loadDashboardData();
        _scopedHodService?.fetchDepartmentMessages();
        _scopedHodService?.fetchNotifications();
        _scopedPrincipalService?.fetchCommunications();
        _scopedPrincipalService?.fetchNotifications();
        _notificationService?.pollInAppNow();
        break;

      case 'app_updates':
        _notificationService?.pollInAppNow();
        break;

      case 'notifications':
        _notificationService?.pollInAppNow();
        _scopedHodService?.fetchNotifications();
        _scopedPrincipalService?.fetchNotifications();
        break;
    }
    notifyListeners();
  }
}
