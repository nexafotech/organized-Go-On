import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:flutter/foundation.dart' show kIsWeb, visibleForTesting;
import 'package:http/http.dart' as http;
import 'package:http_parser/http_parser.dart';
import '../config/api_config.dart';
import '../storage/secure_storage.dart';
import 'certificate_pinning.dart';
import 'http_client_factory.dart';
import 'server_connectivity.dart';

export 'server_connectivity.dart';

const String kTemporarilyUnavailableMessage =
    "We're temporarily unable to connect. Please try again shortly.";

class ApiErrorPresentation {
  final int statusCode;
  final String title;
  final String message;
  final bool isNetwork;

  const ApiErrorPresentation({
    required this.statusCode,
    required this.title,
    required this.message,
    required this.isNetwork,
  });
}

class ApiException implements Exception {
  final int statusCode;
  final String message;
  final String? reasonCode;

  ApiException(this.statusCode, this.message, {this.reasonCode});

  bool get isOfflineOrTimeout => statusCode == 0 || statusCode == 408;
  bool get isServiceUnavailable => statusCode == 503;
  bool get isSessionExpired => statusCode == 401;
  bool get isServerError => statusCode >= 500 && statusCode != 503;

  @override
  String toString() => 'ApiException($statusCode): $message';
}

class ApiClient {
  /// Global fallback handler when any service client receives a fatal 401 expiry/revocation.
  static Function()? globalOnUnauthorized;

  /// Callback invoked when an active session loses credentials (e.g. cleared Web cookie)
  /// without disturbing unit-test mocks that only wire [onUnauthorized].
  static Function()? globalOnSessionInvalidated;

  /// Test-only switch so VM unit tests can exercise Web HttpOnly-cookie behavior
  /// (`!kIsWeb` missing-Bearer bypass in [_getHeaders]).
  @visibleForTesting
  static bool simulateWebCookieAuth = false;

  /// Maps an [ApiException] or generic error into distinct user-facing states
  /// so HTTP 503 / 401 / 500 are never collapsed into "Unable to Connect".
  static ApiErrorPresentation describeError(Object error,
      {int? statusCode, String? fallbackMessage}) {
    final int code =
        error is ApiException ? error.statusCode : (statusCode ?? 0);
    final String raw = error is ApiException
        ? error.message
        : (fallbackMessage ?? error.toString());

    if (code == 401) {
      return const ApiErrorPresentation(
        statusCode: 401,
        title: 'Session Expired',
        message: 'Your session has expired. Please sign in again.',
        isNetwork: false,
      );
    }
    if (code == 503) {
      final hasDetail = raw.isNotEmpty &&
          raw != kTemporarilyUnavailableMessage &&
          !raw.toLowerCase().contains('unable to connect');
      final msg = hasDetail
          ? 'Your connection is working, but this service is currently unavailable. $raw'
          : 'Your connection is working, but this service is temporarily unavailable. Please try again later.';
      return ApiErrorPresentation(
        statusCode: 503,
        title: 'Service Unavailable',
        message: msg,
        isNetwork: false,
      );
    }
    if (code >= 500) {
      return ApiErrorPresentation(
        statusCode: code,
        title: 'Server Error',
        message:
            'The server encountered an unexpected error (HTTP $code). Please try again shortly.',
        isNetwork: false,
      );
    }
    if (code == 408) {
      return const ApiErrorPresentation(
        statusCode: 408,
        title: 'Request Timed Out',
        message:
            'Request timed out while waiting for the server. Please try again.',
        isNetwork: true,
      );
    }
    if (error is ApiException && error.reasonCode == 'CERT_PIN_MISMATCH') {
      return const ApiErrorPresentation(
        statusCode: 0,
        title: 'Security Error',
        message: kSecureConnectionFailedMessage,
        isNetwork: true,
      );
    }
    if (code == 0) {
      return const ApiErrorPresentation(
        statusCode: 0,
        title: 'Unable to Connect',
        message: kTemporarilyUnavailableMessage,
        isNetwork: true,
      );
    }
    return ApiErrorPresentation(
      statusCode: code,
      title: 'Request Failed',
      message: raw.isNotEmpty ? raw : 'Request could not be completed.',
      isNetwork: false,
    );
  }

  http.Client _httpClient;
  final bool _hasCustomHttpClient;
  final SecureStorageService _secureStorage;
  Function()? onUnauthorized;

  ApiClient({
    http.Client? httpClient,
    SecureStorageService? secureStorage,
    this.onUnauthorized,
  })  : _httpClient = httpClient ?? createPlatformHttpClient(),
        _hasCustomHttpClient = httpClient != null,
        _secureStorage = secureStorage ?? SecureStorageService();

  void _recycleDefaultHttpClient() {
    if (_hasCustomHttpClient) return;
    try {
      _httpClient.close();
    } catch (_) {}
    _httpClient = createPlatformHttpClient();
  }

  Uri _buildUri(String path, [Map<String, String>? queryParams]) {
    if (path.startsWith('http://') || path.startsWith('https://')) {
      final Uri parsed = Uri.parse(path);
      if (queryParams != null && queryParams.isNotEmpty) {
        final Map<String, String> merged = {
          ...parsed.queryParameters,
          ...queryParams
        };
        return parsed.replace(queryParameters: merged);
      }
      return parsed;
    }
    final String cleanPath = path.startsWith('/') ? path : '/$path';
    final String urlStr = '${ApiConfig.baseUrl}$cleanPath';
    final Uri baseUri = Uri.parse(urlStr);
    if (queryParams != null && queryParams.isNotEmpty) {
      return baseUri.replace(queryParameters: queryParams);
    }
    return baseUri;
  }

  Future<String?> getAccessToken() => _secureStorage.getAccessToken();

  Future<ServerConnectionResult> checkBackendReachability({
    String? customBaseUrl,
    Duration timeout = const Duration(seconds: 4),
  }) {
    return ServerConnectivityService(client: _httpClient).checkConnectivity(
      customBaseUrl: customBaseUrl,
      timeout: timeout,
    );
  }

  Future<List<int>> getBytes(String path, {bool includeAuth = true}) async {
    return _executeWithRetry(() async {
      final uri = _buildUri(path);
      final headers = await _getHeaders(includeAuth: includeAuth, isJson: false);
      final response = await _httpClient
          .get(uri, headers: headers)
          .timeout(const Duration(seconds: 30));
      if (response.statusCode == 401) {
        _processResponse(response, isAuthRequest: !includeAuth);
      }
      if (response.statusCode >= 200 && response.statusCode < 300) {
        return response.bodyBytes;
      }
      if (response.statusCode == 502 ||
          response.statusCode == 503 ||
          response.statusCode == 504) {
        throw ApiException(response.statusCode, kTemporarilyUnavailableMessage);
      }
      String errorMsg = 'Unable to download file.';
      try {
        final body = jsonDecode(response.body);
        if (body is Map && body.containsKey('detail')) {
          final d = body['detail'];
          if (d is String) {
            errorMsg = d;
          } else if (d is Map && d.containsKey('message')) {
            errorMsg = d['message'].toString();
          } else {
            errorMsg = jsonEncode(d);
          }
        }
      } catch (_) {}
      throw ApiException(response.statusCode, errorMsg);
    });
  }

  Future<Map<String, String>> _getHeaders(
      {bool includeAuth = true, bool isJson = true}) async {
    final Map<String, String> headers = {};
    if (isJson) {
      headers['Content-Type'] = 'application/json';
      headers['Accept'] = 'application/json';
    }
    headers['Cache-Control'] = 'no-cache, no-store, must-revalidate';
    headers['Pragma'] = 'no-cache';
    if (includeAuth) {
      final token = await _secureStorage.getAccessToken();
      if (token != null && token.isNotEmpty) {
        headers['Authorization'] = 'Bearer $token';
      } else if (!(kIsWeb || simulateWebCookieAuth)) {
        throw ApiException(
            0, 'Authentication credentials not loaded. Please try again.');
      }
      // On Web, BrowserClient(withCredentials=true) sends HttpOnly session cookie automatically.
    }
    return headers;
  }

  dynamic _processResponse(http.Response response,
      {bool isAuthRequest = false}) {
    if (response.statusCode == 401) {
      String errorMsg = isAuthRequest
          ? 'Incorrect login ID or password.'
          : 'Your session has expired. Please sign in again.';
      bool shouldTriggerUnauthorized = !isAuthRequest;

      try {
        final body = jsonDecode(response.body);
        if (body is Map && body.containsKey('detail')) {
          final detail = body['detail'].toString();
          if (detail.contains('Authentication credentials were not provided') ||
              detail.contains('Not authenticated')) {
            errorMsg = 'Authentication credentials not provided. Please retry.';
            shouldTriggerUnauthorized = false;
          } else if (detail.toLowerCase().contains('credential') ||
              detail.toLowerCase().contains('incorrect')) {
            errorMsg = 'Incorrect login ID or password.';
            shouldTriggerUnauthorized = false;
          } else if (!isAuthRequest &&
              (detail.contains('validate') ||
                  detail.contains('expired') ||
                  detail.contains('revoked'))) {
            errorMsg = 'Your session has expired. Please sign in again.';
            shouldTriggerUnauthorized = true;
          } else if (detail.isNotEmpty) {
            errorMsg = detail;
          }
        }
      } catch (_) {}

      if (shouldTriggerUnauthorized) {
        final handler = onUnauthorized ?? globalOnUnauthorized;
        handler?.call();
      } else if (!isAuthRequest) {
        globalOnSessionInvalidated?.call();
      }
      throw ApiException(401, errorMsg);
    }

    if (response.statusCode == 403) {
      String errorMsg = 'Your account is disabled. Please contact Admin.';
      try {
        final body = jsonDecode(response.body);
        if (body is Map && body.containsKey('detail')) {
          final detail = body['detail'].toString();
          if (detail.toLowerCase().contains('locked')) {
            errorMsg =
                'Your account is temporarily locked. Please try again later or contact Admin.';
          } else if (detail.toLowerCase().contains('disabled') ||
              detail.toLowerCase().contains('deactivated')) {
            errorMsg = 'Your account is disabled. Please contact Admin.';
          } else if (detail.isNotEmpty) {
            errorMsg = detail;
          }
        }
      } catch (_) {}
      throw ApiException(403, errorMsg);
    }

    if (response.statusCode >= 200 && response.statusCode < 300) {
      if (response.body.isEmpty) return {};
      return jsonDecode(response.body);
    }

    String errorMsg = kTemporarilyUnavailableMessage;
    int effectiveStatus = response.statusCode;
    if (response.statusCode == 408) {
      errorMsg =
          'Request timed out while waiting for the server. Please try again.';
    } else if (response.statusCode < 500) {
      errorMsg = 'Request could not be completed.';
    }
    try {
      final body = jsonDecode(response.body);
      if (body is Map &&
          body['status'] == 'failure' &&
          body['data'] is Map &&
          (body['data'] as Map)['error_code'] == 'BAD_REQUEST') {
        // Zoho Catalyst gateway proxy outage/transient rejection
        effectiveStatus = 503;
        errorMsg = kTemporarilyUnavailableMessage;
      } else if (body is Map && body.containsKey('detail')) {
        final d = body['detail'];
        if (d is String) {
          errorMsg = d;
        } else if (d is Map && d.containsKey('message')) {
          errorMsg = d['message'].toString();
        } else {
          errorMsg = jsonEncode(d);
        }
      } else if (body is Map && body.containsKey('message')) {
        errorMsg = body['message'].toString();
      }
    } catch (_) {}

    throw ApiException(effectiveStatus, errorMsg);
  }

  /// Retries transient transport failures, TLS resets, and cold-start 502/503/504 responses
  /// against the single configured backend endpoint with bounded backoff and socket recycling.
  Future<T> _executeWithRetry<T>(
    Future<T> Function() call, {
    bool retryOnTimeout = true,
  }) async {
    final List<Duration> retryDelays = _hasCustomHttpClient
        ? const [
            Duration(milliseconds: 250),
            Duration(milliseconds: 750),
          ]
        : const [
            Duration(milliseconds: 250),
            Duration(milliseconds: 700),
          ];

    for (int attempt = 0; attempt <= retryDelays.length; attempt++) {
      try {
        return await call();
      } on CertificatePinningException {
        throw ApiException(
          0,
          kSecureConnectionFailedMessage,
          reasonCode: 'CERT_PIN_MISMATCH',
        );
      } on SocketException catch (e) {
        if (e.toString().contains(kSecureConnectionFailedMessage)) {
          throw ApiException(
            0,
            kSecureConnectionFailedMessage,
            reasonCode: 'CERT_PIN_MISMATCH',
          );
        }
        _recycleDefaultHttpClient();
        if (attempt < retryDelays.length) {
          await Future.delayed(retryDelays[attempt]);
          continue;
        }
        throw ApiException(0, kTemporarilyUnavailableMessage);
      } on TlsException catch (e) {
        if (e.toString().contains(kSecureConnectionFailedMessage)) {
          throw ApiException(
            0,
            kSecureConnectionFailedMessage,
            reasonCode: 'CERT_PIN_MISMATCH',
          );
        }
        _recycleDefaultHttpClient();
        if (attempt < retryDelays.length) {
          await Future.delayed(retryDelays[attempt]);
          continue;
        }
        throw ApiException(0, kTemporarilyUnavailableMessage);
      } on http.ClientException catch (e) {
        if (e.toString().contains(kSecureConnectionFailedMessage)) {
          throw ApiException(
            0,
            kSecureConnectionFailedMessage,
            reasonCode: 'CERT_PIN_MISMATCH',
          );
        }
        _recycleDefaultHttpClient();
        if (attempt < retryDelays.length) {
          await Future.delayed(retryDelays[attempt]);
          continue;
        }
        throw ApiException(0, kTemporarilyUnavailableMessage);
      } on TimeoutException {
        _recycleDefaultHttpClient();
        if (retryOnTimeout && attempt < retryDelays.length) {
          await Future.delayed(retryDelays[attempt]);
          continue;
        }
        throw ApiException(
            408, 'Request timed out while waiting for the server. Please try again.');
      } on ApiException catch (e) {
        final bool isTransientGateway =
            (retryOnTimeout && e.statusCode == 408) ||
                e.statusCode == 429 ||
                e.statusCode == 502 ||
                e.statusCode == 503 ||
                e.statusCode == 504;
        if (isTransientGateway && attempt < retryDelays.length) {
          _recycleDefaultHttpClient();
          await Future.delayed(retryDelays[attempt]);
          continue;
        }
        rethrow;
      }
    }
    throw ApiException(0, kTemporarilyUnavailableMessage);
  }

  Future<dynamic> get(String path,
      {Map<String, String>? queryParams,
      bool includeAuth = true,
      bool retryOnTimeout = true,
      Duration timeout = const Duration(seconds: 15)}) async {
    return _executeWithRetry(
      () async {
        final uri = _buildUri(path, queryParams);
        final headers = await _getHeaders(includeAuth: includeAuth);
        final response =
            await _httpClient.get(uri, headers: headers).timeout(timeout);
        return _processResponse(response, isAuthRequest: !includeAuth);
      },
      retryOnTimeout: retryOnTimeout,
    );
  }

  Future<dynamic> post(String path,
      {dynamic body,
      bool includeAuth = true,
      Duration timeout = const Duration(seconds: 15)}) async {
    return _executeWithRetry(
      () async {
        final uri = _buildUri(path);
        final headers = await _getHeaders(includeAuth: includeAuth);
        final String? jsonBody = body != null ? jsonEncode(body) : null;
        final response = await _httpClient
            .post(uri, headers: headers, body: jsonBody)
            .timeout(timeout);
        return _processResponse(response, isAuthRequest: !includeAuth);
      },
      retryOnTimeout: false,
    );
  }

  Future<dynamic> put(String path,
      {dynamic body,
      bool includeAuth = true,
      Duration timeout = const Duration(seconds: 15)}) async {
    return _executeWithRetry(
      () async {
        final uri = _buildUri(path);
        final headers = await _getHeaders(includeAuth: includeAuth);
        final String? jsonBody = body != null ? jsonEncode(body) : null;
        final response = await _httpClient
            .put(uri, headers: headers, body: jsonBody)
            .timeout(timeout);
        return _processResponse(response, isAuthRequest: !includeAuth);
      },
      retryOnTimeout: false,
    );
  }

  Future<dynamic> patch(String path,
      {dynamic body,
      bool includeAuth = true,
      Duration timeout = const Duration(seconds: 15)}) async {
    return _executeWithRetry(
      () async {
        final uri = _buildUri(path);
        final headers = await _getHeaders(includeAuth: includeAuth);
        final String? jsonBody = body != null ? jsonEncode(body) : null;
        final response = await _httpClient
            .patch(uri, headers: headers, body: jsonBody)
            .timeout(timeout);
        return _processResponse(response, isAuthRequest: !includeAuth);
      },
      retryOnTimeout: false,
    );
  }

  Future<dynamic> delete(String path,
      {bool includeAuth = true,
      Duration timeout = const Duration(seconds: 15)}) async {
    return _executeWithRetry(
      () async {
        final uri = _buildUri(path);
        final headers = await _getHeaders(includeAuth: includeAuth);
        final response =
            await _httpClient.delete(uri, headers: headers).timeout(timeout);
        return _processResponse(response, isAuthRequest: !includeAuth);
      },
      retryOnTimeout: false,
    );
  }

  MediaType _resolveImageMediaType(String pathOrName) {
    final lower = pathOrName.toLowerCase();
    if (lower.endsWith('.png')) return MediaType('image', 'png');
    if (lower.endsWith('.webp')) return MediaType('image', 'webp');
    return MediaType('image', 'jpeg');
  }

  Future<dynamic> _sendMultipartWithRetry(
    Future<http.MultipartRequest> Function() buildRequest, {
    required bool includeAuth,
    Duration timeout = const Duration(seconds: 60),
  }) async {
    try {
      return await _executeWithRetry(() async {
        final request = await buildRequest();
        final streamedResponse = await _httpClient.send(request).timeout(timeout);
        final response =
            await http.Response.fromStream(streamedResponse).timeout(timeout);
        return _processResponse(response, isAuthRequest: !includeAuth);
      });
    } on ApiException {
      rethrow;
    } catch (_) {
      throw ApiException(0, kTemporarilyUnavailableMessage);
    }
  }

  Future<http.MultipartRequest> _createMultipartRequest(
    String path, {
    Map<String, String>? fields,
    required bool includeAuth,
  }) async {
    final uri = _buildUri(path);
    final request = http.MultipartRequest('POST', uri);
    request.headers['Accept'] = 'application/json';
    if (includeAuth) {
      final token = await _secureStorage.getAccessToken();
      if (token != null && token.isNotEmpty) {
        request.headers['Authorization'] = 'Bearer $token';
      } else if (!kIsWeb) {
        throw ApiException(
            0, 'Authentication credentials not loaded. Please try again.');
      }
    }
    if (fields != null) {
      request.fields.addAll(fields);
    }
    return request;
  }

  /// Multipart upload for camera / group photo images
  Future<dynamic> multipartPost(
    String path, {
    required String fileField,
    required File file,
    Map<String, String>? fields,
    bool includeAuth = true,
  }) {
    return _sendMultipartWithRetry(
      () async {
        final request = await _createMultipartRequest(
          path,
          fields: fields,
          includeAuth: includeAuth,
        );
        request.files.add(await http.MultipartFile.fromPath(
          fileField,
          file.path,
          contentType: _resolveImageMediaType(file.path),
        ));
        return request;
      },
      includeAuth: includeAuth,
    );
  }

  /// Platform-safe multipart upload using raw bytes (works on Web, Android, iOS, Desktop)
  Future<dynamic> multipartPostBytes(
    String path, {
    required String fileField,
    required List<int> bytes,
    required String filename,
    Map<String, String>? fields,
    bool includeAuth = true,
  }) {
    return _sendMultipartWithRetry(
      () async {
        final request = await _createMultipartRequest(
          path,
          fields: fields,
          includeAuth: includeAuth,
        );
        request.files.add(http.MultipartFile.fromBytes(
          fileField,
          bytes,
          filename: filename,
          contentType: _resolveImageMediaType(filename),
        ));
        return request;
      },
      includeAuth: includeAuth,
    );
  }

  /// Platform-safe multipart upload for multiple files using raw bytes
  Future<dynamic> multipartPostMultipleFilesBytes(
    String path, {
    required String fileField,
    required List<({String filename, List<int> bytes})> files,
    Map<String, String>? fields,
    bool includeAuth = true,
  }) {
    return _sendMultipartWithRetry(
      () async {
        final request = await _createMultipartRequest(
          path,
          fields: fields,
          includeAuth: includeAuth,
        );
        for (final f in files) {
          request.files.add(http.MultipartFile.fromBytes(
            fileField,
            f.bytes,
            filename: f.filename,
            contentType: _resolveImageMediaType(f.filename),
          ));
        }
        return request;
      },
      includeAuth: includeAuth,
      timeout: const Duration(seconds: 90),
    );
  }
}
