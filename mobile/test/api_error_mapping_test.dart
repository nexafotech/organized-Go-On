import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

import 'package:attendance_marker_mobile/core/network/api_client.dart';
import 'package:attendance_marker_mobile/services/biometric_enrollment_service.dart';
import 'package:attendance_marker_mobile/student/screens/biometric_enrollment_screen.dart';

void main() {
  test('ApiClient.describeError distinguishes offline/timeout, 503, 401, and 500', () {
    final offline = ApiClient.describeError(ApiException(0, kTemporarilyUnavailableMessage));
    expect(offline.title, 'Unable to Connect');
    expect(offline.isNetwork, isTrue);

    final timeout = ApiClient.describeError(ApiException(408, 'Timed out'));
    expect(timeout.title, 'Request Timed Out');
    expect(timeout.isNetwork, isTrue);

    final svc503 = ApiClient.describeError(
      ApiException(503, 'Face recognition engine is currently unavailable on this server.'),
    );
    expect(svc503.title, 'Service Unavailable');
    expect(svc503.isNetwork, isFalse);
    expect(svc503.message, contains('connection is working'));
    expect(svc503.message, contains('Face recognition engine'));

    final auth401 = ApiClient.describeError(ApiException(401, 'Expired'));
    expect(auth401.title, 'Session Expired');
    expect(auth401.isNetwork, isFalse);

    final srv500 = ApiClient.describeError(ApiException(500, 'Boom'));
    expect(srv500.title, 'Server Error');
    expect(srv500.isNetwork, isFalse);
    expect(srv500.message, contains('HTTP 500'));
  });

  testWidgets('BiometricEnrollmentScreen renders Service Unavailable (not Unable to Connect) on 503', (tester) async {
    final fakeClient = _StubApiClient(
      ApiException(503, 'Face recognition engine is currently unavailable on this server.'),
    );
    final service = BiometricEnrollmentService(apiClient: fakeClient);
    await service.fetchEnrollmentStatus();

    await tester.pumpWidget(
      MaterialApp(
        home: ChangeNotifierProvider<BiometricEnrollmentService>.value(
          value: service,
          child: const BiometricEnrollmentScreen(),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Service Unavailable'), findsOneWidget);
    expect(find.textContaining('connection is working'), findsOneWidget);
    expect(find.text('Unable to Connect'), findsNothing);
    expect(find.text('Retry'), findsOneWidget);
  });
}

class _StubApiClient extends ApiClient {
  final ApiException toThrow;
  _StubApiClient(this.toThrow);

  @override
  Future<dynamic> get(
    String path, {
    Map<String, String>? queryParams,
    bool includeAuth = true,
    Duration timeout = const Duration(seconds: 15),
    bool retryOnTimeout = true,
  }) async {
    throw toThrow;
  }
}
