from __future__ import annotations


def frequency(value_hz: float) -> str:
    absolute = abs(value_hz)
    if absolute >= 1_000_000_000:
        return f"{value_hz / 1_000_000_000:.6f} GHz"
    if absolute >= 1_000_000:
        return f"{value_hz / 1_000_000:.3f} MHz"
    if absolute >= 1_000:
        return f"{value_hz / 1_000:.1f} kHz"
    return f"{value_hz:.0f} Hz"


def rate(value: float) -> str:
    if value >= 1_000_000:
        return f"{value / 1_000_000:.2f} MS/s"
    if value >= 1_000:
        return f"{value / 1_000:.1f} kS/s"
    return f"{value:.0f} S/s"


def signed_db(value: float) -> str:
    return f"{value:+.1f} dBFS"
