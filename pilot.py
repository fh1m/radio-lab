#!/usr/bin/env python3
"""Finds the tone nobody hears, in a raw recording from an RTL-SDR dongle, and uses it to check the dongle's clock.

  python3 pilot.py RECORDING.i8 --rate 1024000               what's in it
  python3 pilot.py RECORDING.i8 --rate 1024000 --svg out.svg     and a picture

Every stereo FM station also sends a plain 19,000 Hz tone, so that receivers know there's stereo and where to find it.
"""
import argparse
import numpy as np
from scipy.signal import fftconvolve, firwin, welch

def read(path):
    """The dongle writes pairs of bytes, where 127.5 means nothing at all."""
    b = np.fromfile(path, np.uint8).astype(np.float32) - 127.5
    x = (b[0::2] + 1j * b[1::2]).astype(np.complex64)
    return x - x.mean()

def listen(x, rate):
    """FM hides the sound in how fast the wave turns. So: keep one station, then measure the turn between each pair of samples."""
    step = max(1, int(rate // 256_000))
    near = fftconvolve(x, firwin(257, 95_000, fs=rate).astype(np.float32), "same")[::step]
    return np.angle(near[1:] * np.conj(near[:-1])).astype(np.float64), rate / step

def spectrum(sound, rate):
    f, p = welch(sound - np.median(sound), rate, nperseg=min(16384, len(sound)))
    return f, 10 * np.log10(p + 1e-20)

def find(sound, rate, tone=19_000.0):
    """How far the tone stands out of the hiss, and exactly where it is. Half a second at a time, watching its phase drift."""
    f, d = spectrum(sound, rate); here = (f > tone - 100) & (f < tone + 100); around = (f > tone - 2500) & (f < tone + 2500)
    n = np.arange(len(sound)); slow = sound * np.exp(-2j * np.pi * tone / rate * n); size = int(rate / 2); k = len(slow) // size
    phase = np.unwrap(np.angle(slow[:k * size].reshape(k, size).mean(1))); t = np.arange(k) * size / rate; line = np.polyfit(t, phase, 1)
    return dict(above_hiss_db=float(d[here].max() - np.median(d[around])), hz=float(tone + line[0] / 2 / np.pi), wobble_rad=float(np.std(phase - np.polyval(line, t))), seconds=len(sound) / rate)

def picture(f, d, path):
    keep = (f > 40) & (f < 42_000); lo = np.median(d[keep]) - 2; X = lambda v: 40 + v / 42_000 * 920; Y = lambda v: 360 - (v - lo) * 11
    marks = "".join(f'<text x="{X(k * 1000):.0f}" y="388" fill="#5b7389" font-size="16" text-anchor="middle">{k}</text>' for k in range(0, 42, 5))
    pts = " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in zip(f[keep], d[keep]))
    open(path, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 430" font-family="Archivo,Helvetica,Arial,sans-serif"><rect width="1000" height="430" fill="#05080c"/><rect x="{X(0)}" y="40" width="{X(15000) - X(0):.0f}" height="325" fill="#0b1a2a"/><polyline points="{pts}" fill="none" stroke="#4fa3ff" stroke-width="2"/>{marks}<text x="500" y="416" fill="#5b7389" font-size="16" text-anchor="middle">thousand wobbles a second</text></svg>')

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0]); p.add_argument("recording"); p.add_argument("--rate", type=float, default=1_024_000); p.add_argument("--svg"); a = p.parse_args()
    sound, rate = listen(read(a.recording), a.rate); r = find(sound, rate)
    if r["above_hiss_db"] < 8 or r["wobble_rad"] > 0.5: print(f"No stereo station here. At 19,000 Hz there's only hiss ({r['above_hiss_db']:.1f} dB above the rest).")
    else:
        ppm = -(r["hz"] - 19_000) / 19_000 * 1e6
        print(f"There's a station. Its tone stands {r['above_hiss_db']:.0f} dB out of the hiss for {r['seconds']:.0f} s.\nIt should be at 19,000.000 Hz and I measure {r['hz']:,.3f}.\nIf the station's perfect, this dongle's clock is {abs(ppm):.1f} parts in a million {'fast' if ppm > 0 else 'slow'}.")
    if a.svg: picture(*spectrum(sound, rate), a.svg)
