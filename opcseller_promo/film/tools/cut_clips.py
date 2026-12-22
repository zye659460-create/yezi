#!/usr/bin/env python3
"""cut_clips.py — cut the pieces of the screen recording listed in clips.json.

Each clip is cropped to the area the film may show, resampled to 30 fps and
written to film/clips/<name>.webm (VP9, every frame a keyframe). VP9 because
the browser that renders the frames does not decode H.264; all keyframes so a
seek to any frame is exact.

The recording is private and stays outside the repository: pass its path with
--src. Only ffmpeg reads it. film/clips/ is git-ignored.

Usage:
  cut_clips.py --src /path/to/recording.mp4 [--only c3,c4a] [--qc /some/dir]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

FILM = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser(description="Cut the screen-recording clips listed in clips.json.")
    ap.add_argument("--src", required=True, help="The screen recording (kept outside the repository).")
    ap.add_argument("--only", help="Comma-separated clip names; default is all.")
    ap.add_argument("--qc", help="Also write first/middle/last frame of each clip here, full size, for checking the crop.")
    args = ap.parse_args()
    spec = json.loads((FILM / "clips.json").read_text(encoding="utf-8"))["clips"]
    names = args.only.split(",") if args.only else list(spec)
    out_dir = FILM / "clips"
    out_dir.mkdir(exist_ok=True)
    for name in names:
        c = spec[name]
        w, h, x, y = c["crop"]
        if w % 2 or h % 2:
            print(f"error: {name} crop {w}x{h} must be even", file=sys.stderr)
            return 2
        dur = (c["out"] - c["in"]) / c["speed"]
        vf = f"crop={w}:{h}:{x}:{y}"
        if c["speed"] != 1.0:
            vf += f",setpts=PTS/{c['speed']}"
        vf += ",fps=30"
        out = out_dir / f"{name}.webm"
        cmd = ["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-ss", f"{c['in']:.3f}", "-i", args.src,
               "-t", f"{c['out'] - c['in']:.3f}", "-vf", vf, "-an", "-c:v", "libvpx-vp9", "-crf", "12", "-b:v", "0",
               "-g", "1", "-row-mt", "1", "-deadline", "good", "-cpu-used", "3", "-pix_fmt", "yuv420p", str(out)]
        r = subprocess.run(cmd)
        if r.returncode != 0:
            return r.returncode
        frames = round(dur * 30)
        print(f"{name}: {c['in']:.2f}-{c['out']:.2f}s  crop {w}x{h}+{x}+{y}  x{c['speed']:g}  {frames} frames  "
              f"{out.stat().st_size / 1e6:.1f} MB")
        if args.qc:
            qc = Path(args.qc)
            qc.mkdir(parents=True, exist_ok=True)
            for tag, t in (("a", 0.0), ("m", dur / 2), ("z", max(0.0, dur - 0.05))):
                subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(out),
                                "-frames:v", "1", "-update", "1", str(qc / f"{name}_{tag}.png")], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
