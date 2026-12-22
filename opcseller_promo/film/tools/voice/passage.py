"""Cut connected narration passages into film lines without trimming the breaths between them.

Each passage is one continuous take. Whisper gives rough character times; every line and phrase boundary is
then moved to the quietest spot near it. The slices keep everything between two boundaries, so the room tone
and breaths stay; only the pauses can be lengthened (never the speech changed).

Usage: passage.py script.json whisper_dir takes_prefix out_dir ref.wav
Writes out_dir/line_<shot>.wav and out_dir/passages.json (speech onset inside each slice, phrase times).
"""
import difflib, json, os, re, sys
import numpy as np, soundfile as sf
from transformers import pipeline
script, whisper, prefix, out, ref = sys.argv[1:6]
CAP = float(sys.argv[6]) if len(sys.argv) > 6 else 9.0        # longest pause kept

def tighten(w, sr, cap):
    """Shorten pauses above `cap` by taking out their quietest stretch; the words and breaths are untouched."""
    h = int(0.01 * sr); n = len(w) // h
    e = np.array([np.sqrt(np.mean(w[k * h:(k + 1) * h] ** 2) + 1e-12) for k in range(n)]); q = np.convolve(e, np.ones(3) / 3, "same") < 10 ** (-38 / 20)
    on = np.where(~q)[0]; drop, k = [], on[0]
    while k < on[-1]:
        if q[k]:
            m = k
            while q[m]: m += 1
            cut = (m - k) - int(cap * 100)
            if cut > 2:
                c = np.convolve(e[k + 4:m - 4], np.ones(cut), "valid") if m - k - 8 >= cut else None
                a = k + 4 + int(np.argmin(c)) if c is not None else k + 4
                drop.append((a, a + cut))
            k = m
        else: k += 1
    f = int(0.012 * sr); parts, last = [], 0
    for a, b in drop: parts.append(w[last:a * h]); last = b * h
    parts.append(w[last:]); y = parts[0]
    for x in parts[1:]:
        r = np.linspace(0, 1, f); y = np.concatenate([y[:-f], y[-f:] * (1 - r) + x[:f] * r, x[f:]])
    return y, len(drop)

DIG = dict(zip("0123456789", "零一二三四五六七八九"))
norm = lambda s: "".join(DIG.get(ch, ch) for ch in re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", s)).lower()
loud = lambda x: float(np.sqrt(np.mean(x[np.abs(x) > 10 ** (-36 / 20)] ** 2)))
r, _ = sf.read(ref, dtype="float32"); level = loud(r if r.ndim == 1 else r.mean(axis=1))
asr = None
import librosa, hashlib
def listen(w, sr):
    """Character times from Whisper; kept beside the takes so a second run does not listen again."""
    global asr
    x = librosa.resample(w, orig_sr=sr, target_sr=16000) if sr != 16000 else w
    key = f"{out}/asr_{hashlib.md5(x.tobytes()).hexdigest()[:12]}.json"
    if os.path.exists(key): return json.load(open(key, encoding="utf-8"))
    asr = asr or pipeline("automatic-speech-recognition", model=whisper, device="cpu")
    res = asr({"array": x, "sampling_rate": 16000}, return_timestamps="word", generate_kwargs={"language": "zh", "task": "transcribe"})
    json.dump(res, open(key, "w", encoding="utf-8"), ensure_ascii=False); return res
spec = json.load(open(script, encoding="utf-8")); result = {}
for name, lines in spec["passages"].items():
    if not os.path.exists(f"{prefix}{name}.wav"): continue
    where = f"{out}/{name if name[0] == 'h' else 'body'}"; os.makedirs(where, exist_ok=True)
    w, sr = sf.read(f"{prefix}{name}.wav", dtype="float32")
    w = w if w.ndim == 1 else w.mean(axis=1); w = w * (level / loud(w)); w, cuts_ = tighten(w, sr, CAP); T = len(w) / sr
    res = listen(w, sr)
    heard, at = "", []
    for ch in res["chunks"]:
        t = norm(ch["text"]); a, b = ch["timestamp"]; b = b or T
        for k in range(len(t)): heard += t[k]; at.append(a + (b - a) * k / len(t))
    units = [(ln["shot"], q, norm(p[1])) for ln in lines for q, p in enumerate(ln["phrases"])]
    said = "".join(u[2] for u in units); pos = np.full(len(said), np.nan)
    for i, j, n in difflib.SequenceMatcher(None, said, heard, autojunk=False).get_matching_blocks():
        for k in range(n): pos[i + k] = at[j + k]
    ok = ~np.isnan(pos); pos = np.interp(np.arange(len(said)), np.where(ok)[0], pos[ok])
    hop = int(0.01 * sr); n = len(w) // hop
    env = np.array([np.sqrt(np.mean(w[k * hop:(k + 1) * hop] ** 2) + 1e-12) for k in range(n)])
    env = np.convolve(env, np.ones(3) / 3, "same"); quiet = env < 10 ** (-36 / 20)
    talk = np.where(~quiet)[0]; first, last = talk[0] * 0.01, (talk[-1] + 1) * 0.01
    runs, k = [], 0
    while k < n:
        if quiet[k]:
            m = k
            while m < n and quiet[m]: m += 1
            if m - k >= 5: runs.append((k * 0.01, m * 0.01))
            k = m
        else: k += 1
    bounds, i = [], 0
    for u in units[:-1]:
        i += len(u[2]); est = pos[i]
        near = [q for q in runs if q[0] - 0.45 <= est <= q[1] + 0.45 and q[0] > first + 0.1 and q[1] < last - 0.1]
        best = max(near, key=lambda q: (q[1] - q[0]) - 0.5 * abs(q[1] - est)) if near else None
        bounds.append((best[0], best[1], "pause") if best else (est - 0.03, est, "estimate"))
    edges = [(0.0, first)] + [b[:2] for b in bounds] + [(last, T)]
    print(f"{name} {T:.2f}s match {ok.mean():.0%}  heard: {res['text']}")
    q = 0
    for li, ln in enumerate(lines):
        m = len(ln["phrases"]); a = edges[q][1]; e = edges[q + m][0]
        # the slice runs from the quietest spot before the line to the quietest spot after it
        def calm(edge, side):
            lo = min(int(edge[0] * 100), n - 1); hi = max(int(edge[1] * 100), lo + 1)
            return (lo + int(np.argmin(env[lo:hi]))) * 0.01 if side else edge[0]
        s0 = max(0.0, a - 0.35) if li == 0 else calm(edges[q], 1)
        s1 = min(T, e + 0.30) if li == len(lines) - 1 else calm(edges[q + m], 1)
        seg = w[int(s0 * sr):int(s1 * sr)].copy(); f = int(0.008 * sr)
        seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
        sf.write(f"{where}/line_{ln['shot']}.wav", seg, sr)
        ph = [{"text": p[0], "rel_start": round(edges[q + k][1] - a, 2),
               "rel_end": round((edges[q + k + 1][0] - a) + (0.05 if k + 1 < m else 0.2), 2)} for k, p in enumerate(ln["phrases"])]
        how = [bounds[q + k][2] for k in range(m) if q + k < len(bounds)]
        gap = edges[q + m][1] - edges[q + m][0] if li + 1 < len(lines) else None
        result.setdefault(where, {})[ln["shot"]] = {"onset": round(a - s0, 3), "speech_dur": round(e - a, 2), "gap_after": gap and round(gap, 2),
                              "slice": round(s1 - s0, 3), "phrases": ph}
        print(f"  {ln['shot']:>3} speech {a:6.2f}-{e:6.2f} ({e - a:.2f}s) gap {gap if gap is None else round(gap, 2)} {how} " +
              " ".join(f"{p['rel_start']}" for p in ph))
        q += m
for where, r_ in result.items(): json.dump(r_, open(f"{where}/passages.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
