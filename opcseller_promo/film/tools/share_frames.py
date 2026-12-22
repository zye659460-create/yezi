#!/usr/bin/env python3
"""share_frames.py full_dir variant_dir — give a version that differs only in shot 1 the remaining frames of the full render.

Both render.json files list every shot with its first and last frame; shots 2.. must have the same lengths.
Frames are hard links, so nothing is stored twice.
"""
import json
import os
import sys
from pathlib import Path

full, var = Path(sys.argv[1]), Path(sys.argv[2])
a, b = (json.loads((d / "render.json").read_text(encoding="utf-8")) for d in (full, var))
sa, sb = a["shots"], b["shots"]
if [s["id"] for s in sa] != [s["id"] for s in sb]:
    sys.exit("error: the two versions list different shots")
shift = round((sb[1]["start"] - sa[1]["start"]) * a["fps"])
for x, y in zip(sa[1:], sb[1:]):
    # shot times are stored to 4 decimals, so a boundary may round to the neighbouring frame, never further
    if abs(x["duration"] - y["duration"]) > 0.001 or abs(x["first_frame"] + shift - y["first_frame"]) > 1:
        sys.exit(f"error: {x['id']} has a different length or place in the two versions")
n = 0
for k in range(sa[1]["first_frame"], sa[-1]["last_frame"] + 1):
    dst = var / (b["pattern"] % (k + shift))
    dst.unlink(missing_ok=True)
    os.link(full / (a["pattern"] % k), dst)
    n += 1
missing = [k for k in range(b["frame_count"]) if not (var / (b["pattern"] % k)).exists()]
print(f"{var}: {n} frames shared, shifted by {shift}; missing {len(missing)}")
sys.exit(1 if missing else 0)
