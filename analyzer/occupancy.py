from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .allocations import nearby
from .dsp import iq_from_bytes, process_block
from .models import DeviceConfig


def analyze_capture(
    path: Path,
    center_hz: int,
    sample_rate: int,
    fft_size: int = 1024,
    region: str = "generic",
) -> dict[str, object]:
    samples = iq_from_bytes(path.read_bytes())
    config = DeviceConfig(
        center_hz=center_hz,
        sample_rate=sample_rate,
        fft_size=fft_size,
        block_samples=max(fft_size, min(262_144, samples.size)),
    )
    frame = process_block(samples, config)
    power = np.asarray(frame.power_dbfs, dtype=np.float32)
    peak_indices = np.argsort(power)[-5:][::-1]
    peaks = [
        {
            "frequency_hz": round(float(frame.frequencies_hz[index]), 3),
            "power_dbfs": round(float(power[index]), 3),
        }
        for index in peak_indices
    ]
    return {
        "capture": path.name,
        "samples": int(samples.size),
        "center_hz": center_hz,
        "sample_rate": sample_rate,
        "fft_size": fft_size,
        "metrics": {
            "rms": round(frame.metrics.rms, 6),
            "noise_floor_dbfs": round(frame.metrics.noise_floor_dbfs, 3),
            "dc_fraction": round(frame.metrics.dc_fraction, 6),
            "iq_balance": round(frame.metrics.iq_balance, 6),
            "clipping_fraction": round(frame.metrics.clipping_fraction, 6),
        },
        "allocation_context": [
            {"name": item.name, "detail": item.detail}
            for item in nearby(center_hz, sample_rate, region)
        ],
        "peaks": peaks,
        "privacy": "aggregate RF metrics only; no subscriber or payload fields",
    }


def write_report(report: dict[str, object], output: Path | None = None) -> None:
    text = json.dumps(report, indent=2) + "\n"
    if output is None:
        print(text, end="")
    else:
        output.write_text(text, encoding="utf-8")
