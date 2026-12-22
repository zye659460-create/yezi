#!/usr/bin/env python3
"""cjk_run.py — run a video-* skill script with Chinese-aware timing.

The skill scripts time text by whitespace-separated words (150 wpm narration,
180 wpm reading). A Chinese sentence has no spaces, so it counts as one word
and every timing check passes without checking anything. This wrapper loads
the skill script unchanged and swaps in a word counter that also counts Han
characters, then hands over to the script's own main().

Pace used: narration at 4.5 Han characters a second, the pace the project's
storyboard documents already use. The scripts assume 2.5 words a second, so
one Han character counts as 2.5 / 4.5 = 0.556 words. Reading speed then comes
out at 5.4 characters a second (3 words a second), inside the usual 4-6 range
for Chinese subtitles.

For conform.py it also replaces the caption splitter: the original wraps at
42 Latin characters, which is one over-long line in Chinese. Cues here are at
most 16 Han characters and break at punctuation.

Usage:
  cjk_run.py beat_board    --brief film/brief.json --beats film/beats.json --out film/beats_scene.json
  cjk_run.py motion_linter --scene film/scene.json
  cjk_run.py conform       --render film/frames/render.json --scene film/scene.json --out film/cut.mp4 --run
"""
from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[3] / ".claude" / "skills"
SCRIPTS = {
    "beat_board": SKILLS / "video-beat-board" / "scripts" / "beat_board.py",
    "motion_linter": SKILLS / "video-animatic" / "scripts" / "motion_linter.py",
    "conform": SKILLS / "video-conform" / "scripts" / "conform.py",
}

HAN = re.compile(r"[\u3400-\u9fff]")
CJK_PUNCT = re.compile(r"[\u3000-\u303f\uff00-\uffef·—…“”‘’→]")
HAN_PER_WORD = 4.5 / 2.5  # 1.8 Han characters are spoken in the time of one English word
MAX_CUE = 16              # Han characters per caption cue


def words(text: str) -> float:
    """Word-equivalents: Han characters at 1.8 per word, other tokens as the scripts count them."""
    text = text or ""
    han = len(HAN.findall(text))
    rest = CJK_PUNCT.sub(" ", HAN.sub(" ", text))
    latin = sum(max(1.0, len(w) / 6) if len(w) > 12 else 1.0 for w in re.split(r"\s+", rest) if w)
    return han / HAN_PER_WORD + latin


def width(text: str) -> float:
    """Display width in Han-character units: a Latin letter, digit or space is about half a Han character."""
    return sum(1.0 if HAN.match(ch) or CJK_PUNCT.match(ch) else 0.5 for ch in text)


def halve(clause: str) -> list[str]:
    """Split an over-long clause into balanced parts, never inside a Latin word or number."""
    n = -(-width(clause) // MAX_CUE)
    if n <= 1:
        return [clause]
    target, parts, cur = width(clause) / n, [], ""
    for tok in re.findall(r"[A-Za-z0-9+]+|\s+|.", clause):
        if cur.strip() and width(cur) + width(tok) / 2 > target and len(parts) < n - 1:
            parts.append(cur)
            cur = ""
        cur += tok
    parts.append(cur)
    return [x.strip() for x in parts if x.strip()]


def split_cues(vo: str) -> list[str]:
    """Break a narration line into caption cues at punctuation, none wider than MAX_CUE Han characters.

    A cue never runs across the end of a sentence.
    """
    cues = []
    for sentence in re.split(r"(?<=[。？！?!])", vo.strip()):
        cur = ""
        for cl in (x for x in re.split(r"(?<=[，：；、,:;])", sentence) if x.strip()):
            if cur and width(cur) + width(cl) > MAX_CUE:
                cues.append(cur)
                cur = ""
            if width(cl) > MAX_CUE:
                if cur:
                    cues.append(cur)
                    cur = ""
                cues.extend(halve(cl))
            else:
                cur += cl
        if cur:
            cues.append(cur)
    return [x.strip().rstrip("，。：；、,.:; ") for x in cues]


def make_srt(ts):
    def srt_from_shots(shots: list) -> str:
        out, t, n = [], 0.0, 0
        for s in shots:
            d = float(s["duration"])
            vo = (s.get("vo") or "").strip()
            if vo:
                cues = split_cues(vo)
                total = sum(words(c) for c in cues) or 1.0
                start = t
                for c in cues:
                    span = d * words(c) / total
                    n += 1
                    out.append(f"{n}\n{ts(start + 0.05)} --> {ts(max(start + span - 0.05, start + 0.15))}\n{c}\n")
                    start += span
            t += d
        return "\n".join(out)
    return srt_from_shots


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in SCRIPTS:
        print(f"usage: cjk_run.py {{{'|'.join(SCRIPTS)}}} [script arguments]", file=sys.stderr)
        return 2
    name = sys.argv[1]
    path = SCRIPTS[name]
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if hasattr(mod, "words"):
        mod.words = words
    if name == "conform":
        mod.srt_from_shots = make_srt(mod.ts)
    sys.argv = [str(path)] + sys.argv[2:]
    return mod.main()


if __name__ == "__main__":
    sys.exit(main())
