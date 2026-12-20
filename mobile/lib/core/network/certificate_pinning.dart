import 'dart:convert';
import 'dart:typed_data';
import 'package:crypto/crypto.dart';
import '../config/api_config.dart';

const String kSecureConnectionFailedMessage = 'Secure connection failed';

/// Build-time SPKI SHA-256 pins (comma-separated, e.g.:
/// `--dart-define=GOON_SPKI_PINS=sha256/<primaryBase64>,sha256/<backupBase64>`).
///
/// Production release builds must supply at least two real pins (current + backup)
/// and will fail loudly if placeholders remain.
const String kCompiledSpkiPins = String.fromEnvironment(
  'GOON_SPKI_PINS',
  defaultValue:
      'sha256/PLACEHOLDER_PRIMARY_SPKI_HASH_REPLACE_BEFORE_RELEASE,'
      'sha256/PLACEHOLDER_BACKUP_SPKI_HASH_REPLACE_BEFORE_RELEASE',
);

/// Exception thrown when a TLS certificate's SubjectPublicKeyInfo (SPKI) hash
/// does not match any configured pin, or when a production release is misconfigured.
class CertificatePinningException implements Exception {
  final String message;

  const CertificatePinningException([
    this.message = kSecureConnectionFailedMessage,
  ]);

  @override
  String toString() => message;
}

class _DerElement {
  final int tag;
  final int start;
  final int contentStart;
  final int end;

  const _DerElement({
    required this.tag,
    required this.start,
    required this.contentStart,
    required this.end,
  });
}

_DerElement _readDerElement(Uint8List bytes, int offset, int limit) {
  if (offset >= limit) {
    throw const FormatException('Unexpected end of ASN.1 DER data');
  }
  final int start = offset;
  final int firstTag = bytes[offset++];
  if ((firstTag & 0x1F) == 0x1F) {
    // High-tag-number form: consume continuation octets
    while (true) {
      if (offset >= limit) {
        throw const FormatException('Truncated high-tag ASN.1 DER header');
      }
      final b = bytes[offset++];
      if ((b & 0x80) == 0) break;
    }
  }
  if (offset >= limit) {
    throw const FormatException('Truncated ASN.1 DER length');
  }
  final int lenByte = bytes[offset++];
  int length;
  if ((lenByte & 0x80) == 0) {
    length = lenByte;
  } else {
    final int count = lenByte & 0x7F;
    if (count == 0 || count > 4 || offset + count > limit) {
      throw const FormatException('Invalid ASN.1 DER length octets');
    }
    length = 0;
    for (int i = 0; i < count; i++) {
      length = (length << 8) | bytes[offset++];
    }
  }
  final int contentStart = offset;
  final int end = contentStart + length;
  if (length < 0 || end > limit) {
    throw const FormatException('ASN.1 DER element exceeds container bounds');
  }
  return _DerElement(
    tag: firstTag,
    start: start,
    contentStart: contentStart,
    end: end,
  );
}

/// Extracts the raw ASN.1 DER `SubjectPublicKeyInfo` (SPKI) bytes from a full
/// X.509 certificate DER payload (RFC 5280).
///
/// The SHA-256 of the returned bytes matches:
/// `openssl x509 -in cert.pem -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | openssl base64`
Uint8List extractSpkiFromX509Der(Uint8List certDer) {
  final certSeq = _readDerElement(certDer, 0, certDer.length);
  if (certSeq.tag != 0x30) {
    throw const FormatException('X.509 certificate root is not a SEQUENCE');
  }
  final tbsSeq = _readDerElement(certDer, certSeq.contentStart, certSeq.end);
  if (tbsSeq.tag != 0x30) {
    throw const FormatException('X.509 TBSCertificate is not a SEQUENCE');
  }

  int cursor = tbsSeq.contentStart;
  final int tbsEnd = tbsSeq.end;

  // Optional [0] EXPLICIT Version field (tag 0xA0)
  if (cursor < tbsEnd && certDer[cursor] == 0xA0) {
    final versionElem = _readDerElement(certDer, cursor, tbsEnd);
    cursor = versionElem.end;
  }

  // Skip serialNumber, signature, issuer, validity, subject (5 DER elements)
  for (int i = 0; i < 5; i++) {
    final elem = _readDerElement(certDer, cursor, tbsEnd);
    cursor = elem.end;
  }

  final spkiElem = _readDerElement(certDer, cursor, tbsEnd);
  if (spkiElem.tag != 0x30) {
    throw const FormatException('X.509 SubjectPublicKeyInfo is not a SEQUENCE');
  }
  return Uint8List.sublistView(certDer, spkiElem.start, spkiElem.end);
}

/// Computes the canonical `sha256/<base64>` SPKI pin for an X.509 DER certificate.
String computeSpkiSha256Pin(Uint8List certDer) {
  final spki = extractSpkiFromX509Der(certDer);
  final digest = sha256.convert(spki);
  return 'sha256/${base64.encode(digest.bytes)}';
}

/// Strips optional `sha256/` (or double-slash `sha256//<44-char-b64>`) prefix without
/// corrupting a 44-character SHA-256 Base64 digest whose first character is `'/'`.
String normalizeSpkiPin(String rawPin) {
  String s = rawPin.trim();
  if (s.toLowerCase().startsWith('sha256/')) {
    s = s.substring(7);
    if (s.startsWith('/') && s.length == 45) {
      s = s.substring(1);
    }
  }
  return s.trim();
}

/// Returns true if a pin string looks like an unreplaced placeholder or lacks a
/// valid 256-bit (32-byte) Base64 SHA-256 digest.
bool isPlaceholderOrInvalidSpkiPin(String rawPin) {
  final norm = normalizeSpkiPin(rawPin);
  if (norm.isEmpty) return true;
  final upper = norm.toUpperCase();
  if (upper.contains('PLACEHOLDER') ||
      upper.contains('REPLACE') ||
      upper.contains('DUMMY') ||
      upper.contains('CHANGEME') ||
      upper.contains('TODO') ||
      upper.contains('EXAMPLE')) {
    return true;
  }
  try {
    final decoded = base64.decode(norm);
    return decoded.length != 32;
  } catch (_) {
    return true;
  }
}

class CertificatePinningConfig {
  final String pinnedHost;
  final List<String> rawPins;
  final bool isReleaseMode;
  final bool isWeb;
  final String env;

  CertificatePinningConfig({
    required this.pinnedHost,
    required List<String> pins,
    required this.isReleaseMode,
    required this.isWeb,
    required this.env,
  }) : rawPins = List<String>.unmodifiable(
            pins.map((p) => p.trim()).where((p) => p.isNotEmpty));

  factory CertificatePinningConfig.fromEnvironment({
    bool isReleaseMode = const bool.fromEnvironment('dart.vm.product'),
    bool isWeb = const bool.fromEnvironment('dart.library.js_util'),
    String env = ApiConfig.environment,
    String compiledPins = kCompiledSpkiPins,
    String? productionUrl,
  }) {
    final host = Uri.parse(productionUrl ?? ApiConfig.productionUrl).host;
    final parsed = parsePins(compiledPins);
    return CertificatePinningConfig(
      pinnedHost: host,
      pins: parsed,
      isReleaseMode: isReleaseMode,
      isWeb: isWeb,
      env: env,
    );
  }

  static List<String> parsePins(String raw) {
    return raw
        .split(RegExp(r'[\s,;]+'))
        .map((e) => e.trim())
        .where((e) => e.isNotEmpty)
        .toList(growable: false);
  }

  /// Pinning applies strictly on non-web release builds targeting production.
  /// Debug builds and development builds MUST NOT be pinned.
  bool get isReleasePinningActive =>
      !isWeb && isReleaseMode && env == 'production';

  /// Returns true only when pinning is active AND [host] matches the production API host.
  bool shouldPinHost(String host) {
    if (!isReleasePinningActive) return false;
    return host.trim().toLowerCase() == pinnedHost.trim().toLowerCase() &&
        pinnedHost.trim().isNotEmpty;
  }

  /// Distinct valid (non-placeholder, 32-byte base64) normalized hashes.
  Set<String> get validNormalizedPins => rawPins
      .where((p) => !isPlaceholderOrInvalidSpkiPin(p))
      .map(normalizeSpkiPin)
      .toSet();

  bool get hasPlaceholderPins =>
      rawPins.isEmpty || rawPins.any(isPlaceholderOrInvalidSpkiPin);

  bool get hasRequiredBackupPin => validNormalizedPins.length >= 2;

  /// Throws a loud [StateError] when a production release build still uses
  /// placeholder pins or provides fewer than two distinct key hashes (primary + backup).
  void assertReleasePinsValid() {
    if (!isReleasePinningActive) return;
    if (hasPlaceholderPins || !hasRequiredBackupPin) {
      throw StateError(
        'GO-ON production release build blocked: GOON_SPKI_PINS must contain at '
        'least two valid non-placeholder SHA-256 SPKI hashes (primary + backup) '
        'for $pinnedHost. See docs/CERT_PINNING.md.',
      );
    }
  }

  /// Checks whether [certDer]'s SubjectPublicKeyInfo SHA-256 digest matches at
  /// least one valid configured pin. Never matches against placeholder pins.
  bool matchesCertificateDer(Uint8List certDer) {
    if (hasPlaceholderPins || !hasRequiredBackupPin) {
      return false;
    }
    try {
      final candidate = normalizeSpkiPin(computeSpkiSha256Pin(certDer));
      return validNormalizedPins.contains(candidate);
    } catch (_) {
      return false;
    }
  }

  /// Checks a raw `sha256/<base64>` hash directly (useful for unit tests).
  bool matchesSpkiHash(String candidatePin) {
    if (hasPlaceholderPins || !hasRequiredBackupPin) {
      return false;
    }
    if (isPlaceholderOrInvalidSpkiPin(candidatePin)) {
      return false;
    }
    return validNormalizedPins.contains(normalizeSpkiPin(candidatePin));
  }
}
