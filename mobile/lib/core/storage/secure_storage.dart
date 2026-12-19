import 'package:flutter/foundation.dart' show kIsWeb;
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

  /// Saves access token securely WITHOUT plaintext SharedPreferences/localStorage backup (SEC-007)
  Future<void> saveAccessToken(String token) async {
    _inMemoryAccessToken = token;
    // Always purge any legacy plaintext backup token left by older app versions
    try {
      await AppPreferencesService().clearBackupToken();
    } catch (_) {}
    if (kIsWeb) {
      // On Web, HttpOnly session cookie + in-memory token avoid exposing JWTs in localStorage.
      return;
    }
    try {
      await _storage.write(key: _keyAccessToken, value: token);
    } catch (_) {}
  }

  /// Reads access token securely from memory or platform Keystore/Keychain only
  Future<String?> getAccessToken() async {
    if (_inMemoryAccessToken != null && _inMemoryAccessToken!.isNotEmpty) {
      return _inMemoryAccessToken;
    }

    if (kIsWeb) {
      // Purge any legacy plaintext token stored in localStorage by older builds
      try {
        await AppPreferencesService().clearBackupToken();
      } catch (_) {}
      return _inMemoryAccessToken;
    }

    try {
      final token = await _storage.read(key: _keyAccessToken);
      if (token != null && token.isNotEmpty) {
        _inMemoryAccessToken = token;
        return token;
      }
    } catch (_) {
      // KeyStore unavailable: caller will re-authenticate safely rather than reading plaintext prefs
    }

    // One-time cleanup of any legacy plaintext backup token
    try {
      await AppPreferencesService().clearBackupToken();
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
