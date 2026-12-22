"""Small compositing kit: a 1920x804 picture window inside a 1920x1080 frame, 24 fps."""
import os, cv2, numpy as np, functools, math
from PIL import Image, ImageDraw, ImageFont
W, H, WH, TOP, FPS = 1920, 1080, 804, 138, 24
J = os.environ.get("DAWN_WORK", "work"); A = os.environ.get("DAWN_ASSETS", "assets")
cv2.setNumThreads(1)
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eio(x): x = clamp(x); return 4 * x**3 if x < .5 else 1 - (-2 * x + 2)**3 / 2
def eo(x): return 1 - (1 - clamp(x))**3
def ramp(t, a, b): return ease((t - a) / (b - a)) if b > a else float(t >= a)
def lerp(a, b, p): return a + (b - a) * p
@functools.lru_cache(maxsize=64)
def raw(path): return cv2.imread(path, cv2.IMREAD_COLOR)
@functools.lru_cache(maxsize=40)
def mips(path):
    m = [raw(path).astype(np.float32)]
    while min(m[-1].shape[:2]) > 140: m.append(cv2.resize(m[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
    return m
def clip(name, f, n=None):
    """frame f (float, from 0) of an unpacked clip; whole frames only, so nothing ghosts"""
    return raw(f"{J}/fr/{name}/{int(clamp(round(f), 0, (n or COUNT[name]) - 1)) + 1:04d}.jpg").astype(np.float32)
COUNT = {d: len(os.listdir(f"{J}/fr/{d}")) for d in os.listdir(J + "/fr")} if os.path.isdir(J + "/fr") else {}
def view(im, cx, cy, w, out=(W, WH), interp=cv2.INTER_CUBIC):
    """crop of width w centred on (cx, cy), resampled to the window with sub-pixel accuracy"""
    s = out[0] / w; M = np.float32([[s, 0, out[0] / 2 - cx * s], [0, s, out[1] / 2 - cy * s]])
    return np.clip(cv2.warpAffine(im, M, out, flags=interp if s > .75 else cv2.INTER_AREA if False else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT), 0, 255)
def black(): return np.zeros((WH, W, 3), np.float32)
def rrmask(w, h, r, blur=1.0):
    m = np.zeros((h, w), np.float32); r = int(r)
    if r <= 0: m[:] = 1; return m
    cv2.rectangle(m, (r, 0), (w - r - 1, h - 1), 1, -1); cv2.rectangle(m, (0, r), (w - 1, h - r - 1), 1, -1)
    for x, y in ((r, r), (w - r - 1, r), (r, h - r - 1), (w - r - 1, h - r - 1)): cv2.circle(m, (x, y), r, 1, -1, cv2.LINE_AA)
    return m
def put(cv, path, x, y, w, h, a=1., radius=0, src=None, shadow=0.):
    """draw a picture into rect (x,y,w,h), floats allowed"""
    if a <= 0 or w < 2: return cv
    m = mips(path) if src is None else [src]
    k = 0
    while k + 1 < len(m) and m[k + 1].shape[1] >= w: k += 1
    im = m[k]; ih, iw = im.shape[:2]; M = np.float32([[w / iw, 0, x], [0, h / ih, y]])
    x0, y0, x1, y1 = max(0, int(x) - 1), max(0, int(y) - 1), min(W, int(math.ceil(x + w)) + 1), min(cv.shape[0], int(math.ceil(y + h)) + 1)
    if x1 <= x0 or y1 <= y0: return cv
    if shadow:
        s = np.zeros(cv.shape[:2], np.float32); cv2.rectangle(s, (int(x), int(y + h * .03)), (int(x + w), int(y + h * 1.03)), 1, -1)
        s = cv2.GaussianBlur(cv2.resize(s, None, fx=.25, fy=.25), (0, 0), max(2, w * .012)); s = cv2.resize(s, (cv.shape[1], cv.shape[0])); cv *= (1 - shadow * a * s[..., None])
    M2 = M.copy(); M2[0, 2] -= x0; M2[1, 2] -= y0; sz = (x1 - x0, y1 - y0)
    g = np.clip(cv2.warpAffine(im, M2, sz, flags=cv2.INTER_LINEAR if w < iw * .95 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0, 255)
    mk = cv2.warpAffine(rrmask(iw, ih, radius * iw / w), M2, sz, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)[..., None] * a
    cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - mk) + g * mk; return cv
SERIF, SANS = os.environ.get("DAWN_FONTS", "fonts") + "/NotoSerifSC[wght].ttf", os.environ.get("DAWN_FONTS", "fonts") + "/NotoSansSC[wght].ttf"
@functools.lru_cache(maxsize=32)
def font(path, size, wg):
    f = ImageFont.truetype(path, size); f.set_variation_by_axes([wg]); return f
@functools.lru_cache(maxsize=400)
def text(s, size, wg=500, serif=True, track=0.):
    """alpha mask of one line; track = extra space between characters in em"""
    f = font(SERIF if serif else SANS, size, wg); xs = []; x = 0.
    for i, c in enumerate(s): xs.append(x); x += f.getlength(c) + track * size
    im = Image.new("L", (int(x) + size, int(size * 1.7))); d = ImageDraw.Draw(im)
    for c, x0 in zip(s, xs): d.text((size * .3 + x0, size * .15), c, 255, font=f)
    return np.asarray(im, np.float32) / 255., x - track * size
def write(cv, s, cx, cy, size, a=1., wg=500, serif=True, track=0., color=(236, 240, 244), anchor="c", glow=0.):
    if a <= 0: return cv
    m, w = text(s, size, wg, serif, track); h, mw = m.shape; x = cx - w / 2 - size * .3 if anchor == "c" else cx - size * .3 if anchor == "l" else cx - w - size * .3; y = cy - h * .5
    M = np.float32([[1, 0, x - math.floor(x)], [0, 1, y - math.floor(y)]]); m = cv2.warpAffine(m, M, (mw + 1, h + 1)); x, y = math.floor(x), math.floor(y)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + mw + 1), min(cv.shape[0], y + h + 1)
    if x1 <= x0 or y1 <= y0: return cv
    m = m[y0 - y:y1 - y, x0 - x:x1 - x, None] * a
    if glow:
        g = np.zeros(cv.shape[:2], np.float32); g[y0:y1, x0:x1] = m[..., 0]; g = cv2.resize(cv2.GaussianBlur(cv2.resize(g, None, fx=.25, fy=.25), (0, 0), size * .12), (cv.shape[1], cv.shape[0])); cv += g[..., None] * glow * np.float32(color)
    cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - m) + np.float32(color) * m; return cv
_v = None
def vignette(cv, k):
    global _v
    if _v is None:
        y, x = np.mgrid[0:WH, 0:W].astype(np.float32); _v = np.clip(((x / W - .5)**2 * 1.5 + (y / WH - .5)**2 * 1.1), 0, 1)[..., None]
    cv *= 1 - k * _v; return cv
_g = None
def grain(cv, f, k):
    global _g
    if _g is None:
        r = np.random.default_rng(5); _g = [cv2.GaussianBlur(r.normal(0, 1, (WH + 64, W + 64)).astype(np.float32), (0, 0), .75) * 1.9 for _ in range(6)]
    r = np.random.default_rng(f); a, b = r.integers(0, 64, 2); g = _g[f % 6][a:a + WH, b:b + W, None]; l = cv.mean(2, keepdims=True) / 255
    cv += g * k * (0.55 + 1.8 * l * (1 - l)); return cv
def dust(cv, t, n=70, k=1., col=(200, 190, 170), seed=3, light=None):
    r = np.random.default_rng(seed); o = np.zeros((WH // 2, W // 2), np.float32)
    for i in range(n):
        x, y, z, p, v = r.random(5); px = (x + t * (.006 + .012 * v) + .01 * math.sin(t * .5 + p * 9)) % 1; py = (y - t * (.004 + .01 * p) + .012 * math.sin(t * .4 + x * 9)) % 1
        b = .25 + .75 * max(0, math.sin(t * (.4 + v) + p * 20)); cv2.circle(o, (int(px * W * 4), int(py * WH * 4)), int((.6 + 2.4 * z**3) * 8), b * (1 - .6 * z), -1, cv2.LINE_AA, 3)
    o = cv2.GaussianBlur(o, (0, 0), 1.1); o = cv2.resize(o, (W, WH)); o = o if light is None else o * light
    cv += o[..., None] * np.float32(col) * k * .55; return cv
def perspective(im, quad, out=(W, WH)):
    h, w = im.shape[:2]; P = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32(quad))
    g = cv2.warpPerspective(im, P, out, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); m = cv2.warpPerspective(np.ones((h, w), np.float32), P, out, flags=cv2.INTER_LINEAR)
    return np.clip(g, 0, 255), m[..., None]
