#!/usr/bin/env bash
# GO-ON Secret-Prevention Pre-Commit Hook
# Blocks staged files matching sensitive filename patterns and staged additions
# matching common secret formats (Google API keys, private key headers, service-account JSON).
#
# Install into a clone:
#   cp scripts/hooks/pre-commit-secrets.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
# Or run directly as a Git pre-commit hook wrapper:
#   git config core.hooksPath scripts/hooks   (if symlinked/copied to scripts/hooks/pre-commit)

set -euo pipefail

STAGED_FILES="$(git diff --cached --name-only --diff-filter=ACMR || true)"
if [[ -z "$STAGED_FILES" ]]; then
  exit 0
fi

BLOCKED=0

check_filename() {
  local path="$1"
  local low
  low="$(printf '%s' "$path" | tr '[:upper:]' '[:lower:]')"
  local base="${low##*/}"

  # Explicit safe allowlist matching .gitignore exemptions
  case "$low" in
    .env.example|.env.production.template|app/assets/firebase/readme.md|docs/*)
      if [[ "$low" != *.jks && "$low" != *.keystore && "$low" != *.pem && "$low" != *.key && "$low" != *.p12 ]]; then
        return 0
      fi
      ;;
  esac

  # Never flag test scripts themselves by filename alone (content scan still applies)
  if [[ "$low" == tests/* ]]; then
    return 0
  fi

  # Match .gitignore secret & DB filename rules
  if [[ "$base" == ".env" || "$base" == .env.* ]]; then
    echo "BLOCKED [secret-filename]: '$path' matches .env* policy." >&2
    return 1
  fi
  if [[ "$low" == secrets/* ]]; then
    echo "BLOCKED [secret-filename]: '$path' is inside restricted secrets/ directory." >&2
    return 1
  fi
  case "$base" in
    *.pem|*.key|*.jks|*.keystore|*.p12|*.pfx|*.mobileprovision|key.properties|firebase-credentials.json)
      echo "BLOCKED [secret-filename]: '$path' is a key/keystore/credential file." >&2
      return 1
      ;;
    *firebase-adminsdk*.json|*service_account*.json|*credentials*.json|go_on_master_credentials_*|attendance_marker_all_account_credentials*)
      echo "BLOCKED [secret-filename]: '$path' matches credential/service-account pattern." >&2
      return 1
      ;;
    *.db|*.sqlite|*.sqlite3|*.db-wal|*.db-shm|*.sqlite-wal|*.sqlite-shm)
      echo "BLOCKED [database-file]: '$path' looks like a binary database file containing attendance/user data." >&2
      return 1
      ;;
  esac
  return 0
}

is_binary_ext() {
  local low
  low="$(printf '%s' "$1" | tr '[:upper:]' '[:lower:]')"
  case "$low" in
    *.png|*.jpg|*.jpeg|*.webp|*.gif|*.pdf|*.onnx|*.tflite|*.apk|*.aab|*.ipa|*.ttf|*.otf|*.ico|*.woff|*.woff2|*.so|*.dll|*.exe|*.zip)
      return 0
      ;;
  esac
  return 1
}

while IFS= read -r file; do
  [[ -z "$file" ]] && continue
  if ! check_filename "$file"; then
    BLOCKED=1
    continue
  fi

  is_binary_ext "$file" && continue

  # Skip vendored third-party lib/ and docs markdown explanatory examples
  low_path="$(printf '%s' "$file" | tr '[:upper:]' '[:lower:]')"
  if [[ "$low_path" == lib/* || "$low_path" == *.md ]]; then
    continue
  fi

  # Inspect staged added lines only (prefixed with '+' in unified=0 diff, excluding +++ header)
  ADDED_LINES="$(git diff --cached -U0 -- "$file" | grep -E '^\+[^+]' || true)"
  if [[ -z "$ADDED_LINES" ]]; then
    continue
  fi

  if printf '%s\n' "$ADDED_LINES" | grep -qE -- '-----BEGIN ([A-Z0-9 ]+ )?PRIVATE KEY-----'; then
    echo "BLOCKED [private-key-header]: Staged additions in '$file' contain a PEM PRIVATE KEY block." >&2
    BLOCKED=1
  fi

  # Match Google / Firebase API keys unless explicitly marked synthetic placeholder in dev-simulated fixtures
  AIZA_HITS="$(printf '%s\n' "$ADDED_LINES" | grep -E 'AIza[0-9A-Za-z_-]{30,}' || true)"
  if [[ -n "$AIZA_HITS" ]]; then
    if ! printf '%s\n' "$AIZA_HITS" | grep -qE 'AIzaSyDevSimulatedKey|PLACEHOLDER|FAKE_KEY'; then
      echo "BLOCKED [google-api-key]: Staged additions in '$file' contain an AIza... API key literal." >&2
      BLOCKED=1
    fi
  fi

  if printf '%s\n' "$ADDED_LINES" | grep -qE '"type"[[:space:]]*:[[:space:]]*"service_account"'; then
    echo "BLOCKED [service-account-json]: Staged additions in '$file' contain '\"type\": \"service_account\"'." >&2
    BLOCKED=1
  fi

  if printf '%s\n' "$ADDED_LINES" | grep -qE '"private_key"[[:space:]]*:[[:space:]]*"-----BEGIN'; then
    echo "BLOCKED [service-account-key]: Staged additions in '$file' contain a service-account \"private_key\" field." >&2
    BLOCKED=1
  fi
done <<< "$STAGED_FILES"

if (( BLOCKED != 0 )); then
  echo "" >&2
  echo "Commit aborted by pre-commit secret guard (scripts/hooks/pre-commit-secrets.sh)." >&2
  echo "Remove secrets/credentials from staging before committing." >&2
  exit 1
fi

exit 0
