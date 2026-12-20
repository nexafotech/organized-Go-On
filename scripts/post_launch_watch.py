#!/usr/bin/env python3
"""GO-ON Post-Launch Live Health & Readiness Watcher (Read-Only).

Usage:
  python scripts/post_launch_watch.py <base_url> [--max-ms 2500] [--strict-face-engine]

Reads optional test credentials strictly from environment variables (GOON_WATCH_* or
GOON_CHECK_*). NEVER hardcodes or prints secrets, passwords, cookies, or bearer tokens.
"""
import argparse
import os
import socket
import ssl
import sys
import time
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

import requests

ROLE_SPECS: List[Tuple[str, Tuple[str, ...], Tuple[str, ...], List[Tuple[str, str]]]] = [
    (
        "ADMIN",
        ("GOON_WATCH_ADMIN_USER", "GOON_CHECK_ADMIN_USER"),
        ("GOON_WATCH_ADMIN_PASS", "GOON_CHECK_ADMIN_PASS"),
        [("GET /api/v1/admin/dashboard-stats", "/api/v1/admin/dashboard-stats")],
    ),
    (
        "PRINCIPAL",
        ("GOON_WATCH_PRINCIPAL_USER", "GOON_CHECK_PRINCIPAL_USER"),
        ("GOON_WATCH_PRINCIPAL_PASS", "GOON_CHECK_PRINCIPAL_PASS"),
        [("GET /api/v1/principal/dashboard", "/api/v1/principal/dashboard")],
    ),
    (
        "HOD",
        ("GOON_WATCH_HOD_USER", "GOON_CHECK_HOD_USER"),
        ("GOON_WATCH_HOD_PASS", "GOON_CHECK_HOD_PASS"),
        [("GET /api/v1/hod/dashboard", "/api/v1/hod/dashboard")],
    ),
    (
        "FACULTY",
        ("GOON_WATCH_FACULTY_USER", "GOON_CHECK_FACULTY_USER"),
        ("GOON_WATCH_FACULTY_PASS", "GOON_CHECK_FACULTY_PASS"),
        [("GET /api/v1/faculty/timetable", "/api/v1/faculty/timetable")],
    ),
    (
        "STUDENT",
        ("GOON_WATCH_STUDENT_USER", "GOON_CHECK_STUDENT_USER"),
        ("GOON_WATCH_STUDENT_PASS", "GOON_CHECK_STUDENT_PASS"),
        [("GET /api/v1/student/attendance", "/api/v1/student/attendance")],
    ),
]


def _first_env(names: Tuple[str, ...]) -> str:
    for name in names:
        val = os.getenv(name, "").strip()
        if val:
            return val
    return ""


def timed_request(
    method: str, url: str, timeout: int, **kwargs
) -> Tuple[Optional[requests.Response], float, Optional[str]]:
    t0 = time.perf_counter()
    try:
        resp = requests.request(method, url, timeout=timeout, **kwargs)
        ms = (time.perf_counter() - t0) * 1000.0
        return resp, ms, None
    except Exception as exc:
        ms = (time.perf_counter() - t0) * 1000.0
        return None, ms, type(exc).__name__


def check_tls_expiry(base_url: str, timeout: int) -> Tuple[str, float, str]:
    parsed = urlparse(base_url)
    if parsed.scheme.lower() != "https":
        return "SKIP", -1.0, "Non-HTTPS target (cert expiry N/A)"
    host = parsed.hostname
    if not host:
        return "FAIL", -1.0, "Missing hostname for TLS check"
    port = parsed.port or 443
    t0 = time.perf_counter()
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as tls:
                cert = tls.getpeercert()
        ms = (time.perf_counter() - t0) * 1000.0
        not_after = (cert or {}).get("notAfter")
        if not not_after:
            return "WARN", ms, "Certificate notAfter missing"
        expires = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        days_left = (expires - datetime.now(timezone.utc)).total_seconds() / 86400.0
        if days_left < 7:
            return "FAIL", ms, f"Cert expires in {days_left:.1f} days (<7d rollback threshold)"
        if days_left < 30:
            return "WARN", ms, f"Cert expires in {days_left:.1f} days (<30d renewal window)"
        return "PASS", ms, f"Valid TLS cert ({days_left:.1f} days remaining)"
    except Exception as exc:
        ms = (time.perf_counter() - t0) * 1000.0
        return "FAIL", ms, f"TLS check error ({type(exc).__name__})"


def run_watch(
    base_url: str,
    timeout: int = 15,
    max_ms: int = 2500,
    strict_face_engine: bool = False,
) -> Tuple[List[Tuple[str, str, str, str]], int]:
    base = base_url.strip().rstrip("/")
    parsed = urlparse(base)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"Invalid base_url: {base_url!r}")

    results: List[Tuple[str, str, str, str]] = []

    def record(name: str, status: str, ms: float, detail: str) -> None:
        lat = f"{ms:.0f} ms" if ms >= 0 else "-"
        results.append((name, status, lat, detail))

    # 1. Public health & readiness endpoints
    public_endpoints = [
        "/health",
        "/health/live",
        "/health/ready",
        "/api/v1/health",
        "/api/v1/health/ready",
    ]
    ready_payload: Optional[Dict[str, object]] = None
    for path in public_endpoints:
        resp, ms, err = timed_request("GET", f"{base}{path}", timeout)
        if resp is None:
            record(f"GET {path}", "FAIL", ms, f"Connection error ({err})")
            continue
        ok = resp.status_code == 200 and ms <= max_ms
        detail = f"HTTP {resp.status_code}"
        if resp.status_code == 200 and ms > max_ms:
            detail += f" (slow > {max_ms} ms)"
        record(f"GET {path}", "PASS" if ok else "FAIL", ms, detail)
        if path in ("/health/ready", "/api/v1/health/ready") and resp.status_code == 200 and ready_payload is None:
            try:
                body = resp.json()
                if isinstance(body, dict):
                    ready_payload = body
            except Exception:
                pass

    # 2. Face-engine readiness inspection from /health/ready
    if ready_payload is None:
        record("Face recognition engine", "FAIL" if strict_face_engine else "WARN", -1.0, "No JSON readiness payload")
    else:
        fe = ready_payload.get("face_engine")
        if not isinstance(fe, dict):
            record(
                "Face recognition engine",
                "FAIL" if strict_face_engine else "WARN",
                -1.0,
                "face_engine metadata absent",
            )
        elif fe.get("is_headless_fallback"):
            record(
                "Face recognition engine",
                "FAIL" if strict_face_engine else "WARN",
                -1.0,
                f"Headless fallback ({fe.get('active_class')})",
            )
        else:
            record(
                "Face recognition engine",
                "PASS",
                -1.0,
                f"Active={fe.get('active_class')} source={fe.get('model_source')}",
            )

    # 3. TLS certificate expiry check
    tls_st, tls_ms, tls_detail = check_tls_expiry(base, timeout)
    record("TLS certificate expiry", tls_st, tls_ms, tls_detail)

    # 4. Optional authenticated read-only checks from env vars (never print secrets)
    checked_roles = 0
    for role_name, user_envs, pass_envs, endpoints in ROLE_SPECS:
        username = _first_env(user_envs)
        password = _first_env(pass_envs)
        if not (username and password):
            continue
        checked_roles += 1
        login_resp, l_ms, l_err = timed_request(
            "POST",
            f"{base}/api/v1/auth/login",
            timeout,
            json={"username_or_email": username, "password": password},
        )
        if login_resp is None:
            record(f"{role_name} login", "FAIL", l_ms, f"Connection error ({l_err})")
            continue
        login_ok = login_resp.status_code == 200 and l_ms <= max_ms
        record(f"{role_name} login", "PASS" if login_ok else "FAIL", l_ms, f"HTTP {login_resp.status_code}")
        if login_resp.status_code != 200:
            continue

        token = ""
        try:
            token = (login_resp.json() or {}).get("access_token") or ""
        except Exception:
            token = ""
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        for label, ep_path in endpoints:
            ep_resp, ep_ms, ep_err = timed_request("GET", f"{base}{ep_path}", timeout, headers=headers)
            if ep_resp is None:
                record(label, "FAIL", ep_ms, f"Connection error ({ep_err})")
            else:
                ep_ok = ep_resp.status_code == 200 and ep_ms <= max_ms
                record(label, "PASS" if ep_ok else "FAIL", ep_ms, f"HTTP {ep_resp.status_code}")

    if checked_roles == 0:
        record("Auth role probes (env)", "SKIP", -1.0, "No GOON_WATCH_* or GOON_CHECK_* credentials configured")

    fails = sum(1 for _, st, _, _ in results if st == "FAIL")
    return results, (1 if fails > 0 else 0)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="GO-ON post-launch live health watcher (read-only; credentials from env vars only)."
    )
    parser.add_argument("base_url", help="Target base URL (e.g. https://goonapi.catalystappsail.in)")
    parser.add_argument("--timeout", type=int, default=15, help="Per-request HTTP timeout in seconds")
    parser.add_argument(
        "--max-ms",
        type=int,
        default=int(os.getenv("GOON_WATCH_MAX_MS", os.getenv("GOON_CHECK_MAX_MS", "2500"))),
        help="Latency pass threshold in milliseconds (default: 2500)",
    )
    parser.add_argument(
        "--strict-face-engine",
        action="store_true",
        help="Treat missing or headless fallback face_engine metadata as FAIL instead of WARN",
    )
    args = parser.parse_args(argv)

    try:
        results, exit_code = run_watch(
            args.base_url,
            timeout=args.timeout,
            max_ms=args.max_ms,
            strict_face_engine=args.strict_face_engine,
        )
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    print(f"\n{'CHECK':<34} | {'STATUS':<6} | {'LATENCY':<9} | DETAIL")
    print("-" * 92)
    for name, st, lat, detail in results:
        print(f"{name:<34} | {st:<6} | {lat:<9} | {detail}")
    print("-" * 92)

    passes = sum(1 for _, st, _, _ in results if st == "PASS")
    warns = sum(1 for _, st, _, _ in results if st == "WARN")
    skips = sum(1 for _, st, _, _ in results if st == "SKIP")
    fails = sum(1 for _, st, _, _ in results if st == "FAIL")
    verdict = "PASS" if exit_code == 0 else "FAIL"
    print(
        f"WATCH {verdict}: {passes} PASS, {warns} WARN, {skips} SKIP, {fails} FAIL "
        f"(latency threshold <= {args.max_ms} ms)."
    )
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
