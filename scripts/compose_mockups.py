#!/usr/bin/env python3
"""Composite concept mockups: new mascot over real v4 frames."""
from PIL import Image, ImageDraw, ImageFont

V4 = "/home/z/my-project/download/D09-D6-Dequeue_vibrant.mp4"
OUT = "/home/z/my-project/download/concept_mockups"
P2 = "/tmp/puppet2"
import os, subprocess
os.makedirs(OUT, exist_ok=True)

BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def mascot(still, height):
    im = Image.open(f"{P2}/{still}").convert("RGBA")
    bbox = im.split()[3].getbbox()
    im = im.crop(bbox)
    w = round(im.width * height / im.height)
    return im.resize((w, height), Image.LANCZOS)

def bubble(base, cx, cy, text, anchor="bottom"):
    """White rounded speech bubble, same visual language as Yasir's."""
    d = ImageDraw.Draw(base)
    f = ImageFont.truetype(BOLD, 16)
    tw = d.textbbox((0, 0), text, font=f)[2]
    pad = 12
    w, h = tw + 2 * pad, 34
    x0, y0 = cx - w // 2, cy - h // 2
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=9,
                        fill=(255, 253, 250, 255), outline=(15, 23, 42, 255), width=2)
    d.text((x0 + pad, y0 + 8), text, font=f, fill=(15, 23, 42, 255))
    # tail
    tx = cx - 14
    d.polygon([(tx, y0 + h - 2), (tx + 22, y0 + h - 2), (tx - 4, y0 + h + 14)],
              fill=(255, 253, 250, 255), outline=(15, 23, 42, 255))
    d.polygon([(tx + 1, y0 + h - 1), (tx + 21, y0 + h - 1), (tx - 1, y0 + h + 12)],
              fill=(255, 253, 250, 255))
    return base

def extract(t, name):
    p = f"/tmp/mock/{name}.png"
    if not os.path.exists(p):
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                        "-ss", f"{t:.2f}", "-i", V4, "-frames:v", "1", p], check=True)
    return Image.open(p).convert("RGBA")

JOBS = [
    # (out, frame_t, still, height, x, y_bottom, bubble_text_or_None, bubble_cx, bubble_cy)
    ("M1_d5_double_take",   89.04, "m_shocked.png",       166, 800, 458, "No way!!", 885, 255),
    ("M2_demo_satisfied",  225.97, "m_celebrate.png",      232,  46, 508, "Skipped the line!", 168, 252),
    ("M3_features_pointer",243.70, "m_point_pointer.png",  234,  50, 506, None, 0, 0),
    ("M4_endcard_team",    306.78, "m_wave.png",           218, 975, 558, None, 0, 0),
    ("M5_problem_regular",  25.00, "m_shrug_mug.png",      228, 952, 498, "Is this line moving?", 1105, 235),
]

for name, t, still, h, x, ybot, btxt, bx, by in JOBS:
    fr = extract(t, f"v4_{name.split('_', 1)[0]}_" + still.replace('m_', '').replace('.png', ''))
    m = mascot(still, h)
    fr.alpha_composite(m, (x, ybot - h))
    if btxt:
        bubble(fr, bx, by, btxt)
    fr.convert("RGB").save(f"{OUT}/{name}.jpg", quality=90)
    print(f"{name}: ok")

# review sheet
names = [j[0] for j in JOBS]
th = 430
sheet = Image.new("RGB", (th * len(names) + 10 * (len(names) + 1), th + 60), (24, 24, 28))
d = ImageDraw.Draw(sheet)
for i, n in enumerate(names):
    im = Image.open(f"{OUT}/{n}.jpg"); im.thumbnail((th, th))
    x = 10 + i * (th + 10); sheet.paste(im, (x, 50)); d.text((x + 6, 16), f"{i+1}. {n}", fill=(240, 240, 240))
sheet.save("/tmp/mock/mockup_sheet.jpg", quality=85)
print("sheet ok")
