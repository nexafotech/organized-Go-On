import 'package:flutter_test/flutter_test.dart';
import 'package:attendance_marker_mobile/core/utils/formatters.dart';

void main() {
  test('formatAttendancePercentage matches backend display parity', () {
    expect(formatAttendancePercentage(null), '0.0%');
    expect(formatAttendancePercentage(double.nan), '0.0%');
    expect(formatAttendancePercentage(0.0), '0.0%');
    expect(formatAttendancePercentage(100.0), '100.0%');
    expect(formatAttendancePercentage(74.95), '75.0%');
    expect(formatAttendancePercentage(75.04), '75.0%');
  });
}
