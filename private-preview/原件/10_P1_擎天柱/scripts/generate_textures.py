#!/usr/bin/env python3
"""Generate all graphic assets for EMBER SIGNAL from code only (NumPy + Pillow).
Outputs RGBA PNGs in assets/: flame_livery.png, sign_terminal.png, stencil_hwt_0714.png, stencil_ember_07.png.
No external imagery or downloaded art is used."""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets')
os.makedirs(OUT, exist_ok=True)

DIN = '/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf'
AVENIR = '/System/Library/Fonts/Avenir Next.ttc'

def tracked_text(draw, text, font, xy, tracking, fill, anchor='la'):
    """Draw a string with expanded letter spacing, centering on xy if anchor uses c."""
    widths = [draw.textlength(ch, font=font) for ch in text]
    total = sum(widths) + tracking * max(0, len(text) - 1)
    x = xy[0] - (total / 2 if 'm' in anchor else total if 'r' in anchor else 0)
    y = xy[1] - ((font.size * 0.72) / 2 if 'm' in anchor and 'v' not in anchor else 0)
    for ch, w in zip(text, widths):
        draw.text((x, xy[1]), ch, font=font, fill=fill, anchor='ls')
        x += w + tracking
    return total

def make_flames():
    W = H = 1024
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = (xx + 0.5) / W
    v = 1.0 - (yy + 0.5) / H   # bottom-left origin, upward v
    theta = math.radians(29.0)
    ct, st = math.cos(theta), math.sin(theta)
    a = (u - 0.5) * ct + (v - 0.5) * st
    b = -(u - 0.5) * st + (v - 0.5) * ct
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    alpha = np.zeros((H, W), dtype=np.float32)
    border = 0.0115
    soft = 0.0038
    # A bank of hand-authored flame tongues sweeping diagonally across the vehicle paint; deterministic seed for variation.
    rng = np.random.default_rng(7107)
    specs = []
    for i in range(10):
        b0 = -0.50 + i * 0.105 + rng.uniform(-0.025, 0.025)
        a0 = -0.42 + 0.05 * i + rng.uniform(-0.08, 0.08)
        L = rng.uniform(0.62, 0.88)
        amp = rng.uniform(0.028, 0.085) * (1 if i % 2 == 0 else -1)
        cycles = rng.uniform(1.25, 2.1)
        phase = rng.uniform(0.15, 1.3)
        W0 = rng.uniform(0.042, 0.072)
        specs.append((b0, a0, L, amp, cycles, phase, W0))
    # small secondary tongues fill gaps and make lively ember wisps
    for k in range(8):
        b0 = rng.uniform(-0.52, 0.52)
        a0 = rng.uniform(-0.35, 0.05)
        L = rng.uniform(0.38, 0.55)
        amp = rng.uniform(0.02, 0.05)
        cycles = rng.uniform(1.5, 2.4)
        phase = rng.uniform(0.0, 2.0)
        W0 = rng.uniform(0.025, 0.040)
        specs.append((b0, a0, L, amp, cycles, phase, W0))
    for b0, a0, L, amp, cycles, phase, W0 in specs:
        s = (a - a0) / L
        valid = (s > 0.0) & (s < 1.0)
        s_clip = np.clip(s, 0.0, 1.0)
        # curl/drift centerline: broad S-flame and tip curl
        center = b0 + amp * np.sin(2.0 * np.pi * cycles * s_clip + phase) * (0.35 + 0.65 * s_clip) + 0.10 * (s_clip - 0.5)
        swell = 0.50 + 0.50 * np.sqrt(np.clip(np.sin(np.pi * np.clip(s_clip * 0.9 + 0.10, 0, 1)), 0.0, 1.0))
        w = np.maximum(W0 * (1.0 - s_clip) ** 0.56 * swell, 0.004)
        r = np.abs(b - center)
        # outer silhouette mask and inner coloured body mask; the difference is the white contour ring.
        m_out = np.clip((w + soft - r) / (2.0 * soft), 0.0, 1.0) * valid
        m_inner = np.clip((w - border + soft * 0.2 - r) / (2.0 * soft), 0.0, 1.0) * valid
        m_border = np.clip(m_out - m_inner, 0.0, 1.0)
        ratio = np.clip(r / np.maximum(w - border, 1e-5), 0.0, 1.0)
        white = np.array([0.985, 0.965, 0.905], dtype=np.float32)
        # Orange-hot core turning amber at the tips
        orange_lo = np.array([0.95, 0.22, 0.04], dtype=np.float32)
        orange_hi = np.array([1.00, 0.72, 0.28], dtype=np.float32)
        core = orange_lo[None, None, :] * (1.0 - s_clip[:, :, None]) + orange_hi[None, None, :] * s_clip[:, :, None]
        # Blue electric outer edge / cyan tips
        blue_lo = np.array([0.03, 0.16, 0.43], dtype=np.float32)
        blue_hi = np.array([0.16, 0.67, 1.00], dtype=np.float32)
        blue = blue_lo[None, None, :] * (1.0 - s_clip[:, :, None]) + blue_hi[None, None, :] * s_clip[:, :, None]
        mix = np.clip((ratio - 0.46) / 0.20, 0.0, 1.0)[:, :, None]
        body = core * (1.0 - mix) + blue * mix
        # hot white-amber flecks on innermost 18%: pointed tips and bright sparks
        fleck = np.clip((0.22 - ratio) / 0.14, 0.0, 1.0) * np.clip((s_clip - 0.22) / 0.2, 0.0, 1.0)
        body = body * (1.0 - 0.25 * fleck[:, :, None]) + orange_hi[None, None, :] * (0.25 * fleck[:, :, None])
        a_new = np.clip(m_text := (m_inner + m_border), 0.0, 1.0)
        col = np.where(m_inner[:, :, None] > 0.0, body, white[None, None, :])
        # weighted colour across the border+body union, then composite over prior tongues
        denom = np.maximum(m_inner + m_border, 1e-6)
        col = (body * m_inner[:, :, None] + white[None, None, :] * m_border[:, :, None]) / denom[:, :, None]
        a_eff = a_new * (1.0 - alpha)
        rgb = rgb * (1.0 - a_eff[:, :, None]) + col * a_eff[:, :, None]
        alpha = alpha + a_eff
    # Ember dots and sparks, also generated deterministically.
    for k in range(70):
        cx = rng.uniform(0.08, 0.92)
        cy = rng.uniform(0.16, 0.94)
        rad = rng.uniform(0.0025, 0.008)
        val = rng.uniform(0.3, 1.0)
        rr = np.sqrt((u - cx) ** 2 + (v - cy) ** 2)
        aa = np.clip((rad - rr) / 0.003, 0.0, 1.0) * val
        col = np.array([0.95, 0.62, 0.26], dtype=np.float32) if k % 3 else np.array([0.40, 0.82, 1.0], dtype=np.float32)
        a_add = aa * (1.0 - alpha)
        rgb = rgb * (1.0 - a_add[:, :, None]) + col[None, None, :] * a_add[:, :, None]
        alpha = alpha + a_add
    alpha = np.clip(alpha, 0.0, 1.0)
    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(rgb * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    img = Image.fromarray(rgba, mode='RGBA')
    img.save(os.path.join(OUT, 'flame_livery.png'))
    print('flame_livery.png', img.size, 'opaque fraction', round(float(np.mean(alpha > 0.25)), 3))
    # diagnostic preview only (not an input asset): composite the decal over red & blue paint swatches
    prev = Image.new('RGB', (1536, 768), (12, 16, 22))
    over = img.resize((768, 768), Image.Resampling.LANCZOS)
    red = Image.new('RGB', (768, 768), (153, 20, 15))
    blue = Image.new('RGB', (768, 768), (13, 49, 108))
    red.paste(over, (0, 0), over)
    blue.paste(over, (0, 0), over)
    prev.paste(red, (0, 0)); prev.paste(blue, (768, 0))
    prev.save(os.path.join(ROOT, 'renders', 'review', 'flame_decal_preview.png'))

def make_terminal_sign():
    W, H = 2048, 512
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # small amber block + cool rule; spaced DIN industrial caps
    d.rectangle((62, 126, 126, 173), fill=(255, 148, 58, 255))
    d.rectangle((142, 150, 196, 150), fill=(120, 215, 235, 230))
    d.rectangle((62, 200, 1986, 203), fill=(110, 185, 211, 140))
    f_main = ImageFont.truetype(DIN, 108)
    tracked_text(d, 'HAWTHORN TERMINAL / 07', f_main, (72, 367), 13, (232, 235, 225, 245))
    f_small = ImageFont.truetype(AVENIR, 35, index=0)
    tracked_text(d, 'NIGHT FREIGHT BAY  ·  EMBER SIGNAL RECEIVER', f_small, (76, 462), 7, (168, 210, 222, 210))
    img.save(os.path.join(OUT, 'sign_terminal.png'))
    print('sign_terminal.png', img.size)

def make_stencil(name, big, small, badge, accent):
    W, H = 1024, 512
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 28), fill=(accent[0], accent[1], accent[2], 210))
    d.rectangle((0, H - 28, W, H), fill=(accent[0], accent[1], accent[2], 160))
    f_big = ImageFont.truetype(DIN, 196)
    tracked_text(d, big, f_big, (54, 278), 5, (227, 226, 212, 245))
    f_small = ImageFont.truetype(DIN, 67)
    tracked_text(d, small, f_small, (66, 345), 9, (accent[0], accent[1], accent[2], 240))
    f_tiny = ImageFont.truetype(AVENIR, 30, index=0)
    tracked_text(d, 'HAWTHORN FREIGHT  ·  AUTHORISED NIGHT STORAGE', f_tiny, (60, 438), 4, (200, 203, 192, 180))
    # routing barcode block
    d.rectangle((704, 64, 840, 160), outline=(220, 220, 205, 235), width=6)
    tracked_text(d, badge, ImageFont.truetype(DIN, 63), (722, 131), 3, (220, 220, 205, 235))
    img.save(os.path.join(OUT, name))
    print(name, img.size)

def main():
    make_flames()
    make_terminal_sign()
    make_stencil('stencil_hwt_0714.png', 'HWT', '0714 / REAR BAY', '07', (245, 160, 73))
    make_stencil('stencil_ember_07.png', 'EMBER', '07 / NIGHT RUN', 'E7', (112, 204, 234))

if __name__ == '__main__':
    main()
