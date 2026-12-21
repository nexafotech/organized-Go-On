#!/usr/bin/env python3
"""GO-ON single release readiness gate.

Evaluates every pre-release gate and prints one status line per gate:
  [PASS] <Gate>: <summary>
  [FAIL] <Gate>: <reason>
  [SKIP] <Gate>: <reason>

Prints `VERDICT: GO` and exits 0 only when zero gates FAIL.
Prints `VERDICT: NO-GO` and exits 1 when one or more gates FAIL.
Never prints secret values, private keys, tokens, or passwords.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Sequence

REPO_DEFAULT = Path(__file__).resolve().parent.parent

ALLOWED_SECRET_DOCS = {
    ".env.example",
    ".env.production.template",
    "app/assets/firebase/readme.md",
}

# Intentionally-tracked public Firebase client configurations. Their `AIza...`
# keys are public client identifiers (not private server credentials) and must
# be restricted by app/referrer in Google Cloud Console (never removed).
# Private keys and service-account JSONs remain disallowed even in these paths.
ALLOWED_PUBLIC_FIREBASE_CLIENT_CONFIGS = {
    "mobile/android/app/google-services.json",
    "mobile/ios/Runner/GoogleService-Info.plist",
    "client/firebase-messaging-sw.js",
}
_ALLOWED_PUBLIC_FIREBASE_CLIENT_CONFIGS_LOWER = {
    p.lower() for p in ALLOWED_PUBLIC_FIREBASE_CLIENT_CONFIGS
}

SENSITIVE_BASENAME_EXACT = {
    ".env",
    "key.properties",
    "firebase-credentials.json",
}

SENSITIVE_EXTS = (
    ".pem",
    ".key",
    ".jks",
    ".keystore",
    ".p12",
    ".pfx",
    ".mobileprovision",
    ".db",
    ".sqlite",
    ".sqlite3",
    ".db-wal",
    ".db-shm",
    ".sqlite-wal",
    ".sqlite-shm",
)

SENSITIVE_SUBSTRINGS = (
    "firebase-adminsdk",
    "service_account",
    "go_on_master_credentials_",
    "attendance_marker_all_account_credentials",
)

PIN_PLACEHOLDER_PATTERNS = (
    "PLACEHOLDER",
    "REPLACE",
    "EXAMPLE",
    "DUMMY",
    "CHANGEME",
    "<",
    ">",
)

BACKUP_EXTENSIONS = (".sql", ".dump", ".db", ".sqlite", ".sqlite3", ".tar.gz", ".gz", ".bak")

AIZA_REGEX = re.compile(r"AIza[0-9A-Za-z_-]{30,}")
AIZA_SAFE_MARKER = re.compile(r"AIzaSyDevSimulatedKey|PLACEHOLDER|FAKE_KEY")
PEM_KEY_REGEX = re.compile(r"-----BEGIN ([A-Z ]* )?PRIVATE KEY-----")
SERVICE_ACCOUNT_REGEX = re.compile(r'"type"\s*:\s*"service_account"')
SERVICE_ACCOUNT_PK_REGEX = re.compile(r'"private_key"\s*:\s*"-----BEGIN')
SPKI_B64_REGEX = re.compile(r"^[A-Za-z0-9+/]{43}=$")

CREDENTIAL_GUARD_PATHS = {
    "scripts/publish_release_live.py",
    "scripts/post_launch_watch.py",
    "scripts/verify_prod_readiness.py",
    "scripts/smoke_test.py",
    "scripts/pilot_daily_report.py",
    "scripts/pilot_photo_eval.py",
    "scripts/register_ios_release.py",
}
HARDCODED_CREDENTIAL_REGEX = re.compile(
    r"""(?ix)
    (?:['"](?:password|passwd|secret_key|api_key|token)['"]\s*:\s*
     | \b(?:password|admin_password|api_key|secret_key)\s*=\s*)
    (['"])([^'"\r\n]{4,})\1
    """
)
CREDENTIAL_SAFE_MARKER = re.compile(r"(?i)(PLACEHOLDER|EXAMPLE|DUMMY|CHANGEME|FAKE_KEY|TEST_|YOUR_|<|>)")


@dataclass
class GateResult:
    gate: str
    status: str  # PASS | FAIL | SKIP
    detail: str


def _run(cmd: Sequence[str], cwd: Path, timeout: int = 30, env: Optional[dict] = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        list(cmd),
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def _find_bash() -> Optional[str]:
    candidates = [
        r"C:\Program Files\Git\bin\bash.exe",
        shutil.which("bash"),
    ]
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    return None


def _is_within(child: Path, parent: Path) -> bool:
    try:
        child_res = child.resolve()
        parent_res = parent.resolve()
        child_res.relative_to(parent_res)
        return True
    except ValueError:
        return False


def _read_pubspec_version(repo_root: Path) -> tuple[Optional[str], Optional[str], Optional[str]]:
    pubspec = repo_root / "mobile" / "pubspec.yaml"
    if not pubspec.is_file():
        return None, None, "mobile/pubspec.yaml missing"
    content = pubspec.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^\s*version:\s*([0-9]+\.[0-9]+\.[0-9]+)\+([0-9]+)\s*$", content, re.MULTILINE)
    if not m:
        return None, None, "could not parse version: X.Y.Z+B in mobile/pubspec.yaml"
    return m.group(1), m.group(2), None


def check_git_gate(
    repo_root: Path,
    expected_tag: Optional[str],
    expected_commit: Optional[str],
    pubspec_ver: Optional[str],
) -> GateResult:
    try:
        st = _run(["git", "status", "--porcelain", "--untracked-files=normal"], repo_root)
    except Exception as exc:
        return GateResult("Git", "FAIL", f"git invocation failed: {exc}")
    if st.returncode != 0:
        return GateResult("Git", "FAIL", f"not a valid git repository ({st.stderr.strip()})")
    raw_entries = [line for line in st.stdout.splitlines() if line.strip()]
    dirty: List[str] = []
    ignored_audit_paths: List[str] = []
    for line in raw_entries:
        xy = line[:2]
        path_part = line[3:].strip().strip('"').replace("\\", "/")
        if xy == "??" and (path_part == "audit_report_v2/" or path_part == "audit_report_v2" or path_part.startswith("audit_report_v2/")):
            ignored_audit_paths.append(path_part)
        else:
            dirty.append(line)

    if dirty:
        return GateResult("Git", "FAIL", f"working tree is dirty ({len(dirty)} uncommitted/untracked path(s))")

    note = " (untracked audit_report_v2/ flagged & ignored)" if ignored_audit_paths else ""

    head_res = _run(["git", "rev-parse", "HEAD"], repo_root)
    if head_res.returncode != 0 or not head_res.stdout.strip():
        return GateResult("Git", "FAIL", "cannot resolve HEAD commit")
    head_sha = head_res.stdout.strip()

    tag_name = expected_tag or os.environ.get("GOON_EXPECTED_TAG") or (f"v{pubspec_ver}" if pubspec_ver else None)
    if not tag_name:
        return GateResult("Git", "FAIL", "cannot determine expected tag name")

    tag_res = _run(["git", "rev-parse", "--verify", f"refs/tags/{tag_name}^{{commit}}"], repo_root)
    if tag_res.returncode != 0 or not tag_res.stdout.strip():
        return GateResult("Git", "FAIL", f"expected tag '{tag_name}' does not exist locally")
    tag_sha = tag_res.stdout.strip()

    target_commit = expected_commit or os.environ.get("GOON_EXPECTED_COMMIT")
    if target_commit:
        if not head_sha.lower().startswith(target_commit.lower()):
            return GateResult("Git", "FAIL", f"HEAD {head_sha[:7]} does not match expected commit {target_commit[:7]}")
        return GateResult("Git", "PASS", f"clean tree on commit {head_sha[:7]} (tag {tag_name} exists locally){note}")

    if head_sha != tag_sha:
        return GateResult(
            "Git",
            "FAIL",
            f"HEAD {head_sha[:7]} is not at tag {tag_name} ({tag_sha[:7]})",
        )
    return GateResult("Git", "PASS", f"clean tree on local tag {tag_name} ({head_sha[:7]}){note}")


def check_version_gate(repo_root: Path) -> tuple[GateResult, Optional[str]]:
    pub_ver, pub_build, err = _read_pubspec_version(repo_root)
    if err or not pub_ver:
        return GateResult("Version", "FAIL", err or "pubspec version missing"), None

    cfg_path = repo_root / "app" / "core" / "config.py"
    if not cfg_path.is_file():
        return GateResult("Version", "FAIL", "app/core/config.py missing"), pub_ver
    cfg_text = cfg_path.read_text(encoding="utf-8", errors="replace")
    m_cfg = re.search(r'^\s*VERSION(?:\s*:\s*str)?\s*=\s*["\']([0-9]+\.[0-9]+\.[0-9]+)["\']', cfg_text, re.MULTILINE)
    if not m_cfg:
        return GateResult("Version", "FAIL", "could not parse VERSION in app/core/config.py"), pub_ver
    cfg_ver = m_cfg.group(1)

    client_path = repo_root / "client" / "version.json"
    if not client_path.is_file():
        return GateResult("Version", "FAIL", "client/version.json missing"), pub_ver
    try:
        client_data = json.loads(client_path.read_text(encoding="utf-8", errors="replace"))
    except Exception as exc:
        return GateResult("Version", "FAIL", f"invalid client/version.json ({exc})"), pub_ver

    client_ver = str(client_data.get("version", "")).strip()
    client_build = str(client_data.get("build_number", "")).strip()

    if not (pub_ver == cfg_ver == client_ver):
        return (
            GateResult(
                "Version",
                "FAIL",
                f"mismatch: pubspec={pub_ver}, config.py={cfg_ver}, client/version.json={client_ver}",
            ),
            pub_ver,
        )
    if client_build and pub_build and client_build != pub_build:
        return (
            GateResult(
                "Version",
                "FAIL",
                f"build_number mismatch: pubspec={pub_build}, client/version.json={client_build}",
            ),
            pub_ver,
        )
    return GateResult("Version", "PASS", f"pubspec, backend config, and client/version.json agree on {pub_ver}+{pub_build}"), pub_ver


def _normalize_pin(raw: str) -> str:
    p = raw.strip()
    if p.lower().startswith("sha256/"):
        p = p[7:]
        if len(p) == 45 and p.startswith("/"):
            p = p[1:]
    return p


def check_pins_gate(
    repo_root: Path,
    live: bool,
    pins_raw: Optional[str],
    prod_host: Optional[str],
) -> GateResult:
    if not live:
        return GateResult("Pins", "SKIP", "live check skipped (pass --live to verify GOON_SPKI_PINS against GOON_PROD_HOST)")

    pins_val = pins_raw if pins_raw is not None else os.environ.get("GOON_SPKI_PINS", "")
    host_val = (prod_host if prod_host is not None else os.environ.get("GOON_PROD_HOST", "")).strip()

    tokens = [t.strip() for t in re.split(r"[,;]", pins_val) if t.strip()]
    if len(tokens) < 2:
        return GateResult("Pins", "FAIL", f"GOON_SPKI_PINS requires at least 2 pins (found {len(tokens)})")

    normalized: List[str] = []
    for tok in tokens:
        up = tok.upper()
        if any(marker in up for marker in PIN_PLACEHOLDER_PATTERNS):
            return GateResult("Pins", "FAIL", "GOON_SPKI_PINS contains placeholder text")
        norm = _normalize_pin(tok)
        if not SPKI_B64_REGEX.match(norm):
            return GateResult("Pins", "FAIL", "GOON_SPKI_PINS contains an invalid SPKI SHA-256 base64 hash")
        normalized.append(norm)

    if len(set(normalized)) < 2:
        return GateResult("Pins", "FAIL", "GOON_SPKI_PINS must contain at least 2 distinct pins (primary + backup)")

    if not host_val:
        return GateResult("Pins", "FAIL", "GOON_PROD_HOST is required when --live is passed")

    script_path = repo_root / "scripts" / "check_pins_live.sh"
    if not script_path.is_file():
        return GateResult("Pins", "FAIL", "scripts/check_pins_live.sh missing")

    bash_exe = _find_bash()
    if not bash_exe:
        return GateResult("Pins", "FAIL", "bash executable not found to run scripts/check_pins_live.sh")

    env = os.environ.copy()
    env["MSYS_NO_PATHCONV"] = "1"
    res = _run([bash_exe, str(script_path), host_val, ",".join(normalized)], repo_root, timeout=30, env=env)
    if res.returncode != 0:
        err_line = (res.stderr or res.stdout or "").strip().splitlines()[-1:] or ["mismatch or TLS error"]
        return GateResult("Pins", "FAIL", f"check_pins_live.sh failed for {host_val}: {err_line[0]}")

    return GateResult("Pins", "PASS", f"{len(normalized)} real pins verified against live host {host_val}")


def check_keystore_gate(
    repo_root: Path,
    keystore_path_arg: Optional[str],
    key_properties_arg: Optional[str],
) -> GateResult:
    ks_raw = (keystore_path_arg if keystore_path_arg is not None else os.environ.get("GOON_KEYSTORE_PATH", "")).strip()
    kp_raw = (key_properties_arg if key_properties_arg is not None else os.environ.get("GOON_KEY_PROPERTIES", "")).strip()
    if not kp_raw:
        default_kp = repo_root / "mobile" / "android" / "key.properties"
        if default_kp.exists():
            kp_raw = str(default_kp)

    if not ks_raw:
        return GateResult("Keystore", "FAIL", "GOON_KEYSTORE_PATH is not set")
    if not kp_raw:
        return GateResult("Keystore", "FAIL", "GOON_KEY_PROPERTIES is not set")

    ks_path = Path(ks_raw)
    kp_path = Path(kp_raw)

    if not ks_path.is_file():
        return GateResult("Keystore", "FAIL", "GOON_KEYSTORE_PATH file does not exist")
    if not kp_path.is_file():
        return GateResult("Keystore", "FAIL", "key.properties file does not exist")

    if _is_within(ks_path, repo_root):
        return GateResult("Keystore", "FAIL", "GOON_KEYSTORE_PATH must reside OUTSIDE the repository")
    if _is_within(kp_path, repo_root):
        return GateResult("Keystore", "FAIL", "key.properties must reside OUTSIDE the repository")

    return GateResult("Keystore", "PASS", "GOON_KEYSTORE_PATH and key.properties exist outside repository")


def _is_sensitive_tracked_filename(rel_path: str) -> Optional[str]:
    low = rel_path.replace("\\", "/").lower()
    base = low.rsplit("/", 1)[-1]
    if low in ALLOWED_SECRET_DOCS or low.startswith(("docs/", "tests/", "lib/")):
        if not low.endswith((".jks", ".keystore", ".pem", ".key", ".p12")):
            return None
    if base == ".env" or base.startswith(".env."):
        return ".env*"
    if low.startswith("secrets/"):
        return "secrets/*"
    if base in SENSITIVE_BASENAME_EXACT or base.endswith(SENSITIVE_EXTS):
        return f"sensitive extension/basename ({base})"
    if base.endswith(".json") and any(sub in base for sub in ("firebase-adminsdk", "service_account", "credentials")):
        return f"credential json ({base})"
    if any(sub in base for sub in ("go_on_master_credentials_", "attendance_marker_all_account_credentials")):
        return f"credential filename ({base})"
    return None


def _scan_tracked_files_for_secrets(repo_root: Path) -> tuple[Optional[str], List[str]]:
    """Scan all tracked files directly for sensitive filenames and secret patterns."""
    ls_res = _run(["git", "ls-files"], repo_root)
    if ls_res.returncode != 0:
        return "git ls-files failed", []

    violations: List[str] = []
    for raw_rel in ls_res.stdout.splitlines():
        rel = raw_rel.strip().replace("\\", "/")
        if not rel:
            continue
        fname_reason = _is_sensitive_tracked_filename(rel)
        if fname_reason:
            violations.append(f"{rel} [{fname_reason}]")
            continue

        low = rel.lower()
        if (
            low.startswith("tests/")
            or low.startswith("lib/")
            or low.startswith("docs/")
            or low.endswith(".md")
            or low in ALLOWED_SECRET_DOCS
        ):
            continue

        full = repo_root / rel
        if not full.is_file():
            continue
        try:
            raw_bytes = full.read_bytes()
        except OSError:
            continue
        if b"\x00" in raw_bytes[:4096]:
            continue
        text = raw_bytes.decode("utf-8", errors="replace")

        if PEM_KEY_REGEX.search(text):
            violations.append(f"{rel} [private-key-header]")
            continue
        if SERVICE_ACCOUNT_REGEX.search(text) or SERVICE_ACCOUNT_PK_REGEX.search(text):
            violations.append(f"{rel} [service-account-json]")
            continue
        if low not in _ALLOWED_PUBLIC_FIREBASE_CLIENT_CONFIGS_LOWER:
            for m in AIZA_REGEX.finditer(text):
                if not AIZA_SAFE_MARKER.search(m.group(0)):
                    violations.append(f"{rel} [google-api-key]")
                    break
        if low in CREDENTIAL_GUARD_PATHS:
            for m in HARDCODED_CREDENTIAL_REGEX.finditer(text):
                if not CREDENTIAL_SAFE_MARKER.search(m.group(2)):
                    violations.append(f"{rel} [hardcoded-credential-literal]")
                    break

    return None, violations


def check_secrets_gate(repo_root: Path, hook_path_arg: Optional[str] = None) -> GateResult:
    hook_issues: List[str] = []
    if hook_path_arg:
        hook_path = Path(hook_path_arg)
    else:
        hp_res = _run(["git", "rev-parse", "--git-path", "hooks/pre-commit"], repo_root)
        if hp_res.returncode != 0 or not hp_res.stdout.strip():
            hook_path = None
            hook_issues.append("cannot resolve git hooks/pre-commit path")
        else:
            hp = Path(hp_res.stdout.strip())
            hook_path = hp if hp.is_absolute() else (repo_root / hp)

    if hook_path is not None:
        if not hook_path.is_file():
            hook_issues.append(
                "pre-commit secret hook is not installed (install scripts/hooks/pre-commit-secrets.sh to .git/hooks/pre-commit)"
            )
        else:
            hook_text = hook_path.read_text(encoding="utf-8", errors="replace")
            if "pre-commit-secrets" not in hook_text and "BLOCKED [" not in hook_text:
                hook_issues.append("installed pre-commit hook does not include GO-ON secret guard")
            elif os.name != "nt" and not os.access(hook_path, os.X_OK):
                hook_issues.append("installed pre-commit hook is not executable")

    # Always scan tracked files at runtime regardless of hook installation status.
    scan_err, violations = _scan_tracked_files_for_secrets(repo_root)
    if scan_err:
        issues = [scan_err] + hook_issues
        return GateResult("Secrets", "FAIL", "; ".join(issues))

    if violations:
        sample = ", ".join(violations[:3])
        extra = f" (+{len(violations) - 3} more)" if len(violations) > 3 else ""
        msg = f"tracked secret match(es): {sample}{extra}"
        if hook_issues:
            msg = f"{msg}; {'; '.join(hook_issues)}"
        return GateResult("Secrets", "FAIL", msg)

    if hook_issues:
        return GateResult("Secrets", "FAIL", f"{'; '.join(hook_issues)} (tracked-file scan clean)")

    return GateResult("Secrets", "PASS", "pre-commit hook installed and zero secret pattern matches in tracked files")


def _verify_sha256_sidecar(backup_file: Path, sidecar_file: Path) -> tuple[bool, str]:
    sidecar_text = sidecar_file.read_text(encoding="utf-8", errors="replace").strip()
    m = re.search(r"([a-fA-F0-9]{64})", sidecar_text)
    if not m:
        return False, f"no SHA-256 digest found in {sidecar_file.name}"
    expected = m.group(1).lower()
    h = hashlib.sha256()
    with backup_file.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    actual = h.hexdigest().lower()
    if actual != expected:
        return False, f"SHA-256 mismatch for {backup_file.name}"
    return True, f"verified {backup_file.name} against {sidecar_file.name}"


def check_db_gate(
    repo_root: Path,
    backup_dir_arg: Optional[str],
    backup_file_arg: Optional[str],
) -> GateResult:
    explicit_file = (backup_file_arg or os.environ.get("GOON_BACKUP_FILE", "")).strip()
    if explicit_file:
        bf = Path(explicit_file)
        if not bf.is_file():
            return GateResult("DB", "FAIL", f"backup file not found: {bf.name}")
        sc = Path(f"{bf}.sha256")
        if not sc.is_file():
            return GateResult("DB", "FAIL", f"missing sidecar checksum {sc.name}")
        ok, msg = _verify_sha256_sidecar(bf, sc)
        return GateResult("DB", "PASS" if ok else "FAIL", msg)

    search_dirs: List[Path] = []
    dir_raw = (backup_dir_arg or os.environ.get("GOON_BACKUP_DIR", "")).strip()
    if dir_raw:
        search_dirs.append(Path(dir_raw))
    else:
        search_dirs.extend([repo_root / "backups", repo_root / "tmp_backups"])

    candidates: List[tuple[Path, Path]] = []
    for d in search_dirs:
        if not d.is_dir():
            continue
        for entry in sorted(d.iterdir()):
            if not entry.is_file():
                continue
            if entry.name.endswith(".sha256"):
                continue
            if entry.name.lower().endswith(BACKUP_EXTENSIONS):
                sc = Path(f"{entry}.sha256")
                if sc.is_file():
                    candidates.append((entry, sc))

    if not candidates:
        return GateResult("DB", "FAIL", "no verified DB backup with matching .sha256 sidecar found")

    # Verify the newest matching backup file by mtime
    candidates.sort(key=lambda pair: pair[0].stat().st_mtime, reverse=True)
    bf, sc = candidates[0]
    ok, msg = _verify_sha256_sidecar(bf, sc)
    return GateResult("DB", "PASS" if ok else "FAIL", msg)


def check_rotation_gate(repo_root: Path) -> GateResult:
    log_path = repo_root / "docs" / "SECRET_ROTATION_LOG.md"
    if not log_path.is_file():
        return GateResult("Rotation", "FAIL", "docs/SECRET_ROTATION_LOG.md missing")

    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    signed_entries = 0
    for line in lines:
        s = line.strip()
        if not s.startswith("|") or s.startswith("|---") or s.startswith("| ---"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 3:
            continue
        header_low = "|".join(cells).lower()
        if "item" in header_low and "date" in header_low:
            continue
        joined_up = " ".join(cells).upper()
        if any(tok in joined_up for tok in ("PENDING", "TBD", "TODO", "<DATE>", "<NAME>", "YYYY-MM-DD")):
            continue
        has_date = any(re.search(r"\b20[2-9][0-9]-[01][0-9]-[0-3][0-9]\b", c) for c in cells)
        non_empty_cells = [c for c in cells if c and c not in ("-", "N/A")]
        if has_date and len(non_empty_cells) >= 3:
            signed_entries += 1

    if signed_entries == 0:
        return GateResult("Rotation", "FAIL", "docs/SECRET_ROTATION_LOG.md has no signed-off completed entry (all blank/PENDING)")
    return GateResult("Rotation", "PASS", f"docs/SECRET_ROTATION_LOG.md has {signed_entries} signed-off entry(ies)")


def check_catalyst_gate(repo_root: Path) -> GateResult:
    cat_path = repo_root / "docs" / "CATALYST_CONFIRMATION.md"
    if not cat_path.is_file():
        return GateResult("Catalyst", "FAIL", "docs/CATALYST_CONFIRMATION.md missing")

    text = cat_path.read_text(encoding="utf-8", errors="replace")
    m_date = re.search(r"^\s*(?:-\s*)?\**Reply Date\**:?\**\s*(.+)$", text, re.MULTILINE | re.IGNORECASE)
    if not m_date:
        return GateResult("Catalyst", "FAIL", "docs/CATALYST_CONFIRMATION.md missing 'Reply Date:' line")
    date_val = m_date.group(1).strip().strip("`*_")
    if (
        not re.search(r"\b20[2-9][0-9]-[01][0-9]-[0-3][0-9]\b", date_val)
        or any(tok in date_val.upper() for tok in ("YYYY", "PENDING", "TBD", "<"))
    ):
        return GateResult("Catalyst", "FAIL", "docs/CATALYST_CONFIRMATION.md Reply Date is blank or placeholder")

    # Require substantive reply content beyond template placeholders
    body_lines = [
        ln.strip()
        for ln in text.splitlines()
        if ln.strip()
        and not ln.strip().startswith("#")
        and not ln.strip().startswith("<!--")
        and "Reply Date" not in ln
        and not any(ph in ln.upper() for ph in ("PENDING", "<PASTE", "YYYY-MM-DD", "TBD"))
    ]
    if not body_lines or sum(len(ln) for ln in body_lines) < 15:
        return GateResult("Catalyst", "FAIL", "docs/CATALYST_CONFIRMATION.md contains no recorded support reply")

    return GateResult("Catalyst", "PASS", f"docs/CATALYST_CONFIRMATION.md records reply dated {date_val[:20]}")


def check_tests_gate(repo_root: Path, version: Optional[str]) -> GateResult:
    if not version:
        return GateResult("Tests", "FAIL", "version unknown; cannot locate release_artifacts/<version>/TEST_REPORT.md")

    candidates = [
        repo_root / "release_artifacts" / f"v{version}" / "TEST_REPORT.md",
        repo_root / "release_artifacts" / version / "TEST_REPORT.md",
    ]
    report_path = next((p for p in candidates if p.is_file()), None)
    if not report_path:
        return GateResult("Tests", "FAIL", f"release_artifacts/v{version}/TEST_REPORT.md missing")

    head_res = _run(["git", "rev-parse", "HEAD"], repo_root)
    if head_res.returncode != 0 or not head_res.stdout.strip():
        return GateResult("Tests", "FAIL", "cannot resolve HEAD commit to verify TEST_REPORT.md")
    head_sha = head_res.stdout.strip()
    short_sha = head_sha[:7]

    text = report_path.read_text(encoding="utf-8", errors="replace")
    matched_ref: Optional[str] = short_sha if short_sha.lower() in text.lower() else None

    if not matched_ref:
        # A tracked TEST_REPORT.md cannot contain the SHA-1 of the commit that introduces it;
        # allow referencing HEAD~1 if HEAD only modified release_artifacts/ or docs/ files.
        changed_res = _run(["git", "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD"], repo_root)
        parent_res = _run(["git", "rev-parse", "HEAD~1"], repo_root)
        if changed_res.returncode == 0 and parent_res.returncode == 0 and parent_res.stdout.strip():
            changed_files = [c.strip().replace("\\", "/") for c in changed_res.stdout.splitlines() if c.strip()]
            parent_short = parent_res.stdout.strip()[:7]
            docs_only = bool(changed_files) and all(
                p.startswith(("release_artifacts/", "docs/")) for p in changed_files
            )
            if docs_only and parent_short.lower() in text.lower():
                matched_ref = f"{parent_short} (report-only HEAD {short_sha})"

    if not matched_ref:
        return GateResult(
            "Tests",
            "FAIL",
            f"{report_path.relative_to(repo_root).as_posix()} does not reference current commit {short_sha}",
        )

    m_fail = re.search(
        r"Failures across all suites:\**\s*(?:\*\*|`)*([0-9]+)`?\s+failures?",
        text,
        re.IGNORECASE,
    )
    if not m_fail:
        return GateResult("Tests", "FAIL", "could not parse 'Failures across all suites' in TEST_REPORT.md")
    fail_count = int(m_fail.group(1))
    if fail_count != 0:
        return GateResult("Tests", "FAIL", f"TEST_REPORT.md reports {fail_count} failure(s)")

    return GateResult(
        "Tests",
        "PASS",
        f"{report_path.relative_to(repo_root).as_posix()} verifies commit {matched_ref} with 0 failures",
    )


def _find_apksigner() -> Optional[str]:
    override = os.environ.get("APKSIGNER_PATH", "").strip()
    if override and os.path.isfile(override):
        return override
    sys_path = shutil.which("apksigner")
    if sys_path:
        return sys_path
    # Check Android SDK build-tools
    local_app = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~/AppData/Local")
    roots = [
        Path(local_app) / "Android" / "Sdk" / "build-tools",
        *(Path(p) / "build-tools" for p in (os.environ.get("ANDROID_HOME"), os.environ.get("ANDROID_SDK_ROOT")) if p),
    ]
    for root in roots:
        if not root.is_dir():
            continue
        for vdir in sorted(root.iterdir(), reverse=True):
            if not vdir.is_dir():
                continue
            for name in ("apksigner.bat", "apksigner.exe", "apksigner"):
                cand = vdir / name
                if cand.is_file():
                    return str(cand)
    return None


def check_apk_gate(repo_root: Path, apk_arg: Optional[str]) -> GateResult:
    apk_raw = (apk_arg or os.environ.get("GOON_APK_PATH", "")).strip()
    apk_path = Path(apk_raw) if apk_raw else (repo_root / "mobile" / "build" / "app" / "outputs" / "flutter-apk" / "app-release.apk")

    if not apk_path.is_file():
        return GateResult("APK", "FAIL", f"release APK not found at {apk_path.as_posix()}")

    apksigner = _find_apksigner()
    if not apksigner:
        return GateResult("APK", "FAIL", "apksigner not found on PATH or Android SDK build-tools")

    try:
        res = _run([apksigner, "verify", "--print-certs", str(apk_path)], repo_root, timeout=30)
    except Exception as exc:
        return GateResult("APK", "FAIL", f"apksigner invocation failed: {exc}")

    combined = f"{res.stdout}\n{res.stderr}".strip()
    if res.returncode != 0:
        return GateResult("APK", "FAIL", f"apksigner verification failed for {apk_path.name}")

    if "android debug" in combined.lower():
        return GateResult("APK", "FAIL", f"{apk_path.name} is signed with CN=Android Debug; release key required")

    return GateResult("APK", "PASS", f"{apk_path.name} verified by apksigner with non-debug signer")


def run_preflight(
    repo_root: Path,
    *,
    live: bool = False,
    expected_tag: Optional[str] = None,
    expected_commit: Optional[str] = None,
    pins: Optional[str] = None,
    prod_host: Optional[str] = None,
    keystore_path: Optional[str] = None,
    key_properties: Optional[str] = None,
    backup_dir: Optional[str] = None,
    backup_file: Optional[str] = None,
    apk_path: Optional[str] = None,
    hook_path: Optional[str] = None,
) -> tuple[bool, List[GateResult]]:
    ver_gate, pub_ver = check_version_gate(repo_root)
    results = [
        check_git_gate(repo_root, expected_tag, expected_commit, pub_ver),
        ver_gate,
        check_pins_gate(repo_root, live, pins, prod_host),
        check_keystore_gate(repo_root, keystore_path, key_properties),
        check_secrets_gate(repo_root, hook_path),
        check_db_gate(repo_root, backup_dir, backup_file),
        check_rotation_gate(repo_root),
        check_catalyst_gate(repo_root),
        check_tests_gate(repo_root, pub_ver),
        check_apk_gate(repo_root, apk_path),
    ]
    all_go = all(r.status != "FAIL" for r in results)
    return all_go, results


def format_report(results: Iterable[GateResult], go: bool) -> str:
    lines = [f"[{r.status}] {r.gate}: {r.detail}" for r in results]
    lines.append(f"VERDICT: {'GO' if go else 'NO-GO'}")
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="GO-ON single release preflight gate")
    parser.add_argument("--repo-root", default=str(REPO_DEFAULT), help="Repository root path")
    parser.add_argument("--live", action="store_true", help="Verify live TLS certificate against GOON_SPKI_PINS")
    parser.add_argument("--expected-tag", default=None, help="Expected local tag (default v<pubspec version>)")
    parser.add_argument("--expected-commit", default=None, help="Expected HEAD commit prefix")
    parser.add_argument("--prod-host", default=None, help="Override GOON_PROD_HOST")
    parser.add_argument("--keystore-path", default=None, help="Override GOON_KEYSTORE_PATH")
    parser.add_argument("--key-properties", default=None, help="Override GOON_KEY_PROPERTIES")
    parser.add_argument("--backup-dir", default=None, help="Override backup directory")
    parser.add_argument("--backup-file", default=None, help="Override explicit backup file path")
    parser.add_argument("--apk", default=None, help="Override APK path")
    args = parser.parse_args(argv)

    go, results = run_preflight(
        Path(args.repo_root),
        live=args.live,
        expected_tag=args.expected_tag,
        expected_commit=args.expected_commit,
        prod_host=args.prod_host,
        keystore_path=args.keystore_path,
        key_properties=args.key_properties,
        backup_dir=args.backup_dir,
        backup_file=args.backup_file,
        apk_path=args.apk,
    )
    print(format_report(results, go))
    return 0 if go else 1


if __name__ == "__main__":
    sys.exit(main())
