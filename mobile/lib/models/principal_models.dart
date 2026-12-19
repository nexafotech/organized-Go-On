class PrincipalDashboardMetrics {
  final int totalStudents;
  final int totalFaculty;
  final int totalDepartments;
  final int totalClasses;
  final double overallAttendanceRate;
  final int todaySessionsCount;
  final int pendingApprovalsCount;
  final int openTicketsCount;
  final int unreadNotificationsCount;

  PrincipalDashboardMetrics({
    required this.totalStudents,
    required this.totalFaculty,
    required this.totalDepartments,
    required this.totalClasses,
    required this.overallAttendanceRate,
    required this.todaySessionsCount,
    required this.pendingApprovalsCount,
    required this.openTicketsCount,
    required this.unreadNotificationsCount,
  });

  factory PrincipalDashboardMetrics.fromJson(Map<String, dynamic> json) {
    return PrincipalDashboardMetrics(
      totalStudents: json['total_students'] as int? ?? 0,
      totalFaculty: json['total_faculty'] as int? ?? 0,
      totalDepartments: json['total_departments'] as int? ?? 0,
      totalClasses: json['total_classes'] as int? ?? 0,
      overallAttendanceRate: (json['overall_attendance_rate'] as num?)?.toDouble() ?? 0.0,
      todaySessionsCount: json['today_sessions_count'] as int? ?? 0,
      pendingApprovalsCount: json['pending_approvals_count'] as int? ?? 0,
      openTicketsCount: json['open_tickets_count'] as int? ?? 0,
      unreadNotificationsCount: json['unread_notifications_count'] as int? ?? 0,
    );
  }
}

class DepartmentSummaryItem {
  final String department;
  final String hodName;
  final int facultyCount;
  final int studentCount;
  final int classCount;
  final double todayAttendanceRate;

  DepartmentSummaryItem({
    required this.department,
    required this.hodName,
    required this.facultyCount,
    required this.studentCount,
    required this.classCount,
    required this.todayAttendanceRate,
  });

  factory DepartmentSummaryItem.fromJson(Map<String, dynamic> json) {
    return DepartmentSummaryItem(
      department: json['department'] as String? ?? '',
      hodName: json['hod_name'] as String? ?? 'Unassigned',
      facultyCount: json['faculty_count'] as int? ?? 0,
      studentCount: json['student_count'] as int? ?? 0,
      classCount: json['class_count'] as int? ?? 0,
      todayAttendanceRate: (json['today_attendance_rate'] as num?)?.toDouble() ?? 0.0,
    );
  }
}

class PrincipalDashboardData {
  final String institution;
  final String date;
  final PrincipalDashboardMetrics metrics;
  final List<DepartmentSummaryItem> departments;
  final int shortageClassesCount;

  PrincipalDashboardData({
    required this.institution,
    required this.date,
    required this.metrics,
    required this.departments,
    required this.shortageClassesCount,
  });

  factory PrincipalDashboardData.fromJson(Map<String, dynamic> json) {
    final metricsJson = Map<String, dynamic>.from(json['metrics'] as Map? ?? {});
    final deptsList = (json['departments'] as List? ?? [])
        .map((e) => DepartmentSummaryItem.fromJson(Map<String, dynamic>.from(e as Map)))
        .toList();
    final alertsJson = Map<String, dynamic>.from(json['alerts'] as Map? ?? {});

    return PrincipalDashboardData(
      institution: json['institution'] as String? ?? 'Main Campus',
      date: json['date'] as String? ?? '',
      metrics: PrincipalDashboardMetrics.fromJson(metricsJson),
      departments: deptsList,
      shortageClassesCount: alertsJson['shortage_classes_count'] as int? ?? 0,
    );
  }
}

class PrincipalDepartmentItem {
  final String department;
  final String hodName;
  final String? hodEmail;
  final String? hodEmployeeId;
  final String? hodPhone;
  final int facultyCount;
  final int studentCount;
  final int classCount;
  final double attendanceRate;

  PrincipalDepartmentItem({
    required this.department,
    required this.hodName,
    this.hodEmail,
    this.hodEmployeeId,
    this.hodPhone,
    required this.facultyCount,
    required this.studentCount,
    required this.classCount,
    required this.attendanceRate,
  });

  factory PrincipalDepartmentItem.fromJson(Map<String, dynamic> json) {
    return PrincipalDepartmentItem(
      department: json['department'] as String? ?? '',
      hodName: json['hod_name'] as String? ?? 'Unassigned',
      hodEmail: json['hod_email'] as String?,
      hodEmployeeId: json['hod_employee_id'] as String?,
      hodPhone: json['hod_phone'] as String?,
      facultyCount: json['faculty_count'] as int? ?? 0,
      studentCount: json['student_count'] as int? ?? 0,
      classCount: json['class_count'] as int? ?? 0,
      attendanceRate: (json['attendance_rate'] as num?)?.toDouble() ?? 100.0,
    );
  }
}

class ShortageStudentItem {
  final int studentId;
  final String rollNumber;
  final String fullName;
  final String department;
  final String className;
  final String yearOfStudy;
  final double attendanceRate;
  final int totalSessions;
  final int attendedSessions;

  ShortageStudentItem({
    required this.studentId,
    required this.rollNumber,
    required this.fullName,
    required this.department,
    this.className = '—',
    this.yearOfStudy = 'Year not available',
    required this.attendanceRate,
    required this.totalSessions,
    required this.attendedSessions,
  });

  factory ShortageStudentItem.fromJson(Map<String, dynamic> json) {
    return ShortageStudentItem(
      studentId: json['student_id'] as int? ?? 0,
      rollNumber: json['roll_number'] as String? ?? '',
      fullName: json['full_name'] as String? ?? '',
      department: json['department'] as String? ?? '',
      className: json['class_name'] as String? ?? '—',
      yearOfStudy: json['year_of_study'] as String? ?? 'Year not available',
      attendanceRate: (json['attendance_rate'] as num?)?.toDouble() ?? 0.0,
      totalSessions: json['total_sessions'] as int? ?? 0,
      attendedSessions: json['attended_sessions'] as int? ?? 0,
    );
  }
}

class MissingSessionItem {
  final int sessionId;
  final String subject;
  final String faculty;
  final String department;
  final String period;
  final String date;

  MissingSessionItem({
    required this.sessionId,
    required this.subject,
    required this.faculty,
    required this.department,
    required this.period,
    required this.date,
  });

  factory MissingSessionItem.fromJson(Map<String, dynamic> json) {
    return MissingSessionItem(
      sessionId: json['session_id'] as int? ?? 0,
      subject: json['subject'] as String? ?? 'Class Session',
      faculty: json['faculty'] as String? ?? 'Faculty',
      department: json['department'] as String? ?? '',
      period: json['period'] as String? ?? '',
      date: json['date'] as String? ?? '',
    );
  }
}

class ClassAttendanceStudentItem {
  final int studentId;
  final String rollNumber;
  final String fullName;
  final String status;
  final String? markedAt;
  final String? className;

  ClassAttendanceStudentItem({
    required this.studentId,
    required this.rollNumber,
    required this.fullName,
    required this.status,
    this.markedAt,
    this.className,
  });

  factory ClassAttendanceStudentItem.fromJson(Map<String, dynamic> json) {
    return ClassAttendanceStudentItem(
      studentId: json['student_id'] as int? ?? 0,
      rollNumber: json['roll_number'] as String? ?? '',
      fullName: json['full_name'] as String? ?? '',
      status: json['status'] as String? ?? 'UNMARKED',
      markedAt: json['marked_at'] as String?,
      className: json['class_name'] as String?,
    );
  }
}

class ClassAttendanceItem {
  final int classId;
  final String className;
  final String year;
  final String semester;
  final String department;
  final int totalEnrolled;
  final int sessionsTodayCount;
  final int completedSessionsCount;
  final int presentCount;
  final int absentCount;
  final int unmarkedCount;
  final double? attendancePercentage;
  final String statusLabel;
  final String? lastUpdatedTime;
  final List<ClassAttendanceStudentItem> students;
  final int studentsTotal;
  final bool studentsTruncated;

  ClassAttendanceItem({
    required this.classId,
    required this.className,
    required this.year,
    required this.semester,
    required this.department,
    required this.totalEnrolled,
    required this.sessionsTodayCount,
    required this.completedSessionsCount,
    required this.presentCount,
    required this.absentCount,
    required this.unmarkedCount,
    this.attendancePercentage,
    required this.statusLabel,
    this.lastUpdatedTime,
    required this.students,
    int? studentsTotal,
    this.studentsTruncated = false,
  }) : studentsTotal = studentsTotal ?? students.length;

  ClassAttendanceItem copyWith({
    List<ClassAttendanceStudentItem>? students,
    int? studentsTotal,
    bool? studentsTruncated,
  }) {
    final nextStudents = students ?? this.students;
    return ClassAttendanceItem(
      classId: classId,
      className: className,
      year: year,
      semester: semester,
      department: department,
      totalEnrolled: totalEnrolled,
      sessionsTodayCount: sessionsTodayCount,
      completedSessionsCount: completedSessionsCount,
      presentCount: presentCount,
      absentCount: absentCount,
      unmarkedCount: unmarkedCount,
      attendancePercentage: attendancePercentage,
      statusLabel: statusLabel,
      lastUpdatedTime: lastUpdatedTime,
      students: nextStudents,
      studentsTotal: studentsTotal ?? nextStudents.length,
      studentsTruncated: studentsTruncated ?? this.studentsTruncated,
    );
  }

  factory ClassAttendanceItem.fromJson(Map<String, dynamic> json) {
    final stus = (json['students'] as List? ?? [])
        .map((e) => ClassAttendanceStudentItem.fromJson(Map<String, dynamic>.from(e as Map)))
        .toList();
    final total = json['students_total'] as int? ?? stus.length;
    return ClassAttendanceItem(
      classId: json['class_id'] as int? ?? 0,
      className: json['class_name'] as String? ?? 'Class Section',
      year: json['year'] as String? ?? 'Year 1',
      semester: json['semester'] as String? ?? 'Semester 1',
      department: json['department'] as String? ?? 'General',
      totalEnrolled: json['total_enrolled'] as int? ?? 0,
      sessionsTodayCount: json['sessions_today_count'] as int? ?? 0,
      completedSessionsCount: json['completed_sessions_count'] as int? ?? 0,
      presentCount: json['present_count'] as int? ?? 0,
      absentCount: json['absent_count'] as int? ?? 0,
      unmarkedCount: json['unmarked_count'] as int? ?? 0,
      attendancePercentage: (json['attendance_percentage'] as num?)?.toDouble(),
      statusLabel: json['status_label'] as String? ?? 'No sessions today',
      lastUpdatedTime: json['last_updated_time'] as String?,
      students: stus,
      studentsTotal: total,
      studentsTruncated: json['students_truncated'] as bool? ?? (stus.length < total),
    );
  }
}

class DepartmentAttendanceGroup {
  final String department;
  final String hodName;
  final int totalEnrolled;
  final int sessionsCount;
  final int presentCount;
  final int absentCount;
  final int unmarkedCount;
  final double? attendanceRate;
  final List<ClassAttendanceItem> classes;

  DepartmentAttendanceGroup({
    required this.department,
    required this.hodName,
    required this.totalEnrolled,
    required this.sessionsCount,
    required this.presentCount,
    required this.absentCount,
    required this.unmarkedCount,
    this.attendanceRate,
    required this.classes,
  });

  factory DepartmentAttendanceGroup.fromJson(Map<String, dynamic> json) {
    final clist = (json['classes'] as List? ?? [])
        .map((e) => ClassAttendanceItem.fromJson(Map<String, dynamic>.from(e as Map)))
        .toList();
    return DepartmentAttendanceGroup(
      department: json['department'] as String? ?? '',
      hodName: json['hod_name'] as String? ?? 'Unassigned',
      totalEnrolled: json['total_enrolled'] as int? ?? 0,
      sessionsCount: json['sessions_count'] as int? ?? 0,
      presentCount: json['present_count'] as int? ?? 0,
      absentCount: json['absent_count'] as int? ?? 0,
      unmarkedCount: json['unmarked_count'] as int? ?? 0,
      attendanceRate: (json['attendance_rate'] as num?)?.toDouble(),
      classes: clist,
    );
  }
}

class PrincipalAttendanceSummary {
  final String date;
  final int totalMarkedRecords;
  final int presentCount;
  final int lateCount;
  final int absentCount;
  final int excusedCount;
  final double attendanceRate;
  final int totalEnrolled;
  final int totalScheduledSessions;
  final int completedSessions;
  final List<DepartmentAttendanceGroup> departmentGroups;
  final List<ClassAttendanceItem> classes;
  final List<ShortageStudentItem> shortageStudents;
  final int shortageTotalCount;
  final double shortageThreshold;
  final List<MissingSessionItem> missingSessions;

  PrincipalAttendanceSummary({
    required this.date,
    required this.totalMarkedRecords,
    required this.presentCount,
    required this.lateCount,
    required this.absentCount,
    required this.excusedCount,
    required this.attendanceRate,
    this.totalEnrolled = 0,
    required this.totalScheduledSessions,
    required this.completedSessions,
    this.departmentGroups = const [],
    this.classes = const [],
    required this.shortageStudents,
    this.shortageTotalCount = 0,
    this.shortageThreshold = 75.0,
    required this.missingSessions,
  });

  PrincipalAttendanceSummary copyWith({
    List<DepartmentAttendanceGroup>? departmentGroups,
    List<ClassAttendanceItem>? classes,
    List<ShortageStudentItem>? shortageStudents,
    int? shortageTotalCount,
  }) {
    return PrincipalAttendanceSummary(
      date: date,
      totalMarkedRecords: totalMarkedRecords,
      presentCount: presentCount,
      lateCount: lateCount,
      absentCount: absentCount,
      excusedCount: excusedCount,
      attendanceRate: attendanceRate,
      totalEnrolled: totalEnrolled,
      totalScheduledSessions: totalScheduledSessions,
      completedSessions: completedSessions,
      departmentGroups: departmentGroups ?? this.departmentGroups,
      classes: classes ?? this.classes,
      shortageStudents: shortageStudents ?? this.shortageStudents,
      shortageTotalCount: shortageTotalCount ?? this.shortageTotalCount,
      shortageThreshold: shortageThreshold,
      missingSessions: missingSessions,
    );
  }

  factory PrincipalAttendanceSummary.fromJson(Map<String, dynamic> json) {
    final s = Map<String, dynamic>.from(json['summary'] as Map? ?? {});
    final shortages = (json['shortage_students'] as List? ?? [])
        .map((e) => ShortageStudentItem.fromJson(Map<String, dynamic>.from(e as Map)))
        .toList();
    final missing = (json['missing_sessions'] as List? ?? [])
        .map((e) => MissingSessionItem.fromJson(Map<String, dynamic>.from(e as Map)))
        .toList();
    final dgroups = (json['department_groups'] as List? ?? [])
        .map((e) => DepartmentAttendanceGroup.fromJson(Map<String, dynamic>.from(e as Map)))
        .toList();
    final clist = (json['classes'] as List? ?? [])
        .map((e) => ClassAttendanceItem.fromJson(Map<String, dynamic>.from(e as Map)))
        .toList();

    return PrincipalAttendanceSummary(
      date: json['date'] as String? ?? '',
      totalMarkedRecords: s['total_marked_records'] as int? ?? 0,
      presentCount: s['present_count'] as int? ?? 0,
      lateCount: s['late_count'] as int? ?? 0,
      absentCount: s['absent_count'] as int? ?? 0,
      excusedCount: s['excused_count'] as int? ?? 0,
      attendanceRate: (s['attendance_rate'] as num?)?.toDouble() ?? 0.0,
      totalEnrolled: s['total_enrolled'] as int? ?? 0,
      totalScheduledSessions: s['total_scheduled_sessions'] as int? ?? 0,
      completedSessions: s['completed_sessions'] as int? ?? 0,
      departmentGroups: dgroups,
      classes: clist,
      shortageStudents: shortages,
      shortageTotalCount: json['shortage_total_count'] as int? ?? shortages.length,
      shortageThreshold: (json['shortage_threshold'] as num?)?.toDouble() ?? 75.0,
      missingSessions: missing,
    );
  }
}

class CollegeAnnouncementModel {
  final int id;
  final String title;
  final String content;
  final String priority;
  final String targetAudience;
  final String? createdAt;

  CollegeAnnouncementModel({
    required this.id,
    required this.title,
    required this.content,
    required this.priority,
    required this.targetAudience,
    this.createdAt,
  });

  factory CollegeAnnouncementModel.fromJson(Map<String, dynamic> json) {
    return CollegeAnnouncementModel(
      id: json['id'] as int? ?? 0,
      title: json['title'] as String? ?? '',
      content: json['content'] as String? ?? '',
      priority: json['priority'] as String? ?? 'NORMAL',
      targetAudience: json['target_audience'] as String? ?? 'ALL',
      createdAt: json['created_at'] as String?,
    );
  }
}

class PrincipalPreferenceModel {
  final bool emailAlerts;
  final bool dailyDigest;
  final int shortageThreshold;
  final String theme;

  PrincipalPreferenceModel({
    required this.emailAlerts,
    required this.dailyDigest,
    required this.shortageThreshold,
    required this.theme,
  });

  factory PrincipalPreferenceModel.fromJson(Map<String, dynamic> json) {
    return PrincipalPreferenceModel(
      emailAlerts: json['email_alerts'] as bool? ?? true,
      dailyDigest: json['daily_digest'] as bool? ?? true,
      shortageThreshold: json['shortage_threshold'] as int? ?? 75,
      theme: json['theme'] as String? ?? 'SYSTEM',
    );
  }
}

class PrincipalAuditLogModel {
  final int id;
  final String action;
  final String? target;
  final String details;
  final String? createdAt;

  PrincipalAuditLogModel({
    required this.id,
    required this.action,
    this.target,
    required this.details,
    this.createdAt,
  });

  factory PrincipalAuditLogModel.fromJson(Map<String, dynamic> json) {
    return PrincipalAuditLogModel(
      id: json['id'] as int? ?? 0,
      action: json['action'] as String? ?? '',
      target: json['target'] as String?,
      details: json['details'] as String? ?? '',
      createdAt: json['created_at'] as String?,
    );
  }
}
