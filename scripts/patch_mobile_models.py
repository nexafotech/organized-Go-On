import re

# 1. mobile/lib/models/faculty_model.dart
with open('mobile/lib/models/faculty_model.dart', 'r', encoding='utf-8') as f:
    text = f.read()

# Replace FacultyScheduleItem
idx1 = text.find('class FacultyScheduleItem {')
idx2 = text.find('class RosterStudentModel {')

if idx1 != -1 and idx2 != -1:
    new_classes = '''class FacultyScheduleItem {
  final int id;
  final String dayOfWeek;
  final int periodId;
  final int periodNumber;
  final String periodName;
  final String startTime;
  final String endTime;
  final int assignmentId;
  final String subjectCode;
  final String subjectName;
  final String className;
  final String? facultyName;
  final String? roomNo;
  final String? type;
  final bool isSubstituteDuty;
  final String? originalFacultyName;
  final String? substituteFacultyName;
  final bool isSubstitutedOut;
  final int? substitutionId;

  FacultyScheduleItem({
    required this.id,
    required this.dayOfWeek,
    required this.periodId,
    required this.periodNumber,
    required this.periodName,
    required this.startTime,
    required this.endTime,
    required this.assignmentId,
    required this.subjectCode,
    required this.subjectName,
    required this.className,
    this.facultyName,
    this.roomNo,
    this.type,
    this.isSubstituteDuty = false,
    this.originalFacultyName,
    this.substituteFacultyName,
    this.isSubstitutedOut = false,
    this.substitutionId,
  });

  TimetableItemModel toTimetableItemModel() {
    return TimetableItemModel(
      dayOfWeek: dayOfWeek,
      periodNumber: periodNumber,
      periodName: periodName,
      startTime: startTime,
      endTime: endTime,
      subjectCode: subjectCode,
      subjectName: subjectName,
      facultyName: facultyName,
      roomNo: roomNo,
      type: type,
      isSubstituted: isSubstituteDuty,
      originalFacultyName: originalFacultyName,
      substituteFacultyName: substituteFacultyName,
    );
  }

  factory FacultyScheduleItem.fromJson(Map<String, dynamic> json) {
    return FacultyScheduleItem(
      id: json['id'] as int? ?? 0,
      dayOfWeek: json['day_of_week'] as String? ?? '',
      periodId: json['period_id'] as int? ?? 0,
      periodNumber: json['period_number'] as int? ?? 0,
      periodName: json['period_name'] as String? ?? '',
      startTime: json['start_time'] as String? ?? '',
      endTime: json['end_time'] as String? ?? '',
      assignmentId: json['assignment_id'] as int? ?? 0,
      subjectCode: json['subject_code'] as String? ?? '',
      subjectName: json['subject_name'] as String? ?? '',
      className: json['class_name'] as String? ?? '',
      facultyName: json['faculty_name'] as String?,
      roomNo: json['room_no'] as String? ?? json['room'] as String?,
      type: json['type'] as String?,
      isSubstituteDuty: json['is_substitute_duty'] as bool? ?? false,
      originalFacultyName: json['original_faculty_name'] as String?,
      substituteFacultyName: json['substitute_faculty_name'] as String?,
      isSubstitutedOut: json['is_substituted_out'] as bool? ?? false,
      substitutionId: json['substitution_id'] as int?,
    );
  }
}

class ActiveClassSlot {
  final int timetableEntryId;
  final int assignmentId;
  final String dayOfWeek;
  final String date;
  final int periodNumber;
  final String periodName;
  final String startTime;
  final String endTime;
  final String subjectCode;
  final String subjectName;
  final String className;
  final int classId;
  final int subjectId;
  final String? facultyName;
  final String? roomNo;
  final bool isSubstituteDuty;
  final String? originalFacultyName;
  final String? substituteFacultyName;
  final int? substitutionId;

  ActiveClassSlot({
    required this.timetableEntryId,
    required this.assignmentId,
    required this.dayOfWeek,
    required this.date,
    required this.periodNumber,
    required this.periodName,
    required this.startTime,
    required this.endTime,
    required this.subjectCode,
    required this.subjectName,
    required this.className,
    required this.classId,
    required this.subjectId,
    this.facultyName,
    this.roomNo,
    this.isSubstituteDuty = false,
    this.originalFacultyName,
    this.substituteFacultyName,
    this.substitutionId,
  });

  factory ActiveClassSlot.fromJson(Map<String, dynamic> json) {
    return ActiveClassSlot(
      timetableEntryId: json['timetable_entry_id'] as int? ?? 0,
      assignmentId: json['assignment_id'] as int? ?? 0,
      dayOfWeek: json['day_of_week'] as String? ?? '',
      date: json['date'] as String? ?? '',
      periodNumber: json['period_number'] as int? ?? 0,
      periodName: json['period_name'] as String? ?? '',
      startTime: json['start_time'] as String? ?? '',
      endTime: json['end_time'] as String? ?? '',
      subjectCode: json['subject_code'] as String? ?? '',
      subjectName: json['subject_name'] as String? ?? '',
      className: json['class_name'] as String? ?? '',
      classId: json['class_id'] as int? ?? 0,
      subjectId: json['subject_id'] as int? ?? 0,
      facultyName: json['faculty_name'] as String?,
      roomNo: json['room_no'] as String? ?? json['room'] as String?,
      isSubstituteDuty: json['is_substitute_duty'] as bool? ?? false,
      originalFacultyName: json['original_faculty_name'] as String?,
      substituteFacultyName: json['substitute_faculty_name'] as String?,
      substitutionId: json['substitution_id'] as int?,
    );
  }
}

'''
    text = text[:idx1] + new_classes + text[idx2:]
    with open('mobile/lib/models/faculty_model.dart', 'w', encoding='utf-8') as f:
        f.write(text)
    print('Updated mobile/lib/models/faculty_model.dart!')
else:
    print('Indices not found in faculty_model.dart!')


# 2. mobile/lib/models/faculty_attendance_model.dart
with open('mobile/lib/models/faculty_attendance_model.dart', 'r', encoding='utf-8') as f:
    text = f.read()

idx1 = text.find('class AvailablePeriodItem {')
idx2 = text.find('class FacultyAttendancePeriodsResponse {')

if idx1 != -1 and idx2 != -1:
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
    with open('mobile/lib/models/faculty_attendance_model.dart', 'w', encoding='utf-8') as f:
        f.write(text)
    print('Updated mobile/lib/models/faculty_attendance_model.dart!')
else:
    print('Indices not found in faculty_attendance_model.dart!')


# 3. mobile/lib/models/student_model.dart
with open('mobile/lib/models/student_model.dart', 'r', encoding='utf-8') as f:
    text = f.read()

idx1 = text.find('class TimetableItemModel {')
idx2 = text.find('class PeriodEntryModel {')

if idx1 != -1 and idx2 != -1:
    new_timetable = '''class TimetableItemModel {
  final String dayOfWeek;
  final int? periodNumber;
  final String? periodName;
  final String? startTime;
  final String? endTime;
  final String? subjectCode;
  final String? subjectName;
  final String? facultyName;
  final String? roomNo;
  final int span;
  final String? type;
  final String? colorTag;
  final bool isSubstituted;
  final String? originalFacultyName;
  final String? substituteFacultyName;

  TimetableItemModel({
    required this.dayOfWeek,
    this.periodNumber,
    this.periodName,
    this.startTime,
    this.endTime,
    this.subjectCode,
    this.subjectName,
    this.facultyName,
    this.roomNo,
    this.span = 1,
    this.type,
    this.colorTag,
    this.isSubstituted = false,
    this.originalFacultyName,
    this.substituteFacultyName,
  });

  factory TimetableItemModel.fromJson(Map<String, dynamic> json) {
    return TimetableItemModel(
      dayOfWeek: json['day_of_week'] as String? ?? '',
      periodNumber: json['period_number'] as int?,
      periodName: json['period_name'] as String?,
      startTime: json['start_time'] as String?,
      endTime: json['end_time'] as String?,
      subjectCode: json['subject_code'] as String?,
      subjectName: json['subject_name'] as String?,
      facultyName: json['faculty_name'] as String?,
      roomNo: json['room_no'] as String? ?? json['room'] as String?,
      span: json['span'] as int? ?? 1,
      type: json['type'] as String?,
      colorTag: json['color_tag'] as String?,
      isSubstituted: json['is_substituted'] as bool? ?? false,
      originalFacultyName: json['original_faculty_name'] as String?,
      substituteFacultyName: json['substitute_faculty_name'] as String?,
    );
  }
}

'''
    text = text[:idx1] + new_timetable + text[idx2:]
    with open('mobile/lib/models/student_model.dart', 'w', encoding='utf-8') as f:
        f.write(text)
    print('Updated mobile/lib/models/student_model.dart!')
else:
    print('Indices not found in student_model.dart!')


# 4. mobile/lib/models/hod_models.dart
with open('mobile/lib/models/hod_models.dart', 'r', encoding='utf-8') as f:
    text = f.read()

idx1 = text.find('class AffectedPeriodModel {')
idx2 = text.find('class AvailableSubstituteModel {')

if idx1 != -1 and idx2 != -1:
    new_affected = '''class AffectedPeriodModel {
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

'''
    text = text[:idx1] + new_affected + text[idx2:]
    with open('mobile/lib/models/hod_models.dart', 'w', encoding='utf-8') as f:
        f.write(text)
    print('Updated mobile/lib/models/hod_models.dart!')
else:
    print('Indices not found in hod_models.dart!')

print('All Dart models patched successfully!')
