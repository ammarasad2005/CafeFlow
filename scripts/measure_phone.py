#!/usr/bin/env python3
"""Find exact phone screen rectangle in walkthrough frame."""
from PIL import Image
import numpy as np

img = np.array(Image.open('/tmp/render/probe/f210.jpg').convert('RGB')).astype(int)
H, W, _ = img.shape

# light mask
light = (img[:, :, 0] > 170) & (img[:, :, 1] > 170) & (img[:, :, 2] > 170)

# For rows in plausible phone band, find contiguous light run containing center x
cx = W // 2
runs = {}
for y in range(H):
    if not light[y, cx]:
        runs[y] = None
        continue
    l = cx
    while l > 0 and light[y, l - 1]:
        l -= 1
    r = cx
    while r < W - 1 and light[y, r + 1]:
        r += 1
    runs[y] = (l, r)

# Print run extents every 20 rows
for y in range(0, H, 20):
    print(y, runs[y])
