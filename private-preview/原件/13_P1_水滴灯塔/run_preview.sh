#!/usr/bin/env bash
# 倒着下的雨 — 连续两遍低清循环预览（960x540, 24 fps, 384 帧 = 16 s）
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
cd "$ROOT"
mkdir -p preview
"$BLENDER" --background --factory-startup --python rain_loop.py -- --mode preview --width 960 --height 540 --samples 24 --loops 2 2>&1 | tee preview/render_preview.log
echo 'Preview written:' preview/rain_loop_preview_2loops_960x540_24fps.mp4
