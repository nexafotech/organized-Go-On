import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';

import 'package:attendance_marker_mobile/core/network/api_client.dart';
import 'package:attendance_marker_mobile/core/storage/secure_storage.dart';
import 'package:attendance_marker_mobile/faculty/widgets/batch_photo_picker_dialog.dart';
import 'package:attendance_marker_mobile/models/faculty_attendance_model.dart';
import 'package:attendance_marker_mobile/services/faculty_service.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() {
    SecureStorageService.setInMemoryToken('test-jwt-token');
  });

  tearDown(() {
    SecureStorageService.setInMemoryToken(null);
  });

  group('BatchRecognitionResultModel.merge Tests', () {
    test('Deduplicates students, keeps best distance/confidence, sums counts, sorts by rollNumber', () {
      final part1 = BatchRecognitionResultModel(
        totalPhotos: 1,
        photosProcessed: 1,
        photosFailed: 0,
        totalFacesDetected: 2,
        uniqueRecognizedCount: 2,
        recognizedStudents: [
          BatchRecognizedStudent(
            studentId: 102,
            rollNumber: '24CS002',
            name: 'Student B',
            bestDistance: 0.42,
            bestConfidence: 58.0,
            recognizedInPhotosCount: 1,
            sourcePhotos: ['photo_1.jpg'],
          ),
          BatchRecognizedStudent(
            studentId: 101,
            rollNumber: '24CS001',
            name: 'Student A',
            bestDistance: 0.30,
            bestConfidence: 70.0,
            recognizedInPhotosCount: 1,
            sourcePhotos: ['photo_1.jpg'],
          ),
        ],
        photoSummaries: [
          BatchPhotoSummary(
            filename: 'photo_1.jpg',
            facesDetected: 2,
            recognizedCount: 2,
            status: 'SUCCESS',
          ),
        ],
      );

      final part2 = BatchRecognitionResultModel(
        totalPhotos: 1,
        photosProcessed: 1,
        photosFailed: 0,
        totalFacesDetected: 1,
        uniqueRecognizedCount: 1,
        recognizedStudents: [
          BatchRecognizedStudent(
            studentId: 102,
            rollNumber: '24CS002',
            name: 'Student B',
            bestDistance: 0.25,
            bestConfidence: 75.0,
            recognizedInPhotosCount: 1,
            sourcePhotos: ['photo_2.jpg'],
          ),
        ],
        photoSummaries: [
          BatchPhotoSummary(
            filename: 'photo_2.jpg',
            facesDetected: 1,
            recognizedCount: 1,
            status: 'SUCCESS',
          ),
        ],
      );

      final part3 = BatchRecognitionResultModel(
        totalPhotos: 1,
        photosProcessed: 0,
        photosFailed: 1,
        totalFacesDetected: 0,
        uniqueRecognizedCount: 0,
        recognizedStudents: const [],
        photoSummaries: [
          BatchPhotoSummary(
            filename: 'photo_3.jpg',
            facesDetected: 0,
            recognizedCount: 0,
            status: 'ERROR',
            errorDetail: 'Request timed out',
          ),
        ],
      );

      final merged = BatchRecognitionResultModel.merge([part1, part2, part3]);
      expect(merged.totalPhotos, 3);
      expect(merged.photosProcessed, 2);
      expect(merged.photosFailed, 1);
      expect(merged.totalFacesDetected, 3);
      expect(merged.uniqueRecognizedCount, 2);
      expect(merged.photoSummaries.length, 3);

      expect(merged.recognizedStudents[0].rollNumber, '24CS001');
      expect(merged.recognizedStudents[1].rollNumber, '24CS002');
      expect(merged.recognizedStudents[1].recognizedInPhotosCount, 2);
      expect(merged.recognizedStudents[1].bestDistance, 0.25);
      expect(merged.recognizedStudents[1].bestConfidence, 75.0);
      expect(merged.recognizedStudents[1].sourcePhotos, ['photo_1.jpg', 'photo_2.jpg']);
    });
  });

  group('ApiClient 408 Retry & Error Formatting Tests', () {
    test('Retries transient HTTP 408 and recovers cleanly on subsequent attempt', () async {
      int attempts = 0;
      final client = MockClient((request) async {
        attempts++;
        if (attempts == 1) {
          return http.Response('<html>408 Request Timeout</html>', 408);
        }
        return http.Response(
          jsonEncode({
            'total_photos': 1,
            'photos_processed': 1,
            'photos_failed': 0,
            'total_faces_detected': 3,
            'unique_recognized_count': 1,
            'recognized_students': [],
            'photo_summaries': [
              {
                'filename': 'p1.jpg',
                'faces_detected': 3,
                'recognized_count': 1,
                'status': 'SUCCESS',
              }
            ],
          }),
          200,
        );
      });

      final apiClient = ApiClient(httpClient: client);
      final service = FacultyService(apiClient: apiClient);

      final result = await service.batchRecognizePhotos(
        timetableEntryId: 12,
        date: '2026-12-05',
        files: [(filename: 'p1.jpg', bytes: [1, 2, 3])],
      );

      expect(attempts, 2);
      expect(result.photosProcessed, 1);
      expect(result.totalFacesDetected, 3);
    });

    test('Formats persistent 408 clearly instead of generic bad request message', () async {
      int attempts = 0;
      final client = MockClient((request) async {
        attempts++;
        return http.Response('Request Timeout', 408);
      });

      final apiClient = ApiClient(httpClient: client);
      final service = FacultyService(apiClient: apiClient);

      expect(
        () => service.batchRecognizePhotos(
          timetableEntryId: 12,
          date: '2026-12-05',
          files: [(filename: 'p1.jpg', bytes: [1, 2, 3])],
        ),
        throwsA(
          predicate((e) =>
              e is ApiException &&
              e.statusCode == 408 &&
              e.message.contains('timed out')),
        ),
      );
      await Future<void>.delayed(const Duration(seconds: 2));
      expect(attempts, 3);
    });
  });

  group('FacultyService Multi-Photo Chunking Tests', () {
    test('Sends 5 photos as 5 individual requests and merges deduplicated students', () async {
      int requestCount = 0;
      final client = MockClient((request) async {
        requestCount++;
        return http.Response(
          jsonEncode({
            'total_photos': 1,
            'photos_processed': 1,
            'photos_failed': 0,
            'total_faces_detected': 5,
            'unique_recognized_count': 1,
            'recognized_students': [
              {
                'student_id': 77,
                'roll_number': '721025149001',
                'name': 'ABINAYA B',
                'best_distance': 0.5 - (requestCount * 0.02),
                'best_confidence': 50.0 + (requestCount * 2.0),
                'recognized_in_photos_count': 1,
                'source_photos': ['photo_$requestCount.jpg'],
              }
            ],
            'photo_summaries': [
              {
                'filename': 'photo_$requestCount.jpg',
                'faces_detected': 5,
                'recognized_count': 1,
                'status': 'SUCCESS',
              }
            ],
          }),
          200,
        );
      });

      final service = FacultyService(apiClient: ApiClient(httpClient: client));
      final files = List.generate(
        5,
        (i) => (filename: 'photo_${i + 1}.jpg', bytes: [1, 2, 3, i]),
      );

      final result = await service.batchRecognizePhotos(
        timetableEntryId: 10,
        date: '2026-12-05',
        files: files,
      );

      expect(requestCount, 5);
      expect(result.totalPhotos, 5);
      expect(result.photosProcessed, 5);
      expect(result.photosFailed, 0);
      expect(result.totalFacesDetected, 25);
      expect(result.uniqueRecognizedCount, 1);
      expect(result.recognizedStudents.first.recognizedInPhotosCount, 5);
      expect(result.recognizedStudents.first.bestConfidence, 60.0);
    });
  });

  group('BatchPhotoPickerDialog UI Layout Tests', () {
    testWidgets('Renders cleanly on narrow 360px screen without overflow',
        (tester) async {
      tester.view.physicalSize = const Size(360, 800);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      final service = FacultyService();

      await tester.pumpWidget(
        ChangeNotifierProvider<FacultyService>.value(
          value: service,
          child: const MaterialApp(
            home: Scaffold(
              body: BatchPhotoPickerDialog(
                timetableEntryId: 1,
                date: '2026-12-05',
                periodName: 'Period 2',
                className: 'II Year CSE Cyber Security',
                subjectName: 'OOPS',
              ),
            ),
          ),
        ),
      );

      expect(find.text('Batch Photo Attendance'), findsOneWidget);
      expect(find.text('Run Face Recognition (0 photos)'), findsOneWidget);
      expect(tester.takeException(), isNull);
    });
  });
}
