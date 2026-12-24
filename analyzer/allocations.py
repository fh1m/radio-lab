from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Allocation:
    low_hz: int
    high_hz: int
    name: str
    detail: str


ALLOCATIONS = (
    Allocation(87_500_000, 108_000_000, "FM broadcast", "broadcast audio"),
    Allocation(108_000_000, 137_000_000, "Airband", "aviation voice/navigation"),
    Allocation(144_000_000, 148_000_000, "2 m amateur", "amateur allocation"),
    Allocation(400_000_000, 470_000_000, "UHF/ISM", "varied licensed and short-range use"),
    Allocation(433_050_000, 434_790_000, "433 MHz ISM", "short-range devices"),
    Allocation(863_000_000, 870_000_000, "868 MHz ISM", "regional short-range devices"),
    Allocation(902_000_000, 928_000_000, "915 MHz ISM", "regional short-range devices"),
    Allocation(1_030_000_000, 1_090_000_000, "SSR/ADS-B", "aviation surveillance bands"),
    Allocation(2_400_000_000, 2_483_500_000, "2.4 GHz ISM", "Wi-Fi/Bluetooth and other users"),
)

def _table(profile: str) -> tuple[Allocation, ...]:
    return ALLOCATIONS


def nearby(center_hz: int, span_hz: int, profile: str = "generic") -> list[Allocation]:
    low = center_hz - span_hz // 2
    high = center_hz + span_hz // 2
    return [item for item in _table(profile) if item.high_hz >= low and item.low_hz <= high]


def label_at(frequency_hz: float, profile: str = "generic") -> str:
    for item in _table(profile):
        if item.low_hz <= frequency_hz <= item.high_hz:
            return item.name
    return "unclassified allocation"
