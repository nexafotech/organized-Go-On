import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:crypto/crypto.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;

import '../core/config/api_config.dart';
import '../core/network/http_client_factory.dart';
import '../models/app_update_model.dart';
import 'app_version_service.dart';

class AppUpdateService {
  static const String fallbackVersionName = '2.2.21';
  static const int fallbackVersionCode = 41;
  static const String packageName = 'com.aifaceattendance.mobile_app';

  static int _cachedVersionCode = -1;
  static String _cachedVersionName = '';

  static const MethodChannel _channel =
      MethodChannel('com.aifaceattendance.mobile_app/app_update');

  static bool _dismissedForSession = false;

  @visibleForTesting
  static AppUpdateInfo? mockUpdateCheckResult;

  @visibleForTesting
  static bool mockCheckThrows = false;

  @visibleForTesting
  static void resetMocks() {
    mockUpdateCheckResult = null;
    mockCheckThrows = false;
    _dismissedForSession = false;
  }

  static void dismissForSession() {
    _dismissedForSession = true;
  }

  static bool get isDismissedForSession => _dismissedForSession;

  /// Returns the current installed version code dynamically.
  static Future<int> getInstalledVersionCode() async {
    return currentVersionCode;
  }

  /// Returns the current installed version name dynamically.
  static Future<String> getInstalledVersionName() async {
    return currentVersionName;
  }

  /// Synchronous fallback accessors (uses cached value if available)
  static int get currentVersionCode => AppVersionService.versionCode > 0
      ? AppVersionService.versionCode
      : (_cachedVersionCode > 0 ? _cachedVersionCode : fallbackVersionCode);

  static String get currentVersionName =>
      AppVersionService.versionName.isNotEmpty
          ? AppVersionService.versionName
          : (_cachedVersionName.isNotEmpty
              ? _cachedVersionName
              : fallbackVersionName);

  static AppUpdateInfo? _cachedUpdateInfo;
  static DateTime? _lastCheckTime;

  static void clearUpdateCache() {
    _cachedUpdateInfo = null;
    _lastCheckTime = null;
  }

  /// Checks if an update is available on the backend server.
  static Future<AppUpdateInfo?> checkForUpdate({
    int? clientVersionCode,
    String? clientVersionName,
    String platform = 'android',
    http.Client? client,
    bool forceRefresh = false,
  }) async {
    if (mockCheckThrows) {
      throw const SocketException('Update server unreachable');
    }

    // Cache hit within 3 minutes unless explicitly forcing refresh or running in mock
    if (!forceRefresh && mockUpdateCheckResult == null && _cachedUpdateInfo != null && _lastCheckTime != null) {
      if (DateTime.now().difference(_lastCheckTime!) < const Duration(minutes: 3)) {
        return _cachedUpdateInfo;
      }
    }

    // Only Android devices receive and process native APK updates (never Web/Laptop browsers)
    if (mockUpdateCheckResult == null && (kIsWeb || !Platform.isAndroid)) return null;

    if (mockUpdateCheckResult == null && !AppVersionService.isInitialized) {
      try {
        await AppVersionService.init();
      } catch (_) {}
    }

    final installedCode = clientVersionCode ?? currentVersionCode;
    final installedName = clientVersionName ?? currentVersionName;

    AppUpdateInfo? rawInfo = mockUpdateCheckResult;

    if (rawInfo == null) {
      final effectiveClient = client ?? createPlatformHttpClient();
      final queryParams = {
        'current_version_code': installedCode.toString(),
        'current_version_name': installedName,
        'platform': platform,
      };
      final url = Uri.parse('${ApiConfig.baseUrl}/api/v1/app-updates/latest')
          .replace(queryParameters: queryParams);

      try {
        final response = await effectiveClient
            .get(url, headers: {'Accept': 'application/json'})
            .timeout(const Duration(seconds: 8));

        if (response.statusCode == 200) {
          final Map<String, dynamic> data =
              jsonDecode(utf8.decode(response.bodyBytes));
          rawInfo = AppUpdateInfo.fromJson(data);
        }
      } catch (e) {
        debugPrint('[AppUpdateService] Error checking update: $e');
        return null;
      }
    }

    if (rawInfo != null) {
      // Package identity verification
      if (rawInfo.packageName.isNotEmpty &&
          rawInfo.packageName != packageName) {
        debugPrint('[AppUpdateService] Incompatible package detected: ${rawInfo.packageName}');
        return null;
      }

      // Rigorous client-side release comparison verification
      final isActuallyNewer = AppVersionService.isReleaseNewer(
        installedVersionName: installedName,
        installedVersionCode: installedCode,
        candidateVersionName: rawInfo.versionName,
        candidateVersionCode: rawInfo.versionCode,
      );

      final verifiedInfo = (rawInfo.updateAvailable && !isActuallyNewer)
          ? AppUpdateInfo(
              updateAvailable: false,
              versionName: rawInfo.versionName,
              versionCode: rawInfo.versionCode,
              packageName: rawInfo.packageName,
              minSupportedVersionCode: rawInfo.minSupportedVersionCode,
              isMandatory: false,
              releaseNotes: rawInfo.releaseNotes,
              fileSizeBytes: rawInfo.fileSizeBytes,
              sha256Checksum: rawInfo.sha256Checksum,
              downloadUrl: rawInfo.downloadUrl,
              publishedAt: rawInfo.publishedAt,
              message: 'Your app is up to date.',
            )
          : rawInfo;

      _cachedUpdateInfo = verifiedInfo;
      _lastCheckTime = DateTime.now();
      return verifiedInfo;
    }
    return null;
  }

  /// Downloads the published APK file, reports progress, and validates SHA-256 checksum.
  static Future<File> downloadApk({
    required String downloadUrl,
    required String sha256Expected,
    required void Function(int receivedBytes, int totalBytes, double progress)
        onProgress,
    http.Client? client,
    CancelToken? cancelToken,
  }) async {
    final effectiveClient = client ?? createPlatformHttpClient();
    String fullUrl = downloadUrl.trim();
    if (fullUrl.startsWith('/')) {
      fullUrl = '${ApiConfig.baseUrl}$fullUrl';
    }

    final request = http.Request('GET', Uri.parse(fullUrl));
    request.followRedirects = true;
    request.maxRedirects = 5;
    final response = await effectiveClient.send(request);

    if (response.statusCode != 200 && response.statusCode != 206) {
      if (response.statusCode == 404) {
        throw const HttpException(
          'Update package is temporarily unavailable on the server (HTTP 404).',
        );
      }
      throw HttpException(
        'Server returned HTTP ${response.statusCode} while downloading update',
      );
    }

    final totalBytes = response.contentLength ?? 0;
    int receivedBytes = 0;

    final tempDir = Directory.systemTemp;
    final targetFile = File('${tempDir.path}/go-On-update.apk');
    if (await targetFile.exists()) {
      await targetFile.delete();
    }

    final sink = targetFile.openWrite();
    final digestSink = _DigestSink();
    final byteConversionSink = sha256.startChunkedConversion(digestSink);

    try {
      await for (final chunk in response.stream) {
        if (cancelToken?.isCancelled == true) {
          throw Exception('Download cancelled by user.');
        }

        sink.add(chunk);
        byteConversionSink.add(chunk);

        receivedBytes += chunk.length;
        final progress =
            totalBytes > 0 ? (receivedBytes / totalBytes).clamp(0.0, 1.0) : 0.0;
        onProgress(receivedBytes, totalBytes, progress);
      }
      await sink.flush();
      await sink.close();
      byteConversionSink.close();
    } catch (e) {
      await sink.close();
      if (await targetFile.exists()) {
        try {
          await targetFile.delete();
        } catch (_) {}
      }
      rethrow;
    }

    // Verify SHA-256 Checksum
    final actualDigest = digestSink.value?.toString() ?? '';
    if (sha256Expected.isNotEmpty &&
        actualDigest.toLowerCase() != sha256Expected.toLowerCase()) {
      if (await targetFile.exists()) {
        await targetFile.delete();
      }
      throw Exception(
        'Security verification failed: Downloaded file checksum does not match expected release digest.',
      );
    }

    return targetFile;
  }

  /// Checks if the app can request package installations (Android 8.0+).
  static Future<bool> canRequestPackageInstalls() async {
    if (kIsWeb || !Platform.isAndroid) return true;
    try {
      final res = await _channel.invokeMethod<bool>('canRequestPackageInstalls');
      return res ?? true;
    } catch (_) {
      return true;
    }
  }

  /// Opens the system Unknown Sources settings page for this app.
  static Future<void> openInstallPermissionSettings() async {
    if (kIsWeb || !Platform.isAndroid) return;
    try {
      await _channel.invokeMethod('openInstallPermissionSettings');
    } catch (e) {
      debugPrint('[AppUpdateService] Error opening permission settings: $e');
    }
  }

  /// Triggers the native Android PackageInstaller for the downloaded APK.
  static Future<bool> installApk(String filePath) async {
    if (kIsWeb || !Platform.isAndroid) {
      debugPrint('[AppUpdateService] Native install only supported on Android.');
      return false;
    }

    try {
      final res = await _channel.invokeMethod<bool>('installApk', {
        'filePath': filePath,
      });
      return res ?? false;
    } on PlatformException catch (e) {
      debugPrint('[AppUpdateService] Platform error installing APK: ${e.message}');
      rethrow;
    } catch (e) {
      debugPrint('[AppUpdateService] General error installing APK: $e');
      rethrow;
    }
  }
}

class CancelToken {
  bool _isCancelled = false;
  bool get isCancelled => _isCancelled;

  void cancel() {
    _isCancelled = true;
  }
}

class _DigestSink implements Sink<Digest> {
  Digest? value;
  @override
  void add(Digest data) => value = data;
  @override
  void close() {}
}
