"""mix.py A B b_start b_off — voice, the clips' own sounds, small made sounds, music → out/mix.wav"""
import os, sys, json, numpy as np, soundfile as sf, subprocess
from scipy.signal import resample_poly, butter, sosfiltfilt, sosfilt, fftconvolve
J = os.environ.get("DAWN_WORK", "work"); SR = 48000; END = 104.0; N = int(END * SR); rng = np.random.default_rng(5)
db = lambda v: 10**(v / 20)
def hp(x, f): return sosfiltfilt(butter(2, f, "high", fs=SR, output="sos"), x, axis=0)
def lp(x, f): return sosfiltfilt(butter(2, f, "low", fs=SR, output="sos"), x, axis=0)
def load(p):
    x, sr = sf.read(p); x = x if x.ndim > 1 else np.stack([x, x], 1); return x if sr == SR else resample_poly(x, SR, sr, axis=0)
def add(bus, x, t, g=0., fi=.01, fo=.02):
    x = x * db(g); a, b = int(fi * SR), int(fo * SR); e = np.ones(len(x)); e[:a] = np.linspace(0, 1, a)**.5 if a else e[:a]; e[len(x) - b:] *= np.linspace(1, 0, b)**.7
    i = int(t * SR); n = min(len(x), N - i); bus[i:i + n] += (x * e[:, None])[:n]
def env(points):
    t = np.arange(N) / SR; p = np.array(points); return db(np.interp(t, p[:, 0], p[:, 1]))[:, None]
# --- voice ---
V = np.zeros((N, 2)); src = {}
for s, a, b, t, c in json.load(open(J + "/lines.json", encoding="utf-8")):
    if s not in src: src[s] = load(f"{J}/audio/cosy_ins_{s}.wav")
    add(V, src[s][int((a - .04) * SR):int((b + .10) * SR)], t - .04, 0, .03, .09)
V = hp(V, 75); lo = lp(V, 220); V = V - .22 * lo; air = hp(V, 5200); V = V + .16 * air           # less boom, a little air
r = np.sqrt(lp(V.mean(1)**2, 12).clip(1e-10)); L = 20 * np.log10(r); gr = np.where(L > -24, (-24 - L) * .38, 0); V *= db(lp(gr, 20))[:, None]
ir = rng.standard_normal((int(.9 * SR), 2)) * np.exp(-np.arange(int(.9 * SR)) / SR * 7.5)[:, None]; ir = lp(hp(ir, 260), 4800); ir /= np.sqrt((ir**2).sum(0)); wet = np.stack([fftconvolve(V[:, k], ir[:, k])[:N] for k in (0, 1)], 1)
act = lp((np.abs(V.mean(1)) > .004).astype(float), 3.).clip(0, 1)
V = V + wet * .075 * env([(0, 3), (41, 3), (43, -4), (90, -4), (91, 2), (104, 0)])
# --- the clips' own sound ---
S = np.zeros((N, 2)); C = lambda n, a=0., b=None: load(f"{J}/amb/v{n}.wav")[int(a * SR):None if b is None else int(b * SR)]
add(S, C("01", .05, 5.0), .25, 4, 1.0, 1.0); add(S, C("02"), 4.6, 10, .8, .8); add(S, C("03"), 9.95, 6, .25, .4); add(S, C("04"), 14.95, 12, .2, .5); add(S, C("05"), 19.95, 3, .4, .25); add(S, C("01", 1.5, 4.9), 24.9, 2, .5, .8)
add(S, C("08"), 41.15, -9, .3, .7); add(S, C("10"), 46.9, 2, .6, .8); add(S, C("11"), 50.8, 4, .6, .9); add(S, C("10"), 54.9, 1, .6, .8); add(S, C("12"), 58.8, -3, .5, .7)
add(S, C("13"), 84.0, -4, .3, .5); add(S, C("05", 0, 3.2), 89.9, 2, .4, 1.2); add(S, C("14"), 91.8, -13, .05, 1.2); add(S, C("11", .5), 96.3, 2, 1.2, 1.6); add(S, C("11", .5), 99.4, 2, 1.0, 2.5)
# --- small made sounds ---
def tick(f=2400, d=.03, seed=0):
    n = int(d * SR); t = np.arange(n) / SR; x = np.sin(2 * np.pi * f * t) * np.exp(-t * 240) + .5 * np.random.default_rng(seed).standard_normal(n) * np.exp(-t * 900); return np.stack([x, x], 1) * .3
def boom(f0=74, f1=38, d=1.6, k=3.):
    t = np.arange(int(d * SR)) / SR; f = f1 + (f0 - f1) * np.exp(-t * 14); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * k); return np.stack([x, x], 1) * .5
def paper(seed, d=.16):
    n = int(d * SR); t = np.arange(n) / SR; x = np.random.default_rng(seed).standard_normal((n, 2)) * (np.exp(-t * 34) * np.minimum(1, t / .006))[:, None]; return lp(hp(x, 500), 5200) * .28
def bell(f, d=2.4):
    t = np.arange(int(d * SR)) / SR; x = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * k) for m, a, k in ((1, 1, 2.2), (2.01, .35, 4), (3.02, .16, 7))); return np.stack([x, x * .92], 1) * .16
def rise(d=1.3):
    n = int(d * SR); t = np.arange(n) / n; x = rng.standard_normal((n, 2)); return (lp(x, 500) * (1 - t)[:, None] + lp(hp(x, 300), 2600) * t[:, None]) * (t**2.2)[:, None] * .5
F = np.zeros((N, 2))
for t, sd in ((25.95, 1),): add(F, tick(1500, .03, sd), t, -16)
for t in (31.8, 32.6, 33.55, 36.05, 37.0): add(F, tick(2900, .02, int(t)), t, -21)
for t, g in ((39.90, -5), (39.99, -11)): add(F, tick(1250, .025, int(t * 100)), t, g)
add(F, boom(66, 34, 1.5, 3.4), 39.92, -7); add(F, rise(1.5), 41.0, -20)
for i, t in enumerate((49.75, 53.7)): add(F, paper(30 + i), t, -11); add(F, boom(90, 52, .5, 11), t, -15)
for i in range(4): add(F, paper(50 + i, .11), 65.0 + i * .16, -14)
add(F, tick(1250, .025, 7), 70.38, -9); add(F, bell(1174.7), 71.4, -17)
for i in range(26):
    u = i / 25; t = 73.65 + 3.2 * (1 - (1 - u)**.55); add(F, tick(2300, .02, i), t, -25 + 3 * u)
add(F, boom(80, 40, 1.4, 3.6), 77.12, -7); add(F, bell(880), 77.12, -19); add(F, boom(80, 44, 1.2, 4.2), 81.85, -9); add(F, bell(1318.5), 81.85, -19)
# --- music ---
A, B, b0, off = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]); M = np.zeros((N, 2)); a0 = float(sys.argv[5]) if len(sys.argv) > 5 else 0.
nz = lambda x: x / (np.sqrt(np.mean(lp(x, 9000)**2)) + 1e-9) * db(-20)
a = nz(load(f"{J}/ace/out/{A}.wav"))[int(a0 * SR):]; a = a[:int((39.9 - .4) * SR)]; add(M, a, .4, 0, .8, .5)
b = nz(load(f"{J}/ace/out/{B}.wav"))
if len(sys.argv) > 7:                              # lengthen: play [0,x1) then go back to x0 (whole bars), joined under a crossfade
    x0, x1 = float(sys.argv[6]), float(sys.argv[7]); c = int(.18 * SR); i0, i1 = int(x0 * SR), int(x1 * SR); w = np.linspace(0, 1, c)[:, None]; b = np.concatenate([b[:i1 - c], b[i1 - c:i1] * np.sqrt(1 - w) + b[i0 - c:i0] * np.sqrt(w), b[i0:]])
add(M, b[int(off * SR):], b0, 0, .6, .5)
M *= env([(0, 2), (2, 0), (11, 0), (12, 2), (24, 2), (25.5, 1), (38.5, 0), (40.2, -2), (41, -1), (42.6, 1), (43.3, 2), (44.5, 3), (45.1, 8), (47, 5), (48, 1), (62.5, 0), (63, 1), (68, -1), (73.2, -3), (84, -2), (85, 0), (90.2, -4), (91.7, -3), (92.6, 0), (94.3, 1), (94.9, 7), (95.8, 3), (96.3, -3), (97.4, -3), (98, -5), (100.3, -5), (101.1, 2), (102.6, -5), (104, -40)])
M *= db(-9. * act)[:, None]
def lufs(x):
    sf.write(J + "/out/_t.wav", x, SR, subtype="FLOAT"); o = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", J + "/out/_t.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr; return float(o.rsplit("I:", 1)[1].split("LUFS")[0])
V *= db(-16.5 - lufs(V)); M *= db(-23. - lufs(M))
S *= db(1.5); F *= db(-4)
X = V + M + S + F; X[int(103.3 * SR):] *= np.linspace(1, 0, N - int(103.3 * SR))[:, None]
sf.write(J + "/out/pre.wav", X, SR, subtype="FLOAT")
for n, x in (("voice", V), ("music", M), ("clips", S), ("made", F)): sf.write(f"{J}/out/stem_{n}.wav", x, SR, subtype="FLOAT"); print(n, "%.1f LUFS" % lufs(x), "peak %.2f" % abs(x).max())
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", J + "/out/pre.wav", "-af", f"volume={-15.5 - lufs(X):.2f}dB,alimiter=limit=0.84:attack=4:release=80:level=0", "-ar", "48000", J + "/out/mix.wav"], check=True); m = load(J + "/out/mix.wav"); print("mix %.1f LUFS peak %.2f len %.2f" % (lufs(m), abs(m).max(), len(m) / SR))
