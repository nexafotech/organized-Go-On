import 'package:flutter_test/flutter_test.dart';
import 'package:attendance_marker_mobile/core/config/api_config.dart';

void main() {
  test('release native build resolves to productionUrl with no dart-define', () {
    expect(
      ApiConfig.resolveBaseUrl(
        isReleaseMode: true,
        isWeb: false,
        env: 'production',
        compiledBaseUrl: '',
      ),
      equals(ApiConfig.productionUrl),
    );
    expect(
      ApiConfig.resolveBaseUrl(
        isReleaseMode: true,
        isWeb: false,
        env: 'development',
        compiledBaseUrl: '',
      ),
      equals(ApiConfig.productionUrl),
    );
  });

  test('release web build never falls back to developmentUrl on dev host or env', () {
    expect(
      ApiConfig.resolveBaseUrl(
        isReleaseMode: true,
        isWeb: true,
        env: 'development',
        compiledBaseUrl: '',
        webOrigin: 'https://go-on.development.catalystserverless.in',
        webHost: 'go-on.development.catalystserverless.in',
      ),
      equals(ApiConfig.productionUrl),
    );
  });

  test('release build blocks accidental developmentUrl compiled override in production env', () {
    expect(
      ApiConfig.resolveBaseUrl(
        isReleaseMode: true,
        isWeb: false,
        env: 'production',
        compiledBaseUrl: ApiConfig.developmentUrl,
      ),
      equals(ApiConfig.productionUrl),
    );
  });

  test('explicit compile-time staging override works when passed explicitly', () {
    expect(
      ApiConfig.resolveBaseUrl(
        isReleaseMode: true,
        isWeb: false,
        env: 'production',
        compiledBaseUrl: 'https://staging.example.edu/',
      ),
      equals('https://staging.example.edu'),
    );
    expect(
      ApiConfig.resolveBaseUrl(
        isReleaseMode: true,
        isWeb: false,
        env: 'development',
        compiledBaseUrl: ApiConfig.developmentUrl,
      ),
      equals(ApiConfig.developmentUrl),
    );
  });

  test('debug build allows developmentUrl when GOON_ENV=development and localhost on web', () {
    expect(
      ApiConfig.resolveBaseUrl(
        isReleaseMode: false,
        isWeb: false,
        env: 'development',
        compiledBaseUrl: '',
      ),
      equals(ApiConfig.developmentUrl),
    );
    expect(
      ApiConfig.resolveBaseUrl(
        isReleaseMode: false,
        isWeb: true,
        env: 'production',
        compiledBaseUrl: '',
        webOrigin: 'http://127.0.0.1:8080',
        webHost: '127.0.0.1',
        webPort: 8080,
        webScheme: 'http',
      ),
      equals('http://127.0.0.1:8000'),
    );
  });
}
