#!/usr/bin/env python3
"""Generate CafeFlow PWA icons: navy rounded tile, white cup, red flow line.
Outputs: public/icons/icon-192.png, icon-512.png, maskable-512.png,
plus src/app/icon.png (favicon) and src/app/apple-icon.png."""
from PIL import Image, ImageDraw
import os

NAVY = (31, 56, 100, 255)      # #1F3864
WHITE = (255, 255, 255, 255)
RED = (255, 111, 97, 255)      # #FF6F61 brand accent

BASE = "/home/z/my-project"


def draw_tile(size: int, full_bleed: bool) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if full_bleed:
        d.rectangle([0, 0, size, size], fill=NAVY)
        pad = 0.20 * size          # safe-zone padding for maskable
    else:
        radius = int(0.22 * size)
        d.rounded_rectangle([0, 0, size, size], radius=radius, fill=NAVY)
        pad = 0.16 * size
    inner = size - 2 * pad

    # cup body
    cup_w = inner * 0.52
    cup_h = inner * 0.40
    cx, cy = size / 2, size / 2 + inner * 0.06
    x0, y0 = cx - cup_w / 2, cy - cup_h / 2
    x1, y1 = cx + cup_w / 2, cy + cup_h / 2
    d.rounded_rectangle([x0, y0, x1, y1], radius=int(cup_h * 0.22), fill=WHITE)

    # cup handle (right side)
    hx0 = x1 - cup_w * 0.06
    hy0 = cy - cup_h * 0.22
    hx1 = x1 + cup_w * 0.34
    hy1 = cy + cup_h * 0.22
    lw = max(3, int(inner * 0.045))
    d.arc([hx0, hy0, hx1, hy1], start=-80, end=80, fill=WHITE, width=lw)

    # steam (two short rounded strokes above the cup)
    sl = cup_h * 0.30
    for dx in (-cup_w * 0.22, cup_w * 0.02):
        sx = cx + dx
        sy0 = y0 - inner * 0.14
        d.rounded_rectangle(
            [sx - lw / 2, sy0 - sl, sx + lw / 2, sy0], radius=lw / 2, fill=WHITE
        )

    # red "flow" line under the cup (brand accent)
    fy = y1 + inner * 0.12
    d.rounded_rectangle(
        [x0, fy - lw, x1 + cup_w * 0.18, fy + lw], radius=lw, fill=RED
    )
    return img


def main():
    os.makedirs(f"{BASE}/public/icons", exist_ok=True)
    big = draw_tile(512, full_bleed=False)
    big.save(f"{BASE}/public/icons/icon-512.png")

    small = big.resize((192, 192), Image.LANCZOS)
    small.save(f"{BASE}/public/icons/icon-192.png")

    mask = draw_tile(512, full_bleed=True)
    mask.save(f"{BASE}/public/icons/maskable-512.png")

    small.save(f"{BASE}/src/app/icon.png")
    apple = big.resize((180, 180), Image.LANCZOS)
    apple.save(f"{BASE}/src/app/apple-icon.png")
    print("icons written")


if __name__ == "__main__":
    main()
