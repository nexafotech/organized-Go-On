# GO-ON Android Release Signing Guide

This guide explains how **you (the owner)** create, store, back up, and use the Android release signing keystore for GO-ON (`v2.3.1+43` and all future releases).

> **CRITICAL WARNING — DO NOT LOSE THIS KEYSTORE**
>
> Android enforces that every future update to `com.aifaceattendance.mobile_app` must be signed with the **exact same release keystore**.
> If you lose the `.jks` file, forget the keystore password, or lose the key alias/password:
> - **Users cannot update in place** over an installed release APK.
> - Every user would have to **uninstall the old app and install a fresh APK** (wiping local app state).
> - Never commit the keystore or `key.properties` to Git, and never send them in chat or email.

No keystore was created during the audit. Complete the steps below on your own secure machine.

---

## 1. Create the Release Keystore (Run Yourself)

Choose a folder **outside the Git repository** (for example, `C:\Users\<YOU>\secure-keys\`).

### Windows PowerShell
```powershell
New-Item -ItemType Directory -Force -Path "C:\Users\<YOU>\secure-keys" | Out-Null

keytool -genkeypair -v `
  -keystore "C:\Users\<YOU>\secure-keys\goon-release.jks" `
  -storetype JKS `
  -keyalg RSA `
  -keysize 2048 `
  -validity 10000 `
  -alias "<YOUR_KEY_ALIAS>"
```

When prompted:
- Enter a **strong unique keystore password** (`<YOUR_STORE_PASSWORD>`).
- Enter a **strong unique key password** (`<YOUR_KEY_PASSWORD>`).
- Enter your organization details (placeholders: Name, Organizational Unit, Organization, City, State, 2-letter Country Code).
- Store all four values in your password manager immediately.

*(Optional: you can verify the generated keystore without printing secrets using `keytool -list -keystore "C:\Users\<YOU>\secure-keys\goon-release.jks"`.)*

---

## 2. Back Up the Keystore in **Two Separate Places**

Before building or publishing any APK, create **at least two independent backups** of `goon-release.jks` **and** its credentials:

1. **Primary backup:** Encrypted cloud vault or hardware security backup (separate from your laptop).
2. **Secondary backup:** Offline encrypted USB drive stored in a secure physical location.
3. **Credentials:** Keep `storePassword`, `keyAlias`, and `keyPassword` in a password manager (Bitwarden, 1Password, KeePass, etc.) — **not** in a plaintext text file next to the keystore.

Test restoring the backup once before shipping your first signed release.

---

## 3. Configure `mobile/android/key.properties` (Untracked)

Create the file at:

```
E:\originalam\mobile\android\key.properties
```

*(This path is already listed in `.gitignore` under both `key.properties` and `mobile/android/key.properties`.)*

Exact format expected by `mobile/android/app/build.gradle.kts`:

```properties
storeFile=C:/Users/<YOU>/secure-keys/goon-release.jks
storePassword=<YOUR_STORE_PASSWORD>
keyAlias=<YOUR_KEY_ALIAS>
keyPassword=<YOUR_KEY_PASSWORD>
```

> Use forward slashes (`/`) in `storeFile` on Windows to avoid Java `.properties` backslash-escaping issues.

Confirm Git ignores it before proceeding:

```powershell
git check-ignore -v mobile/android/key.properties
```

### Alternative (CI / Environment Variables)

`mobile/android/app/build.gradle.kts` also supports injecting signing credentials via environment variables instead of `key.properties`:

- `GOON_KEYSTORE_PATH`
- `GOON_KEYSTORE_PASSWORD`
- `GOON_KEY_ALIAS`
- `GOON_KEY_PASSWORD`

---

## 4. Build the Signed Production APK

Always set `GOON_REQUIRE_RELEASE_SIGNING=true` so Gradle **fails fast** instead of falling back to the debug key.

```powershell
cd E:\originalam\mobile
$env:GOON_REQUIRE_RELEASE_SIGNING = "true"
flutter build apk --release --dart-define=GOON_ENV=production
```

Output file:

```
E:\originalam\mobile\build\app\outputs\flutter-apk\app-release.apk
```

Do **not** pass `--dart-define=GOON_ENV=development` or a dev `API_BASE_URL` for production builds. Release builds default to the production HTTPS API and refuse `http://` fallback (`SEC-011`, `SEC-012`).

---

## 5. Verify the APK Signature

Locate `apksigner` in your Android SDK `build-tools` folder and verify the built APK:

```powershell
$apksigner = Get-ChildItem "$env:LOCALAPPDATA\Android\Sdk\build-tools\*\apksigner.bat" |
  Sort-Object FullName -Descending |
  Select-Object -First 1 -ExpandProperty FullName

& $apksigner verify --print-certs "E:\originalam\mobile\build\app\outputs\flutter-apk\app-release.apk"
```

What to confirm:
- Command prints **`Verifies`** (exit code `0`).
- Signer DN shows **your organization** (and **NOT** `CN=Android Debug, O=Android, C=US`).
- Record the SHA-256 certificate digest in your release notes so you can confirm future builds use the exact same key.

*(Do not publish an APK if `apksigner` reports a debug certificate or fails verification.)*

---

## 6. Note on Existing Users Upgrading from a Debug-Signed Build

If earlier pilot devices installed an APK signed with the **debug key**, Android will block an in-place upgrade to a properly signed release APK with `INSTALL_FAILED_UPDATE_INCOMPATIBLE`. Those pilot devices will need one-time uninstall + fresh install of the properly signed release APK. After that, every future update signed with this keystore will upgrade smoothly in place.
