import 'package:flutter/foundation.dart';

class ApiConfig {
  /// Build-time environment selection (`production` | `development`).
  /// All public release builds default strictly to `'production'`.
  static const String environment = String.fromEnvironment(
    'GOON_ENV',
    defaultValue: 'production',
  );

  /// Optional compile-time override for automated staging/local developer builds:
  /// e.g. `--dart-define=API_BASE_URL=https://...`
  static const String _compiledBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: '',
  );

  /// Production Zoho Catalyst AppSail Backend URL
  static const String productionUrl = 'https://goonapi.catalystappsail.in';

  /// Development Zoho Catalyst AppSail Backend URL
  static const String developmentUrl = String.fromEnvironment(
    'DEV_API_BASE_URL',
    defaultValue:
        'https://go-on-backend-50047625121.development.catalystappsail.in',
  );

  /// Resolves a base URL safely for the given build flags (exposed for unit testing).
  static String resolveBaseUrl({
    required bool isReleaseMode,
    required bool isWeb,
    required String env,
    required String compiledBaseUrl,
    String webOrigin = '',
    String webHost = '',
    int webPort = 0,
    String webScheme = 'https',
  }) {
    if (compiledBaseUrl.isNotEmpty) {
      final normalized = _normalizeUrl(compiledBaseUrl);
      // Guard against accidental fallback to developmentUrl in release builds
      if (isReleaseMode && env != 'development' && normalized == developmentUrl) {
        return productionUrl;
      }
      return normalized;
    }

    if (isWeb) {
      // Only non-release builds or explicitly configured dev hosts may route to developmentUrl.
      if (!isReleaseMode &&
          (webOrigin.contains('.development.catalystserverless.in') ||
              webOrigin.contains('.development.catalystappsail.in'))) {
        return developmentUrl;
      }
      if (webOrigin.contains('catalystserverless.in') ||
          webOrigin.contains('catalystappsail.in') ||
          webOrigin.contains('nexafotech.com')) {
        return productionUrl;
      }
      final isLocalhost = webHost == 'localhost' || webHost == '127.0.0.1';
      if ((!isReleaseMode || isLocalhost) &&
          webOrigin.isNotEmpty &&
          !webOrigin.startsWith('file://')) {
        if (webPort == 3000 ||
            webPort == 3001 ||
            webPort == 5000 ||
            webPort == 8080) {
          return '$webScheme://$webHost:8000';
        }
        return webOrigin;
      }
      if (!isReleaseMode && env == 'development') {
        return developmentUrl;
      }
      return productionUrl;
    }

    // Release native builds MUST NEVER fall back to developmentUrl.
    if (!isReleaseMode && env == 'development') {
      return developmentUrl;
    }

    return productionUrl;
  }

  /// Active backend URL resolved automatically from build configuration and
  /// hosting origin. Cannot be modified by end users at runtime.
  static String get baseUrl => resolveBaseUrl(
        isReleaseMode: kReleaseMode,
        isWeb: kIsWeb,
        env: environment,
        compiledBaseUrl: _compiledBaseUrl,
        webOrigin: kIsWeb ? Uri.base.origin : '',
        webHost: kIsWeb ? Uri.base.host : '',
        webPort: kIsWeb ? Uri.base.port : 0,
        webScheme: kIsWeb ? Uri.base.scheme : 'https',
      );

  static String _normalizeUrl(String url) {
    String clean = url.trim();
    while (clean.endsWith('/')) {
      clean = clean.substring(0, clean.length - 1);
    }
    return clean;
  }

  static String get apiVersion => '/api/v1';

  static String get fullApiUrl => '$baseUrl$apiVersion';

  // Endpoint paths
  static const String healthCheck = '/health';
  static const String apiHealthCheck = '/api/v1/health';
  static const String authStudentLogin = '/api/v1/auth/student/login';
  static const String authLogin = '/api/v1/auth/login';
  static const String authFacultyLogin = '/api/v1/auth/login';
  static const String authValidateIdentifier =
      '/api/v1/auth/validate-identifier';
  static const String authMe = '/api/v1/auth/me';
  static const String authStudentLogout = '/api/v1/auth/student/logout';
  static const String authFacultyLogout = '/api/v1/auth/logout';
  static const String authChangePassword = '/api/v1/auth/change-password';

  static const String studentMe = '/api/v1/student/me';
  static const String studentAttendance = '/api/v1/student/attendance';
  static const String studentSubjects = '/api/v1/student/attendance/subjects';
  static const String studentTimetable = '/api/v1/student/timetable';
  static const String studentProfile = '/api/v1/student/profile';
  static const String studentAvatar = '/api/v1/student/avatar';
  static const String studentAvatars = '/api/v1/student/avatars';
  static const String studentEnrollmentStatus =
      '/api/v1/student/enrollment-status';
  static const String studentEnrollValidatePose =
      '/api/v1/student/enroll-face/validate-pose';
  static const String studentEnrollCapture =
      '/api/v1/student/enroll-face/capture';
  static const String studentEnrollReset = '/api/v1/student/enroll-face/reset';

  static const String facultyTimetable = '/api/v1/faculty/timetable';
  static const String facultyProfile = '/api/v1/faculty/profile';
  static const String facultyAvatar = '/api/v1/faculty/avatar';
  static const String facultyActiveClass = '/api/v1/faculty/active-class';
  static const String facultySessionsStart = '/api/v1/faculty/sessions/start';
  static const String facultySessionsActive = '/api/v1/faculty/sessions/active';
  static String facultySessionDetails(int id) => '/api/v1/faculty/sessions/$id';
  static String facultyMarkAttendance(int id) =>
      '/api/v1/faculty/sessions/$id/attendance';
  static String facultyMarkOd(int id) => '/api/v1/faculty/sessions/$id/od';
  static String facultyCompleteSession(int id) =>
      '/api/v1/faculty/sessions/$id/complete';
  static String facultyRecognizeImage(int id) =>
      '/api/v1/faculty/sessions/$id/recognize-image';
  static String facultyConfirmRecognition(int id) =>
      '/api/v1/faculty/sessions/$id/confirm-recognition';
  static const String facultyAvailablePeriods =
      '/api/v1/faculty/attendance/available-periods';
  static String facultyAttendanceRoster(int timetableEntryId, String date) =>
      '/api/v1/faculty/attendance/roster/$timetableEntryId?date=$date';
  static const String facultyAttendanceSubmit =
      '/api/v1/faculty/attendance/submit';
  static String facultyAttendancePeriodsForDate(String date) =>
      '/api/v1/faculty/attendance/periods-for-date?date=$date';
  static const String facultyAttendanceBatchRecognize =
      '/api/v1/faculty/attendance/batch-recognize';

  // Class Advisor Endpoints
  static const String facultyClassAdvisorClass =
      '/api/v1/faculty/class-advisor/class';
  static const String facultyClassAdvisorTimetable =
      '/api/v1/faculty/class-advisor/timetable';
  static String facultyClassTimetable(int classId) =>
      '/api/v1/faculty/class/$classId/timetable';
  static const String facultyClassAdvisorAvailablePeriods =
      '/api/v1/faculty/class-advisor/available-periods';
  static String facultyClassAdvisorPeriodsForDate(String date) =>
      '/api/v1/faculty/class-advisor/periods-for-date?date=$date';
  static String facultyClassAdvisorRoster(int timetableEntryId, String date) =>
      '/api/v1/faculty/class-advisor/roster/$timetableEntryId?date=$date';
  static const String facultyClassAdvisorSubmit =
      '/api/v1/faculty/class-advisor/submit';
  static String facultyClassAdvisorDailySummary(String date) =>
      '/api/v1/faculty/class-advisor/daily-summary?date=$date';

  // Attendance Reports Endpoints
  static const String facultyReportAuthorizedOptions =
      '/api/v1/faculty/reports/authorized-options';
  static String facultyReportClassSummary({
    required int classId,
    int? subjectId,
    String? startDate,
    String? endDate,
  }) {
    final params = <String>['class_id=$classId'];
    if (subjectId != null) params.add('subject_id=$subjectId');
    if (startDate != null && startDate.isNotEmpty)
      params.add('start_date=$startDate');
    if (endDate != null && endDate.isNotEmpty) params.add('end_date=$endDate');
    return '/api/v1/faculty/reports/class-summary?${params.join('&')}';
  }

  static String facultyReportStudentDetail({
    required int studentId,
    int? subjectId,
    String? startDate,
    String? endDate,
  }) {
    final params = <String>['student_id=$studentId'];
    if (subjectId != null) params.add('subject_id=$subjectId');
    if (startDate != null && startDate.isNotEmpty)
      params.add('start_date=$startDate');
    if (endDate != null && endDate.isNotEmpty) params.add('end_date=$endDate');
    return '/api/v1/faculty/reports/student-detail?${params.join('&')}';
  }

  static String facultyReportDateMatrix({
    required int classId,
    required String date,
    int? subjectId,
  }) {
    final params = <String>['class_id=$classId', 'date=$date'];
    if (subjectId != null) params.add('subject_id=$subjectId');
    return '/api/v1/faculty/reports/date-matrix?${params.join('&')}';
  }

  static String facultyReportHistoricalMatrix({
    required int classId,
    int? subjectId,
    String? startDate,
    String? endDate,
  }) {
    final params = <String>['class_id=$classId'];
    if (subjectId != null) params.add('subject_id=$subjectId');
    if (startDate != null && startDate.isNotEmpty)
      params.add('start_date=$startDate');
    if (endDate != null && endDate.isNotEmpty) params.add('end_date=$endDate');
    return '/api/v1/faculty/reports/historical-matrix?${params.join('&')}';
  }

  // Phase 9: Faculty Date-Range Attendance Report PDF & Excel Export
  static String facultyReportRange({
    required int classId,
    required String fromDate,
    required String toDate,
    int? subjectId,
  }) {
    final params = <String>[
      'class_id=$classId',
      'from_date=$fromDate',
      'to_date=$toDate',
    ];
    if (subjectId != null) params.add('subject_id=$subjectId');
    return '/api/v1/faculty/reports/range?${params.join('&')}';
  }

  static String facultyReportRangePdf({
    required int classId,
    required String fromDate,
    required String toDate,
    int? subjectId,
  }) {
    final params = <String>[
      'class_id=$classId',
      'from_date=$fromDate',
      'to_date=$toDate',
    ];
    if (subjectId != null) params.add('subject_id=$subjectId');
    return '/api/v1/faculty/reports/range/pdf?${params.join('&')}';
  }

  static String facultyReportRangeExcel({
    required int classId,
    required String fromDate,
    required String toDate,
    int? subjectId,
  }) {
    final params = <String>[
      'class_id=$classId',
      'from_date=$fromDate',
      'to_date=$toDate',
    ];
    if (subjectId != null) params.add('subject_id=$subjectId');
    return '/api/v1/faculty/reports/range/excel?${params.join('&')}';
  }

  static String studentAttendanceReport({
    int? subjectId,
    String? startDate,
    String? endDate,
  }) {
    final params = <String>[];
    if (subjectId != null) params.add('subject_id=$subjectId');
    if (startDate != null && startDate.isNotEmpty)
      params.add('start_date=$startDate');
    if (endDate != null && endDate.isNotEmpty) params.add('end_date=$endDate');
    if (params.isEmpty) return studentAttendance;
    return '$studentAttendance?${params.join('&')}';
  }

  // Admin Biometric Management Endpoints
  static const String adminBiometricsSummary =
      '/api/v1/admin/biometrics/summary';
  static const String adminBiometricsStudents =
      '/api/v1/admin/biometrics/students';
  static String adminStudentBiometrics(int id) =>
      '/api/v1/admin/students/$id/biometrics';
  static String adminStudentEnrollFace(int id, {bool replace = false}) =>
      '/api/v1/admin/students/$id/enroll-face?replace=$replace';
  static String adminStudentResetBiometrics(int id) =>
      '/api/v1/admin/biometrics/$id/reset';
  static const String adminPreviewFolderPath =
      '/api/v1/admin/preview-folder-path';
  static const String adminEnrollFolderPath =
      '/api/v1/admin/enroll-folder-path';

  // Phase 7.8: Canonical Student Face Dataset & Multi-Photo Endpoints
  static String adminStudentEnrollPhotos(int id, {bool replace = false}) =>
      '/api/v1/admin/students/$id/enroll-photos?replace=$replace';
  static String adminStudentPhotos(int id) =>
      '/api/v1/admin/students/$id/photos';
  static String adminStudentPhotoImage(int studentId, Object photoRef) =>
      '/api/v1/admin/students/$studentId/photos/$photoRef/image';
  static String adminStudentDeletePhoto(int studentId, Object photoRef) =>
      '/api/v1/admin/students/$studentId/photos/$photoRef';
  static String adminStudentReplaceDataset(int id) =>
      '/api/v1/admin/students/$id/replace-dataset';

  // Phase 11: Push Notification Endpoints
  static const String notificationDeviceToken =
      '/api/v1/notifications/device-token';
  static const String notificationMyDevices =
      '/api/v1/notifications/my-devices';
  static const String notificationHistory = '/api/v1/notifications/history';
  static const String notificationUnreadCount =
      '/api/v1/notifications/unread-count';
  static String notificationMarkRead(int id) =>
      '/api/v1/notifications/$id/read';
  static const String notificationReadAll = '/api/v1/notifications/read-all';
  static String notificationDelete(int id) => '/api/v1/notifications/$id';
  static String notificationPin(int id) => '/api/v1/notifications/$id/pin';
  static String notificationUnpin(int id) => '/api/v1/notifications/$id/unpin';
  static const String notificationDeleteUnpinned =
      '/api/v1/notifications/unpinned';
  static const String adminNotificationSettings =
      '/api/v1/admin/notifications/settings';
  static const String adminNotificationSend =
      '/api/v1/admin/notifications/send';
  static const String adminNotificationTrigger =
      '/api/v1/admin/notifications/trigger-reminders';
  static const String adminNotificationLogs =
      '/api/v1/admin/notifications/logs';

  // Admin Class Section & Class Advisor Management Endpoints
  static const String adminClasses = '/api/v1/admin/classes';
  static const String adminClassAdvisorsOverview =
      '/api/v1/admin/class-advisors';
  static String adminClassAdvisor(int classId) =>
      '/api/v1/admin/classes/$classId/advisor';
  static const String adminFaculty = '/api/v1/admin/faculty';
  static const String adminEligibleFaculty =
      '/api/v1/admin/faculty?is_active=true';

  // Principal Portal Endpoints
  static const String principalDashboard = '/api/v1/principal/dashboard';
  static const String principalDepartments = '/api/v1/principal/departments';
  static String principalDepartmentDetail(String dept) => '/api/v1/principal/departments/${Uri.encodeComponent(dept)}';
  static const String principalAttendance = '/api/v1/principal/attendance';
  static String principalApprovalAction(int id) => '/api/v1/principal/approvals/$id/action';
  static const String principalCommunications = '/api/v1/principal/communications';
  static const String principalSupportTickets = '/api/v1/principal/support-tickets';
  static String principalSupportTicketDetail(int id) => '/api/v1/principal/support-tickets/$id';
  static String principalSupportTicketReply(int id) => '/api/v1/principal/support-tickets/$id/reply';
  static String principalSupportTicketClose(int id) => '/api/v1/principal/support-tickets/$id/close';
  static const String principalNotifications = '/api/v1/principal/notifications';
  static const String principalAuditLogs = '/api/v1/principal/audit-logs';
  static const String principalPreferences = '/api/v1/principal/preferences';
  static const String principalProfile = '/api/v1/principal/profile';

  // HOD Portal Endpoints
  static const String hodDashboard = '/api/v1/hod/dashboard';
  static const String hodStudents = '/api/v1/hod/students';
  static String hodStudentDetail(int id) => '/api/v1/hod/students/$id';
  static const String hodClasses = '/api/v1/hod/classes';
  static const String hodFaculty = '/api/v1/hod/faculty';
  static String hodFacultyDetail(int id) => '/api/v1/hod/faculty/$id';
  static const String hodSubjects = '/api/v1/hod/subjects';
  static const String hodTimetable = '/api/v1/hod/timetable';
  static const String hodAttendanceSummary = '/api/v1/hod/attendance/summary';
  static const String hodAttendanceShortage = '/api/v1/hod/attendance/shortage-list';
  static const String hodSubstitutions = '/api/v1/hod/substitutions';
  static const String hodNotifications = '/api/v1/hod/notifications';
  static const String hodSupportTickets = '/api/v1/hod/support/tickets';
  static String hodSupportTicketDetail(int id) => '/api/v1/hod/support/tickets/$id';
  static String hodSupportTicketReply(int id) => '/api/v1/hod/support/tickets/$id/reply';
  static const String hodAuditLogs = '/api/v1/hod/audit-logs';
  static const String hodPreferences = '/api/v1/hod/preferences';
  static const String hodProfile = '/api/v1/hod/profile';
  static const String hodMessages = '/api/v1/hod/messages';
  static const String hodMessagesRecipientsPreview = '/api/v1/hod/messages/recipients-preview';
  static const String hodMessagesForwardable = '/api/v1/hod/messages/forwardable';
  static const String hodMessagesForward = '/api/v1/hod/messages/forward';
}
