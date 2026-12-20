# Certificate Pinning (SPKI Public-Key Pinning)

GO-ON mobile (`mobile/`) enforces **SubjectPublicKeyInfo (SPKI) SHA-256 public-key pinning** strictly on **production native release builds** targeting the production API host (`goonapi.catalystappsail.in`).

- **Pinned scope:** Non-web release builds (`kReleaseMode && !kIsWeb && GOON_ENV == 'production'`) connecting to `goonapi.catalystappsail.in`.
- **Unpinned scope:** Debug builds, profile builds, Flutter Web builds, and `--dart-define=GOON_ENV=development` builds never enforce SPKI pinning so local debugging and development proxies work uninterrupted.
- **No fallback:** If a pin check fails during the TLS handshake (before any HTTP request data is transmitted), the connection is terminated immediately with `"Secure connection failed"` (`ApiException(0, 'Secure connection failed', reasonCode: 'CERT_PIN_MISMATCH')`) and **never** retries or falls back to an unpinned connection.
- **Fail-loud release gate:** Production release builds ship with placeholder defaults and fail loudly—both in Gradle (`assembleRelease`/`bundleRelease`) and at runtime (`CertificatePinningConfig.assertReleasePinsValid`)—unless at least **two distinct, valid** SHA-256 SPKI pins (primary + backup) are supplied at build time via `--dart-define=GOON_SPKI_PINS=...`.

---

## 1. Extracting SPKI SHA-256 Hashes with `openssl`

### A. From the live production TLS endpoint
Run against `goonapi.catalystappsail.in` to extract the active leaf certificate (and any intermediate CA backup key if pinning at CA/rotation level):

```bash
openssl s_client -servername goonapi.catalystappsail.in -connect goonapi.catalystappsail.in:443 </dev/null 2>/dev/null \
  | openssl x509 -pubkey -noout \
  | openssl pkey -pubin -outform der \
  | openssl dgst -sha256 -binary \
  | openssl base64
```

Prefix the Base64 output with `sha256/`, e.g.:
```text
sha256/47DEQpj8HBSa+/TImW+5JCeuQeRkm5NMpJWZG3hSuFU=
```

### B. From a backup CSR / pre-generated keypair or PEM certificate
Always pin a **backup key** (either a pre-generated standby private key CSR kept offline or your pinned CA intermediate) before enabling pinning in production:

```bash
# From an offline backup public key / certificate PEM
openssl x509 -in backup_cert.pem -pubkey -noout \
  | openssl pkey -pubin -outform der \
  | openssl dgst -sha256 -binary \
  | openssl base64

# Or directly from an offline backup private key
openssl pkey -in backup_private_key.pem -pubout -outform der \
  | openssl dgst -sha256 -binary \
  | openssl base64
```

To inspect every certificate in the server chain (`[0]` = leaf, `[1]` = intermediate CA):
```bash
openssl s_client -showcerts -servername goonapi.catalystappsail.in -connect goonapi.catalystappsail.in:443 </dev/null 2>/dev/null \
  | awk '/BEGIN CERTIFICATE/,/END CERTIFICATE/{ if(/BEGIN CERTIFICATE/){a++}; out="/tmp/chain_"a".pem"; print >out }'
for f in /tmp/chain_*.pem; do
  echo -n "$f: sha256/"
  openssl x509 -in "$f" -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | openssl base64
done
```

---

## 2. Passing Pins at Build Time

Supply at least two hashes (`<PRIMARY_PIN>,<BACKUP_PIN>`) via `--dart-define`:

```bash
flutter build apk --release \
  --dart-define=GOON_ENV=production \
  --dart-define=GOON_SPKI_PINS=sha256/<PRIMARY_BASE64>,sha256/<BACKUP_BASE64>
```

Never hard-code live production hashes into source control (`certificate_pinning.dart` must keep placeholders). Store the active and backup pins in your CI/CD secret store or local release environment variables (see `scripts/build_release_apk.sh`).

---

## 3. Safe Key Rotation Procedure

1. **Before rotating TLS certificates on Catalyst / CDN:** Verify the new certificate's public key SPKI hash is ALREADY included as `<BACKUP_PIN>` in the currently deployed APK (or publish a mandatory update containing `[currentPin, nextPin]` first and wait until users upgrade).
2. Switch the server TLS certificate to the new keypair. Existing clients continue validating seamlessly against `<BACKUP_PIN>`.
3. Prepare a new backup keypair offline, then build the next APK release with `[newCurrentPin, newBackupPin]`.

---

## 4. Emergency Kill-Switch & Recovery Design

If an emergency unannounced certificate rotation happens on the host and pins break for deployed APKs:

1. **Immediate server-side mitigation (zero client change if backup CA pin was used):** Re-issue/serve a certificate signed by an already-pinned backup key or intermediate CA included in `GOON_SPKI_PINS` (this restores connectivity instantly without shipping an APK).
2. **In-app emergency APK replacement / distribution:**
   - Note that when pins fail on `goonapi.catalystappsail.in`, `AppUpdateService` uses the same pinned HTTP client, so existing pinned clients **cannot** download a bypass policy from a broken pinned origin—that is intentional (an attacker cannot deliver a kill-switch over an unpinned/compromised channel).
   - Build an emergency patched APK immediately with the new `[activeHostPin, newBackupPin]` (or, as a last resort during an outage before new pins are finalized, build with a temporary verified CA intermediate + leaf pair):
     ```bash
     flutter build apk --release \
       --dart-define=GOON_ENV=production \
       --dart-define=GOON_SPKI_PINS=sha256/<NEW_ACTIVE_PIN>,sha256/<NEW_BACKUP_PIN>
     ```
   - Distribute the signed APK via the Super Admin Web Console (`App Updates`, marking it **Mandatory** with bumped `versionCode`) and institutional channels (notice board / Play Store / MDM) so affected mobile users install the hotfix build.
   - **Never ship an unpinned fallback kill-switch endpoint over HTTP or unpinned HTTPS:** allowing remote pin disabling would defeat certificate pinning against active MITM attackers.
