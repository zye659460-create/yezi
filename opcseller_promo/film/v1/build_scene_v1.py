#!/usr/bin/env python3
"""build_scene.py — lay the OPCSeller film out on the timed beats.

beat_board.py decides how long each beat runs. This script keeps those
durations and the narration, and replaces the one-line greybox layers with the
real layout: product images, figures, captions. It writes a scene.v1 file for
one aspect; run it once for 9:16 and once for 16:9.

Every figure on screen comes from FACTS below. Each entry says where it was
checked, so a figure cannot reach the picture without a source.

Usage:
  build_scene.py --beats-scene film/beats_scene.json --aspect 9:16 --out film/scene.json
  build_scene.py --beats-scene film/beats_scene.json --aspect 16:9 --out film/scene_16x9.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cjk_run import split_cues, words  # noqa: E402

FACTS = {
    # checked against data/credit_ledger_410.csv (the platform's credit ledger, 410 rows)
    "main_images": 7, "credits_main": 538, "credits_aplus": 898, "credits_redraw": 72,
    "credits_total": 1508, "span": "6 分 38 秒",
    # checked against the exported files: 2 desktop + 2 mobile A+ images, sources 800x800 and 620x620
    "src_sizes": ("800×800", "620×620"),
    # the task name as it appears in the ledger
    "analysis_query": "rattan side table with cat bed",
    # NOT checked by me: reported from the analysis result page in the screen recording
    "samples": 96, "attributes": 31,
}

CANVAS = {"9:16": (1080, 1920), "16:9": (1920, 1080)}
INK = "#14151A"
PANEL = "#1B1E25"
BUBBLE_IN = "#262A33"
BUBBLE_OUT = "#24364D"
MAIN = [("main_01_white.jpg", "01 白底主图"), ("main_02_twoinone.jpg", "02 一物两用"),
        ("main_03_closeup.jpg", "03 猫窝特写"), ("main_04_livingroom.jpg", "04 客厅场景"),
        ("main_05_material.jpg", "05 材质细节"), ("main_06_scale.jpg", "06 居家比例"),
        ("main_07_twouses.jpg", "07 两种用法")]


class Canvas:
    def __init__(self, aspect: str):
        self.W, self.H = CANVAS[aspect]
        self.portrait = self.H > self.W
        self.cap_y = 1488 if self.portrait else 985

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
    """A soft light behind the picture area, so the frame is not a flat black slide."""
    spot = "ellipse 95% 60% at 50% 45%" if c.portrait else "ellipse 60% 95% at 68% 45%"
    return c.shape(c.W / 2, c.H / 2, c.W, c.H, f"radial-gradient({spot}, #20242E 0%, #0E0F13 78%)", anim="none")


def hud(c: Canvas) -> dict:
    x, y = (540, 272) if c.portrait else (470, 150)
    return c.text("OPCSeller 实测", x, y, size=30, style="caption", weight=700, color="accent", fixed=True, anim="none")


def chip(c: Canvas, text, cx, cy, **kw):
    return c.text(text, cx, cy, size=34, style="caption", box=True, weight=700, **kw)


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
             (240, 840, 300, "图呢？？", BUBBLE_IN)]
        L_head = c.text("货到了，\n图还在排期", 540, 1140, size=116, style="title", anim="rise")
    else:
        b = [(470, 310, 640, "这批新品，什么时候上？", BUBBLE_IN), (700, 450, 560, "链接都好了，就等图。", BUBBLE_OUT),
             (300, 590, 300, "图呢？？", BUBBLE_IN)]
        L_head = c.text("货到了，\n图还在排期", 1400, 450, size=116, style="title", anim="rise")
    for k, (x, y, w, t, col) in enumerate(b):
        t_in = round(0.15 + k * 0.75, 3)
        L.append(c.shape(x, y, w, 108, col, radius=30, anim="scale", dur=0.35, ease="back-out", **{"in": t_in}))
        L.append(c.text(t, x, y, size=44, style="body", weight=500, anim="fade", dur=0.3, **{"in": round(t_in + 0.08, 3)}))
    L_head["in"] = 2.1
    L.append(L_head)
    return {"camera": {"move": "drift", "amount": 0.03}, "layers": L}


def s_intro(c, d):
    L = [hud(c)]
    a, b = FACTS["src_sizes"]
    if c.portrait:
        L.append(c.text("实测一款：藤编猫窝边几", 540, 372, size=72, style="title", anim="rise", dur=0.5))
        pos, s, ly = [(280, 880), (800, 880)], 500, 1180
        L.append(c.text("Amazon 美国站 · 原图只有这 2 张", 540, 1290, size=44, style="subtitle", color="muted",
                        anim="rise", **{"in": 1.0}))
    else:
        L.append(c.text("实测一款：\n藤编猫窝边几", 470, 400, size=92, style="title", anim="rise", dur=0.5))
        pos, s, ly = [(1125, 450), (1555, 450)], 410, 700
        L.append(c.text("Amazon 美国站 · 原图只有这 2 张", 470, 600, size=42, style="subtitle", color="muted",
                        anim="rise", **{"in": 1.0}))
    for k, (x, y) in enumerate(pos):
        t_in = round(0.15 + k * 0.3, 3)
        L.append(c.image(f"src_0{k + 1}.webp", f"原图 {k + 1}", x, y, s, s, anim="scale", dur=0.5, **{"in": t_in}))
        L.append(c.text(f"原图 {'①②'[k]} · {(a, b)[k]}", x, ly, size=34, style="caption", color="muted",
                        anim="fade", **{"in": round(t_in + 0.3, 3)}))
    return {"camera": {"move": "push-in", "amount": 0.03}, "layers": L}


def s_analysis(c, d):
    L = [hud(c)]
    q = FACTS["analysis_query"]
    if c.portrait:
        head, bar, n1, n2, ny, ly = (540, 372), (540, 590, 920), 290, 790, 900, 1070
        tag = (540, 492)
    else:
        head, bar, n1, n2, ny, ly = (470, 330), (470, 560, 780), 1130, 1560, 430, 600
        tag = (470, 462)
    L.append(c.text("产品属性分析", *head, size=84, style="title", anim="rise", dur=0.5))
    L.append(c.text("分析任务 · Amazon 美国站", *tag, style="kicker", color="muted", anim="fade", **{"in": 0.3}))
    L.append(c.shape(bar[0], bar[1], bar[2], 100, PANEL, radius=50, anim="fade", dur=0.3, **{"in": 0.3}))
    L.append(c.text(q, bar[0], bar[1], size=40, style="body", weight=500, anim="type", dur=1.5, **{"in": 0.55}))
    L.append(c.counter(FACTS["samples"], n1, ny, 240, dur=1.0, **{"in": 2.7}))
    L.append(c.text("个有效样本", n1, ly, size=50, style="subtitle", anim="rise", **{"in": 3.0}))
    L.append(c.counter(FACTS["attributes"], n2, ny, 240, dur=0.8, **{"in": 4.5}))
    L.append(c.text("个标准属性", n2, ly, size=50, style="subtitle", anim="rise", **{"in": 4.75}))
    return {"camera": {"move": "static"}, "layers": L}


def s_main_a(c, d):
    """Three of the seven, one at a time and full size: white background, scene, detail."""
    L = [hud(c)]
    picks = [(MAIN[0][0], "白底主图"), (MAIN[3][0], "客厅场景"), (MAIN[4][0], "材质细节")]
    step = d / len(picks)
    if c.portrait:
        L.append(c.text("7 张主图 · 一次出齐", 540, 372, size=68, style="title", anim="none"))
        hx, hy, hs = 540, 920, 920
    else:
        L.append(c.text("7 张主图\n一次出齐", 470, 420, size=100, style="title", anim="none"))
        hx, hy, hs = 1340, 480, 860
    for k, (f, lab) in enumerate(picks):
        last = k == len(picks) - 1
        t_in, t_next = round(k * step, 3), d if last else round((k + 1) * step, 3)
        L.append(c.image(f, lab, hx, hy, hs, hs, anim="none" if k == 0 else "rise", dur=0.3,
                         **{"in": t_in, "out": d if last else round(t_next + 0.3, 3)}))
        if c.portrait:
            L.append(chip(c, lab, hx + hs / 2 - 122, hy + hs / 2 - 54, anim="none", **{"in": t_in, "out": t_next}))
        else:
            L.append(c.text(lab, 470, 640, size=56, style="subtitle", color="accent", anim="none",
                            **{"in": t_in, "out": t_next}))
    return {"camera": {"move": "push-in", "amount": 0.025}, "layers": L}


def s_main_b(c, d):
    """The other four together, so all seven have been seen at a readable size."""
    L = [hud(c)]
    rest = [MAIN[1], MAIN[2], MAIN[5], MAIN[6]]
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
    L = [hud(c)]
    cut = 2.15
    if c.portrait:
        L.append(c.text("A+ 页面 · 电脑端 + 手机端", 540, 372, size=64, style="title", anim="rise", dur=0.4))
        desk = [(540, 690, 1020, 418), (540, 1190, 1020, 418)]
        tag_d = (540, 940)
        frame, mob, tag_m = (540, 940, 652, 966), [(540, 708, 600, 450), (540, 1172, 600, 450)], (352, 529)
    else:
        L.append(c.text("A+ 页面\n电脑端 + 手机端", 470, 420, size=88, style="title", anim="rise", dur=0.4))
        desk = [(1380, 262, 900, 369), (1380, 703, 900, 369)]
        tag_d = (1380, 482)
        frame, mob, tag_m = (1380, 480, 560, 890), [(1380, 286, 500, 375), (1380, 674, 500, 375)], (1228, 142)
    for k, (x, y, w, h) in enumerate(desk):
        L.append(c.image(f"aplus_0{(1, 3)[k]}_desktop.jpg", f"A+ 电脑端 模块 {(1, 3)[k]}", x, y, w, h,
                         anim="rise", dur=0.45, **{"in": round(0.1 + k * 0.25, 3), "out": cut}))
    L.append(c.text("电脑端 · 2 张横幅", *tag_d, size=36, style="caption", color="muted", anim="fade",
                    **{"in": 0.5, "out": cut}))
    L.append(c.shape(*frame, PANEL, radius=56, anim="rise", dur=0.45, **{"in": cut}))
    for k, (x, y, w, h) in enumerate(mob):
        L.append(c.image(f"aplus_0{(1, 3)[k]}_mobile.jpg", f"A+ 手机端 模块 {(1, 3)[k]}", x, y, w, h,
                         anim="rise", dur=0.45, **{"in": round(cut + 0.1 + k * 0.2, 3)}))
    L.append(chip(c, "手机端 · 2 张", *tag_m, anim="fade", **{"in": round(cut + 0.5, 3)}))
    return {"camera": {"move": "static"}, "layers": L}


def s_redraw(c, d):
    L = [hud(c)]
    cut = 3.55
    ring = "radial-gradient(circle closest-side, transparent 80%, #FF8A3D 82%, #FF8A3D 96%, transparent 98%)"
    if c.portrait:
        L.append(c.text("第 3 张：这个放大圈不要", 540, 372, size=66, style="title", anim="rise", dur=0.4, out=cut))
        L.append(c.text("只重画这一张", 540, 372, size=84, style="title", color="accent", anim="rise", dur=0.4,
                        **{"in": cut}))
        hx, hy, hs = 540, 850, 720
        note, strip_y, ts, tx0, tstep = (540, 1252), 1345, 136, 155, 154
    else:
        L.append(c.text("第 3 张：\n这个放大圈不要", 470, 400, size=84, style="title", anim="rise", dur=0.4, out=cut))
        L.append(c.text("只重画\n这一张", 470, 380, size=116, style="title", color="accent", anim="rise", dur=0.4,
                        **{"in": cut}))
        hx, hy, hs = 1340, 470, 800
        note, strip_y, ts, tx0, tstep = (470, 610), 730, 112, 160, 124
    x0, y0 = hx - hs / 2, hy - hs / 2
    L.append(c.image("redraw_before_screencap.png", "第 3 张 重绘前（录屏截帧）", hx, hy, hs, hs, anim="none",
                     out=cut + 0.4))
    L.append(chip(c, "重绘前 · 录屏截帧", x0 + hs - 180, y0 + hs - 50, anim="none", out=cut))
    L.append(c.shape(x0 + 0.215 * hs, y0 + 0.735 * hs, 0.47 * hs, 0.47 * hs, ring, shape="circle",
                     anim="scale", dur=0.5, ease="back-out", **{"in": 0.9, "out": cut}))
    L.append(c.image("redraw_after.jpg", "第 3 张 重绘后", hx, hy, hs, hs, anim="fade", dur=0.35, **{"in": cut}))
    L.append(chip(c, f"重绘后 · {FACTS['credits_redraw']} 积分", x0 + hs - 180, y0 + hs - 50, anim="fade",
                  **{"in": round(cut + 0.2, 3)}))
    L.append(c.text("其余 6 张 · 没有动", *note, size=36, style="caption", color="muted", anim="fade",
                    **{"in": round(cut + 0.9, 3)}))
    others = [m for i, m in enumerate(MAIN) if i != 2]
    for k, (f, lab) in enumerate(others):
        L.append(c.image(f, lab, tx0 + k * tstep, strip_y, ts, ts, anim="rise", dur=0.35,
                         **{"in": round(cut + 0.9 + k * 0.06, 3)}))
    return {"camera": {"move": "static"}, "layers": L}


def s_proof(c, d):
    L = [hud(c)]
    data = [["7 张主图", FACTS["credits_main"]], ["A+ 双端", FACTS["credits_aplus"]],
            ["重绘 1 次", FACTS["credits_redraw"]]]
    fine = "按平台积分流水 · 不含属性分析与前期准备"
    swap = 3.15
    cx, ty, by = (540, 1010, 1190) if c.portrait else (1380, 370, 560)
    for k, (f, lab) in enumerate(MAIN):
        L.append(c.image(f, lab, cx - 372 + k * 124, ty, 112, 112, anim="rise", dur=0.35,
                         **{"in": round(0.2 + k * 0.05, 3), "out": swap}))
    for k in range(2):
        L.append(c.image(f"aplus_0{(1, 3)[k]}_desktop.jpg", f"A+ 模块 {(1, 3)[k]}", cx - 216 + k * 432, by, 424, 174,
                         anim="rise", dur=0.35, **{"in": round(0.6 + k * 0.08, 3), "out": swap}))
    if c.portrait:
        L.append(c.text("从出图到改完", 540, 392, size=58, style="subtitle", anim="rise", dur=0.4))
        L.append(c.text(FACTS["span"], 540, 610, size=176, style="title", color="accent", anim="scale", dur=0.5,
                        ease="back-out", **{"in": 1.1}))
        L.append(c.counter(FACTS["credits_total"], 540, 810, 100, suffix=" 积分", color="fg", dur=1.0, **{"in": 2.9}))
        L.append({"type": "chart", "kind": "bar", "x": 0.5, "y": round(1110 / c.H, 4), "w": round(860 / c.W, 4),
                  "h": round(420 / c.H, 4), "data": data, "title": "积分明细", "in": 3.2, "dur": 1.2, "anim": "grow"})
        L.append(c.text(fine, 540, 1385, size=30, style="caption", color="muted", anim="fade", **{"in": 0.6}))
    else:
        L.append(c.text("从出图到改完", 470, 270, size=58, style="subtitle", anim="rise", dur=0.4))
        L.append(c.text(FACTS["span"], 470, 440, size=156, style="title", color="accent", anim="scale", dur=0.5,
                        ease="back-out", **{"in": 1.1}))
        L.append(c.counter(FACTS["credits_total"], 470, 620, 92, suffix=" 积分", color="fg", dur=1.0, **{"in": 2.9}))
        L.append({"type": "chart", "kind": "bar", "x": round(1380 / c.W, 4), "y": round(470 / c.H, 4),
                  "w": round(860 / c.W, 4), "h": round(560 / c.H, 4), "data": data, "title": "积分明细",
                  "in": 3.2, "dur": 1.2, "anim": "grow"})
        L.append(c.text(fine, 470, 760, size=30, style="caption", color="muted", w=760, anim="fade", **{"in": 0.6}))
    return {"camera": {"move": "static"}, "layers": L}


def s_cta(c, d):
    cx = c.W / 2
    y = (640, 800, 1030, 1180, 1370) if c.portrait else (330, 480, 640, 760, 860)
    L = [
        c.text("OPCSeller", cx, y[0], size=136, style="title", anim="scale", dur=0.5, **{"in": 0.35}),
        c.text("上新，不再等图", cx, y[1], size=78, style="title", color="accent", anim="rise", **{"in": 0.8}),
        c.shape(cx, y[2], 868, 132, "#FF8A3D", radius=66, anim="scale", dur=0.4, ease="back-out", **{"in": 1.1}),
        c.shape(cx, y[2], 860, 124, PANEL, radius=62, anim="scale", dur=0.4, ease="back-out", **{"in": 1.1}),
        c.text("拿一款正在等图的新品来试  →", cx, y[2], size=46, style="subtitle", weight=700, anim="fade",
               dur=0.3, **{"in": 1.2}),
        c.text("亚马逊主图套图 · A+ 页面 · 产品属性分析", cx, y[3], size=36, style="caption", color="muted",
               anim="fade", **{"in": 1.8}),
        c.text("除两张原图外，片中商品图均由 OPCSeller 生成" + ("\n" if c.portrait else " · ")
               + "数据取自 2026-12-20 实测的积分流水", cx, y[4], size=26,
               style="caption", color="muted", anim="fade", **{"in": 2.0}),
    ]
    return {"camera": {"move": "static"}, "layers": L}


BUILDERS = [s_hook, s_pain, s_intro, s_analysis, s_main_a, s_main_b, s_aplus, s_redraw, s_proof, s_cta]


def main() -> int:
    ap = argparse.ArgumentParser(description="Lay out the OPCSeller film on the beat-board timing.")
    ap.add_argument("--beats-scene", required=True, help="scene.v1 written by beat_board.py (timing and narration).")
    ap.add_argument("--aspect", choices=sorted(CANVAS), default="9:16")
    ap.add_argument("--out", required=True)
    ap.add_argument("--cues", help="Also write the narration lines with their start and end times (for the voice track).")
    args = ap.parse_args()
    base = json.loads(Path(args.beats_scene).read_text(encoding="utf-8"))
    if len(base["shots"]) != len(BUILDERS):
        print(f"error: {len(base['shots'])} beats but {len(BUILDERS)} layouts; keep them in step", file=sys.stderr)
        return 2
    c = Canvas(args.aspect)
    shots = []
    for shot, fn in zip(base["shots"], BUILDERS):
        d = shot["duration"]
        made = fn(c, d)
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
            cues.append({"shot": s["id"], "start": round(t + 0.15, 3), "end": round(t + s["duration"] - 0.25, 3),
                         "max_speech_s": round(s["duration"] - 0.4, 2), "text": s["vo"],
                         "say": s["vo"].replace("A+ ", "A 加").replace("A+", "A 加"), "han_chars": round(words(s["vo"]) * 1.8)})
            t += s["duration"]
        note = ("One narration line per shot. Synthesize each line on its own, keep it within max_speech_s, "
                "and place it at start. 'say' spells A+ the way it is read; check how the voice reads OPCSeller.")
        Path(args.cues).write_text(json.dumps({"note": note, "cues": cues}, ensure_ascii=False, indent=1),
                                   encoding="utf-8")
    print(f"{args.out}: {len(shots)} shots, {sum(s['duration'] for s in shots):.2f}s, {args.aspect}, "
          f"{sum(len(s['layers']) for s in shots)} layers")
    return 0


if __name__ == "__main__":
    sys.exit(main())
