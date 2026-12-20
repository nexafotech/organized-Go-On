import 'dart:async';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import '../config/api_config.dart';
import 'certificate_pinning.dart';
import 'http_client_factory.dart';

enum ServerConnectionStatus {
  connected, // HTTP 200 OK
  noInternet, // Device offline / no route to host
  dnsResolutionFailed, // Cannot resolve backend hostname
  connectionRefused, // Host reached but port closed / server down
  timedOut, // Request exceeded timeout
  tlsFailure, // HandshakeException / certificate invalid
  serverError, // HTTP 5xx
  authRequired, // HTTP 401
  forbidden, // HTTP 403
  routeNotFound, // HTTP 404
  unknownError, // Other unexpected errors
}

class ServerConnectionResult {
  final ServerConnectionStatus status;
  final bool isReachable;
  final int? httpStatusCode;
  final String userMessage;
  final String technicalDetail;

  const ServerConnectionResult({
    required this.status,
    required this.isReachable,
    this.httpStatusCode,
    required this.userMessage,
    required this.technicalDetail,
  });

  bool get requiresReauth =>
      status == ServerConnectionStatus.authRequired ||
      status == ServerConnectionStatus.forbidden;

  @override
  String toString() =>
      'ServerConnectionResult(status: $status, reachable: $isReachable, code: $httpStatusCode)';
}

class ServerConnectivityService {
  static const String friendlyUnavailableMessage =
      "We're temporarily unable to connect. Please try again shortly.";

  final http.Client _client;

  ServerConnectivityService({http.Client? client})
      : _client = client ?? createPlatformHttpClient();

  /// Inspects backend availability internally using the /health endpoint.
  /// Keeps user-facing messages clean without exposing internal URLs or diagnostics.
  Future<ServerConnectionResult> checkConnectivity({
    String? customBaseUrl,
    Duration timeout = const Duration(seconds: 8),
  }) async {
    final baseUrl = customBaseUrl ?? ApiConfig.baseUrl;
    String cleanUrl = baseUrl.trim();
    while (cleanUrl.endsWith('/')) {
      cleanUrl = cleanUrl.substring(0, cleanUrl.length - 1);
    }

    final targetUri = Uri.parse('$cleanUrl${ApiConfig.healthCheck}');

    try {
      final response = await _client.get(targetUri).timeout(timeout);
      final code = response.statusCode;

      if (code >= 200 && code < 300) {
        return ServerConnectionResult(
          status: ServerConnectionStatus.connected,
          isReachable: true,
          httpStatusCode: code,
          userMessage: 'Connected to Go-On.',
          technicalDetail: 'HTTP $code OK',
        );
      } else if (code >= 500 && code < 600) {
        return ServerConnectionResult(
          status: ServerConnectionStatus.serverError,
          isReachable: true,
          httpStatusCode: code,
          userMessage: friendlyUnavailableMessage,
          technicalDetail: 'HTTP $code',
        );
      } else if (code == 401) {
        return ServerConnectionResult(
          status: ServerConnectionStatus.authRequired,
          isReachable: true,
          httpStatusCode: 401,
          userMessage: 'Your session has expired. Please sign in again.',
          technicalDetail: 'HTTP 401',
        );
      } else if (code == 403) {
        return ServerConnectionResult(
          status: ServerConnectionStatus.forbidden,
          isReachable: true,
          httpStatusCode: 403,
          userMessage: 'Access denied. Please contact Admin.',
          technicalDetail: 'HTTP 403',
        );
      } else if (code == 404) {
        return ServerConnectionResult(
          status: ServerConnectionStatus.routeNotFound,
          isReachable: true,
          httpStatusCode: 404,
          userMessage: friendlyUnavailableMessage,
          technicalDetail: 'HTTP 404',
        );
      } else {
        return ServerConnectionResult(
          status: ServerConnectionStatus.unknownError,
          isReachable: true,
          httpStatusCode: code,
          userMessage: friendlyUnavailableMessage,
          technicalDetail: 'HTTP $code',
        );
      }
    } on CertificatePinningException {
      return const ServerConnectionResult(
        status: ServerConnectionStatus.tlsFailure,
        isReachable: false,
        userMessage: kSecureConnectionFailedMessage,
        technicalDetail: 'SPKI certificate pin mismatch',
      );
    } on TimeoutException {
      return ServerConnectionResult(
        status: ServerConnectionStatus.timedOut,
        isReachable: false,
        userMessage: friendlyUnavailableMessage,
        technicalDetail: 'Request timed out',
      );
    } on TlsException {
      return const ServerConnectionResult(
        status: ServerConnectionStatus.tlsFailure,
        isReachable: false,
        userMessage:
            'Secure connection could not be verified. Please try again shortly.',
        technicalDetail: 'TLS failure',
      );
    } on SocketException catch (e) {
      final msg = e.message.toLowerCase();
      final osMsg = e.osError?.message.toLowerCase() ?? '';
      final code = e.osError?.errorCode ?? 0;

      if (code == 111 ||
          code == 61 ||
          code == 10061 ||
          msg.contains('refused') ||
          osMsg.contains('refused')) {
        return ServerConnectionResult(
          status: ServerConnectionStatus.connectionRefused,
          isReachable: false,
          userMessage: friendlyUnavailableMessage,
          technicalDetail: 'Connection refused',
        );
      }

      if (msg.contains('failed host lookup') ||
          msg.contains('getaddrinfo') ||
          msg.contains('no address associated')) {
        bool hasGeneralInternet = false;
        try {
          if (!kIsWeb) {
            final probe = await InternetAddress.lookup('google.com')
                .timeout(const Duration(milliseconds: 1500));
            hasGeneralInternet =
                probe.isNotEmpty && probe.first.rawAddress.isNotEmpty;
          }
        } catch (_) {}

        if (!hasGeneralInternet) {
          return const ServerConnectionResult(
            status: ServerConnectionStatus.noInternet,
            isReachable: false,
            userMessage:
                'No internet connection detected. Please check your connection and try again.',
            technicalDetail: 'Device offline',
          );
        } else {
          return const ServerConnectionResult(
            status: ServerConnectionStatus.dnsResolutionFailed,
            isReachable: false,
            userMessage: friendlyUnavailableMessage,
            technicalDetail: 'Host unreachable',
          );
        }
      }

      if (msg.contains('network is unreachable') ||
          msg.contains('network down') ||
          msg.contains('no route to host')) {
        return const ServerConnectionResult(
          status: ServerConnectionStatus.noInternet,
          isReachable: false,
          userMessage:
              'No internet connection detected. Please check your connection and try again.',
          technicalDetail: 'Network unreachable',
        );
      }

      return const ServerConnectionResult(
        status: ServerConnectionStatus.connectionRefused,
        isReachable: false,
        userMessage: friendlyUnavailableMessage,
        technicalDetail: 'Connection unavailable',
      );
    } on http.ClientException catch (e) {
      if (e.toString().contains(kSecureConnectionFailedMessage)) {
        return const ServerConnectionResult(
          status: ServerConnectionStatus.tlsFailure,
          isReachable: false,
          userMessage: kSecureConnectionFailedMessage,
          technicalDetail: 'SPKI certificate pin mismatch',
        );
      }
      return const ServerConnectionResult(
        status: ServerConnectionStatus.connectionRefused,
        isReachable: false,
        userMessage: friendlyUnavailableMessage,
        technicalDetail: 'Connection unavailable',
      );
    } catch (e) {
      if (e.toString().contains(kSecureConnectionFailedMessage)) {
        return const ServerConnectionResult(
          status: ServerConnectionStatus.tlsFailure,
          isReachable: false,
          userMessage: kSecureConnectionFailedMessage,
          technicalDetail: 'SPKI certificate pin mismatch',
        );
      }
      return const ServerConnectionResult(
        status: ServerConnectionStatus.unknownError,
        isReachable: false,
        userMessage: friendlyUnavailableMessage,
        technicalDetail: 'Connection unavailable',
      );
    }
  }
}
