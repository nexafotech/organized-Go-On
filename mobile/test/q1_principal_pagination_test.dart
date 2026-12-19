import 'package:flutter_test/flutter_test.dart';
import 'package:attendance_marker_mobile/core/network/api_client.dart';
import 'package:attendance_marker_mobile/models/principal_models.dart';
import 'package:attendance_marker_mobile/services/principal_service.dart';

class _StubPrincipalApiClient extends ApiClient {
  final List<String> pathsCalled = [];
  final Map<String, dynamic> Function(String path) responder;

  _StubPrincipalApiClient(this.responder);

  @override
  Future<dynamic> get(String path,
      {Map<String, String>? queryParams,
      bool includeAuth = true,
      bool retryOnTimeout = true,
      Duration timeout = const Duration(seconds: 15)}) async {
    pathsCalled.add(path);
    return responder(path);
  }
}

void main() {
  test('ClassAttendanceItem parses students_total and students_truncated', () {
    final json = {
      'class_id': 1,
      'class_name': 'DEPT01-C01',
      'total_enrolled': 60,
      'sessions_today_count': 1,
      'completed_sessions_count': 1,
      'present_count': 55,
      'absent_count': 5,
      'unmarked_count': 0,
      'status_label': 'Completed',
      'students_total': 60,
      'students_truncated': true,
      'students': List.generate(
        20,
        (i) => {
          'student_id': i + 1,
          'roll_number': 'SCL${(i + 1).toString().padLeft(5, '0')}',
          'full_name': 'Scale Student ${i + 1}',
          'status': 'PRESENT',
        },
      ),
    };

    final item = ClassAttendanceItem.fromJson(json);
    expect(item.students.length, 20);
    expect(item.studentsTotal, 60);
    expect(item.studentsTruncated, isTrue);
  });

  test('PrincipalService passes shortage_limit=0 and loads full class roster on demand', () async {
    final stubClient = _StubPrincipalApiClient((path) {
      if (path.contains('class_id=1')) {
        return {
          'date': '2026-12-20',
          'summary': {
            'total_marked_records': 60,
            'present_count': 55,
            'late_count': 0,
            'absent_count': 5,
            'excused_count': 0,
            'attendance_rate': 91.7,
            'total_enrolled': 60,
            'total_scheduled_sessions': 1,
            'completed_sessions': 1,
          },
          'department_groups': [
            {
              'department': 'DEPT01',
              'hod_name': 'HOD DEPT01',
              'total_enrolled': 60,
              'sessions_count': 1,
              'present_count': 55,
              'absent_count': 5,
              'unmarked_count': 0,
              'classes': [
                {
                  'class_id': 1,
                  'class_name': 'DEPT01-C01',
                  'total_enrolled': 60,
                  'sessions_today_count': 1,
                  'completed_sessions_count': 1,
                  'present_count': 55,
                  'absent_count': 5,
                  'unmarked_count': 0,
                  'status_label': 'Completed',
                  'students_total': 60,
                  'students_truncated': false,
                  'students': List.generate(
                    60,
                    (i) => {
                      'student_id': i + 1,
                      'roll_number': 'SCL${(i + 1).toString().padLeft(5, '0')}',
                      'full_name': 'Scale Student ${i + 1}',
                      'status': 'PRESENT',
                    },
                  ),
                }
              ],
            }
          ],
          'classes': [
            {
              'class_id': 1,
              'class_name': 'DEPT01-C01',
              'total_enrolled': 60,
              'sessions_today_count': 1,
              'completed_sessions_count': 1,
              'present_count': 55,
              'absent_count': 5,
              'unmarked_count': 0,
              'status_label': 'Completed',
              'students_total': 60,
              'students_truncated': false,
              'students': List.generate(
                60,
                (i) => {
                  'student_id': i + 1,
                  'roll_number': 'SCL${(i + 1).toString().padLeft(5, '0')}',
                  'full_name': 'Scale Student ${i + 1}',
                  'status': 'PRESENT',
                },
              ),
            }
          ],
          'shortage_students': [],
          'shortage_total_count': 0,
          'shortage_threshold': 75.0,
          'missing_sessions': [],
        };
      }
      return {
        'date': '2026-12-20',
        'summary': {
          'total_marked_records': 0,
          'present_count': 0,
          'late_count': 0,
          'absent_count': 0,
          'excused_count': 0,
          'attendance_rate': 0.0,
          'total_enrolled': 1500,
          'total_scheduled_sessions': 0,
          'completed_sessions': 0,
        },
        'department_groups': [
          {
            'department': 'DEPT01',
            'hod_name': 'HOD DEPT01',
            'total_enrolled': 60,
            'sessions_count': 0,
            'present_count': 0,
            'absent_count': 0,
            'unmarked_count': 0,
            'classes': [
              {
                'class_id': 1,
                'class_name': 'DEPT01-C01',
                'total_enrolled': 60,
                'sessions_today_count': 0,
                'completed_sessions_count': 0,
                'present_count': 0,
                'absent_count': 0,
                'unmarked_count': 0,
                'status_label': 'No sessions today',
                'students_total': 60,
                'students_truncated': true,
                'students': List.generate(
                  20,
                  (i) => {
                    'student_id': i + 1,
                    'roll_number': 'SCL${(i + 1).toString().padLeft(5, '0')}',
                    'full_name': 'Scale Student ${i + 1}',
                    'status': 'NO_SESSIONS',
                  },
                ),
              }
            ],
          }
        ],
        'classes': [
          {
            'class_id': 1,
            'class_name': 'DEPT01-C01',
            'total_enrolled': 60,
            'sessions_today_count': 0,
            'completed_sessions_count': 0,
            'present_count': 0,
            'absent_count': 0,
            'unmarked_count': 0,
            'status_label': 'No sessions today',
            'students_total': 60,
            'students_truncated': true,
            'students': List.generate(
              20,
              (i) => {
                'student_id': i + 1,
                'roll_number': 'SCL${(i + 1).toString().padLeft(5, '0')}',
                'full_name': 'Scale Student ${i + 1}',
                'status': 'NO_SESSIONS',
              },
            ),
          }
        ],
        'shortage_students': List.generate(
          150,
          (i) => {
            'student_id': i + 1,
            'roll_number': 'SCL${(i + 1).toString().padLeft(5, '0')}',
            'full_name': 'Shortage Student ${i + 1}',
            'department': 'DEPT01',
            'class_name': 'DEPT01-C01',
            'year_of_study': 'Year 2',
            'attendance_rate': 50.0,
            'total_periods': 78,
            'present_periods': 39,
          },
        ),
        'shortage_total_count': 150,
        'shortage_threshold': 75.0,
        'missing_sessions': [],
      };
    });

    final svc = PrincipalService(apiClient: stubClient);
    final summary = await svc.fetchAttendanceMonitoring(date: '2026-12-20');
    expect(stubClient.pathsCalled.first, contains('shortage_limit=0'));
    expect(summary!.shortageStudents.length, 150);
    expect(summary.departmentGroups.first.classes.first.students.length, 20);
    expect(summary.departmentGroups.first.classes.first.studentsTotal, 60);
    expect(summary.departmentGroups.first.classes.first.studentsTruncated, isTrue);

    final ok = await svc.fetchFullClassAttendanceStudents(classId: 1, date: '2026-12-20');
    expect(ok, isTrue);
    expect(stubClient.pathsCalled.last, contains('class_id=1'));
    expect(stubClient.pathsCalled.last, contains('student_limit=0'));
    expect(svc.attendanceSummary!.departmentGroups.first.classes.first.students.length, 60);
    expect(svc.attendanceSummary!.departmentGroups.first.classes.first.studentsTruncated, isFalse);
  });
}
