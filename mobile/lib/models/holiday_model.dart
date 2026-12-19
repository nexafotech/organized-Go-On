class HolidayModel {
  final int id;
  final String title;
  final String? description;
  final String holidayType; // FULL_DAY, HALF_DAY
  final String startDate; // YYYY-MM-DD
  final String endDate; // YYYY-MM-DD
  final String? halfDayPeriod; // MORNING, AFTERNOON
  final String scope; // INSTITUTION, DEPARTMENT
  final String? department;
  final int createdByUserId;
  final String? creatorName;
  final String creatorRole;
  final String status; // ACTIVE, CANCELLED
  final String? cancellationReason;
  final String? cancelledAt;
  final String? createdAt;
  final bool affectsMyDepartment;

  HolidayModel({
    required this.id,
    required this.title,
    this.description,
    required this.holidayType,
    required this.startDate,
    required this.endDate,
    this.halfDayPeriod,
    required this.scope,
    this.department,
    required this.createdByUserId,
    this.creatorName,
    required this.creatorRole,
    required this.status,
    this.cancellationReason,
    this.cancelledAt,
    this.createdAt,
    this.affectsMyDepartment = true,
  });

  factory HolidayModel.fromJson(Map<String, dynamic> json) {
    return HolidayModel(
      id: json['id'] as int? ?? 0,
      title: json['title'] as String? ?? '',
      description: json['description'] as String?,
      holidayType: json['holiday_type'] as String? ?? 'FULL_DAY',
      startDate: json['start_date'] as String? ?? '',
      endDate: json['end_date'] as String? ?? '',
      halfDayPeriod: json['half_day_period'] as String?,
      scope: json['scope'] as String? ?? 'INSTITUTION',
      department: json['department'] as String?,
      createdByUserId: json['created_by_user_id'] as int? ?? 0,
      creatorName: json['creator_name'] as String?,
      creatorRole: json['creator_role'] as String? ?? 'ADMIN',
      status: json['status'] as String? ?? 'ACTIVE',
      cancellationReason: json['cancellation_reason'] as String?,
      cancelledAt: json['cancelled_at'] as String?,
      createdAt: json['created_at'] as String?,
      affectsMyDepartment: json['affects_my_department'] as bool? ?? true,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'title': title,
      'description': description,
      'holiday_type': holidayType,
      'start_date': startDate,
      'end_date': endDate,
      'half_day_period': halfDayPeriod,
      'scope': scope,
      'department': department,
      'created_by_user_id': createdByUserId,
      'creator_name': creatorName,
      'creator_role': creatorRole,
      'status': status,
      'cancellation_reason': cancellationReason,
      'cancelled_at': cancelledAt,
      'created_at': createdAt,
      'affects_my_department': affectsMyDepartment,
    };
  }

  bool get isFullDay => holidayType.toUpperCase() == 'FULL_DAY';
  bool get isHalfDay => holidayType.toUpperCase() == 'HALF_DAY';
  bool get isMorning => halfDayPeriod?.toUpperCase() == 'MORNING';
  bool get isAfternoon => halfDayPeriod?.toUpperCase() == 'AFTERNOON';
  bool get isInstitution => scope.toUpperCase() == 'INSTITUTION';
  bool get isDepartment => scope.toUpperCase() == 'DEPARTMENT';
  bool get isActive => status.toUpperCase() == 'ACTIVE';
  bool get isCancelled => status.toUpperCase() == 'CANCELLED';

  String get formattedDateRange {
    if (startDate == endDate) {
      return startDate;
    }
    return '$startDate to $endDate';
  }
}
