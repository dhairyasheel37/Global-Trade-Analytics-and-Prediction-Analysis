"""Shared currency and numeric formatting utilities across report generators and engines."""
from typing import Optional


def format_usd_compact(val: Optional[float]) -> str:
    """Formats numeric values into compact human-readable USD units ($T/$B/$M)."""
    if val is None:
        return "$0.00"
    abs_val = abs(val)
    sign = "-" if val < 0 else ""
    if abs_val >= 1e12:
        return f"{sign}${abs_val / 1e12:.2f}T"
    if abs_val >= 1e9:
        return f"{sign}${abs_val / 1e9:.2f}B"
    if abs_val >= 1e6:
        return f"{sign}${abs_val / 1e6:.2f}M"
    return f"{sign}${abs_val:,.2f}"


def format_usd_verbose(val: Optional[float]) -> str:
    """Formats numeric values into verbose executive labels ($ Trillion / $ Billion / $ Million)."""
    if val is None:
        return "$0.00"
    abs_val = abs(val)
    sign = "-" if val < 0 else ""
    if abs_val >= 1e12:
        return f"{sign}${abs_val / 1e12:.2f} Trillion"
    if abs_val >= 1e9:
        return f"{sign}${abs_val / 1e9:.2f} Billion"
    if abs_val >= 1e6:
        return f"{sign}${abs_val / 1e6:.2f} Million"
    return f"{sign}${abs_val:,.2f}"
