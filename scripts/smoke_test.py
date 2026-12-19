"""GO-ON Staging / Production Smoke Test Script (Read-Only by default).

Reads BASE_URL and test credentials strictly from environment variables (never hardcoded, never printed).

Required env vars:
  GOON_SMOKE_BASE_URL       e.g. https://staging.example.edu (or http://127.0.0.1:18229)
  GOON_SMOKE_ADMIN_USER / GOON_SMOKE_ADMIN_PASS
Optional role creds (checked if provided):
  GOON_SMOKE_PRINCIPAL_USER / GOON_SMOKE_PRINCIPAL_PASS
  GOON_SMOKE_HOD_USER / GOON_SMOKE_HOD_PASS
  GOON_SMOKE_FACULTY_USER / GOON_SMOKE_FACULTY_PASS
  GOON_SMOKE_STUDENT_USER / GOON_SMOKE_STUDENT_PASS

Usage:
  python scripts/smoke_test.py
  python scripts/smoke_test.py --write   # also exercises safe create+delete synthetic class
"""
import argparse
import os
import re
import sys
from typing import List, Optional, Tuple
import requests

TRACE_RX = re.compile(r"(Traceback \(most recent call last\)|OperationalError:|ProgrammingError:|IntegrityError:)", re.I)


def has_stack_trace(resp: requests.Response) -> bool:
    ctype = (resp.headers.get("content-type") or "").lower()
    if any(t in ctype for t in ("application/pdf", "spreadsheetml", "octet-stream", "image/")):
        return False
    return bool(TRACE_RX.search(resp.text[:8000]))


def main() -> int:
    parser = argparse.ArgumentParser(description="GO-ON Smoke Test (read-only unless --write)")
    parser.add_argument("--write", action="store_true", help="Create & immediately delete a synthetic smoke-test class")
    parser.add_argument("--timeout", type=int, default=15)
    args = parser.parse_args()

    base = os.getenv("GOON_SMOKE_BASE_URL", "").strip().rstrip("/")
    if not base:
        print("[ERROR] Missing GOON_SMOKE_BASE_URL environment variable.")
        return 2
    is_https = base.startswith("https://")

    results: List[Tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str):
        results.append((name, ok, detail))

    # 1. Health endpoint + security headers
    try:
        r = requests.get(f"{base}/health", timeout=args.timeout)
        check("GET /health", r.status_code == 200 and not has_stack_trace(r), f"HTTP {r.status_code}")
        for hdr in ("X-Content-Type-Options", "X-Frame-Options", "Content-Security-Policy"):
            val = r.headers.get(hdr, "")
            check(f"Header {hdr}", bool(val), "present" if val else "MISSING")
        if is_https:
            check("Header Strict-Transport-Security", bool(r.headers.get("Strict-Transport-Security")), "present" if r.headers.get("Strict-Transport-Security") else "MISSING")
    except Exception as exc:
        check("GET /health", False, type(exc).__name__)

    # 2. Admin cookie login / refresh / CSRF foreign-Origin rejection / logout
    admin_u = os.getenv("GOON_SMOKE_ADMIN_USER", "")
    admin_p = os.getenv("GOON_SMOKE_ADMIN_PASS", "")
    admin_tok: Optional[str] = None
    if admin_u and admin_p:
        s = requests.Session()
        rl = s.post(f"{base}/api/v1/auth/login", json={"username": admin_u, "password": admin_p}, timeout=args.timeout)
        ok_login = rl.status_code == 200 and not has_stack_trace(rl)
        check("Admin cookie login", ok_login, f"HTTP {rl.status_code}")
        if ok_login:
            admin_tok = rl.json().get("access_token")
            sc_hdr = rl.headers.get("set-cookie", "")
            # Print flag names ONLY — NEVER cookie values
            low_sc = sc_hdr.lower()
            check("Cookie HttpOnly flag", "httponly" in low_sc, "HttpOnly set" if "httponly" in low_sc else "MISSING")
            check("Cookie SameSite flag", "samesite=" in low_sc, "SameSite set" if "samesite=" in low_sc else "MISSING")
            if is_https:
                check("Cookie Secure flag (HTTPS)", "secure" in low_sc, "Secure set" if "secure" in low_sc else "MISSING")

            rm = s.get(f"{base}/api/v1/auth/me", timeout=args.timeout)
            check("Admin cookie refresh (/auth/me)", rm.status_code == 200 and not has_stack_trace(rm), f"HTTP {rm.status_code}")

            rs = s.get(f"{base}/api/v1/admin/dashboard-stats", timeout=args.timeout)
            check("Admin dashboard-stats", rs.status_code == 200 and not has_stack_trace(rs), f"HTTP {rs.status_code}")

            # CSRF foreign Origin rejection on cookie-auth write
            rc = s.post(
                f"{base}/api/v1/admin/classes",
                json={"name": "SHOULD_BE_BLOCKED_CSRF", "grade_level": "Year 1", "academic_year": "2026-2027"},
                headers={"Origin": "https://evil.example"},
                timeout=args.timeout,
            )
            check("CSRF foreign Origin -> 403", rc.status_code == 403, f"HTTP {rc.status_code}")

            # Optional safe --write check (Bearer auth, creates & immediately deletes temp class)
            if args.write and admin_tok:
                bh = {"Authorization": f"Bearer {admin_tok}"}
                rw = requests.post(
                    f"{base}/api/v1/admin/classes",
                    json={"name": "SMOKE_TEST_TMP_CLASS", "grade_level": "Year 1", "academic_year": "2026-2027"},
                    headers=bh,
                    timeout=args.timeout,
                )
                ok_w = rw.status_code in (200, 201)
                cid = rw.json().get("id") if ok_w else None
                check("Write smoke create class", ok_w, f"HTTP {rw.status_code}")
                if cid:
                    rd = requests.delete(f"{base}/api/v1/admin/classes/{cid}", headers=bh, timeout=args.timeout)
                    check("Write smoke delete class", rd.status_code in (200, 204), f"HTTP {rd.status_code}")

            # Logout clears cookie
            ro = s.post(f"{base}/api/v1/auth/logout", timeout=args.timeout)
            check("Admin logout", ro.status_code == 200, f"HTTP {ro.status_code}")
            rm2 = s.get(f"{base}/api/v1/auth/me", timeout=args.timeout)
            check("Admin session cleared post-logout", rm2.status_code in (401, 403), f"HTTP {rm2.status_code}")
    else:
        check("Admin creds env", False, "Set GOON_SMOKE_ADMIN_USER and GOON_SMOKE_ADMIN_PASS")

    # 3. Other roles (login + dashboard + PDF/Excel export checks)
    role_checks = [
        ("PRINCIPAL", "GOON_SMOKE_PRINCIPAL_USER", "GOON_SMOKE_PRINCIPAL_PASS", [
            ("Principal dashboard", "/api/v1/principal/dashboard"),
            ("Principal departments", "/api/v1/principal/departments"),
            ("Principal export PDF", "/api/v1/principal/reports/attendance/pdf"),
            ("Principal export Excel", "/api/v1/principal/reports/attendance/excel"),
        ]),
        ("HOD", "GOON_SMOKE_HOD_USER", "GOON_SMOKE_HOD_PASS", [
            ("HOD dashboard", "/api/v1/hod/dashboard"),
        ]),
        ("FACULTY", "GOON_SMOKE_FACULTY_USER", "GOON_SMOKE_FACULTY_PASS", [
            ("Faculty timetable", "/api/v1/faculty/timetable"),
        ]),
        ("STUDENT", "GOON_SMOKE_STUDENT_USER", "GOON_SMOKE_STUDENT_PASS", [
            ("Student attendance", "/api/v1/student/attendance"),
        ]),
    ]
    for rname, u_env, p_env, eps in role_checks:
        u = os.getenv(u_env, "")
        p = os.getenv(p_env, "")
        if not (u and p):
            continue
        rl = requests.post(f"{base}/api/v1/auth/login", json={"username": u, "password": p}, timeout=args.timeout)
        ok_l = rl.status_code == 200 and not has_stack_trace(rl)
        check(f"{rname} login", ok_l, f"HTTP {rl.status_code}")
        if not ok_l:
            continue
        bh = {"Authorization": f"Bearer {rl.json().get('access_token', '')}"}
        for label, path in eps:
            re_ = requests.get(f"{base}{path}", headers=bh, timeout=args.timeout)
            ok_e = re_.status_code == 200 and not has_stack_trace(re_)
            check(label, ok_e, f"HTTP {re_.status_code} ({len(re_.content)} B)")

    # Output PASS/FAIL table
    print(f"\n{'CHECK':<38} | {'STATUS':<6} | DETAIL")
    print("-" * 74)
    fails = 0
    for name, ok, detail in results:
        st = "PASS" if ok else "FAIL"
        if not ok:
            fails += 1
        print(f"{name:<38} | {st:<6} | {detail}")
    print("-" * 74)
    print(f"RESULT: {len(results) - fails}/{len(results)} passed, {fails} failed.")
    return 1 if fails > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
