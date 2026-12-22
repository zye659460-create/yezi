#!/usr/bin/env bash
# mix.sh narration.wav sfx.wav music.wav out.wav — the film's sound track, 48 kHz stereo.
# Narration at -16 LUFS; the interface sounds as synthesised; the music at -27 LUFS, lowered by the narration.
set -euo pipefail
V="$1"; S="$2"; M="$3"; OUT="$4"; T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
ffmpeg -nostdin -v error -y -i "$V" -af "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000" -ac 2 "$T/v.wav"
ffmpeg -nostdin -v error -y -i "$M" -af "loudnorm=I=-27:TP=-6:LRA=11,aresample=48000" -ac 2 "$T/m.wav"
ffmpeg -nostdin -v error -y -i "$T/v.wav" -i "$S" -i "$T/m.wav" -filter_complex \
"[0:a]asplit=2[v][key];[2:a][key]sidechaincompress=threshold=0.02:ratio=4:attack=30:release=450:makeup=1[m];\
[1:a]aformat=channel_layouts=stereo[s];[v][s][m]amix=inputs=3:normalize=0,alimiter=limit=0.89:level=false" -ar 48000 "$OUT"
