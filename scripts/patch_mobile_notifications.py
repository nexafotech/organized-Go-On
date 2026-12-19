with open('mobile/lib/models/notification_model.dart', 'r', encoding='utf-8') as f:
    content = f.read()

# Add helper getters to NotificationItem
new_getters = '''  String? get facultyName {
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
'''

if 'String? get facultyName' not in content:
    content = content.replace(
        '  String? get targetRoute {',
        new_getters + '\n  String? get targetRoute {'
    )
    with open('mobile/lib/models/notification_model.dart', 'w', encoding='utf-8') as f:
        f.write(content)
    print("notification_model.dart patched successfully.")

# Patch faculty_notification_history_screen.dart
with open('mobile/lib/faculty/screens/faculty_notification_history_screen.dart', 'r', encoding='utf-8') as f:
    content_scr = f.read()

# Add import of StudentAttendanceReportScreen if not present
if 'student_attendance_report_screen.dart' not in content_scr:
    content_scr = content_scr.replace(
        "import '../../widgets/widgets.dart';",
        "import '../../widgets/widgets.dart';\nimport '../../student/screens/student_attendance_report_screen.dart';"
    )

old_status_badge = '''                          Container(
                            padding: const EdgeInsets.symmetric(
                                horizontal: 8, vertical: 3),
                            decoration: BoxDecoration(
                              color: colors.surface,
                              borderRadius: BorderRadius.circular(6),
                              border: Border.all(
                                  color: colors.border.withValues(alpha: 0.2)),
                            ),
                            child: Text(
                              item.status.toUpperCase(),
                              style: TextStyle(
                                fontSize: 10,
                                fontWeight: FontWeight.w600,
                                color: colors.textSecondary,
                              ),
                            ),
                          ),'''

new_status_badge = '''                          Container(
                            padding: const EdgeInsets.symmetric(
                                horizontal: 8, vertical: 3),
                            decoration: BoxDecoration(
                              color: _getStatusBadgeColor(item.status, colors).withValues(alpha: 0.12),
                              borderRadius: BorderRadius.circular(6),
                              border: Border.all(
                                  color: _getStatusBadgeColor(item.status, colors).withValues(alpha: 0.3)),
                            ),
                            child: Text(
                              _formatDeliveryStatus(item.status),
                              style: TextStyle(
                                fontSize: 10,
                                fontWeight: FontWeight.w700,
                                color: _getStatusBadgeColor(item.status, colors),
                              ),
                            ),
                          ),'''

if old_status_badge in content_scr:
    content_scr = content_scr.replace(old_status_badge, new_status_badge)

# Add faculty attribution card right before title
old_title_pos = '''                      // Title
                      Text(
                        item.title,'''

new_title_pos = '''                      // Faculty Attribution Card
                      if (item.facultyName != null && item.facultyName!.isNotEmpty) ...[
                        Container(
                          width: double.infinity,
                          margin: const EdgeInsets.only(bottom: 12),
                          padding: const EdgeInsets.all(12),
                          decoration: BoxDecoration(
                            color: colors.primary.withValues(alpha: 0.08),
                            borderRadius: BorderRadius.circular(12),
                            border: Border.all(
                              color: colors.primary.withValues(alpha: 0.25),
                            ),
                          ),
                          child: Row(
                            children: [
                              Container(
                                padding: const EdgeInsets.all(8),
                                decoration: BoxDecoration(
                                  color: colors.primary.withValues(alpha: 0.15),
                                  shape: BoxShape.circle,
                                ),
                                child: Icon(Icons.person_pin_rounded,
                                    size: 20, color: colors.primary),
                              ),
                              const SizedBox(width: 12),
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      'Marked by Faculty',
                                      style: TextStyle(
                                        fontSize: 10,
                                        fontWeight: FontWeight.w600,
                                        color: colors.textSecondary,
                                      ),
                                    ),
                                    const SizedBox(height: 2),
                                    Text(
                                      item.facultyName!,
                                      style: TextStyle(
                                        fontSize: 14,
                                        fontWeight: FontWeight.w700,
                                        color: colors.textPrimary,
                                      ),
                                    ),
                                    if (item.facultyEmployeeId != null &&
                                        item.facultyEmployeeId!.isNotEmpty)
                                      Text(
                                        'Employee ID: ${item.facultyEmployeeId}',
                                        style: TextStyle(
                                          fontSize: 11,
                                          fontWeight: FontWeight.w500,
                                          color: colors.textSecondary,
                                        ),
                                      ),
                                  ],
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],

                      // Stored delivery note if push failed
                      if (item.errorMessage != null &&
                          item.errorMessage!.isNotEmpty &&
                          item.status.toUpperCase() == 'FAILED') ...[
                        Container(
                          width: double.infinity,
                          margin: const EdgeInsets.only(bottom: 12),
                          padding: const EdgeInsets.all(10),
                          decoration: BoxDecoration(
                            color: colors.warning.withValues(alpha: 0.1),
                            borderRadius: BorderRadius.circular(8),
                            border: Border.all(
                              color: colors.warning.withValues(alpha: 0.3),
                            ),
                          ),
                          child: Row(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Icon(Icons.info_outline_rounded,
                                  size: 16, color: colors.warning),
                              const SizedBox(width: 8),
                              Expanded(
                                child: Text(
                                  'Delivery Note: Stored securely in your in-app notification box. Cloud push was unavailable (${item.errorMessage}).',
                                  style: TextStyle(
                                    fontSize: 11,
                                    color: colors.textSecondary,
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],

                      // Title
                      Text(
                        item.title,'''

if old_title_pos in content_scr:
    content_scr = content_scr.replace(old_title_pos, new_title_pos)

# Add helper methods for status formatting
status_helpers = '''
  String _formatDeliveryStatus(String status) {
    switch (status.toUpperCase()) {
      case 'PROVIDER_ACCEPTED':
      case 'FCM_ACCEPTED':
      case 'SENT':
        return 'PUSH DELIVERED';
      case 'STORED':
      case 'RECORDED':
        return 'STORED IN-APP';
      case 'SIMULATED':
        return 'SIMULATED';
      case 'DELIVERY_CONFIRMED':
        return 'DELIVERED';
      case 'FAILED':
        return 'IN-APP (PUSH FAILED)';
      default:
        return status.toUpperCase();
    }
  }

  Color _getStatusBadgeColor(String status, AppColors colors) {
    switch (status.toUpperCase()) {
      case 'PROVIDER_ACCEPTED':
      case 'FCM_ACCEPTED':
      case 'SENT':
      case 'DELIVERY_CONFIRMED':
        return colors.present;
      case 'STORED':
      case 'RECORDED':
      case 'SIMULATED':
        return colors.primary;
      case 'FAILED':
        return colors.warning;
      default:
        return colors.textSecondary;
    }
  }
'''

if 'String _formatDeliveryStatus' not in content_scr:
    content_scr = content_scr.replace(
        '  String _formatTimeAgo(DateTime dt) {',
        status_helpers + '\n  String _formatTimeAgo(DateTime dt) {'
    )

with open('mobile/lib/faculty/screens/faculty_notification_history_screen.dart', 'w', encoding='utf-8') as f:
    f.write(content_scr)
print("faculty_notification_history_screen.dart patched successfully.")
