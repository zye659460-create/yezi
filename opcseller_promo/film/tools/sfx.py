#!/usr/bin/env python3
"""sfx.py — synthesise the film's interface sounds from the list build_scene.py writes.

No sound library is used: every sound is made here from sine tones and
filtered noise, so nothing in the track needs a licence. The list
(sfx_cues.json) holds one entry per sound: when it plays, which kind, a gain,
and for typing how long it lasts.

Kinds: ding (a message arriving), tick (a picture cut), click (a mouse click),
keys (typing), chime (a job finishing), pop (something coming forward),
thud (a figure landing).

Usage:
  sfx.py sfx_cues.json out.wav
"""
from __future__ import annotations

import json
import sys
import wave

import numpy as np

SR = 48000
# peak level of each kind at gain 1.0, as a fraction of full scale (the narration peaks near 0.8)
LEVEL = {"ding": 0.14, "chime": 0.13, "tick": 0.05, "click": 0.07, "keys": 0.04, "pop": 0.09, "thud": 0.14}


def seconds(n: float) -> np.ndarray:
    return np.arange(int(n * SR)) / SR


def band(noise: np.ndarray, lo: float, hi: float) -> np.ndarray:
    spec = np.fft.rfft(noise)
    f = np.fft.rfftfreq(len(noise), 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(spec, len(noise))


def attack(w: np.ndarray, ms: float = 3.0) -> np.ndarray:
    n = max(int(SR * ms / 1000), 1)
    w[:n] *= np.linspace(0, 1, n)
    return w


def ding(rng) -> np.ndarray:
    t = seconds(0.45)
    w = np.sin(2 * np.pi * 1174.7 * t) + 0.35 * np.sin(2 * np.pi * 1760.0 * t) + 0.15 * np.sin(2 * np.pi * 2349.3 * t)
    return attack(w * np.exp(-t / 0.11))


def chime(rng) -> np.ndarray:
    t = seconds(0.9)
    out = np.zeros(len(t))
    for k, f in enumerate((1046.5, 1568.0)):
        start = int(0.09 * k * SR)
        tt = t[: len(t) - start]
        out[start:] += attack((np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt / 0.22))
    return out


def tick(rng) -> np.ndarray:
    t = seconds(0.07)
    return band(rng.standard_normal(len(t)), 1500, 4000) * np.exp(-t / 0.006) + 0.6 * np.sin(2 * np.pi * 220 * t) * np.exp(-t / 0.018)


def click(rng) -> np.ndarray:
    t = seconds(0.03)
    one = np.sin(2 * np.pi * 2600 * t) * np.exp(-t / 0.0025) + 0.5 * rng.standard_normal(len(t)) * np.exp(-t / 0.0015)
    out = np.zeros(int(0.11 * SR))
    out[: len(one)] += one
    start = int(0.07 * SR)
    out[start:start + len(one)] += 0.7 * one
    return out


def keys(rng, dur: float) -> np.ndarray:
    out = np.zeros(int((dur + 0.1) * SR))
    t = seconds(0.05)
    at = 0.0
    while at < dur:
        tap = band(rng.standard_normal(len(t)), 300, 2500) * np.exp(-t / 0.004)
        tap = tap + 0.8 * np.sin(2 * np.pi * rng.uniform(380, 520) * t) * np.exp(-t / 0.012)
        start = int(at * SR)
        out[start:start + len(t)] += rng.uniform(0.6, 1.0) * tap
        at += rng.uniform(0.09, 0.16)
    return out


def pop(rng) -> np.ndarray:
    t = seconds(0.12)
    f = 320 + (760 - 320) * np.clip(t / 0.05, 0, 1)
    return attack(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.03), 1.0)


def thud(rng) -> np.ndarray:
    t = seconds(0.4)
    w = np.sin(2 * np.pi * 62 * t) * np.exp(-t / 0.12) + 0.3 * np.sin(2 * np.pi * 124 * t) * np.exp(-t / 0.08)
    return attack(w + 0.3 * band(rng.standard_normal(len(t)), 60, 400) * np.exp(-t / 0.03), 2.0)


MAKE = {"ding": ding, "chime": chime, "tick": tick, "click": click, "pop": pop, "thud": thud}


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    spec = json.loads(open(sys.argv[1], encoding="utf-8").read())
    track = np.zeros(int(spec["total_s"] * SR))
    rng = np.random.default_rng(7)
    for cue in spec["cues"]:
        kind = cue["kind"]
        w = keys(rng, cue.get("dur", 1.0)) if kind == "keys" else MAKE[kind](rng)
        w = w / np.abs(w).max() * LEVEL[kind] * cue.get("gain", 1.0)
        start = int(cue["t"] * SR)
        w = w[: max(len(track) - start, 0)]
        track[start:start + len(w)] += w
    with wave.open(sys.argv[2], "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((np.clip(track, -1, 1) * 32767).astype("<i2").tobytes())
    print(f"{sys.argv[2]}: {len(spec['cues'])} sounds, {spec['total_s']} s, peak {np.abs(track).max():.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
