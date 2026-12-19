import 'dart:async';
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:attendance_marker_mobile/core/config/api_config.dart';
import 'package:attendance_marker_mobile/core/network/api_client.dart';
import 'package:attendance_marker_mobile/models/admin_biometric_model.dart';
import 'package:attendance_marker_mobile/services/biometric_enrollment_service.dart';
import 'package:attendance_marker_mobile/student/widgets/face_movement_animation.dart';

void main() {
  group('GO-ON Master Audit Flutter Regression Tests', () {
    test('ApiClient does NOT retry POST on TimeoutException (prevents duplicate attendance)', () async {
      int attempts = 0;
      final mockClient = MockClient((request) async {
        attempts++;
        throw TimeoutException('Simulated timeout');
      });

      final api = ApiClient(httpClient: mockClient);
      await expectLater(
        () => api.post('/api/v1/faculty/attendance/submit', body: {}, includeAuth: false),
        throwsA(predicate((e) => e is ApiException && e.statusCode == 408)),
      );
      expect(attempts, 1);
    });

    test('ApiClient DOES retry idempotent GET on TimeoutException', () async {
      int attempts = 0;
      final mockClient = MockClient((request) async {
        attempts++;
        if (attempts == 1) {
          throw TimeoutException('Simulated transient GET timeout');
        }
        return http.Response(jsonEncode({'ok': true}), 200);
      });

      final api = ApiClient(httpClient: mockClient);
      final res = await api.get('/api/v1/health', includeAuth: false);
      expect(attempts, 2);
      expect(res['ok'], true);
    });

    test('StudentPhotoItemModel supports disk-only unclaimed files via filename photoRef', () {
      final diskOnly = StudentPhotoItemModel.fromJson({
        'embedding_id': null,
        'filename': 'photo 1.jpg',
        'image_path': 'data/student_faces/24CS01/photo 1.jpg',
      });
      expect(diskOnly.embeddingId, isNull);
      expect(diskOnly.photoRef, 'photo%201.jpg');
      expect(
        ApiConfig.adminStudentPhotoImage(10, diskOnly.photoRef),
        '/api/v1/admin/students/10/photos/photo%201.jpg/image',
      );
      expect(
        ApiConfig.adminStudentDeletePhoto(10, 42),
        '/api/v1/admin/students/10/photos/42',
      );
    });

    test('BiometricEnrollmentService.clearValidation clears validation and error state', () {
      final svc = BiometricEnrollmentService(
        apiClient: ApiClient(httpClient: MockClient((_) async => http.Response('{}', 200))),
      );
      svc.clearValidation();
      expect(svc.lastValidation, isNull);
      expect(svc.errorMessage, isNull);
    });

    testWidgets('FacePoseSelectorRow renders poses and highlights active selection', (tester) async {
      FaceMovementPose? tapped;
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: FacePoseSelectorRow(
              currentPose: FaceMovementPose.front,
              completedSteps: const ['FRONTAL'],
              onPoseSelected: (p) => tapped = p,
            ),
          ),
        ),
      );
      expect(find.text('Front'), findsOneWidget);
      expect(find.text('Left'), findsOneWidget);
      expect(find.text('Right'), findsOneWidget);
      await tester.tap(find.text('Left'));
      await tester.pump();
      expect(tapped, FaceMovementPose.left);
    });
  });
}
