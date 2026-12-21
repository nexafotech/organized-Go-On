# GO-ON iOS Release Handoff (`v2.3.3+45`)

> **BUILD STATUS ON WINDOWS:** **Pending Codemagic (`No .ipa built on Windows`).** This environment has no macOS/Xcode toolchain or Apple Developer signing credentials. Initial rollout remains **Android-only**; iOS remains **UNVERIFIED / pending Codemagic** until built and tested on macOS with Xcode 15+.

---

## 1. Metadata Snapshot
- **Bundle ID (`PRODUCT_BUNDLE_IDENTIFIER`):** `com.aifaceattendance.attendanceMarkerMobile` (`RunnerTests`: `com.aifaceattendance.attendanceMarkerMobile.RunnerTests`)
- **Version & Build (`mobile/pubspec.yaml`):** `2.3.3` (Build `45` -> `2.3.3+45`, mapped via `$(FLUTTER_BUILD_NAME)` and `$(FLUTTER_BUILD_NUMBER)`)
- **Release Code Commit Hash:** `30f674b` (branch `release/v2.3.3-final`; see [`version_snapshot.json`](./version_snapshot.json))
- **Firebase Config Reference (path only, NOT copied):** `mobile/ios/Runner/GoogleService-Info.plist` *(still contains a placeholder key `AIzaSyDev...` — replace from Firebase Console before any real iOS build)*
- **ExportOptions Snapshots in This Folder:** [`ExportOptions.plist`](./ExportOptions.plist), [`ExportOptions-Development.plist`](./ExportOptions-Development.plist), [`ExportOptions-AdHoc.plist`](./ExportOptions-AdHoc.plist), [`ExportOptions-AppStore.plist`](./ExportOptions-AppStore.plist)

---

## 2. Certificate Pinning & Transport Security on iOS

### Does iOS use `certificate_pinning.dart` and `GOON_SPKI_PINS`?
**Yes (shared Dart runtime).** `mobile/lib/services/http_client_factory.dart` selects `http_client_factory_io.dart` for all non-web targets (`!kIsWeb`), so iOS runs the exact same:
- `CertificatePinningConfig.fromEnvironment()` reading `--dart-define=GOON_SPKI_PINS`
- `HttpClient.connectionFactory` / `SecureSocket` leaf SPKI verification for `goonapi.catalystappsail.in` in release production builds
- Strict failure (`Secure connection failed` / `CERT_PIN_MISMATCH`) with **no unpinned fallback**
- Startup `CertificatePinningConfig.assertReleasePinsValid()`

### How Placeholder or Missing Pins Fail the iOS Build
1. **[scripts/validate_spki_pins.sh](../../../scripts/validate_spki_pins.sh):** Aborts if `GOON_SPKI_PINS` is empty, matches placeholder keywords, or has fewer than `2` distinct valid `sha256/<base64>` pins. Also runs in `--xcode` mode decoding Flutter's base64 `DART_DEFINES`.
2. **Xcode Build Phase ([mobile/ios/Runner.xcodeproj/project.pbxproj](../../../mobile/ios/Runner.xcodeproj/project.pbxproj)):** `Validate SPKI Pins` executes `scripts/validate_spki_pins.sh --xcode` before `Run Script` on `Release` configuration (`Debug`/`Profile` skip pinning).
3. **[scripts/build_signed_ios_ipa.sh](../../../scripts/build_signed_ios_ipa.sh):** Validates `GOON_SPKI_PINS` at `Step 0/6`, runs `scripts/check_pins_live.sh` before archiving, and passes `--dart-define=GOON_ENV=production --dart-define="GOON_SPKI_PINS=${GOON_SPKI_PINS}"` to `flutter build ipa --release`.
4. **[codemagic.yaml](../../../codemagic.yaml):** Both `flutter-ios-workflow` and `ios-native-workflow` run `validate_spki_pins.sh` + `check_pins_live.sh` before building.

### ATS Hardening (`mobile/ios/Runner/Info.plist`)
- Replaced `NSAllowsArbitraryLoads = true` and `NSAllowsLocalNetworking = true` with:
  - `NSAllowsArbitraryLoads = false`
  - **Zero exception domains** (`ApiConfig` in `mobile/lib/core/config/api_config.dart` uses HTTPS exclusively for `goonapi.catalystappsail.in` and `go-on-backend-50047625121.development.catalystappsail.in`).
- Verified structurally via Python `plistlib` in `tests/test_ios_pinning_guard.py`; runtime iOS ATS behavior remains **UNVERIFIED until built on macOS**.

---

## 3. Step-by-Step Mac Build, Archive & Export Instructions

Run on **macOS** with **Xcode 15+**, CocoaPods, Flutter (`3.47.7+`), and valid Apple Developer signing certs:

1. **Replace Firebase iOS placeholder config:**
   - Download the real `GoogleService-Info.plist` for bundle ID `com.aifaceattendance.attendanceMarkerMobile` from Firebase Console and place it at `mobile/ios/Runner/GoogleService-Info.plist` (untracked/restricted; never commit secrets).
2. **Verify live SPKI pins & owned standby backup pin:**
   ```bash
   export GOON_ENV=production
   export GOON_SPKI_PINS="sha256/<LIVE_LEAF_SPKI>,sha256/<OWNED_BACKUP_SPKI>"
   ./scripts/check_pins_live.sh goonapi.catalystappsail.in "$GOON_SPKI_PINS"
   ```
3. **Install CocoaPods & configure Apple Developer Team ID in `mobile/ios/ExportOptions-*.plist` (if distributing via Development / Ad-Hoc / App Store):**
   ```bash
   cd mobile && flutter pub get && cd ios && pod install --repo-update && cd ../..
   export DEVELOPMENT_TEAM="<YOUR_10_CHAR_TEAM_ID>"
   ```
4. **Build, archive, export, and verify signed `.ipa`:**
   ```bash
   ./scripts/build_signed_ios_ipa.sh app-store "$DEVELOPMENT_TEAM"
   # Or via direct Flutter CLI (Ensure --dart-define=GOON_SPKI_PINS is passed or Xcode phase blocks Release):
   cd mobile
   flutter build ipa --release \
     --dart-define=GOON_ENV=production \
     --dart-define="GOON_SPKI_PINS=${GOON_SPKI_PINS}" \
     --export-options-plist=ios/ExportOptions-AppStore.plist
   ```
5. **Verify on a physical iPhone (staging/Pilot pre-flight):**
   - Confirm API calls succeed against pinned host, TLS pin mismatch fails loudly with `"Secure connection failed"`, and notifications/camera work under strict ATS (`NSAllowsArbitraryLoads = false`).

---

## 4. Running Existing CI Workflows (Do Not Trigger Automatically Here)

1. **Codemagic ([`codemagic.yaml`](../../../codemagic.yaml)):**
   - Defines `flutter-ios-workflow` and `ios-native-workflow` on `mac_mini_m2`.
   - Set environment variables in Codemagic UI: `GOON_SPKI_PINS` (2 distinct valid SPKI hashes), `GOON_ENV=production`, and Apple code-signing profiles (`xcode-project use-profiles` / `/Users/builder/export_options.plist`).
2. **GitHub Actions ([`.github/workflows/build_ios.yml`](../../../.github/workflows/build_ios.yml), from `fix/ios-ipa-signing`):**
   - Runs on `macos-15` via `workflow_dispatch` (`export_method`: `development`, `ad-hoc`, or `app-store`) or push/tag triggers.
   - Requires repository secrets: `BUILD_CERTIFICATE_BASE64`, `P12_PASSWORD`, `BUILD_PROVISION_PROFILE_BASE64`, `KEYCHAIN_PASSWORD` (without those secrets, Step B2 creates an ad-hoc Sideloadly package).
   - **Important note for `v2.3.3+45`:** Update `.github/workflows/build_ios.yml` to inject `GOON_SPKI_PINS` from secrets and pass `--dart-define="GOON_SPKI_PINS=$GOON_SPKI_PINS"` into `flutter build ipa --release` before running it, or the `Validate SPKI Pins` Xcode build phase will block the Release build.
