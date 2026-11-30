#!/usr/bin/env python3
"""End card: 'Try the product' + QR code on CafeFlow navy."""
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
NAVY = (32, 56, 100)          # #203864 — matches the deck background
NAVY_D = (22, 40, 74)

img = Image.new("RGB", (W, H), NAVY)
d = ImageDraw.Draw(img)
# subtle vertical gradient
for y in range(H):
    k = y / H
    c = tuple(int(NAVY[i] + (NAVY_D[i] - NAVY[i]) * k) for i in range(3))
    d.line([(0, y), (W, y)], fill=c)

F = "/usr/share/fonts/truetype/dejavu/"
f_head = ImageFont.truetype(F + "DejaVuSans-Bold.ttf", 54)
f_sub = ImageFont.truetype(F + "DejaVuSans.ttf", 34)
f_url = ImageFont.truetype(F + "DejaVuSans-Bold.ttf", 40)
f_small = ImageFont.truetype(F + "DejaVuSans.ttf", 26)

def center(y, text, font, fill):
    w = d.textlength(text, font=font)
    d.text(((W - w) / 2, y), text, font=font, fill=fill)

center(52, "Try the product", f_head, (255, 255, 255))
center(124, "cafe-flow-fast.vercel.app", f_url, (255, 214, 120))

# QR on a white rounded card
qr = Image.open("/home/z/my-project/upload/https_cafe-flow-fast_vercel_app_.png").convert("RGBA")
card_h = 410
qr_h = card_h - 36
qr_w = int(qr.width * qr_h / qr.height)
if qr_w > 560:
    qr_w = 560
    qr_h = int(qr.height * qr_w / qr.width)
card_w = qr_w + 36
card = Image.new("RGBA", (card_w, card_h), (255, 255, 255, 255))
d2 = ImageDraw.Draw(card)
card_y = 190
card_x = (W - card_w) // 2
# rounded corners
rad = 22
mask = Image.new("L", (card_w, card_h), 0)
dm = ImageDraw.Draw(mask)
dm.rounded_rectangle([0, 0, card_w, card_h], radius=rad, fill=255)
q = qr.resize((qr_w, qr_h), Image.LANCZOS)
card.paste(q, (18, 18), q if q.mode == "RGBA" else None)
img.paste(card, (card_x, card_y), mask)

center(card_y + card_h + 14, "Scan the code  ·  or open the link in any browser", f_sub, (226, 232, 244))
center(H - 34, "CafeFlow — Team Dequeue · D09 · CS3014 HCI", f_small, (150, 162, 188))

img.save("/tmp/work/endcard.png")
print("endcard.png saved", img.size)
