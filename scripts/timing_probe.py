"""GO-ON Staging-Safe Auth Timing Probe.

Measures response latency distributions (median and p95 in ms) for a known user vs
an unknown user on login or validate-identifier endpoints, and exits non-zero if
the median timing ratio exceeds 1.3 (or a custom --max-ratio).

Never hard-codes credentials: provide via CLI arguments or environment variables:
  GOON_PROBE_KNOWN_USER / GOON_PROBE_KNOWN_USERS
  GOON_PROBE_UNKNOWN_USER (optional, defaults to synthetic non-existent prefix)
  GOON_PROBE_PASSWORD
"""
import argparse
import os
import statistics
import sys
import time
from typing import Dict, List

import requests


def percentile(values: List[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (pct / 100.0) * (len(ordered) - 1)
    lo = int(rank)
    hi = min(lo + 1, len(ordered) - 1)
    frac = rank - lo
    return ordered[lo] + frac * (ordered[hi] - ordered[lo])


def build_payload(endpoint: str, identifier: str, password: str, role: str) -> Dict[str, str]:
    if endpoint.endswith("/validate-identifier"):
        return {"identifier": identifier, "role": role}
    if endpoint.endswith("/student/login"):
        return {"identifier": identifier, "password": password}
    return {"username_or_email": identifier, "password": password}


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Probe auth endpoint timing parity on staging.")
    parser.add_argument("base_url", help="Target base URL (e.g. https://staging.example or http://127.0.0.1:8000)")
    parser.add_argument("--endpoint", default="/api/v1/auth/login", help="Endpoint path to probe (default: /api/v1/auth/login)")
    parser.add_argument("-n", "--count", type=int, default=12, help="Number of paired probes (default: 12)")
    parser.add_argument("--known-user", default=os.getenv("GOON_PROBE_KNOWN_USER") or os.getenv("GOON_PROBE_KNOWN_USERS", ""), help="Known username or comma-separated list of synthetic test accounts")
    parser.add_argument("--unknown-user", default=os.getenv("GOON_PROBE_UNKNOWN_USER", "nonexistent_probe_user"), help="Unknown identifier prefix (unique suffix added per probe)")
    parser.add_argument("--password", default=os.getenv("GOON_PROBE_PASSWORD", ""), help="Wrong password for login probes (from CLI/env only)")
    parser.add_argument("--role", default="FACULTY", help="Role for /validate-identifier (FACULTY or STUDENT)")
    parser.add_argument("--max-ratio", type=float, default=1.3, help="Maximum allowed median timing ratio (default: 1.3)")
    parser.add_argument("--delay-ms", type=int, default=0, help="Optional delay between requests in ms")
    parser.add_argument("--timeout", type=float, default=15.0, help="HTTP timeout in seconds (default: 15)")
    args = parser.parse_args(argv)

    endpoint = args.endpoint if args.endpoint.startswith("/") else f"/{args.endpoint}"
    known_list = [u.strip() for u in args.known_user.split(",") if u.strip()]
    if not known_list:
        print("ERROR: Supply --known-user (or GOON_PROBE_KNOWN_USER / GOON_PROBE_KNOWN_USERS).", file=sys.stderr)
        return 2

    if not endpoint.endswith("/validate-identifier") and not args.password:
        print("ERROR: Supply --password (or GOON_PROBE_PASSWORD) for login timing probes.", file=sys.stderr)
        return 2

    if args.count < 1:
        print("ERROR: --count must be >= 1", file=sys.stderr)
        return 2

    url = f"{args.base_url.rstrip('/')}{endpoint}"
    session = requests.Session()

    # Single warm-up probe so TLS/connection pool and one-time caches stabilize
    warm_payload = build_payload(endpoint, f"{args.unknown_user}_warmup", args.password, args.role)
    session.post(url, json=warm_payload, timeout=args.timeout)

    known_ms: List[float] = []
    unknown_ms: List[float] = []
    known_codes: Dict[int, int] = {}
    unknown_codes: Dict[int, int] = {}

    for i in range(args.count):
        known_id = known_list[i % len(known_list)]
        unknown_id = f"{args.unknown_user}_{i}"

        t0 = time.perf_counter()
        ru = session.post(url, json=build_payload(endpoint, unknown_id, args.password, args.role), timeout=args.timeout)
        unknown_ms.append((time.perf_counter() - t0) * 1000.0)
        unknown_codes[ru.status_code] = unknown_codes.get(ru.status_code, 0) + 1

        if args.delay_ms > 0:
            time.sleep(args.delay_ms / 1000.0)

        t1 = time.perf_counter()
        rk = session.post(url, json=build_payload(endpoint, known_id, args.password, args.role), timeout=args.timeout)
        known_ms.append((time.perf_counter() - t1) * 1000.0)
        known_codes[rk.status_code] = known_codes.get(rk.status_code, 0) + 1

        if args.delay_ms > 0:
            time.sleep(args.delay_ms / 1000.0)

    med_known = statistics.median(known_ms)
    med_unknown = statistics.median(unknown_ms)
    p95_known = percentile(known_ms, 95.0)
    p95_unknown = percentile(unknown_ms, 95.0)

    denom = min(med_known, med_unknown)
    ratio = (max(med_known, med_unknown) / denom) if denom > 0 else float("inf")

    print(f"Endpoint: {url} (n={args.count})")
    print(f"Known user   -> median={med_known:.2f}ms, p95={p95_known:.2f}ms, codes={known_codes}")
    print(f"Unknown user -> median={med_unknown:.2f}ms, p95={p95_unknown:.2f}ms, codes={unknown_codes}")
    print(f"Ratio (max/min median): {ratio:.3f} (limit <= {args.max_ratio:.2f})")

    if 429 in known_codes or 429 in unknown_codes:
        print("FAIL: Rate limit (HTTP 429) hit during probe; skews timing. Spread across multiple test accounts or increase --delay-ms.", file=sys.stderr)
        return 1

    if ratio > args.max_ratio:
        print(f"FAIL: Median timing ratio {ratio:.3f} exceeds {args.max_ratio:.2f}.", file=sys.stderr)
        return 1

    print("PASS: Timing parity within threshold.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
