import 'dart:convert';
import 'dart:io';
import 'lib/models/student_model.dart';

void main() {
  final content = File('test_payload.json').readAsStringSync();
  final data = json.decode(content) as Map<String, dynamic>;
  print('Decoded json keys: ${data.keys}');

  List<DateWiseEntryModel> dateWise = [];
  List<SubjectAttendanceModel> subjects = [];

  if (data.containsKey('date_wise') && data['date_wise'] is List) {
    final rawList = data['date_wise'] as List;
    print('rawList length: ${rawList.length}');
    try {
      dateWise = rawList
          .map((item) => DateWiseEntryModel.fromJson(
              Map<String, dynamic>.from(item as Map)))
          .toList();
      print('Parsed dateWise successfully! Count: ${dateWise.length}');
    } catch (e, stack) {
      print('FAILED to parse date_wise: $e\n$stack');
    }
  }

  if (data.containsKey('subjects') && data['subjects'] is List) {
    final rawSubs = data['subjects'] as List;
    try {
      subjects = rawSubs
          .map((item) => SubjectAttendanceModel.fromJson(
              Map<String, dynamic>.from(item as Map)))
          .toList();
      print('Parsed subjects successfully! Count: ${subjects.length}');
    } catch (e, stack) {
      print('FAILED to parse subjects: $e\n$stack');
    }
  }

  // Also test copying StudentSummaryModel
  try {
    var summary = StudentSummaryModel.fromJson(data);

    summary = summary.copyWith(
      total: data['total'] as int? ?? summary.total,
      present: data['present'] as int? ?? summary.present,
      absent: data['absent'] as int? ?? summary.absent,
      od: data['od'] as int? ?? summary.od,
      halfDayPresent: data['half_day_present'] as int? ?? summary.halfDayPresent,
      halfDayAbsent: data['half_day_absent'] as int? ?? summary.halfDayAbsent,
      percentage: (data['percentage'] as num?)?.toDouble() ?? summary.percentage,
      attendanceStatus: data['status'] as String? ?? summary.attendanceStatus,
      belowMinimum: data['below_minimum'] as bool? ?? summary.belowMinimum,
      alertMessage: data['alert_message'] as String? ?? summary.alertMessage,
      requiredFutureClasses: data['required_future_classes'] as int? ?? summary.requiredFutureClasses,
      estimatedWorkingDays: data['estimated_working_days'] as int? ?? summary.estimatedWorkingDays,
      missableFutureClasses: data['missable_future_classes'] as int? ?? summary.missableFutureClasses,
    );
    print('Updated summary successfully: total=${summary.total}, percentage=${summary.percentage}');
  } catch (e, stack) {
    print('FAILED copyWith summary: $e\n$stack');
  }
}
