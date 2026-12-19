import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:attendance_marker_mobile/core/network/api_client.dart';
import 'package:attendance_marker_mobile/core/storage/secure_storage.dart';

void main() {
  group('Session Preservation & Biometric Protection Tests', () {
    setUp(() {
      SecureStorageService.setInMemoryToken(null);
    });

    tearDown(() {
      SecureStorageService.setInMemoryToken(null);
    });

    test('SecureStorageService retains in-memory token across lookups',
        () async {
      SecureStorageService.setInMemoryToken('test_jwt_session_token_12345');
      final storage = SecureStorageService();
      final token = await storage.getAccessToken();
      expect(token, equals('test_jwt_session_token_12345'));
    });

    test(
        'ApiClient._getHeaders throws ApiException(0) if token missing, preventing unauthenticated 401 session wipe',
        () async {
      SecureStorageService.setInMemoryToken(null);
      final client = ApiClient(
        httpClient: MockClient((request) async => http.Response(
            '{"detail": "Authentication credentials were not provided"}', 401)),
      );

      // Attempting protected get with no token should fail locally with code 0, NOT hit server or trigger logout
      bool unauthorizedCalled = false;
      client.onUnauthorized = () {
        unauthorizedCalled = true;
      };

      try {
        await client.get('/api/v1/student/enrollment-status',
            includeAuth: true);
        fail('Expected ApiException');
      } on ApiException catch (e) {
        expect(e.statusCode, equals(0));
        expect(e.message, contains('Authentication credentials not loaded'));
      }
      expect(unauthorizedCalled, isFalse);
    });

    test(
        'ApiClient._processResponse ignores 401 "Authentication credentials were not provided" without triggering onUnauthorized',
        () async {
      bool unauthorizedTriggered = false;
      final client = ApiClient(
        httpClient: MockClient((request) async {
          return http.Response(
            jsonEncode(
                {'detail': 'Authentication credentials were not provided'}),
            401,
          );
        }),
      );
      client.onUnauthorized = () {
        unauthorizedTriggered = true;
      };

      SecureStorageService.setInMemoryToken('dummy_token');

      try {
        await client.get('/api/v1/student/enroll-face/status',
            includeAuth: true);
      } on ApiException catch (e) {
        expect(e.statusCode, equals(401));
        expect(e.message, contains('Authentication credentials not provided'));
      }

      // Crucial: session must NOT be destroyed on missing-credentials response
      expect(unauthorizedTriggered, isFalse);
    });

    test(
        'ApiClient._processResponse triggers onUnauthorized ONLY on genuine token revocation/expiration',
        () async {
      bool unauthorizedTriggered = false;
      final client = ApiClient(
        httpClient: MockClient((request) async {
          return http.Response(
            jsonEncode({'detail': 'Invalid or expired session token'}),
            401,
          );
        }),
      );
      client.onUnauthorized = () {
        unauthorizedTriggered = true;
      };

      SecureStorageService.setInMemoryToken('dummy_token');

      try {
        await client.get('/api/v1/student/enroll-face/status',
            includeAuth: true);
      } on ApiException catch (e) {
        expect(e.statusCode, equals(401));
      }

      // Authentic expiration must trigger reauthentication
      expect(unauthorizedTriggered, isTrue);
    });
  });
}
