#!/usr/bin/env python3
"""Build compositing assets: phone mask, phone bezel, QR end card."""
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

OUT = "/tmp/walk"
NAVY = (32, 56, 100)        # #203864 video background
STRIP = (12, 21, 38)        # #0C1526 subtitle strip (navy * 0.38)
RED = (226, 91, 91)
W, H = 1280, 720

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

# ---------- 1. phone rounded mask (294x594) ----------
mw, mh = 294, 594
mask = Image.new("L", (mw, mh), 0)
d = ImageDraw.Draw(mask)
d.rounded_rectangle([0, 0, mw - 1, mh - 1], radius=20, fill=255)
mask.save(f"{OUT}/phone_mask.png")

# ---------- 2. bezel overlay (1280x720): border ring + soft shadow ----------
# phone screen rect in video frame
PX, PY, PW, PH = 493, 44, 294, 594
bezel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
# soft shadow
sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ds = ImageDraw.Draw(sh)
ds.rounded_rectangle([PX - 6, PY - 2, PX + PW + 6, PY + PH + 12], radius=28, fill=(0, 0, 0, 110))
sh = sh.filter(ImageFilter.GaussianBlur(10))
bezel = Image.alpha_composite(bezel, sh)
# bezel ring (dark navy outline around screen edge)
db = ImageDraw.Draw(bezel)
db.rounded_rectangle([PX - 3, PY - 3, PX + PW + 2, PY + PH + 2], radius=22,
                     outline=(10, 22, 42, 255), width=4)
db.rounded_rectangle([PX - 7, PY - 7, PX + PW + 6, PY + PH + 6], radius=26,
                     outline=(22, 42, 78, 255), width=2)
bezel.save(f"{OUT}/phone_bezel.png")

# ---------- 3. QR end card ----------
qr_src = Image.open("/home/z/my-project/upload/https_cafe-flow-fast_vercel_app_.png").convert("RGB")
a = np.array(qr_src)
light = (a[:, :, 0] > 235) & (a[:, :, 1] > 235) & (a[:, :, 2] > 235)
col_ok = np.where(light.sum(axis=0) > light.shape[0] * 0.15)[0]
row_ok = np.where(light.sum(axis=1) > light.shape[1] * 0.15)[0]
x0, x1, y0, y1 = col_ok.min(), col_ok.max(), row_ok.min(), row_ok.max()
print("white card bbox:", x0, x1, y0, y1, "size:", x1 - x0, y1 - y0)
card = qr_src.crop((int(x0), int(y0), int(x1) + 1, int(y1) + 1))
print("card size:", card.size)

card_size = 330
card = card.resize((card_size, card_size), Image.LANCZOS)
# rounded corners for card
cm = Image.new("L", (card_size, card_size), 0)
dc = ImageDraw.Draw(cm)
dc.rounded_rectangle([0, 0, card_size - 1, card_size - 1], radius=34, fill=255)
qr_rgba = card.convert("RGBA")
qr_rgba.putalpha(cm)

img = Image.new("RGB", (W, H), NAVY)
# subtle vignette: darken corners slightly
vg = Image.new("L", (W, H), 0)
dvg = ImageDraw.Draw(vg)
dvg.ellipse([-300, -250, W + 300, H + 250], fill=26)
dark = Image.new("RGB", (W, H), (24, 44, 82))
img = Image.composite(img, dark, vg)

qr_x, qr_y = 872, 196
# shadow for QR
qsh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
dq = ImageDraw.Draw(qsh)
dq.rounded_rectangle([qr_x + 2, qr_y + 10, qr_x + card_size + 10, qr_y + card_size + 20],
                     radius=40, fill=(0, 0, 0, 120))
qsh = qsh.filter(ImageFilter.GaussianBlur(14))
img = Image.alpha_composite(img.convert("RGBA"), qsh)
img.alpha_composite(qr_rgba, (qr_x, qr_y))
draw = ImageDraw.Draw(img)

f_chip = ImageFont.truetype(FB, 26)
f_h1 = ImageFont.truetype(FB, 60)
f_url = ImageFont.truetype(FB, 40)
f_sub = ImageFont.truetype(FR, 27)
f_small = ImageFont.truetype(FR, 23)
f_strip = ImageFont.truetype(FB, 26)

tx = 92
# chip with letterspacing
chip_txt = "T R Y   T H E   R E A L   P R O D U C T"
draw.text((tx, 148), chip_txt, font=f_chip, fill=(226, 118, 118))
draw.text((tx, 205), "CafeFlow is live", font=f_h1, fill=(255, 255, 255))
draw.text((tx, 300), "cafe-flow-fast.vercel.app", font=f_url, fill=(255, 255, 255))
draw.text((tx, 382), "Point your camera at the QR code — the board opens,", font=f_sub, fill=(214, 222, 238))
draw.text((tx, 420), "you build an order card, and show it at the counter.", font=f_sub, fill=(214, 222, 238))
draw.text((tx, 486), "No login. Nothing to install. Works on any phone.", font=f_small, fill=(160, 174, 200))

# bottom strip baked in
draw.rectangle([0, 652, W, 720], fill=STRIP)
strip_txt = "Team Dequeue · D09 — CS3014 Human-Computer Interaction · FAST-NUCES Islamabad"
tw = draw.textlength(strip_txt, font=f_strip)
draw.text(((W - tw) / 2, 668), strip_txt, font=f_strip, fill=(255, 255, 255))

img.convert("RGB").save(f"{OUT}/qr_card.png")
print("assets done")
