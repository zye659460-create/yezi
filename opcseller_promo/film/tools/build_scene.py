#!/usr/bin/env python3
"""build_scene.py — lay the OPC Seller film out on the timed beats (v8: the 50-second cut about making the images).

beat_board.py supplies the narration text and the transitions. Shot lengths
come from timing_lock.json. This script puts the real layout on those shots:
pieces of the screen recording inside a window card, product images, figures,
captions. It writes a scene.v1 file for one aspect; run it once for 9:16 and
once for 16:9.

This is the main film: the image set, the redraw of one image, the time, the
credits and what those credits cost on the monthly plan. The attribute analysis gets one line here; the 55-second cut
that walks through the analysis table is the state of this folder at commit
d2cd1ac.

Narration. vo_timing.json holds what was measured on the recorded takes: how
long each line is and when each caption phrase starts and ends, counted from
the moment the line starts playing. A line starts LEAD seconds into its shot.
Captions use those measured times, and the cuts inside a shot that belong to
a spoken phrase (each product image as it is named, the redraw dialog, the
regenerating tile) are placed on the phrase, on the nearest frame.

Sound. A builder calls sfx() for every interface sound it wants (a message
arriving, a click, typing, a picture cut, a job finishing). With --cues the
list is written to sfx_cues.json with film times; tools/sfx.py turns it into
a track. The sounds follow the layout, so they cannot drift from the picture.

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
from cjk_run import HAN  # noqa: E402

FILM = Path(__file__).resolve().parents[1]
CLIPS = json.loads((FILM / "clips.json").read_text(encoding="utf-8"))["clips"]
VO = {line["shot"]: line for line in json.loads((FILM / "vo_timing.json").read_text(encoding="utf-8"))["lines"]}
LEAD = 0.15                  # a narration line starts this long after its shot starts
TAIL = 0.4                   # picture left after a line has ended, at least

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
    # ledger: the analysis task that evening, 6 + 13,434 credits in 385 charges (18:51:57 to 19:21:55).
    # Another 1,557 credits under the same task name the next day (00:57 to 01:06) are not counted: the owner
    # confirmed on 2026-12-22 that they do not belong to this analysis.
    "credits_analysis": 13440,
    # the plan: price as the owner stated it; the monthly credit quota as the owner confirmed it on 2026-12-22
    "price_month": 2000, "quota_month": 140000,
}
YUAN = FACTS["price_month"] / FACTS["quota_month"]                 # yuan per credit on that plan
SET_YUAN = f"{FACTS['credits_total'] * YUAN:.1f}"                    # 1,508 credits -> 21.5
SETS_MONTH = FACTS["quota_month"] // FACTS["credits_total"]         # 140,000 / 1,508 -> 92 whole sets
ANALYSIS_YUAN = round(FACTS["credits_analysis"] * YUAN)             # 13,440 credits -> 192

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
# where a square product image sits when it fills the frame: centre x, centre y, width, height
FULL = (540, 852, 1060, 1060)                               # 9:16: one image, edge to edge
LEFT, RIGHT = (490, 508, 910, 910), (1430, 508, 910, 910)   # 16:9: two images, edge to edge
SFX = []                     # the sounds of the shot being built; main() moves them onto film time


class Canvas:
    def __init__(self, aspect: str):
        self.W, self.H = CANVAS[aspect]
        self.portrait = self.H > self.W
        self.cap_y = 1488 if self.portrait else 985
        # the window card that holds the screen recording: centre x, centre y, width, height
        # 16:9: the window is 1220 of 1920 px wide (64%); the text sits in a 650 px column to its left
        self.card = (540, 902, 1000, 900) if self.portrait else (1260, 480, 1220, 850)
        self.col = 540 if self.portrait else 325      # centre of the text column beside the window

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


def snap(t: float) -> float:
    """The nearest frame boundary, so a cut between two clips lands on a whole frame."""
    return round(round(t * FPS) / FPS, 4)


def spoken(shot_id: str, phrase: int) -> float:
    """Seconds into the shot at which a caption phrase of its narration line starts being said."""
    return LEAD + VO[shot_id]["phrases"][phrase]["rel_start"]


def plain(text: str) -> str:
    return "".join(HAN.findall(text)) + "".join(ch for ch in text if ch.isascii() and ch.isalnum())


def captions(c: Canvas, shot_id: str, vo: str, dur: float) -> list:
    """Narration as subtitles, at the times measured on the recorded take: on at line start + rel_start,
    off at line start + rel_end. `cue` marks the layer for captions.srt, `hard` makes it leave without a fade."""
    line = VO[shot_id]
    if plain("".join(p["text"] for p in line["phrases"])) != plain(vo):
        raise ValueError(f"caption phrases in vo_timing.json do not spell the narration line: {vo}")
    if LEAD + line["speech_dur"] + TAIL > dur + 1e-6:
        raise ValueError(f"the line ends at {LEAD + line['speech_dur']:.2f}s; a {dur}s shot leaves less than {TAIL}s after it")
    out = []
    for p in line["phrases"]:
        t0, t1 = round(LEAD + p["rel_start"], 3), round(LEAD + p["rel_end"], 3)
        if t1 > dur + 1e-6:
            raise ValueError(f"caption '{p['text']}' ends at {t1}s, after the {dur}s shot")
        out.append(c.text(p["text"], c.W / 2, c.cap_y, size=46, style="caption", box=True, fixed=True, anim="none",
                          cue=True, hard=True, **{"in": t0, "out": t1}))
    return out


def backdrop(c: Canvas) -> dict:
    """A faint light behind the picture area; the edges fall to the product UI's own near-black."""
    spot = "ellipse 95% 60% at 50% 45%" if c.portrait else "ellipse 60% 95% at 68% 45%"
    return c.shape(c.W / 2, c.H / 2, c.W, c.H, f"radial-gradient({spot}, #171B18 0%, #0A0A0A 78%)", anim="none")


def hud(c: Canvas) -> dict:
    """The test tag: centred above the picture in 9:16, a corner tag in 16:9 (the same place in every shot)."""
    x, y = (540, 272) if c.portrait else (190, 84)
    return c.text("OPC Seller 实测", x, y, size=30, style="caption", weight=700, color="accent", fixed=True, anim="none")


def chip(c: Canvas, text, cx, cy, **kw):
    return c.text(text, cx, cy, size=34, style="caption", box=True, weight=700, **kw)


def ring(c: Canvas, cx, cy, size, color, **kw) -> dict:
    """A hollow circle: a square whose fill is a radial gradient, transparent up to the rim."""
    fill = f"radial-gradient(circle closest-side, transparent 84%, {color} 86%, {color} 98%, transparent 100%)"
    return c.shape(cx, cy, size, size, fill, **kw)


def sfx(t, kind, gain=1.0, **extra) -> None:
    """Ask for an interface sound `t` seconds into the shot being built (kinds: see tools/sfx.py)."""
    SFX.append({"t": round(max(t, 0.0), 3), "kind": kind, "gain": gain, **extra})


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
    return c.text(text, c.col, y_land, size=34, style="caption", color=color, w=580, anim="fade", **{"in": t_in, **kw})


# ---------------------------------------------------------------- shots

def s_hook(c, d):
    """The finished images fill the frame from the first frame; then all seven, and the one that was changed."""
    tm = snap(spoken("s1", 1) - 0.1)        # all seven come up as "我只改了第三张" starts
    tr = round(tm + 0.8, 3)                 # then the third comes forward
    gone = round(tm + 0.2, 3)
    cuts = (0.0, 0.45, 0.9, 1.35)
    L = []
    if c.portrait:
        L.append(hud(c))
        for k, m in enumerate((MAIN[3], MAIN[1], MAIN[5], MAIN[6])):
            L.append(c.image(m[0], m[1], *FULL, anim="none", **{"in": cuts[k], "out": gone}))
        order = (MAIN[0], MAIN[1], MAIN[3], MAIN[2], MAIN[4], MAIN[5], MAIN[6])     # the third sits in the middle
        a, b, g, top = 425, 280, 10, 310
        pos = [(540 + (k * 2 - 1) * (a + g) / 2, top + a / 2, a) for k in range(2)]
        pos += [(540 + (k - 1) * (b + g), top + a + g + b / 2, b) for k in range(3)]
        pos += [(540 + (k * 2 - 1) * (a + g) / 2, top + a + 2 * g + b + a / 2, a) for k in range(2)]
        big, veil = (540, 885, 600), (540, 885, 900, 1190)
    else:
        seq = [(MAIN[3], LEFT, 0.0), (MAIN[0], RIGHT, 0.0), (MAIN[1], RIGHT, cuts[1]), (MAIN[5], LEFT, cuts[2]),
               (MAIN[6], RIGHT, cuts[3])]
        for m, slot, t in seq:
            L.append(c.image(m[0], m[1], *slot, anim="none", **{"in": t, "out": gone}))
        order = MAIN
        s, g = 440, 12
        pos = [(960 + (k - 1.5) * (s + g), 280, s) for k in range(4)] + [(960 + (k - 1) * (s + g), 732, s) for k in range(3)]
        big, veil = (960, 506, 640), (960, 506, 1840, 930)
    for k, (m, (x, y, s)) in enumerate(zip(order, pos)):
        L.append(c.image(m[0], m[1], x, y, s, s, anim="scale", dur=0.3, ease="back-out", **{"in": round(tm + k * 0.03, 3)}))
    L.append(c.shape(*veil, "rgba(10,10,10,0.62)", anim="fade", dur=0.25, **{"in": tr}))
    L.append(c.image(MAIN[2][0], MAIN[2][1], big[0], big[1], big[2], big[2], anim="scale", dur=0.35, ease="back-out",
                     **{"in": tr}))
    L.append(chip(c, "只改了这一张 · 第 3 张", big[0], big[1] + big[2] / 2 + 54, color="accent", anim="fade",
                  **{"in": round(tr + 0.15, 3)}))
    for t in cuts[1:]:
        sfx(t, "tick")
    sfx(tm, "pop", 0.8)
    sfx(tr, "pop")
    return {"camera": {"move": "push-in", "amount": 0.03}, "layers": L}


def s_pain(c, d):
    """A staged exchange (not a figure from the test): three messages arrive, each with its sound."""
    L = [hud(c)]
    said = ["这批新品今天能上吗？", "美工那边还在排队。", "那昨天让改的图呢？"]
    if c.portrait:
        b = [(360, 560, 560, BUBBLE_IN), (740, 700, 520, BUBBLE_OUT), (340, 840, 520, BUBBLE_IN)]
        head = c.text("货到了，\n图还在排期", 540, 1140, size=116, style="title", anim="rise")
    else:
        b = [(430, 310, 560, BUBBLE_IN), (720, 450, 520, BUBBLE_OUT), (410, 590, 520, BUBBLE_IN)]
        head = c.text("货到了，\n图还在排期", 1400, 450, size=116, style="title", anim="rise")
    for k, ((x, y, w, col), t) in enumerate(zip(b, said)):
        t_in = round(0.1 + k * 0.6, 3)
        L.append(c.shape(x, y, w, 108, col, radius=30, anim="scale", dur=0.3, ease="back-out", **{"in": t_in}))
        L.append(c.text(t, x, y, size=44, style="body", weight=500, anim="fade", dur=0.25, **{"in": round(t_in + 0.06, 3)}))
        sfx(t_in, "ding", 1.0 if k == 0 else 0.85)
    head["in"] = round(LEAD + 1.25, 3)      # after the third message; "最怕货到了" is being said
    head["dur"] = 0.45
    L.append(head)
    return {"camera": {"move": "drift", "amount": 0.03}, "layers": L}


def s_upload(c, d):
    """The two source photos at full size, then the real screen: the same two loaded, the product text going in."""
    L = [hud(c)]
    t1 = snap(spoken("s3", 1) - 0.1)        # "传进 OPC Seller" -> the main-image page
    if c.portrait:
        L.append(c.text("原图只有这 2 张", 540, 368, size=76, style="title", anim="none"))
        src = [(285, 902, 490), (795, 902, 490)]      # inside the card that replaces them
        view = [(0, 86, 330, 800), (d - t1, 96, 348, 780)]
    else:
        L.append(c.text("原图只有\n这 2 张", c.col, 420, size=100, style="title", anim="none"))
        src = [(955, 480, 590), (1565, 480, 590)]
        view = [(0, 86, 360, 800), (d - t1, 86, 470, 800)]
    for k, (x, y, s) in enumerate(src):
        L.append(c.image(f"src_0{k + 1}.webp", f"原图 {k + 1}", x, y, s, s, anim="none", out=round(t1 + 0.3, 3)))
        L.append(chip(c, f"原图 {'①②'[k]}", x - s / 2 + 86, y - s / 2 + 44, anim="none", out=t1))
    L.append(note(c, "传进 OPC Seller · 填产品资料", 0.3, 640, color="fg"))
    L.append(c.clip("c3", t1, d, d, view, [mark(138, 388, 335, 160, 0.1, 1.1)]))    # the two source photos, loaded
    sfx(t1, "click")
    sfx(t1 + 0.25, "keys", dur=round(min(1.3, d - t1 - 0.6), 2))
    return {"camera": {"move": "static"}, "layers": L}


def s_start(c, d):
    """Real screen: the analysis steps running in the background, then the main images being made."""
    L = [hud(c)]
    t1 = snap(max(spoken("s4", 1) - 0.05, d - 1.28))    # c5a is 1.3 s long and runs to the end of the shot
    if c.portrait:
        L.append(c.text("同类分析，放后台跑", 540, 368, size=68, style="title", anim="rise", dur=0.35, out=t1))
        L.append(c.text("先做图", 540, 368, size=92, style="title", color="accent", anim="rise", dur=0.3,
                        **{"in": t1}))
        v1 = [(0, 440, 460, 900), (t1, 440, 500, 810)]
        v2 = [(0, 944, 297, 1100), (d - t1, 964, 330, 1060)]
    else:
        L.append(c.text("同类分析\n放后台跑", c.col, 400, size=92, style="title", anim="rise", dur=0.35, out=t1))
        L.append(c.text("先做图", c.col, 400, size=124, style="title", color="accent", anim="rise", dur=0.3,
                        **{"in": t1}))
        v1 = [(0, 440, 460, 1000), (t1, 440, 520, 900)]
        v2 = [(0, 944, 297, 1100), (d - t1, 960, 320, 1070)]
    L.append(note(c, f"后台在分析 {FACTS['samples']} 个同类样本 · 全程{FACTS['analysis_run']}", 0.3, 640, color="fg"))
    L.append(c.clip("c4b", 0.0, t1, d, v1, [mark(470, 938, 520, 48, 0.2, t1 + 0.2)]))   # step 4 of 12, running
    L.append(c.clip("c5a", t1, d, d, v2))
    sfx(t1, "click")
    return {"camera": {"move": "static"}, "layers": L}


def s_main_a(c, d):
    """Real screen: the finished results page, moving along its tiles (the wait before it was cut out)."""
    L = [hud(c)]
    if c.portrait:
        L.append(c.text("7 张主图 · 一次出齐", 540, 368, size=68, style="title", anim="none"))
        v = [(0, 160, 470, 930), (d, 1115, 470, 930)]
    else:
        L.append(c.text("7 张主图\n一次出齐", c.col, 420, size=100, style="title", anim="none"))
        v = [(0, 150, 350, 1240), (d, 810, 350, 1240)]
    L.append(c.clip("c5b", 0.0, d, d, v))
    L.append(cut_tag(c, 0.0, d))
    sfx(0.08, "chime")
    return {"camera": {"move": "static"}, "layers": L}


def s_main_b(c, d):
    """Five of the seven at full size, each cut on the word that names it (image 3 is kept for the redraw)."""
    pics = [(MAIN[0][0], "01 白底主图"), (MAIN[3][0], "04 客厅场景"), (MAIN[4][0], "05 材质细节"),
            (MAIN[5][0], "06 尺寸比例"), (MAIN[6][0], "07 两种用法")]
    t = [0.0] + [snap(spoken("s6", k) - 0.06) for k in range(1, 5)]
    L = []
    if c.portrait:
        L.append(hud(c))
        shown = [(p, FULL, t_in) for p, t_in in zip(pics, t)]
    else:
        # 16:9 holds two pictures: it opens with image 2 on the right, and each name replaces one side
        shown = [(pics[0], LEFT, 0.0), ((MAIN[1][0], "02 一物两用"), RIGHT, 0.0), (pics[1], RIGHT, t[1]),
                 (pics[2], LEFT, t[2]), (pics[3], RIGHT, t[3]), (pics[4], LEFT, t[4])]
    for k, ((f, lab), (x, y, s, _), t_in) in enumerate(shown):
        later = [q[2] for q in shown[k + 1:] if q[1] == shown[k][1]]
        end = {"out": later[0]} if later else {}
        L.append(c.image(f, lab, x, y, s, s, anim="none" if t_in == 0 else "fade", dur=0.12, **{"in": t_in}))
        L.append(chip(c, lab, x - s / 2 + 140, y + s / 2 - 50, anim="fade", dur=0.15, **{"in": t_in, **end}))
    for t_in in t[1:]:
        sfx(t_in, "tick")
    return {"camera": {"move": "push-in", "amount": 0.03}, "layers": L}


def s_aplus(c, d):
    """Two A+ modules in turn, each as the desktop cut with its mobile cut, at the widest the frame allows."""
    L = [hud(c)]
    t2 = snap(spoken("s7", 1) + 0.1)        # "也一起出" -> the next module
    fine = f"生成完成：{FACTS['aplus_images']} 张图 · {FACTS['aplus_modules']} 个模块"
    if c.portrait:
        L.append(c.text("A+ 页面 · 电脑端 + 手机端", 540, 368, size=60, style="title", anim="rise", dur=0.35))
        desk, mob = (540, 640, 1040, 426), (540, 1112, 660, 495)
        tags = [("电脑端", 980, 813), ("手机端", 790, 1319)]
        L.append(note(c, fine, 0.3, 0))
    else:
        L.append(c.text("A+ 页面 · 电脑端 + 手机端", 960, 130, size=64, style="title", anim="rise", dur=0.35))
        desk, mob = (640, 520, 1200, 492), (1580, 520, 600, 450)
        tags = [("电脑端", 640, 818), ("手机端", 1580, 797)]
        L.append(c.text(fine, 960, 895, size=34, style="caption", color="muted", anim="fade", **{"in": 0.3}))
    for k, n in enumerate((1, 3)):
        t_in = 0.0 if k == 0 else t2
        kw = {"anim": "none"} if k == 0 else {"anim": "fade", "dur": 0.2, "in": t_in}
        L.append(c.image(f"aplus_0{n}_desktop.jpg", f"A+ 模块 {n} 电脑端", *desk, **kw))
        L.append(c.image(f"aplus_0{n}_mobile.jpg", f"A+ 模块 {n} 手机端", *mob, **kw))
    for text, x, y in tags:
        L.append(chip(c, text, x, y, anim="fade", **{"in": 0.2}))
    sfx(t2, "tick")
    return {"camera": {"move": "push-in", "amount": 0.02}, "layers": L}


def s_redraw(c, d):
    """Real screen: image 3 with the magnifier, the redraw dialog, only tile 3 regenerating, the result."""
    L = [hud(c)]
    t1 = snap(spoken("s8", 1))          # "我不想要" -> the redraw dialog and its prompt
    t2 = snap(spoken("s8", 2))          # "只重画这一张" -> only tile 3 regenerating
    t3 = 4.5                            # the redrawn tile, as "别的不动" ends
    if c.portrait:
        L.append(c.text("第 3 张：这个放大圈不要", 540, 368, size=66, style="title", anim="rise", dur=0.4, out=t2))
        L.append(c.text("只重画这一张", 540, 368, size=84, style="title", color="accent", anim="rise", dur=0.4,
                        **{"in": t2}))
        before = [(0, 890, 500, 900), (1.5, 1041, 720, 600)]
        dialog = [(0, 860, 262, 920), (t2 - t1, 872, 270, 900)]
        regen = [(0, 890, 500, 900), (t3 - t2, 930, 545, 820)]
        after = [(0, 930, 545, 820), (d - t3, 1041, 720, 600)]
        fine = f"其余 6 张没有动 · 重绘 1 次 {FACTS['credits_redraw']} 积分"
    else:
        L.append(c.text("第 3 张：\n这个放大圈不要", c.col, 400, size=78, style="title", anim="rise", dur=0.4, out=t2))
        L.append(c.text("只重画\n这一张", c.col, 380, size=116, style="title", color="accent", anim="rise", dur=0.4,
                        **{"in": t2}))
        before = [(0, 640, 420, 1150), (1.5, 985, 735, 690)]
        dialog = [(0, 540, 250, 1290), (t2 - t1, 556, 256, 1270)]
        regen = [(0, 640, 420, 1150), (t3 - t2, 700, 470, 1030)]
        after = [(0, 700, 470, 1030), (d - t3, 985, 735, 690)]
        fine = f"其余 6 张没有动\n重绘 1 次 {FACTS['credits_redraw']} 积分"
    L.append(note(c, fine, round(t2 + 0.6, 3), 630))
    L.append(c.clip("c8a", 0.0, t1, d, before, [mark(1150, 1026, 144, 144, 0.5, t1 + 0.2, kind="ring", pad=4)]))
    L.append(c.clip("c8b", t1, t2, d, dialog, [
        mark(1656, 549, 110, 40, 0.1, t2 - t1 + 0.2, pad=5),    # 移除左下
        mark(872, 591, 236, 40, 0.1, t2 - t1 + 0.2, pad=5),     # 角的圆形局部放大图
    ]))
    L.append(c.clip("c8c", t2, t3, d, regen))
    L.append(c.clip("c8d", t3, d, d, after))
    L.append(cut_tag(c, t3, d))
    sfx(t1, "click")
    sfx(t2, "click")
    sfx(t3, "chime")
    return {"camera": {"move": "static"}, "layers": L}


def s_compare(c, d):
    """Image 3 before and after the redraw, on screen together.

    Both pictures come from the same resolution (the 'before' exists only as a
    402 px grab of the results page, so the 'after' was reduced to 402 px and
    both enlarged the same way): the difference on screen is the redraw alone.
    """
    L = []
    if c.portrait:
        L.append(hud(c))
        a, b, s = (540, 615), (540, 1175), 540
    else:
        a, b, s = (500, 500), (1420, 500), 860
    spot = (-s / 2 + 0.21 * s, -s / 2 + 0.74 * s, 0.38 * s)       # where the magnifier circle was
    L.append(c.image("cmp_before.jpg", "第 3 张 · 重画前", a[0], a[1], s, s, anim="none"))
    L.append(c.image("cmp_after.jpg", "第 3 张 · 重画后", b[0], b[1], s, s, anim="scale", dur=0.3, ease="back-out",
                     **{"in": 0.2}))
    L.append(ring(c, a[0] + spot[0], a[1] + spot[1], spot[2], "#FF6B5A", anim="fade", dur=0.2, **{"in": 0.3}))
    L.append(ring(c, b[0] + spot[0], b[1] + spot[1], spot[2], GREEN, anim="fade", dur=0.2, **{"in": 0.75}))
    L.append(chip(c, "重画前", a[0] + s / 2 - 90, a[1] - s / 2 + 46, anim="none"))
    L.append(chip(c, "重画后", b[0] + s / 2 - 90, b[1] - s / 2 + 46, color="accent", anim="fade", **{"in": 0.35}))
    sfx(0.2, "pop")
    return {"camera": {"move": "static"}, "layers": L}


def s_proof(c, d):
    """The time is spoken; the credits and their breakdown are on screen only."""
    L = [hud(c)]
    data = [["7 张主图", FACTS["credits_main"]], ["A+ 双端", FACTS["credits_aplus"]],
            ["重绘 1 次", FACTS["credits_redraw"]]]
    fine = "只算出图到改完 · 不含后台属性分析和前期准备"
    t_span = 1.2        # the time lands as "一共六分三十八秒" is being said
    swap = 2.1          # the image strip gives way to the credit breakdown
    cx, ty, by = (540, 1010, 1190) if c.portrait else (1380, 370, 560)
    for k, (f, lab) in enumerate(MAIN):
        L.append(c.image(f, lab, cx - 372 + k * 124, ty, 112, 112, anim="rise", dur=0.35,
                         **{"in": round(0.15 + k * 0.04, 3), "out": swap}))
    for k in range(2):
        L.append(c.image(f"aplus_0{(1, 3)[k]}_desktop.jpg", f"A+ 模块 {(1, 3)[k]}", cx - 216 + k * 432, by, 424, 174,
                         anim="rise", dur=0.35, **{"in": round(0.45 + k * 0.08, 3), "out": swap}))
    # No counting up: a paused frame must never show a figure that is not in the ledger (1,507 or 896).
    # The total is plain text, and tools/compile.py pins the bar labels to their final values while the bars grow.
    total = f"{FACTS['credits_total']:,} 积分"
    t_total = round(swap - 0.15, 3)
    bars = {"data": data, "title": "积分明细", "in": round(swap + 0.05, 3), "dur": 0.8, "ease": "ease-out", "anim": "grow"}
    if c.portrait:
        L.append(c.text("从出图到改完", 540, 392, size=58, style="subtitle", anim="rise", dur=0.4))
        L.append(c.text(FACTS["span"], 540, 610, size=176, style="title", color="accent", anim="scale", dur=0.5,
                        ease="back-out", **{"in": t_span}))
        L.append(c.text(total, 540, 810, size=100, style="title", anim="rise", dur=0.4, **{"in": t_total}))
        L.append({"type": "chart", "kind": "bar", "x": 0.5, "y": round(1100 / c.H, 4), "w": round(860 / c.W, 4),
                  "h": round(400 / c.H, 4), **bars})
        L.append(c.text(fine, 540, 1385, size=38, style="caption", weight=700, box=True, anim="fade", **{"in": 0.5}))
    else:
        L.append(c.text("从出图到改完", 470, 250, size=58, style="subtitle", anim="rise", dur=0.4))
        L.append(c.text(FACTS["span"], 470, 420, size=156, style="title", color="accent", anim="scale", dur=0.5,
                        ease="back-out", **{"in": t_span}))
        L.append(c.text(total, 470, 600, size=92, style="title", anim="rise", dur=0.4, **{"in": t_total}))
        L.append({"type": "chart", "kind": "bar", "x": round(1380 / c.W, 4), "y": round(470 / c.H, 4),
                  "w": round(860 / c.W, 4), "h": round(560 / c.H, 4), **bars})
        L.append(c.text("只算出图到改完\n不含后台属性分析和前期准备", 470, 770, size=38, style="caption", weight=700,
                        box=True, w=760, anim="fade", **{"in": 0.5}))
    sfx(t_span, "thud")
    sfx(swap, "tick")
    return {"camera": {"move": "static"}, "layers": L}


def s_cost(c, d):
    """What the credits come to in money on the monthly plan. Images only; the analysis is priced beside it."""
    L = [hud(c)]
    t_a = round(spoken("s11", 0) + 1.45, 3)     # the figure lands on "二十一块五" (said from 1.5 s into the line)
    t_b = round(spoken("s11", 1), 3)            # "两千块月费"
    t_c = round(spoken("s11", 2) + 0.2, 3)      # "光出图能做九十多套"
    what = f"{FACTS['credits_total']:,} 积分 = 7 张主图 + A+ 双端 + 重绘 1 次"
    plan = f"月费 {FACTS['price_month']} 元 = {FACTS['quota_month'] // 10000} 万积分"
    sets = f"只出图：约 {SETS_MONTH} 套 / 月"
    fine = f"属性分析另计 · 本次 {FACTS['credits_analysis']:,} 积分，约 {ANALYSIS_YUAN} 元"
    if c.portrait:
        x1 = x2 = 540
        y = (400, 610, 790, 1000, 1150, 1385)
        big = 190
    else:
        x1, x2 = 500, 1400
        y = (270, 450, 620, 330, 480, 680)
        big = 170
    L.append(c.text("这一套图，折成钱", x1, y[0], size=58, style="subtitle", anim="rise", dur=0.4))
    L.append(c.text(f"约 {SET_YUAN} 元", x1, y[1], size=big, style="title", color="accent", anim="scale", dur=0.5,
                    ease="back-out", **{"in": t_a}))
    L.append(c.text(what, x1, y[2], size=34, style="caption", color="muted", w=900, anim="fade", **{"in": 0.4}))
    L.append(c.text(plan, x2, y[3], size=60, style="subtitle", anim="rise", dur=0.4, **{"in": t_b}))
    L.append(c.text(sets, x2, y[4], size=92, style="title", anim="rise", dur=0.4, **{"in": t_c}))
    L.append(c.text(fine, x2, y[5], size=36, style="caption", weight=700, box=True, w=900, anim="fade", **{"in": 0.5}))
    sfx(t_a, "thud")
    sfx(t_c, "tick")
    return {"camera": {"move": "static"}, "layers": L}


def s_cta(c, d):
    cx = c.W / 2
    y = (600, 760, 970, 1105, 1215, 1368) if c.portrait else (270, 410, 560, 668, 752, 858)
    L = [
        c.text("OPC Seller", cx, y[0], size=136, style="title", anim="scale", dur=0.5, **{"in": 0.3}),
        c.text("上新，不再等图", cx, y[1], size=78, style="title", color="accent", anim="rise", **{"in": 0.65}),
        c.shape(cx, y[2], 868, 132, GREEN, radius=66, anim="scale", dur=0.4, ease="back-out", **{"in": 0.95}),
        c.shape(cx, y[2], 860, 124, PANEL, radius=62, anim="scale", dur=0.4, ease="back-out", **{"in": 0.95}),
        c.text("拿一款正在等图的新品来试  →", cx, y[2], size=46, style="subtitle", weight=700, anim="fade",
               dur=0.3, **{"in": 1.05}),
        c.text(FACTS["domain"], cx, y[3], size=54, style="subtitle", weight=700, anim="fade", **{"in": 1.3}),
        # the three things the film showed, in the order it showed them
        c.text(f"整套一次出 · 单张可重画 · 一套图约 {SET_YUAN} 元", cx, y[4], size=36, style="caption", color="muted",
               anim="fade", **{"in": 1.5}),
        c.text("除两张原图外，片中商品图均由 OPC Seller 生成 · 录屏为原速，等待处已剪掉\n"
               f"数据取自 {FACTS['test_date']} 实测的积分流水 · 配音为 AI 合成", cx, y[5], size=26, style="caption",
               color="muted", w=min(c.W - 60, 1500), anim="fade", **{"in": 1.7}),
    ]
    return {"camera": {"move": "static"}, "layers": L}


BUILDERS = [s_hook, s_pain, s_upload, s_start, s_main_a, s_main_b, s_aplus, s_redraw, s_compare, s_proof, s_cost,
            s_cta]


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
    shots, sounds, at = [], [], 0.0
    for shot, fn in zip(base["shots"], BUILDERS):
        d = lock[shot["id"]]
        try:
            SFX.clear()
            made = fn(c, d)
            sounds += [{**e, "t": round(at + e["t"], 3), "shot": shot["id"]} for e in SFX if e["t"] < d]
            at += d
            made["layers"] = [backdrop(c)] + made["layers"] + captions(c, shot["id"], shot["vo"], d)
        except ValueError as e:
            print(f"error: {shot['id']}: {e}", file=sys.stderr)
            return 2
        shots.append({"id": shot["id"], "duration": d, "transition": shot["transition"], "vo": shot["vo"],
                      "beat": shot.get("beat", ""), "camera": {**made["camera"], "ease": "ease-in-out"},
                      "layers": made["layers"]})
    scene = {"schema": "scene.v1",
             "meta": {**base["meta"], "aspect": args.aspect, "mode": "greybox", "captions": False},
             "theme": base["theme"], "shots": shots}
    Path(args.out).write_text(json.dumps(scene, ensure_ascii=False, indent=1), encoding="utf-8")
    if args.cues:
        cues, t = [], 0.0
        for sh in shots:
            line = VO[sh["id"]]
            start = round(t + LEAD, 3)
            cues.append({"shot": sh["id"], "shot_start": round(t, 3), "shot_end": round(t + sh["duration"], 3),
                         "start": start, "end": round(start + line["phrases"][-1]["rel_end"], 3),
                         "speech_dur": line["speech_dur"], "speech_end": round(start + line["speech_dur"], 3),
                         "text": sh["vo"], "say": line["say"],
                         "phrases": [{"text": p["text"], "start": round(start + p["rel_start"], 3),
                                      "end": round(start + p["rel_end"], 3)} for p in line["phrases"]]})
            t += sh["duration"]
        note_ = (f"One recorded narration line per shot, placed at start ({LEAD} s after the shot starts). "
                 "speech_dur and the phrase times were measured on the final takes (vo_timing.json); "
                 "end is when the line's last caption leaves. The burned-in captions and captions.srt use the "
                 "same phrase times. The credit total is on screen only and is not spoken.")
        Path(args.cues).write_text(json.dumps({"note": note_, "total_s": round(t, 3), "cues": cues},
                                              ensure_ascii=False, indent=1), encoding="utf-8")
        note_ = ("Interface sounds, placed by the shot layouts in tools/build_scene.py (film time in seconds). "
                 "tools/sfx.py synthesises the track from this list.")
        Path(args.cues).with_name("sfx_cues.json").write_text(json.dumps(
            {"note": note_, "total_s": round(t, 3), "cues": sounds}, ensure_ascii=False, indent=1), encoding="utf-8")
    used = sum(L["out"] - L["in"] - (0.3 if L["out"] < s["duration"] else 0) for s in shots for L in s["layers"]
               if str(L.get("src", "")).startswith("clips/"))
    print(f"{args.out}: {len(shots)} shots, {sum(s['duration'] for s in shots):.2f}s, {args.aspect}, "
          f"{sum(len(s['layers']) for s in shots)} layers, screen recording on screen {used:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
