#!/usr/bin/env bash
# 倒着下的雨 — 成片帧序列 1..192（1920x1080, 24 fps, EEVEE 32 spp） + H.264 MP4
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
cd "$ROOT"
mkdir -p final frames
"$BLENDER" --background --factory-startup --python rain_loop.py -- --mode final-frames --width 1920 --height 1080 --samples 32 --engine eevee --crf 17 2>&1 | tee final/render_final.log
echo 'Final frames: frames/final_1920x1080/rain_0001.png .. rain_0192.png'
echo 'Final movie : final/rain_loop_8s_1920x1080_24fps.mp4'
