"""render.py — the film 《天亮》, frame by frame. render.py part K N | render.py still t1 t2 … | render.py sheet"""
import sys, subprocess, json
from lib import *
LINES = [(t, t + b - a, c) for s, a, b, t, c in json.load(open(J + "/lines.json", encoding="utf-8"))]
END = 104.0
AIS, UIL, OUT, LAP = "情景画面由 AI 生成", "OPC Seller 真实操作录屏 · 等待已剪掉", "OPC Seller 实际出图", "情景画面由 AI 生成 · 屏幕里是 OPC Seller 真实操作录屏"
def seq(name, t, y0, y1, dur, w0=1920, w1=1920, cx=960, f0=0, rate=24.):
    p = clamp(t / dur); f = f0 + t * rate; im = clip(name, f); w = lerp(w0, w1, p); h = w * WH / W
    return view(im, cx, lerp(y0, y1, ease(p)) + WH / 2, w)
# ---------- act 1 ----------
def s1(t): return seq("v01", t - .25, 168, 236, 5.05) * lerp(.34, 1., ramp(t, 0, 1.3))
def s2(t): return seq("v02b", t, 150, 162, 4.65, 1920, 1836)
def s3(t): return seq("v03", t, 150, 105, 5.)
def s4(t): return seq("v04", t, 200, 200, 5.)
def s5(t): return seq("v05", t, 150, 270, 4.9) * (1 - ramp(t, 4.75, 5.0))
# ---------- act 2: the real product, seen from inside the warehouse ----------
QUAD = np.float32([[497, 521], [1334, 518], [1354, 1045], [496, 1063]])          # the laptop screen in k06b (2560 px wide)
def s6(t):
    p = eio((t - .9) / 3.75); W0, W1 = 2240., 382.; w = W0 * (W1 / W0)**p; q = (w - W1) / (W0 - W1)
    cx, cy = lerp(690., 1235., q), lerp(664., 800., q); drift = 1 - .012 * t; w *= drift; s = W / w
    cv = view(raw(J + "/kf/k06b.png").astype(np.float32), cx, cy, w)
    if s > 1.6: cv = cv2.GaussianBlur(cv, (0, 0), min(9, (s - 1.6) * 2.2))
    wake = ramp(t, .55, 1.35); cv *= lerp(1., .72, wake); cv = dust(cv, t, 60, .8 * q, (210, 190, 160))
    ui = clip("u1", (t - 2.2) * 24).astype(np.float32); hl = ramp(t, 4.3, 4.9)
    if hl > 0:
        m = np.zeros(ui.shape[:2], np.float32); cv2.rectangle(m, (40, 224), (398, 408), 1, -1); m = cv2.GaussianBlur(m, (0, 0), 9)[..., None]; ui = ui * (1 - hl * .62 * (1 - m)) * (1 + .1 * hl * m)
    sc = W / (900 * drift); flat = np.float32([[0, -128], [1966, -128], [1966, 1040], [0, 1040]]) * sc + np.float32([W / 2 - 450 * sc, WH / 2 - 188.5 * sc])
    quad = (QUAD - [cx, cy]) * s + [W / 2, WH / 2]; quad = quad + (flat - quad) * ease((p - .45) / .55)
    im, m = perspective(ui, quad); white = np.full_like(im, 236.) if wake < 1 else im; g = im * 1.04 * wake + white * (1 - wake); m = cv2.GaussianBlur(m, (0, 0), 1.0)[..., None]
    return cv * (1 - m) + np.clip(g, 0, 255) * m
def spot(im, rects, k=.6):
    """darken everything but the given rows: rects = [(x0,y0,x1,y1,strength)]"""
    m = np.zeros(im.shape[:2], np.float32); tot = max([r[4] for r in rects] + [0])
    for x0, y0, x1, y1, a in rects:
        o = np.zeros_like(m); cv2.rectangle(o, (int(x0), int(y0)), (int(x1), int(y1)), 1., -1); m = np.maximum(m, o * a)
    m = cv2.GaussianBlur(m, (0, 0), 10)[..., None]; return im * (1 - k * tot * (1 - np.clip(m / max(tot, .01), 0, 1))) * (1 + .12 * m)
def crisp(im, k=.9): return np.clip(im + (im - cv2.GaussianBlur(im, (0, 0), 1.6)) * k, 0, 255)
@functools.lru_cache(maxsize=8)
def dream(path, x, y, w):
    """a soft, out-of-focus memory of a picture, brighter to the right, so the words stay readable on the left"""
    im = mips(path)[0]; h = im.shape[0] * w / im.shape[1]; g = black(); put(g, path, x, y, w, h); g = cv2.resize(cv2.GaussianBlur(cv2.resize(g, None, fx=.25, fy=.25), (0, 0), 5), (W, WH))
    X = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]; Y = np.linspace(-1, 1, WH, dtype=np.float32)[:, None, None]; return g * np.clip((X - .1) / .75, 0, 1)**1.3 * (1 - .55 * Y**2)
def page(im, cx, cy, w, t, dreams):
    cv = crisp(view(im, cx, cy, w)); yaw = .030 - .004 * t; q = np.float32([[-6, -24], [W * (1 - yaw * .4), WH * yaw], [W * (1 - yaw * .4), WH * (1 - yaw)], [-6, WH + 24]]); cv, m = perspective(cv, q); cv *= cv2.GaussianBlur(m, (0, 0), 6)[..., None]
    for path, x, y, dw, a in dreams:
        if a > 0: cv = cv + dream(path, x, y, dw) * .55 * a * (1 - cv / 340)
    return cv
def s8(t):
    k = .5
    if t < 1.9:
        im = spot(raw(J + "/ui/p1.png").astype(np.float32), [(975, 1000, 1850, 1046, ramp(t, .25, .55) * (1 - .45 * ramp(t, 1.0, 1.3))), (975, 1056, 2050, 1136, ramp(t, 1.0, 1.3))], k); return page(im, 1500, 1075, 1124 - 14 * t, t, [(J + "/kf/k10.png", 40, -190, 1900, ramp(t, 1.0, 1.9))])
    if t < 3.6:
        x = ramp(t, 2.0, 2.7); im = spot(raw(J + "/ui/p2.png").astype(np.float32), [(975, 250, 2050, 332, .4), (975, 530, 2050, 612, ramp(t, 2.0, 2.3))], k); return page(im, 1500, 487, 1124 - 14 * (t - 1.9), t, [(J + "/kf/k10.png", 40, -190, 1900, 1 - x), (J + "/ui/a03.png", -30, 0, 1990, x)])
    x = ramp(t, 5.5, 6.1); im = spot(raw(J + "/ui/p3.png").astype(np.float32), [(1000, 680, 2046, 722, ramp(t, 4.65, 4.9) * (1 - .45 * ramp(t, 5.45, 5.7))), (1000, 868, 2046, 980, ramp(t, 5.45, 5.7))], k)
    return page(im, 1518, 852, 1060 - 12 * (t - 3.6), t, [(A + "/aplus_01_desktop.jpg", -60, 0, 1990, max(.5 * ramp(t, 3.7, 4.6), ramp(t, 4.5, 5.5)))])
def s9(t):
    k = 1.95; u = t - k
    im = raw(J + "/ui/p2.png")[152:1320, 86:886].astype(np.float32) if u < 0 else clip("u4", min(20 + u * 24, 35)); p = eio(t / 2.4); w = lerp(800., 772., p); cv = crisp(view(im, 398, lerp(988, 1003, p), w))
    if u > 0:
        r = u / .55; o = np.zeros((WH, W), np.float32); cv2.circle(o, (960, int((1052 - lerp(988, 1003, p)) * W / w + WH / 2)), int(60 + 1100 * eo(r)), 1., 26, cv2.LINE_AA); o = cv2.GaussianBlur(o, (0, 0), 14)[..., None]; cv += o * np.float32([96, 210, 90]) * .5 * max(0, 1 - r)
    return cv * (1 - ramp(t, 2.42, 2.6))
# ---------- act 3: dawn ----------
def s10(t): return seq("v08", t, 190, 214, 6.) * ramp(t, 0, .5)
def landing(t, live, name, f_hi, sq, still, rate=24., oy=190):
    """a living shot runs backwards and comes to rest exactly on the real picture OPC Seller made; sq = that picture's place in the shot (x, y, w, h)"""
    n = f_hi / rate; f = max(0., f_hi - t * rate); z = eio((t - n + .55) / 1.15); x, y, w, h = sq; S = min(748 / h, 1836 / w)
    vw = lerp(1920., W / S, z); cx, cy = lerp(960., x + w / 2, z), lerp(oy + WH / 2, y + h / 2, z); cv = view(clip(name, f), cx, cy, vw)
    full = cv; s = W / vw; X, Y = (x - cx) * s + W / 2, (y - cy) * s + WH / 2
    q = ramp(z, .02, .5); m = np.zeros((WH, W), np.float32); m[max(0, round(Y)):max(0, round(Y + h * s)), max(0, round(X)):round(X + w * s)] = 1; m = m[..., None]
    soft = full if q <= 0 else cv2.resize(cv2.GaussianBlur(cv2.resize(full, None, fx=.25, fy=.25), (0, 0), .1 + 11 * q), (W, WH))
    m = m if q <= 0 else np.maximum(m, 0); cv = full * m + (full * (1 - q) + soft * q) * (1 - m) * lerp(1., .24, q); return put(cv, still, X, Y, w * s, h * s, ramp(t, n - .25, n + .12), 0, shadow=.55 * q), ramp(t, n - .1, n + .2)
def s11(t): return landing(t, 1, "v10", 62, (429.1, 12.4, 1064.3, 1064.3), A + "/main_04_livingroom.jpg")
def s12(t): return landing(t, 1, "v11", 62, (196.4, -47.2, 1118.8, 1118.8), A + "/main_06_scale.jpg", oy=170)
def s13(t):
    """the living bedroom runs back to its first frame, which is the real A+ picture; then the camera draws back over the whole of it"""
    n = 62 / 24; z = eio((t - n + .08) / 1.15); w = lerp(1996., 2330., z); cx, cy = lerp(2204. - 998, 1103.6, z), lerp(945. - 1996 * WH / W / 2, 473., z); r = ramp(t, n - .16, n + .02)
    cv = view(clip("v15", max(0., 62 - t * 24)), cx, cy, w) if r < 1 else 0.
    if r > 0: K = 1.1661; cv = cv * (1 - r) + view(raw(J + "/ui/a03.png").astype(np.float32), (cx + 69.97) / K, (cy + 7.83) / K, w / K) * r
    return cv, ramp(t, n - .1, n + .15)
def s14(t): return seq("v12", t, 130, 170, 4.05)
SET = [A + "/main_01_white.jpg", A + "/main_02_twoinone.jpg", J + "/ui/before3.png", A + "/main_04_livingroom.jpg", A + "/main_05_material.jpg", A + "/main_06_scale.jpg", A + "/main_07_twouses.jpg"]
APL = [A + "/aplus_01_desktop.jpg", A + "/aplus_01_mobile.jpg", A + "/aplus_03_desktop.jpg", A + "/aplus_03_mobile.jpg"]
def wall(cam, a2=lambda i: 1., dim=1.):
    """seven main pictures over the A+ set; cam = (cx, cy, scale)"""
    cv = np.full((WH, W, 3), np.float32([20, 24, 28])[None, None]); cx, cy, s = cam; T = lambda x, y: ((x - cx) * s + W / 2, (y - cy) * s + WH / 2)
    for i, p in enumerate(SET): x, y = T(94 + i * 250, 166); put(cv, p, x, y, 232 * s, 232 * s, 1., 3 * s, shadow=.5)
    x = 95.5
    for i, p in enumerate(APL):
        w = 541.7 if "desktop" in p else 296.; X, Y = T(x, 416 + 26 * (1 - a2(i))); put(cv, p, X, Y, w * s, 222 * s, a2(i), 3 * s, shadow=.5 * a2(i)); x += w + 18
    return cv * dim
def s15(t):
    p = eio(t / 2.3); E = 1.085; s = 3.25 * (E / 3.25)**p; q = (1 / s - 1 / 3.25) / (1 / E - 1 / 3.25); s *= 1 - .006 * max(0, t - 2.3)
    return wall((lerp(94 + 4 * 250 + 116, 960, q), lerp(282, 402, q), s), lambda i: ease((t - 1.95 - i * .16) / .5))
# ---------- act 4: one picture redrawn; time; money ----------
def s16(t):
    if t < 1.95:
        im = spot(clip("u5", 30), [(86, 86, 560, 730, ramp(t, .2, .5)), (600, 190, 1540, 440, ramp(t, .8, 1.1))], .5); return view(im, 805, 400, 1610 - 60 * t)
    u = t - 1.95; im = clip("u6", u * 24) if u < 1.0 else clip("u3", (u - 1) * 24); z = eio((u - 1.25) / 1.5); cv = view(im, lerp(705, 706, z), lerp(480, 492, z), lerp(1400., 1010., z))
    if u >= 1.: cv *= 1 + .22 * max(0, 1 - (u - 1) / .4)
    return cv
def back(name, t, rate, k):
    """the living rooms, out of focus, still moving, as the ground for the figures"""
    x = clip(name, t * rate); g = cv2.GaussianBlur(cv2.resize(x, (480, 270), interpolation=cv2.INTER_AREA), (0, 0), 6.5); g = view(g, 240, 128, 440 - 2 * t, interp=cv2.INTER_LINEAR); l = g.mean(2, keepdims=True); return (g * .95 + l * .05) * k
CREAM = (222, 242, 254)
def row(cv, parts, y, a, gap=16):
    """big figures and small units on one baseline, centred as a whole"""
    ws = [text(s, z, w)[1] for s, z, w in parts]; x = W / 2 - (sum(ws) + gap * (len(ws) - 1)) / 2
    for (s, z, w), v in zip(parts, ws): write(cv, s, x, y + (0 if z > 100 else 60), z, a, w, color=CREAM, anchor="l", glow=.3 if z > 100 else .1); x += v + gap
    return cv
def s17(t):
    cv = dust(back("v10", t, 15, .40), t, 50, .6, (170, 205, 235)); n = eo((t - .2) / 3.3); T = 398 * n; m, s = (6, 38) if t > 3.5 else (int(T // 60), int(T % 60)); z = int(258 * (1 + .03 * max(0, 1 - abs(t - 3.75) / .25)))
    row(cv, [(f"{m}", z, 700), ("分", 84, 500), (f"{s:02d}", z, 700), ("秒", 84, 500)], 372, ramp(t, .1, .7))
    return write(cv, "实测。从第一张图出来算起，不含前面填资料、出方案的时间", 960, 590, 30, ramp(t, 3.6, 4.2), 400, serif=False, track=.05, color=(206, 214, 220))
def s18(t):
    cv = dust(back("v11", t + 1, 13, .46), t + 6, 50, .6, (170, 205, 235)); a = ramp(t, 2.35, 2.75)
    write(cv, "7 张主图、一整套 A+、1 次重画", 960, 206, 42, ramp(t, .15, .7), 500, track=.08, color=(224, 234, 240)); row(cv, [("约", 84, 500), ("21.5", 258, 700), ("元", 84, 500)], 372, a, 26)
    return write(cv, "按 2000 元月套餐折算，只算出图", 960, 590, 30, ramp(t, 2.8, 3.3), 400, serif=False, track=.05, color=(206, 214, 220))
# ---------- act 5 ----------
def s19(t): return seq("v13", t, 200, 276, 6.)
def lit(f):
    """lamps that have come on stay on: running maximum of the frames so far, fading into the shot's own last look"""
    b = clip("v14", f); k = 1 - ramp(f, 48, 76)
    if k <= 0 or f < 12: return b
    acc = b.copy()
    for g in range(14, int(f), 3): np.maximum(acc, clip("v14", g) * (1 - .25 * ramp(f - g, 10, 60)), out=acc)
    return acc * k + b * (1 - k)
def s20(t):
    f = max(0., (t - 1.75) * 24); cv = view(lit(f), 960, 104 + WH / 2, lerp(1920, 1900, ease(t / 9))); return dust(cv, t, 40, .7 * (1 - ramp(t, 2.5, 4)), (210, 190, 160)) * ramp(t, 0, .4)
def s21(t):
    cv = s20(t + 5.75); k = ramp(t, 0, 1.0); b = cv2.resize(cv2.GaussianBlur(cv2.resize(cv, None, fx=.25, fy=.25), (0, 0), .1 + 2.6 * k), (W, WH)); cv = cv * (1 - k) + b * k; Y = np.linspace(-1, 1, WH, dtype=np.float32)[:, None, None]; X = np.linspace(-1, 1, W, dtype=np.float32)[None, :, None]; cv *= 1 - k * (.42 + .34 * np.exp(-(X / .5)**2 - (Y / .75)**2))
    a = ramp(t, .35, 1.0); write(cv, "OPC Seller", 960, 262, 58, a, 600, serif=False, track=.06, color=(236, 242, 246))
    b = ramp(t, 2.1, 2.9); write(cv, "上新，不再等图", 960, 392, 118, b, 700, track=.08, color=(222, 240, 252), glow=.4)
    c = ramp(t, 4.0, 4.7); write(cv, "拿你正在等图的那一款，自己跑一遍", 960, 530, 36, c, 400, track=.12, color=(206, 216, 224)); write(cv, "opcseller.com", 960, 606, 36, c, 600, serif=False, track=.05, color=(140, 226, 130))
    return cv * (1 - ramp(t, 7.4, 8.0))
SHOTS = [(0, s1, AIS), (5.3, s2, AIS), (9.95, s3, AIS), (14.95, s4, AIS), (19.95, s5, AIS), (24.95, None, ""), (25.2, s6, LAP), (31.45, s8, UIL), (37.95, s9, UIL), (40.6, None, ""), (41.15, s10, AIS), (47.15, s11, 0), (51.1, s12, 0), (55.05, s13, 0), (59.0, s14, AIS),
         (63.0, s15, OUT + " · 7 张主图 + 一整套 A+"), (68.45, s16, UIL), (73.4, s17, ""), (79.35, s18, ""), (84.0, s19, AIS), (90.05, s20, AIS), (95.8, s21, AIS)]
def frame(n):
    t = n / FPS + 1e-6; i = max(k for k, s in enumerate(SHOTS) if s[0] <= t); t0, fn, lab = SHOTS[i]; cv = black() if fn is None else fn(t - t0); lab2 = 0.
    if isinstance(cv, tuple): cv, lab2 = cv
    ui = fn in (s6, s8, s9, s16); cv = vignette(cv, .7 if ui else .3 if fn in (s11, s12, s13, s14, s15, s19) else .5); cv = grain(cv, n, 2.6 if not ui else 1.4)
    F = np.zeros((H, W, 3), np.float32); F[TOP:TOP + WH] = np.clip(cv, 0, 255); k = 0. if fn is None else min(1., (t - t0) / .4) if i and SHOTS[i - 1][2] != lab else 1.
    if fn is s1: k = ramp(t, 1.2, 2.2)
    if fn is s21: k = 1 - ramp(t - t0, 7.2, 7.8)
    if lab == 0: write(F, AIS, 64, 72, 23, 1 - ramp(lab2, 0, .5), 400, serif=False, track=.06, color=(128, 132, 136), anchor="l"); write(F, OUT, 64, 72, 23, ramp(lab2, .5, 1), 500, serif=False, track=.06, color=(140, 214, 132), anchor="l")
    elif lab: write(F, lab, 64, 72, 23, k, 400, serif=False, track=.06, color=(128, 132, 136), anchor="l")
    for q, (a, b, c) in enumerate(LINES):
        e = min(b + .25, LINES[q + 1][0] - .10 if q + 1 < len(LINES) else 1e9)
        if a - .08 <= t < e and t < 96: write(F, c.rstrip("。，"), 960, 1010, 42, ramp(t, a - .08, a + .06) * (1 - ramp(t, e - .14, e)), 500, track=.06, color=(228, 234, 238))
    return np.clip(F + .5, 0, 255).astype(np.uint8)
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "still":
        for t in sys.argv[2:]: cv2.imwrite(f"{J}/st/{float(t):06.2f}.jpg", frame(int(float(t) * FPS)), [1, 93])
    elif c == "part":
        k, N = int(sys.argv[2]), int(sys.argv[3]); tot = int(END * FPS); a, b = tot * k // N, tot * (k + 1) // N
        p = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", "-threads", "1", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-vf", "scale=out_color_matrix=bt709:out_range=tv", f"{J}/out/p{k:02d}.mp4"], stdin=subprocess.PIPE)
        for n in range(a, b): p.stdin.write(frame(n).tobytes())
        p.stdin.close(); p.wait(); print(k, a, b, flush=True)
