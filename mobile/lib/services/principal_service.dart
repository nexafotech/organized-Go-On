import 'dart:async';
import 'package:flutter/foundation.dart';
import '../core/config/api_config.dart';
import '../core/network/api_client.dart';
import '../models/hod_models.dart';
import '../models/principal_models.dart';

class PrincipalService extends ChangeNotifier {
  final ApiClient _apiClient;

  bool _isLoading = false;
  String? _errorMessage;

  PrincipalDashboardData? _dashboardData;
  List<PrincipalDepartmentItem> _departments = [];
  PrincipalAttendanceSummary? _attendanceSummary;
  List<CollegeAnnouncementModel> _announcements = [];
  List<SupportTicketModel> _tickets = [];
  List<Map<String, dynamic>> _notifications = [];
  List<PrincipalAuditLogModel> _auditLogs = [];
  PrincipalPreferenceModel? _preferences;

  int _unreadNotifications = 0;
  int? _totalNotifications;
  int _notifRequestSeq = 0;
  int _openTicketsCount = 0;

  PrincipalService({ApiClient? apiClient}) : _apiClient = apiClient ?? ApiClient();

  bool get isLoading => _isLoading;
  String? get errorMessage => _errorMessage;
  PrincipalDashboardData? get dashboardData => _dashboardData;
  List<PrincipalDepartmentItem> get departments => _departments;
  PrincipalAttendanceSummary? get attendanceSummary => _attendanceSummary;
  List<CollegeAnnouncementModel> get announcements => _announcements;
  List<SupportTicketModel> get tickets => _tickets;
  List<Map<String, dynamic>> get notifications => _notifications;
  List<PrincipalAuditLogModel> get auditLogs => _auditLogs;
  PrincipalPreferenceModel? get preferences => _preferences;

  int get unreadNotifications => _unreadNotifications;
  int? get totalNotifications => _totalNotifications;

  static int? readTotalNotifications(PrincipalService? service) {
    if (service == null) return null;
    try {
      return service.totalNotifications;
    } catch (_) {
      return null;
    }
  }
  int get openTicketsCount => _openTicketsCount;

  void clearError() {
    _errorMessage = null;
    notifyListeners();
  }

  // 1. Dashboard Overview
  Future<PrincipalDashboardData?> fetchDashboard() async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final res = await _apiClient.get('/api/v1/principal/dashboard');
      if (res != null) {
        _dashboardData = PrincipalDashboardData.fromJson(Map<String, dynamic>.from(res as Map));
        _unreadNotifications = _dashboardData!.metrics.unreadNotificationsCount;
        _openTicketsCount = _dashboardData!.metrics.openTicketsCount;
      }
      _isLoading = false;
      notifyListeners();
      return _dashboardData;
    } catch (e) {
      _isLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }

  // 2. Department Oversight
  Future<List<PrincipalDepartmentItem>> fetchDepartments() async {
    _isLoading = true;
    notifyListeners();

    try {
      final res = await _apiClient.get('/api/v1/principal/departments');
      if (res != null) {
        _departments = (res as List<dynamic>)
            .map((e) => PrincipalDepartmentItem.fromJson(Map<String, dynamic>.from(e as Map)))
            .toList();
      }
      _isLoading = false;
      notifyListeners();
      return _departments;
    } catch (e) {
      _isLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return [];
    }
  }

  Future<Map<String, dynamic>?> fetchDepartmentDetail(String deptName) async {
    _isLoading = true;
    notifyListeners();

    try {
      final res = await _apiClient.get('/api/v1/principal/departments/${Uri.encodeComponent(deptName)}');
      _isLoading = false;
      notifyListeners();
      if (res != null) {
        return Map<String, dynamic>.from(res as Map);
      }
      return null;
    } catch (e) {
      _isLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }

  // 3. Attendance & Academic Monitoring
  Future<PrincipalAttendanceSummary?> fetchAttendanceMonitoring({
    String? date,
    String? department,
    String? year,
    int? classId,
    String? status,
    String? search,
    double? threshold,
  }) async {
    _isLoading = true;
    notifyListeners();

    try {
      final queryParams = <String, String>{};
      if (date != null && date.isNotEmpty) queryParams['date_str'] = date;
      if (department != null && department.isNotEmpty && department != 'All Departments') queryParams['department'] = department;
      if (year != null && year.isNotEmpty && year != 'All Years') queryParams['year'] = year;
      if (classId != null && classId > 0) queryParams['class_id'] = classId.toString();
      if (status != null && status.isNotEmpty && status != 'All Statuses') queryParams['status'] = status;
      if (search != null && search.trim().isNotEmpty) queryParams['search'] = search.trim();
      if (threshold != null) queryParams['threshold'] = threshold.toString();
      // Pass shortage_limit=0 so large-campus overview never hides below-threshold students.
      queryParams['shortage_limit'] = '0';

      final uri = Uri.parse('/api/v1/principal/attendance').replace(
        queryParameters: queryParams.isNotEmpty ? queryParams : null,
      );
      final res = await _apiClient.get(uri.toString());
      if (res != null) {
        _attendanceSummary = PrincipalAttendanceSummary.fromJson(Map<String, dynamic>.from(res as Map));
      }
      _isLoading = false;
      notifyListeners();
      return _attendanceSummary;
    } catch (e) {
      _isLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }

  /// Fetch full untruncated student roster for a specific class card when
  /// overview capped per-class student logs on large campuses.
  Future<bool> fetchFullClassAttendanceStudents({
    required int classId,
    String? date,
    String? status,
    String? search,
  }) async {
    final current = _attendanceSummary;
    if (current == null) return false;
    try {
      final queryParams = <String, String>{
        'class_id': classId.toString(),
        'student_limit': '0',
        'shortage_limit': '1',
      };
      if (date != null && date.isNotEmpty) queryParams['date_str'] = date;
      if (status != null && status.isNotEmpty && status != 'All Statuses') queryParams['status'] = status;
      if (search != null && search.trim().isNotEmpty) queryParams['search'] = search.trim();

      final uri = Uri.parse('/api/v1/principal/attendance').replace(queryParameters: queryParams);
      final res = await _apiClient.get(uri.toString());
      if (res is! Map) return false;
      final scoped = PrincipalAttendanceSummary.fromJson(Map<String, dynamic>.from(res));
      final updatedClass = scoped.classes.where((c) => c.classId == classId).firstOrNull;
      if (updatedClass == null) return false;

      ClassAttendanceItem replaceItem(ClassAttendanceItem old) {
        if (old.classId != classId) return old;
        return old.copyWith(
          students: updatedClass.students,
          studentsTotal: updatedClass.studentsTotal,
          studentsTruncated: false,
        );
      }

      final nextClasses = current.classes.map(replaceItem).toList();
      final nextGroups = current.departmentGroups
          .map((g) => DepartmentAttendanceGroup(
                department: g.department,
                hodName: g.hodName,
                totalEnrolled: g.totalEnrolled,
                sessionsCount: g.sessionsCount,
                presentCount: g.presentCount,
                absentCount: g.absentCount,
                unmarkedCount: g.unmarkedCount,
                attendanceRate: g.attendanceRate,
                classes: g.classes.map(replaceItem).toList(),
              ))
          .toList();

      _attendanceSummary = current.copyWith(
        classes: nextClasses,
        departmentGroups: nextGroups,
      );
      notifyListeners();
      return true;
    } catch (e) {
      _errorMessage = e.toString();
      return false;
    }
  }

  // 5. Reports & Exports
  Future<List<int>?> downloadReportBytes({
    required String type, // 'attendance' or 'departments'
    required String format, // 'excel' or 'pdf'
    String? date,
    String? department,
    String? year,
    int? classId,
    String? status,
    String? search,
  }) async {
    try {
      final queryParams = <String, String>{};
      if (date != null && date.isNotEmpty) queryParams['date_str'] = date;
      if (department != null && department.isNotEmpty && department != 'All Departments') queryParams['department'] = department;
      if (year != null && year.isNotEmpty && year != 'All Years') queryParams['year'] = year;
      if (classId != null && classId > 0) queryParams['class_id'] = classId.toString();
      if (status != null && status.isNotEmpty && status != 'All Statuses') queryParams['status'] = status;
      if (search != null && search.trim().isNotEmpty) queryParams['search'] = search.trim();

      final uri = Uri.parse('/api/v1/principal/reports/$type/$format').replace(
        queryParameters: queryParams.isNotEmpty ? queryParams : null,
      );
      return await _apiClient.getBytes(uri.toString());
    } catch (e) {
      _errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }

  Future<Map<String, dynamic>?> fetchReportOptions() async {
    try {
      final res = await _apiClient.get('/api/v1/principal/reports/options');
      if (res != null) {
        return Map<String, dynamic>.from(res as Map);
      }
      return null;
    } catch (e) {
      _errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }

  Future<Map<String, dynamic>?> fetchCustomReportPreview({
    required String fromDate,
    required String toDate,
    String? department,
    String? year,
    int? classId,
    String? status,
    String? search,
  }) async {
    try {
      final queryParams = <String, String>{
        'from_date': fromDate,
        'to_date': toDate,
      };
      if (department != null && department.isNotEmpty && department != 'All Departments') {
        queryParams['department'] = department;
      }
      if (year != null && year.isNotEmpty && year != 'All Years') {
        queryParams['year'] = year;
      }
      if (classId != null && classId > 0) {
        queryParams['class_id'] = classId.toString();
      }
      if (status != null && status.isNotEmpty && status != 'All Statuses') {
        queryParams['status'] = status;
      }
      if (search != null && search.trim().isNotEmpty) {
        queryParams['search'] = search.trim();
      }

      final uri = Uri.parse('/api/v1/principal/reports/custom/preview').replace(
        queryParameters: queryParams,
      );
      final res = await _apiClient.get(uri.toString());
      if (res != null) {
        return Map<String, dynamic>.from(res as Map);
      }
      return null;
    } catch (e) {
      _errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }

  Future<List<int>?> downloadCustomReportBytes({
    required String format,
    required String fromDate,
    required String toDate,
    String? department,
    String? year,
    int? classId,
    String? status,
    String? search,
  }) async {
    try {
      final queryParams = <String, String>{
        'from_date': fromDate,
        'to_date': toDate,
      };
      if (department != null && department.isNotEmpty && department != 'All Departments') {
        queryParams['department'] = department;
      }
      if (year != null && year.isNotEmpty && year != 'All Years') {
        queryParams['year'] = year;
      }
      if (classId != null && classId > 0) {
        queryParams['class_id'] = classId.toString();
      }
      if (status != null && status.isNotEmpty && status != 'All Statuses') {
        queryParams['status'] = status;
      }
      if (search != null && search.trim().isNotEmpty) {
        queryParams['search'] = search.trim();
      }

      final uri = Uri.parse('/api/v1/principal/reports/custom/' + format).replace(
        queryParameters: queryParams,
      );
      return await _apiClient.getBytes(uri.toString());
    } catch (e) {
      _errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }

  // 6. Communications & Announcements
  Future<List<CollegeAnnouncementModel>> fetchCommunications() async {
    _isLoading = true;
    notifyListeners();

    try {
      final res = await _apiClient.get('/api/v1/principal/communications');
      if (res != null) {
        _announcements = (res as List<dynamic>)
            .map((e) => CollegeAnnouncementModel.fromJson(Map<String, dynamic>.from(e as Map)))
            .toList();
      }
      _isLoading = false;
      notifyListeners();
      return _announcements;
    } catch (e) {
      _isLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return [];
    }
  }

  Future<bool> createAnnouncement({
    required String title,
    required String content,
    String priority = 'NORMAL',
    String targetAudience = 'ALL',
  }) async {
    _isLoading = true;
    notifyListeners();

    try {
      await _apiClient.post(
        '/api/v1/principal/communications',
        body: {
          'title': title,
          'content': content,
          'priority': priority,
          'target_audience': targetAudience,
        },
      );
      _isLoading = false;
      await fetchCommunications();
      notifyListeners();
      return true;
    } catch (e) {
      _isLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return false;
    }
  }

  // 7. Support & Helpdesk Tickets (Two-way communication to Super Admin)
  Future<List<SupportTicketModel>> fetchSupportTickets({String? status}) async {
    _isLoading = true;
    notifyListeners();

    try {
      final uri = Uri.parse('/api/v1/principal/support-tickets').replace(
        queryParameters: status != null ? {'status': status} : null,
      );
      final res = await _apiClient.get(uri.toString());
      if (res != null) {
        _tickets = (res as List<dynamic>)
            .map((e) => SupportTicketModel.fromJson(Map<String, dynamic>.from(e as Map)))
            .toList();
        _openTicketsCount = _tickets.where((t) => !['RESOLVED', 'CLOSED'].contains(t.status)).length;
      }
      _isLoading = false;
      notifyListeners();
      return _tickets;
    } catch (e) {
      _isLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return [];
    }
  }

  Future<SupportTicketDetailModel?> fetchTicketDetail(int ticketId) async {
    _isLoading = true;
    notifyListeners();

    try {
      final res = await _apiClient.get('/api/v1/principal/support-tickets/$ticketId');
      _isLoading = false;
      notifyListeners();
      if (res != null) {
        return SupportTicketDetailModel.fromJson(Map<String, dynamic>.from(res as Map));
      }
      return null;
    } catch (e) {
      _isLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }

  Future<String?> createSupportTicket({
    required String title,
    required String description,
    String category = 'General Query',
    String priority = 'NORMAL',
  }) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final res = await _apiClient.post(
        '/api/v1/principal/support-tickets',
        body: {
          'title': title,
          'description': description,
          'category': category,
          'priority': priority,
        },
      );
      _isLoading = false;
      await fetchSupportTickets();
      await fetchDashboard();
      if (res != null && res['ticket_number'] != null) {
        return res['ticket_number'] as String?;
      }
      return 'SUCCESS';
    } catch (e) {
      _isLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }

  Future<bool> replyTicket(int ticketId, String message) async {
    _isLoading = true;
    notifyListeners();

    try {
      await _apiClient.post(
        '/api/v1/principal/support-tickets/$ticketId/reply',
        body: {'message': message},
      );
      _isLoading = false;
      await fetchSupportTickets();
      notifyListeners();
      return true;
    } catch (e) {
      _isLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return false;
    }
  }

  Future<bool> closeTicket(int ticketId) async {
    _isLoading = true;
    notifyListeners();

    try {
      await _apiClient.post(
        '/api/v1/principal/support-tickets/$ticketId/close',
      );
      _isLoading = false;
      await fetchSupportTickets();
      notifyListeners();
      return true;
    } catch (e) {
      _isLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return false;
    }
  }

  // 8. Notifications
  Future<List<Map<String, dynamic>>> fetchNotifications() async {
    final int reqSeq = ++_notifRequestSeq;
    try {
      final results = await Future.wait<dynamic>([
        _apiClient.get('/api/v1/principal/notifications'),
        _apiClient.get('/api/v1/notifications/unread-count').catchError((_) => null),
      ]);
      if (reqSeq != _notifRequestSeq) return _notifications;
      final res = results[0];
      final countsRes = results[1];
      if (res != null) {
        _notifications = (res as List<dynamic>)
            .map((e) => Map<String, dynamic>.from(e as Map))
            .toList();
      }
      if (countsRes is Map && countsRes['unread_count'] is num) {
        _unreadNotifications = (countsRes['unread_count'] as num).toInt();
        if (countsRes['total_count'] is num) {
          _totalNotifications = (countsRes['total_count'] as num).toInt();
        }
      } else {
        _unreadNotifications = _notifications.where((n) => n['is_read'] == false).length;
        if (_notifications.length < 50) {
          _totalNotifications = _notifications.length;
        }
      }
      notifyListeners();
      return _notifications;
    } catch (e) {
      return [];
    }
  }

  Future<bool> markNotificationRead(int notifId) async {
    final idx = _notifications.indexWhere((n) => n['id'] == notifId);
    final bool wasUnread = idx != -1 && _notifications[idx]['is_read'] != true;
    final prevUnread = _unreadNotifications;
    if (wasUnread) {
      _notifications[idx]['is_read'] = true;
      if (_unreadNotifications > 0) _unreadNotifications--;
      notifyListeners();
    }
    try {
      final res = await _apiClient.post('/api/v1/principal/notifications/$notifId/read');
      if (res is Map && res['unread_count'] is num) {
        _unreadNotifications = (res['unread_count'] as num).toInt();
        if (res['total_count'] is num) {
          _totalNotifications = (res['total_count'] as num).toInt();
        }
        notifyListeners();
      }
      return true;
    } catch (e) {
      if (wasUnread && idx != -1) {
        _notifications[idx]['is_read'] = false;
        _unreadNotifications = prevUnread;
        notifyListeners();
      }
      return false;
    }
  }

  Future<bool> markAllNotificationsRead() async {
    final prevReadStates = _notifications.map((n) => n['is_read']).toList();
    final prevUnread = _unreadNotifications;
    for (final n in _notifications) {
      n['is_read'] = true;
    }
    _unreadNotifications = 0;
    notifyListeners();
    try {
      final res = await _apiClient.post('/api/v1/principal/notifications/read-all');
      if (res is Map && res['unread_count'] is num) {
        _unreadNotifications = (res['unread_count'] as num).toInt();
        if (res['total_count'] is num) {
          _totalNotifications = (res['total_count'] as num).toInt();
        }
        notifyListeners();
      }
      return true;
    } catch (e) {
      for (int i = 0; i < _notifications.length && i < prevReadStates.length; i++) {
        _notifications[i]['is_read'] = prevReadStates[i];
      }
      _unreadNotifications = prevUnread;
      notifyListeners();
      return false;
    }
  }

  Future<bool> deleteNotification(int notifId) async {
    try {
      final res = await _apiClient.delete('/api/v1/principal/notifications/$notifId');
      _notifications.removeWhere((n) => n['id'] == notifId);
      if (res is Map && res['unread_count'] is num) {
        _unreadNotifications = (res['unread_count'] as num).toInt();
        if (res['total_count'] is num) {
          _totalNotifications = (res['total_count'] as num).toInt();
        }
      } else {
        _unreadNotifications =
            _notifications.where((n) => n['is_read'] == false).length;
        if (_totalNotifications != null && _totalNotifications! > 0) {
          _totalNotifications = _totalNotifications! - 1;
        }
      }
      notifyListeners();
      return true;
    } catch (e) {
      return false;
    }
  }

  // 9. Activity & Audit Logs
  Future<List<PrincipalAuditLogModel>> fetchAuditLogs() async {
    try {
      final res = await _apiClient.get('/api/v1/principal/audit-logs');
      if (res != null) {
        _auditLogs = (res as List<dynamic>)
            .map((e) => PrincipalAuditLogModel.fromJson(Map<String, dynamic>.from(e as Map)))
            .toList();
      }
      notifyListeners();
      return _auditLogs;
    } catch (e) {
      return [];
    }
  }

  // 10. Preferences
  Future<PrincipalPreferenceModel?> fetchPreferences() async {
    try {
      final res = await _apiClient.get('/api/v1/principal/preferences');
      if (res != null) {
        _preferences = PrincipalPreferenceModel.fromJson(Map<String, dynamic>.from(res as Map));
      }
      notifyListeners();
      return _preferences;
    } catch (e) {
      return null;
    }
  }

  Future<bool> updatePreferences({
    bool? emailAlerts,
    bool? dailyDigest,
    int? shortageThreshold,
    String? theme,
  }) async {
    try {
      final body = <String, dynamic>{
        if (emailAlerts != null) 'email_alerts': emailAlerts,
        if (dailyDigest != null) 'daily_digest': dailyDigest,
        if (shortageThreshold != null) 'shortage_threshold': shortageThreshold,
        if (theme != null) 'theme': theme,
      };
      await _apiClient.put('/api/v1/principal/preferences', body: body);
      await fetchPreferences();
      return true;
    } catch (e) {
      return false;
    }
  }

  // 11. Principal Profile & Account Self-Service
  Future<Map<String, dynamic>?> fetchProfile() async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final res = await _apiClient.get(ApiConfig.principalProfile);
      _isLoading = false;
      notifyListeners();
      if (res != null) {
        return Map<String, dynamic>.from(res as Map);
      }
      return null;
    } catch (e) {
      _isLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }

  Future<bool> updateProfile({
    String? fullName,
    String? email,
    String? phone,
    String? avatarId,
  }) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    final body = <String, dynamic>{
      if (fullName != null && fullName.trim().isNotEmpty) 'full_name': fullName.trim(),
      if (email != null) 'email': email.trim(),
      if (phone != null) 'phone': phone.trim(),
      if (avatarId != null && avatarId.trim().isNotEmpty) 'avatar_id': avatarId.trim(),
    };

    try {
      await _apiClient.patch(ApiConfig.principalProfile, body: body);
      _isLoading = false;
      notifyListeners();
      return true;
    } catch (e) {
      _isLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return false;
    }
  }
}
