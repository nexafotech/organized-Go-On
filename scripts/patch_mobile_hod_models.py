with open('mobile/lib/models/hod_models.dart', 'r', encoding='utf-8') as f:
    text = f.read()

models_code = '''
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
  final int? sessionId;
  final String? room;
  final bool isSubstitutedOut;
  final String? substituteFacultyName;
  final bool isSubstituteDuty;
  final String? originalFacultyName;
  final String dayOfWeek;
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
    this.sessionId,
    this.room,
    this.isSubstitutedOut = false,
    this.substituteFacultyName,
    this.isSubstituteDuty = false,
    this.originalFacultyName,
    required this.dayOfWeek,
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
      sessionId: json['session_id'] as int?,
      room: json['room'] as String? ?? json['room_no'] as String?,
      isSubstitutedOut: json['is_substituted_out'] as bool? ?? false,
      substituteFacultyName: json['substitute_faculty_name'] as String?,
      isSubstituteDuty: json['is_substitute_duty'] as bool? ?? false,
      originalFacultyName: json['original_faculty_name'] as String?,
      dayOfWeek: json['day_of_week'] as String? ?? '',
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
'''

# Add models code above HodDashboardData
target_cls = 'class HodDashboardData {'
assert target_cls in text
text = text.replace(target_cls, models_code.strip() + '\n\n' + target_cls)

# Add myTeaching field to HodDashboardData
target_field = '  final String currentIstTime;'
replacement_field = '''  final String currentIstTime;
  final HodMyTeachingData? myTeaching;'''
assert target_field in text
text = text.replace(target_field, replacement_field)

# Add myTeaching param to HodDashboardData constructor
target_param = '    this.currentIstTime = \'\','
replacement_param = '''    this.currentIstTime = '',
    this.myTeaching,'''
assert target_param in text
text = text.replace(target_param, replacement_param)

# Add myTeaching to fromJson
target_from_json = '      currentIstTime: json[\'current_ist_time\'] as String? ?? \'\','
replacement_from_json = '''      currentIstTime: json['current_ist_time'] as String? ?? '',
      myTeaching: json['my_teaching'] != null
          ? HodMyTeachingData.fromJson(json['my_teaching'] as Map<String, dynamic>)
          : null,'''
assert target_from_json in text
text = text.replace(target_from_json, replacement_from_json)

with open('mobile/lib/models/hod_models.dart', 'w', encoding='utf-8') as f:
    f.write(text)

print('mobile/lib/models/hod_models.dart updated!')
