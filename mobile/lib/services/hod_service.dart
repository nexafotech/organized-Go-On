import 'dart:async';
import 'package:flutter/foundation.dart';
import '../core/config/api_config.dart';
import '../core/network/api_client.dart';
import '../models/hod_models.dart';

class HodService extends ChangeNotifier {
  final ApiClient _apiClient;

  // Domain-specific loading states
  bool _isDashboardLoading = false;
  bool _isStudentsLoading = false;
  bool _isFacultyLoading = false;
  bool _isClassesLoading = false;
  bool _isSubstitutionsLoading = false;
  bool _isTicketsLoading = false;
  bool _isProfileLoading = false;
  bool _isAbsenteesLoading = false;

  // Domain-specific error & lifecycle tracking
  bool _hasAttemptedDashboardLoad = false;
  String? _dashboardError;
  int? _dashboardStatusCode;
  String? _errorMessage;
  String? _absenteesError;

  HodDashboardData? _dashboardData;
  List<HodTodayAbsentee> _todayAbsentees = [];
  bool _todayAttendanceRecorded = false;
  List<HodStudentItem> _students = [];
  int _totalStudents = 0;
  List<HodClassItem> _classes = [];
  List<HodFacultyItem> _facultyList = [];
  List<FacultySubstitutionModel> _substitutions = [];
  List<SupportTicketModel> _tickets = [];
  int _unreadNotifications = 0;
  int? _totalNotifications;
  int _notifRequestSeq = 0;

  HodService({ApiClient? apiClient}) : _apiClient = apiClient ?? ApiClient();

  // Aggregate and domain loading getters
  bool get isLoading =>
      _isDashboardLoading ||
      _isStudentsLoading ||
      _isFacultyLoading ||
      _isClassesLoading ||
      _isSubstitutionsLoading ||
      _isTicketsLoading ||
      _isProfileLoading;

  bool get isDashboardLoading => _isDashboardLoading;
  bool get isStudentsLoading => _isStudentsLoading;
  bool get isFacultyLoading => _isFacultyLoading;
  bool get isClassesLoading => _isClassesLoading;
  bool get isSubstitutionsLoading => _isSubstitutionsLoading;
  bool get isTicketsLoading => _isTicketsLoading;
  bool get isProfileLoading => _isProfileLoading;
  bool get isAbsenteesLoading => _isAbsenteesLoading;

  bool get hasAttemptedDashboardLoad => _hasAttemptedDashboardLoad;
  String? get dashboardError => _dashboardError;
  int? get dashboardStatusCode => _dashboardStatusCode;
  String? get errorMessage => _dashboardError ?? _errorMessage;
  String? get absenteesError => _absenteesError;

  HodDashboardData? get dashboardData => _dashboardData;
  List<HodTodayAbsentee> get todayAbsentees =>
      _todayAbsentees.isNotEmpty || _absenteesError != null
          ? _todayAbsentees
          : (_dashboardData?.todayAbsentees ?? const []);
  bool get todayAttendanceRecorded =>
      _todayAttendanceRecorded || (_dashboardData?.todayAttendance.attendanceRecorded ?? false);
  List<HodStudentItem> get students => _students;
  int get totalStudents => _totalStudents;
  List<HodClassItem> get classes => _classes;
  List<HodFacultyItem> get facultyList => _facultyList;
  List<FacultySubstitutionModel> get substitutions => _substitutions;
  List<SupportTicketModel> get tickets => _tickets;
  int get unreadNotifications => _unreadNotifications;
  int? get totalNotifications => _totalNotifications;

  static int? readTotalNotifications(HodService? service) {
    if (service == null) return null;
    try {
      return service.totalNotifications;
    } catch (_) {
      return null;
    }
  }
  HodMyTeachingData? get myTeaching => _dashboardData?.myTeaching;

  void clearError() {
    _dashboardError = null;
    _errorMessage = null;
    _dashboardStatusCode = null;
    notifyListeners();
  }

  // 1. Dashboard Overview with Bounded Transient Retry
  Future<HodDashboardData?> fetchDashboard({int retries = 2}) async {
    _isDashboardLoading = true;
    _dashboardError = null;
    _errorMessage = null;
    _dashboardStatusCode = null;
    notifyListeners();

    int attempt = 0;
    final maxAttempts = retries > 1 ? 1 : retries;
    while (attempt <= maxAttempts) {
      try {
        final res = await _apiClient.get(
          '/api/v1/hod/dashboard',
          timeout: const Duration(seconds: 12),
        );
        if (res != null) {
          _dashboardData = HodDashboardData.fromJson(Map<String, dynamic>.from(res as Map));
          _unreadNotifications = _dashboardData!.metrics.unreadNotificationsCount;
          _todayAbsentees = _dashboardData!.todayAbsentees;
          _todayAttendanceRecorded = _dashboardData!.todayAttendance.attendanceRecorded;
          _absenteesError = null;
        }
        _isDashboardLoading = false;
        _hasAttemptedDashboardLoad = true;
        _dashboardError = null;
        _errorMessage = null;
        notifyListeners();
        return _dashboardData;
      } catch (e) {
        attempt++;
        if (e is ApiException) {
          _dashboardStatusCode = e.statusCode;
        }
        if (attempt < maxAttempts && (e is! ApiException || e.statusCode == 0 || e.statusCode >= 500)) {
          // Bounded backoff for transient glitches
          await Future.delayed(Duration(milliseconds: 250 * (attempt + 1)));
          continue;
        }
        _isDashboardLoading = false;
        _hasAttemptedDashboardLoad = true;
        _dashboardError = e.toString();
        _errorMessage = e.toString();
        notifyListeners();
        return null;
      }
    }
    _isDashboardLoading = false;
    _hasAttemptedDashboardLoad = true;
    notifyListeners();
    return null;
  }

  // 1b. My Teaching
  Future<HodMyTeachingData?> fetchMyTeaching() async {
    try {
      final res = await _apiClient.get('/api/v1/hod/my-teaching');
      if (res != null) {
        final teaching = HodMyTeachingData.fromJson(Map<String, dynamic>.from(res as Map));
        if (_dashboardData != null) {
          _dashboardData = HodDashboardData(
            department: _dashboardData!.department,
            hodName: _dashboardData!.hodName,
            employeeId: _dashboardData!.employeeId,
            metrics: _dashboardData!.metrics,
            todayAttendance: _dashboardData!.todayAttendance,
            unmarkedClassesCount: _dashboardData!.unmarkedClassesCount,
            unmarkedClasses: _dashboardData!.unmarkedClasses,
            facultyAbsencesToday: _dashboardData!.facultyAbsencesToday,
            activeSubstitutionsToday: _dashboardData!.activeSubstitutionsToday,
            ongoingClasses: _dashboardData!.ongoingClasses,
            upcomingClasses: _dashboardData!.upcomingClasses,
            todayClasses: _dashboardData!.todayClasses,
            todayClassesCount: _dashboardData!.todayClassesCount,
            pendingAttendanceCount: _dashboardData!.pendingAttendanceCount,
            hasOngoingClass: _dashboardData!.hasOngoingClass,
            currentIstTime: _dashboardData!.currentIstTime,
            todayAbsentees: _dashboardData!.todayAbsentees,
            todayAbsenteesCount: _dashboardData!.todayAbsenteesCount,
            myTeaching: teaching,
          );
        }
        notifyListeners();
        return teaching;
      }
      return null;
    } catch (_) {
      return null;
    }
  }

  // 1c. Dedicated Today's Absentees Refresh
  Future<List<HodTodayAbsentee>> fetchTodayAbsentees() async {
    _isAbsenteesLoading = true;
    _absenteesError = null;
    notifyListeners();
    try {
      final res = await _apiClient.get(
        '/api/v1/hod/absentees/today',
        timeout: const Duration(seconds: 10),
      );
      if (res != null) {
        final data = Map<String, dynamic>.from(res as Map);
        _todayAttendanceRecorded = data['attendance_recorded'] as bool? ??
            ((data['total_marked'] as int? ?? 0) > 0);
        _todayAbsentees = (data['absentees'] as List<dynamic>?)
                ?.map((e) => HodTodayAbsentee.fromJson(Map<String, dynamic>.from(e as Map)))
                .toList() ??
            [];
      }
      _isAbsenteesLoading = false;
      _absenteesError = null;
      notifyListeners();
      return _todayAbsentees;
    } catch (e) {
      _isAbsenteesLoading = false;
      _absenteesError = e.toString();
      notifyListeners();
      return _todayAbsentees;
    }
  }

  // 2. Students & Classes
  void clearStudents() {
    _students = [];
    _totalStudents = 0;
    notifyListeners();
  }

  int _studentsRequestId = 0;

  Future<List<HodStudentItem>> fetchStudents({
    int? classId,
    String? search,
    String? semester,
    bool shortageOnly = false,
    int page = 1,
    int pageSize = 500,
  }) async {
    final requestId = ++_studentsRequestId;
    _isStudentsLoading = true;
    notifyListeners();

    try {
      final queryParams = <String, String>{
        'page': page.toString(),
        'page_size': pageSize.toString(),
        if (shortageOnly) 'shortage_only': 'true',
        if (classId != null) 'class_id': classId.toString(),
        if (search != null && search.trim().isNotEmpty) 'search': search.trim(),
        if (semester != null && semester.isNotEmpty) 'semester': semester,
      };

      final uri = Uri.parse('/api/v1/hod/students').replace(queryParameters: queryParams);
      final res = await _apiClient.get(uri.toString());
      if (requestId != _studentsRequestId) {
        return _students;
      }

      if (res != null && res['items'] != null) {
        final list = (res['items'] as List<dynamic>)
            .map((e) => HodStudentItem.fromJson(Map<String, dynamic>.from(e as Map)))
            .toList();
        _students = list;
        _totalStudents = (res['total'] as int?) ?? list.length;
      }
      _isStudentsLoading = false;
      notifyListeners();
      return _students;
    } catch (e) {
      if (requestId != _studentsRequestId) {
        return _students;
      }
      _isStudentsLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return [];
    }
  }

  Future<List<int>?> downloadStudentsListBytes({
    required String format, // 'excel' or 'pdf'
    int? classId,
    String? search,
    bool shortageOnly = false,
    String? semester,
  }) async {
    try {
      final queryParams = <String>[];
      if (classId != null) queryParams.add('class_id=$classId');
      if (search != null && search.trim().isNotEmpty) queryParams.add('search=${Uri.encodeComponent(search.trim())}');
      if (shortageOnly) queryParams.add('shortage_only=true');
      if (semester != null && semester.isNotEmpty) queryParams.add('semester=${Uri.encodeComponent(semester)}');

      final qStr = queryParams.isNotEmpty ? '?${queryParams.join('&')}' : '';
      final path = '/api/v1/hod/students/export/$format$qStr';
      return await _apiClient.getBytes(path);
    } catch (e) {
      debugPrint('[HodService] downloadStudentsListBytes error: $e');
      return null;
    }
  }

  Future<Map<String, dynamic>?> fetchStudentDetail(int studentId) async {
    try {
      final res = await _apiClient.get('/api/v1/hod/students/$studentId');
      return Map<String, dynamic>.from(res as Map);
    } catch (e) {
      _errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }

  Future<List<HodClassItem>> fetchClasses() async {
    _isClassesLoading = true;
    notifyListeners();
    try {
      final res = await _apiClient.get('/api/v1/hod/classes');
      if (res != null) {
        _classes = (res as List<dynamic>)
            .map((e) => HodClassItem.fromJson(e as Map<String, dynamic>))
            .toList();
      }
      _isClassesLoading = false;
      notifyListeners();
      return _classes;
    } catch (e) {
      _isClassesLoading = false;
      notifyListeners();
      return [];
    }
  }

  // 3. Faculty & Subjects
  Future<List<HodFacultyItem>> fetchFaculty({String? search}) async {
    _isFacultyLoading = true;
    notifyListeners();

    try {
      final queryParams = <String, String>{
        if (search != null && search.isNotEmpty) 'search': search,
      };
      final uri = Uri.parse('/api/v1/hod/faculty').replace(queryParameters: queryParams);
      final res = await _apiClient.get(uri.toString());
      if (res != null) {
        _facultyList = (res as List<dynamic>)
            .map((e) => HodFacultyItem.fromJson(e as Map<String, dynamic>))
            .toList();
      }
      _isFacultyLoading = false;
      notifyListeners();
      return _facultyList;
    } catch (e) {
      _isFacultyLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return [];
    }
  }

  Future<Map<String, dynamic>?> fetchFacultyDetail(int facultyId) async {
    try {
      final res = await _apiClient.get('/api/v1/hod/faculty/$facultyId');
      return Map<String, dynamic>.from(res as Map);
    } catch (e) {
      return null;
    }
  }

  Future<List<Map<String, dynamic>>> fetchSubjects() async {
    try {
      final res = await _apiClient.get('/api/v1/hod/subjects');
      if (res != null) {
        return (res as List<dynamic>).map((e) => Map<String, dynamic>.from(e as Map)).toList();
      }
      return [];
    } catch (e) {
      return [];
    }
  }

  // 4. Timetable Management
  Future<List<Map<String, dynamic>>> fetchTimetable({
    String? dayOfWeek,
    int? classId,
    int? facultyId,
    String? date,
  }) async {
    try {
      final queryParams = <String, String>{
        if (dayOfWeek != null) 'day_of_week': dayOfWeek,
        if (classId != null) 'class_id': classId.toString(),
        if (facultyId != null) 'faculty_id': facultyId.toString(),
        if (date != null) 'date': date,
      };
      final uri = Uri.parse('/api/v1/hod/timetable').replace(queryParameters: queryParams);
      final res = await _apiClient.get(uri.toString());
      if (res != null) {
        return (res as List<dynamic>).map((e) => Map<String, dynamic>.from(e as Map)).toList();
      }
      return [];
    } catch (e) {
      return [];
    }
  }

  Future<List<HodTimetableEntry>> fetchTimetableEntries({
    String? dayOfWeek,
    int? classId,
    int? facultyId,
    String? date,
  }) async {
    final list = await fetchTimetable(
      dayOfWeek: dayOfWeek,
      classId: classId,
      facultyId: facultyId,
      date: date,
    );
    return list.map((m) => HodTimetableEntry.fromJson(m)).toList();
  }

  // 5. Attendance Monitoring
  Future<Map<String, dynamic>?> fetchAttendanceSummary({
    String? date,
    String? startDate,
    String? endDate,
    int? classId,
  }) async {
    try {
      final queryParams = <String, String>{
        if (date != null) 'date': date,
        if (startDate != null) 'start_date': startDate,
        if (endDate != null) 'end_date': endDate,
        if (classId != null) 'class_id': classId.toString(),
      };
      final uri = Uri.parse('/api/v1/hod/attendance/summary').replace(queryParameters: queryParams);
      final res = await _apiClient.get(uri.toString());
      return Map<String, dynamic>.from(res as Map);
    } catch (e) {
      return null;
    }
  }

  Future<List<Map<String, dynamic>>> fetchShortageList({double? threshold, int? classId}) async {
    try {
      final queryParams = <String, String>{
        if (threshold != null) 'threshold': threshold.toString(),
        if (classId != null) 'class_id': classId.toString(),
      };
      final uri = Uri.parse('/api/v1/hod/attendance/shortage-list').replace(queryParameters: queryParams);
      final res = await _apiClient.get(uri.toString());
      if (res != null && res['items'] != null) {
        return (res['items'] as List<dynamic>).map((e) => Map<String, dynamic>.from(e as Map)).toList();
      }
      return [];
    } catch (e) {
      return [];
    }
  }

  // 6. Faculty Substitution Management (Critical)
  Future<List<AffectedPeriodModel>> fetchAffectedPeriods({
    required int facultyId,
    required List<String> dates,
  }) async {
    _isSubstitutionsLoading = true;
    notifyListeners();

    try {
      final queryParams = {
        'faculty_id': facultyId.toString(),
        'dates': dates.join(','),
      };
      final uri = Uri.parse('/api/v1/hod/substitutions/affected-periods')
          .replace(queryParameters: queryParams);
      final res = await _apiClient.get(uri.toString());
      if (res != null && res['periods'] != null) {
        final list = (res['periods'] as List<dynamic>)
            .map((e) => AffectedPeriodModel.fromJson(e as Map<String, dynamic>))
            .toList();
        _isSubstitutionsLoading = false;
        notifyListeners();
        return list;
      }
      _isSubstitutionsLoading = false;
      notifyListeners();
      return [];
    } catch (e) {
      _isSubstitutionsLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return [];
    }
  }

  Future<List<AvailableSubstituteModel>> fetchAvailableSubstitutes({
    required String date,
    required int periodId,
    required int absentFacultyId,
  }) async {
    try {
      final queryParams = {
        'date': date,
        'period_id': periodId.toString(),
        'absent_faculty_id': absentFacultyId.toString(),
      };
      final uri = Uri.parse('/api/v1/hod/substitutions/available-substitutes')
          .replace(queryParameters: queryParams);
      final res = await _apiClient.get(uri.toString());
      if (res != null) {
        return (res as List<dynamic>)
            .map((e) => AvailableSubstituteModel.fromJson(e as Map<String, dynamic>))
            .toList();
      }
      return [];
    } catch (e) {
      return [];
    }
  }

  Future<bool> createSubstitutions({
    required int absentFacultyId,
    required List<Map<String, dynamic>> assignments,
  }) async {
    _isSubstitutionsLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      await _apiClient.post(
        '/api/v1/hod/substitutions',
        body: {
          'absent_faculty_id': absentFacultyId,
          'assignments': assignments,
        },
      );
      _isSubstitutionsLoading = false;
      await fetchSubstitutions();
      await fetchDashboard();
      return true;
    } catch (e) {
      _isSubstitutionsLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return false;
    }
  }

  Future<List<FacultySubstitutionModel>> fetchSubstitutions({
    String scope = 'all',
    String? date,
    int? facultyId,
    int? classId,
  }) async {
    _isSubstitutionsLoading = true;
    notifyListeners();

    try {
      final queryParams = <String, String>{
        'scope': scope,
        if (date != null) 'date': date,
        if (facultyId != null) 'faculty_id': facultyId.toString(),
        if (classId != null) 'class_id': classId.toString(),
      };
      final uri = Uri.parse('/api/v1/hod/substitutions').replace(queryParameters: queryParams);
      final res = await _apiClient.get(uri.toString());
      if (res != null) {
        _substitutions = (res as List<dynamic>)
            .map((e) => FacultySubstitutionModel.fromJson(e as Map<String, dynamic>))
            .toList();
      }
      _isSubstitutionsLoading = false;
      notifyListeners();
      return _substitutions;
    } catch (e) {
      _isSubstitutionsLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return [];
    }
  }

  Future<bool> cancelSubstitution({
    required int substitutionId,
    required String reason,
  }) async {
    _isSubstitutionsLoading = true;
    notifyListeners();

    try {
      await _apiClient.post(
        '/api/v1/hod/substitutions/$substitutionId/cancel',
        body: {'reason': reason},
      );
      _isSubstitutionsLoading = false;
      await fetchSubstitutions();
      await fetchDashboard();
      return true;
    } catch (e) {
      _isSubstitutionsLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return false;
    }
  }

  // 7. Support & Helpdesk Tickets (Critical)
  Future<List<SupportTicketModel>> fetchSupportTickets({
    String? status,
    String? priority,
    String? category,
    String? search,
  }) async {
    _isTicketsLoading = true;
    notifyListeners();

    try {
      final queryParams = <String, String>{
        if (status != null && status.isNotEmpty) 'status': status,
        if (priority != null && priority.isNotEmpty) 'priority': priority,
        if (category != null && category.isNotEmpty) 'category': category,
        if (search != null && search.isNotEmpty) 'search': search,
      };
      final uri = Uri.parse('/api/v1/hod/support/tickets').replace(queryParameters: queryParams);
      final res = await _apiClient.get(uri.toString());
      if (res != null) {
        _tickets = (res as List<dynamic>)
            .map((e) => SupportTicketModel.fromJson(e as Map<String, dynamic>))
            .toList();
      }
      _isTicketsLoading = false;
      notifyListeners();
      return _tickets;
    } catch (e) {
      _isTicketsLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return [];
    }
  }

  Future<SupportTicketDetailModel?> fetchTicketDetail(int ticketId) async {
    _isTicketsLoading = true;
    notifyListeners();

    try {
      final res = await _apiClient.get('/api/v1/hod/support/tickets/$ticketId');
      _isTicketsLoading = false;
      notifyListeners();
      if (res != null) {
        return SupportTicketDetailModel.fromJson(Map<String, dynamic>.from(res as Map));
      }
      return null;
    } catch (e) {
      _isTicketsLoading = false;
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
    _isTicketsLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final res = await _apiClient.post(
        '/api/v1/hod/support/tickets',
        body: {
          'title': title,
          'description': description,
          'category': category,
          'priority': priority,
        },
      );
      _isTicketsLoading = false;
      await fetchSupportTickets();
      await fetchDashboard();
      if (res != null && res['ticket'] != null) {
        return res['ticket']['ticket_number'] as String?;
      }
      return 'SUCCESS';
    } catch (e) {
      _isTicketsLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }

  Future<bool> replySupportTicket({
    required int ticketId,
    required String message,
  }) async {
    try {
      await _apiClient.post(
        '/api/v1/hod/support/tickets/$ticketId/reply',
        body: {'message': message},
      );
      return true;
    } catch (e) {
      _errorMessage = e.toString();
      notifyListeners();
      return false;
    }
  }

  // 8. Notifications
  Future<List<Map<String, dynamic>>> fetchNotifications({bool unreadOnly = false}) async {
    final int reqSeq = ++_notifRequestSeq;
    try {
      final queryParams = {if (unreadOnly) 'unread_only': 'true'};
      final uri = Uri.parse('/api/v1/hod/notifications').replace(queryParameters: queryParams);
      final res = await _apiClient.get(uri.toString());
      if (reqSeq != _notifRequestSeq) return [];
      if (res != null) {
        _unreadNotifications = (res['unread_count'] as num?)?.toInt() ?? 0;
        if (res['total_count'] is num) {
          _totalNotifications = (res['total_count'] as num).toInt();
        }
        notifyListeners();
        return (res['items'] as List<dynamic>).map((e) => Map<String, dynamic>.from(e as Map)).toList();
      }
      return [];
    } catch (e) {
      return [];
    }
  }

  Future<void> markNotificationRead(int notifId) async {
    try {
      final res = await _apiClient.post('/api/v1/hod/notifications/$notifId/read');
      if (res is Map && res['unread_count'] is num) {
        _unreadNotifications = (res['unread_count'] as num).toInt();
        if (res['total_count'] is num) {
          _totalNotifications = (res['total_count'] as num).toInt();
        }
      } else if (_unreadNotifications > 0) {
        _unreadNotifications--;
      }
      notifyListeners();
    } catch (_) {}
  }

  Future<void> markAllNotificationsRead() async {
    try {
      final res = await _apiClient.post('/api/v1/hod/notifications/read-all');
      if (res is Map && res['unread_count'] is num) {
        _unreadNotifications = (res['unread_count'] as num).toInt();
        if (res['total_count'] is num) {
          _totalNotifications = (res['total_count'] as num).toInt();
        }
      } else {
        _unreadNotifications = 0;
      }
      notifyListeners();
    } catch (_) {}
  }

  Future<bool> deleteNotification(int notifId, {bool wasUnread = false}) async {
    try {
      final res = await _apiClient.delete('/api/v1/hod/notifications/$notifId');
      if (res is Map && res['unread_count'] is num) {
        _unreadNotifications = (res['unread_count'] as num).toInt();
        if (res['total_count'] is num) {
          _totalNotifications = (res['total_count'] as num).toInt();
        }
      } else {
        if (wasUnread && _unreadNotifications > 0) {
          _unreadNotifications--;
        }
        if (_totalNotifications != null && _totalNotifications! > 0) {
          _totalNotifications = _totalNotifications! - 1;
        }
      }
      notifyListeners();
      return true;
    } catch (_) {
      return false;
    }
  }

  // 9. Audit Logs
  Future<List<Map<String, dynamic>>> fetchAuditLogs({int page = 1}) async {
    try {
      final res = await _apiClient.get('/api/v1/hod/audit-logs?page=$page&page_size=20');
      if (res != null && res['items'] != null) {
        return (res['items'] as List<dynamic>).map((e) => Map<String, dynamic>.from(e as Map)).toList();
      }
      return [];
    } catch (e) {
      return [];
    }
  }

  // 10. Reports & Exports
  Future<Map<String, dynamic>?> fetchReportFilterOptions({int? classId}) async {
    try {
      final q = classId != null ? '?class_id=$classId' : '';
      final res = await _apiClient.get('/api/v1/hod/reports/filter-options$q');
      if (res != null) {
        return Map<String, dynamic>.from(res as Map);
      }
      return null;
    } catch (e) {
      debugPrint('[HodService] fetchReportFilterOptions error: $e');
      return null;
    }
  }

  Future<Map<String, dynamic>?> fetchAttendanceReportPreview({
    String? fromDate,
    String? toDate,
    int? classId,
    String? year,
    int? subjectId,
    int? facultyId,
    String? status,
    String? search,
  }) async {
    try {
      final queryParams = <String>[];
      if (fromDate != null && fromDate.isNotEmpty) queryParams.add('from_date=$fromDate');
      if (toDate != null && toDate.isNotEmpty) queryParams.add('to_date=$toDate');
      if (classId != null) queryParams.add('class_id=$classId');
      if (year != null && year.isNotEmpty && year != 'All Years') queryParams.add('year=${Uri.encodeComponent(year)}');
      if (subjectId != null) queryParams.add('subject_id=$subjectId');
      if (facultyId != null) queryParams.add('faculty_id=$facultyId');
      if (status != null && status.isNotEmpty && status != 'All Statuses') queryParams.add('status=${Uri.encodeComponent(status)}');
      if (search != null && search.trim().isNotEmpty) queryParams.add('search=${Uri.encodeComponent(search.trim())}');

      final qStr = queryParams.isNotEmpty ? '?${queryParams.join('&')}' : '';
      final path = '/api/v1/hod/reports/attendance/preview$qStr';
      final res = await _apiClient.get(path);
      if (res != null) {
        return Map<String, dynamic>.from(res as Map);
      }
      return null;
    } catch (e) {
      debugPrint('[HodService] fetchAttendanceReportPreview error: $e');
      return null;
    }
  }

  Future<Map<String, dynamic>?> fetchSubstitutionsReportPreview({
    String? fromDate,
    String? toDate,
    int? classId,
    int? originalFacultyId,
    int? substituteFacultyId,
    int? subjectId,
    String? status,
  }) async {
    try {
      final queryParams = <String>[];
      if (fromDate != null && fromDate.isNotEmpty) queryParams.add('from_date=$fromDate');
      if (toDate != null && toDate.isNotEmpty) queryParams.add('to_date=$toDate');
      if (classId != null) queryParams.add('class_id=$classId');
      if (originalFacultyId != null) queryParams.add('original_faculty_id=$originalFacultyId');
      if (substituteFacultyId != null) queryParams.add('substitute_faculty_id=$substituteFacultyId');
      if (subjectId != null) queryParams.add('subject_id=$subjectId');
      if (status != null && status.isNotEmpty && status != 'All Statuses') queryParams.add('status=${Uri.encodeComponent(status)}');

      final qStr = queryParams.isNotEmpty ? '?${queryParams.join('&')}' : '';
      final path = '/api/v1/hod/reports/substitutions/preview$qStr';
      final res = await _apiClient.get(path);
      if (res != null) {
        return Map<String, dynamic>.from(res as Map);
      }
      return null;
    } catch (e) {
      debugPrint('[HodService] fetchSubstitutionsReportPreview error: $e');
      return null;
    }
  }

  Future<List<int>?> downloadReportBytes({
    required String type, // 'attendance' or 'substitutions'
    required String format, // 'excel' or 'pdf'
    String? date,
    String? fromDate,
    String? toDate,
    int? classId,
    String? year,
    int? subjectId,
    int? facultyId,
    String? status,
    String? search,
    int? originalFacultyId,
    int? substituteFacultyId,
  }) async {
    try {
      final queryParams = <String>[];
      if (date != null && date.isNotEmpty) queryParams.add('date=$date');
      if (fromDate != null && fromDate.isNotEmpty) queryParams.add('from_date=$fromDate');
      if (toDate != null && toDate.isNotEmpty) queryParams.add('to_date=$toDate');
      if (classId != null) queryParams.add('class_id=$classId');
      if (year != null && year.isNotEmpty && year != 'All Years') queryParams.add('year=${Uri.encodeComponent(year)}');
      if (subjectId != null) queryParams.add('subject_id=$subjectId');
      if (facultyId != null) queryParams.add('faculty_id=$facultyId');
      if (status != null && status.isNotEmpty && status != 'All Statuses') queryParams.add('status=${Uri.encodeComponent(status)}');
      if (search != null && search.trim().isNotEmpty) queryParams.add('search=${Uri.encodeComponent(search.trim())}');
      if (originalFacultyId != null) queryParams.add('original_faculty_id=$originalFacultyId');
      if (substituteFacultyId != null) queryParams.add('substitute_faculty_id=$substituteFacultyId');

      final qStr = queryParams.isNotEmpty ? '?${queryParams.join('&')}' : '';
      final path = '/api/v1/hod/reports/$type/$format$qStr';
      return await _apiClient.getBytes(path);
    } catch (e) {
      debugPrint('[HodService] downloadReportBytes error: $e');
      return null;
    }
  }

  // HOD Profile & Account Self-Service
  Future<Map<String, dynamic>?> fetchProfile() async {
    _isProfileLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final res = await _apiClient.get(ApiConfig.hodProfile);
      _isProfileLoading = false;
      notifyListeners();
      if (res != null) {
        return Map<String, dynamic>.from(res as Map);
      }
      return null;
    } catch (e) {
      _isProfileLoading = false;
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
    _isProfileLoading = true;
    _errorMessage = null;
    notifyListeners();

    final body = <String, dynamic>{
      if (fullName != null && fullName.trim().isNotEmpty) 'full_name': fullName.trim(),
      if (email != null) 'email': email.trim(),
      if (phone != null) 'phone': phone.trim(),
      if (avatarId != null && avatarId.trim().isNotEmpty) 'avatar_id': avatarId.trim(),
    };

    try {
      await _apiClient.patch(ApiConfig.hodProfile, body: body);
      _isProfileLoading = false;
      notifyListeners();
      return true;
    } catch (e) {
      _isProfileLoading = false;
      _errorMessage = e.toString();
      notifyListeners();
      return false;
    }
  }

  // ─────────────────────────────────────────────────────────────────────────────
  // HOD Department Messaging & Announcement Forwarding
  // ─────────────────────────────────────────────────────────────────────────────

  List<DepartmentMessageItem> _departmentMessages = [];
  List<DepartmentMessageItem> get departmentMessages => _departmentMessages;
  bool _isMessagesLoading = false;
  bool get isMessagesLoading => _isMessagesLoading;

  Future<List<DepartmentMessageItem>> fetchDepartmentMessages() async {
    _isMessagesLoading = true;
    notifyListeners();
    try {
      final response = await _apiClient.get(ApiConfig.hodMessages);
      if (response is List) {
        _departmentMessages = response
            .map((item) => DepartmentMessageItem.fromJson(Map<String, dynamic>.from(item as Map)))
            .toList();
      } else {
        _departmentMessages = [];
      }
      _isMessagesLoading = false;
      notifyListeners();
      return _departmentMessages;
    } catch (e) {
      _isMessagesLoading = false;
      notifyListeners();
      return _departmentMessages;
    }
  }

  Future<List<ForwardableAnnouncementItem>> fetchForwardableAnnouncements() async {
    try {
      final response = await _apiClient.get(ApiConfig.hodMessagesForwardable);
      if (response is List) {
        return response
            .map((item) => ForwardableAnnouncementItem.fromJson(Map<String, dynamic>.from(item as Map)))
            .toList();
      }
      return [];
    } catch (e) {
      return [];
    }
  }

  Future<RecipientsPreview?> fetchRecipientsPreview({
    required String targetAudience,
    int? targetClassId,
  }) async {
    try {
      String path = '/api/v1/hod/messages/recipients-preview?target_audience=' + targetAudience;
      if (targetClassId != null) {
        path += '&target_class_id=' + targetClassId.toString();
      }
      final response = await _apiClient.get(path);
      if (response is Map) {
        return RecipientsPreview.fromJson(Map<String, dynamic>.from(response));
      }
      return null;
    } catch (e) {
      return null;
    }
  }

  Future<Map<String, dynamic>> sendDepartmentMessage({
    required String title,
    required String content,
    String priority = 'NORMAL',
    String targetAudience = 'ALL',
    int? targetClassId,
  }) async {
    final payload = <String, dynamic>{
      'title': title,
      'content': content,
      'priority': priority,
      'target_audience': targetAudience,
      if (targetClassId != null) 'target_class_id': targetClassId,
    };
    final response = await _apiClient.post(ApiConfig.hodMessages, body: payload);
    await fetchDepartmentMessages();
    return response != null ? Map<String, dynamic>.from(response as Map) : <String, dynamic>{};
  }

  Future<Map<String, dynamic>> forwardAnnouncement({
    required int announcementId,
    String targetAudience = 'ALL',
    int? targetClassId,
    String? forwardingNote,
    String? priority,
  }) async {
    final payload = <String, dynamic>{
      'announcement_id': announcementId,
      'target_audience': targetAudience,
      if (targetClassId != null) 'target_class_id': targetClassId,
      if (forwardingNote != null && forwardingNote.trim().isNotEmpty)
        'forwarding_note': forwardingNote.trim(),
      if (priority != null && priority.trim().isNotEmpty)
        'priority': priority.trim(),
    };
    final response = await _apiClient.post(ApiConfig.hodMessagesForward, body: payload);
    await fetchDepartmentMessages();
    return response != null ? Map<String, dynamic>.from(response as Map) : <String, dynamic>{};
  }

  // ─────────────────────────────────────────────────────────────────────────────
  // Advanced Department Reports & Exports (Faculty Details + Student Details)
  // ─────────────────────────────────────────────────────────────────────────────

  String _encodeReportQuery(Map<String, dynamic> params) {
    final clean = <String, String>{};
    params.forEach((key, val) {
      if (val == null) return;
      final s = val.toString().trim();
      if (s.isEmpty) return;
      clean[key] = s;
    });
    if (clean.isEmpty) return '';
    return '?${Uri(queryParameters: clean).query}';
  }

  Future<Map<String, dynamic>> fetchFacultyReportPreview({
    String reportType = 'attendance',
    String? fromDate,
    String? toDate,
    String? period,
    int? facultyId,
    int? originalFacultyId,
    int? substituteFacultyId,
    String? academicYear,
    int? classId,
    int? subjectId,
    String? status,
  }) async {
    final q = _encodeReportQuery({
      'report_type': reportType,
      'from_date': fromDate,
      'to_date': toDate,
      'period': period,
      'faculty_id': facultyId,
      'original_faculty_id': originalFacultyId,
      'substitute_faculty_id': substituteFacultyId,
      'academic_year': academicYear,
      'class_id': classId,
      'subject_id': subjectId,
      'status': status,
    });
    final res = await _apiClient.get('/api/v1/hod/reports/faculty/preview$q');
    if (res is Map) {
      return Map<String, dynamic>.from(res);
    }
    return <String, dynamic>{};
  }

  Future<List<int>> downloadFacultyReportBytes({
    required String format, // 'excel' or 'pdf'
    String reportType = 'attendance',
    String? fromDate,
    String? toDate,
    String? period,
    int? facultyId,
    int? originalFacultyId,
    int? substituteFacultyId,
    String? academicYear,
    int? classId,
    int? subjectId,
    String? status,
  }) async {
    final q = _encodeReportQuery({
      'report_type': reportType,
      'from_date': fromDate,
      'to_date': toDate,
      'period': period,
      'faculty_id': facultyId,
      'original_faculty_id': originalFacultyId,
      'substitute_faculty_id': substituteFacultyId,
      'academic_year': academicYear,
      'class_id': classId,
      'subject_id': subjectId,
      'status': status,
    });
    final fmt = format.toLowerCase() == 'excel' ? 'excel' : 'pdf';
    return _apiClient.getBytes('/api/v1/hod/reports/faculty/$fmt$q');
  }

  Future<Map<String, dynamic>> fetchStudentReportPreview({
    String period = 'today',
    String? fromDate,
    String? toDate,
    String? academicYear,
    String? year,
    int? classId,
    String? semester,
    String? section,
    int? studentId,
    String? status,
    bool below75Only = false,
    int? subjectId,
    String? search,
  }) async {
    final q = _encodeReportQuery({
      'period': period,
      'from_date': fromDate,
      'to_date': toDate,
      'academic_year': academicYear,
      'year': year,
      'class_id': classId,
      'semester': semester,
      'section': section,
      'student_id': studentId,
      'status': status,
      'below_75_only': below75Only,
      'subject_id': subjectId,
      'search': search,
    });
    final res = await _apiClient.get('/api/v1/hod/reports/students/preview$q');
    if (res is Map) {
      return Map<String, dynamic>.from(res);
    }
    return <String, dynamic>{};
  }

  Future<List<int>> downloadStudentReportBytes({
    required String format, // 'excel' or 'pdf'
    String period = 'today',
    String? fromDate,
    String? toDate,
    String? academicYear,
    String? year,
    int? classId,
    String? semester,
    String? section,
    int? studentId,
    String? status,
    bool below75Only = false,
    int? subjectId,
    String? search,
  }) async {
    final q = _encodeReportQuery({
      'period': period,
      'from_date': fromDate,
      'to_date': toDate,
      'academic_year': academicYear,
      'year': year,
      'class_id': classId,
      'semester': semester,
      'section': section,
      'student_id': studentId,
      'status': status,
      'below_75_only': below75Only,
      'subject_id': subjectId,
      'search': search,
    });
    final fmt = format.toLowerCase() == 'excel' ? 'excel' : 'pdf';
    return _apiClient.getBytes('/api/v1/hod/reports/students/$fmt$q');
  }

  Future<Map<String, dynamic>> fetchTodayAbsenteesReport({
    String? academicYear,
    String? year,
    int? classId,
    String? semester,
    String? section,
    int? studentId,
    int? subjectId,
    String? search,
  }) async {
    final q = _encodeReportQuery({
      'academic_year': academicYear,
      'year': year,
      'class_id': classId,
      'semester': semester,
      'section': section,
      'student_id': studentId,
      'subject_id': subjectId,
      'search': search,
    });
    final res = await _apiClient.get('/api/v1/hod/reports/students/today-absentees$q');
    if (res is Map) {
      return Map<String, dynamic>.from(res);
    }
    return <String, dynamic>{};
  }
}
