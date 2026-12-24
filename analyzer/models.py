from __future__ import annotations

from dataclasses import dataclass, field
from time import monotonic
from typing import Literal


Mode = Literal["live", "replay", "scan"]


@dataclass(slots=True)
class DeviceConfig:
    center_hz: int = 100_000_000
    sample_rate: int = 2_048_000
    gain_db: float = 20.0
    ppm: int = 0
    fft_size: int = 1024
    block_samples: int = 16_384


@dataclass(slots=True)
class Metrics:
    rms: float = 0.0
    noise_floor_dbfs: float = -120.0
    dc_fraction: float = 0.0
    iq_balance: float = 0.0
    clipping_fraction: float = 0.0
    input_rate: float = 0.0
    process_ms: float = 0.0
    frame_age_ms: float = 0.0
    dropped_blocks: int = 0
    queue_depth: int = 0


@dataclass(slots=True)
class Frame:
    timestamp: float
    center_hz: int
    sample_rate: int
    frequencies_hz: list[float]
    power_dbfs: list[float]
    time_i: list[float]
    time_q: list[float]
    metrics: Metrics
    event: str = ""


@dataclass(slots=True)
class AnalyzerState:
    config: DeviceConfig = field(default_factory=DeviceConfig)
    mode: Mode = "replay"
    paused: bool = False
    scan_enabled: bool = False
    show_help: bool = False
    show_peak_hold: bool = True
    waterfall: list[list[float]] = field(default_factory=list)
    average: list[float] = field(default_factory=list)
    peak: list[float] = field(default_factory=list)
    last_frame: Frame | None = None
    events: list[str] = field(default_factory=list)
    started_at: float = field(default_factory=monotonic)

    def add_event(self, message: str) -> None:
        self.events.append(message)
        del self.events[:-6]
