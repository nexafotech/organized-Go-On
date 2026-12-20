import 'package:flutter_test/flutter_test.dart';
import 'package:attendance_marker_mobile/student/screens/student_attendance_report_screen.dart';

void main() {
  group('computeDailyScheduledPeriods (Q4-STU-DAILY-SUNDAY-0PCT)', () {
    test('normal Sunday with no timetable and no records remains 0 (WEEKEND)', () {
      expect(
        computeDailyScheduledPeriods(
          weekday: DateTime.sunday,
          timetableCount: 0,
          recordedCount: 0,
        ),
        0,
      );
    });

    test('Sunday with scheduled timetable entries uses timetableCount', () {
      expect(
        computeDailyScheduledPeriods(
          weekday: DateTime.sunday,
          timetableCount: 2,
          recordedCount: 1,
        ),
        2,
      );
    });

    test('Sunday makeup class with recorded attendance and empty timetable uses recordedCount', () {
      expect(
        computeDailyScheduledPeriods(
          weekday: DateTime.sunday,
          timetableCount: 0,
          recordedCount: 3,
        ),
        3,
      );
    });

    test('weekday uses timetableCount when non-zero, fallback 7 when empty', () {
      expect(
        computeDailyScheduledPeriods(
          weekday: DateTime.monday,
          timetableCount: 5,
          recordedCount: 2,
        ),
        5,
      );
      expect(
        computeDailyScheduledPeriods(
          weekday: DateTime.tuesday,
          timetableCount: 0,
          recordedCount: 0,
        ),
        7,
      );
    });
  });
}
