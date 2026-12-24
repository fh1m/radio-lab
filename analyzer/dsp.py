from __future__ import annotations

from time import monotonic

import numpy as np

from .models import DeviceConfig, Frame, Metrics


def iq_from_bytes(raw: bytes | bytearray | memoryview) -> np.ndarray:
    values = np.frombuffer(raw, dtype=np.uint8)
    if values.size < 2:
        return np.empty(0, dtype=np.complex64)
    values = values[: values.size - (values.size % 2)]
    channels = values.reshape(-1, 2).astype(np.float32)
    return ((channels[:, 0] - 127.5) + 1j * (channels[:, 1] - 127.5)).astype(
        np.complex64
    )


def _dbfs(power: np.ndarray) -> np.ndarray:
    return (10.0 * np.log10(np.maximum(power, 1e-12))).astype(np.float32)


def process_block(samples: np.ndarray, config: DeviceConfig, dropped: int = 0) -> Frame:
    started = monotonic()
    needed = config.fft_size
    if samples.size < needed:
        samples = np.pad(samples, (0, needed - samples.size))
    usable = samples[: samples.size - (samples.size % needed)]
    windows = usable.reshape(-1, needed)
    window = np.hanning(needed).astype(np.float32)
    spectrum = np.fft.fftshift(np.fft.fft(windows * window, axis=1), axes=1)
    power = np.mean((np.abs(spectrum) / max(float(needed), 1.0)) ** 2, axis=0)
    power_dbfs = _dbfs(power)
    frequencies = (
        config.center_hz
        + np.fft.fftshift(np.fft.fftfreq(needed, 1.0 / config.sample_rate))
    )
    i = usable.real.astype(np.float32)
    q = usable.imag.astype(np.float32)
    rms = float(np.sqrt(np.mean(np.abs(samples) ** 2)))
    metrics = Metrics(
        rms=rms,
        noise_floor_dbfs=float(np.percentile(power_dbfs, 20)),
        dc_fraction=float(abs(np.mean(samples)) ** 2 / max(np.mean(np.abs(samples) ** 2), 1e-12)),
        iq_balance=float(np.std(i) / max(float(np.std(q)), 1e-12)),
        clipping_fraction=float(np.mean((np.abs(i) >= 127.0) | (np.abs(q) >= 127.0))),
        input_rate=float(config.sample_rate),
        process_ms=(monotonic() - started) * 1000.0,
        dropped_blocks=dropped,
    )
    return Frame(
        timestamp=monotonic(),
        center_hz=config.center_hz,
        sample_rate=config.sample_rate,
        frequencies_hz=frequencies.tolist(),
        power_dbfs=power_dbfs.tolist(),
        time_i=i[:needed].tolist(),
        time_q=q[:needed].tolist(),
        metrics=metrics,
    )
