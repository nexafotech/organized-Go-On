#!/usr/bin/env bash
# GO-ON Signed Production Android Release Builder
# Enforces:
#   1. Untracked release keystore config (key.properties or GOON_KEYSTORE_* env vars)
#   2. Non-placeholder SPKI certificate pins (>= 2 SHA-256 hashes in GOON_SPKI_PINS)
#   3. Flutter analyzer & unit/widget test suite passing prior to packaging
#   4. apksigner signature verification confirming non-debug certificate

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
MOBILE_DIR="${REPO_ROOT}/mobile"

if [[ -z "${GOON_SPKI_PINS:-}" ]]; then
  echo "ERROR: GOON_SPKI_PINS is required (comma-separated sha256/<primary>,sha256/<backup>)." >&2
  echo "See docs/CERT_PINNING.md for extraction instructions." >&2
  exit 1
fi

if echo "$GOON_SPKI_PINS" | grep -qiE 'PLACEHOLDER|REPLACE|DUMMY|CHANGEME|TODO|EXAMPLE'; then
  echo "ERROR: GOON_SPKI_PINS contains placeholder values. Refusing production build." >&2
  exit 1
fi

PIN_COUNT="$(echo "$GOON_SPKI_PINS" | tr ',; ' '\n' | grep -cE '^sha256//?[A-Za-z0-9+/=]{43,}$' || true)"
if (( PIN_COUNT < 2 )); then
  echo "ERROR: GOON_SPKI_PINS must include at least 2 valid sha256/<base64> pins (primary + backup). Found: ${PIN_COUNT}." >&2
  exit 1
fi

PIN_CHECK_HOST="${GOON_PIN_HOST:-goonapi.catalystappsail.in}"
echo "[0/4] Verifying live SPKI pins against ${PIN_CHECK_HOST}..."
"${SCRIPT_DIR}/check_pins_live.sh" "$PIN_CHECK_HOST" "$GOON_SPKI_PINS"

KEY_PROPS="${MOBILE_DIR}/android/key.properties"
if [[ ! -f "$KEY_PROPS" && -z "${GOON_KEYSTORE_PATH:-}" ]]; then
  echo "ERROR: Release signing config missing. Create mobile/android/key.properties or set GOON_KEYSTORE_*." >&2
  echo "See docs/KEYSTORE_GUIDE.md." >&2
  exit 1
fi

cd "$MOBILE_DIR"

echo "[1/4] Running flutter analyze..."
flutter analyze --no-pub

echo "[2/4] Running flutter test..."
flutter test --no-pub

echo "[3/4] Building signed release APK..."
export GOON_REQUIRE_RELEASE_SIGNING=true
flutter build apk --release \
  --dart-define=GOON_ENV=production \
  --dart-define="GOON_SPKI_PINS=${GOON_SPKI_PINS}"

APK_PATH="${MOBILE_DIR}/build/app/outputs/flutter-apk/app-release.apk"
if [[ ! -f "$APK_PATH" ]]; then
  echo "ERROR: Expected APK not found at $APK_PATH" >&2
  exit 1
fi

echo "[4/4] Verifying APK signature..."
APKSIGNER_BIN="$(command -v apksigner || true)"
if [[ -z "$APKSIGNER_BIN" && -n "${ANDROID_HOME:-}" ]]; then
  APKSIGNER_BIN="$(find "${ANDROID_HOME}/build-tools" -maxdepth 2 -name 'apksigner*' 2>/dev/null | sort -V | tail -n 1 || true)"
fi

if [[ -n "$APKSIGNER_BIN" ]]; then
  CERT_INFO="$("$APKSIGNER_BIN" verify --print-certs "$APK_PATH")"
  echo "$CERT_INFO"
  if echo "$CERT_INFO" | grep -q "CN=Android Debug"; then
    echo "ERROR: APK is signed with Android Debug certificate! Aborting." >&2
    exit 1
  fi
else
  echo "WARN: apksigner not found on PATH / ANDROID_HOME; manually verify signature before publishing." >&2
fi

if command -v sha256sum >/dev/null 2>&1; then
  sha256sum "$APK_PATH"
elif command -v shasum >/dev/null 2>&1; then
  shasum -a 256 "$APK_PATH"
fi

echo "SUCCESS: Signed production APK ready at $APK_PATH"
