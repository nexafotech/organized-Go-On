"""Shared display formatting helpers (WP-12). Does not alter attendance percentage math."""
import math
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional


def round_percentage(value: Optional[float], decimals: int = 1) -> float:
    """Round an already-computed percentage consistently using half-up display rounding."""
    if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return 0.0
    q = Decimal("1") if decimals <= 0 else Decimal("0." + "0" * (decimals - 1) + "1")
    return float(Decimal(str(value)).quantize(q, rounding=ROUND_HALF_UP))


def format_percentage(value: Optional[float], decimals: int = 1) -> str:
    """Format an already-computed percentage consistently across portals and exports."""
    rounded = round_percentage(value, decimals=decimals)
    return f"{rounded:.{decimals}f}%"
