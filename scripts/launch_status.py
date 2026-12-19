"""GO-ON One-Shot Launch Readiness & Environment Status Checker (Read-Only, NEVER Prints Secret Values).

Validates local/owner configuration environment variables, key/artifact files, backup SHA-256
parity, and live target endpoints (if `GOON_CHECK_BASE_URL` or `BASE_URL` is set) without ever
making destructive writes or leaking secrets, passwords, tokens, or PII.

Usage:
    python scripts/launch_status.py [--strict-face-engine] [--expected-version-code 43] [--backup-dir backups]
"""
import argparse
import hashlib
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.preflight_local import KEYSTORE_ENV_NAMES, file_sha256_and_size, parse_sha256_file

PASS = "PASS"
FAIL = "FAIL"
NOT_YET = "NOT-YET"

DEFAULT_WEAK_SECRETS = {
    "dev-secret-key-change-in-production-class-attendance-2026",
    "dev-secret-key",
    "change-me",
    "secret",
    "changeme",
    "replace-with-cryptographically-random-64-hex-characters",
}

ROLE_SPECS = [
    ("ADMIN", "GOON_CHECK_ADMIN_USER", "GOON_CHECK_ADMIN_PASS", "/api/v1/admin/dashboard-stats"),
    ("PRINCIPAL", "GOON_CHECK_PRINCIPAL_USER", "GOON_CHECK_PRINCIPAL_PASS", "/api/v1/principal/dashboard"),
    ("HOD", "GOON_CHECK_HOD_USER", "GOON_CHECK_HOD_PASS", "/api/v1/hod/dashboard"),
    ("FACULTY", "GOON_CHECK_FACULTY_USER", "GOON_CHECK_FACULTY_PASS", "/api/v1/faculty/timetable"),
    ("STUDENT", "GOON_CHECK_STUDENT_USER", "GOON_CHECK_STUDENT_PASS", "/api/v1/student/attendance"),
]

REQUIRED_SEC_HEADERS = (
    "x-content-type-options",
    "x-frame-options",
    "referrer-policy",
    "permissions-policy",
    "content-security-policy",
)


def _rec(rows: List[Tuple[str, str, str]], check: str, status: str, detail: str) -> None:
    rows.append((check, status, detail))


def check_local_env_and_files(
    rows: List[Tuple[str, str, str]],
    *,
    env_map: Optional[Dict[str, str]] = None,
    repo_root: Path = ROOT,
    backup_dir: Optional[Path] = None,
    require_owner_ready: bool = False,
    check_db: bool = False,
) -> None:
    """Inspect environment variables and untracked local artifacts without printing secret values."""
    env = env_map if env_map is not None else os.environ

    # 1. ENVIRONMENT
    mode = (env.get("ENVIRONMENT") or "").strip().lower()
    if mode in ("production", "prod"):
        _rec(rows, "ENV_ENVIRONMENT", PASS, f"ENVIRONMENT={mode!r}")
    elif not mode:
        _rec(rows, "ENV_ENVIRONMENT", FAIL if require_owner_ready else NOT_YET, "ENVIRONMENT not set (expected 'production').")
    else:
        _rec(rows, "ENV_ENVIRONMENT", FAIL if require_owner_ready else NOT_YET, f"ENVIRONMENT={mode!r} (expected 'production').")

    # 2. SECRET_KEY
    sk = (env.get("SECRET_KEY") or "").strip()
    if not sk:
        _rec(rows, "ENV_SECRET_KEY", FAIL if require_owner_ready else NOT_YET, "SECRET_KEY missing (value hidden).")
    elif sk.lower() in DEFAULT_WEAK_SECRETS or sk == "replace-with-cryptographically-random-64-hex-characters":
        _rec(rows, "ENV_SECRET_KEY", FAIL, "SECRET_KEY matches known default/placeholder (value hidden).")
    elif len(sk) < 32 or len(set(sk)) < 10:
        _rec(rows, "ENV_SECRET_KEY", FAIL, f"SECRET_KEY too weak/short (len={len(sk)}, unique={len(set(sk))}; value hidden).")
    else:
        _rec(rows, "ENV_SECRET_KEY", PASS, f"Present, len={len(sk)}, unique_chars={len(set(sk))} (value hidden).")

    # 3. DATABASE_URL
    db_url = (env.get("DATABASE_URL") or "").strip()
    if not db_url:
        _rec(rows, "ENV_DATABASE_URL", FAIL if require_owner_ready else NOT_YET, "DATABASE_URL not set.")
    elif "sqlite" in db_url.lower() or "/tmp/" in db_url:
        _rec(rows, "ENV_DATABASE_URL", FAIL, "SQLite or /tmp path is disallowed for production (value hidden).")
    elif "replace-db-" in db_url:
        _rec(rows, "ENV_DATABASE_URL", FAIL, "DATABASE_URL still uses template placeholder (value hidden).")
    else:
        parsed = urlparse(db_url)
        host = (parsed.hostname or "").lower()
        is_local = host in ("localhost", "127.0.0.1", "::1")
        has_sslmode = "sslmode=" in (parsed.query or "").lower()
        if not is_local and not has_sslmode:
            _rec(rows, "ENV_DATABASE_URL", FAIL, f"Non-local DB host requires explicit sslmode= parameter in DATABASE_URL (scheme={parsed.scheme}).")
        else:
            _rec(rows, "ENV_DATABASE_URL", PASS, f"Persistent scheme={parsed.scheme}, local={is_local}, sslmode={'yes' if has_sslmode else 'n/a'} (credentials hidden).")
            if env.get("GOON_LAUNCH_CHECK_DB") == "1" or check_db:
                try:
                    from sqlalchemy import create_engine, text
                    eng = create_engine(db_url, pool_pre_ping=True)
                    with eng.connect() as conn:
                        conn.execute(text("SELECT 1"))
                    eng.dispose()
                    _rec(rows, "DB_CONNECTIVITY", PASS, f"Direct {parsed.scheme} SELECT 1 succeeded.")
                except Exception as exc:
                    _rec(rows, "DB_CONNECTIVITY", FAIL, f"Direct DB check failed: {type(exc).__name__}")

    # 4. CSRF_TRUSTED_ORIGINS & CORS_ORIGINS
    for var_name in ("CSRF_TRUSTED_ORIGINS", "CORS_ORIGINS"):
        val = (env.get(var_name) or "").strip()
        if not val:
            _rec(rows, f"ENV_{var_name}", FAIL if require_owner_ready else NOT_YET, f"{var_name} not set.")
        else:
            origins = [o.strip() for o in val.split(",") if o.strip()]
            bad = [o for o in origins if not o.startswith("https://") or "example.com" in o]
            if bad or not origins:
                _rec(rows, f"ENV_{var_name}", FAIL, f"{var_name} must list valid https:// production origins (no placeholders).")
            else:
                _rec(rows, f"ENV_{var_name}", PASS, f"{len(origins)} HTTPS origin(s) configured.")

    # 5. FACE_MODEL_BASE_URL (or local ONNX models present)
    fmb = (env.get("FACE_MODEL_BASE_URL") or "").strip()
    det_candidates = (
        repo_root / "models" / "face_recognition" / "det_10g.onnx",
        repo_root / "models" / "face_recognition" / "buffalo_l" / "det_10g.onnx",
    )
    local_weights = any(p.exists() and p.stat().st_size > 10000 for p in det_candidates)
    if fmb:
        ok_url = fmb.startswith("https://") and "example.com" not in fmb
        _rec(rows, "ENV_FACE_MODEL_BASE_URL", PASS if ok_url else FAIL, "HTTPS model URL configured." if ok_url else "FACE_MODEL_BASE_URL must be real https:// URL.")
    elif local_weights:
        _rec(rows, "ENV_FACE_MODEL_BASE_URL", PASS, "Local ONNX model weights present in repo (>10 KB); URL override optional.")
    else:
        _rec(rows, "ENV_FACE_MODEL_BASE_URL", FAIL if require_owner_ready else NOT_YET, "FACE_MODEL_BASE_URL not set and local ONNX models appear missing/LFS pointer.")

    # 6. Firebase & VAPID presence (names only)
    fb_ok = any(bool((env.get(k) or "").strip()) for k in ("FIREBASE_CREDENTIALS_JSON", "FIREBASE_CREDENTIALS_PATH", "GOOGLE_APPLICATION_CREDENTIALS"))
    _rec(rows, "CONFIG_FIREBASE", PASS if fb_ok else (FAIL if require_owner_ready else NOT_YET), "Firebase credential env var set (value hidden)." if fb_ok else "No FIREBASE_CREDENTIALS_* / GOOGLE_APPLICATION_CREDENTIALS set.")

    vapid_ok = any(bool((env.get(k) or "").strip()) for k in ("VAPID_PRIVATE_KEY", "VAPID_PRIVATE_KEY_PATH"))
    _rec(rows, "CONFIG_VAPID", PASS if vapid_ok else (FAIL if require_owner_ready else NOT_YET), "VAPID private key env var set (value hidden)." if vapid_ok else "No VAPID_PRIVATE_KEY* set.")

    # 7. Keystore / key.properties presence (never read key values)
    kp_path = repo_root / "mobile" / "android" / "key.properties"
    ks_envs = [k for k in KEYSTORE_ENV_NAMES if bool((env.get(k) or "").strip())]
    if kp_path.exists():
        _rec(rows, "ANDROID_SIGNING", PASS, "mobile/android/key.properties exists (contents hidden).")
    elif len(ks_envs) == len(KEYSTORE_ENV_NAMES):
        _rec(rows, "ANDROID_SIGNING", PASS, f"All {len(KEYSTORE_ENV_NAMES)} GOON_KEYSTORE_* env vars set (values hidden).")
    else:
        _rec(rows, "ANDROID_SIGNING", FAIL if require_owner_ready else NOT_YET, f"key.properties absent and {len(ks_envs)}/{len(KEYSTORE_ENV_NAMES)} GOON_KEYSTORE_* vars set.")

    # 8. Backup verification
    bdir = backup_dir if backup_dir is not None else (repo_root / "backups")
    if not bdir.exists():
        _rec(rows, "SQLITE_BACKUP", FAIL if require_owner_ready else NOT_YET, f"Backup directory not found: {bdir.name}/")
    else:
        sha_files = sorted(bdir.glob("*.sha256"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not sha_files:
            _rec(rows, "SQLITE_BACKUP", FAIL if require_owner_ready else NOT_YET, "No .sha256 backup checksum files found.")
        else:
            sha_p = sha_files[0]
            db_p = Path(str(sha_p)[:-7])  # strip '.sha256'
            if not db_p.exists():
                _rec(rows, "SQLITE_BACKUP", FAIL, f"Backup file missing for {sha_p.name}")
            else:
                expected_hex, expected_sz = parse_sha256_file(sha_p)
                actual_hex, actual_sz = file_sha256_and_size(db_p)
                if not expected_hex or expected_hex != actual_hex or (expected_sz is not None and expected_sz != actual_sz):
                    _rec(rows, "SQLITE_BACKUP", FAIL, f"Checksum/size mismatch on {db_p.name}")
                else:
                    _rec(rows, "SQLITE_BACKUP", PASS, f"Verified {db_p.name} ({actual_sz} bytes, SHA-256 matches).")


def check_live_target(
    rows: List[Tuple[str, str, str]],
    base_url: str,
    *,
    env_map: Optional[Dict[str, str]] = None,
    strict_face_engine: bool = False,
    expected_version_code: int = 43,
    timeout: int = 12,
    session: Optional[requests.Session] = None,
) -> None:
    """Run read-only HTTP checks against BASE_URL without storing or printing secrets."""
    env = env_map if env_map is not None else os.environ
    base = base_url.strip().rstrip("/")
    parsed = urlparse(base)
    is_local = (parsed.hostname or "").lower() in ("localhost", "127.0.0.1", "::1")

    if parsed.scheme != "https" and not is_local:
        _rec(rows, "TARGET_HTTPS", FAIL, f"Non-local target uses {parsed.scheme}:// instead of https://.")
    else:
        _rec(rows, "TARGET_HTTPS", PASS, f"Target scheme={parsed.scheme} (local={is_local}).")

    sess = session or requests.Session()

    # /health + security headers
    try:
        r_health = sess.get(f"{base}/health", timeout=timeout)
        ok_h = r_health.status_code == 200 and r_health.json().get("status") == "ok"
        _rec(rows, "LIVE_HEALTH", PASS if ok_h else FAIL, f"HTTP {r_health.status_code}")
        hdrs = {k.lower(): v for k, v in r_health.headers.items()}
        missing_hdrs = [h for h in REQUIRED_SEC_HEADERS if h not in hdrs]
        if parsed.scheme == "https" and "strict-transport-security" not in hdrs:
            missing_hdrs.append("strict-transport-security")
        _rec(
            rows,
            "LIVE_SEC_HEADERS",
            PASS if not missing_hdrs else FAIL,
            "All required security headers present." if not missing_hdrs else f"Missing: {', '.join(missing_hdrs)}",
        )
    except Exception as exc:
        _rec(rows, "LIVE_HEALTH", FAIL, f"Request failed: {type(exc).__name__}")
        _rec(rows, "LIVE_SEC_HEADERS", FAIL, "Skipped (/health unreachable).")

    # /health/ready + face engine
    try:
        r_ready = sess.get(f"{base}/health/ready", timeout=timeout)
        body = r_ready.json() if "application/json" in r_ready.headers.get("content-type", "") else {}
        ok_r = r_ready.status_code == 200 and body.get("status") == "ready"
        _rec(rows, "LIVE_READY", PASS if ok_r else FAIL, f"HTTP {r_ready.status_code}, db={body.get('database', 'unknown')}")
        fe = body.get("face_engine") or {}
        headless = fe.get("is_headless_fallback", True)
        if not headless:
            _rec(rows, "LIVE_FACE_ENGINE", PASS, f"Active={fe.get('active_class')} source={fe.get('model_source')}")
        else:
            _rec(
                rows,
                "LIVE_FACE_ENGINE",
                FAIL if strict_face_engine else NOT_YET,
                f"Headless fallback active (source={fe.get('model_source', 'unknown')}).",
            )
    except Exception as exc:
        _rec(rows, "LIVE_READY", FAIL, f"Request failed: {type(exc).__name__}")
        _rec(rows, "LIVE_FACE_ENGINE", FAIL, "Skipped (/health/ready unreachable).")

    # /api/v1/app-updates/latest
    try:
        r_upd = sess.get(f"{base}/api/v1/app-updates/latest?current_version_code=1&platform=android", timeout=timeout)
        if r_upd.status_code == 200:
            upd = r_upd.json()
            latest_code = upd.get("latest_version_code") or upd.get("version_code")
            if latest_code is None:
                _rec(rows, "LIVE_APP_UPDATE_APK", NOT_YET, "No active published Android APK release yet.")
            elif int(latest_code) >= expected_version_code:
                _rec(rows, "LIVE_APP_UPDATE_APK", PASS, f"Active Android versionCode={latest_code} (>= {expected_version_code}).")
            else:
                _rec(rows, "LIVE_APP_UPDATE_APK", NOT_YET, f"Active versionCode={latest_code} (< expected {expected_version_code}).")
        else:
            _rec(rows, "LIVE_APP_UPDATE_APK", FAIL, f"HTTP {r_upd.status_code}")
    except Exception as exc:
        _rec(rows, "LIVE_APP_UPDATE_APK", FAIL, f"Request failed: {type(exc).__name__}")

    # Role logins + dashboards + CSRF on authenticated cookie session + PDF/Excel export check
    cookie_checked = False
    csrf_checked = False
    export_checked = False
    for role_name, user_var, pass_var, dash_path in ROLE_SPECS:
        u = (env.get(user_var) or "").strip()
        p = (env.get(pass_var) or "").strip()
        if not u or not p:
            _rec(rows, f"LIVE_ROLE_{role_name}", NOT_YET, f"Set {user_var} & {pass_var} to test.")
            continue
        role_sess = requests.Session()
        try:
            r_log = role_sess.post(f"{base}/api/v1/auth/login", json={"username": u, "password": p}, timeout=timeout)
            if r_log.status_code != 200:
                _rec(rows, f"LIVE_ROLE_{role_name}", FAIL, f"Login HTTP {r_log.status_code}")
                continue
            tok = r_log.json().get("access_token")
            hdrs = {"Authorization": f"Bearer {tok}"} if tok else {}

            if not cookie_checked and role_name == "ADMIN":
                sc_raw = r_log.headers.get("set-cookie", "")
                sc_low = sc_raw.lower()
                ok_ck = ("httponly" in sc_low) and ("samesite=lax" in sc_low) and (parsed.scheme != "https" or "secure" in sc_low)
                _rec(rows, "LIVE_COOKIE_FLAGS", PASS if ok_ck else FAIL, f"HttpOnly={'httponly' in sc_low}, SameSite=lax={'samesite=lax' in sc_low}, Secure={'secure' in sc_low}")
                cookie_checked = True

                # Foreign Origin POST with cookie session must be blocked by CSRF middleware (403)
                r_csrf = role_sess.post(
                    f"{base}/api/v1/admin/classes",
                    json={"name": "SHOULD_BE_BLOCKED_CSRF", "grade_level": "Year 1", "academic_year": "2026-2027"},
                    headers={"Origin": "https://evil.invalid"},
                    timeout=timeout,
                )
                _rec(rows, "LIVE_CSRF_REJECT", PASS if r_csrf.status_code == 403 else FAIL, f"Cookie POST w/ foreign Origin -> HTTP {r_csrf.status_code}")
                csrf_checked = True

            r_dash = role_sess.get(f"{base}{dash_path}", headers=hdrs, timeout=timeout)
            _rec(rows, f"LIVE_ROLE_{role_name}", PASS if r_dash.status_code == 200 else FAIL, f"Login=200, Endpoint {dash_path} HTTP {r_dash.status_code}")

            if not export_checked and role_name in ("ADMIN", "PRINCIPAL", "HOD"):
                if role_name == "ADMIN":
                    pdf_u = f"{base}/api/v1/admin/export/students?format=pdf"
                    xlsx_u = f"{base}/api/v1/admin/export/students?format=excel"
                elif role_name == "HOD":
                    pdf_u = f"{base}/api/v1/hod/reports/export/pdf"
                    xlsx_u = f"{base}/api/v1/hod/reports/export/excel"
                else:
                    pdf_u = f"{base}/api/v1/principal/reports/export/pdf"
                    xlsx_u = f"{base}/api/v1/principal/reports/export/excel"
                rp = role_sess.get(pdf_u, headers=hdrs, timeout=timeout)
                rx = role_sess.get(xlsx_u, headers=hdrs, timeout=timeout)
                ok_ex = rp.status_code == 200 and rp.content.startswith(b"%PDF") and rx.status_code == 200 and rx.content.startswith(b"PK")
                _rec(rows, "LIVE_EXPORTS", PASS if ok_ex else FAIL, f"PDF={rp.status_code} ({len(rp.content)}B), Excel={rx.status_code} ({len(rx.content)}B)")
                export_checked = True
        except Exception as exc:
            _rec(rows, f"LIVE_ROLE_{role_name}", FAIL, f"Exception: {type(exc).__name__}")

    if not csrf_checked:
        try:
            r_csrf = sess.post(
                f"{base}/api/v1/admin/classes",
                json={"name": "SHOULD_BE_BLOCKED_CSRF", "grade_level": "Year 1", "academic_year": "2026-2027"},
                cookies={"attendance_session": "csrf-probe"},
                headers={"Origin": "https://evil.invalid"},
                timeout=timeout,
            )
            _rec(rows, "LIVE_CSRF_REJECT", PASS if r_csrf.status_code == 403 else FAIL, f"Cookie POST w/ foreign Origin -> HTTP {r_csrf.status_code}")
        except Exception as exc:
            _rec(rows, "LIVE_CSRF_REJECT", FAIL, f"Request failed: {type(exc).__name__}")
    if not cookie_checked:
        _rec(rows, "LIVE_COOKIE_FLAGS", NOT_YET, "Provide GOON_CHECK_ADMIN_USER/PASS to verify Set-Cookie flags.")
    if not export_checked:
        _rec(rows, "LIVE_EXPORTS", NOT_YET, "Provide ADMIN/PRINCIPAL/HOD test credentials to verify PDF/Excel exports.")


def run_status_checks(
    *,
    env_map: Optional[Dict[str, str]] = None,
    repo_root: Path = ROOT,
    backup_dir: Optional[Path] = None,
    base_url: Optional[str] = None,
    strict_face_engine: bool = False,
    expected_version_code: int = 43,
    require_owner_ready: bool = False,
    check_db: bool = False,
) -> Tuple[List[Tuple[str, str, str]], int]:
    env = env_map if env_map is not None else os.environ
    rows: List[Tuple[str, str, str]] = []
    check_local_env_and_files(
        rows,
        env_map=env,
        repo_root=repo_root,
        backup_dir=backup_dir,
        require_owner_ready=require_owner_ready,
        check_db=check_db,
    )
    target = (base_url if base_url is not None else (env.get("GOON_CHECK_BASE_URL") or env.get("BASE_URL") or "")).strip()
    if target:
        check_live_target(
            rows,
            target,
            env_map=env,
            strict_face_engine=strict_face_engine,
            expected_version_code=expected_version_code,
        )
    else:
        _rec(rows, "LIVE_TARGET", NOT_YET, "Set GOON_CHECK_BASE_URL or --base-url to verify live server checks.")

    fails = sum(1 for _, st, _ in rows if st == FAIL)
    not_yets = sum(1 for _, st, _ in rows if st == NOT_YET)
    exit_code = 1 if fails > 0 or (require_owner_ready and not_yets > 0) else 0
    return rows, exit_code


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="GO-ON Launch Status Gate (Read-Only, Never Prints Secrets)")
    parser.add_argument("--base-url", default="", help="Target API base URL (overrides GOON_CHECK_BASE_URL / BASE_URL)")
    parser.add_argument("--backup-dir", default="", help="Backup directory containing *.sha256 (default: <repo>/backups)")
    parser.add_argument("--expected-version-code", type=int, default=43, help="Expected Android APK versionCode (default: 43)")
    parser.add_argument("--strict-face-engine", action="store_true", help="Fail if live /health/ready reports headless fallback")
    parser.add_argument("--require-ready", action="store_true", help="Treat NOT-YET items as launch-blocking (non-zero exit)")
    parser.add_argument("--check-db", action="store_true", help="Also run SELECT 1 against DATABASE_URL directly")
    args = parser.parse_args(argv)

    bdir = Path(args.backup_dir) if args.backup_dir else None
    rows, code = run_status_checks(
        repo_root=ROOT,
        backup_dir=bdir,
        base_url=args.base_url or None,
        strict_face_engine=args.strict_face_engine,
        expected_version_code=args.expected_version_code,
        require_owner_ready=args.require_ready,
        check_db=args.check_db,
    )

    print(f"{'CHECK':<26} | {'STATUS':<8} | DETAIL")
    print("-" * 92)
    for name, st, detail in rows:
        print(f"{name:<26} | {st:<8} | {detail}")

    passes = sum(1 for _, s, _ in rows if s == PASS)
    fails = sum(1 for _, s, _ in rows if s == FAIL)
    not_yets = sum(1 for _, s, _ in rows if s == NOT_YET)
    print(f"\nLAUNCH STATUS SUMMARY: {passes} PASS, {not_yets} NOT-YET, {fails} FAIL")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
