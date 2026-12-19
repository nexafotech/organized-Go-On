"""GO-ON Local Launch Preflight Check (PASS/FAIL/WARN, NEVER Prints Secret Values).

Checks:
1. Current Git branch name
2. Tracked Git files clean (`git diff --quiet HEAD` / no modified/staged tracked files)
3. `mobile/pubspec.yaml` version equals expected (`2.3.1+43`)
4. Release signing config present (`mobile/android/key.properties` OR `GOON_KEYSTORE_*` env vars — names only)
5. `GOON_REQUIRE_RELEASE_SIGNING` enforcement verified (in `build.gradle.kts` and runtime env)
6. Zero tracked secret / credential / keystore files in Git index
7. Database backup file exists and its computed SHA-256 matches its `.sha256` file

Usage:
    python scripts/preflight_local.py [--repo-root .] [--backup-dir backups] [--expected-version 2.3.1+43]
"""
import argparse
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Tuple


SENSITIVE_TRACKED_EXACT = {".env", "key.properties", "mobile/android/key.properties", "firebase-credentials.json"}
KEYSTORE_ENV_NAMES = (
    "GOON_KEYSTORE_PATH",
    "GOON_KEYSTORE_PASSWORD",
    "GOON_KEYSTORE_ALIAS",
    "GOON_KEY_PASSWORD",
)


def parse_sha256_file(sha_path: Path) -> Tuple[Optional[str], Optional[int]]:
    """Parse `<hex>  <filename>  # size=<bytes>` from a .sha256 file."""
    text = sha_path.read_text(encoding="utf-8", errors="replace").strip()
    m = re.search(r"\b([0-9a-fA-F]{64})\b", text)
    digest = m.group(1).lower() if m else None
    ms = re.search(r"size\s*=\s*(\d+)", text)
    size = int(ms.group(1)) if ms else None
    return digest, size


def file_sha256_and_size(file_path: Path) -> Tuple[str, int]:
    hasher = hashlib.sha256()
    total = 0
    with file_path.open("rb") as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            hasher.update(chunk)
            total += len(chunk)
    return hasher.hexdigest().lower(), total


def run_preflight(
    repo_root: Path,
    backup_dir: Optional[Path] = None,
    expected_version: str = "2.3.1+43",
) -> Tuple[List[Tuple[str, str, str]], int]:
    results: List[Tuple[str, str, str]] = []

    def rec(name: str, status: str, detail: str) -> None:
        results.append((name, status, detail))

    root = repo_root.resolve()

    # 1. Branch name
    branch = ""
    try:
        branch = subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=str(root), text=True, stderr=subprocess.PIPE
        ).strip()
        rec("GIT_BRANCH", "PASS" if branch and branch != "HEAD" else "WARN", f"branch={branch}")
    except Exception as exc:
        rec("GIT_BRANCH", "FAIL", f"Unable to determine Git branch: {type(exc).__name__}")

    # 2. Tracked files clean
    try:
        porcelain = subprocess.check_output(
            ["git", "status", "--porcelain", "--untracked-files=no"], cwd=str(root), text=True, stderr=subprocess.PIPE
        ).splitlines()
        if porcelain:
            rec("TRACKED_FILES_CLEAN", "FAIL", f"{len(porcelain)} modified/staged tracked path(s) present.")
        else:
            rec("TRACKED_FILES_CLEAN", "PASS", "0 modified/staged tracked files.")
    except Exception as exc:
        rec("TRACKED_FILES_CLEAN", "FAIL", f"Git status failed: {type(exc).__name__}")

    # 3. mobile/pubspec.yaml version == expected_version
    pubspec = root / "mobile" / "pubspec.yaml"
    if not pubspec.exists():
        rec("PUBSPEC_VERSION", "FAIL", "Missing mobile/pubspec.yaml.")
    else:
        ver = ""
        for line in pubspec.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"^\s*version\s*:\s*([^\s#]+)", line)
            if m:
                ver = m.group(1).strip().strip("\"'")
                break
        if ver == expected_version:
            rec("PUBSPEC_VERSION", "PASS", f"version={ver}")
        else:
            rec("PUBSPEC_VERSION", "FAIL", f"version={ver!r} (expected {expected_version!r}).")

    # 4. Release signing config present (names only, never values)
    key_props = root / "mobile" / "android" / "key.properties"
    has_key_props = False
    if key_props.is_file():
        props_text = key_props.read_text(encoding="utf-8", errors="replace")
        present_keys = [
            k for k in ("storeFile", "storePassword", "keyAlias", "keyPassword")
            if re.search(rf"^\s*{k}\s*=", props_text, re.M)
        ]
        has_key_props = len(present_keys) == 4

    present_env_names = [n for n in KEYSTORE_ENV_NAMES if os.getenv(n, "").strip()]
    has_env_signing = len(present_env_names) == len(KEYSTORE_ENV_NAMES)

    if has_key_props:
        rec("RELEASE_SIGNING_CONFIG", "PASS", "Configured via mobile/android/key.properties (values hidden).")
    elif has_env_signing:
        rec("RELEASE_SIGNING_CONFIG", "PASS", f"Configured via env vars {', '.join(KEYSTORE_ENV_NAMES)} (values hidden).")
    else:
        missing_envs = [n for n in KEYSTORE_ENV_NAMES if n not in present_env_names]
        rec(
            "RELEASE_SIGNING_CONFIG",
            "FAIL",
            f"Missing mobile/android/key.properties and incomplete env vars (missing: {', '.join(missing_envs)}).",
        )

    # 5. GOON_REQUIRE_RELEASE_SIGNING behaviour check
    gradle_file = root / "mobile" / "android" / "app" / "build.gradle.kts"
    gradle_enforces = False
    if gradle_file.is_file():
        gt = gradle_file.read_text(encoding="utf-8", errors="replace")
        gradle_enforces = "GOON_REQUIRE_RELEASE_SIGNING" in gt and "GradleException" in gt
    req_sig_flag = os.getenv("GOON_REQUIRE_RELEASE_SIGNING", "").strip().lower() == "true"
    if not gradle_enforces:
        rec("GOON_REQUIRE_RELEASE_SIGNING", "FAIL", "build.gradle.kts is missing strict release signing guard.")
    elif req_sig_flag and not (has_key_props or has_env_signing):
        rec(
            "GOON_REQUIRE_RELEASE_SIGNING",
            "FAIL",
            "GOON_REQUIRE_RELEASE_SIGNING=true and signing config is absent (Gradle release build will abort).",
        )
    else:
        rec(
            "GOON_REQUIRE_RELEASE_SIGNING",
            "PASS",
            f"Guard enforced in build.gradle.kts (GOON_REQUIRE_RELEASE_SIGNING={'true' if req_sig_flag else 'unset/false'}).",
        )

    # 6. No tracked secret/keystore files
    try:
        tracked = subprocess.check_output(["git", "ls-files"], cwd=str(root), text=True, stderr=subprocess.PIPE).splitlines()
        bad: List[str] = []
        for t in tracked:
            tl = t.lower()
            if (
                tl in SENSITIVE_TRACKED_EXACT
                or tl.startswith("secrets/")
                or "master_credentials" in tl
                or tl.endswith((".jks", ".keystore", ".p12", ".pfx"))
                or (tl.startswith(".env.") and tl not in (".env.example", ".env.production.template"))
            ):
                bad.append(t)
        if bad:
            rec("NO_TRACKED_SECRETS", "FAIL", f"Sensitive paths tracked: {bad[:5]}")
        else:
            rec("NO_TRACKED_SECRETS", "PASS", f"0 secret/keystore files across {len(tracked)} tracked paths.")
    except Exception as exc:
        rec("NO_TRACKED_SECRETS", "FAIL", f"git ls-files failed: {type(exc).__name__}")

    # 7. Backup exists and SHA-256 matches .sha256
    bdir = (backup_dir.resolve() if backup_dir else Path(os.getenv("GOON_BACKUP_DIR", str(root / "backups"))).resolve())
    db_backups = sorted(
        (p for p in bdir.glob("*.db") if p.is_file()),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    ) if bdir.is_dir() else []

    if not db_backups:
        rec("BACKUP_SHA256", "FAIL", f"No *.db backup found in {bdir}.")
    else:
        latest = db_backups[0]
        sha_file = Path(f"{latest}.sha256")
        if not sha_file.is_file():
            rec("BACKUP_SHA256", "FAIL", f"Missing companion .sha256 file for {latest.name}.")
        else:
            expected_hex, expected_sz = parse_sha256_file(sha_file)
            actual_hex, actual_sz = file_sha256_and_size(latest)
            if not expected_hex:
                rec("BACKUP_SHA256", "FAIL", f"No 64-hex SHA-256 digest found in {sha_file.name}.")
            elif expected_hex != actual_hex:
                rec("BACKUP_SHA256", "FAIL", f"SHA-256 mismatch for {latest.name}.")
            elif expected_sz is not None and expected_sz != actual_sz:
                rec("BACKUP_SHA256", "FAIL", f"Size mismatch for {latest.name} ({actual_sz} != {expected_sz}).")
            else:
                rec("BACKUP_SHA256", "PASS", f"{latest.name} verified ({actual_sz} B, sha256={actual_hex[:12]}...).")

    fails = sum(1 for _, st, _ in results if st == "FAIL")
    return results, (1 if fails else 0)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="GO-ON Local Launch Preflight Verification")
    parser.add_argument("--repo-root", default=str(Path(__file__).resolve().parent.parent))
    parser.add_argument("--backup-dir", default="")
    parser.add_argument("--expected-version", default="2.3.1+43")
    args = parser.parse_args(argv)

    bdir = Path(args.backup_dir) if args.backup_dir else None
    results, rc = run_preflight(Path(args.repo_root), backup_dir=bdir, expected_version=args.expected_version)
    for name, st, detail in results:
        print(f"[{st}] {name}: {detail}")
    fails = sum(1 for _, st, _ in results if st == "FAIL")
    print(f"\nPREFLIGHT SUMMARY: {len(results) - fails}/{len(results)} passed, {fails} FAIL(s).")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
