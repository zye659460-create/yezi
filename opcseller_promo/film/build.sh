#!/usr/bin/env bash
# build.sh — beats → scene on the locked timing → lint → compiled pages, for both aspects.
# Before the first run, cut the recording clips (they are not in the repository):
#   python3 tools/cut_clips.py --src /path/to/the/screen-recording.mp4
# Rendering and the final conform are separate steps (see render.sh).
set -euo pipefail
cd "$(dirname "$0")"
python3 tools/cjk_run.py beat_board --brief brief.json --beats beats.json --out beats_scene.json
python3 tools/build_scene.py --beats-scene beats_scene.json --lock timing_lock.json --aspect 9:16 --out scene.json --cues vo_cues.json
python3 tools/build_scene.py --beats-scene beats_scene.json --lock timing_lock.json --aspect 16:9 --out scene_16x9.json
python3 tools/cjk_run.py motion_linter --scene scene.json
python3 tools/cjk_run.py motion_linter --scene scene_16x9.json
python3 tools/compile.py --scene scene.json --offline --out animatic.html
python3 tools/compile.py --scene scene.json --mode final --offline --out final.html
python3 tools/compile.py --scene scene_16x9.json --offline --out animatic_16x9.html
python3 tools/compile.py --scene scene_16x9.json --mode final --offline --out final_16x9.html
