# Certificate Pinning (SPKI Public-Key Pinning)

GO-ON mobile (`mobile/`) enforces **SubjectPublicKeyInfo (SPKI) SHA-256 public-key pinning** strictly on **production native release builds** targeting the production API host (`goonapi.catalystappsail.in`).

- **Pinned scope:** Non-web release builds (`kReleaseMode && !kIsWeb && GOON_ENV == 'production'`) connecting to `goonapi.catalystappsail.in`.
- **Unpinned scope:** Debug builds, profile builds, Flutter Web builds, and `--dart-define=GOON_ENV=development` builds never enforce SPKI pinning so local debugging and development proxies work uninterrupted.
- **No fallback / no remote kill-switch:** If a pin check fails during the TLS handshake (before any HTTP request data is transmitted), the connection terminates immediately with `"Secure connection failed"` (`ApiException(0, 'Secure connection failed', reasonCode: 'CERT_PIN_MISMATCH')`) and **never** retries or falls back to an unpinned connection.
- **Fail-loud release gate:** Production release builds ship with placeholder defaults and fail loudly—both in Gradle (`assembleRelease`/`bundleRelease`) and at runtime (`CertificatePinningConfig.assertReleasePinsValid`)—unless at least **two distinct, valid** SHA-256 SPKI pins (primary + backup) are supplied at build time via `--dart-define=GOON_SPKI_PINS=...`.

---

## 1. Investigation Finding: `dart:io` Leaf-Only Visibility vs Chain Pinning

**Question:** Can `dart:io` (`SecureSocket` / `HttpClient`) on Android/Dart inspect the intermediate CA certificate key in a multi-certificate TLS chain, or does it expose only the leaf certificate?

**Finding:** **Not possible in pure `dart:io` — `dart:io` exposes ONLY the leaf certificate.** Leaf SPKI pinning is therefore kept in `http_client_factory_io.dart` and `certificate_pinning.dart`.

### Evidence Observed (Dart SDK 3.13.5 / Flutter 3.47.7)
1. **SDK API inspection (`E:/flutter/bin/cache/dart-sdk/lib/io/secure_socket.dart`):**
   - `SecureSocket` and `RawSecureSocket` provide only `X509Certificate? get peerCertificate` (single object, no `peerCertificateChain` or intermediate CA getter).
   - `X509Certificate` exposes only `.der`, `.pem`, `.sha1`, `.subject`, `.issuer`, `.startValidity`, and `.endValidity` for that single certificate.
2. **Empirical test against a 3-certificate chain (`TestRootCA` -> `TestInterCA` -> `/CN=localhost` leaf served over TLS):**
   - With `TestRootCA` trusted via `SecurityContext.setTrustedCertificates`, `sock.peerCertificate` returned only `subject=/CN=localhost` (`issuer=/CN=TestInterCA`), and `onBadCertificate` was not invoked (`trusted_badCertsSeen=[]`).
   - With an empty `SecurityContext(withTrustedRoots: false)` forcing untrusted-chain callbacks, `onBadCertificate` was still called **once** with `[/CN=localhost | issuer=/CN=TestInterCA]` — neither `TestInterCA` nor `TestRootCA` was passed to Dart.

*(Note: Intermediate CA / chain pinning would require moving TLS pinning below `dart:io` into Android native `network_security_config.xml` `<pin-set>` or a custom `X509TrustManagerExtensions` platform channel, which is out of scope of pure `dart:io` `HttpClient` pinning.)*

**Operational consequence:** Because `dart:io` inspects **only the leaf SPKI**, at least one pin in `GOON_SPKI_PINS` **must match the live leaf SPKI** served by `goonapi.catalystappsail.in`. `scripts/check_pins_live.sh` enforces this strictly before building a release APK.

---

## 2. Pre-Release Checklist (Mandatory Before Building Release APK)

- [ ] **Ask the hosting provider (Zoho Catalyst AppSail) in writing** how TLS certificates and leaf public keys rotate on `*.catalystappsail.in` (rotation schedule, advance notice window, and whether an ACME/managed cert generates a fresh keypair on every renewal).
- [ ] **Verify live leaf SPKI matches one supplied pin** using `./scripts/check_pins_live.sh` (automatically executed by `./scripts/build_release_apk.sh`):
  ```bash
  ./scripts/check_pins_live.sh goonapi.catalystappsail.in "$GOON_SPKI_PINS"
  ```
- [ ] **Confirm backup pin ownership:** Verify the second pin in `GOON_SPKI_PINS` belongs to a backup private key **that the owner actually holds** (never invent or paste an unknown placeholder hash as the backup pin).
- [ ] **Verify certificate expiry warning:** Ensure `check_pins_live.sh` does not warn `< 30 days` to expiry right before shipping a non-rotating leaf build (or ensure the pre-staged next leaf key hash is already pinned).

### Decision Tree Based on Catalyst Reply (`docs/CATALYST_CONFIRMATION.md`)

1. **Key stays stable across renewals (`Q2 = YES`) OR Custom Domain + Uploaded Certificate (`Q3 = YES`):**
   - **Action:** **PROCEED WITH LEAF PINNING.**
   - Extract the live leaf SPKI (`check_pins_live.sh`), pair it with your owned standby backup key SPKI, record the Catalyst reply in [`docs/CATALYST_CONFIRMATION.md`](./CATALYST_CONFIRMATION.md), and build the signed release APK.
2. **Managed key rotates on every automated renewal (`Q2 = NO`) AND you do NOT have custom certificate/key control (`Q3 = NO`) or sufficient advance notice (`Q4`):**
   - **Action:** **DO NOT SHIP THE LEAF-PINNED APK TO PRODUCTION USERS YET.**
   - Shipping leaf pinning against an auto-rotating managed key will brick installed clients at the next automatic certificate renewal (and in-app updates cannot recover once TLS fails).
   - **Required fix before launch:** Move the production API behind a custom domain where you upload/control the TLS certificate & standby key (or terminate TLS in front of Catalyst where you own the leaf keypair), re-verify with `check_pins_live.sh`, and update `ApiConfig` / Catalyst confirmation before release.

---

## 3. Generating an Owned Backup Key & Extracting SPKI Hashes

### Rule: Your Backup Pin MUST Be a Key You Hold
Because an invented or forgotten hash cannot be served during an emergency, generate and safely back up a standby keypair + CSR offline (stored alongside your release secrets in a password manager / encrypted offline vault, **never in Git**):

```bash
# 1. Generate a standby EC P-256 (or RSA 2048) backup private key outside the repo
mkdir -p "$HOME/.goon-tls-backup" && chmod 700 "$HOME/.goon-tls-backup"
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 \
  -out "$HOME/.goon-tls-backup/backup_leaf.key"
chmod 600 "$HOME/.goon-tls-backup/backup_leaf.key"

# 2. Generate a matching CSR ready for immediate CA issuance if a rotation is needed
openssl req -new \
  -key "$HOME/.goon-tls-backup/backup_leaf.key" \
  -subj "/CN=goonapi.catalystappsail.in/O=GO-ON" \
  -out "$HOME/.goon-tls-backup/backup_leaf.csr"

# 3. Extract its exact Base64 SPKI SHA-256 pin
echo -n "sha256/"
openssl pkey -in "$HOME/.goon-tls-backup/backup_leaf.key" -pubout -outform der \
  | openssl dgst -sha256 -binary \
  | openssl base64
```

*(Note: If Zoho Catalyst AppSail uses platform-managed TLS certificates where custom leaf private keys cannot be uploaded directly, pair Catalyst rotation notices with a pre-announced custom domain / CDN frontend you control so your standby keypair can actually be deployed during rotation.)*

### Extracting Live Host SPKI Hashes with `openssl`

```bash
# Leaf pin:
echo -n "sha256/"
openssl s_client -servername goonapi.catalystappsail.in -connect goonapi.catalystappsail.in:443 </dev/null 2>/dev/null \
  | openssl x509 -pubkey -noout \
  | openssl pkey -pubin -outform der \
  | openssl dgst -sha256 -binary \
  | openssl base64

# Automated leaf + intermediate chain check & expiry guard:
./scripts/check_pins_live.sh goonapi.catalystappsail.in "sha256/<PRIMARY>,sha256/<BACKUP>"
```

---

## 4. Building with Pins & Planned Key Rotation

Supply at least two hashes (`<PRIMARY_PIN>,<BACKUP_PIN>`) via `--dart-define`:

```bash
export GOON_SPKI_PINS="sha256/<PRIMARY_BASE64>,sha256/<BACKUP_BASE64>"
./scripts/build_release_apk.sh
```

Never hard-code live production hashes into source control (`certificate_pinning.dart` must keep placeholders).

**Safe rotation sequence:**
1. Publish an app update whose `GOON_SPKI_PINS` includes **both** the current active leaf SPKI and the next leaf SPKI (`[currentLeafPin, nextOwnedLeafPin]`), allowing enough lead time for clients to upgrade.
2. Rotate the server certificate to `nextOwnedLeafPin`. Existing clients continue connecting without interruption.
3. Generate a fresh standby backup keypair offline and ship `[nextOwnedLeafPin, freshBackupPin]` in the next release.

---

## 5. Manual Out-of-Band Recovery Procedure (When Pins Break)

GO-ON intentionally has **no remote kill-switch** and **no unpinned fallback**: allowing any remote flag or fallback over HTTP/unpinned HTTPS would let an active attacker disable pinning and perform a downgrade MITM attack.

Because `AppUpdateService` also enforces SPKI pinning when connecting to `goonapi.catalystappsail.in`, **if an unannounced server certificate change breaks pins in the field, deployed mobile apps cannot fetch an in-app update from that pinned host.** Recover manually out-of-band as follows:

1. **Build the emergency hotfix APK cleanly** with the new live leaf SPKI + an owned backup SPKI (after bumping `versionCode` in `mobile/pubspec.yaml` and verifying `check_pins_live.sh` passes):
   ```bash
   export GOON_SPKI_PINS="sha256/<NEW_LIVE_LEAF_PIN>,sha256/<OWNED_BACKUP_PIN>"
   ./scripts/build_release_apk.sh
   ```
2. **Sign with the exact same release keystore** (`mobile/android/key.properties`) and record its SHA-256 (`sha256sum`) and `apksigner verify --print-certs` output so Android installs it cleanly **in place** without losing app state or requiring uninstall.
3. **Host and distribute out-of-band** (never disabling TLS verification):
   - **Direct HTTPS link** on an institutional web server / college portal or cloud storage URL (distinct from the bricked pinned API host) **alongside the APK SHA-256 checksum**.
   - **MDM / Campus IT:** Push the signed `app-release.apk` to managed college devices via MDM.
   - **Staff / Student channels (WhatsApp / official college email / notice board):** Send faculty, HODs, and students the direct download link (or verified APK + instructions to tap to install over the existing app) plus the expected SHA-256 checksum.
4. **Post-recovery:** Once users are on the fixed APK, also upload the same signed APK to Super Admin Console (`/admin` → **App Updates**) for stragglers whose old version was not yet pinned or for tracking release history.

---

## 6. iOS Pinning & Build Coverage Audit

### What IS Covered
- **Shared Dart TLS runtime:** Because `mobile/lib/services/http_client_factory.dart` selects `http_client_factory_io.dart` for all non-web targets (`!kIsWeb`), iOS executes the exact same `CertificatePinningConfig.fromEnvironment()` (`--dart-define=GOON_SPKI_PINS`), `HttpClient.connectionFactory` / `SecureSocket` leaf SPKI verification, `"Secure connection failed"` error path (with no unpinned fallback), and startup `CertificatePinningConfig.assertReleasePinsValid()` guard as Android.
- **Release build gates (`scripts/validate_spki_pins.sh`):**
  - `mobile/ios/Runner.xcodeproj/project.pbxproj` runs `Validate SPKI Pins` (`scripts/validate_spki_pins.sh --xcode`) on `Release` builds (decodes Flutter `DART_DEFINES` and aborts Xcode builds if `GOON_SPKI_PINS` is missing, has placeholders, or has fewer than 2 distinct valid pins).
  - `scripts/build_signed_ios_ipa.sh` and `codemagic.yaml` (`flutter-ios-workflow` and `ios-native-workflow`) invoke `scripts/validate_spki_pins.sh` + `scripts/check_pins_live.sh` and pass `--dart-define=GOON_ENV` and `--dart-define=GOON_SPKI_PINS` into `flutter build ipa --release` / `flutter build ios --release`.

### What Is NOT Covered / NOT Verified (Pilot Is Android-Only)
- **No macOS / Xcode / Apple signing environment:** Verification in this Windows workspace tested `scripts/validate_spki_pins.sh`, `Info.plist` (`plistlib`), and `.pbxproj` structural/CI wiring only. Compiling `.ipa`, running `xcodebuild`, the Xcode `Validate SPKI Pins` phase, the tightened ATS config, and live TLS handshakes on physical iOS hardware remain **UNVERIFIED until built on macOS**.
- **ATS & iOS Firebase plist status:**
  - `mobile/ios/Runner/Info.plist` enforces strict HTTPS-only ATS (`NSAllowsArbitraryLoads = false`, no host exceptions — all hosts in `ApiConfig` use `https://`).
  - `mobile/ios/Runner/GoogleService-Info.plist` remains a **placeholder** (`AIzaSyDev...`) and must be replaced from Firebase Console with bundle ID restrictions before iOS release.
