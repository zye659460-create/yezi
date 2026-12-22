#!/usr/bin/env bash
# build.sh [a|b|c] — beats → scene on the locked timing → lint → compiled pages, for both aspects.
# The letter picks the opening (openings.json); c is the default. Everything after shot 1 is the same.
# Before the first run, cut the recording clips (they are not in the repository):
#   python3 tools/cut_clips.py --src /path/to/the/screen-recording.mp4
# Rendering and the final conform are separate steps (see render.sh).
set -euo pipefail
cd "$(dirname "$0")"
H="${1:-c}"; T=""; [ "$H" = c ] || T="_$H"
# beat_board plans with an estimated speaking rate (it needs about 3 s more than the recording took), so it gets
# that much room; build_scene.py then holds the film to brief.json and the measured shot lengths.
PLAN="$(mktemp --suffix=.json)"; trap 'rm -f "$PLAN"' EXIT
python3 -c 'import json,sys; b=json.load(open("brief.json",encoding="utf-8")); b["duration_s"]+=3; json.dump(b,open(sys.argv[1],"w",encoding="utf-8"),ensure_ascii=False)' "$PLAN"
python3 tools/cjk_run.py beat_board --brief "$PLAN" --beats beats.json --out beats_scene.json
one() {  # aspect, scene file, page suffix
  python3 tools/build_scene.py --beats-scene beats_scene.json --lock timing_lock.json --aspect "$1" --hook "$H" --out "$2" ${4:+--cues "$4"}
  python3 tools/cjk_run.py motion_linter --scene "$2"
  python3 tools/compile.py --scene "$2" --mode final --offline --out "final$3.html"
}
one 9:16 "scene$T.json" "$T" "vo_cues$T.json"
one 16:9 "scene_16x9$T.json" "_16x9$T"
