"""GO-ON Post-Deploy Monitoring & Health Check Script (Read-Only).

Reads target URL and optional test account credentials strictly from environment variables.
NEVER hardcodes or prints secrets, tokens, cookies, passwords, or raw log lines.

Required env vars:
  GOON_CHECK_BASE_URL       e.g. https://goonapi.catalystappsail.in

Optional role credentials (each role checked if both USER and PASS are set):
  GOON_CHECK_ADMIN_USER     / GOON_CHECK_ADMIN_PASS
  GOON_CHECK_PRINCIPAL_USER / GOON_CHECK_PRINCIPAL_PASS
  GOON_CHECK_HOD_USER       / GOON_CHECK_HOD_PASS
  GOON_CHECK_FACULTY_USER   / GOON_CHECK_FACULTY_PASS
  GOON_CHECK_STUDENT_USER   / GOON_CHECK_STUDENT_PASS

Optional tuning / log sampling:
  GOON_CHECK_MAX_MS         Response-time threshold in ms (default: 2000)
  GOON_CHECK_LOG_FILE       Optional server log file path (aggregate counts only — zero log lines printed)

Usage:
  python scripts/post_deploy_check.py
  python scripts/post_deploy_check.py --max-ms 1500 --log-file /path/to/app.log
"""
import argparse
import os
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import requests

HTTP_4XX_RX = re.compile(r'\bHTTP/\d\.\d["\s]+(4\d{2})\b|status[=:\s]+(4\d{2})\b', re.I)
HTTP_5XX_RX = re.compile(r'\bHTTP/\d\.\d["\s]+(5\d{2})\b|status[=:\s]+(5\d{2})\b', re.I)
TRACEBACK_RX = re.compile(r'Traceback \(most recent call last\)', re.I)
AUTH_FAIL_RX = re.compile(r'(/api/v1/auth/login[^\n]*\b401\b|invalid credentials|login failed)', re.I)
ATT_ERR_RX = re.compile(r'(attendance[^\n]*(?:error|exception|\b5\d{2}\b))', re.I)
PUSH_ERR_RX = re.compile(r'(fcm|webpush|push_notification)[^\n]*(?:error|failed|exception)', re.I)


def timed_request(method: str, url: str, timeout: int, **kwargs) -> Tuple[Optional[requests.Response], float, Optional[str]]:
    t0 = time.perf_counter()
    try:
        resp = requests.request(method, url, timeout=timeout, **kwargs)
        ms = (time.perf_counter() - t0) * 1000.0
        return resp, ms, None
    except Exception as exc:
        ms = (time.perf_counter() - t0) * 1000.0
        return None, ms, type(exc).__name__


def sample_log_counts(log_path: Path, max_lines: int = 5000) -> Dict[str, int]:
    """Counts error categories in the tail of a log file without printing or storing raw lines."""
    counts = {
        "lines_sampled": 0,
        "http_4xx": 0,
        "http_5xx": 0,
        "tracebacks": 0,
        "login_failures": 0,
        "attendance_errors": 0,
        "push_failures": 0,
    }
    if not log_path.exists() or not log_path.is_file():
        return counts
    try:
        lines = log_path.read_text(encoding="utf-8", errors="ignore").splitlines()[-max_lines:]
    except Exception:
        return counts
    counts["lines_sampled"] = len(lines)
    for line in lines:
        if HTTP_4XX_RX.search(line):
            counts["http_4xx"] += 1
        if HTTP_5XX_RX.search(line):
            counts["http_5xx"] += 1
        if TRACEBACK_RX.search(line):
            counts["tracebacks"] += 1
        if AUTH_FAIL_RX.search(line):
            counts["login_failures"] += 1
        if ATT_ERR_RX.search(line):
            counts["attendance_errors"] += 1
        if PUSH_ERR_RX.search(line):
            counts["push_failures"] += 1
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description="GO-ON Post-Deploy Check (read-only, no secrets printed)")
    parser.add_argument("--timeout", type=int, default=15, help="Per-request HTTP timeout in seconds")
    parser.add_argument("--max-ms", type=int, default=int(os.getenv("GOON_CHECK_MAX_MS", "2000")), help="Latency threshold in ms")
    parser.add_argument("--log-file", default=os.getenv("GOON_CHECK_LOG_FILE", ""), help="Optional log file for aggregate error-rate counts")
    parser.add_argument("--strict-face-engine", action="store_true", help="Fail if server reports headless face-recognition fallback")
    args = parser.parse_args()

    base = os.getenv("GOON_CHECK_BASE_URL", "").strip().rstrip("/")
    if not base:
        print("[ERROR] Missing GOON_CHECK_BASE_URL environment variable.")
        return 2

    results: List[Tuple[str, str, str, str]] = []

    def record(name: str, status_label: object, ms: float, detail: str) -> None:
        if isinstance(status_label, bool):
            st = "PASS" if status_label else "FAIL"
        else:
            st = str(status_label)
        results.append((name, st, f"{ms:.0f} ms" if ms >= 0 else "-", detail))

    # 1. Health & readiness check (including face engine visibility)
    resp, ms, err = timed_request("GET", f"{base}/health", args.timeout)
    if resp is None:
        record("GET /health", False, ms, f"ERR {err}")
    else:
        record("GET /health", resp.status_code == 200 and ms <= args.max_ms, ms, f"HTTP {resp.status_code}")

    rdy, ms_r, err_r = timed_request("GET", f"{base}/health/ready", args.timeout)
    if rdy is None:
        record("GET /health/ready", False, ms_r, f"ERR {err_r}")
    else:
        record("GET /health/ready", rdy.status_code == 200 and ms_r <= args.max_ms, ms_r, f"HTTP {rdy.status_code}")
        try:
            fe = (rdy.json() or {}).get("face_engine")
        except Exception:
            fe = None
        if not isinstance(fe, dict):
            record("Face recognition engine", "FAIL" if args.strict_face_engine else "WARN", -1, "face_engine metadata absent on /health/ready")
        elif fe.get("is_headless_fallback"):
            record(
                "Face recognition engine",
                "FAIL" if args.strict_face_engine else "WARN",
                -1,
                f"Headless fallback ({fe.get('active_class')}, source={fe.get('model_source')})",
            )
        else:
            record(
                "Face recognition engine",
                "PASS",
                -1,
                f"Active={fe.get('active_class')} source={fe.get('model_source')}",
            )

    # 2. Per-role login & key endpoint response-time checks
    roles = [
        ("ADMIN", "GOON_CHECK_ADMIN_USER", "GOON_CHECK_ADMIN_PASS", [
            ("GET /admin/dashboard-stats", "/api/v1/admin/dashboard-stats"),
        ]),
        ("PRINCIPAL", "GOON_CHECK_PRINCIPAL_USER", "GOON_CHECK_PRINCIPAL_PASS", [
            ("GET /principal/dashboard", "/api/v1/principal/dashboard"),
            ("GET /principal/departments", "/api/v1/principal/departments"),
        ]),
        ("HOD", "GOON_CHECK_HOD_USER", "GOON_CHECK_HOD_PASS", [
            ("GET /hod/dashboard", "/api/v1/hod/dashboard"),
        ]),
        ("FACULTY", "GOON_CHECK_FACULTY_USER", "GOON_CHECK_FACULTY_PASS", [
            ("GET /faculty/timetable", "/api/v1/faculty/timetable"),
        ]),
        ("STUDENT", "GOON_CHECK_STUDENT_USER", "GOON_CHECK_STUDENT_PASS", [
            ("GET /student/attendance", "/api/v1/student/attendance"),
        ]),
    ]

    roles_checked = 0
    for rname, u_env, p_env, endpoints in roles:
        user = os.getenv(u_env, "")
        passwd = os.getenv(p_env, "")
        if not (user and passwd):
            continue
        roles_checked += 1
        rl, ms, err = timed_request(
            "POST",
            f"{base}/api/v1/auth/login",
            args.timeout,
            json={"username": user, "password": passwd},
        )
        if rl is None:
            record(f"{rname} login", False, ms, f"ERR {err}")
            continue
        ok_login = rl.status_code == 200 and ms <= args.max_ms
        record(f"{rname} login", ok_login, ms, f"HTTP {rl.status_code}")
        if rl.status_code != 200:
            continue
        tok = ""
        try:
            tok = rl.json().get("access_token") or ""
        except Exception:
            tok = ""
        headers = {"Authorization": f"Bearer {tok}"} if tok else {}
        for label, path in endpoints:
            re_, ms_e, err_e = timed_request("GET", f"{base}{path}", args.timeout, headers=headers)
            if re_ is None:
                record(label, False, ms_e, f"ERR {err_e}")
            else:
                record(label, re_.status_code == 200 and ms_e <= args.max_ms, ms_e, f"HTTP {re_.status_code}")

    if roles_checked == 0:
        record("Role logins (optional)", True, -1, "SKIPPED (no GOON_CHECK_*_USER/PASS env vars set)")

    # 3. Optional log file aggregate error-rate sample (zero raw log lines printed)
    if args.log_file:
        lp = Path(args.log_file)
        if not lp.exists():
            record("Log error-rate sample", False, -1, "Log file not found")
        else:
            counts = sample_log_counts(lp)
            n = counts["lines_sampled"]
            rate_5xx = (counts["http_5xx"] / n * 100.0) if n > 0 else 0.0
            ok_log = counts["http_5xx"] == 0 and counts["tracebacks"] == 0
            detail = (
                f"lines={n} 4xx={counts['http_4xx']} 5xx={counts['http_5xx']} ({rate_5xx:.2f}%) "
                f"tb={counts['tracebacks']} auth_fail={counts['login_failures']} "
                f"att_err={counts['attendance_errors']} push_err={counts['push_failures']}"
            )
            record("Log error-rate sample", ok_log, -1, detail)

    # Print PASS/WARN/FAIL table
    print(f"\n{'CHECK':<34} | {'STATUS':<6} | {'LATENCY':<9} | DETAIL")
    print("-" * 92)
    fails = 0
    warns = 0
    for name, st, lat, detail in results:
        if st == "FAIL":
            fails += 1
        elif st == "WARN":
            warns += 1
        print(f"{name:<34} | {st:<6} | {lat:<9} | {detail}")
    print("-" * 92)
    print(f"Summary: {len(results) - fails - warns}/{len(results)} passed, {warns} WARN(s), {fails} FAIL(s) (threshold <= {args.max_ms} ms).")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
