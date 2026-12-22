#!/usr/bin/env bash
# render.sh — compiled pages → frames → the two silent review cuts. Run build.sh first.
set -euo pipefail
cd "$(dirname "$0")"
RENDER=../../.claude/skills/video-animatic/scripts/frame_renderer.py
python3 "$RENDER" --html final.html --out frames --backend node
python3 "$RENDER" --html final_16x9.html --out frames_16x9 --backend node
python3 tools/cjk_run.py conform --render frames_16x9/render.json --scene scene_16x9.json --out "OPCSeller实测_v2_横版16x9_无声审片.mp4" --run
python3 tools/cjk_run.py conform --render frames/render.json --scene scene.json --out "OPCSeller实测_v2_竖版9x16_无声审片.mp4" --run
