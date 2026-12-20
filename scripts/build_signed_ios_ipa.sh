#!/bin/bash
# =============================================================================
# go-On iOS Production Build, Codesign & Verification Pipeline
# Target Platform: macOS with Xcode 15+ & Flutter 3.47.7+
# =============================================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
MOBILE_DIR="$PROJECT_ROOT/mobile"
DIST_DIR="$PROJECT_ROOT/dist"

EXPORT_METHOD="${1:-development}"
TEAM_ID="${2:-${DEVELOPMENT_TEAM:-}}"
EXPORT_PLIST="$MOBILE_DIR/ios/ExportOptions-${EXPORT_METHOD^}.plist"
if [ ! -f "$EXPORT_PLIST" ]; then
    EXPORT_PLIST="$MOBILE_DIR/ios/ExportOptions.plist"
fi

if [ -n "$TEAM_ID" ]; then
    echo "Configuring Apple Developer Team ID: $TEAM_ID"
    /usr/libexec/PlistBuddy -c "Set :teamID $TEAM_ID" "$EXPORT_PLIST" 2>/dev/null || \
    /usr/libexec/PlistBuddy -c "Add :teamID string $TEAM_ID" "$EXPORT_PLIST" 2>/dev/null || true
fi

echo "=========================================================="
echo "go-On iOS Build & Codesign Pipeline"
echo "Project Root:  $PROJECT_ROOT"
echo "Export Method: $EXPORT_METHOD"
echo "Export Plist:  $EXPORT_PLIST"
echo "=========================================================="

# 0. SPKI Pin Enforcement (fails loudly even before macOS check)
echo ""
echo "[Step 0/6] Validating production SPKI pins..."
bash "$SCRIPT_DIR/validate_spki_pins.sh"

# 1. Environment Verification
echo ""
echo "[Step 1/6] Checking macOS and Xcode environment..."
if [[ "$OSTYPE" != "darwin"* ]]; then
    echo "ERROR: iOS codesigning and IPA generation requires macOS with Xcode installed."
    echo "Current OS: $OSTYPE"
    exit 1
fi

xcodebuild -version
flutter --version

# 2. Dependency Preparation
echo ""
echo "[Step 2/6] Preparing Flutter dependencies & CocoaPods..."
cd "$MOBILE_DIR"
flutter pub get

cd ios
pod install --repo-update
cd ..

# 3. Build & Archive with Codesign
echo ""
echo "[Step 3/6] Verifying live server SPKI pins and building signed iOS IPA..."
if [[ "${GOON_ENV:-production}" == "production" ]]; then
    bash "$SCRIPT_DIR/check_pins_live.sh" "${GOON_PIN_HOST:-goonapi.catalystappsail.in}" "$GOON_SPKI_PINS"
fi
# Note: Do NOT use --no-codesign!
flutter build ipa --release \
  --dart-define=GOON_ENV="${GOON_ENV:-production}" \
  --dart-define="GOON_SPKI_PINS=${GOON_SPKI_PINS:-}" \
  --export-options-plist="$EXPORT_PLIST" -v

IPA_PATH=$(find "$MOBILE_DIR/build/ios/ipa" -name "*.ipa" | head -n 1)
if [ -z "$IPA_PATH" ] || [ ! -f "$IPA_PATH" ]; then
    echo "ERROR: Flutter did not produce an .ipa artifact in build/ios/ipa"
    exit 1
fi

echo "Successfully built IPA at: $IPA_PATH"

# 4. Strict Codesign Validation
echo ""
echo "[Step 4/6] Validating cryptographic signature and packaging..."
VERIFY_DIR="/tmp/goon-ipa-verify-$$"
mkdir -p "$VERIFY_DIR"
unzip -q "$IPA_PATH" -d "$VERIFY_DIR"

APP_PATH="$VERIFY_DIR/Payload/Runner.app"
if [ ! -d "$APP_PATH" ]; then
    echo "ERROR: Payload/Runner.app not found inside exported IPA!"
    rm -rf "$VERIFY_DIR"
    exit 1
fi

# Check embedded provisioning profile if not an App Store submission
if [ "$EXPORT_METHOD" != "app-store" ]; then
    if [ ! -f "$APP_PATH/embedded.mobileprovision" ]; then
        echo "WARNING: embedded.mobileprovision is missing. Direct device install requires a provisioning profile."
    else
        echo "  -> embedded.mobileprovision: PRESENT"
    fi
fi

# Check CodeResources
if [ ! -f "$APP_PATH/_CodeSignature/CodeResources" ]; then
    echo "ERROR: _CodeSignature/CodeResources is missing! App is unsigned (Error 0xe800801c)."
    rm -rf "$VERIFY_DIR"
    exit 1
else
    echo "  -> _CodeSignature/CodeResources: PRESENT"
fi

# Strict codesign verification
echo "Running codesign --verify --deep --strict on Runner.app..."
codesign --verify --deep --strict --verbose=2 "$APP_PATH"

echo "Signing details:"
codesign -dv --verbose=4 "$APP_PATH"

rm -rf "$VERIFY_DIR"

# 5. Distribute & Record Artifacts
echo ""
echo "[Step 5/6] Copying verified IPA to project distribution folder..."
mkdir -p "$DIST_DIR"

VERSION=$(grep 'version:' "$MOBILE_DIR/pubspec.yaml" | awk '{print $2}' | cut -d'+' -f1)
VERSION_CODE=$(grep 'version:' "$MOBILE_DIR/pubspec.yaml" | awk '{print $2}' | cut -d'+' -f2)

TARGET_IPA="$DIST_DIR/go-on-v${VERSION}.ipa"
LATEST_IPA="$DIST_DIR/go-on-latest.ipa"

cp "$IPA_PATH" "$TARGET_IPA"
cp "$IPA_PATH" "$LATEST_IPA"

FILE_SIZE=$(wc -c < "$TARGET_IPA" | tr -d ' ')
SHA256=$(shasum -a 256 "$TARGET_IPA" | awk '{print $1}')

echo "=========================================================="
echo "BUILD & VERIFICATION COMPLETE"
echo "Target IPA:     $TARGET_IPA"
echo "Latest Alias:   $LATEST_IPA"
echo "Version:        $VERSION (Build $VERSION_CODE)"
echo "File Size:      $FILE_SIZE bytes"
echo "SHA-256:        $SHA256"
echo "=========================================================="

# 6. Database Registration (optional if python is available)
if command -v python3 &> /dev/null; then
    echo ""
    echo "[Step 6/6] Registering iOS release in backend database..."
    python3 "$PROJECT_ROOT/scripts/register_ios_release.py" || true
fi
