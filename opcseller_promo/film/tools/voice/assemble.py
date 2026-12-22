"""Turn the cut passages into the film's timing files, for all three openings.
Usage: assemble.py film_dir voice_dir '{"s5": 0.3, ...}'   (voice_dir holds body/, ha/, hb/, hc/ from passage.py)
Shot length = speech + the speaker's own pause + the extra picture time asked for."""
import json, pathlib, sys
film, vdir = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); extra = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
LEAD, PASSAGE_GAP, MIN_GAP = 0.15, 0.45, 0.28
rd = lambda p: json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
def wr(p, d, n=1): pathlib.Path(p).write_text(json.dumps(d, ensure_ascii=False, indent=n), encoding="utf-8")
body = rd(vdir / "body/passages.json"); hooks = {k: rd(vdir / f"h{k}/passages.json")["s1"] for k in "abc"}
beats = rd(film / "beats.json"); vos = {f"s{k + 1}": b["vo"] for k, b in enumerate(beats)}; names = rd(film / "openings.json")
def line(s, i, vo, key):
    gap = max(PASSAGE_GAP if i["gap_after"] is None else i["gap_after"], MIN_GAP)
    d = round(round((i["speech_dur"] + gap + extra.get(key, 0.0)) * 30) / 30, 4)
    ph = [dict(p) for p in i["phrases"]]; ph[-1]["rel_end"] = int(min(ph[-1]["rel_end"], d - LEAD) * 100) / 100
    return {"shot": s, "wav": f"line_{s}.wav", "say": vo, "speech_dur": round(min(i["speech_dur"], d - LEAD - 0.1), 2), "phrases": ph}, d
lines, dur = [], {}
for s, vo in vos.items():
    l, d = line(s, hooks["c"] if s == "s1" else body[s], vo, s); lines.append(l); dur[s] = d
ops = {k: line("s1", hooks[k], names[k]["vo"], "s1" + k) for k in "ab"}
vt = rd(film / "vo_timing.json"); vt["lines"] = lines; vt["openings"] = {k: v[0] for k, v in ops.items()}; wr(film / "vo_timing.json", vt)
lk = rd(film / "timing_lock.json"); lk["durations"] = dur; lk["openings"] = {k: v[1] for k, v in ops.items()}; wr(film / "timing_lock.json", lk)
br = rd(film / "brief.json"); br["duration_s"] = round(sum(dur.values()), 4); wr(film / "brief.json", br, 2)
for k in "abc":
    first = dur["s1"] if k == "c" else ops[k][1]; t, place = 0.0, []
    for s in vos:
        i = hooks[k] if s == "s1" else body[s]
        place.append({"shot": s, "wav": str(vdir / (f"h{k}" if s == "s1" else "body") / f"line_{s}.wav"), "at": round(t + LEAD - i["onset"], 3)})
        t += first if s == "s1" else dur[s]
    wr(vdir / f"place_{k}.json", {"total": round(t, 4), "place": place}); print(k, "total", round(t, 2), "s1", first)
print(dur)
