#!/usr/bin/env python3
"""compile.py — run timeline_compiler.py, then add what the stock page lacks.

The skill script itself is not changed; all arguments pass straight through.
After it has written the page, this wrapper adds:

CSS
1. The stock page positions a text layer with `left` and no width, so the
   browser shrinks the box to the space to the right of its anchor. A line
   centred at x = 0.5 therefore wraps at half the canvas width (540 px on a
   1080 px vertical canvas), whatever `w` says. `width: max-content` lets the
   line run to its `w` limit before it wraps.
2. Product images get a small corner radius, so they do not read as slides.
3. A screen-recording clip (an image layer whose src is a video) is drawn as a
   window card: rounded corners, hairline border, soft shadow.

Script (final mode only; the greybox page has no video elements)
4. `view` on a clip layer: a list of [t, x, y, w] keyframes, in seconds from
   the layer's `in` and in pixels of the ORIGINAL recording. The card shows
   that rectangle of the recording (height follows the card's shape), and
   moves between keyframes with an ease-in-out. Two keyframes at the same
   time make a cut. This is how the slow punch-ins are done: the clip file
   is cropped once, to the widest area that may be shown, and the view moves
   inside it. `crop` on the layer is that file's [w, h, x, y] in the recording.
5. `marks` on a clip layer: boxes or rings pinned to a place in the
   recording, so a highlight stays on its line while the view moves. A mark
   fades in and out; `hard` makes it end on its last frame instead, for a
   mark that must be gone the moment the view cuts away.
6. The stock page starts drawing before a video has decoded its first frame,
   which leaves the first frame of a clip black. The page now waits for
   every video to be ready.
7. The stock bar chart counts each value label up while its bar grows, so a
   paused frame can show a figure that is in no source (896 on the way to
   898). The labels now show their final value from the moment they appear;
   the bars still grow.

Usage:
  compile.py --scene film/scene.json --mode final --offline --out film/final.html
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

COMPILER = (Path(__file__).resolve().parents[3] / ".claude" / "skills" / "video-animatic" / "scripts"
            / "timeline_compiler.py")
CSS = """<style>
  /* added by film/tools/compile.py */
  .txt { width: max-content; }
  .cam > div:has(> img) { border-radius: 14px; }
  .cam > div:has(> video) { border-radius: 26px; background: #000;
    box-shadow: 0 0 0 2px rgba(255,255,255,0.14), 0 26px 70px rgba(0,0,0,0.7); }
  .cam > div > video { position: absolute; left: 0; top: 0; max-width: none; transform-origin: 0 0; }
  .mark { position: absolute; box-sizing: border-box; pointer-events: none; }
  .mark.box { border: 4px solid #1CC460; border-radius: 12px; box-shadow: 0 0 0 6px rgba(28,196,96,0.22); }
  .mark.ring { border: 6px solid #1CC460; border-radius: 50%; box-shadow: 0 0 0 7px rgba(28,196,96,0.22); }
</style>
</head>"""
JS = r"""<script>
/* added by film/tools/compile.py: moving views and pinned marks for screen-recording clips */
(function () {
  const S = window.__scene, W = S.meta.width, H = S.meta.height;
  const isVideo = L => (L.type === 'image' || L.type === 'plate') && /\.(mp4|webm|mov)$/i.test(L.src || '');
  const ease = p => p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const els = [...document.querySelectorAll('.shot')];
  const recs = [];
  let t0 = 0;
  S.shots.forEach((s, i) => {
    const vids = [...els[i].querySelectorAll('video')];
    let k = 0;
    s.layers.forEach(L => {
      if (!isVideo(L) || S.meta.mode === 'greybox') return;
      const v = vids[k++];
      if (!v || !L.view || !L.crop) return;
      const box = v.parentElement, bw = L.w * W;
      const [cw, ch, cx, cy] = L.crop;
      v.style.width = cw + 'px'; v.style.height = ch + 'px'; v.style.objectFit = 'fill';
      const marks = (L.marks || []).map(m => {
        const d = document.createElement('div');
        d.className = 'mark ' + (m.kind || 'box'); box.appendChild(d);
        return {m, d};
      });
      const start = t0, kf = L.view;
      recs.push(t => {
        const lt = t - start - (L.in || 0);
        let a = kf[0], b = kf[0];
        for (let j = 0; j < kf.length; j++) { if (kf[j][0] <= lt) { a = kf[j]; b = kf[Math.min(j + 1, kf.length - 1)]; } }
        const p = b[0] > a[0] ? ease(clamp((lt - a[0]) / (b[0] - a[0]), 0, 1)) : 0;
        const x = a[1] + (b[1] - a[1]) * p, y = a[2] + (b[2] - a[2]) * p, w = a[3] + (b[3] - a[3]) * p;
        const sc = bw / w;
        v.style.transform = `translate(${(cx - x) * sc}px, ${(cy - y) * sc}px) scale(${sc})`;
        marks.forEach(({m, d}) => {
          const on = lt >= m.in && lt < m.out;
          d.style.visibility = on ? 'visible' : 'hidden';
          if (!on) return;
          const pad = (m.pad ?? 8);
          d.style.left = ((m.x - x) * sc - pad) + 'px'; d.style.top = ((m.y - y) * sc - pad) + 'px';
          d.style.width = (m.w * sc + 2 * pad) + 'px'; d.style.height = (m.h * sc + 2 * pad) + 'px';
          d.style.opacity = Math.min(clamp((lt - m.in) / 0.2, 0, 1), m.hard ? 1 : clamp((m.out - lt) / 0.2, 0, 1));
        });
      });
    });
    t0 += s.duration;
  });
  // bar-chart value labels: the final figure from the first frame, never a count on the way up
  S.shots.forEach((s, i) => {
    const charts = [...els[i].querySelectorAll('svg')];
    let k = 0;
    s.layers.forEach(L => {
      if (L.type !== 'chart') return;
      const svg = charts[k++];
      if (!svg || (L.kind || 'bar') !== 'bar') return;
      const vals = [...svg.querySelectorAll('text[font-weight="700"]')];
      const d = L.decimals || 0;
      const final = (L.data || []).map(r => (L.prefix || '') + Number(r[1]).toLocaleString('en-US',
        {minimumFractionDigits: d, maximumFractionDigits: d}) + (L.suffix || ''));
      recs.push(() => vals.forEach((el, j) => { if (el.textContent && final[j] !== undefined) el.textContent = final[j]; }));
    });
  });
  const apply = t => recs.forEach(f => f(t));
  const seek = window.__seek;
  window.__seek = async t => { const r = await seek(t); apply(r); return r; };
  const ready = window.__ready;
  window.__ready = (async () => {
    await ready;
    await Promise.all([...document.querySelectorAll('video')].map(v => v.readyState >= 2 ? 1
      : new Promise(r => { v.addEventListener('loadeddata', r, {once: true}); v.addEventListener('error', r, {once: true}); })));
    apply(0);
    return true;
  })();
  const scrub = document.getElementById('scrub');
  if (scrub && !new URLSearchParams(location.search).has('render')) {
    const tick = () => { apply(parseFloat(scrub.value) || 0); requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
  }
})();
</script>
</body>"""


def main() -> int:
    args = sys.argv[1:]
    if "--out" not in args:
        print("error: pass --out so the page can be patched", file=sys.stderr)
        return 2
    r = subprocess.run([sys.executable, str(COMPILER), *args])
    if r.returncode != 0:
        return r.returncode
    out = Path(args[args.index("--out") + 1])
    page = out.read_text(encoding="utf-8")
    if page.count("</head>") != 1 or page.count("</body>") != 1:
        print(f"error: {out} does not look like a compiled page", file=sys.stderr)
        return 2
    out.write_text(page.replace("</head>", CSS).replace("</body>", JS), encoding="utf-8")
    print(f"patched: {out} (text width, image corners, clip views and marks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
