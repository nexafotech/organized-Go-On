import 'dart:async';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter/widgets.dart';
import 'package:package_info_plus/package_info_plus.dart';

import '../core/storage/app_preferences.dart';
import 'app_update_service.dart';

/// Centralized service managing dynamic installed app version metadata
/// read directly from native platform package metadata via [PackageInfo]
/// and native Android [PackageManager] via MethodChannel.
class AppVersionService with WidgetsBindingObserver {
  static const MethodChannel _nativeUpdateChannel =
      MethodChannel('com.aifaceattendance.mobile_app/app_update');

  static const String fallbackVersionName = '2.2.21';
  static const int fallbackVersionCode = 41;
  static const String fallbackPackageName = 'com.aifaceattendance.mobile_app';
  static const String fallbackAppName = 'Go-On';

  static String _versionName = fallbackVersionName;
  static int _versionCode = fallbackVersionCode;
  static String _packageName = fallbackPackageName;
  static String _appName = fallbackAppName;
  static bool _initialized = false;
  static AppVersionService? _instance;

  /// Notifier that emits whenever the installed version is loaded or updated.
  static final ValueNotifier<String> versionNotifier =
      ValueNotifier<String>('Go-On v$fallbackVersionName');

  /// The semantic version name installed on the device (e.g. "2.1.8").
  static String get versionName => _versionName;

  /// The numeric build number / versionCode (e.g. 18).
  static int get versionCode => _versionCode;

  /// The application package identifier (e.g. "com.aifaceattendance.mobile_app").
  static String get packageName => _packageName;

  /// The application display name.
  static String get appName => _appName;

  /// Whether the service has completed its initial platform query.
  static bool get isInitialized => _initialized;

  /// Standard display format: "Go-On v2.1.8".
  static String get versionDisplay => 'Go-On v$_versionName';

  /// Detailed display format: "Go-On Attendance v2.1.8 (Build 18)".
  static String get fullVersionDisplay =>
      'Go-On Attendance v$_versionName (Build $_versionCode)';

  /// Initializes package metadata and attaches lifecycle observer to detect post-update resumes.
  static Future<void> init() async {
    if (_instance == null) {
      _instance = AppVersionService._();
      WidgetsBinding.instance.addObserver(_instance!);
    }
    await _loadFromPlatform();
  }

  AppVersionService._();

  static Future<void> _loadFromPlatform() async {
    // 1. Authoritative native query via MethodChannel on Android (reads direct from PackageManager)
    if (!kIsWeb && Platform.isAndroid) {
      try {
        final dynamic rawMap =
            await _nativeUpdateChannel.invokeMethod('getPackageInfo');
        if (rawMap is Map) {
          final dynamic rawCode = rawMap['versionCode'];
          final dynamic rawName = rawMap['versionName'];
          final dynamic rawPkg = rawMap['packageName'];

          if (rawCode is num && rawCode > 0) {
            _versionCode = rawCode.toInt();
          }
          if (rawName is String && rawName.trim().isNotEmpty) {
            _versionName = rawName.trim();
          }
          if (rawPkg is String && rawPkg.trim().isNotEmpty) {
            _packageName = rawPkg.trim();
          }
        }
      } catch (e) {
        debugPrint('[AppVersionService] Native method channel getPackageInfo note: $e');
      }
    }

    // 2. Query package_info_plus across all platforms as supplementary or fallback source
    try {
      final info = await PackageInfo.fromPlatform();
      final parsedVersion = info.version.trim();
      final parsedBuild = int.tryParse(info.buildNumber.trim());

      if (parsedVersion.isNotEmpty) {
        _versionName = parsedVersion;
      }
      if (parsedBuild != null && parsedBuild > 0) {
        _versionCode = parsedBuild;
      }
      if (info.packageName.isNotEmpty) {
        _packageName = info.packageName;
      }
      if (info.appName.isNotEmpty) {
        _appName = info.appName;
      }
    } catch (e) {
      debugPrint('[AppVersionService] Platform package info note: $e');
    }

    _initialized = true;

    final display = 'Go-On v$_versionName';
    if (versionNotifier.value != display) {
      versionNotifier.value = display;
    }

    // Record currently running version in local preferences
    try {
      final prefs = AppPreferencesService();
      await prefs.saveLastInstalledVersionCode(_versionCode);
    } catch (_) {}
  }

  /// Forces a fresh read from platform metadata (e.g. on app resume or post-update).
  static Future<void> refresh() async {
    await _loadFromPlatform();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      // When resuming from external APK installer, refresh installed package version
      unawaited(refresh());
      // Invalidate update cache on resume so newly published releases are detected immediately
      AppUpdateService.clearUpdateCache();
    }
  }

  /// Compares two semantic version strings (e.g. "2.1.8" vs "2.1.7").
  /// Returns 1 if [v1] > [v2], -1 if [v1] < [v2], and 0 if equal.
  static int compareSemanticVersions(String v1, String v2) {
    try {
      final clean1 = v1.replaceAll(RegExp(r'^v'), '').split('+')[0];
      final clean2 = v2.replaceAll(RegExp(r'^v'), '').split('+')[0];

      final parts1 = clean1.split('.').map((p) => int.tryParse(p) ?? 0).toList();
      final parts2 = clean2.split('.').map((p) => int.tryParse(p) ?? 0).toList();

      final maxLen = parts1.length > parts2.length ? parts1.length : parts2.length;
      for (int i = 0; i < maxLen; i++) {
        final p1 = i < parts1.length ? parts1[i] : 0;
        final p2 = i < parts2.length ? parts2[i] : 0;
        if (p1 > p2) return 1;
        if (p1 < p2) return -1;
      }
      return 0;
    } catch (_) {
      return 0;
    }
  }

  /// Evaluates whether a candidate release is strictly newer and compatible
  /// with the currently installed application version and build number.
  static bool isReleaseNewer({
    required String installedVersionName,
    required int installedVersionCode,
    required String candidateVersionName,
    required int candidateVersionCode,
  }) {
    // 1. Strict downgrade protection: candidate build must not be lower than installed
    if (candidateVersionCode < installedVersionCode) {
      return false;
    }

    final semComp = compareSemanticVersions(candidateVersionName, installedVersionName);

    // 2. Candidate build number is strictly greater:
    if (candidateVersionCode > installedVersionCode) {
      // Must not be an older major/minor semantic release (semComp >= 0)
      return semComp >= 0;
    }

    // 3. Candidate build number is equal to installed:
    // Only newer if semantic version is strictly greater
    return semComp > 0;
  }

  /// Returns true if [candidateVersion] is strictly newer than [baseVersion].
  static bool isVersionNewer(String candidateVersion, String baseVersion) {
    return compareSemanticVersions(candidateVersion, baseVersion) > 0;
  }

  /// Injected mock for unit testing or controlled widget tests.
  @visibleForTesting
  static void setMockVersion({
    required String versionName,
    required int versionCode,
    String? packageName,
    String? appName,
  }) {
    _versionName = versionName;
    _versionCode = versionCode;
    if (packageName != null) _packageName = packageName;
    if (appName != null) _appName = appName;
    _initialized = true;
    versionNotifier.value = 'Go-On v$versionName';
  }

  /// Resets mock values back to initial defaults.
  @visibleForTesting
  static void reset() {
    _versionName = fallbackVersionName;
    _versionCode = fallbackVersionCode;
    _packageName = fallbackPackageName;
    _appName = fallbackAppName;
    _initialized = false;
    versionNotifier.value = 'Go-On v$fallbackVersionName';
  }
}
