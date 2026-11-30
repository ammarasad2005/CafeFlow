#!/usr/bin/env python3
"""Measure phone mockup geometry and colors in the original walkthrough frame."""
from PIL import Image
import sys

# Full-res frame from walkthrough segment
img = Image.open('/tmp/render/probe/f210.jpg').convert('RGB')
W, H = img.size
print(f"frame size: {W}x{H}")

px = img.load()

# Scan the horizontal center line to find phone (white screen area) bounds
y_mid = H // 2
row = [px[x, y_mid] for x in range(W)]

def is_light(c):
    r, g, b = c
    return r > 180 and g > 180 and b > 180

# find contiguous light region around center
cx = W // 2
left = cx
while left > 0 and is_light(row[left - 1]):
    left -= 1
right = cx
while right < W - 1 and is_light(row[right + 1]):
    right += 1
print(f"phone screen x-range at mid: {left}..{right} (width {right-left+1})")

# vertical bounds at phone center x
xc = (left + right) // 2
top = H // 2
while top > 0 and is_light(px[xc, top - 1]):
    top -= 1
bot = H // 2
while bot < H - 1 and is_light(px[xc, bot + 1]):
    bot += 1
print(f"phone screen y-range at x={xc}: {top}..{bot} (height {bot-top+1})")

# background color samples
for (x, y, label) in [(60, 60, 'bg top-left'), (W-60, 300, 'bg right-mid'),
                      (W//2, 30, 'top strip'), (W//2, H-8, 'bottom strip'),
                      (left-4, y_mid, 'edge left of phone'), (W//2, H//2, 'phone center')]:
    print(f"{label} @({x},{y}) = {px[x, y]}")

# caption bar: sample text vs bar color near bottom
print("bottom rows colors:", [px[x, H-20] for x in (10, W//4, W//2, 3*W//4, W-10)])

# Check a slide frame (segment A) bottom caption strip
img2 = Image.open('/tmp/render/probe/t183.jpg').convert('RGB')
W2, H2 = img2.size
px2 = img2.load()
print(f"\nslide frame size: {W2}x{H2}")
print("slide bottom strip:", [px2[x, H2-12] for x in (10, W2//4, W2//2, 3*W2//4, W2-10)])
print("slide top strip:", [px2[x, 12] for x in (10, W2//2, W2-10)])
