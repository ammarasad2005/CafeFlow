#!/usr/bin/env python3
"""Find exact crossfade boundaries in the original video via left-margin brightness."""
import subprocess, numpy as np
from PIL import Image

VID = "/home/z/my-project/upload/D09-teamDequeue-D6.mp4"

def margin_brightness(t):
    """mean brightness of left margin band (x 40..140) — white slide ~240, navy ~55."""
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", VID,
                    "-frames:v", "1", "-vf", "crop=100:720:40:0", "/tmp/m.png"], check=True)
    a = np.array(Image.open("/tmp/m.png").convert("L"))
    return a.mean()

print("start boundary:")
for t in [186.0, 186.6, 187.2, 187.8, 188.4, 189.0, 189.6, 190.2]:
    print(f"  t={t:6.1f}  {margin_brightness(t):6.1f}")
print("end boundary:")
for t in [245.6, 246.2, 246.8, 247.4, 248.0, 248.6, 249.2, 249.8]:
    print(f"  t={t:6.1f}  {margin_brightness(t):6.1f}")
