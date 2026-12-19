with open('mobile/lib/models/faculty_model.dart', 'r', encoding='utf-8') as f:
    content = f.read()

target = """class ActiveClassSlot {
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
    );
  }
}"""

replacement = """class ActiveClassSlot {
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
    );
  }
}"""

norm = content.replace('\r\n', '\n')
assert target in norm, "Target not found in faculty_model.dart!"
patched = norm.replace(target, replacement)
with open('mobile/lib/models/faculty_model.dart', 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(patched)
print("Updated mobile/lib/models/faculty_model.dart successfully!")
