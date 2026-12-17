import 'package:flutter/foundation.dart';

@immutable
class AdminClassSectionModel {
  final int id;
  final String name;
  final String? gradeLevel;
  final String? academicYear;
  final int studentCount;
  final int? classAdvisorId;
  final String? classAdvisorName;
  final String? classAdvisorEmployeeId;
  final String? classAdvisorDepartment;

  const AdminClassSectionModel({
    required this.id,
    required this.name,
    this.gradeLevel,
    this.academicYear,
    this.studentCount = 0,
    this.classAdvisorId,
    this.classAdvisorName,
    this.classAdvisorEmployeeId,
    this.classAdvisorDepartment,
  });

  bool get hasAdvisor => classAdvisorId != null;

  factory AdminClassSectionModel.fromJson(Map<String, dynamic> json) {
    return AdminClassSectionModel(
      id: json['id'] as int? ?? 0,
      name: json['name'] as String? ?? '',
      gradeLevel: json['grade_level'] as String?,
      academicYear: json['academic_year'] as String?,
      studentCount: (json['student_count'] as num?)?.toInt() ?? 0,
      classAdvisorId: json['class_advisor_id'] as int?,
      classAdvisorName: json['class_advisor_name'] as String?,
      classAdvisorEmployeeId: json['class_advisor_employee_id'] as String?,
      classAdvisorDepartment: json['class_advisor_department'] as String?,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'grade_level': gradeLevel,
      'academic_year': academicYear,
      'student_count': studentCount,
      'class_advisor_id': classAdvisorId,
      'class_advisor_name': classAdvisorName,
      'class_advisor_employee_id': classAdvisorEmployeeId,
      'class_advisor_department': classAdvisorDepartment,
    };
  }
}

@immutable
class AdminFacultyOptionModel {
  final int id;
  final String employeeId;
  final String fullName;
  final String? department;
  final bool isActive;

  const AdminFacultyOptionModel({
    required this.id,
    required this.employeeId,
    required this.fullName,
    this.department,
    this.isActive = true,
  });

  factory AdminFacultyOptionModel.fromJson(Map<String, dynamic> json) {
    bool active = true;
    if (json.containsKey('is_active')) {
      active = json['is_active'] == true;
    } else if (json['user'] is Map &&
        (json['user'] as Map).containsKey('is_active')) {
      active = (json['user'] as Map)['is_active'] == true;
    }

    return AdminFacultyOptionModel(
      id: json['id'] as int? ?? 0,
      employeeId: json['employee_id'] as String? ?? '',
      fullName: json['full_name'] as String? ?? '',
      department: json['department'] as String?,
      isActive: active,
    );
  }
}
