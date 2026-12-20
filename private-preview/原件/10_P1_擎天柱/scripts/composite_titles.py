#!/usr/bin/env python3
"""Design the EMBER SIGNAL title slate and composite it onto rendered frames with fade-in/out and tail darkening.
Input frames: renders/frames/frame_%04d.png (raw EEVEE output, 1280x536).
Overlay frames: renders/frames_overlay/frame_%04d.png. Title alpha follows ember_spec.TITLE_*; tail darkening follows TAIL_DARK_*."""
import os, sys, math, time, argparse
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path: sys.path.insert(0, SCRIPT_DIR)
import ember_spec as S

W, H = S.RES_X, S.RES_Y
SS = 2  # supersample for crisp typography
TITLE_FONT = '/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf'
SECOND_FONT = '/System/Library/Fonts/Avenir Next.ttc'

def sstep(x):
    x = max(0.0, min(1.0, x)); return 3*x*x - 2*x*x*x

def tracked_width(text, font, tracking):
    return sum(font.getlength(ch) for ch in text) + tracking * max(0, len(text) - 1)

def draw_tracked(draw, text, font, x, y, tracking, fill, shadow=True):
    # x,y are left-baseline in supersampled pixels
    if shadow:
        xx = x; sh = (0, 0, 0, 150)
        for ch in text:
            draw.text((xx + 4, y + 3), ch, font=font, fill=sh, anchor='ls'); xx += font.getlength(ch) + tracking
    xx = x
    for ch in text:
        draw.text((xx, y), ch, font=font, fill=fill, anchor='ls'); xx += font.getlength(ch) + tracking
    return xx - tracking - x

def make_overlay():
    Ws, Hs = W * SS, H * SS
    layer = Image.new('RGBA', (Ws, Hs), (0, 0, 0, 0))
    # Feathered dark wash inside right negative space (x 786..1270, y 120..282); keeps title legible without a hard box.
    mask = Image.new('L', (Ws, Hs), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle((786 * SS, 116 * SS, 1276 * SS, 286 * SS), radius=34 * SS, fill=190)
    mask = mask.filter(ImageFilter.GaussianBlur(38 * SS))
    wash = Image.new('RGBA', (Ws, Hs), (3, 8, 14, 255))
    wash.putalpha(mask)
    layer = Image.alpha_composite(layer, wash)
    d = ImageDraw.Draw(layer)
    BLOCK_X = 812 * SS
    # Amber opening marker + hairline
    amber = (242, 155, 78, 255)
    d.rectangle((BLOCK_X, 139 * SS, BLOCK_X + 44 * SS, 142 * SS), fill=amber)
    # Main title: EMBER SIGNAL
    f1 = ImageFont.truetype(TITLE_FONT, 46 * SS)
    w1 = draw_tracked(d, 'EMBER SIGNAL', f1, BLOCK_X, 190 * SS, 11 * SS, (240, 243, 241, 255))
    # Hairline rule under main title, cool grain
    d.rectangle((BLOCK_X, 201 * SS, BLOCK_X + int(w1) - 1 * SS, 202 * SS), fill=(125, 190, 214, 170))
    # Secondary line: OPTIMUS PRIME (Avenir Next Medium letter-spaced)
    f2 = ImageFont.truetype(SECOND_FONT, 26 * SS, index=5)
    w2 = draw_tracked(d, 'OPTIMUS PRIME', f2, BLOCK_X + 1 * SS, 245 * SS, 9 * SS, (225, 232, 232, 255))
    # Third line: terminal locator, slightly smaller and cooler
    f3 = ImageFont.truetype(SECOND_FONT, 17 * SS, index=5)
    w3 = draw_tracked(d, 'HAWTHORN TERMINAL / 07', f3, BLOCK_X + 1 * SS, 272 * SS, 5 * SS, (170, 190, 198, 245))
    # small amber terminal dot at right of third line? keep minimal: a tiny ember tick before the third line
    d.rectangle((BLOCK_X, 259 * SS, BLOCK_X + 8 * SS, 261 * SS), fill=amber)
    print('title widths (final px): main %.1f, second %.1f, third %.1f' % (w1 / SS, w2 / SS, w3 / SS))
    out = layer.resize((W, H), Image.Resampling.LANCZOS)
    os.makedirs(os.path.join(ROOT, 'assets'), exist_ok=True)
    out.save(os.path.join(ROOT, 'assets/title_ember_overlay.png'))
    # readable crop of the title slate for review
    preview_bg = Image.new('RGB', (W, H), (8, 12, 18))
    preview_bg.paste(out, (0, 0), out)
    preview_bg.crop((770, 100, 1280, 300)).save(os.path.join(ROOT, 'renders/review/title_slate_preview.png'))
    return out

TITLE_LAYER = None

def frame_alpha(f):
    t = S.time_at(f)
    if t < S.TITLE_IN_START or t > S.TITLE_OUT_END: return 0.0
    a_in = sstep((t - S.TITLE_IN_START) / (S.TITLE_IN_END - S.TITLE_IN_START))
    a_out = 1.0 if t <= S.TITLE_OUT_START else 1.0 - sstep((t - S.TITLE_OUT_START) / (S.TITLE_OUT_END - S.TITLE_OUT_START))
    return max(0.0, min(a_in, a_out))

def tail_factor(f):
    t = S.time_at(f)
    if t <= S.TAIL_DARK_START: return 1.0
    s = sstep((t - S.TAIL_DARK_START) / (S.TAIL_DARK_END - S.TAIL_DARK_START))
    return 1.0 - 0.78 * s  # final retained luminance factor 0.22, so tail is dark but never a black frame

def composite_frame(raw, dst, f, layer):
    base = Image.open(raw).convert('RGBA')
    if base.size != (W, H): base = base.resize((W, H), Image.Resampling.LANCZOS)
    a = frame_alpha(f)
    if a > 0.001:
        rgba = layer.copy()
        r, g, b, al = rgba.split(); al = al.point(lambda v: int(v * a))
        rgba = Image.merge('RGBA', (r, g, b, al))
        base = Image.alpha_composite(base, rgba)
    k = tail_factor(f)
    if k < 0.999:
        base = base.convert('RGB')
        base = Image.eval(base, lambda v: int(v * k))
        base = base.convert('RGBA')
    Image.fold = None
    base.convert('RGB').save(dst, optimize=True)

def main():
    argv = sys.argv[1:]
    ap = argparse.ArgumentParser(); ap.add_argument('--raw-dir', default=os.path.join(ROOT, 'renders/frames')); ap.add_argument('--out-dir', default=os.path.join(ROOT, 'renders/frames_overlay')); ap.add_argument('--start', type=int, default=S.FRAME_START); ap.add_argument('--end', type=int, default=S.FRAME_END); ap.add_argument('--preview-only', action='store_true'); ap.add_argument('--preview-frame', type=int, default=1120); ap.add_argument('--preview-raw', default=None)
    args = ap.parse_args(argv)
    os.makedirs(args.out_dir, exist_ok=True)
    layer = make_overlay()
    if args.preview_only:
        raw = args.preview_raw or os.path.join(args.raw_dir, f'frame_{args.preview_frame:04d}.png')
        dst = os.path.join(ROOT, f'renders/review/title_test_f{args.preview_frame:04d}.png')
        composite_frame(raw, dst, args.preview_frame, layer); print('PREVIEW', dst); return
    t0 = time.time(); n = 0
    for f in range(args.start, args.end + 1):
        raw = os.path.join(args.raw_dir, f'frame_{f:04d}.png')
        if not os.path.exists(raw): raise FileNotFoundError(raw)
        dst = os.path.join(args.out_dir, f'frame_{f:04d}.png')
        composite_frame(raw, dst, f, layer); n += 1
    print('COMPOSITED', n, 'frames in', round(time.time() - t0, 2), 's')

if __name__ == '__main__':
    main()