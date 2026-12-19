with open('mobile/lib/models/hod_models.dart', 'r', encoding='utf-8') as f:
    c = f.read()

# 1. Update HodDashboardMetrics
old_metrics = """class HodDashboardMetrics {
  final int totalStudents;
  final int totalFaculty;
  final int totalClasses;
  final int totalSubjects;
  final int attendanceShortageAlerts;
  final int pendingTicketsCount;
  final int unreadTicketRepliesCount;
  final int unreadNotificationsCount;

  HodDashboardMetrics({
    required this.totalStudents,
    required this.totalFaculty,
    required this.totalClasses,
    required this.totalSubjects,
    required this.attendanceShortageAlerts,
    required this.pendingTicketsCount,
    required this.unreadTicketRepliesCount,
    required this.unreadNotificationsCount,
  });

  factory HodDashboardMetrics.fromJson(Map<String, dynamic> json) {
    return HodDashboardMetrics(
      totalStudents: json['total_students'] as int? ?? 0,
      totalFaculty: json['total_faculty'] as int? ?? 0,
      totalClasses: json['total_classes'] as int? ?? 0,
      totalSubjects: json['total_subjects'] as int? ?? 0,
      attendanceShortageAlerts: json['attendance_shortage_alerts'] as int? ?? 0,
      pendingTicketsCount: json['pending_tickets_count'] as int? ?? 0,
      unreadTicketRepliesCount: json['unread_ticket_replies_count'] as int? ?? 0,
      unreadNotificationsCount: json['unread_notifications_count'] as int? ?? 0,
    );
  }
}"""

new_metrics = """class HodDashboardMetrics {
  final int totalStudents;
  final int totalFaculty;
  final int totalClasses;
  final int totalSubjects;
  final int attendanceShortageAlerts;
  final int pendingTicketsCount;
  final int unreadTicketRepliesCount;
  final int unreadNotificationsCount;
  final int todayClassesCount;
  final int pendingAttendanceCount;

  HodDashboardMetrics({
    required this.totalStudents,
    required this.totalFaculty,
    required this.totalClasses,
    required this.totalSubjects,
    required this.attendanceShortageAlerts,
    required this.pendingTicketsCount,
    required this.unreadTicketRepliesCount,
    required this.unreadNotificationsCount,
    this.todayClassesCount = 0,
    this.pendingAttendanceCount = 0,
  });

  factory HodDashboardMetrics.fromJson(Map<String, dynamic> json) {
    return HodDashboardMetrics(
      totalStudents: json['total_students'] as int? ?? 0,
      totalFaculty: json['total_faculty'] as int? ?? 0,
      totalClasses: json['total_classes'] as int? ?? 0,
      totalSubjects: json['total_subjects'] as int? ?? 0,
      attendanceShortageAlerts: json['attendance_shortage_alerts'] as int? ?? 0,
      pendingTicketsCount: json['pending_tickets_count'] as int? ?? 0,
      unreadTicketRepliesCount: json['unread_ticket_replies_count'] as int? ?? 0,
      unreadNotificationsCount: json['unread_notifications_count'] as int? ?? 0,
      todayClassesCount: json['today_classes_count'] as int? ?? 0,
      pendingAttendanceCount: json['pending_attendance_count'] as int? ?? 0,
    );
  }
}"""

assert old_metrics in c.replace('\r\n', '\n'), "old_metrics not found"
c_unix = c.replace('\r\n', '\n').replace(old_metrics, new_metrics)

# 2. Update HodClassSessionItem
old_session_item = """class HodClassSessionItem {
  final int timetableEntryId;
  final int classId;
  final String className;
  final int subjectId;
  final String subjectName;
  final int periodId;
  final int periodNumber;
  final String periodName;
  final String startTime;
  final String endTime;
  final String scheduledFacultyName;
  final String effectiveFacultyName;
  final String? substituteFacultyName;
  final bool isSubstituted;
  final String status;
  final String? room;

  HodClassSessionItem({
    required this.timetableEntryId,
    required this.classId,
    required this.className,
    required this.subjectId,
    required this.subjectName,
    required this.periodId,
    required this.periodNumber,
    required this.periodName,
    required this.startTime,
    required this.endTime,
    required this.scheduledFacultyName,
    required this.effectiveFacultyName,
    this.substituteFacultyName,
    required this.isSubstituted,
    required this.status,
    this.room,
  });

  factory HodClassSessionItem.fromJson(Map<String, dynamic> json) {
    return HodClassSessionItem(
      timetableEntryId: json['timetable_entry_id'] as int? ?? 0,
      classId: json['class_id'] as int? ?? 0,
      className: json['class_name'] as String? ?? '',
      subjectId: json['subject_id'] as int? ?? 0,
      subjectName: json['subject_name'] as String? ?? '',
      periodId: json['period_id'] as int? ?? 0,
      periodNumber: json['period_number'] as int? ?? 0,
      periodName: json['period_name'] as String? ?? '',
      startTime: json['start_time'] as String? ?? '',
      endTime: json['end_time'] as String? ?? '',
      scheduledFacultyName: json['scheduled_faculty_name'] as String? ?? '',
      effectiveFacultyName: json['effective_faculty_name'] as String? ?? '',
      substituteFacultyName: json['substitute_faculty_name'] as String?,
      isSubstituted: json['is_substituted'] as bool? ?? false,
      status: json['status'] as String? ?? 'SCHEDULED',
      room: json['room'] as String?,
    );
  }
}"""

new_session_item = """class HodClassSessionItem {
  final int timetableEntryId;
  final int classId;
  final String className;
  final String academicYear;
  final int subjectId;
  final String subjectName;
  final String subjectCode;
  final int periodId;
  final int periodNumber;
  final String periodName;
  final String startTime;
  final String endTime;
  final String scheduledFacultyName;
  final String effectiveFacultyName;
  final String? substituteFacultyName;
  final bool isSubstituted;
  final String status;
  final String? room;
  final String? facultyEmployeeId;
  final bool hasConflict;
  final String? conflictDetail;

  HodClassSessionItem({
    required this.timetableEntryId,
    required this.classId,
    required this.className,
    this.academicYear = '—',
    required this.subjectId,
    required this.subjectName,
    this.subjectCode = '—',
    required this.periodId,
    required this.periodNumber,
    required this.periodName,
    required this.startTime,
    required this.endTime,
    required this.scheduledFacultyName,
    required this.effectiveFacultyName,
    this.substituteFacultyName,
    required this.isSubstituted,
    required this.status,
    this.room,
    this.facultyEmployeeId,
    this.hasConflict = false,
    this.conflictDetail,
  });

  factory HodClassSessionItem.fromJson(Map<String, dynamic> json) {
    return HodClassSessionItem(
      timetableEntryId: json['timetable_entry_id'] as int? ?? json['id'] as int? ?? 0,
      classId: json['class_id'] as int? ?? 0,
      className: json['class_name'] as String? ?? '',
      academicYear: json['academic_year'] as String? ?? '—',
      subjectId: json['subject_id'] as int? ?? 0,
      subjectName: json['subject_name'] as String? ?? '',
      subjectCode: json['subject_code'] as String? ?? '—',
      periodId: json['period_id'] as int? ?? 0,
      periodNumber: json['period_number'] as int? ?? 0,
      periodName: json['period_name'] as String? ?? '',
      startTime: json['start_time'] as String? ?? '',
      endTime: json['end_time'] as String? ?? '',
      scheduledFacultyName: json['scheduled_faculty_name'] as String? ?? json['regular_faculty'] as String? ?? '',
      effectiveFacultyName: json['effective_faculty_name'] as String? ?? json['effective_faculty'] as String? ?? '',
      substituteFacultyName: json['substitute_faculty_name'] as String?,
      isSubstituted: json['is_substituted'] as bool? ?? false,
      status: json['status'] as String? ?? 'SCHEDULED',
      room: json['room'] as String?,
      facultyEmployeeId: json['faculty_employee_id'] as String?,
      hasConflict: json['has_conflict'] as bool? ?? false,
      conflictDetail: json['conflict_detail'] as String?,
    );
  }
}"""

assert old_session_item in c_unix, "old_session_item not found"
c_unix = c_unix.replace(old_session_item, new_session_item)

# 3. Update HodDashboardData
old_dash_data = """class HodDashboardData {
  final String department;
  final String hodName;
  final String? employeeId;
  final HodDashboardMetrics metrics;
  final HodTodayAttendance todayAttendance;
  final int unmarkedClassesCount;
  final List<HodUnmarkedClass> unmarkedClasses;
  final List<String> facultyAbsencesToday;
  final List<Map<String, dynamic>> activeSubstitutionsToday;
  final List<HodClassSessionItem> ongoingClasses;
  final List<HodClassSessionItem> upcomingClasses;
  final bool hasOngoingClass;
  final String currentIstTime;
  final HodMyTeachingData? myTeaching;

  HodDashboardData({
    required this.department,
    required this.hodName,
    this.employeeId,
    required this.metrics,
    required this.todayAttendance,
    required this.unmarkedClassesCount,
    required this.unmarkedClasses,
    required this.facultyAbsencesToday,
    required this.activeSubstitutionsToday,
    this.ongoingClasses = const [],
    this.upcomingClasses = const [],
    this.hasOngoingClass = false,
    this.currentIstTime = '',
    this.myTeaching,
  });

  factory HodDashboardData.fromJson(Map<String, dynamic> json) {
    return HodDashboardData(
      department: json['department'] as String? ?? '',
      hodName: json['hod_name'] as String? ?? '',
      employeeId: json['employee_id'] as String?,
      metrics: HodDashboardMetrics.fromJson(json['metrics'] as Map<String, dynamic>? ?? {}),
      todayAttendance: HodTodayAttendance.fromJson(json['today_attendance'] as Map<String, dynamic>? ?? {}),
      unmarkedClassesCount: json['unmarked_classes_count'] as int? ?? 0,
      unmarkedClasses: (json['unmarked_classes'] as List<dynamic>?)
              ?.map((e) => HodUnmarkedClass.fromJson(e as Map<String, dynamic>))
              .toList() ??
          [],
      facultyAbsencesToday: (json['faculty_absences_today'] as List<dynamic>?)
              ?.map((e) => e.toString())
              .toList() ??
          [],
      activeSubstitutionsToday: (json['active_substitutions_today'] as List<dynamic>?)
              ?.map((e) => Map<String, dynamic>.from(e as Map))
              .toList() ??
          [],
      ongoingClasses: (json['ongoing_classes'] as List<dynamic>?)
              ?.map((e) => HodClassSessionItem.fromJson(e as Map<String, dynamic>))
              .toList() ??
          [],
      upcomingClasses: (json['upcoming_classes'] as List<dynamic>?)
              ?.map((e) => HodClassSessionItem.fromJson(e as Map<String, dynamic>))
              .toList() ??
          [],
      hasOngoingClass: json['has_ongoing_class'] as bool? ?? false,
      currentIstTime: json['current_ist_time'] as String? ?? '',
      myTeaching: json['my_teaching'] != null
          ? HodMyTeachingData.fromJson(json['my_teaching'] as Map<String, dynamic>)
          : null,
    );
  }
}"""

new_dash_data = """class HodDashboardData {
  final String department;
  final String hodName;
  final String? employeeId;
  final HodDashboardMetrics metrics;
  final HodTodayAttendance todayAttendance;
  final int unmarkedClassesCount;
  final List<HodUnmarkedClass> unmarkedClasses;
  final List<String> facultyAbsencesToday;
  final List<Map<String, dynamic>> activeSubstitutionsToday;
  final List<HodClassSessionItem> ongoingClasses;
  final List<HodClassSessionItem> upcomingClasses;
  final List<HodClassSessionItem> todayClasses;
  final int todayClassesCount;
  final int pendingAttendanceCount;
  final bool hasOngoingClass;
  final String currentIstTime;
  final HodMyTeachingData? myTeaching;

  HodDashboardData({
    required this.department,
    required this.hodName,
    this.employeeId,
    required this.metrics,
    required this.todayAttendance,
    required this.unmarkedClassesCount,
    required this.unmarkedClasses,
    required this.facultyAbsencesToday,
    required this.activeSubstitutionsToday,
    this.ongoingClasses = const [],
    this.upcomingClasses = const [],
    this.todayClasses = const [],
    this.todayClassesCount = 0,
    this.pendingAttendanceCount = 0,
    this.hasOngoingClass = false,
    this.currentIstTime = '',
    this.myTeaching,
  });

  factory HodDashboardData.fromJson(Map<String, dynamic> json) {
    final metricsObj = HodDashboardMetrics.fromJson(json['metrics'] as Map<String, dynamic>? ?? {});
    return HodDashboardData(
      department: json['department'] as String? ?? '',
      hodName: json['hod_name'] as String? ?? '',
      employeeId: json['employee_id'] as String?,
      metrics: metricsObj,
      todayAttendance: HodTodayAttendance.fromJson(json['today_attendance'] as Map<String, dynamic>? ?? {}),
      unmarkedClassesCount: json['unmarked_classes_count'] as int? ?? 0,
      unmarkedClasses: (json['unmarked_classes'] as List<dynamic>?)
              ?.map((e) => HodUnmarkedClass.fromJson(e as Map<String, dynamic>))
              .toList() ??
          [],
      facultyAbsencesToday: (json['faculty_absences_today'] as List<dynamic>?)
              ?.map((e) => e.toString())
              .toList() ??
          [],
      activeSubstitutionsToday: (json['active_substitutions_today'] as List<dynamic>?)
              ?.map((e) => Map<String, dynamic>.from(e as Map))
              .toList() ??
          [],
      ongoingClasses: (json['ongoing_classes'] as List<dynamic>?)
              ?.map((e) => HodClassSessionItem.fromJson(e as Map<String, dynamic>))
              .toList() ??
          [],
      upcomingClasses: (json['upcoming_classes'] as List<dynamic>?)
              ?.map((e) => HodClassSessionItem.fromJson(e as Map<String, dynamic>))
              .toList() ??
          [],
      todayClasses: (json['today_classes'] as List<dynamic>?)
              ?.map((e) => HodClassSessionItem.fromJson(e as Map<String, dynamic>))
              .toList() ??
          [],
      todayClassesCount: json['today_classes_count'] as int? ?? metricsObj.todayClassesCount,
      pendingAttendanceCount: json['pending_attendance_count'] as int? ?? (json['unmarked_classes_count'] as int? ?? 0),
      hasOngoingClass: json['has_ongoing_class'] as bool? ?? false,
      currentIstTime: json['current_ist_time'] as String? ?? '',
      myTeaching: json['my_teaching'] != null
          ? HodMyTeachingData.fromJson(json['my_teaching'] as Map<String, dynamic>)
          : null,
    );
  }
}"""

assert old_dash_data in c_unix, "old_dash_data not found"
c_unix = c_unix.replace(old_dash_data, new_dash_data)

# 4. Add HodTimetableEntry model
timetable_entry_model = """
class HodTimetableEntry {
  final int id;
  final String dayOfWeek;
  final int periodId;
  final String periodName;
  final int periodNumber;
  final String startTime;
  final String endTime;
  final int classId;
  final String className;
  final String academicYear;
  final int subjectId;
  final String subjectName;
  final String subjectCode;
  final String? facultyEmployeeId;
  final String room;
  final String regularFaculty;
  final String effectiveFaculty;
  final bool isSubstituted;
  final Map<String, dynamic>? substitution;
  final bool hasConflict;
  final String? conflictDetail;

  HodTimetableEntry({
    required this.id,
    required this.dayOfWeek,
    required this.periodId,
    required this.periodName,
    required this.periodNumber,
    required this.startTime,
    required this.endTime,
    required this.classId,
    required this.className,
    this.academicYear = '—',
    required this.subjectId,
    required this.subjectName,
    this.subjectCode = '—',
    this.facultyEmployeeId,
    this.room = '—',
    required this.regularFaculty,
    required this.effectiveFaculty,
    this.isSubstituted = false,
    this.substitution,
    this.hasConflict = false,
    this.conflictDetail,
  });

  factory HodTimetableEntry.fromJson(Map<String, dynamic> json) {
    return HodTimetableEntry(
      id: json['id'] as int? ?? 0,
      dayOfWeek: json['day_of_week'] as String? ?? '',
      periodId: json['period_id'] as int? ?? 0,
      periodName: json['period_name'] as String? ?? '',
      periodNumber: json['period_number'] as int? ?? 0,
      startTime: json['start_time'] as String? ?? '',
      endTime: json['end_time'] as String? ?? '',
      classId: json['class_id'] as int? ?? 0,
      className: json['class_name'] as String? ?? '',
      academicYear: json['academic_year'] as String? ?? '—',
      subjectId: json['subject_id'] as int? ?? 0,
      subjectName: json['subject_name'] as String? ?? '',
      subjectCode: json['subject_code'] as String? ?? '—',
      facultyEmployeeId: json['faculty_employee_id'] as String?,
      room: json['room'] as String? ?? '—',
      regularFaculty: json['regular_faculty'] as String? ?? 'Pending',
      effectiveFaculty: json['effective_faculty'] as String? ?? 'Pending',
      isSubstituted: json['is_substituted'] as bool? ?? false,
      substitution: json['substitution'] as Map<String, dynamic>?,
      hasConflict: json['has_conflict'] as bool? ?? false,
      conflictDetail: json['conflict_detail'] as String?,
    );
  }
}
"""

c_unix += timetable_entry_model

with open('mobile/lib/models/hod_models.dart', 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(c_unix)

print('Updated mobile/lib/models/hod_models.dart')
