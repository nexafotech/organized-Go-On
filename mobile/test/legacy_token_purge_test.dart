import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:attendance_marker_mobile/core/storage/app_preferences.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('purgeLegacyPlaintextTokens removes all legacy JWT keys and preserves normal prefs', () async {
    SharedPreferences.setMockInitialValues(<String, Object>{
      'pref_backup_auth_token': 'dummy.legacy.jwt',
      'pref_auth_token': 'dummy.legacy.jwt2',
      'auth_access_token': 'dummy.legacy.jwt3',
      'auth_token': 'dummy.legacy.jwt4',
      'access_token': 'dummy.legacy.jwt5',
      'token': 'dummy.legacy.jwt6',
      'jwt_token': 'dummy.legacy.jwt7',
      'backup_auth_token': 'dummy.legacy.jwt8',
      'pref_theme_mode': 'dark',
      'pref_keep_me_signed_in': true,
      'pref_cached_user': '{"username":"syn001"}',
    });

    final service = AppPreferencesService();
    final removed = await service.purgeLegacyPlaintextTokens();

    expect(removed, equals(AppPreferencesService.legacyPlaintextTokenKeys.length));

    final prefs = await SharedPreferences.getInstance();
    for (final key in AppPreferencesService.legacyPlaintextTokenKeys) {
      expect(prefs.containsKey(key), isFalse, reason: 'Legacy key $key should be purged');
    }

    // Non-token user preferences must remain intact
    expect(prefs.getString('pref_theme_mode'), equals('dark'));
    expect(prefs.getBool('pref_keep_me_signed_in'), isTrue);
    expect(prefs.getString('pref_cached_user'), equals('{"username":"syn001"}'));
  });

  test('saveBackupToken and getBackupToken are no-ops that never persist or return plaintext JWTs', () async {
    SharedPreferences.setMockInitialValues(<String, Object>{
      'pref_backup_auth_token': 'stale.jwt.token',
    });

    final service = AppPreferencesService();
    await service.saveBackupToken('new.jwt.token');

    final prefs = await SharedPreferences.getInstance();
    expect(prefs.containsKey('pref_backup_auth_token'), isFalse);
    expect(await service.getBackupToken(), isNull);
  });
}
