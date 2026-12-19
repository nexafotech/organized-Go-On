"""WP-12: Data/time boundary tests and unified percentage display formatting parity."""
from datetime import datetime, timedelta, timezone
from app.core.datetime_utils import normalize_utc_datetime
from app.core.formatting import format_percentage, round_percentage


def test_utc_and_ist_midnight_boundaries():
    ist = timezone(timedelta(hours=5, minutes=30))
    # 2026-12-18 00:15 IST is 2026-12-17 18:45 UTC
    dt_ist = datetime(2026, 12, 18, 0, 15, tzinfo=ist)
    dt_utc = normalize_utc_datetime(dt_ist)
    assert dt_utc.tzinfo == timezone.utc
    assert dt_utc.date().isoformat() == "2026-12-17"
    assert dt_utc.hour == 18 and dt_utc.minute == 45

    # Naive datetime gets UTC attached without shifting
    naive = datetime(2026, 2, 28, 23, 59, 59)
    norm_naive = normalize_utc_datetime(naive)
    assert norm_naive.tzinfo == timezone.utc
    assert norm_naive.hour == 23 and norm_naive.minute == 59

    assert normalize_utc_datetime(None) is None


def test_percentage_formatting_parity_and_edge_cases():
    assert format_percentage(None) == "0.0%"
    assert format_percentage(float("nan")) == "0.0%"
    assert format_percentage(0.0) == "0.0%"
    assert format_percentage(100.0) == "100.0%"
    assert format_percentage(74.95) == "75.0%"
    assert round_percentage(75.04) == 75.0
