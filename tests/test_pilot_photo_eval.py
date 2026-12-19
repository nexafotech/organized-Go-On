"""Unit tests for scripts/pilot_photo_eval.py using strictly synthetic CSVs."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import pilot_photo_eval as ppe  # noqa: E402


def _write_csv(path: Path, rows: list[str]) -> Path:
    header = "photo_id,student_present_in_photo_ids,system_recognised_ids,seconds_taken,notes"
    path.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")
    return path


def test_perfect_pilot_and_unknown_clean_passes(tmp_path):
    csv_file = _write_csv(
        tmp_path / "pilot_pass.csv",
        [
            "P01,S001;S002;S003,S001;S002,2.0,front lighting",
            "P02,S004;S005,S004;S005,3.0,side angle",
            "P03,UNKNOWN,,1.5,unenrolled visitor",
            "P04,S006;UNKNOWN,S006,2.5,enrolled plus visitor",
        ],
    )
    m = ppe.evaluate_pilot_csv(
        csv_file,
        max_false_accepts=0,
        min_recognition_rate=0.80,
        max_avg_seconds=3.0,
        max_p95_seconds=3.5,
        require_unknown_reject=True,
    )
    assert m["total_photos"] == 4
    assert m["total_present_instances"] == 6
    assert m["true_positives"] == 5
    assert m["false_accept_count"] == 0
    assert m["false_reject_count"] == 1
    assert m["recognition_rate"] == pytest.approx(5 / 6, abs=1e-4)
    assert m["unknown_photos_tested"] == 2
    assert m["unknown_photos_correctly_rejected"] == 2
    assert m["unknown_false_accepts"] == 0
    assert m["avg_seconds_per_photo"] == pytest.approx(2.25, abs=1e-3)
    assert m["verdict"] == "PASS"


def test_wrong_identity_fails_default_threshold(tmp_path):
    csv_file = _write_csv(
        tmp_path / "pilot_fa.csv",
        [
            "P01,S001;S002,S001;S099,2.1,wrong match",
            "P02,UNKNOWN,S010,1.8,false accept on unknown",
        ],
    )
    m = ppe.evaluate_pilot_csv(csv_file)  # default max_false_accepts=0
    assert m["false_accept_count"] == 2
    assert m["false_reject_count"] == 1
    assert m["wrong_identity_photo_ids"] == ["P01", "P02"]
    assert m["unknown_false_accepts"] == 1
    assert m["verdict"] == "FAIL"

    # CLI returns exit code 1 on FAIL
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "pilot_photo_eval.py"), "--csv", str(csv_file)],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1
    assert "VERDICT               : FAIL" in proc.stdout
    assert "P01, P02" in proc.stdout


def test_timing_p95_and_threshold_fail(tmp_path):
    rows = [f"P{i:02d},S001,S001,{i}.0,seq" for i in range(1, 21)]
    csv_file = _write_csv(tmp_path / "pilot_time.csv", rows)
    m = ppe.evaluate_pilot_csv(csv_file, max_avg_seconds=10.0, max_p95_seconds=18.0)
    assert m["avg_seconds_per_photo"] == pytest.approx(10.5, abs=1e-3)
    assert m["p95_seconds_per_photo"] == pytest.approx(19.05, abs=1e-3)
    assert m["verdict"] == "FAIL"
    assert len(m["failures"]) == 2


def test_missing_columns_and_invalid_seconds_raise(tmp_path):
    bad_hdr = tmp_path / "bad_hdr.csv"
    bad_hdr.write_text("photo_id,notes\nP01,hi\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Missing required CSV column"):
        ppe.evaluate_pilot_csv(bad_hdr)

    bad_sec = _write_csv(tmp_path / "bad_sec.csv", ["P01,S001,S001,-1.2,neg"])
    with pytest.raises(ValueError, match="Invalid seconds_taken"):
        ppe.evaluate_pilot_csv(bad_sec)
