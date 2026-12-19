import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:attendance_marker_mobile/models/student_model.dart';
import 'package:attendance_marker_mobile/widgets/attendance/daily_schedule_card.dart';
import 'package:attendance_marker_mobile/widgets/attendance/attendance_summary_card.dart';

void main() {
  group('Daily Attendance Reconciliation Tests', () {
    testWidgets('AttendanceSummaryCard safely clamps and never displays 10 / 7 attended', (tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: AttendanceSummaryCard(
              percentage: 71.4,
              total: 7,
              present: 10, // Attempted overflow
              absent: 2,
              od: 0,
              status: 'OK',
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Must never find '10 / 7 attended'
      expect(find.text('10 / 7 attended'), findsNothing);
      // Must find clamped '7 / 7 attended'
      expect(find.text('7 / 7 attended'), findsOneWidget);
    });

    testWidgets('DailyScheduleCard strictly renders 7 periods for Friday schedule and separates multi-period lab', (tester) async {
      final List<TimetableItemModel> timetable = [
        TimetableItemModel(
          dayOfWeek: 'Friday',
          periodNumber: 1,
          subjectCode: 'DS',
          subjectName: 'Data Structures',
          startTime: '09:10',
          endTime: '10:00',
        ),
        TimetableItemModel(
          dayOfWeek: 'Friday',
          periodNumber: 2,
          subjectCode: 'FDS',
          subjectName: 'Foundations of Data Science',
          startTime: '10:00',
          endTime: '10:50',
        ),
        TimetableItemModel(
          dayOfWeek: 'Friday',
          periodNumber: 3,
          subjectCode: 'JAVA LAB',
          subjectName: 'Java Programming Laboratory',
          startTime: '11:10',
          endTime: '12:00',
        ),
        TimetableItemModel(
          dayOfWeek: 'Friday',
          periodNumber: 4,
          subjectCode: 'JAVA LAB',
          subjectName: 'Java Programming Laboratory',
          startTime: '12:00',
          endTime: '12:50',
        ),
        TimetableItemModel(
          dayOfWeek: 'Friday',
          periodNumber: 5,
          subjectCode: 'TWM',
          subjectName: 'Tutor Ward Meeting',
          startTime: '13:40',
          endTime: '14:30',
        ),
        TimetableItemModel(
          dayOfWeek: 'Friday',
          periodNumber: 6,
          subjectCode: 'DMC',
          subjectName: 'Discrete Mathematics for Computing',
          startTime: '14:30',
          endTime: '15:20',
        ),
        TimetableItemModel(
          dayOfWeek: 'Friday',
          periodNumber: 7,
          subjectCode: 'OOPS',
          subjectName: 'Object Oriented Programming Systems',
          startTime: '15:20',
          endTime: '16:10',
        ),
      ];

      final entry = DateWiseEntryModel(
        date: '2026-10-23',
        periods: [
          PeriodEntryModel(periodNumber: 1, subjectCode: 'DS', status: 'PRESENT'),
          PeriodEntryModel(periodNumber: 2, subjectCode: 'FDS', status: 'PRESENT'),
          PeriodEntryModel(periodNumber: 3, subjectCode: 'JAVA LAB', status: 'PRESENT'),
          PeriodEntryModel(periodNumber: 4, subjectCode: 'JAVA LAB', status: 'ABSENT'),
          PeriodEntryModel(periodNumber: 5, subjectCode: 'TWM', status: 'PRESENT'),
          PeriodEntryModel(periodNumber: 6, subjectCode: 'DMC', status: 'ABSENT'),
          PeriodEntryModel(periodNumber: 7, subjectCode: 'OOPS', status: 'PRESENT'),
        ],
      );

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(
              child: DailyScheduleCard(
                entry: entry,
                timetable: timetable,
                selectedDate: DateTime(2026, 10, 23),
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Headline should say missed 2 classes today (Period 4 and Period 6)
      expect(
        find.byWidgetPredicate((w) => w is RichText && w.text.toPlainText().contains('You missed 2 classes today.')),
        findsOneWidget,
      );

      // Multi-period lab: JAVA LAB should appear twice (P3 and P4)
      expect(find.text('JAVA LAB'), findsNWidgets(2));
    });
  });
}
