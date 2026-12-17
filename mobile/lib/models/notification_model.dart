import 'dart:convert';
import '../utils/timezone_utils.dart';

class NotificationItem {
  final int id;
  final int userId;
  final String notificationType;
  final String channelId;
  final String title;
  final String body;
  final String? dataPayload;
  final String? referenceDate;
  final int? periodId;
  final int? timetableEntryId;
  final String status;
  final String? errorMessage;
  final bool isRead;
  final DateTime? readAt;
  final bool isPinned;
  final DateTime? pinnedAt;
  final bool isDeleted;
  final DateTime? deletedAt;
  final DateTime createdAt;

  NotificationItem({
    required this.id,
    required this.userId,
    required this.notificationType,
    required this.channelId,
    required this.title,
    required this.body,
    this.dataPayload,
    this.referenceDate,
    this.periodId,
    this.timetableEntryId,
    required this.status,
    this.errorMessage,
    required this.isRead,
    this.readAt,
    this.isPinned = false,
    this.pinnedAt,
    this.isDeleted = false,
    this.deletedAt,
    required this.createdAt,
  });

  factory NotificationItem.fromJson(Map<String, dynamic> json) {
    return NotificationItem(
      id: json['id'] as int? ?? 0,
      userId: json['user_id'] as int? ?? 0,
      notificationType: json['notification_type'] as String? ?? 'GENERAL',
      channelId: json['channel_id'] as String? ?? 'GO_ON_GENERAL',
      title: json['title'] as String? ?? '',
      body: json['body'] as String? ?? '',
      dataPayload: json['data_payload'] as String?,
      referenceDate: json['reference_date'] as String?,
      periodId: json['period_id'] as int?,
      timetableEntryId: json['timetable_entry_id'] as int?,
      status: json['status'] as String? ?? 'SENT',
      errorMessage: json['error_message'] as String?,
      isRead: json['is_read'] as bool? ?? false,
      readAt: json['read_at'] != null
          ? TimezoneUtils.parseUtc(json['read_at'])
          : null,
      isPinned: json['is_pinned'] as bool? ?? false,
      pinnedAt: json['pinned_at'] != null
          ? TimezoneUtils.parseUtc(json['pinned_at'])
          : null,
      isDeleted: json['is_deleted'] as bool? ?? false,
      deletedAt: json['deleted_at'] != null
          ? TimezoneUtils.parseUtc(json['deleted_at'])
          : null,
      createdAt: TimezoneUtils.parseUtc(json['created_at']),
    );
  }

  Map<String, dynamic> get parsedData {
    if (dataPayload == null || dataPayload!.isEmpty) return {};
    try {
      final decoded = jsonDecode(dataPayload!);
      if (decoded is Map<String, dynamic>) return decoded;
    } catch (_) {}
    return {};
  }

  String? get facultyName {
    final data = parsedData;
    return (data['faculty_name'] as String?)?.trim();
  }

  String? get facultyEmployeeId {
    final data = parsedData;
    return (data['faculty_employee_id'] as String?)?.trim();
  }

  String? get subjectName {
    final data = parsedData;
    return (data['subject'] as String?) ?? (data['subject_name'] as String?);
  }

  String? get periodName {
    final data = parsedData;
    return (data['period'] as String?) ?? (data['period_name'] as String?);
  }

  String? get attendanceDate {
    final data = parsedData;
    return (data['formatted_date'] as String?) ?? (data['date'] as String?) ?? referenceDate;
  }

  String? get attendanceStatus {
    final data = parsedData;
    return (data['status'] as String?) ?? (data['attendance_status'] as String?);
  }

  String? get targetRoute {
    final data = parsedData;
    return data['route'] as String?;
  }

  bool get isForwarded => parsedData['is_forwarded'] == true;

  String? get forwardedBy => parsedData['forwarded_by'] as String?;

  String? get forwardingNote => parsedData['forwarding_note'] as String?;

  String? get originalSender => parsedData['original_sender'] as String?;

  String? get originalSenderRole => parsedData['original_sender_role'] as String?;

  String? get originalTitle => parsedData['original_title'] as String?;

  String? get originalContent => parsedData['original_content'] as String?;

  String? get messageSenderName => parsedData['sender_name'] as String?;

  String? get messageDepartment => parsedData['department'] as String?;

  String? get messagePriority => parsedData['priority'] as String?;

  String? get messageType => parsedData['type'] as String?;

  bool get isHighPriority {
    final data = parsedData;
    final priority = data['priority'] as String?;
    return priority?.toUpperCase() == 'HIGH' || channelId == 'GO_ON_ADMIN';
  }

  /// Relative human-readable elapsed time (e.g. 'Just now', '5m ago', '2h ago', '1d ago').
  String get relativeTime => TimezoneUtils.formatRelativeTime(createdAt);

  /// Full formatted IST date and time string (e.g. '15 Oct 2026, 1:25 PM IST').
  String get istFormatted => TimezoneUtils.formatIstDateTime(createdAt);

  /// Formatted IST time string only (e.g. '1:25 PM IST').
  String get istTimeOnly => TimezoneUtils.formatIstTime(createdAt);

  /// Formatted IST calendar date string (e.g. '15 Oct 2026').
  String get istDateOnly => TimezoneUtils.formatIstDate(createdAt);

  NotificationItem copyWith({
    bool? isRead,
    DateTime? readAt,
    bool? isPinned,
    DateTime? pinnedAt,
    bool? isDeleted,
    DateTime? deletedAt,
  }) {
    return NotificationItem(
      id: id,
      userId: userId,
      notificationType: notificationType,
      channelId: channelId,
      title: title,
      body: body,
      dataPayload: dataPayload,
      referenceDate: referenceDate,
      periodId: periodId,
      timetableEntryId: timetableEntryId,
      status: status,
      errorMessage: errorMessage,
      isRead: isRead ?? this.isRead,
      readAt: readAt ?? this.readAt,
      isPinned: isPinned ?? this.isPinned,
      pinnedAt: pinnedAt ?? this.pinnedAt,
      isDeleted: isDeleted ?? this.isDeleted,
      deletedAt: deletedAt ?? this.deletedAt,
      createdAt: createdAt,
    );
  }
}
