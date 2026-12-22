"""Lay the slices on the film's timeline (they may start before their shot: that is the breath). place.py place.json out.wav"""
import json, sys, numpy as np, soundfile as sf
d = json.load(open(sys.argv[1])); tr = None
for p in d["place"]:
    w, sr = sf.read(p["wav"], dtype="float32")
    if tr is None: tr = np.zeros(int(round(d["total"] * sr)), "float32")
    a = int(round(p["at"] * sr)); w = w[max(0, -a):]; a = max(a, 0); m = min(len(w), len(tr) - a); tr[a:a + m] += w[:m]
sf.write(sys.argv[2], tr, sr); print("placed", len(d["place"]), "lines", d["total"], "s, peak", round(float(np.abs(tr).max()), 3))
