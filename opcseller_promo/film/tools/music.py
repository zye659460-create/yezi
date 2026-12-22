#!/usr/bin/env python3
"""music.py — a quiet music bed for the film, synthesised here so that nobody else's recording is involved.

Soft electric-piano chords, a round bass, a light kick and a shaker at 92 bpm. It is meant to sit under the
narration, not to be noticed: the mix step lowers it further whenever someone speaks (see render.sh). It comes
in at --start, when the film turns from the problem to the product, and fades out over the last seconds.

Usage: music.py --total 50.4 --start 6.8 out.wav        (needs numpy; 48 kHz stereo)
"""
from __future__ import annotations

import argparse
import wave

import numpy as np

SR, BPM = 48000, 92
BEAT = 60 / BPM
# four bars, one chord each: Fmaj9, Em7, Dm9, G7sus — midi notes, bass note first
CHORDS = [(41, 57, 60, 64, 67), (40, 55, 59, 62, 67), (38, 57, 60, 64, 65), (43, 57, 60, 62, 65)]
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
rng = np.random.default_rng(4)


def piano(m: int, dur: float, vel: float) -> np.ndarray:
    """Two-operator FM: a bright strike that settles into a round tone."""
    t = np.arange(int(dur * SR)) / SR
    f = hz(m)
    index = 1.1 * vel * np.exp(-t * 7) + 0.12
    tone = np.sin(2 * np.pi * f * t + index * np.sin(2 * np.pi * f * t))
    tone += 0.10 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 16)
    env = np.minimum(t / 0.006, 1) * np.exp(-t * 1.5) * np.minimum((dur - t) / 0.12, 1)
    return vel * tone * env


def lowpass(x: np.ndarray, cut: float) -> np.ndarray:
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(spec / np.sqrt(1 + (f / cut) ** 6), len(x))


def highpass(x: np.ndarray, cut: float) -> np.ndarray:
    return x - lowpass(x, cut)


def main() -> int:
    ap = argparse.ArgumentParser(description="Synthesise the film's music bed.")
    ap.add_argument("out")
    ap.add_argument("--total", type=float, required=True, help="Length of the film in seconds.")
    ap.add_argument("--start", type=float, default=0.0, help="Where the music comes in.")
    a = ap.parse_args()
    n = int(a.total * SR)
    left, right = np.zeros(n + SR * 6), np.zeros(n + SR * 6)

    def put(x, t, pan=0.0, g=1.0):
        i = int(t * SR)
        if i < 0 or i >= n:
            return
        x = x[: len(left) - i]
        left[i:i + len(x)] += g * np.cos((pan + 1) * np.pi / 4) * x
        right[i:i + len(x)] += g * np.sin((pan + 1) * np.pi / 4) * x

    tk = np.arange(int(0.22 * SR)) / SR
    kick = np.sin(2 * np.pi * (48 * tk + 9 * (1 - np.exp(-tk * 38)))) * np.exp(-tk * 17)
    ts = np.arange(int(0.07 * SR)) / SR
    bar, t = 0, a.start
    while t < a.total:
        chord = CHORDS[bar % 4]
        for hit, vel, hold in ((0.0, 0.55, 2.6), (2.5, 0.38, 1.5)):          # a chord on one, a lighter one off the beat
            for k, m in enumerate(chord[1:]):
                put(piano(m, hold * BEAT, vel), t + hit * BEAT + k * 0.011 + rng.uniform(0, 0.006), pan=-0.35 + 0.23 * k, g=0.22)
        for hit, hold in ((0.0, 1.4), (1.5, 0.45), (2.5, 1.3)):
            d = hold * BEAT
            tb = np.arange(int(d * SR)) / SR
            put(np.sin(2 * np.pi * hz(chord[0]) * tb) * np.minimum(tb / 0.01, 1) * np.minimum((d - tb) / 0.06, 1) * np.exp(-tb * 1.6),
                t + hit * BEAT, g=0.30)
        if bar >= 1:                                                          # the beat joins after one bar
            for hit in (0.0, 2.0, 2.5):
                put(kick, t + hit * BEAT, g=0.34 if hit != 2.5 else 0.22)
            for e in range(8):
                shake = highpass(rng.standard_normal(len(ts)), 5200) * np.minimum(ts / 0.012, 1) * np.exp(-ts * 60)
                put(shake, t + (e / 2 + (0.05 if e % 2 else 0)) * BEAT, pan=0.3, g=0.030 if e % 2 else 0.018)
        bar += 1
        t += 4 * BEAT
    out = np.stack([lowpass(left[:n], 6500), lowpass(right[:n], 6500)], 1)
    tt = np.arange(n) / SR
    out *= (np.clip((tt - a.start) / 0.4, 0, 1) * np.clip((a.total - tt) / 2.4, 0, 1))[:, None]
    out *= 0.5 / np.abs(out).max()
    with wave.open(a.out, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((out * 32767).astype("<i2").tobytes())
    print(f"{a.out}: {a.total:.2f}s, music from {a.start:.2f}s, {bar} bars at {BPM} bpm")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
