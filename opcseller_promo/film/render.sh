#!/usr/bin/env bash
# render.sh — the six silent cuts: three openings, each in 9:16 and 16:9. Run build.sh c, a and b first.
# Version c is rendered in full. For a and b only shot 1 is rendered; the other frames are c's, moved by the
# difference in length of the first shot, so the three films are the same picture for picture after it.
#
# Sound is added afterwards (numpy needed for the two Python steps):
#   tools/sfx.py sfx_cues.json sfx.wav · tools/music.py music.wav --total … --start … · tools/mix.sh …
set -euo pipefail
cd "$(dirname "$0")"
R=../../.claude/skills/video-animatic/scripts/frame_renderer.py
cut() { python3 tools/cjk_run.py conform --render "$1/render.json" --scene "$2" --out "OPCSeller实测_v9$3_无声.mp4" --run 2>&1 | grep -E "PASS|FAIL|rror"; }
full() {  # frames dir, scene stem, page stem, label
  rm -rf "$1"; python3 "$R" --html "$3.html" --out "$1" --backend node > "$1.log" 2>&1
  cut "$1" "$2.json" "C_$4"
}
openings() {
  for h in a b; do
    rm -rf "$1_$h"; python3 "$R" --html "$3_$h.html" --out "$1_$h" --shots s1 --backend node > "$1_$h.log" 2>&1
    python3 tools/share_frames.py "$1" "$1_$h"
    cut "$1_$h" "$2_$h.json" "$(echo $h | tr ab AB)_$4"
  done
}
P="frames scene final 竖版9x16"; L="frames_16x9 scene_16x9 final_16x9 横版16x9"
full $P & full $L & wait
cp captions.srt captions_c.srt           # conform writes captions.srt every time; the kept one is version c's
openings $P & openings $L & wait
mv captions_c.srt captions.srt
