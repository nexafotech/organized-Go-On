#!/usr/bin/env bash
# GO-ON Signed Production Android Release Builder
# Enforces before packaging:
#   1. Clean git working tree (unless --allow-dirty)
#   2. Git tag / pubspec.yaml version check
#   3. Non-placeholder SPKI certificate pins (>= 2 SHA-256 hashes in GOON_SPKI_PINS)
#   4. Live server SPKI pin verification via scripts/check_pins_live.sh
#   5. Untracked release keystore outside the repository (key.properties or GOON_KEYSTORE_*)
#   6. Flutter analyzer, unit/widget tests, release APK build, and apksigner verification
#
# Flags:
#   --dry-run               Run all preflight checks (without needing a real keystore)
#                           and print exact build commands without compiling an APK.
#   --expected-tag <tag>    Require HEAD to point to the exact git tag (or set GOON_EXPECTED_TAG).
#   --allow-dirty           Allow running even when git status has uncommitted changes.

set -euo pipefail

DRY_RUN=0
ALLOW_DIRTY=0
EXPECTED_TAG="${GOON_EXPECTED_TAG:-}"

usage() {
  cat <<'EOF'
Usage: ./scripts/build_release_apk.sh [--dry-run] [--expected-tag <tag>] [--allow-dirty]
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --expected-tag)
      EXPECTED_TAG="${2:-}"
      shift 2
      ;;
    --allow-dirty)
      ALLOW_DIRTY=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "ERROR: Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
MOBILE_DIR="${REPO_ROOT}/mobile"

canonical_path() {
  local raw="$1"
  if command -v cygpath >/dev/null 2>&1; then
    raw="$(cygpath -m "$raw" 2>/dev/null || printf '%s' "$raw")"
  fi
  if command -v python3 >/dev/null 2>&1; then
    python3 - "$raw" <<'PY'
import os, sys
print(os.path.realpath(sys.argv[1]).replace("\\", "/"))
PY
  elif command -v python >/dev/null 2>&1; then
    python - "$raw" <<'PY'
import os, sys
print(os.path.realpath(sys.argv[1]).replace("\\", "/"))
PY
  else
    printf '%s' "$raw"
  fi
}

echo "[Check 1/5] Verifying clean git working tree..."
DIRTY_FILES="$(cd "$REPO_ROOT" && git status --porcelain)"
if [[ -n "$DIRTY_FILES" ]]; then
  if (( ALLOW_DIRTY == 1 )) || [[ "${GOON_ALLOW_DIRTY:-}" == "true" ]]; then
    echo "WARN: Working tree has uncommitted changes (allowed via --allow-dirty)."
  else
    echo "ERROR: Git working tree is not clean. Commit/stash changes or pass --allow-dirty:" >&2
    echo "$DIRTY_FILES" >&2
    exit 1
  fi
else
  echo "PASS: Working tree is clean."
fi

echo "[Check 2/5] Verifying pubspec.yaml version and git tag match..."
PUBSPEC_VERSION="$(awk '/^version:/{print $2; exit}' "${MOBILE_DIR}/pubspec.yaml" | tr -d '\r\n')"
if [[ -z "$PUBSPEC_VERSION" ]]; then
  echo "ERROR: Could not read version from mobile/pubspec.yaml." >&2
  exit 1
fi
VERSION_NAME="${PUBSPEC_VERSION%%+*}"
HEAD_SHA="$(cd "$REPO_ROOT" && git rev-parse --short HEAD)"
HEAD_TAGS="$(cd "$REPO_ROOT" && git tag --points-at HEAD | tr '\r\n' ' ' | xargs || true)"
echo "Version in mobile/pubspec.yaml: ${PUBSPEC_VERSION} | HEAD: ${HEAD_SHA} | Tags on HEAD: ${HEAD_TAGS:-<none>}"

if [[ -n "$EXPECTED_TAG" ]]; then
  if ! (cd "$REPO_ROOT" && git tag --points-at HEAD | grep -Fxq "$EXPECTED_TAG"); then
    echo "ERROR: HEAD (${HEAD_SHA}) does not match expected tag '${EXPECTED_TAG}'." >&2
    exit 1
  fi
  echo "PASS: HEAD matches expected tag '${EXPECTED_TAG}'."
elif [[ "${GOON_REQUIRE_TAG_MATCH:-}" == "true" ]]; then
  if ! (cd "$REPO_ROOT" && git tag --points-at HEAD | grep -Eq "^v${VERSION_NAME}"); then
    echo "ERROR: GOON_REQUIRE_TAG_MATCH=true and HEAD has no tag matching v${VERSION_NAME}." >&2
    exit 1
  fi
  echo "PASS: HEAD carries tag matching v${VERSION_NAME}."
else
  if (cd "$REPO_ROOT" && git tag --points-at HEAD | grep -Eq "^v${VERSION_NAME}"); then
    echo "PASS: HEAD carries tag matching v${VERSION_NAME}."
  else
    echo "WARN: HEAD (${HEAD_SHA}) is not yet tagged with v${VERSION_NAME} (pass --expected-tag v... after tagging)."
  fi
fi

echo "[Check 3/5] Validating GOON_SPKI_PINS..."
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
echo "PASS: ${PIN_COUNT} valid SPKI pin(s) configured."

PIN_CHECK_HOST="${GOON_PIN_HOST:-goonapi.catalystappsail.in}"
echo "[Check 4/5] Verifying live SPKI pins against ${PIN_CHECK_HOST}..."
"${SCRIPT_DIR}/check_pins_live.sh" "$PIN_CHECK_HOST" "$GOON_SPKI_PINS"

echo "[Check 5/5] Checking release signing config and keystore location..."
KEY_PROPS="${MOBILE_DIR}/android/key.properties"
KEYSTORE_FILE=""
SIGNING_SOURCE=""

if [[ -f "$KEY_PROPS" ]]; then
  SIGNING_SOURCE="mobile/android/key.properties"
  KEYSTORE_FILE="$(awk -F= '/^[[:space:]]*storeFile[[:space:]]*=/{print $2; exit}' "$KEY_PROPS" | tr -d '\r' | xargs)"
  if [[ -z "$KEYSTORE_FILE" ]]; then
    echo "ERROR: storeFile is empty in ${KEY_PROPS}." >&2
    exit 1
  fi
  if [[ "$KEYSTORE_FILE" != /* && ! "$KEYSTORE_FILE" =~ ^[A-Za-z]:[/\\] ]]; then
    KEYSTORE_FILE="${MOBILE_DIR}/android/${KEYSTORE_FILE}"
  fi
elif [[ -n "${GOON_KEYSTORE_PATH:-}" ]]; then
  SIGNING_SOURCE="GOON_KEYSTORE_PATH env var"
  KEYSTORE_FILE="${GOON_KEYSTORE_PATH}"
fi

if [[ -z "$SIGNING_SOURCE" ]]; then
  if (( DRY_RUN == 1 )); then
    echo "PASS [DRY-RUN]: No key.properties or GOON_KEYSTORE_PATH supplied (not required for dry-run)."
  else
    echo "ERROR: Release signing config missing. Create mobile/android/key.properties or set GOON_KEYSTORE_*." >&2
    echo "See docs/KEYSTORE_GUIDE.md." >&2
    exit 1
  fi
else
  CANON_REPO="$(canonical_path "$REPO_ROOT")"
  CANON_KS="$(canonical_path "$KEYSTORE_FILE")"
  if [[ "${CANON_KS,,}" == "${CANON_REPO,,}/"* || "${CANON_KS,,}" == "${CANON_REPO,,}" ]]; then
    echo "ERROR: Release keystore MUST live outside the Git repository! Found inside repo: ${CANON_KS}" >&2
    exit 1
  fi
  if (( DRY_RUN == 0 )) && [[ ! -f "$KEYSTORE_FILE" ]]; then
    echo "ERROR: Keystore file referenced by ${SIGNING_SOURCE} does not exist: ${KEYSTORE_FILE}" >&2
    exit 1
  fi
  if [[ -f "$KEYSTORE_FILE" ]]; then
    echo "PASS: Keystore configured via ${SIGNING_SOURCE} and verified OUTSIDE repo (${CANON_KS})."
  else
    echo "PASS [DRY-RUN]: Keystore path configured via ${SIGNING_SOURCE} is outside repo (${CANON_KS})."
  fi
fi

if (( DRY_RUN == 1 )); then
  echo ""
  echo "=== DRY-RUN BUILD PLAN (no APK compiled) ==="
  echo "Working directory : ${MOBILE_DIR}"
  echo "App version       : ${PUBSPEC_VERSION} (commit ${HEAD_SHA})"
  echo "Live pin host     : ${PIN_CHECK_HOST}"
  echo "Signing config    : ${SIGNING_SOURCE:-<provide key.properties or GOON_KEYSTORE_* for real build>}"
  echo "Would execute:"
  echo "  1) flutter analyze --no-pub"
  echo "  2) flutter test --no-pub"
  echo "  3) GOON_REQUIRE_RELEASE_SIGNING=true flutter build apk --release --dart-define=GOON_ENV=production --dart-define=GOON_SPKI_PINS=<redacted:${PIN_COUNT}_pins>"
  echo "  4) apksigner verify --print-certs ${MOBILE_DIR}/build/app/outputs/flutter-apk/app-release.apk"
  echo "  5) sha256sum ${MOBILE_DIR}/build/app/outputs/flutter-apk/app-release.apk"
  echo "DRY-RUN COMPLETE: All preflight checks passed."
  exit 0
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
if [[ -z "$APKSIGNER_BIN" && -n "${LOCALAPPDATA:-}" && -d "${LOCALAPPDATA}/Android/Sdk/build-tools" ]]; then
  APKSIGNER_BIN="$(find "${LOCALAPPDATA}/Android/Sdk/build-tools" -maxdepth 2 \( -name 'apksigner.bat' -o -name 'apksigner' \) 2>/dev/null | sort -V | tail -n 1 || true)"
fi

if [[ -n "$APKSIGNER_BIN" ]]; then
  APKSIGNER_TARGET="$(canonical_path "$APK_PATH")"
  CERT_INFO="$("$APKSIGNER_BIN" verify --print-certs "$APKSIGNER_TARGET")"
  echo "$CERT_INFO"
  if echo "$CERT_INFO" | grep -q "CN=Android Debug"; then
    echo "ERROR: APK is signed with Android Debug certificate! Aborting." >&2
    exit 1
  fi
else
  echo "WARN: apksigner not found on PATH / ANDROID_HOME / LOCALAPPDATA; manually verify signature before publishing." >&2
fi

if command -v sha256sum >/dev/null 2>&1; then
  sha256sum "$APK_PATH"
elif command -v shasum >/dev/null 2>&1; then
  shasum -a 256 "$APK_PATH"
elif command -v python >/dev/null 2>&1; then
  python -c "import hashlib, sys; p=sys.argv[1]; print(hashlib.sha256(open(p,'rb').read()).hexdigest(), p)" "$APK_PATH"
fi

echo "SUCCESS: Signed production APK ready at $(canonical_path "$APK_PATH")"
