import '../utils/timezone_utils.dart';

class HodDashboardMetrics {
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
}

class HodTodayAbsentee {
  final int studentId;
  final String studentName;
  final String rollNumber;
  final int? classId;
  final String className;
  final int absentPeriodsCount;
  final List<String> periods;
  final String status;
  final String statusLabel;

  HodTodayAbsentee({
    required this.studentId,
    required this.studentName,
    required this.rollNumber,
    this.classId,
    required this.className,
    this.absentPeriodsCount = 0,
    this.periods = const [],
    this.status = 'ABSENT',
    this.statusLabel = 'Absent',
  });

  factory HodTodayAbsentee.fromJson(Map<String, dynamic> json) {
    return HodTodayAbsentee(
      studentId: json['student_id'] as int? ?? 0,
      studentName: json['student_name'] as String? ?? 'Student',
      rollNumber: json['roll_number'] as String? ?? '—',
      classId: json['class_id'] as int?,
      className: json['class_name'] as String? ?? '—',
      absentPeriodsCount: json['absent_periods_count'] as int? ?? 0,
      periods: (json['periods'] as List<dynamic>?)?.map((e) => e.toString()).toList() ?? const [],
      status: json['status'] as String? ?? 'ABSENT',
      statusLabel: json['status_label'] as String? ?? 'Absent',
    );
  }
}

class HodTodayAttendance {
  final String date;
  final String weekday;
  final int totalMarked;
  final int presentCount;
  final int absentCount;
  final int odCount;
  final double attendancePercentage;
  final bool attendanceRecorded;
  final int absentStudentsCount;

  HodTodayAttendance({
    required this.date,
    required this.weekday,
    required this.totalMarked,
    required this.presentCount,
    required this.absentCount,
    required this.odCount,
    required this.attendancePercentage,
    this.attendanceRecorded = false,
    this.absentStudentsCount = 0,
  });

  factory HodTodayAttendance.fromJson(Map<String, dynamic> json) {
    final total = json['total_marked'] as int? ?? 0;
    return HodTodayAttendance(
      date: json['date'] as String? ?? '',
      weekday: json['weekday'] as String? ?? '',
      totalMarked: total,
      presentCount: json['present_count'] as int? ?? 0,
      absentCount: json['absent_count'] as int? ?? 0,
      odCount: json['od_count'] as int? ?? 0,
      attendancePercentage: (json['attendance_percentage'] as num?)?.toDouble() ?? 0.0,
      attendanceRecorded: json['attendance_recorded'] as bool? ?? (total > 0),
      absentStudentsCount: json['absent_students_count'] as int? ?? (json['absent_count'] as int? ?? 0),
    );
  }
}

class HodUnmarkedClass {
  final int entryId;
  final int classId;
  final String className;
  final int periodId;
  final int periodNumber;
  final String periodName;
  final String startTime;
  final String endTime;
  final String subjectName;
  final String assignedFacultyName;
  final String status;

  HodUnmarkedClass({
    required this.entryId,
    required this.classId,
    required this.className,
    required this.periodId,
    this.periodNumber = 0,
    required this.periodName,
    required this.startTime,
    required this.endTime,
    required this.subjectName,
    required this.assignedFacultyName,
    this.status = 'PENDING',
  });

  int get resolvedPeriodNumber {
    if (periodNumber > 0) return periodNumber;
    final m = RegExp(r'\d+').firstMatch(periodName);
    return int.tryParse(m?.group(0) ?? '') ?? 999;
  }

  factory HodUnmarkedClass.fromJson(Map<String, dynamic> json) {
    final pName = json['period_name'] as String? ?? '';
    final parsedNum = json['period_number'] as int? ??
        (int.tryParse(RegExp(r'\d+').firstMatch(pName)?.group(0) ?? '') ?? 0);
    return HodUnmarkedClass(
      entryId: json['entry_id'] as int? ?? 0,
      classId: json['class_id'] as int? ?? 0,
      className: json['class_name'] as String? ?? '',
      periodId: json['period_id'] as int? ?? 0,
      periodNumber: parsedNum,
      periodName: pName,
      startTime: json['start_time'] as String? ?? '',
      endTime: json['end_time'] as String? ?? '',
      subjectName: json['subject_name'] as String? ?? '',
      assignedFacultyName: json['assigned_faculty_name'] as String? ?? '',
      status: json['status'] as String? ?? 'PENDING',
    );
  }
}

class HodClassSessionItem {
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
  final bool? attendanceMarked;
  final String? sessionStatus;
  final bool isHoliday;
  final String? holidayTitle;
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
    this.attendanceMarked,
    this.sessionStatus,
    this.isHoliday = false,
    this.holidayTitle,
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
      attendanceMarked: json['attendance_marked'] as bool?,
      sessionStatus: json['session_status'] as String?,
      isHoliday: json['is_holiday'] as bool? ?? false,
      holidayTitle: json['holiday_title'] as String?,
      room: json['room'] as String?,
      facultyEmployeeId: json['faculty_employee_id'] as String?,
      hasConflict: json['has_conflict'] as bool? ?? false,
      conflictDetail: json['conflict_detail'] as String?,
    );
  }
}

class HodTeachingClassItem {
  final int timetableEntryId;
  final int? classId;
  final String className;
  final int? subjectId;
  final String subjectName;
  final String subjectCode;
  final int? periodId;
  final int periodNumber;
  final String periodName;
  final String startTime;
  final String endTime;
  final String status;
  final bool attendanceMarked;
  final int? sessionId;
  final String? department;
  final String? date;
  final String? room;
  final bool isSubstitutedOut;
  final String? substituteFacultyName;
  final bool isSubstituteDuty;
  final String? originalFacultyName;
  final String dayOfWeek;
  final bool isLocked;
  final String? lockReason;
  final bool canMarkAttendance;

  HodTeachingClassItem({
    required this.timetableEntryId,
    this.classId,
    required this.className,
    this.subjectId,
    required this.subjectName,
    required this.subjectCode,
    this.periodId,
    required this.periodNumber,
    required this.periodName,
    required this.startTime,
    required this.endTime,
    required this.status,
    this.attendanceMarked = false,
    this.sessionId,
    this.department,
    this.date,
    this.room,
    this.isSubstitutedOut = false,
    this.substituteFacultyName,
    this.isSubstituteDuty = false,
    this.originalFacultyName,
    required this.dayOfWeek,
    this.isLocked = false,
    this.lockReason,
    this.canMarkAttendance = true,
  });

  factory HodTeachingClassItem.fromJson(Map<String, dynamic> json) {
    return HodTeachingClassItem(
      timetableEntryId: json['timetable_entry_id'] as int? ?? json['id'] as int? ?? 0,
      classId: json['class_id'] as int?,
      className: json['class_name'] as String? ?? '',
      subjectId: json['subject_id'] as int?,
      subjectName: json['subject_name'] as String? ?? '',
      subjectCode: json['subject_code'] as String? ?? '',
      periodId: json['period_id'] as int?,
      periodNumber: json['period_number'] as int? ?? 0,
      periodName: json['period_name'] as String? ?? (json['period_number'] != null ? 'Period ${json['period_number']}' : ''),
      startTime: json['start_time'] as String? ?? '',
      endTime: json['end_time'] as String? ?? '',
      status: json['status'] as String? ?? 'NOT_STARTED',
      attendanceMarked: json['attendance_marked'] as bool? ?? false,
      sessionId: json['session_id'] as int?,
      department: json['department'] as String?,
      date: json['date'] as String?,
      room: json['room'] as String? ?? json['room_no'] as String?,
      isSubstitutedOut: json['is_substituted_out'] as bool? ?? false,
      substituteFacultyName: json['substitute_faculty_name'] as String?,
      isSubstituteDuty: json['is_substitute_duty'] as bool? ?? false,
      originalFacultyName: json['original_faculty_name'] as String?,
      dayOfWeek: json['day_of_week'] as String? ?? '',
      isLocked: json['is_locked'] as bool? ?? false,
      lockReason: json['lock_reason'] as String?,
      canMarkAttendance: json['can_mark_attendance'] as bool? ?? true,
    );
  }
}

class HodTeachingAssignmentItem {
  final int assignmentId;
  final int subjectId;
  final String subjectName;
  final String subjectCode;
  final int classId;
  final String className;
  final String academicYear;
  final String department;

  HodTeachingAssignmentItem({
    required this.assignmentId,
    required this.subjectId,
    required this.subjectName,
    required this.subjectCode,
    required this.classId,
    required this.className,
    required this.academicYear,
    required this.department,
  });

  factory HodTeachingAssignmentItem.fromJson(Map<String, dynamic> json) {
    return HodTeachingAssignmentItem(
      assignmentId: json['assignment_id'] as int? ?? 0,
      subjectId: json['subject_id'] as int? ?? 0,
      subjectName: json['subject_name'] as String? ?? '',
      subjectCode: json['subject_code'] as String? ?? '',
      classId: json['class_id'] as int? ?? 0,
      className: json['class_name'] as String? ?? '',
      academicYear: json['academic_year'] as String? ?? '',
      department: json['department'] as String? ?? '',
    );
  }
}

class HodMyTeachingData {
  final bool hasAssignments;
  final int? facultyId;
  final String? facultyName;
  final String department;
  final List<HodTeachingClassItem> todayClasses;
  final HodTeachingClassItem? currentClass;
  final HodTeachingClassItem? upcomingClass;
  final List<HodTeachingAssignmentItem> allAssignments;
  final List<Map<String, dynamic>> weeklyTimetable;
  final int totalAssignedClasses;
  final int todayClassesCount;
  final int completedToday;
  final int inProgressToday;
  final int notStartedToday;

  HodMyTeachingData({
    required this.hasAssignments,
    this.facultyId,
    this.facultyName,
    required this.department,
    this.todayClasses = const [],
    this.currentClass,
    this.upcomingClass,
    this.allAssignments = const [],
    this.weeklyTimetable = const [],
    this.totalAssignedClasses = 0,
    this.todayClassesCount = 0,
    this.completedToday = 0,
    this.inProgressToday = 0,
    this.notStartedToday = 0,
  });

  factory HodMyTeachingData.fromJson(Map<String, dynamic> json) {
    final summary = json['summary'] as Map<String, dynamic>? ?? {};
    return HodMyTeachingData(
      hasAssignments: json['has_teaching_assignments'] as bool? ?? false,
      facultyId: json['faculty_id'] as int?,
      facultyName: json['faculty_name'] as String?,
      department: json['department'] as String? ?? '',
      todayClasses: (json['today_classes'] as List<dynamic>?)
              ?.map((e) => HodTeachingClassItem.fromJson(e as Map<String, dynamic>))
              .toList() ??
          [],
      currentClass: json['current_class'] != null
          ? HodTeachingClassItem.fromJson(json['current_class'] as Map<String, dynamic>)
          : null,
      upcomingClass: json['upcoming_class'] != null
          ? HodTeachingClassItem.fromJson(json['upcoming_class'] as Map<String, dynamic>)
          : null,
      allAssignments: (json['all_teaching_assignments'] as List<dynamic>?)
              ?.map((e) => HodTeachingAssignmentItem.fromJson(e as Map<String, dynamic>))
              .toList() ??
          [],
      weeklyTimetable: (json['weekly_timetable'] as List<dynamic>?)
              ?.map((e) => Map<String, dynamic>.from(e as Map))
              .toList() ??
          [],
      totalAssignedClasses: summary['total_assigned_classes'] as int? ?? 0,
      todayClassesCount: summary['today_classes_count'] as int? ?? 0,
      completedToday: summary['completed_today'] as int? ?? 0,
      inProgressToday: summary['in_progress_today'] as int? ?? 0,
      notStartedToday: summary['not_started_today'] as int? ?? 0,
    );
  }
}

class HodDashboardData {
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
  final List<HodTodayAbsentee> todayAbsentees;
  final int todayAbsenteesCount;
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
    this.todayAbsentees = const [],
    this.todayAbsenteesCount = 0,
    this.myTeaching,
  });

  factory HodDashboardData.fromJson(Map<String, dynamic> json) {
    final metricsObj = HodDashboardMetrics.fromJson(json['metrics'] as Map<String, dynamic>? ?? {});
    final absenteesList = (json['today_absentees'] as List<dynamic>?)
            ?.map((e) => HodTodayAbsentee.fromJson(e as Map<String, dynamic>))
            .toList() ??
        [];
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
      todayAbsentees: absenteesList,
      todayAbsenteesCount: json['today_absentees_count'] as int? ?? absenteesList.length,
      myTeaching: json['my_teaching'] != null
          ? HodMyTeachingData.fromJson(json['my_teaching'] as Map<String, dynamic>)
          : null,
    );
  }
}

class HodStudentItem {
  final int id;
  final String rollNumber;
  final String fullName;
  final String? email;
  final String? phone;
  final int? classId;
  final String className;
  final String? semester;
  final String? department;
  final double attendancePercentage;
  final int totalClasses;
  final int attendedClasses;
  final bool isShortage;

  HodStudentItem({
    required this.id,
    required this.rollNumber,
    required this.fullName,
    this.email,
    this.phone,
    this.classId,
    required this.className,
    this.semester,
    this.department,
    required this.attendancePercentage,
    required this.totalClasses,
    required this.attendedClasses,
    required this.isShortage,
  });

  factory HodStudentItem.fromJson(Map<String, dynamic> json) {
    return HodStudentItem(
      id: json['id'] as int? ?? 0,
      rollNumber: json['roll_number'] as String? ?? '',
      fullName: json['full_name'] as String? ?? '',
      email: json['email'] as String?,
      phone: json['phone'] as String?,
      classId: json['class_id'] as int?,
      className: json['class_name'] as String? ?? '—',
      semester: json['semester'] as String?,
      department: json['department'] as String?,
      attendancePercentage: (json['attendance_percentage'] as num?)?.toDouble() ?? 0.0,
      totalClasses: json['total_classes'] as int? ?? 0,
      attendedClasses: json['attended_classes'] as int? ?? 0,
      isShortage: json['is_shortage'] as bool? ?? false,
    );
  }
}

class HodFacultyItem {
  final int id;
  final String employeeId;
  final String fullName;
  final String department;
  final String? phone;
  final String? avatarId;
  final int workloadPeriodsPerWeek;
  final List<String> assignedSubjects;
  final List<String> assignedClasses;

  HodFacultyItem({
    required this.id,
    required this.employeeId,
    required this.fullName,
    required this.department,
    this.phone,
    this.avatarId,
    required this.workloadPeriodsPerWeek,
    required this.assignedSubjects,
    required this.assignedClasses,
  });

  factory HodFacultyItem.fromJson(Map<String, dynamic> json) {
    return HodFacultyItem(
      id: json['id'] as int? ?? 0,
      employeeId: json['employee_id'] as String? ?? '',
      fullName: json['full_name'] as String? ?? '',
      department: json['department'] as String? ?? '',
      phone: json['phone'] as String?,
      avatarId: json['avatar_id'] as String?,
      workloadPeriodsPerWeek: json['workload_periods_per_week'] as int? ?? 0,
      assignedSubjects: (json['assigned_subjects'] as List<dynamic>?)?.map((e) => e.toString()).toList() ?? [],
      assignedClasses: (json['assigned_classes'] as List<dynamic>?)?.map((e) => e.toString()).toList() ?? [],
    );
  }
}

class FacultySubstitutionModel {
  final int id;
  final String date;
  final int periodId;
  final String periodName;
  final int classId;
  final String className;
  final int subjectId;
  final String subjectName;
  final int absentFacultyId;
  final String absentFacultyName;
  final int substituteFacultyId;
  final String substituteFacultyName;
  final String? reason;
  final String status;
  final String? createdAt;
  final String? cancelledAt;
  final String? cancellationReason;

  FacultySubstitutionModel({
    required this.id,
    required this.date,
    required this.periodId,
    required this.periodName,
    required this.classId,
    required this.className,
    required this.subjectId,
    required this.subjectName,
    required this.absentFacultyId,
    required this.absentFacultyName,
    required this.substituteFacultyId,
    required this.substituteFacultyName,
    this.reason,
    required this.status,
    this.createdAt,
    this.cancelledAt,
    this.cancellationReason,
  });

  factory FacultySubstitutionModel.fromJson(Map<String, dynamic> json) {
    return FacultySubstitutionModel(
      id: json['id'] as int? ?? 0,
      date: json['date'] as String? ?? '',
      periodId: json['period_id'] as int? ?? 0,
      periodName: json['period_name'] as String? ?? '',
      classId: json['class_id'] as int? ?? 0,
      className: json['class_name'] as String? ?? '',
      subjectId: json['subject_id'] as int? ?? 0,
      subjectName: json['subject_name'] as String? ?? '',
      absentFacultyId: json['absent_faculty_id'] as int? ?? 0,
      absentFacultyName: json['absent_faculty_name'] as String? ?? '',
      substituteFacultyId: json['substitute_faculty_id'] as int? ?? 0,
      substituteFacultyName: json['substitute_faculty_name'] as String? ?? '',
      reason: json['reason'] as String?,
      status: json['status'] as String? ?? 'CONFIRMED',
      createdAt: json['created_at'] as String?,
      cancelledAt: json['cancelled_at'] as String?,
      cancellationReason: json['cancellation_reason'] as String?,
    );
  }
}

class AffectedPeriodModel {
  final String date;
  final String dayOfWeek;
  final int timetableEntryId;
  final int periodId;
  final String periodName;
  final String startTime;
  final String endTime;
  final int classId;
  final String className;
  final int subjectId;
  final String subjectName;
  final bool alreadySubstituted;
  final String? existingSubstituteName;
  final int? existingSubstituteId;
  final int? substitutionId;
  final String? substitutionStatus;
  final String? substitutionReason;

  AffectedPeriodModel({
    required this.date,
    required this.dayOfWeek,
    required this.timetableEntryId,
    required this.periodId,
    required this.periodName,
    required this.startTime,
    required this.endTime,
    required this.classId,
    required this.className,
    required this.subjectId,
    required this.subjectName,
    required this.alreadySubstituted,
    this.existingSubstituteName,
    this.existingSubstituteId,
    this.substitutionId,
    this.substitutionStatus,
    this.substitutionReason,
  });

  factory AffectedPeriodModel.fromJson(Map<String, dynamic> json) {
    return AffectedPeriodModel(
      date: json['date'] as String? ?? '',
      dayOfWeek: json['day_of_week'] as String? ?? '',
      timetableEntryId: json['timetable_entry_id'] as int? ?? 0,
      periodId: json['period_id'] as int? ?? 0,
      periodName: json['period_name'] as String? ?? '',
      startTime: json['start_time'] as String? ?? '',
      endTime: json['end_time'] as String? ?? '',
      classId: json['class_id'] as int? ?? 0,
      className: json['class_name'] as String? ?? '',
      subjectId: json['subject_id'] as int? ?? 0,
      subjectName: json['subject_name'] as String? ?? '',
      alreadySubstituted: json['already_substituted'] as bool? ?? false,
      existingSubstituteName: json['existing_substitute_name'] as String?,
      existingSubstituteId: json['existing_substitute_id'] as int?,
      substitutionId: json['substitution_id'] as int?,
      substitutionStatus: json['substitution_status'] as String?,
      substitutionReason: json['substitution_reason'] as String?,
    );
  }
}

class AvailableSubstituteModel {
  final int facultyId;
  final String employeeId;
  final String fullName;
  final String? department;
  final bool isAvailable;
  final String? conflictReason;
  final int dailyWorkloadPeriods;
  final bool isRecommended;

  AvailableSubstituteModel({
    required this.facultyId,
    required this.employeeId,
    required this.fullName,
    this.department,
    required this.isAvailable,
    this.conflictReason,
    required this.dailyWorkloadPeriods,
    required this.isRecommended,
  });

  factory AvailableSubstituteModel.fromJson(Map<String, dynamic> json) {
    return AvailableSubstituteModel(
      facultyId: json['faculty_id'] as int? ?? 0,
      employeeId: json['employee_id'] as String? ?? '',
      fullName: json['full_name'] as String? ?? '',
      department: json['department'] as String?,
      isAvailable: json['is_available'] as bool? ?? false,
      conflictReason: json['conflict_reason'] as String?,
      dailyWorkloadPeriods: json['daily_workload_periods'] as int? ?? 0,
      isRecommended: json['is_recommended'] as bool? ?? false,
    );
  }
}

class SupportTicketModel {
  final int id;
  final String ticketNumber;
  final String title;
  final String category;
  final String priority;
  final String status;
  final String? createdAt;
  final String? updatedAt;
  final int unreadReplies;
  final String? lastMessageAt;
  final String? lastSenderRole;

  SupportTicketModel({
    required this.id,
    required this.ticketNumber,
    required this.title,
    required this.category,
    required this.priority,
    required this.status,
    this.createdAt,
    this.updatedAt,
    required this.unreadReplies,
    this.lastMessageAt,
    this.lastSenderRole,
  });

  factory SupportTicketModel.fromJson(Map<String, dynamic> json) {
    return SupportTicketModel(
      id: json['id'] as int? ?? 0,
      ticketNumber: json['ticket_number'] as String? ?? '',
      title: json['title'] as String? ?? '',
      category: json['category'] as String? ?? 'General Query',
      priority: json['priority'] as String? ?? 'NORMAL',
      status: json['status'] as String? ?? 'NEW',
      createdAt: json['created_at'] as String?,
      updatedAt: json['updated_at'] as String?,
      unreadReplies: json['unread_replies'] as int? ?? 0,
      lastMessageAt: json['last_message_at'] as String?,
      lastSenderRole: json['last_sender_role'] as String?,
    );
  }
}

class TicketMessageModel {
  final int id;
  final String senderRole;
  final String senderName;
  final String message;
  final String? attachmentName;
  final bool isRead;
  final String? createdAt;

  TicketMessageModel({
    required this.id,
    required this.senderRole,
    required this.senderName,
    required this.message,
    this.attachmentName,
    required this.isRead,
    this.createdAt,
  });

  factory TicketMessageModel.fromJson(Map<String, dynamic> json) {
    return TicketMessageModel(
      id: json['id'] as int? ?? 0,
      senderRole: json['sender_role'] as String? ?? 'HOD',
      senderName: json['sender_name'] as String? ?? '',
      message: json['message'] as String? ?? '',
      attachmentName: json['attachment_name'] as String?,
      isRead: json['is_read'] as bool? ?? false,
      createdAt: json['created_at'] as String?,
    );
  }
}

class SupportTicketDetailModel {
  final int id;
  final String ticketNumber;
  final String title;
  final String description;
  final String category;
  final String priority;
  final String status;
  final String department;
  final String? attachmentName;
  final String? createdAt;
  final String? updatedAt;
  final String? resolvedAt;
  final List<TicketMessageModel> messages;

  SupportTicketDetailModel({
    required this.id,
    required this.ticketNumber,
    required this.title,
    required this.description,
    required this.category,
    required this.priority,
    required this.status,
    required this.department,
    this.attachmentName,
    this.createdAt,
    this.updatedAt,
    this.resolvedAt,
    required this.messages,
  });

  factory SupportTicketDetailModel.fromJson(Map<String, dynamic> json) {
    return SupportTicketDetailModel(
      id: json['id'] as int? ?? 0,
      ticketNumber: json['ticket_number'] as String? ?? '',
      title: json['title'] as String? ?? '',
      description: json['description'] as String? ?? '',
      category: json['category'] as String? ?? '',
      priority: json['priority'] as String? ?? '',
      status: json['status'] as String? ?? '',
      department: json['department'] as String? ?? '',
      attachmentName: json['attachment_name'] as String?,
      createdAt: json['created_at'] as String?,
      updatedAt: json['updated_at'] as String?,
      resolvedAt: json['resolved_at'] as String?,
      messages: (json['messages'] as List<dynamic>?)
              ?.map((e) => TicketMessageModel.fromJson(e as Map<String, dynamic>))
              .toList() ??
          [],
    );
  }
}

class HodClassItem {
  final int id;
  final String name;
  final String? gradeLevel;
  final String? academicYear;
  final String advisorName;
  final int studentCount;
  final double? todayAttendancePercentage;

  HodClassItem({
    required this.id,
    required this.name,
    this.gradeLevel,
    this.academicYear,
    required this.advisorName,
    required this.studentCount,
    this.todayAttendancePercentage,
  });

  factory HodClassItem.fromJson(Map<String, dynamic> json) {
    return HodClassItem(
      id: json['id'] as int? ?? 0,
      name: json['name'] as String? ?? '',
      gradeLevel: json['grade_level'] as String?,
      academicYear: json['academic_year'] as String?,
      advisorName: json['advisor_name'] as String? ?? '—',
      studentCount: json['student_count'] as int? ?? 0,
      todayAttendancePercentage: (json['today_attendance_percentage'] as num?)?.toDouble(),
    );
  }
}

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


class DepartmentMessageItem {
  final int id;
  final String department;
  final String title;
  final String content;
  final String priority;
  final String targetAudience;
  final int? targetClassId;
  final String? targetClassName;
  final bool isForwarded;
  final int? originalAnnouncementId;
  final String? originalSenderName;
  final String? originalSenderRole;
  final String? originalTitle;
  final String? originalContent;
  final DateTime? originalCreatedAt;
  final String? forwardingNote;
  final int recipientsCount;
  final DateTime? createdAt;

  DepartmentMessageItem({
    required this.id,
    required this.department,
    required this.title,
    required this.content,
    required this.priority,
    required this.targetAudience,
    this.targetClassId,
    this.targetClassName,
    required this.isForwarded,
    this.originalAnnouncementId,
    this.originalSenderName,
    this.originalSenderRole,
    this.originalTitle,
    this.originalContent,
    this.originalCreatedAt,
    this.forwardingNote,
    required this.recipientsCount,
    this.createdAt,
  });

  factory DepartmentMessageItem.fromJson(Map<String, dynamic> json) {
    return DepartmentMessageItem(
      id: json['id'] as int? ?? 0,
      department: json['department'] as String? ?? '',
      title: json['title'] as String? ?? '',
      content: json['content'] as String? ?? '',
      priority: json['priority'] as String? ?? 'NORMAL',
      targetAudience: json['target_audience'] as String? ?? 'ALL',
      targetClassId: json['target_class_id'] as int?,
      targetClassName: json['target_class_name'] as String?,
      isForwarded: json['is_forwarded'] as bool? ?? false,
      originalAnnouncementId: json['original_announcement_id'] as int?,
      originalSenderName: json['original_sender_name'] as String?,
      originalSenderRole: json['original_sender_role'] as String?,
      originalTitle: json['original_title'] as String?,
      originalContent: json['original_content'] as String?,
      originalCreatedAt: json['original_created_at'] != null ? TimezoneUtils.parseUtc(json['original_created_at']) : null,
      forwardingNote: json['forwarding_note'] as String?,
      recipientsCount: json['recipients_count'] as int? ?? 0,
      createdAt: json['created_at'] != null ? TimezoneUtils.parseUtc(json['created_at']) : null,
    );
  }
}

class ForwardableAnnouncementItem {
  final int id;
  final String title;
  final String content;
  final String priority;
  final String targetAudience;
  final String? institution;
  final String creatorName;
  final String creatorRole;
  final DateTime? createdAt;

  ForwardableAnnouncementItem({
    required this.id,
    required this.title,
    required this.content,
    required this.priority,
    required this.targetAudience,
    this.institution,
    required this.creatorName,
    required this.creatorRole,
    this.createdAt,
  });

  factory ForwardableAnnouncementItem.fromJson(Map<String, dynamic> json) {
    return ForwardableAnnouncementItem(
      id: json['id'] as int? ?? 0,
      title: json['title'] as String? ?? '',
      content: json['content'] as String? ?? '',
      priority: json['priority'] as String? ?? 'NORMAL',
      targetAudience: json['target_audience'] as String? ?? 'ALL',
      institution: json['institution'] as String?,
      creatorName: json['creator_name'] as String? ?? 'Institution Admin',
      creatorRole: json['creator_role'] as String? ?? 'ADMIN',
      createdAt: json['created_at'] != null ? TimezoneUtils.parseUtc(json['created_at']) : null,
    );
  }
}

class RecipientsPreview {
  final int facultyCount;
  final int studentCount;
  final int totalCount;
  final String department;
  final String targetAudience;
  final int? targetClassId;
  final String? className;

  RecipientsPreview({
    required this.facultyCount,
    required this.studentCount,
    required this.totalCount,
    required this.department,
    required this.targetAudience,
    this.targetClassId,
    this.className,
  });

  factory RecipientsPreview.fromJson(Map<String, dynamic> json) {
    return RecipientsPreview(
      facultyCount: json['faculty_count'] as int? ?? 0,
      studentCount: json['student_count'] as int? ?? 0,
      totalCount: json['total_count'] as int? ?? 0,
      department: json['department'] as String? ?? '',
      targetAudience: json['target_audience'] as String? ?? 'ALL',
      targetClassId: json['target_class_id'] as int?,
      className: json['class_name'] as String?,
    );
  }
}
