import 'dart:convert';
import 'package:shared_preferences/shared_preferences.dart';
import '../../models/user_model.dart';

class AppPreferencesService {
  static const String _keySelectedRoleTab = 'pref_selected_role_tab';
  static const String _keyLegacyCustomBackendUrl = 'pref_custom_backend_url';
  static const String _keyThemeMode = 'pref_theme_mode';
  static const String _keyCachedUser = 'pref_cached_user';
  static const String _keyBackupToken = 'pref_backup_auth_token';
  static const String _keyKeepMeSignedIn = 'pref_keep_me_signed_in';

  Future<void> saveThemeMode(String mode) async {
    final prefs = await SharedPreferences.getInstance();
    // Strictly sanitize to 'dark' or 'light'
    final sanitized = (mode == 'dark') ? 'dark' : 'light';
    await prefs.setString(_keyThemeMode, sanitized);
  }

  Future<String?> getThemeMode() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      return prefs.getString(_keyThemeMode);
    } catch (_) {
      return null;
    }
  }

  Future<String> getThemeModeWithDefault() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final mode = prefs.getString(_keyThemeMode);
      if (mode == 'dark') return 'dark';
      return 'light';
    } catch (_) {
      return 'light';
    }
  }

  Future<void> saveSelectedRoleTab(String role) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_keySelectedRoleTab, role);
  }

  Future<String?> getSelectedRoleTab() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_keySelectedRoleTab);
  }

  /// Removes any legacy runtime backend override saved by pre-production builds.
  Future<void> purgeLegacyBackendOverrides() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      if (prefs.containsKey(_keyLegacyCustomBackendUrl)) {
        await prefs.remove(_keyLegacyCustomBackendUrl);
      }
    } catch (_) {}
  }

  Future<void> saveCachedUser(UserModel user) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(_keyCachedUser, jsonEncode(user.toJson()));
    } catch (_) {}
  }

  Future<UserModel?> getCachedUser() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final str = prefs.getString(_keyCachedUser);
      if (str == null || str.isEmpty) return null;
      return UserModel.fromJson(jsonDecode(str) as Map<String, dynamic>);
    } catch (_) {
      return null;
    }
  }

  Future<void> clearCachedUser() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.remove(_keyCachedUser);
    } catch (_) {}
  }

  Future<void> saveBackupToken(String token) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(_keyBackupToken, token);
    } catch (_) {}
  }

  Future<String?> getBackupToken({bool forceReload = false}) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      if (forceReload) {
        await prefs.reload();
      }
      final token = prefs.getString(_keyBackupToken);
      if (token == null || token.isEmpty) return null;
      return token;
    } catch (_) {
      return null;
    }
  }

  Future<void> clearBackupToken() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.remove(_keyBackupToken);
    } catch (_) {}
  }

  Future<void> saveKeepMeSignedIn(bool keep) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setBool(_keyKeepMeSignedIn, keep);
    } catch (_) {}
  }

  Future<bool> getKeepMeSignedIn() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      return prefs.getBool(_keyKeepMeSignedIn) ?? true;
    } catch (_) {
      return true;
    }
  }

  static const String _keyLastInstalledVersionCode = 'goon_last_installed_version_code';
  static const String _keyWebPushPromptDismissed = 'pref_web_push_prompt_dismissed';

  Future<void> setWebPushPromptDismissed(bool dismissed) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setBool(_keyWebPushPromptDismissed, dismissed);
    } catch (_) {}
  }

  Future<bool> isWebPushPromptDismissed() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      return prefs.getBool(_keyWebPushPromptDismissed) ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<void> saveNotificationCategoryPref(String category, bool enabled) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setBool('pref_notif_cat_$category', enabled);
    } catch (_) {}
  }

  Future<bool> getNotificationCategoryPref(String category, {bool defaultValue = true}) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      return prefs.getBool('pref_notif_cat_$category') ?? defaultValue;
    } catch (_) {
      return defaultValue;
    }
  }

  Future<void> saveLastInstalledVersionCode(int code) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setInt(_keyLastInstalledVersionCode, code);
    } catch (_) {}
  }

  Future<int?> getLastInstalledVersionCode() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      return prefs.getInt(_keyLastInstalledVersionCode);
    } catch (_) {
      return null;
    }
  }
}
