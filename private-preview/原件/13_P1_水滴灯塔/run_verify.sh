#!/usr/bin/env bash
# 倒着下的雨 — 第1帧与第193帧的状态摘要 + 探测静帧（不进成片）
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
cd "$ROOT"
mkdir -p qa
"$BLENDER" --background --factory-startup --python rain_loop.py -- --mode verify --width 960 --height 540 --samples 32 --engine eevee 2>&1 | tee qa/verify.log
echo 'State proof: qa/seam_state_check.json'
echo 'Probe stills: qa/seam_probe_f0001.png, qa/seam_probe_f0193.png'
