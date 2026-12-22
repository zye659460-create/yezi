#!/usr/bin/env python3
"""build_scene.py — lay the OPC Seller film out on the timed beats (v2: the real screen is the hero).

beat_board.py supplies the narration and the transitions. Shot lengths come
from timing_lock.json, so a change of narration never moves a shot's start or
end. This script puts the real layout on those shots: pieces of the screen
recording inside a window card, product images, figures, captions. It writes
a scene.v1 file for one aspect; run it once for 9:16 and once for 16:9.

Screen recording. clips.json lists every piece of the recording that is used
(source in/out, crop, speed). A clip layer here adds a `view`: keyframes
[t, x, y, w] in seconds from the clip's start and in pixels of the original
recording, which tools/compile.py turns into slow moves inside the card.
`marks` are highlight boxes pinned to a place in the recording. Every view is
checked against the clip's crop, so the card can never show what the crop
left out (browser bar, account, the image-model field).

Every figure on screen comes from FACTS below. Each entry says where it was
checked, so a figure cannot reach the picture without a source.

Usage:
  build_scene.py --beats-scene film/beats_scene.json --lock film/timing_lock.json --aspect 9:16 --out film/scene.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cjk_run import HAN, split_cues, words  # noqa: E402

FILM = Path(__file__).resolve().parents[1]
CLIPS = json.loads((FILM / "clips.json").read_text(encoding="utf-8"))["clips"]

FACTS = {
    # checked against data/credit_ledger_410.csv (the platform's credit ledger, 410 rows)
    "main_images": 7, "credits_main": 538, "credits_aplus": 898, "credits_redraw": 72,
    "credits_total": 1508, "span": "6 分 38 秒", "test_date": "2026-12-20",
    # ledger: the analysis task's first charge is 18:51:57, its last that evening 19:21:55 (29 min 58 s)
    "analysis_run": "约 30 分钟",
    # read off the screen recording: "V1 包含 96 个有效样本、31 个标准属性", tabs 96 / 31
    "samples": 96, "attributes": 31,
    # read off the screen recording: "生成完成 · 共 4 张图 · 3 个模块"
    "aplus_images": 4, "aplus_modules": 3,
    # the recording's address bar
    "domain": "opcseller.com",
}

CANVAS = {"9:16": (1080, 1920), "16:9": (1920, 1080)}
FPS = 30
GREEN = "#1CC460"            # sampled from the product's own buttons
PANEL = "#151716"
BUBBLE_IN = "#1F2221"
BUBBLE_OUT = "#12381F"
MAIN = [("main_01_white.jpg", "01 白底主图"), ("main_02_twoinone.jpg", "02 一物两用"),
        ("main_03_closeup.jpg", "03 猫窝特写"), ("main_04_livingroom.jpg", "04 客厅场景"),
        ("main_05_material.jpg", "05 材质细节"), ("main_06_scale.jpg", "06 居家比例"),
        ("main_07_twouses.jpg", "07 两种用法")]
CUT_TAG = "等待已剪掉"


class Canvas:
    def __init__(self, aspect: str):
        self.W, self.H = CANVAS[aspect]
        self.portrait = self.H > self.W
        self.cap_y = 1488 if self.portrait else 985
        # the window card that holds the screen recording: centre x, centre y, width, height
        self.card = (540, 902, 1000, 900) if self.portrait else (1365, 500, 1010, 790)

    def text(self, text, cx, cy, size=None, style="body", color=None, w=None, **kw):
        L = {"type": "text", "text": text, "style": style, "x": round(cx / self.W, 4), "y": round(cy / self.H, 4)}
        if size:
            L["size"] = round(size / 1080, 4)
        if color:
            L["color"] = color
        if w:
            L["w"] = round(w / self.W, 4)
        L.update(kw)
        return L

    def image(self, src, label, cx, cy, w, h, **kw):
        return {"type": "image", "src": f"assets/{src}", "label": label, "x": round(cx / self.W, 4),
                "y": round(cy / self.H, 4), "w": round(w / self.W, 4), "h": round(h / self.H, 4), **kw}

    def shape(self, cx, cy, w, h, color, radius=None, **kw):
        L = {"type": "shape", "x": round(cx / self.W, 4), "y": round(cy / self.H, 4),
             "w": round(w / self.W, 4), "h": round(h / self.H, 4), "color": color, **kw}
        if radius:
            L["radius"] = round(radius / 1080, 4)
        return L

    def counter(self, to, cx, cy, size, **kw):
        return {"type": "counter", "from": 0, "to": to, "x": round(cx / self.W, 4), "y": round(cy / self.H, 4),
                "size": round(size / 1080, 4), "style": "title", **kw}

    def clip(self, name, t_in, t_out, shot_dur, view, marks=()):
        """A piece of the screen recording in the window card, from t_in to t_out of the shot.

        A clip that ends before the shot does is followed at once by the next
        layer, which is drawn over it; its own `out` is set 0.3 s later so the
        engine's end-of-layer fade happens underneath, out of sight.
        """
        spec = CLIPS[name]
        cw, ch, cx, cy = spec["crop"]
        kx, ky, kw_, kh = self.card
        length = (spec["out"] - spec["in"]) / spec["speed"]
        if t_out - t_in > length + 1e-6:
            raise ValueError(f"{name}: on screen for {t_out - t_in:.2f}s but the clip is {length:.2f}s long")
        for t, x, y, w in view:
            h = w * kh / kw_
            if x < cx or y < cy or x + w > cx + cw or y + h > cy + ch + 0.5:
                raise ValueError(f"{name}: view {x},{y} {w}x{h:.0f} at {t}s leaves the clip's crop "
                                 f"{cw}x{ch}+{cx}+{cy}")
        hold = half_frame_early(t_out) + 0.3 if t_out < shot_dur - 1e-6 else shot_dur
        return {"type": "image", "src": f"clips/{name}.webm", "label": f"录屏 {name} · {spec['shows']}",
                "x": round(kx / self.W, 4), "y": round(ky / self.H, 4), "w": round(kw_ / self.W, 4),
                "h": round(kh / self.H, 4), "in": half_frame_early(t_in), "out": round(hold, 4), "anim": "none",
                "crop": spec["crop"], "view": [list(k) for k in view], "marks": list(marks)}


def mark(x, y, w, h, t_in, t_out, kind="box", pad=8, hard=False):
    """A highlight pinned to a rectangle of the recording; times are seconds from the clip's start.

    hard: end on the last frame without a fade, for a mark that must be gone when the view cuts away.
    """
    return {"kind": kind, "x": x, "y": y, "w": w, "h": h, "in": t_in, "out": t_out, "pad": pad, "hard": hard}


def frame(j: int) -> float:
    """The moment clip frame j starts, in seconds from the clip's start: where a view cuts to show frame j first."""
    return round(j / FPS, 4)


def half_frame_early(t: float) -> float:
    """Start a clip half a frame before the output frame it first appears on.

    Every output frame then asks the clip for the middle of one of its own
    frames, never for a boundary between two, so the picture and the view
    keyframes cannot disagree by a frame.
    """
    return round((round(t * FPS) - 0.5) / FPS, 4)


def captions(c: Canvas, vo: str, dur: float) -> list:
    """Narration as subtitles: one cue at a time, timed in proportion to its length."""
    cues = split_cues(vo)
    total = sum(words(q) for q in cues) or 1.0
    lead, tail = 0.15, 0.25
    span = dur - lead - tail
    out, t = [], lead
    for q in cues:
        d = span * words(q) / total
        out.append(c.text(q, c.W / 2, c.cap_y, size=46, style="caption", box=True, fixed=True, anim="none",
                          **{"in": round(t, 3), "out": round(min(dur, t + d), 3)}))
        t += d
    out[-1]["out"] = dur
    return out


def backdrop(c: Canvas) -> dict:
    """A faint light behind the picture area; the edges fall to the product UI's own near-black."""
    spot = "ellipse 95% 60% at 50% 45%" if c.portrait else "ellipse 60% 95% at 68% 45%"
    return c.shape(c.W / 2, c.H / 2, c.W, c.H, f"radial-gradient({spot}, #171B18 0%, #0A0A0A 78%)", anim="none")


def hud(c: Canvas) -> dict:
    x, y = (540, 272) if c.portrait else (470, 150)
    return c.text("OPC Seller 实测", x, y, size=30, style="caption", weight=700, color="accent", fixed=True, anim="none")


def chip(c: Canvas, text, cx, cy, **kw):
    return c.text(text, cx, cy, size=34, style="caption", box=True, weight=700, **kw)


def cut_tag(c: Canvas, t_in, t_out) -> dict:
    """Sits in the middle of the card's top edge from the moment of a cut that skipped waiting time."""
    kx, ky, kw_, kh = c.card
    return c.text(CUT_TAG, kx, ky - kh / 2, size=28, style="caption", box=True, weight=700,
                  color="accent", anim="none", **{"in": half_frame_early(t_in), "out": t_out})


def note(c: Canvas, text, t_in, y_land, color="muted", **kw) -> dict:
    """One small line outside the card: under it in 9:16, under the title in 16:9."""
    if c.portrait:
        return c.text(text, 540, 1397, size=32, style="caption", color=color, w=1000, anim="fade",
                      **{"in": t_in, **kw})
    return c.text(text, 470, y_land, size=38, style="caption", color=color, w=780, anim="fade", **{"in": t_in, **kw})


# ---------------------------------------------------------------- shots

def s_hook(c, d):
    L = [hud(c)]
    if c.portrait:
        L.append(c.text("2 张原图 → 一整套图", 540, 372, size=80, style="title", anim="none"))
        src = [(290, 900, 470), (790, 900, 470)]
        cx0, cy0, tile, gap = 540, 930, 300, 12
    else:
        L.append(c.text("2 张原图\n→ 一整套图", 470, 420, size=104, style="title", anim="none"))
        src = [(1125, 480, 400), (1555, 480, 400)]
        cx0, cy0, tile, gap = 1340, 480, 270, 10
    for k, (x, y, s) in enumerate(src):
        L.append(c.image(f"src_0{k + 1}.webp", f"原图 {k + 1}", x, y, s, s, anim="none", out=1.05))
        L.append(chip(c, f"原图 {'①②'[k]}", x - s / 2 + 86, y - s / 2 + 44, anim="none", out=1.05))
    tiles = [m[0] for m in MAIN] + ["aplus_01_mobile.jpg", "aplus_03_mobile.jpg"]
    labels = [m[1] for m in MAIN] + ["A+ 模块 1", "A+ 模块 3"]
    step = tile + gap
    for k, (f, lab) in enumerate(zip(tiles, labels)):
        row, col = divmod(k, 3)
        L.append(c.image(f, lab, cx0 + (col - 1) * step, cy0 + (row - 1) * step, tile, tile,
                         anim="scale", dur=0.45, ease="back-out", **{"in": round(1.05 + k * 0.07, 3)}))
    return {"camera": {"move": "push-in", "amount": 0.04}, "layers": L}


def s_pain(c, d):
    L = [hud(c)]
    if c.portrait:
        b = [(400, 560, 640, "这批新品，什么时候上？", BUBBLE_IN), (700, 700, 560, "链接都好了，就等图。", BUBBLE_OUT),
             (220, 840, 260, "图呢？", BUBBLE_IN)]
        L_head = c.text("货到了，\n图还在排期", 540, 1140, size=116, style="title", anim="rise")
    else:
        b = [(470, 310, 640, "这批新品，什么时候上？", BUBBLE_IN), (700, 450, 560, "链接都好了，就等图。", BUBBLE_OUT),
             (280, 590, 260, "图呢？", BUBBLE_IN)]
        L_head = c.text("货到了，\n图还在排期", 1400, 450, size=116, style="title", anim="rise")
    for k, (x, y, w, t, col) in enumerate(b):
        t_in = round(0.15 + k * 0.75, 3)
        L.append(c.shape(x, y, w, 108, col, radius=30, anim="scale", dur=0.35, ease="back-out", **{"in": t_in}))
        L.append(c.text(t, x, y, size=44, style="body", weight=500, anim="fade", dur=0.3, **{"in": round(t_in + 0.08, 3)}))
    L_head["in"] = 2.1
    L.append(L_head)
    return {"camera": {"move": "drift", "amount": 0.03}, "layers": L}


def s_intro(c, d):
    """Real screen: the main-image page with the two source photos loaded, product text going in, the button."""
    L = [hud(c)]
    if c.portrait:
        L.append(c.text("实测一款：藤编猫窝边几", 540, 368, size=72, style="title", anim="rise", dur=0.5))
        y2 = 600
    else:
        L.append(c.text("实测一款：\n藤编猫窝边几", 470, 400, size=92, style="title", anim="rise", dur=0.5))
        y2 = 694
    L.append(note(c, "Amazon 美国站 · 原图只有这 2 张", 0.4, 610))
    L.append(c.clip("c3", 0.0, d, d, [(0, 86, 152, 800), (1.15, 86, 152, 800), (2.55, 86, y2, 800)], [
        mark(138, 388, 335, 160, 0.25, 1.3),            # the two source photos
        mark(105, 1230, 755, 75, 2.9, 4.2, pad=5),      # 生成主图方案
    ]))
    return {"camera": {"move": "static"}, "layers": L}


def s_analysis(c, d):
    """Real screen: the typed request, the steps running in the background, then the result and its table."""
    L = [hud(c)]
    a, b = 1.9, 3.3
    cut = frame(41)     # c4c: the table panel is open from clip frame 41
    if c.portrait:
        L.append(c.text("先在后台拆美国站同类", 540, 368, size=72, style="title", anim="rise", dur=0.5, out=b))
        L.append(c.text(f"{FACTS['samples']} 个有效样本 · {FACTS['attributes']} 个标准属性", 540, 368, size=58,
                        style="title", color="accent", w=1040, anim="rise", dur=0.4, **{"in": b}))
        v1 = [(0, 440, 483, 900), (1.9, 450, 606, 780)]
        v2 = [(0, 440, 460, 900), (1.4, 440, 500, 810)]
        v3 = [(0, 240, 140, 900), (1.25, 285, 250, 780), (cut, 285, 250, 780), (cut, 795, 15, 900), (3.2, 815, 40, 780)]
    else:
        L.append(c.text("先在后台\n拆美国站同类", 470, 400, size=88, style="title", anim="rise", dur=0.5, out=b))
        L.append(c.text(f"{FACTS['samples']} 个有效样本\n{FACTS['attributes']} 个标准属性", 470, 400, size=84,
                        style="title", color="accent", anim="rise", dur=0.4, **{"in": b}))
        v1 = [(0, 440, 482, 1000), (1.9, 455, 620, 860)]
        v2 = [(0, 440, 460, 1000), (1.4, 440, 500, 900)]
        v3 = [(0, 240, 130, 1100), (1.25, 262, 230, 960), (cut, 262, 230, 960), (cut, 795, 10, 1250), (3.2, 800, 15, 1180)]
    L.append(note(c, f"分析在后台运行{FACTS['analysis_run']}", a, 620, color="fg"))
    L.append(c.clip("c4a", 0.0, a, d, v1, [mark(462, 1064, 726, 46, 0.3, 2.0)]))
    L.append(c.clip("c4b", a, b, d, v2, [mark(470, 938, 520, 48, 0.25, 1.5)]))
    L.append(c.clip("c4c", b, d, d, v3, [
        mark(592, 574, 444, 44, 0.3, cut, hard=True),   # V1 包含 96 个有效样本、31 个标准属性
        mark(1128, 176, 64, 46, 1.65, 3.4),             # tab 01 · 96 (tabs are drawn from clip frame 45)
        mark(1456, 180, 36, 38, 2.2, 3.4),              # tab 02 · 31
    ]))
    return {"camera": {"move": "static"}, "layers": L}


def s_main_a(c, d):
    """Real screen: the tiles being made, then (waiting cut out) the finished row; then image 1 full size."""
    L = [hud(c)]
    a, b = 1.15, 2.6
    kx, ky, kw_, kh = c.card
    if c.portrait:
        L.append(c.text("7 张主图 · 一次出齐", 540, 368, size=68, style="title", anim="none"))
        v1 = [(0, 944, 297, 1100), (1.15, 964, 330, 1060)]
        v2 = [(0, 160, 470, 930), (1.35, 1115, 470, 930)]
        hs = 940
    else:
        L.append(c.text("7 张主图\n一次出齐", 470, 420, size=100, style="title", anim="none"))
        v1 = [(0, 944, 297, 1100), (1.15, 960, 330, 1060)]
        v2 = [(0, 150, 350, 1240), (1.35, 810, 350, 1240)]
        hs = 790
    L.append(c.clip("c5a", 0.0, a, d, v1))
    L.append(c.clip("c5b", a, b, d, v2))
    L.append(cut_tag(c, a, b))
    L.append(c.image(MAIN[0][0], MAIN[0][1], kx, ky, hs, hs, anim="fade", dur=0.3, **{"in": b}))
    L.append(chip(c, "第 1 张 · 白底主图", kx + hs / 2 - 190, ky + hs / 2 - 54, anim="fade", **{"in": round(b + 0.1, 3)}))
    return {"camera": {"move": "static"}, "layers": L}


def s_main_b(c, d):
    """Four more of the seven at a readable size (image 3 is kept for the redraw shot)."""
    L = [hud(c)]
    rest = [MAIN[3], MAIN[4], MAIN[5], MAIN[6]]
    if c.portrait:
        L.append(c.text("白底 · 场景 · 细节 · 对比", 540, 372, size=68, style="title", anim="none"))
        cx0, cy0, tile, gap = 540, 930, 470, 14
    else:
        L.append(c.text("白底 · 场景\n细节 · 对比", 470, 420, size=92, style="title", anim="none"))
        cx0, cy0, tile, gap = 1340, 480, 420, 12
    off = (tile + gap) / 2
    for k, (f, lab) in enumerate(rest):
        row, col = divmod(k, 2)
        L.append(c.image(f, lab, cx0 + (col * 2 - 1) * off, cy0 + (row * 2 - 1) * off, tile, tile,
                         anim="none" if k == 0 else "scale", dur=0.4, ease="back-out", **{"in": round(k * 0.14, 3)}))
    return {"camera": {"move": "push-in", "amount": 0.025}, "layers": L}


def s_aplus(c, d):
    """Real screen: the last A+ image still generating, then (waiting cut out) the finished page, PC then App."""
    L = [hud(c)]
    a = 1.25
    cut = frame(44)     # c7b: the App preview is shown from clip frame 44
    if c.portrait:
        L.append(c.text("A+ 页面 · 电脑端 + 手机端", 540, 368, size=64, style="title", anim="rise", dur=0.4))
        v1 = [(0, 946, 262, 1106), (1.25, 960, 290, 1060)]
        v2 = [(0, 946, 262, 1106), (1.4, 958, 275, 1080), (cut, 958, 275, 1080), (cut, 1064, 425, 900),
              (3.25, 1090, 440, 850)]
    else:
        L.append(c.text("A+ 页面\n电脑端 + 手机端", 470, 420, size=88, style="title", anim="rise", dur=0.4))
        v1 = [(0, 946, 440, 1106), (1.25, 960, 455, 1060)]
        v2 = [(0, 946, 262, 1106), (1.4, 958, 275, 1080), (cut, 958, 275, 1080), (cut, 1000, 420, 1000),
              (3.25, 1030, 430, 940)]
    L.append(note(c, f"生成完成：{FACTS['aplus_images']} 张图 · {FACTS['aplus_modules']} 个模块", round(a + 0.2, 3), 640))
    L.append(c.clip("c7a", 0.0, a, d, v1))
    L.append(c.clip("c7b", a, d, d, v2, [
        mark(968, 442, 148, 64, 0.2, cut, pad=3, hard=True),    # PC 端预览
        mark(1130, 442, 135, 64, cut, 3.4, pad=3),              # App 预览
    ]))
    L.append(cut_tag(c, a, round(a + 1.6, 3)))
    return {"camera": {"move": "static"}, "layers": L}


def s_redraw(c, d):
    """Real screen: image 3 with the magnifier, the redraw dialog, only tile 3 regenerating, the result."""
    L = [hud(c)]
    t1, t2, t3 = 1.6, 3.7, 5.1
    if c.portrait:
        L.append(c.text("第 3 张：这个放大圈不要", 540, 368, size=66, style="title", anim="rise", dur=0.4, out=t2))
        L.append(c.text("只重画这一张", 540, 368, size=84, style="title", color="accent", anim="rise", dur=0.4,
                        **{"in": t2}))
        tile = [(0, 890, 500, 900), (1.3, 1041, 720, 600)]
        dialog = [(0, 296, 300, 920), (0.35, 296, 300, 920), (1.0, 860, 262, 920)]
        regen = [(0, 890, 500, 900), (1.4, 930, 545, 820)]
    else:
        L.append(c.text("第 3 张：\n这个放大圈不要", 470, 400, size=84, style="title", anim="rise", dur=0.4, out=t2))
        L.append(c.text("只重画\n这一张", 470, 380, size=116, style="title", color="accent", anim="rise", dur=0.4,
                        **{"in": t2}))
        tile = [(0, 640, 420, 1150), (1.3, 991, 725, 700)]
        dialog = [(0, 280, 250, 1290), (0.35, 280, 250, 1290), (1.0, 520, 250, 1290)]
        regen = [(0, 640, 420, 1150), (1.4, 700, 470, 1030)]
    L.append(note(c, f"其余 6 张没有动 · 重绘 1 次 {FACTS['credits_redraw']} 积分", round(t2 + 0.3, 3), 620))
    L.append(c.clip("c8a", 0.0, t1, d, tile, [mark(1150, 1026, 144, 144, 0.4, 1.7, kind="ring", pad=4)]))
    L.append(c.clip("c8b", t1, t2, d, dialog, [
        mark(1656, 549, 110, 40, 0.95, 2.2, pad=5),     # 移除左下
        mark(872, 591, 236, 40, 0.95, 2.2, pad=5),      # 角的圆形局部放大图
    ]))
    L.append(c.clip("c8c", t2, t3, d, regen))
    L.append(c.clip("c8d", t3, d, d, tile))
    L.append(cut_tag(c, t3, d))
    return {"camera": {"move": "static"}, "layers": L}


def s_proof(c, d):
    """The time is spoken; the credits and their breakdown are on screen only."""
    L = [hud(c)]
    data = [["7 张主图", FACTS["credits_main"]], ["A+ 双端", FACTS["credits_aplus"]],
            ["重绘 1 次", FACTS["credits_redraw"]]]
    fine = "按平台积分流水 · 不含属性分析与前期准备"
    swap = 2.5
    cx, ty, by = (540, 1010, 1190) if c.portrait else (1380, 370, 560)
    for k, (f, lab) in enumerate(MAIN):
        L.append(c.image(f, lab, cx - 372 + k * 124, ty, 112, 112, anim="rise", dur=0.35,
                         **{"in": round(0.2 + k * 0.05, 3), "out": swap}))
    for k in range(2):
        L.append(c.image(f"aplus_0{(1, 3)[k]}_desktop.jpg", f"A+ 模块 {(1, 3)[k]}", cx - 216 + k * 432, by, 424, 174,
                         anim="rise", dur=0.35, **{"in": round(0.6 + k * 0.08, 3), "out": swap}))
    # No counting up: a paused frame must never show a figure that is not in the ledger (1,507 or 896).
    # The total is plain text, and tools/compile.py pins the bar labels to their final values while the bars grow.
    total = f"{FACTS['credits_total']:,} 积分"
    t_total = round(swap - 0.25, 3)
    bars = {"data": data, "title": "积分明细", "in": round(swap + 0.05, 3), "dur": 0.8, "ease": "ease-out", "anim": "grow"}
    if c.portrait:
        L.append(c.text("从出图到改完", 540, 392, size=58, style="subtitle", anim="rise", dur=0.4))
        L.append(c.text(FACTS["span"], 540, 610, size=176, style="title", color="accent", anim="scale", dur=0.5,
                        ease="back-out", **{"in": 0.9}))
        L.append(c.text(total, 540, 810, size=100, style="title", anim="rise", dur=0.4, **{"in": t_total}))
        L.append({"type": "chart", "kind": "bar", "x": 0.5, "y": round(1110 / c.H, 4), "w": round(860 / c.W, 4),
                  "h": round(420 / c.H, 4), **bars})
        L.append(c.text(fine, 540, 1385, size=30, style="caption", color="muted", anim="fade", **{"in": 0.6}))
    else:
        L.append(c.text("从出图到改完", 470, 270, size=58, style="subtitle", anim="rise", dur=0.4))
        L.append(c.text(FACTS["span"], 470, 440, size=156, style="title", color="accent", anim="scale", dur=0.5,
                        ease="back-out", **{"in": 0.9}))
        L.append(c.text(total, 470, 620, size=92, style="title", anim="rise", dur=0.4, **{"in": t_total}))
        L.append({"type": "chart", "kind": "bar", "x": round(1380 / c.W, 4), "y": round(470 / c.H, 4),
                  "w": round(860 / c.W, 4), "h": round(560 / c.H, 4), **bars})
        L.append(c.text(fine, 470, 760, size=30, style="caption", color="muted", w=760, anim="fade", **{"in": 0.6}))
    return {"camera": {"move": "static"}, "layers": L}


def s_cta(c, d):
    cx = c.W / 2
    y = (600, 760, 970, 1105, 1215, 1368) if c.portrait else (270, 410, 560, 668, 752, 858)
    L = [
        c.text("OPC Seller", cx, y[0], size=136, style="title", anim="scale", dur=0.5, **{"in": 0.35}),
        c.text("上新，不再等图", cx, y[1], size=78, style="title", color="accent", anim="rise", **{"in": 0.8}),
        c.shape(cx, y[2], 868, 132, GREEN, radius=66, anim="scale", dur=0.4, ease="back-out", **{"in": 1.1}),
        c.shape(cx, y[2], 860, 124, PANEL, radius=62, anim="scale", dur=0.4, ease="back-out", **{"in": 1.1}),
        c.text("拿一款正在等图的新品来试  →", cx, y[2], size=46, style="subtitle", weight=700, anim="fade",
               dur=0.3, **{"in": 1.2}),
        c.text(FACTS["domain"], cx, y[3], size=54, style="subtitle", weight=700, anim="fade", **{"in": 1.5}),
        c.text("亚马逊主图套图 · A+ 页面 · 产品属性分析", cx, y[4], size=36, style="caption", color="muted",
               anim="fade", **{"in": 1.8}),
        c.text("除两张原图外，片中商品图均由 OPC Seller 生成 · 录屏为原速，等待处已剪掉\n"
               f"数据取自 {FACTS['test_date']} 实测的积分流水", cx, y[5], size=26, style="caption", color="muted",
               w=min(c.W - 60, 1500), anim="fade", **{"in": 2.0}),
    ]
    return {"camera": {"move": "static"}, "layers": L}


BUILDERS = [s_hook, s_pain, s_intro, s_analysis, s_main_a, s_main_b, s_aplus, s_redraw, s_proof, s_cta]


def main() -> int:
    ap = argparse.ArgumentParser(description="Lay out the OPC Seller film on the locked shot timing.")
    ap.add_argument("--beats-scene", required=True, help="scene.v1 written by beat_board.py (narration and transitions).")
    ap.add_argument("--lock", required=True, help="timing_lock.json: the fixed length of every shot.")
    ap.add_argument("--aspect", choices=sorted(CANVAS), default="9:16")
    ap.add_argument("--out", required=True)
    ap.add_argument("--cues", help="Also write the narration lines with their start and end times (for the voice track).")
    args = ap.parse_args()
    base = json.loads(Path(args.beats_scene).read_text(encoding="utf-8"))
    lock = json.loads(Path(args.lock).read_text(encoding="utf-8"))["durations"]
    if len(base["shots"]) != len(BUILDERS):
        print(f"error: {len(base['shots'])} beats but {len(BUILDERS)} layouts; keep them in step", file=sys.stderr)
        return 2
    if [s["id"] for s in base["shots"]] != list(lock):
        print("error: timing_lock.json and the beats list different shots", file=sys.stderr)
        return 2
    target = base["meta"]["target_duration"]
    if abs(sum(lock.values()) - target) > 0.01:
        print(f"error: locked shots add up to {sum(lock.values()):.3f}s, the film is {target}s", file=sys.stderr)
        return 2
    c = Canvas(args.aspect)
    shots = []
    for shot, fn in zip(base["shots"], BUILDERS):
        d = lock[shot["id"]]
        try:
            made = fn(c, d)
        except ValueError as e:
            print(f"error: {shot['id']}: {e}", file=sys.stderr)
            return 2
        made["layers"] = [backdrop(c)] + made["layers"] + captions(c, shot["vo"], d)
        shots.append({"id": shot["id"], "duration": d, "transition": shot["transition"], "vo": shot["vo"],
                      "beat": shot.get("beat", ""), "camera": {**made["camera"], "ease": "ease-in-out"},
                      "layers": made["layers"]})
    scene = {"schema": "scene.v1",
             "meta": {**base["meta"], "aspect": args.aspect, "mode": "greybox", "captions": False},
             "theme": base["theme"], "shots": shots}
    Path(args.out).write_text(json.dumps(scene, ensure_ascii=False, indent=1), encoding="utf-8")
    if args.cues:
        cues, t = [], 0.0
        for s in shots:
            say = s["vo"].replace("A+ ", "A 加").replace("A+", "A 加")
            syll = len(HAN.findall(say)) + 5 * say.count("OPC Seller") + say.count("A 加")
            cues.append({"shot": s["id"], "start": round(t + 0.15, 3), "end": round(t + s["duration"] - 0.25, 3),
                         "max_speech_s": round(s["duration"] - 0.4, 2), "est_speech_s": round(syll / 4.5, 2),
                         "syllables": syll, "text": s["vo"], "say": say})
            if cues[-1]["est_speech_s"] > cues[-1]["max_speech_s"] + 0.005:
                print(f"error: {s['id']} narration is about {cues[-1]['est_speech_s']}s, the shot leaves "
                      f"{cues[-1]['max_speech_s']}s", file=sys.stderr)
                return 2
            t += s["duration"]
        note_ = ("One narration line per shot. Synthesize each line on its own, keep it within max_speech_s, "
                 "and place it at start. est_speech_s is the line at 4.5 syllables a second, counting 'OPC Seller' "
                 "as five syllables (O-P-C, then the word) and 'A+' as two. 'say' spells A+ the way it is read; "
                 "check how the voice reads 'OPC Seller'. The credit total is on screen only and is not spoken.")
        Path(args.cues).write_text(json.dumps({"note": note_, "cues": cues}, ensure_ascii=False, indent=1),
                                   encoding="utf-8")
    used = sum(L["out"] - L["in"] - (0.3 if L["out"] < s["duration"] else 0) for s in shots for L in s["layers"]
               if str(L.get("src", "")).startswith("clips/"))
    print(f"{args.out}: {len(shots)} shots, {sum(s['duration'] for s in shots):.2f}s, {args.aspect}, "
          f"{sum(len(s['layers']) for s in shots)} layers, screen recording on screen {used:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
