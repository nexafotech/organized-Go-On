with open('mobile/lib/models/faculty_attendance_model.dart', 'r', encoding='utf-8') as f:
    text = f.read()

idx1 = text.find('class AvailablePeriodItem {')
idx2 = text.find('class AvailablePeriodsResponse {')

new_avail = '''class AvailablePeriodItem {
  final int timetableEntryId;
  final int periodId;
  final int periodNumber;
  final String periodName;
  final String startTime;
  final String endTime;
  final String subjectCode;
  final String subjectName;
  final int classId;
  final String className;
  final String date;
  final String dayOfWeek;
  final String facultyName;
  final String status; // "AVAILABLE", "ALREADY_MARKED", "LOCKED"
  final bool canMark;
  final String? lockReason;
  final int? sessionId;
  final bool isSubstituteDuty;
  final String? originalFacultyName;
  final String? substituteFacultyName;
  final bool isSubstitutedOut;
  final int? substitutionId;

  AvailablePeriodItem({
    required this.timetableEntryId,
    required this.periodId,
    required this.periodNumber,
    required this.periodName,
    required this.startTime,
    required this.endTime,
    required this.subjectCode,
    required this.subjectName,
    required this.classId,
    required this.className,
    required this.date,
    required this.dayOfWeek,
    required this.facultyName,
    required this.status,
    required this.canMark,
    this.lockReason,
    this.sessionId,
    this.isSubstituteDuty = false,
    this.originalFacultyName,
    this.substituteFacultyName,
    this.isSubstitutedOut = false,
    this.substitutionId,
  });

  factory AvailablePeriodItem.fromJson(Map<String, dynamic> json) {
    return AvailablePeriodItem(
      timetableEntryId: json['timetable_entry_id'] as int? ?? 0,
      periodId: json['period_id'] as int? ?? 0,
      periodNumber: json['period_number'] as int? ?? 0,
      periodName: json['period_name'] as String? ?? '',
      startTime: json['start_time'] as String? ?? '',
      endTime: json['end_time'] as String? ?? '',
      subjectCode: json['subject_code'] as String? ?? '',
      subjectName: json['subject_name'] as String? ?? '',
      classId: json['class_id'] as int? ?? 0,
      className: json['class_name'] as String? ?? '',
      date: json['date'] as String? ?? '',
      dayOfWeek: json['day_of_week'] as String? ?? '',
      facultyName: json['faculty_name'] as String? ?? '',
      status: json['status'] as String? ?? 'LOCKED',
      canMark: json['can_mark'] as bool? ?? false,
      lockReason: json['lock_reason'] as String?,
      sessionId: json['session_id'] as int?,
      isSubstituteDuty: json['is_substitute_duty'] as bool? ?? false,
      originalFacultyName: json['original_faculty_name'] as String?,
      substituteFacultyName: json['substitute_faculty_name'] as String?,
      isSubstitutedOut: json['is_substituted_out'] as bool? ?? false,
      substitutionId: json['substitution_id'] as int?,
    );
  }
}

'''

text = text[:idx1] + new_avail + text[idx2:]

# Now FacultyAttendanceRosterResponse
r_idx1 = text.find('class FacultyAttendanceRosterResponse {')
r_idx2 = text.find('class AdvisedClassInfo {')

new_roster = '''class FacultyAttendanceRosterResponse {
  final int timetableEntryId;
  final String date;
  final String dayOfWeek;
  final int periodId;
  final int periodNumber;
  final String periodName;
  final String startTime;
  final String endTime;
  final String subjectCode;
  final String subjectName;
  final int classId;
  final String className;
  final String facultyName;
  final String status;
  final bool canMark;
  final String? lockReason;
  final int? sessionId;
  final bool alreadyMarked;
  final List<StudentRosterItem> roster;
  final bool isSubstituteDuty;
  final String? originalFacultyName;
  final String? substituteFacultyName;
  final bool isSubstitutedOut;
  final int? substitutionId;

  FacultyAttendanceRosterResponse({
    required this.timetableEntryId,
    required this.date,
    required this.dayOfWeek,
    required this.periodId,
    required this.periodNumber,
    required this.periodName,
    required this.startTime,
    required this.endTime,
    required this.subjectCode,
    required this.subjectName,
    required this.classId,
    required this.className,
    required this.facultyName,
    required this.status,
    required this.canMark,
    this.lockReason,
    this.sessionId,
    required this.alreadyMarked,
    required this.roster,
    this.isSubstituteDuty = false,
    this.originalFacultyName,
    this.substituteFacultyName,
    this.isSubstitutedOut = false,
    this.substitutionId,
  });

  factory FacultyAttendanceRosterResponse.fromJson(Map<String, dynamic> json) {
    return FacultyAttendanceRosterResponse(
      timetableEntryId: json['timetable_entry_id'] as int? ?? 0,
      date: json['date'] as String? ?? '',
      dayOfWeek: json['day_of_week'] as String? ?? '',
      periodId: json['period_id'] as int? ?? 0,
      periodNumber: json['period_number'] as int? ?? 0,
      periodName: json['period_name'] as String? ?? '',
      startTime: json['start_time'] as String? ?? '',
      endTime: json['end_time'] as String? ?? '',
      subjectCode: json['subject_code'] as String? ?? '',
      subjectName: json['subject_name'] as String? ?? '',
      classId: json['class_id'] as int? ?? 0,
      className: json['class_name'] as String? ?? '',
      facultyName: json['faculty_name'] as String? ?? '',
      status: json['status'] as String? ?? 'LOCKED',
      canMark: json['can_mark'] as bool? ?? false,
      lockReason: json['lock_reason'] as String?,
      sessionId: json['session_id'] as int?,
      alreadyMarked: json['already_marked'] as bool? ?? false,
      roster: (json['roster'] as List<dynamic>?)
              ?.map((item) =>
                  StudentRosterItem.fromJson(item as Map<String, dynamic>))
              .toList() ??
          [],
      isSubstituteDuty: json['is_substitute_duty'] as bool? ?? false,
      originalFacultyName: json['original_faculty_name'] as String?,
      substituteFacultyName: json['substitute_faculty_name'] as String?,
      isSubstitutedOut: json['is_substituted_out'] as bool? ?? false,
      substitutionId: json['substitution_id'] as int?,
    );
  }
}

'''

text = text[:r_idx1] + new_roster + text[r_idx2:]

with open('mobile/lib/models/faculty_attendance_model.dart', 'w', encoding='utf-8') as f:
    f.write(text)
print('Updated mobile/lib/models/faculty_attendance_model.dart successfully!')
