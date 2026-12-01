#!/usr/bin/env python3
"""Vibrant slide design system (PIL) — shared constants + drawing helpers."""
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1280, 720
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FI = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"  # no oblique in this env

CORAL = (255, 107, 107)
CORAL_D = (226, 91, 91)
TEAL = (78, 205, 196)
AMBER = (255, 209, 102)
WHITE = (255, 255, 255)
MUTED = (166, 179, 207)
PANEL = (36, 49, 78)
PANEL_HI = (44, 60, 95)
NAVY_TXT = (30, 41, 59)
GREEN = (34, 168, 108)
RED = (222, 74, 74)

_font_cache = {}


def F(size, bold=True, italic=False):
    key = (size, bold, italic)
    if key not in _font_cache:
        path = FI if italic else (FB if bold else FR)
        _font_cache[key] = ImageFont.truetype(path, size)
    return _font_cache[key]


def vgrad(w, h, top, bottom):
    img = Image.new("RGB", (1, h))
    px = img.load()
    for y in range(h):
        t = y / (h - 1)
        px[0, y] = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
    return img.resize((w, h))


def radial_glow(size, color, alpha_max):
    """RGBA blob with soft radial falloff."""
    d = Image.new("L", (size, size), 0)
    dr = ImageDraw.Draw(d)
    steps = 24
    for i in range(steps, 0, -1):
        r = size / 2 * i / steps
        a = int(alpha_max * (1 - i / steps) ** 2)
        dr.ellipse([size/2 - r, size/2 - r, size/2 + r, size/2 + r], fill=a)
    blob = Image.new("RGBA", (size, size), color + (0,))
    blob.putalpha(d)
    return blob


def rr(draw, box, radius, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def chip_img(text, fsize, fg, bg, border, padx=18, pady=9, bold=True):
    """Render a pill chip sprite, returns RGBA."""
    f = F(fsize, bold)
    tw = f.getbbox(text)[2] - f.getbbox(text)[0]
    th = f.getbbox(text)[3] - f.getbbox(text)[1]
    w = tw + padx * 2
    h = th + pady * 2 + 4
    img = Image.new("RGBA", (w + 4, h + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([2, 2, w + 1, h + 1], radius=(h) // 2, fill=bg, outline=border, width=2)
    d.text((2 + padx, 2 + pady - 1), text, font=f, fill=fg)
    return img


def card_shadow(w, h, radius=18, blur=14, alpha=110):
    img = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([20, 14, 20 + w, 14 + h], radius=radius, fill=(0, 0, 0, alpha))
    return img.filter(ImageFilter.GaussianBlur(blur))


def pop_state(t, t0, dur=0.35):
    """returns (alpha, dy, scale) for a pop-in element."""
    if t is None or t0 is None or t < t0:
        return 0.0, 14.0, 1.0
    p = min(1.0, (t - t0) / dur)
    e = 1 - (1 - p) ** 3
    return e, (1 - e) * 16.0, 1.0


def paste_pop(canvas, sprite, xy, alpha, dy=0.0, scale=1.0):
    if alpha <= 0.01:
        return
    sp = sprite
    if scale != 1.0:
        nw, nh = max(1, int(sp.width * scale)), max(1, int(sp.height * scale))
        sp = sp.resize((nw, nh), Image.LANCZOS)
    if alpha < 0.999:
        sp = sp.copy()
        a = sp.getchannel("A").point(lambda v: int(v * alpha))
        sp.putalpha(a)
    canvas.alpha_composite(sp, (int(xy[0]), int(xy[1] + dy)))
