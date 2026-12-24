#!/usr/bin/env python3
"""Makes a recording of a radio station that doesn't exist, so you can try pilot.py without a dongle or an aerial.

  python3 pretend_station.py out.i8 [--ppm 25] [--seconds 6]        --ppm: how wrong to make the pretend dongle's clock
"""
import argparse
import numpy as np

def station(seconds=6.0, ppm=0.0, rate=1_024_000, hiss=0.35, tone=True, seed=2):
    r = np.random.default_rng(seed); t = np.arange(int(seconds * rate)) / (rate * (1 + ppm * 1e-6))
    left = .5 * np.sin(2 * np.pi * 440 * t) * (np.sin(2 * np.pi * 1.5 * t) > 0); right = .4 * np.sin(2 * np.pi * 660 * t)
    sound = .45 * (left + right) + .45 * (left - right) * np.sin(2 * np.pi * 38_000 * t) + (.1 * np.sin(2 * np.pi * 19_000 * t) if tone else 0)
    wave = np.exp(2j * np.pi * 75_000 * np.cumsum(sound) / rate) + hiss * (r.normal(size=len(t)) + 1j * r.normal(size=len(t)))
    out = np.empty(2 * len(t), np.uint8); out[0::2] = np.clip(np.round(127.5 + 12 * wave.real), 0, 255); out[1::2] = np.clip(np.round(127.5 + 12 * wave.imag), 0, 255)
    return out

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("out"); p.add_argument("--ppm", type=float, default=25); p.add_argument("--seconds", type=float, default=6); a = p.parse_args()
    station(a.seconds, a.ppm).tofile(a.out); print(f"{a.seconds:.0f} seconds of a station that isn't there, on a clock that's {a.ppm:g} parts in a million fast.")
