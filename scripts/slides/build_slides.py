#!/usr/bin/env python3
"""Render revamped animated slides (PNG seqs, 15 fps) with mascot + clouds.

Outputs:
  /tmp/slides/title|problem|d5|d6|cd/f_0000.png ...   (1280x720 RGBA->RGB)
  /tmp/slides/endcard/f_0000.png ...
"""
import json, math, os, sys

sys.path.insert(0, "/home/z/my-project/scripts/slides")
sys.path.insert(0, "/home/z/my-project/scripts/puppet")
from design import (W, H, FB, FR, F, CORAL, CORAL_D, TEAL, AMBER, WHITE, MUTED,
                    PANEL, PANEL_HI, NAVY_TXT, GREEN, RED, vgrad, radial_glow,
                    rr, chip_img, card_shadow, pop_state, paste_pop)
from PIL import Image, ImageDraw, ImageFilter

TL = json.load(open("/tmp/work/tl.json"))
FPS = 15
BGW, BGH = 1408, 792
OUT = "/tmp/slides"

sa, scd = TL["sa"], TL["scd"]
slides = TL["slides"]


# ---------------------------------------------------------------- backgrounds
def make_bg(kind):
    bg = vgrad(BGW, BGH, (27, 39, 66), (14, 22, 40)).convert("RGBA")
    g1 = radial_glow(900, CORAL, 30)
    bg.alpha_composite(g1, (int(-180), int(-160)))
    g2 = radial_glow(1000, TEAL, 26)
    bg.alpha_composite(g2, (int(BGW - 560), int(BGH - 420)))
    d = ImageDraw.Draw(bg)
    # faint dot grid, top-right
    for ix in range(12):
        for iy in range(6):
            x = 1060 + ix * 26
            y = 70 + iy * 26
            d.ellipse([x, y, x + 3, y + 3], fill=(255, 255, 255, 13))
    # decorative outline circle bottom-left
    d.ellipse([-140, BGH - 160, 200, BGH + 180], outline=(255, 255, 255, 16), width=3)
    d.ellipse([-120, BGH - 140, 180, BGH + 160], outline=(255, 255, 255, 10), width=2)
    # header coral tick
    d.rounded_rectangle([46, 58, 58, 62], 2, fill=CORAL + (255,))
    return bg


BGS = {k: make_bg(k) for k in ["title", "problem", "d5", "d6", "cd", "endcard"]}

VIGNETTE = None


def make_vignette():
    v = Image.new("L", (W, H), 0)
    dv = ImageDraw.Draw(v)
    dv.ellipse([-320, -260, W + 320, H + 260], fill=255)
    v = v.filter(ImageFilter.GaussianBlur(120))
    dark = Image.new("RGBA", (W, H), (7, 11, 20, 150))
    dark.putalpha(v.point(lambda p: int((255 - p) * 0.55)))
    return dark


VIGNETTE = make_vignette()

CHAPTERS = {"title": "01 · INTRO", "problem": "02 · PROBLEM & REQUIREMENTS",
            "d5": "03 · D5 FINDINGS", "d6": "04 · D6 CHANGES", "cd": "05 · CLOSING"}


def make_chrome(kind, prog):
    """header + chapter chip + progress dots + footer (static per slide)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([64, 46, 78, 60], fill=CORAL + (255,))
    d.text((90, 41), "CafeFlow", font=F(26), fill=WHITE + (255,))
    d.text((48, 662), "Team Dequeue · D09 — CS3014 HCI · FAST-NUCES Islamabad",
           font=F(16, bold=False), fill=MUTED + (210,))
    chip = chip_img(CHAPTERS[kind], 16, WHITE + (235,), (255, 255, 255, 20),
                    (255, 255, 255, 60))
    x = W - 48 - chip.width
    img.alpha_composite(chip, (x, 36))
    # progress dots (6: intro, problem, d5, d6, demo, closing)
    order = ["title", "problem", "d5", "d6", None, "cd"]
    idx = order.index(kind) if kind in order else (4 if kind is None else 0)
    for i in range(6):
        cx = x + i * 22
        col = CORAL if i == idx else (TEAL + (150,) if i < idx else (255, 255, 255, 40))
        d.ellipse([cx, 74, cx + 11, 85], fill=col)
    return img


# ---------------------------------------------------------------- element sprites
def underline(width, color=TEAL, h=6):
    img = Image.new("RGBA", (int(width), h + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 4, int(width), 4 + h], 3, fill=color + (255,))
    return img


def kicker(text):
    img = Image.new("RGBA", (int(F(18).getbbox(text)[2]) + 8, 30), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((2, 2), text, font=F(18), fill=AMBER + (255,))
    return img


def h1(text, size=50):
    f = F(size)
    bb = f.getbbox(text)
    img = Image.new("RGBA", (bb[2] + 12, bb[3] + bb[1] + 14), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((6, 4), text, font=f, fill=WHITE + (255,))
    return img


def sub(text, size=24, color=MUTED):
    f = F(size, bold=False)
    bb = f.getbbox(text)
    img = Image.new("RGBA", (bb[2] + 10, bb[3] + bb[1] + 12), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((4, 2), text, font=f, fill=color + (255,))
    return img


def check_item(text, color=TEAL):
    f = F(21, bold=False)
    bb = f.getbbox(text)
    img = Image.new("RGBA", (bb[2] + 44, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([6, 8, 28, 30], outline=color + (255,), width=2)
    d.line([(12, 19), (17, 24), (24, 13)], fill=color + (255,), width=3)
    d.text((38, 6), text, font=f, fill=WHITE + (240,))
    return img


def bullet_item(text, color=RED):
    f = F(21, bold=False)
    bb = f.getbbox(text)
    img = Image.new("RGBA", (bb[2] + 44, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([12, 15, 22, 25], fill=color + (255,))
    d.text((38, 6), text, font=f, fill=WHITE + (240,))
    return img


def num_card(n, title, desc, accent=TEAL, tag=None):
    w, h = 400, 140
    img = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    img.alpha_composite(card_shadow(w, h, 20), (0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([20, 20, 20 + w, 20 + h], 20, fill=PANEL + (248,),
                        outline=(255, 255, 255, 36), width=2)
    d.ellipse([40, 40, 78, 78], fill=accent + (255,))
    d.text((48, 46), str(n), font=F(24), fill=(16, 24, 40, 255))
    d.text((94, 40), title, font=F(24), fill=WHITE + (255,))
    # wrap desc to two lines
    words, lines, cur = desc.split(), [], ""
    for wd in words:
        if len(cur) + len(wd) + 1 > 38 and cur:
            lines.append(cur); cur = wd
        else:
            cur = (cur + " " + wd).strip()
    if cur:
        lines.append(cur)
    yd = 74
    for ln in lines[:2]:
        d.text((94, yd), ln, font=F(15, bold=False), fill=MUTED + (235,))
        yd += 22
    if tag:
        t = chip_img(tag, 13, AMBER + (255,), (0, 0, 0, 0), AMBER + (200,))
        img.alpha_composite(t, (94, 116))
    return img.crop((0, 0, 20 + w + 6, 20 + h + 8))


def panel_quote(lines, accent=CORAL, w=820, h=110, fsize=22, italic=True):
    img = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    img.alpha_composite(card_shadow(w, h, 18), (0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([20, 20, 20 + w, 20 + h], 18, fill=PANEL + (246,),
                        outline=(255, 255, 255, 34), width=2)
    d.rounded_rectangle([20, 20, 28, 20 + h], 4, fill=accent + (255,))
    y = 40
    for ln in lines:
        d.text((48, y), ln, font=F(fsize, bold=False, italic=italic),
               fill=WHITE + (238,))
        y += fsize + 10
    return img.crop((0, 0, 20 + w + 6, 20 + h + 8))


def stat_card(header, header_color, items, w=400, item_pops=None):
    """header strip + item sprites returned separately for staggered pops."""
    hh = 46
    base = Image.new("RGBA", (w + 40, 230 + 40), (0, 0, 0, 0))
    base.alpha_composite(card_shadow(w, 230, 20), (0, 0))
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([20, 20, 20 + w, 20 + 230], 20, fill=PANEL + (248,),
                        outline=(255, 255, 255, 36), width=2)
    # header strip (rounded top only): overlay rect
    d.rounded_rectangle([20, 20, 20 + w, 20 + hh], 20, fill=header_color + (255,))
    d.rectangle([20, 20 + hh - 22, 20 + w, 20 + hh], fill=header_color + (255,))
    d.text((42, 30), header, font=F(22), fill=WHITE + (255,))
    card = base.crop((0, 0, 20 + w + 6, 20 + 238))
    items_sprites = [check_item(t, TEAL if header_color == GREEN else RED) for t in items]
    return card, items_sprites


def req_chip(text, dashed=False, accent=TEAL):
    f = F(23)
    bb = f.getbbox(text)
    w = bb[2] + 92
    img = Image.new("RGBA", (w + 8, 66), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if dashed:
        d.rounded_rectangle([2, 2, w + 4, 62], 31, fill=(255, 209, 102, 26),
                            outline=AMBER + (215,), width=2)
    else:
        d.rounded_rectangle([2, 2, w + 4, 62], 31, fill=PANEL_HI + (250,),
                            outline=accent + (230,), width=3)
    d.ellipse([22, 14, 46, 38], fill=accent + (255,))
    d.text((30, 14), text.split("·")[0].strip(), font=F(15), fill=(16, 24, 40, 255))
    d.text((58, 16), text.split("·", 1)[1].strip(), font=f, fill=WHITE + (250,))
    return img


# ---------------------------------------------------------------- clouds
def cloud_sprite(text, fsize=22):
    f = F(fsize)
    bb = f.getbbox(text)
    tw = bb[2] - bb[0]
    th = bb[3] - bb[1]
    w = tw + 44
    h = th + 26
    S = 2
    img = Image.new("RGBA", ((w + 6) * S, (h + 20) * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w * S, h * S], 14 * S, fill=(255, 255, 255, 252),
                        outline=(35, 27, 28, 255), width=3 * S)
    # tail pointing down
    tx = (w // 2) * S
    d.polygon([(tx - 13 * S, h * S - 1), (tx + 13 * S, h * S - 1),
               (tx, (h + 16) * S)], fill=(255, 255, 255, 252))
    d.line([(tx - 13 * S, h * S - 1), (tx, (h + 16) * S)], fill=(35, 27, 28, 255), width=3 * S)
    d.line([(tx + 13 * S, h * S - 1), (tx, (h + 16) * S)], fill=(35, 27, 28, 255), width=3 * S)
    d.rectangle([(tx - 12 * S), h * S - 3 * S, (tx + 12 * S), h * S], fill=(255, 255, 255, 252))
    d.text(((w - tw) // 2 * S - bb[0], (h - th) // 2 * S - bb[1]), text,
           font=f, fill=(30, 41, 59, 255))
    img = img.resize((img.width // S, img.height // S), Image.LANCZOS)
    return img


# ---------------------------------------------------------------- puppet paste
def scaled_dir(shot):
    if TL["shots"][shot].get("kind") == "reg":
        return f"/tmp/puppet2/{shot}"
    d = f"/tmp/puppet_scaled/{shot}"
    return d


def prep_scaled(shot):
    sd = scaled_dir(shot)
    if os.path.exists(sd):
        return sd
    os.makedirs(sd, exist_ok=True)
    from PIL import Image as I
    meta = TL["shots"][shot]
    vb, vw, vh = ("55 25 490 500", 490, 500) if meta["crop"] == "waist" else ("0 0 600 720", 600, 720)
    tw, th = int(vw * meta["scale"]), int(vh * meta["scale"])
    for f in sorted(os.listdir(f"/tmp/puppet/{shot}")):
        im = I.open(f"/tmp/puppet/{shot}/{f}")
        im.resize((tw, th), Image.LANCZOS).save(os.path.join(sd, f))
    return sd


def mascot_head_xy(shot):
    meta = TL["shots"][shot]
    if meta.get("kind") == "reg":
        fr = Image.open(os.path.join(scaled_dir(shot), "f_0000.png"))
        fw, fh = fr.size
        fx, dy = meta.get("head", (0.5, -16))
        return meta["x"] + fx * fw, meta["y"], meta["y"] + dy
    if meta["crop"] == "waist":
        hx = meta["x"] + (300 - 55) * meta["scale"]
        hy = meta["y"] + (224 - 25) * meta["scale"]
        top = meta["y"] + (74 - 25) * meta["scale"]
    else:
        hx = meta["x"] + 300 * meta["scale"]
        hy = meta["y"] + 224 * meta["scale"]
        top = meta["y"] + 74 * meta["scale"]
    return hx, hy, top


def paste_meteor(canvas, shot, gt, clouds=None):
    """paste mascot frame for global time gt with entrance/exit pop."""
    meta = TL["shots"][shot]
    if meta.get("kind") == "reg":
        return paste_reg(canvas, shot, gt)
    t0, t1 = meta["t0"], meta["t1"]
    if not (t0 <= gt <= t1):
        return
    sd = prep_scaled(shot)
    idx = int((gt - t0) * FPS)
    files = os.listdir(sd)
    idx = min(idx, len(files) - 1)
    fr = Image.open(os.path.join(sd, "f_%04d.png" % idx)).convert("RGBA")
    alpha, scale = 1.0, 1.0
    dt = gt - t0
    if dt < 0.32:
        p = dt / 0.32
        e = 1 + 2.7 * (p - 1) ** 3 + 1.7 * (p - 1) ** 2  # easeOutBack
        scale = 0.86 + 0.14 * e
        alpha = min(1.0, dt / 0.16)
    if t1 - gt < 0.15:
        alpha = max(0.0, (t1 - gt) / 0.15)
    paste_pop(canvas, fr, (meta["x"], meta["y"]), alpha, 0, scale)


def paste_reg(canvas, shot, gt):
    """paste a frame of the Regular (pre-sized RGBA seq in /tmp/puppet2)."""
    meta = TL["shots"][shot]
    t0, t1 = meta["t0"], meta["t1"]
    if not (t0 <= gt <= t1):
        return
    d = scaled_dir(shot)
    idx = int((gt - t0) * FPS)
    files = sorted(os.listdir(d))
    idx = min(idx, len(files) - 1)
    fr = Image.open(os.path.join(d, files[idx])).convert("RGBA")
    alpha, scale = 1.0, 1.0
    dt = gt - t0
    if dt < 0.32:
        p = dt / 0.32
        e = 1 + 2.7 * (p - 1) ** 3 + 1.7 * (p - 1) ** 2  # easeOutBack
        scale = 0.86 + 0.14 * e
        alpha = min(1.0, dt / 0.16)
    if t1 - gt < 0.15:
        alpha = max(0.0, (t1 - gt) / 0.15)
    paste_pop(canvas, fr, (meta["x"], meta["y"]), alpha, 0, scale)


def paste_cloud(canvas, bubble, gt):
    if not (bubble["t0"] <= gt <= bubble["t1"]):
        return
    if not hasattr(paste_cloud, "_cache"):
        paste_cloud._cache = {}
    if bubble["text"] not in paste_cloud._cache:
        paste_cloud._cache[bubble["text"]] = cloud_sprite(bubble["text"])
    sp = paste_cloud._cache[bubble["text"]]
    hx, hy, top = mascot_head_xy(bubble["anchor"])
    x = int(hx - sp.width / 2 + 14)
    y = int(top - sp.height + 22)
    x = max(8, min(x, W - sp.width - 8))
    dt = gt - bubble["t0"]
    p = min(1.0, dt / 0.24)
    e = 1 + 2.7 * (p - 1) ** 3 + 1.7 * (p - 1) ** 2
    alpha = min(1.0, dt / 0.12)
    if bubble["t1"] - gt < 0.12:
        alpha = max(0.0, (bubble["t1"] - gt) / 0.12)
    paste_pop(canvas, sp, (x, y), alpha, 0, 0.4 + 0.6 * e)


# ---------------------------------------------------------------- slide frames
def render_slide(kind, t_start, t_end, shots, elements):
    dur = t_end - t_start
    n = int(round(dur * FPS))
    outdir = f"{OUT}/{kind}"
    os.makedirs(outdir, exist_ok=True)
    chrome = make_chrome(kind, 0)
    bg = BGS[kind]
    shots = shots or []
    for i in range(n):
        t = i / FPS
        p = t / dur
        # Ken Burns window
        win_w = 1280 + 96 * (1 - p)
        win_h = win_w * H / W
        wx = (BGW - win_w) * 0.5 + 14 * p
        wy = (BGH - win_h) * 0.35 + 8 * p
        frame = bg.crop((int(wx), int(wy), int(wx + win_w), int(wy + win_h)))
        frame = frame.resize((W, H), Image.LANCZOS).convert("RGBA")
        frame.alpha_composite(chrome)
        gt = t_start + t
        for el in elements:
            alpha, dy, sc = pop_state(t, el["t"])
            paste_pop(frame, el["img"], el["xy"], alpha, dy, sc)
        for sh in shots:
            paste_meteor(frame, sh, gt)
        for b in TL["bubbles"]:
            if b["anchor"] in shots:
                paste_cloud(frame, b, gt)
        frame.alpha_composite(VIGNETTE)
        frame.convert("RGB").save(f"{outdir}/f_%04d.png" % i)
    print(f"{kind}: {n} frames")
    return n


def build_elements(kind):
    """returns list of {img, xy, t} with slide-local pop times."""
    E = []

    def add(img, xy, t):
        E.append(dict(img=img, xy=xy, t=t))

    if kind == "title":
        add(kicker("D6  F I N A L   P R E S E N T A T I O N"), (584, 196), 0.45)
        add(h1("CafeFlow", 96), (576, 232), 0.15)
        dot = Image.new("RGBA", (28, 28), (0, 0, 0, 0))
        ImageDraw.Draw(dot).ellipse([0, 0, 26, 26], fill=CORAL + (255,))
        add(dot, (576 + F(96).getbbox("CafeFlow")[2] + 14, 306), 0.55)
        add(sub("Decide before you reach the counter.", 30, TEAL), (586, 382), 0.8)
        add(chip_img("Team Dequeue · D09", 20, (16, 24, 40, 255), CORAL + (255,), CORAL_D + (255,)), (586, 452), 1.05)
        add(chip_img("CS3014 HCI", 20, WHITE + (240,), (0, 0, 0, 0), (255, 255, 255, 80)), (586 + 232, 452), 1.2)
        add(chip_img("Live PWA", 20, TEAL + (255,), (0, 0, 0, 0), TEAL + (160,)), (586 + 232 + 146, 452), 1.35)
        add(sub("cafe-flow-fast.vercel.app", 19, MUTED), (588, 522), 1.55)
    elif kind == "problem":
        t0 = slides["problem"][0]
        def L(idx):  # sentence start in slide-local time
            return max(0.05, sa[idx][0] - t0)
        add(kicker("02 · FROM FIELD EVIDENCE TO R1–R5"), (60, 118), 0.1)
        add(h1("Problem & Requirements", 50), (58, 146), 0.15)
        add(underline(340), (60, 210), 0.4)
        add(panel_quote(["Field note — students were still choosing",
                         "while the line waited."], CORAL, 820, 108), (60, 246), L(1) + 0.15)
        add(req_chip("R1 · Decide before the counter"), (60, 380), L(4) + 0.25)
        add(req_chip("R2 · Reach a clear order-ready state"), (60, 448), L(4) + 0.7)
        add(req_chip("R3 · Order with confidence"), (60, 516), L(4) + 1.15)
        add(req_chip("R5 · Judge if the visit is worth the wait — scoped out", dashed=True), (60, 584), L(6) + 0.1)
        add(chip_img("Evidence → five requirements (R1–R5)", 17,
                     WHITE + (235,), (255, 255, 255, 16), (255, 255, 255, 60)), (60, 232), L(3) + 0.1)
    elif kind == "d5":
        t0 = slides["d5"][0]
        def L(idx):
            return max(0.05, sa[idx][0] - t0)
        add(kicker("03 · D5 TESTING"), (60, 118), 0.1)
        add(h1("D5 Testing — Key Findings", 46), (58, 146), 0.15)
        add(underline(320), (60, 206), 0.4)
        add(chip_img("n = 8 real participants · Expert evaluation + User testing", 17,
                     WHITE + (235,), (255, 255, 255, 18), (255, 255, 255, 55)), (60, 232), L(8) + 0.1)
        card_w, items_w = stat_card("What worked", GREEN,
                                    ["8/8 reached order-ready", "Median time < 25 seconds", "Confidence 4.1 / 5"])
        add(card_w, (60, 284), L(9) + 0.1)
        for i, sp in enumerate(items_w):
            add(sp, (104, 350 + i * 44), L(10 + i) + 0.15)
        card_l, items_l = stat_card("What did not work", RED,
                                    ["Order-card bar missed (3/8)", "Unavailable items mixed in", "Wait-judgement task: 0/8"], w=410)
        add(card_l, (486, 284), L(13) + 0.1)
        for i, sp in enumerate(items_l):
            add(sp, (530, 350 + i * 44), L([14, 16, 17][i]) + 0.15)
        add(panel_quote(["These three findings became the direct backlog for D6."],
                        AMBER, 820, 84, 24, italic=False), (60, 560), L(19) + 0.1)
    elif kind == "d6":
        t0 = slides["d6"][0]
        def L(idx):
            return max(0.05, sa[idx][0] - t0)
        add(kicker("04 · D6 CHANGES"), (60, 118), 0.1)
        add(h1("D6 Changes — Traceable to D5", 46), (58, 146), 0.15)
        add(underline(320), (60, 206), 0.4)
        cards = [
            (1, "Order-card bar", "Persistent label + stronger visual + entrance animation", TEAL, None, 21),
            (2, "Unavailable items", "Moved to dedicated \u201cCurrently unavailable\u201d section", TEAL, None, 25),
            (3, "Language clean-up", "Removed payment language · \u201cShow this list at the counter\u201d", TEAL, None, 29),
            (4, "Wait signal", "Explicitly scoped out (herding risk + missing feature)", AMBER, "SCOPED OUT", 33),
        ]
        pos = [(60, 244), (484, 244), (60, 408), (484, 408)]
        for (n, ti, de, ac, tag, sidx), xy in zip(cards, pos):
            add(num_card(n, ti, de, ac, tag), xy, L(sidx) + 0.1)
        add(panel_quote(["Every change traces to a specific D5 finding."],
                        TEAL, 820, 74, 21, italic=False), (60, 576), L(34) + 0.1)
    elif kind == "cd":
        t0 = TL["offCD"]
        def L(idx):
            return max(0.05, scd[idx][0])
        add(kicker("05 · CLOSING"), (60, 118), 0.1)
        add(h1("Limitations & Thanks", 50), (58, 146), 0.15)
        add(underline(320), (60, 212), 0.4)
        lims = [("Small sample (n = 8)", L(0) + 0.45),
                ("No dietary or screen-reader participants", L(1) + 0.1),
                ("No real-time board feed yet", L(2) + 0.1)]
        for i, (txt, tp) in enumerate(lims):
            add(chip_img(txt, 20, WHITE + (235,), (255, 255, 255, 16), (255, 255, 255, 70)),
                (60, 262 + i * 62), tp)
        add(panel_quote(["Every shipped change is directly traceable to participant evidence."],
                        TEAL, 820, 84, 21, italic=False), (60, 458), L(3) + 0.1)
        ty = Image.new("RGBA", (560, 118), (0, 0, 0, 0))
        dty = ImageDraw.Draw(ty)
        dty.text((0, 0), "Thank you", font=F(64), fill=WHITE + (255,))
        dty.ellipse([F(64).getbbox("Thank you")[2] + 16, 36, 22 + F(64).getbbox("Thank you")[2] + 16, 58], fill=CORAL + (255,))
        dty.text((2, 82), "— Team Dequeue · D09", font=F(21, bold=False), fill=MUTED + (235,))
        add(ty, (58, 556), L(5) + 0.15)
    return E


def render_endcard():
    dur = 6.0
    n = int(dur * FPS)
    outdir = f"{OUT}/endcard"
    os.makedirs(outdir, exist_ok=True)
    from PIL import Image as I
    import numpy as np
    qr_src = I.open("/home/z/my-project/upload/https_cafe-flow-fast_vercel_app_.png").convert("RGB")
    a = np.array(qr_src)
    light = (a[:, :, 0] > 235) & (a[:, :, 1] > 235) & (a[:, :, 2] > 235)
    col_ok = np.where(light.sum(axis=0) > light.shape[0] * 0.15)[0]
    row_ok = np.where(light.sum(axis=1) > light.shape[1] * 0.15)[0]
    card = qr_src.crop((int(col_ok.min()), int(row_ok.min()), int(col_ok.max()) + 1, int(row_ok.max()) + 1))
    card = card.resize((330, 330), I.LANCZOS)
    cm = I.new("L", (330, 330), 0)
    ImageDraw.Draw(cm).rounded_rectangle([0, 0, 329, 329], 34, fill=255)
    qr = card.convert("RGBA")
    qr.putalpha(cm)

    bg = BGS["endcard"].crop((64, 36, 64 + W, 36 + H)).convert("RGBA")
    d = ImageDraw.Draw(bg)
    qr_x, qr_y = 900, 180
    qsh = I.new("RGBA", (W, H), (0, 0, 0, 0))
    dq = ImageDraw.Draw(qsh)
    dq.rounded_rectangle([qr_x + 2, qr_y + 10, qr_x + 294, qr_y + 314], 40, fill=(0, 0, 0, 130))
    qsh = qsh.filter(ImageFilter.GaussianBlur(14))
    bg.alpha_composite(qsh)
    qr_s = qr.resize((290, 290), I.LANCZOS)
    cm2 = I.new("L", (290, 290), 0)
    ImageDraw.Draw(cm2).rounded_rectangle([0, 0, 289, 289], 32, fill=255)
    qr_s.putalpha(cm2)
    bg.alpha_composite(qr_s, (qr_x, qr_y))
    chip_nologin = chip_img("No login · Nothing to install · Works on any phone", 16,
                            WHITE + (235,), (255, 255, 255, 18), (255, 255, 255, 55))
    bg.alpha_composite(chip_nologin, (qr_x + 145 - chip_nologin.width // 2, qr_y + 316))
    d = ImageDraw.Draw(bg)
    d.text((92, 148), "T R Y   T H E   R E A L   P R O D U C T", font=F(26), fill=CORAL_D + (255,))
    d.text((92, 196), "CafeFlow is live", font=F(58), fill=WHITE + (255,))
    d.text((92, 290), "cafe-flow-fast.vercel.app", font=F(38), fill=TEAL + (255,))
    d.text((92, 348), "Point your camera at the QR — the board opens,", font=F(22, bold=False), fill=(214, 222, 238, 255))
    d.text((92, 380), "build an order card, and show it at the counter.", font=F(22, bold=False), fill=(214, 222, 238, 255))
    # floor ellipse for mascot
    d.ellipse([70, 655, 350, 705], fill=(0, 0, 0, 90))
    chrome = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dc = ImageDraw.Draw(chrome)
    dc.ellipse([64, 46, 78, 60], fill=CORAL + (255,))
    dc.text((90, 41), "CafeFlow", font=F(26), fill=WHITE + (255,))
    dc.text((48, 662), "Team Dequeue · D09 — CS3014 HCI · FAST-NUCES Islamabad",
            font=F(16, bold=False), fill=MUTED + (210,))
    for i in range(n):
        t = i / FPS
        gt = TL["offEND"] + t
        frame = bg.copy()
        frame.alpha_composite(chrome)
        paste_meteor(frame, "endcard", gt)
        paste_meteor(frame, "reg_endcard", gt)
        for b in TL["bubbles"]:
            if b["anchor"] == "endcard":
                paste_cloud(frame, b, gt)
        frame.alpha_composite(VIGNETTE)
        frame.convert("RGB").save(f"{outdir}/f_%04d.png" % i)
    print(f"endcard: {n} frames")


def main():
    plan = [
        ("title", slides["title"][0], slides["title"][1], ["hero_title"]),
        ("problem", slides["problem"][0], slides["problem"][1], ["reg_problem"]),
        ("d5", slides["d5"][0], slides["d5"][1], ["corner_d5", "reg_d5"]),
        ("d6", slides["d6"][0], slides["d6"][1],
         ["corner_d6_a", "corner_d6_b", "corner_d6_e"]),
        ("cd", TL["offCD"], TL["offCD"] + TL["cd_dur"], ["corner_cd"]),
    ]
    for kind, a, b, shots in plan:
        render_slide(kind, a, b, shots, build_elements(kind))
    render_endcard()


if __name__ == "__main__":
    main()
