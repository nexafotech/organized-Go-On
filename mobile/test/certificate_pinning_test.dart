import 'dart:convert';
import 'dart:typed_data';
import 'package:attendance_marker_mobile/core/network/api_client.dart';
import 'package:attendance_marker_mobile/core/network/certificate_pinning.dart';
import 'package:attendance_marker_mobile/core/network/http_client_factory_io.dart';
import 'package:crypto/crypto.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

Uint8List _derTlv(int tag, List<int> content) {
  final len = content.length;
  final List<int> out = [tag];
  if (len < 128) {
    out.add(len);
  } else if (len < 256) {
    out.addAll([0x81, len]);
  } else {
    out.addAll([0x82, (len >> 8) & 0xFF, len & 0xFF]);
  }
  out.addAll(content);
  return Uint8List.fromList(out);
}

/// Builds a structurally valid X.509 v3 (or v1 when [includeVersion] is false)
/// DER certificate wrapping the given SPKI payload bytes.
Uint8List _buildTestX509Der({
  required List<int> spkiInnerBytes,
  bool includeVersion = true,
}) {
  final spki = _derTlv(0x30, spkiInnerBytes);
  final version = _derTlv(0xA0, _derTlv(0x02, [0x02])); // v3 = 2
  final serial = _derTlv(0x02, [0x01, 0x02, 0x03]);
  final sigAlg = _derTlv(0x30, [0x06, 0x03, 0x55, 0x04, 0x03]);
  final issuer = _derTlv(0x30, []);
  final validity = _derTlv(0x30, []);
  final subject = _derTlv(0x30, []);

  final tbsFields = <int>[
    if (includeVersion) ...version,
    ...serial,
    ...sigAlg,
    ...issuer,
    ...validity,
    ...subject,
    ...spki,
  ];
  final tbs = _derTlv(0x30, tbsFields);
  final sigVal = _derTlv(0x03, [0x00, 0xAA, 0xBB]);
  return _derTlv(0x30, [...tbs, ...sigAlg, ...sigVal]);
}

String _expectedPinForSpki(List<int> spkiInnerBytes) {
  final spki = _derTlv(0x30, spkiInnerBytes);
  return 'sha256/${base64.encode(sha256.convert(spki).bytes)}';
}

void main() {
  final primarySpkiBody = List<int>.generate(40, (i) => (i + 1) & 0xFF);
  final backupSpkiBody = List<int>.generate(40, (i) => (i + 99) & 0xFF);
  final rogueSpkiBody = List<int>.generate(40, (i) => (255 - i) & 0xFF);

  final primaryCertV3 = _buildTestX509Der(spkiInnerBytes: primarySpkiBody);
  final backupCertV1 = _buildTestX509Der(
    spkiInnerBytes: backupSpkiBody,
    includeVersion: false,
  );
  final rogueCertV3 = _buildTestX509Der(spkiInnerBytes: rogueSpkiBody);

  final primaryPin = _expectedPinForSpki(primarySpkiBody);
  final backupPin = _expectedPinForSpki(backupSpkiBody);

  group('ASN.1 SPKI Extraction & Pin Matching', () {
    test('extracts exact SPKI SEQUENCE from X.509 v3 and v1 DER certificates',
        () {
      expect(computeSpkiSha256Pin(primaryCertV3), equals(primaryPin));
      expect(computeSpkiSha256Pin(backupCertV1), equals(backupPin));
    });

    test('matches primary and backup SPKI hashes regardless of prefix style',
        () {
      // Base64 SHA-256 whose first character is legitimately '/'
      const slashLeadingPin =
          'sha256//DVrurASQJVeyUynbrUA2j6tbugUjM9Q1RCBUuo9H84=';
      expect(
        normalizeSpkiPin(slashLeadingPin),
        equals('/DVrurASQJVeyUynbrUA2j6tbugUjM9Q1RCBUuo9H84='),
      );
      expect(isPlaceholderOrInvalidSpkiPin(slashLeadingPin), isFalse);

      final config = CertificatePinningConfig(
        pinnedHost: 'goonapi.catalystappsail.in',
        pins: [
          primaryPin,
          backupPin.replaceFirst('sha256/', 'sha256//'),
          slashLeadingPin,
        ],
        isReleaseMode: true,
        isWeb: false,
        env: 'production',
      );

      expect(config.hasPlaceholderPins, isFalse);
      expect(config.hasRequiredBackupPin, isTrue);
      expect(config.matchesCertificateDer(primaryCertV3), isTrue);
      expect(config.matchesCertificateDer(backupCertV1), isTrue);
      expect(config.matchesCertificateDer(rogueCertV3), isFalse);
      expect(config.matchesSpkiHash(primaryPin), isTrue);
      expect(config.matchesSpkiHash(backupPin), isTrue);
      expect(config.matchesSpkiHash(slashLeadingPin), isTrue);
      expect(config.matchesSpkiHash(_expectedPinForSpki(rogueSpkiBody)), isFalse);
    });

    test('malformed certificate DER fails closed without throwing unhandled', () {
      final config = CertificatePinningConfig(
        pinnedHost: 'goonapi.catalystappsail.in',
        pins: [primaryPin, backupPin],
        isReleaseMode: true,
        isWeb: false,
        env: 'production',
      );
      expect(config.matchesCertificateDer(Uint8List.fromList([0x30, 0x05, 0x01])),
          isFalse);
      expect(() => extractSpkiFromX509Der(Uint8List.fromList([0x04, 0x01, 0x00])),
          throwsFormatException);
    });
  });

  group('Environment & Host Pinning Policy', () {
    test('pins ONLY production API host in non-web production release mode', () {
      final prodRelease = CertificatePinningConfig(
        pinnedHost: 'goonapi.catalystappsail.in',
        pins: [primaryPin, backupPin],
        isReleaseMode: true,
        isWeb: false,
        env: 'production',
      );
      expect(prodRelease.shouldPinHost('goonapi.catalystappsail.in'), isTrue);
      expect(prodRelease.shouldPinHost('GOONAPI.CATALYSTAPPSAIL.IN'), isTrue);
      expect(prodRelease.shouldPinHost('other.example.com'), isFalse);
      expect(
        prodRelease.shouldPinHost(
            'go-on-backend-50047625121.development.catalystappsail.in'),
        isFalse,
      );

      final debugConfig = CertificatePinningConfig(
        pinnedHost: 'goonapi.catalystappsail.in',
        pins: [primaryPin, backupPin],
        isReleaseMode: false,
        isWeb: false,
        env: 'production',
      );
      expect(debugConfig.isReleasePinningActive, isFalse);
      expect(debugConfig.shouldPinHost('goonapi.catalystappsail.in'), isFalse);

      final devRelease = CertificatePinningConfig(
        pinnedHost: 'goonapi.catalystappsail.in',
        pins: [primaryPin, backupPin],
        isReleaseMode: true,
        isWeb: false,
        env: 'development',
      );
      expect(devRelease.isReleasePinningActive, isFalse);
      expect(devRelease.shouldPinHost('goonapi.catalystappsail.in'), isFalse);

      final webRelease = CertificatePinningConfig(
        pinnedHost: 'goonapi.catalystappsail.in',
        pins: [primaryPin, backupPin],
        isReleaseMode: true,
        isWeb: true,
        env: 'production',
      );
      expect(webRelease.isReleasePinningActive, isFalse);
      expect(webRelease.shouldPinHost('goonapi.catalystappsail.in'), isFalse);
    });

    test('fails loudly in production release when placeholders or <2 pins used',
        () {
      final defaultConfig = CertificatePinningConfig.fromEnvironment(
        isReleaseMode: true,
        isWeb: false,
        env: 'production',
      );
      expect(defaultConfig.hasPlaceholderPins, isTrue);
      expect(() => defaultConfig.assertReleasePinsValid(), throwsStateError);
      expect(defaultConfig.matchesCertificateDer(primaryCertV3), isFalse);

      final singlePinConfig = CertificatePinningConfig(
        pinnedHost: 'goonapi.catalystappsail.in',
        pins: [primaryPin],
        isReleaseMode: true,
        isWeb: false,
        env: 'production',
      );
      expect(singlePinConfig.hasRequiredBackupPin, isFalse);
      expect(() => singlePinConfig.assertReleasePinsValid(), throwsStateError);
      expect(singlePinConfig.matchesCertificateDer(primaryCertV3), isFalse);

      // Debug builds with default placeholders do NOT throw or pin
      final debugDefault = CertificatePinningConfig.fromEnvironment(
        isReleaseMode: false,
        isWeb: false,
        env: 'production',
      );
      expect(() => debugDefault.assertReleasePinsValid(), returnsNormally);
    });

    test('createPlatformHttpClient returns standard unpinned client in debug',
        () {
      final debugClient = createPlatformHttpClient(
        pinningConfig: CertificatePinningConfig.fromEnvironment(
          isReleaseMode: false,
          isWeb: false,
          env: 'production',
        ),
      );
      expect(debugClient, isA<http.Client>());
      debugClient.close();
    });
  });

  group('Pin Mismatch Failure Path & No Unpinned Fallback', () {
    test(
        'ApiClient fails immediately with "Secure connection failed" and zero retries',
        () async {
      int attempts = 0;
      final mockClient = MockClient((request) async {
        attempts++;
        throw const CertificatePinningException(kSecureConnectionFailedMessage);
      });

      final apiClient = ApiClient(httpClient: mockClient);

      late ApiException caught;
      try {
        await apiClient.get('/health', includeAuth: false);
        fail('Expected ApiException on SPKI pin mismatch');
      } on ApiException catch (e) {
        caught = e;
      }

      expect(attempts, equals(1),
          reason: 'Pin mismatch must never retry or fall back unpinned');
      expect(caught.statusCode, equals(0));
      expect(caught.message, equals('Secure connection failed'));
      expect(caught.reasonCode, equals('CERT_PIN_MISMATCH'));

      final uiError = ApiClient.describeError(caught);
      expect(uiError.title, equals('Security Error'));
      expect(uiError.message, equals('Secure connection failed'));
    });

    test('ServerConnectivityService reports tlsFailure with "Secure connection failed"',
        () async {
      final mockClient = MockClient((request) async {
        throw const CertificatePinningException(kSecureConnectionFailedMessage);
      });
      final connectivity = ServerConnectivityService(client: mockClient);
      final res =
          await connectivity.checkConnectivity(customBaseUrl: 'https://goonapi.catalystappsail.in');
      expect(res.status, equals(ServerConnectionStatus.tlsFailure));
      expect(res.isReachable, isFalse);
      expect(res.userMessage, equals('Secure connection failed'));
    });
  });
}
