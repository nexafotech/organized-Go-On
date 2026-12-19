"""GO-ON Classroom Photo Pilot Evaluator (IDs only — NEVER accepts or prints real names).

Reads a pilot evaluation CSV with columns:
  photo_id, student_present_in_photo_ids, system_recognised_ids, seconds_taken, notes

ID lists inside CSV cells may be separated by ';', '|', ',', or whitespace.
Use the literal token 'UNKNOWN' (or empty cell) when no enrolled student is present
in a photo (e.g., negative/unknown-person test shots) to verify unknown-handling.

Outputs:
  - Total photos evaluated
  - True positives (correctly recognised enrolled IDs)
  - Recognition rate (TP / total present enrolled instances)
  - False-accept count (wrong identities recognised that are NOT present in photo)
  - False-reject count (present enrolled IDs missed by the system)
  - Unknown-handling stats (unknown-only photos tested, correctly rejected, false accepts)
  - Average and 95th-percentile processing time per photo (seconds)
  - PASS / FAIL verdict against CLI thresholds (default: zero wrong identities)

Usage:
  python scripts/pilot_photo_eval.py --csv pilot_results.csv
  python scripts/pilot_photo_eval.py --csv pilot_results.csv --min-recognition-rate 0.85 --max-false-accepts 0 --max-avg-seconds 5.0 --max-p95-seconds 10.0
"""
import argparse
import csv
import json
import math
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

REQUIRED_COLUMNS = (
    "photo_id",
    "student_present_in_photo_ids",
    "system_recognised_ids",
    "seconds_taken",
    "notes",
)
ID_SPLIT_RX = re.compile(r"[;,|\s]+")
UNKNOWN_MARKERS = {"", "NONE", "N/A", "NA", "UNKNOWN", "-"}


def parse_id_list(raw: Optional[str]) -> Tuple[Set[str], int]:
    """Parse IDs cell -> (enrolled_ids_set, unknown_marker_count).

    Normalizes IDs to uppercase stripped tokens and ignores blank/none markers.
    Counts explicit 'UNKNOWN' tokens separately so unknown-person shots are tracked.
    """
    if raw is None:
        return set(), 0
    text = raw.strip()
    if not text:
        return set(), 0
    ids: Set[str] = set()
    unknown_markers = 0
    for token in ID_SPLIT_RX.split(text):
        norm = token.strip().upper()
        if not norm:
            continue
        if norm == "UNKNOWN":
            unknown_markers += 1
            continue
        if norm in UNKNOWN_MARKERS:
            continue
        ids.add(norm)
    return ids, unknown_markers


def percentile(values: List[float], pct: float) -> float:
    """Nearest-rank linear-interpolated percentile (pct in [0, 100])."""
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (pct / 100.0) * (len(ordered) - 1)
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return ordered[low]
    weight = rank - low
    return ordered[low] * (1.0 - weight) + ordered[high] * weight


def evaluate_pilot_csv(
    csv_path: Path,
    max_false_accepts: int = 0,
    min_recognition_rate: float = 0.0,
    max_avg_seconds: Optional[float] = None,
    max_p95_seconds: Optional[float] = None,
    require_unknown_reject: bool = False,
) -> Dict:
    if not csv_path.is_file():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        fieldnames = [f.strip() for f in (reader.fieldnames or [])]
        missing = [c for c in REQUIRED_COLUMNS if c not in fieldnames]
        if missing:
            raise ValueError(f"Missing required CSV column(s): {', '.join(missing)}")

        total_photos = 0
        total_present = 0
        true_positives = 0
        false_accepts = 0
        false_rejects = 0
        unknown_photos = 0
        unknown_photos_clean = 0
        unknown_false_accepts = 0
        times: List[float] = []
        wrong_identity_photos: List[str] = []

        for row_num, row in enumerate(reader, start=2):
            photo_id = (row.get("photo_id") or "").strip()
            if not photo_id:
                continue
            present_ids, unk_in_present = parse_id_list(row.get("student_present_in_photo_ids"))
            rec_ids, _ = parse_id_list(row.get("system_recognised_ids"))
            sec_raw = (row.get("seconds_taken") or "").strip()
            if sec_raw:
                try:
                    sec_val = float(sec_raw)
                    if sec_val < 0:
                        raise ValueError("negative")
                    times.append(sec_val)
                except ValueError as exc:
                    raise ValueError(f"Invalid seconds_taken at row {row_num}: {sec_raw!r}") from exc

            total_photos += 1
            tp = present_ids & rec_ids
            fa = rec_ids - present_ids
            fr = present_ids - rec_ids

            total_present += len(present_ids)
            true_positives += len(tp)
            false_accepts += len(fa)
            false_rejects += len(fr)

            if fa:
                wrong_identity_photos.append(photo_id)

            # Track photos with unknown/non-enrolled faces (either explicit UNKNOWN or no enrolled IDs)
            if unk_in_present > 0 or not present_ids:
                unknown_photos += 1
                if not fa:
                    unknown_photos_clean += 1
                else:
                    unknown_false_accepts += len(fa)

    if total_photos == 0:
        raise ValueError("CSV contains zero photo evaluation rows.")

    rec_rate = (true_positives / total_present) if total_present > 0 else 0.0
    avg_sec = (sum(times) / len(times)) if times else 0.0
    p95_sec = percentile(times, 95.0) if times else 0.0
    unknown_reject_rate = (unknown_photos_clean / unknown_photos) if unknown_photos > 0 else None

    failures: List[str] = []
    if false_accepts > max_false_accepts:
        failures.append(f"false_accepts={false_accepts} exceeds max_false_accepts={max_false_accepts}")
    if total_present > 0 and rec_rate < min_recognition_rate:
        failures.append(f"recognition_rate={rec_rate:.4f} below min_recognition_rate={min_recognition_rate:.4f}")
    if max_avg_seconds is not None and times and avg_sec > max_avg_seconds:
        failures.append(f"avg_seconds={avg_sec:.2f} exceeds max_avg_seconds={max_avg_seconds:.2f}")
    if max_p95_seconds is not None and times and p95_sec > max_p95_seconds:
        failures.append(f"p95_seconds={p95_sec:.2f} exceeds max_p95_seconds={max_p95_seconds:.2f}")
    if require_unknown_reject and unknown_false_accepts > 0:
        failures.append(f"unknown_false_accepts={unknown_false_accepts} (expected 0)")

    return {
        "total_photos": total_photos,
        "total_present_instances": total_present,
        "true_positives": true_positives,
        "recognition_rate": round(rec_rate, 4),
        "false_accept_count": false_accepts,
        "false_reject_count": false_rejects,
        "wrong_identity_photo_ids": wrong_identity_photos,
        "unknown_photos_tested": unknown_photos,
        "unknown_photos_correctly_rejected": unknown_photos_clean,
        "unknown_false_accepts": unknown_false_accepts,
        "unknown_reject_rate": round(unknown_reject_rate, 4) if unknown_reject_rate is not None else None,
        "avg_seconds_per_photo": round(avg_sec, 3),
        "p95_seconds_per_photo": round(p95_sec, 3),
        "timed_photos": len(times),
        "thresholds": {
            "max_false_accepts": max_false_accepts,
            "min_recognition_rate": min_recognition_rate,
            "max_avg_seconds": max_avg_seconds,
            "max_p95_seconds": max_p95_seconds,
            "require_unknown_reject": require_unknown_reject,
        },
        "verdict": "PASS" if not failures else "FAIL",
        "failures": failures,
    }


def format_report(metrics: Dict) -> str:
    unk_str = (
        f"{metrics['unknown_photos_correctly_rejected']}/{metrics['unknown_photos_tested']} clean "
        f"({metrics['unknown_reject_rate'] * 100:.1f}%, FA={metrics['unknown_false_accepts']})"
        if metrics["unknown_photos_tested"] > 0
        else "0 unknown-only/UNKNOWN photos tested"
    )
    lines = [
        "=== GO-ON Classroom Photo Pilot Evaluation (IDs only) ===",
        f"Photos evaluated      : {metrics['total_photos']}",
        f"Present instances     : {metrics['total_present_instances']}",
        f"True positives        : {metrics['true_positives']}",
        f"Recognition rate      : {metrics['recognition_rate'] * 100:.2f}%",
        f"False-accept count    : {metrics['false_accept_count']} (wrong identities)",
        f"False-reject count    : {metrics['false_reject_count']} (missed present students)",
        f"Unknown handling      : {unk_str}",
        f"Avg time per photo    : {metrics['avg_seconds_per_photo']:.3f} s ({metrics['timed_photos']} timed)",
        f"P95 time per photo    : {metrics['p95_seconds_per_photo']:.3f} s",
    ]
    if metrics["wrong_identity_photo_ids"]:
        lines.append(f"Wrong-ID photo_ids    : {', '.join(metrics['wrong_identity_photo_ids'])}")
    lines.append(f"VERDICT               : {metrics['verdict']}")
    for f in metrics["failures"]:
        lines.append(f"  - FAIL: {f}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate GO-ON classroom photo pilot CSV (IDs only).")
    parser.add_argument("--csv", required=True, help="Path to pilot results CSV.")
    parser.add_argument("--max-false-accepts", type=int, default=0, help="Max allowed wrong identities (default: 0).")
    parser.add_argument("--min-recognition-rate", type=float, default=0.0, help="Minimum recognition rate 0.0-1.0 (default: 0.0).")
    parser.add_argument("--max-avg-seconds", type=float, default=None, help="Max average processing time per photo (s).")
    parser.add_argument("--max-p95-seconds", type=float, default=None, help="Max 95th-percentile processing time per photo (s).")
    parser.add_argument("--require-unknown-reject", action="store_true", help="Fail if any unknown-marked photo has a false accept.")
    parser.add_argument("--json", action="store_true", help="Output metrics as JSON.")
    args = parser.parse_args()

    try:
        metrics = evaluate_pilot_csv(
            csv_path=Path(args.csv),
            max_false_accepts=args.max_false_accepts,
            min_recognition_rate=args.min_recognition_rate,
            max_avg_seconds=args.max_avg_seconds,
            max_p95_seconds=args.max_p95_seconds,
            require_unknown_reject=args.require_unknown_reject,
        )
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(metrics, indent=2))
    else:
        print(format_report(metrics))
    return 0 if metrics["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
