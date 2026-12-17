import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'app_preferences.dart';

class SecureStorageService {
  final FlutterSecureStorage _storage;

  SecureStorageService({FlutterSecureStorage? storage})
      : _storage = storage ?? const FlutterSecureStorage();

  static const String _keyAccessToken = 'auth_access_token';

  /// In-memory cache ensures zero-latency access and protects against
  /// Android KeyStore/Activity transition drops (e.g. camera intents)
  static String? _inMemoryAccessToken;

  /// Sets in-memory token directly (useful in test harnesses or session init)
  static void setInMemoryToken(String? token) {
    _inMemoryAccessToken = token;
  }

  /// Saves access token securely with in-memory caching and persistent backup
  Future<void> saveAccessToken(String token) async {
    _inMemoryAccessToken = token;
    try {
      await _storage.write(key: _keyAccessToken, value: token);
    } catch (_) {}
    try {
      await AppPreferencesService().saveBackupToken(token);
    } catch (_) {}
  }

  /// Reads access token securely with resilient multi-tier fallback
  Future<String?> getAccessToken() async {
    if (_inMemoryAccessToken != null && _inMemoryAccessToken!.isNotEmpty) {
      return _inMemoryAccessToken;
    }

    try {
      final token = await _storage.read(key: _keyAccessToken);
      if (token != null && token.isNotEmpty) {
        _inMemoryAccessToken = token;
        return token;
      }
    } catch (_) {
      // KeyStore lock or Android activity restart error: safely proceed to backup
    }

    try {
      final backup = await AppPreferencesService().getBackupToken();
      if (backup != null && backup.isNotEmpty) {
        _inMemoryAccessToken = backup;
        return backup;
      }
      final reloadedBackup =
          await AppPreferencesService().getBackupToken(forceReload: true);
      if (reloadedBackup != null && reloadedBackup.isNotEmpty) {
        _inMemoryAccessToken = reloadedBackup;
        return reloadedBackup;
      }
    } catch (_) {}

    return _inMemoryAccessToken;
  }

  /// Deletes access token securely
  Future<void> deleteAccessToken() async {
    _inMemoryAccessToken = null;
    try {
      await _storage.delete(key: _keyAccessToken);
    } catch (_) {}
    try {
      await AppPreferencesService().clearBackupToken();
    } catch (_) {}
  }

  /// Clears all secure session information
  Future<void> clearSession() async {
    _inMemoryAccessToken = null;
    try {
      await _storage.deleteAll();
    } catch (_) {}
    try {
      await AppPreferencesService().clearBackupToken();
    } catch (_) {}
  }
}
