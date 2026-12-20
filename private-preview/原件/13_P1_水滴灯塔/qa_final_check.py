#!/usr/bin/env python3
"""Final-film checks for 倒着下的雨: PNG series + MP4 + contact sheet.

Run: python3 qa_final_check.py
Requires Pillow/numpy plus imageio_ffmpeg's bundled ffmpeg (system Python 3.9 paths on this machine).
"""
import os, sys, json, math, hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

try:
    import imageio_ffmpeg
except ModuleNotFoundError:
    sys.path.insert(0, os.path.expanduser("~/Library/Python/3.9/lib/python/site-packages"))
    import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent
PNG_DIR = ROOT / "frames" / "final_1920x1080"
MP4 = ROOT / "final" / "rain_loop_8s_1920x1080_24fps.mp4"
OUT = ROOT / "qa" / "final_qa_report.json"
LOOP_FRAMES = 192

def rgb_mae(a, b):
    return float(np.mean(np.abs(a.astype(np.float32) - b.astype(np.float32))))

def psnr(a, b):
    mse = float(np.mean((a.astype(np.float32) - b.astype(np.float32)) ** 2))
    return float("inf") if mse == 0 else 20.0 * math.log10(255.0 / math.sqrt(mse))

def main():
    names = sorted(p.name for p in PNG_DIR.glob("rain_*.png"))
    expected = [f"rain_{i:04d}.png" for i in range(1, LOOP_FRAMES + 1)]
    missing = [n for n in expected if n not in names]
    extra = [n for n in names if n not in expected]
    sizes = {}
    hashes = {}
    for n in names:
        p = PNG_DIR / n
        with Image.open(p) as im:
            sizes[n] = im.size
        hashes[n] = hashlib.md5(p.read_bytes()).hexdigest()
    dims_ok = all(s == (1920, 1080) for s in sizes.values())
    unique_count = len(set(hashes.values()))
    png_report = {
        "dir": str(PNG_DIR), "png_count": len(names), "expected_count": LOOP_FRAMES,
        "missing": missing, "extra_filename_like_0193": extra,
        "all_1920x1080": dims_ok, "unique_md5_count": unique_count,
        "all_unique": unique_count == len(names),
        "frame_0193_in_sequence": "rain_0193.png" in names,
    }

    gen = imageio_ffmpeg.read_frames(str(MP4))
    meta = next(gen)
    w, h = meta["size"]
    count = 0
    first = None
    last = None
    for raw in gen:
        if isinstance(raw, bytes):
            arr = np.frombuffer(raw, dtype=np.uint8).reshape(h, w, 3)
            if count == 0:
                first = arr.astype(np.float32)
            last = arr.astype(np.float32)
            count += 1
    fps = int(meta.get("fps", 24))
    movie_report = {
        "file": str(MP4), "bytes": os.path.getsize(MP4), "decode_meta": meta,
        "decoded_frame_count": count, "width": w, "height": h, "fps": fps,
        "duration_seconds": float(meta.get("duration", count / fps)),
        "expected_frames": LOOP_FRAMES, "expected_duration_seconds": LOOP_FRAMES / fps,
        "frame_count_ok": count == LOOP_FRAMES,
        "duration_ok": abs(float(meta.get("duration", count / fps)) - LOOP_FRAMES / fps) < 0.05,
    }
    def png_rgb(n):
        return np.array(Image.open(PNG_DIR / n).convert("RGB")).astype(np.float32)
    dec_first = first
    dec_last = last
    src_first = png_rgb("rain_0001.png")
    src_last = png_rgb("rain_0192.png")
    ra = abs(dec_first - src_first)
    rb = abs(dec_last - src_last)
    movie_report["decoded_frame0_vs_png_0001"] = {
        "rgb_mae_0_255": round(float(ra.mean()), 4), "psnr_db": round(psnr(dec_first, src_first), 2),
        "max_abs_diff": int(np.max(np.abs(dec_first.astype(np.int16) - src_first.astype(np.int16)))),
    }
    movie_report["decoded_frame191_vs_png_0192"] = {
        "rgb_mae_0_255": round(float(rb.mean()), 4), "psnr_db": round(psnr(dec_last, src_last), 2),
        "max_abs_diff": int(np.max(np.abs(dec_last.astype(np.int16) - src_last.astype(np.int16)))),
    }

    # 8-panel contact sheet across the cycle (PNG source frames)
    picks = [1, 25, 49, 73, 97, 121, 145, 169]
    tile_w, tile_h = 600, 338   # 16:9-ish (600*9/16 = 337.5)
    cols = 4
    top = 48
    sheet = Image.new("RGB", (cols * tile_w, (len(picks) // cols) * (tile_h + 36) + top), (8, 10, 14))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 18)
        small = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 15)
    except Exception:
        font = ImageFont.load_default(); small = font
    d.text((12, 8), "RAIN FALLING BACKWARDS | final 192-frame film (1-192, 8.0 s, 24 fps, 1920x1080) | sampled final frames, no frame 193",
           fill=(232, 223, 203), font=small)
    d.line([(12, 29), (cols * tile_w - 12, 29)], fill=(138, 105, 68), width=1)
    for k, f in enumerate(picks):
        r, c = divmod(k, cols)
        x, y = c * tile_w, top + r * (tile_h + 36)
        with Image.open(PNG_DIR / f"rain_{f:04d}.png") as im:
            thumb = im.convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x, y))
        d.rectangle([x, y + tile_h, x + tile_w - 1, y + tile_h + 35], fill=(15, 18, 24))
        d.text((x + 8, y + tile_h + 7), f"Final frame {f:03d}  (scene time {(f-1)/24:.2f} s)", fill=(238, 228, 206), font=font)
    sheet_path = ROOT / "qa" / "final_contact_sheet.png"
    sheet.save(sheet_path)

    seam = json.loads((ROOT / "qa" / "seam_state_check.json").read_text())
    seam_ok = seam.get("all_animated_geometry_equal") is True and seam.get("camera_identical") is True
    overall = png_report["png_count"] == LOOP_FRAMES and not missing and not extra and dims_ok and png_report["all_unique"] \
              and movie_report["frame_count_ok"] and movie_report["duration_ok"] and seam_ok \
              and movie_report["decoded_frame0_vs_png_0001"]["psnr_db"] > 30 and movie_report["decoded_frame191_vs_png_0192"]["psnr_db"] > 30
    report = {
        "title": "倒着下的雨 — final deliverable QA",
        "png_series": png_report, "final_movie": movie_report,
        "seam_geometry_state": {"all_animated_geometry_equal_frame_1_vs_193": seam_ok,
                                "combined_sha256": seam.get("frame_1", {}).get("combined_sha256")},
        "contact_sheet": str(sheet_path),
        "verdict": "FINAL OK" if overall else "FINAL REVIEW",
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
