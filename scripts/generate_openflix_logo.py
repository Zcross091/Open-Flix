#!/usr/bin/env python3
"""Generate the OpenFlix logo and all derived branding assets.

Draws the gradient play-ring symbol + OpenFlix wordmark (matching the
approved logo: black background, red/pink/orange/violet gradient ribbon
forming an 'O' with a play tip, 'Open' in white and 'Flix' in gradient,
'STREAMING SERVICE' subtitle), then derives:
  - art/openflix-logo-source.png      (1600x1600 master)
  - art/icon.png                      (512x512, full logo)
  - assets/openflix_logo.jpg          (1400x1400 startup animation)
  - res/mipmap-*/ic_launcher*.png     (legacy + round + adaptive foreground)
  - NM_APP_ICON_URI in assets/enhancer.js (in-app header icon, WebP data URI)
"""
import base64
import io
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SIZE = 1600
CX, CY = 800, 600
R = 320
R_IN = 178
BG = (8, 8, 10)
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

# angle(deg, clockwise from right, y-down) -> RGB gradient stops
STOPS = [
    (0, (255, 150, 55)),      # right / play tip - orange
    (40, (170, 55, 230)),     # lower right - violet
    (80, (205, 30, 170)),     # bottom right - magenta
    (115, (240, 30, 110)),    # bottom - pink red
    (155, (255, 35, 70)),     # lower left - red
    (180, (255, 22, 55)),     # left - red
    (220, (255, 45, 85)),     # upper left - pinkish red
    (260, (242, 38, 105)),    # top left - pink
    (292, (198, 40, 165)),    # top - magenta purple
    (322, (150, 50, 230)),    # upper right - violet
    (350, (255, 110, 60)),    # right upper - orange
    (360, (255, 150, 55)),
]


def lerp_color(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def color_at(angle):
    a = angle % 360
    for i in range(len(STOPS) - 1):
        a0, c0 = STOPS[i]
        a1, c1 = STOPS[i + 1]
        if a0 <= a <= a1:
            return lerp_color(c0, c1, (a - a0) / max(1, a1 - a0))
    return STOPS[0][1]


def gradient_tile():
    """Small angular-gradient tile, wedges every 2 degrees."""
    s = 640
    img = Image.new("RGB", (s, s), (0, 0, 0))
    d = ImageDraw.Draw(img)
    c = s // 2
    for a in range(0, 360, 2):
        d.pieslice([0, 0, s - 1, s - 1], a, a + 2, fill=color_at(a + 1))
    return img.resize((1880, 1880), Image.BICUBIC)


def arc_points(cx, cy, radius, start_deg, end_deg, step=-2):
    pts = []
    a = start_deg
    while a >= end_deg:
        rad = math.radians(a)
        pts.append((cx + radius * math.cos(rad), cy + radius * math.sin(rad)))
        a += step
    rad = math.radians(end_deg)
    pts.append((cx + radius * math.cos(rad), cy + radius * math.sin(rad)))
    return pts


def symbol_mask():
    mask = Image.new("L", (SIZE, SIZE), 0)
    d = ImageDraw.Draw(mask)
    tip_out = (CX + 1.30 * R, CY + 0.07 * R)
    outer = [tip_out] + arc_points(CX, CY, R, -52, -308)
    d.polygon(outer, fill=255)
    tip_in = (CX + 0.50 * R, CY + 0.02 * R)
    inner = [tip_in] + arc_points(CX, CY, R_IN, -48, -312)
    d.polygon(inner, fill=0)
    return mask


def fit_font(text, path, target_width, start=200):
    size = start
    while size > 10:
        f = ImageFont.truetype(path, size)
        if f.getlength(text) <= target_width:
            return f, size
        size -= 4
    return f, size


def text_width(draw, text, font):
    return draw.textlength(text, font=font)


def build_master():
    grad = gradient_tile()
    # gradient positioned so its centre aligns with the symbol centre
    grad_full = Image.new("RGB", (SIZE, SIZE), BG)
    grad_full.paste(grad, (CX - 940, CY - 940))

    mask = symbol_mask()
    # glow: blurred copy of the gradient symbol behind the main one
    glow_mask = mask.filter(ImageFilter.GaussianBlur(45))
    canvas = Image.new("RGB", (SIZE, SIZE), BG)
    canvas = Image.composite(grad_full, canvas, glow_mask.point(lambda v: int(v * 0.5)))

    canvas = Image.composite(grad_full, canvas, mask)

    # wordmark + subtitle
    draw = ImageDraw.Draw(canvas)
    word = "OpenFlix"
    font, fsize = fit_font(word, FONT_BOLD, 780)
    open_part, flix_part = "Open", "Flix"
    w_open = text_width(draw, open_part, font)
    w_flix = text_width(draw, flix_part, font)
    total = w_open + w_flix
    x0 = (SIZE - total) / 2
    y = 1005
    draw.text((x0, y), open_part, font=font, fill=(255, 255, 255))
    # gradient-filled "Flix"
    flix_mask = Image.new("L", (int(w_flix) + 8, int(fsize * 1.3) + 8), 0)
    fd = ImageDraw.Draw(flix_mask)
    fd.text((2, 2), flix_part, font=font, fill=255)
    grad_h = Image.new("RGB", flix_mask.size)
    gd = ImageDraw.Draw(grad_h)
    for i in range(flix_mask.size[0]):
        t = i / max(1, flix_mask.size[0] - 1)
        gd.line([(i, 0), (i, flix_mask.size[1])], fill=lerp_color((255, 110, 45), (255, 25, 75), t))
    canvas.paste(grad_h, (int(x0 + w_open) - 2, y - 2), flix_mask)

    # subtitle with letter tracking
    sub = "STREAMING SERVICE"
    sub_font = ImageFont.truetype(FONT_REG, 46)
    advances = [draw.textlength(ch, font=sub_font) for ch in sub]
    tracking = max(4, (720 - sum(advances)) / max(1, len(sub) - 1))
    sub_total = sum(advances) + tracking * (len(sub) - 1)
    sx = (SIZE - sub_total) / 2
    sy = y + fsize + 55
    for ch, adv in zip(sub, advances):
        draw.text((sx, sy), ch, font=sub_font, fill=(150, 150, 150))
        sx += adv + tracking
    return canvas, mask


def symbol_master(source, mask):
    """Square RGBA tile (1024) containing only the symbol, transparent bg."""
    left = int(CX - R - 30)
    top = int(CY - R - 30)
    right = int(CX + 1.30 * R + 30)
    bottom = int(CY + R + 30)
    side = max(right - left, bottom - top)
    cxm, cym = (left + right) // 2, (top + bottom) // 2
    box = (cxm - side // 2, cym - side // 2, cxm + side // 2, cym + side // 2)
    crop = source.crop(box)
    mcrop = mask.crop(box)
    out = Image.new("RGBA", crop.size, (0, 0, 0, 0))
    out.paste(crop, (0, 0), mcrop)
    return out.resize((1024, 1024), Image.LANCZOS)


def main():
    (ROOT / "art").mkdir(exist_ok=True)
    source, mask = build_master()
    source.save(ROOT / "art" / "openflix-logo-source.png")
    source.resize((512, 512), Image.LANCZOS).save(ROOT / "art" / "icon.png")

    sym = symbol_master(source, mask)
    sym.save(ROOT / "art" / "openflix-symbol.png")

    # startup animation assets (full logo)
    startup = source.resize((1400, 1400), Image.LANCZOS)
    for name in ("openflix_logo.jpg",):
        startup.save(ROOT / "assets" / name, quality=90)

    # in-app header icon (symbol on black, WebP data URI)
    tile = Image.new("RGB", (256, 256), (10, 10, 12))
    s = sym.resize((208, 208), Image.LANCZOS)
    tile.paste(s, (24, 24), s)
    buf = io.BytesIO()
    tile.save(buf, format="WEBP", quality=88)
    uri = "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()
    enhancer = ROOT / "assets" / "enhancer.js"
    text = enhancer.read_text()
    new_text, n = re.subn(
        r"const NM_APP_ICON_URI = 'data:image/webp;base64,[^']+';",
        f"const NM_APP_ICON_URI = '{uri}';",
        text,
        count=1,
    )
    assert n == 1, "NM_APP_ICON_URI not found"
    enhancer.write_text(new_text)

    # launcher icons
    densities = {
        "mipmap-mdpi": (48, 108),
        "mipmap-hdpi": (72, 162),
        "mipmap-xhdpi": (96, 216),
        "mipmap-xxhdpi": (144, 324),
        "mipmap-xxxhdpi": (192, 432),
    }
    for folder, (legacy, fg) in densities.items():
        d = ROOT / "res" / folder
        d.mkdir(parents=True, exist_ok=True)
        # legacy + round: symbol on near-black
        icon = Image.new("RGB", (legacy, legacy), (10, 10, 12))
        s_size = int(legacy * 0.80)
        s = sym.resize((s_size, s_size), Image.LANCZOS)
        icon.paste(s, ((legacy - s_size) // 2, (legacy - s_size) // 2), s)
        icon.save(d / "ic_launcher.png")
        icon.save(d / "ic_launcher_round.png")
        # adaptive foreground: symbol inside the 66% safe zone on the bg colour
        fg_img = Image.new("RGB", (fg, fg), (28, 32, 35))
        s_size = int(fg * 0.60)
        s = sym.resize((s_size, s_size), Image.LANCZOS)
        fg_img.paste(s, ((fg - s_size) // 2, (fg - s_size) // 2), s)
        fg_img.save(d / "ic_launcher_foreground.png")
    print("logo assets generated")


if __name__ == "__main__":
    main()
