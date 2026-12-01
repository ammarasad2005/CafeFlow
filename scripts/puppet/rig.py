#!/usr/bin/env python3
"""Deterministic Yasir puppet renderer.

Mirrors the tick() math of teammate_character_studio.html exactly
(breath, state procedural overlays, talk mouth cycle, blink, transforms)
but renders frames as RGBA PNGs via cairosvg — no browser, no green screen.
"""
import math, os, re
import cairosvg

BASE = open("/tmp/work/puppet_base.svg").read()
ARM_L = open("/tmp/work/armL_tpl.txt").read()
ARM_R = open("/tmp/work/armR_tpl.txt").read()

L1, L2 = 68, 64
WRIST_CAP = '<circle cx="0" cy="-1" r="7.4" fill="#c38b6a"/>'

HAND_SVGS = {
"relaxed": '<path d="M -9 0 Q -11 10 -9 22 Q -6 27 -2 24 L 0 18 L 2 25 Q 6 27 8 22 L 9 13 Q 14 14 14 7 Q 13 0 8 -2 Z" fill="#c38b6a" stroke="#231b1c" stroke-width="2.6" stroke-linejoin="round"/>',
"open": '<path d="M -9 0 L -12 18 Q -12 24 -7 23 L -5 13 L -4 26 Q 0 29 3 25 L 4 13 L 6 24 Q 10 26 11 20 L 10 10 Q 17 12 18 5 Q 18 0 10 -2 Z" fill="#c38b6a" stroke="#231b1c" stroke-width="2.5" stroke-linejoin="round"/><path d="M -5 7 Q 0 10 6 7" fill="none" stroke="#9d6649" stroke-width="1.6" stroke-linecap="round"/>',
"point": '<path d="M -9 0 Q -11 12 -8 18 Q -3 21 0 17 L 1 32 Q 4 36 8 32 L 8 11 Q 15 12 15 5 Q 14 -1 8 -2 Z" fill="#c38b6a" stroke="#231b1c" stroke-width="2.6" stroke-linejoin="round"/>',
"thumbsUp": '<path d="M -9 0 Q -11 16 -5 19 L 4 19 Q 10 19 10 11 L 10 5 L 22 4 Q 26 1 23 -4 Q 18 -6 10 -3 Q 6 -3 -9 0 Z" fill="#c38b6a" stroke="#231b1c" stroke-width="2.6" stroke-linejoin="round"/><path d="M -4 8 L 5 8 M -4 13 L 5 13" fill="none" stroke="#9d6649" stroke-width="1.7" stroke-linecap="round"/>',
"peace": '<path d="M -9 0 L -11 16 Q -8 20 -4 17 L -5 30 Q -1 34 2 29 L 3 15 L 6 29 Q 10 32 12 27 L 10 12 Q 16 12 15 5 Q 14 0 8 -2 Z" fill="#c38b6a" stroke="#231b1c" stroke-width="2.5" stroke-linejoin="round"/>',
"fist": '<rect x="-10" y="-1" width="21" height="19" rx="7" fill="#c38b6a" stroke="#231b1c" stroke-width="2.6"/><path d="M -5 7 L 6 7 M -5 12 L 5 12" stroke="#9d6649" stroke-width="1.7" stroke-linecap="round"/>',
"wave": '<path d="M -9 0 L -13 18 Q -12 24 -7 23 L -5 13 L -4 27 Q 0 30 3 26 L 4 13 L 6 25 Q 11 26 12 20 L 11 10 Q 18 11 19 4 Q 18 -1 9 -2 Z" fill="#c38b6a" stroke="#231b1c" stroke-width="2.5" stroke-linejoin="round"/>',
"think": '<path d="M -9 0 Q -11 13 -6 18 L 1 17 L 3 27 Q 7 29 9 24 L 9 11 Q 15 11 15 5 Q 14 -1 8 -2 Z" fill="#c38b6a" stroke="#231b1c" stroke-width="2.6" stroke-linejoin="round"/>',
}

PROPS_SVGS = {
"none": "",
"pointer": '<g transform="translate(2,14) rotate(8)"><rect x="-2.2" y="-6" width="4.4" height="72" rx="2" fill="#94a3b8" stroke="#1e293b" stroke-width="1.8"/><circle cx="0" cy="68" r="4.5" fill="#ef4444" stroke="#7f1d1d" stroke-width="1.5"/></g>',
"mug": '<g transform="translate(0,18) rotate(-8)"><path d="M 10 -6 Q 18 -6 18 2 Q 18 10 10 10" fill="none" stroke="#231b1c" stroke-width="3.2"/><rect x="-12" y="-12" width="23" height="27" rx="4" fill="#f8fafc" stroke="#231b1c" stroke-width="2.4"/><text x="-.5" y="5" text-anchor="middle" font-size="7" font-weight="800" fill="#b91c1c" font-family="sans-serif">3AM</text></g>',
"mic": '<g transform="translate(0,12) rotate(12)"><rect x="-3.5" y="-2" width="7" height="26" rx="2.5" fill="#334155" stroke="#0f172a" stroke-width="2"/><circle cx="0" cy="-8" r="8.5" fill="#94a3b8" stroke="#0f172a" stroke-width="2.2"/><line x1="-8" y1="-8" x2="8" y2="-8" stroke="#334155" stroke-width="2"/></g>',
"bug": '<g transform="translate(0,18) rotate(-6)"><rect x="-16" y="-12" width="32" height="28" rx="2" fill="#fef08a" stroke="#854d0e" stroke-width="2"/><text x="0" y="1" text-anchor="middle" font-size="8" font-weight="800" fill="#991b1b" font-family="sans-serif">BUG!</text><text x="0" y="11" text-anchor="middle" font-size="6.5" font-weight="700" fill="#713f12" font-family="sans-serif">#404</text></g>',
}

GAZE = {"center": [0, 0], "left": [-5.5, 0], "right": [5.5, 0], "up": [0, -4.5], "side": [6.2, -1]}
TALK_CYCLE = ["openA", "openE", "closedM", "openO", "openA", "openE", "openO", "closedM"]
MOUTHS = ["smile", "bigSmile", "openA", "openO", "openE", "closedM", "hmm", "wavy", "smirk"]

# [id, arms(L sh,el,wr,hand,layer / R), head(x,y,rot,shY), brows(LY,LRot,RY,RRot), gaze, eyeMode, mouth, fx, talk]
STATES = {
"idle":        dict(shL=10, elL=10, wrL=-6, handL="relaxed", layerL="mid", shR=-10, elR=-10, wrR=6, handR="relaxed", layerR="mid", headX=0, headY=0, headRot=0, shY=0, browLY=0, browLRot=0, browRY=0, browRRot=0, gaze="center", eyeMode="normal", mouth="smile", fx=None, talk=False),
"talking":     dict(shL=22, elL=68, wrL=-18, handL="open", layerL="mid", shR=-22, elR=-68, wrR=18, handR="open", layerR="mid", headX=0, headY=0, headRot=2, shY=0, browLY=-2, browLRot=0, browRY=-2, browRRot=0, gaze="center", eyeMode="normal", mouth="smile", fx=None, talk=True),
"explaining":  dict(shL=28, elL=86, wrL=-24, handL="open", layerL="mid", shR=-28, elR=-86, wrR=24, handR="open", layerR="mid", headX=0, headY=-2, headRot=-2, shY=-2, browLY=-3, browLRot=-3, browRY=-3, browRRot=3, gaze="center", eyeMode="normal", mouth="bigSmile", fx=None, talk=True),
"pointRight":  dict(shL=12, elL=16, wrL=-8, handL="relaxed", layerL="mid", shR=-84, elR=-6, wrR=0, handR="point", layerR="mid", headX=0, headY=0, headRot=4, shY=0, browLY=-2, browLRot=0, browRY=-4, browRRot=4, gaze="right", eyeMode="normal", mouth="smile", fx=None, talk=False),
"pointLeft":   dict(shL=84, elL=6, wrL=0, handL="point", layerL="mid", shR=-12, elR=-16, wrR=8, handR="relaxed", layerR="mid", headX=0, headY=0, headRot=-4, shY=0, browLY=-4, browLRot=-4, browRY=-2, browRRot=0, gaze="left", eyeMode="normal", mouth="smile", fx=None, talk=False),
"thinking":    dict(shL=16, elL=-132, wrL=15, handL="relaxed", layerL="mid", shR=78, elR=115, wrR=-8, handR="think", layerR="front", headX=-4, headY=2, headRot=-6, shY=0, browLY=2, browLRot=5, browRY=-5, browRRot=5, gaze="up", eyeMode="normal", mouth="hmm", fx="thinking", talk=False),
"eureka":      dict(shL=16, elL=20, wrL=-10, handL="relaxed", layerL="mid", shR=-128, elR=-42, wrR=4, handR="point", layerR="mid", headX=0, headY=-4, headRot=4, shY=-4, browLY=-6, browLRot=-4, browRY=-6, browRRot=4, gaze="center", eyeMode="normal", mouth="bigSmile", fx="eureka", talk=False),
"celebrate":   dict(shL=124, elL=38, wrL=-8, handL="open", layerL="mid", shR=-124, elR=-38, wrR=8, handR="open", layerR="mid", headX=0, headY=-6, headRot=0, shY=-8, browLY=-6, browLRot=-5, browRY=-6, browRRot=5, gaze="center", eyeMode="happy", mouth="bigSmile", fx="celebrate", talk=False),
"nervous":     dict(shL=16, elL=20, wrL=-10, handL="relaxed", layerL="mid", shR=-138, elR=-50, wrR=-18, handR="open", layerR="mid", headX=4, headY=12, headRot=11, shY=-6, browLY=-4, browLRot=-12, browRY=-4, browRRot=12, gaze="side", eyeMode="normal", mouth="wavy", fx="nervous", talk=False),
"facepalm":    dict(shL=184, elL=18, wrL=8, handL="open", layerL="front", shR=-14, elR=-18, wrR=8, handR="relaxed", layerR="mid", headX=0, headY=20, headRot=-8, shY=-8, browLY=3, browLRot=-10, browRY=3, browRRot=10, gaze="center", eyeMode="squint", mouth="wavy", fx="facepalm", talk=False),
"shrug":       dict(shL=28, elL=112, wrL=-32, handL="open", layerL="mid", shR=-28, elR=-112, wrR=32, handR="open", layerR="mid", headX=0, headY=4, headRot=5, shY=-12, browLY=-5, browLRot=-6, browRY=-5, browRRot=6, gaze="center", eyeMode="normal", mouth="smirk", fx=None, talk=False),
"thumbsUp":    dict(shL=14, elL=18, wrL=-10, handL="relaxed", layerL="mid", shR=-38, elR=-112, wrR=60, handR="thumbsUp", layerR="mid", headX=0, headY=-2, headRot=-3, shY=0, browLY=-3, browLRot=0, browRY=-5, browRRot=4, gaze="center", eyeMode="wink", mouth="bigSmile", fx=None, talk=False),
"wave":        dict(shL=14, elL=18, wrL=-10, handL="relaxed", layerL="mid", shR=-108, elR=-64, wrR=0, handR="wave", layerR="mid", headX=0, headY=-2, headRot=5, shY=-2, browLY=-4, browLRot=-3, browRY=-4, browRRot=3, gaze="center", eyeMode="happy", mouth="bigSmile", fx=None, talk=False),
"sideEye":     dict(shL=28, elL=-112, wrL=16, handL="fist", layerL="mid", shR=-28, elR=112, wrR=-16, handR="fist", layerR="mid", headX=-3, headY=0, headRot=-4, shY=0, browLY=2, browLRot=4, browRY=-7, browRRot=6, gaze="side", eyeMode="normal", mouth="smirk", fx=None, talk=False),
"shocked":     dict(shL=118, elL=62, wrL=-14, handL="open", layerL="mid", shR=-118, elR=-62, wrR=14, handR="open", layerR="mid", headX=0, headY=-4, headRot=0, shY=-6, browLY=-8, browLRot=-8, browRY=-8, browRRot=8, gaze="center", eyeMode="normal", mouth="openO", fx="shocked", talk=False),
}

NUMERIC = ["shL","elL","wrL","shR","elR","wrR","headX","headY","headRot","shY","browLY","browLRot","browRY","browRRot"]
POSE_KEYS = NUMERIC + ["handL","layerL","handR","layerR","gaze","eyeMode","mouth","fx"]

CROPS = {
    "full":  ("0 0 600 720", 600, 720),
    "waist": ("55 25 490 500", 490, 500),
}


def ease_out_cubic(p):
    return 1 - (1 - p) ** 3


def ease_out_back(p):
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2


def lerp_pose(a, b, t):
    out = {}
    for k in POSE_KEYS:
        if k in NUMERIC:
            out[k] = a[k] + (b[k] - a[k]) * t
        else:
            out[k] = b[k]
    return out


def blink_val(t, blink_times):
    """0..1 eyelid curve: 75ms close, 95ms open (mirrors studio)."""
    for bt in blink_times:
        dt = (t - bt) * 1000.0
        if 0 <= dt < 75:
            return dt / 75
        if 75 <= dt < 170:
            return 1 - (dt - 75) / 95
    return 0.0


def frame_svg(t, pose, talk, blink_times, outfit="jacket", prop="none",
              crop="full", shadow=True, out_w=None, out_h=None):
    """Build the SVG string for one frame. t is shot-local seconds."""
    p = pose
    exShL = exElL = exWrL = exShR = exElR = exWrR = exHRot = exHY = 0.0
    breathY = math.sin(t * 2.1) * 2.2
    bodyLean = math.sin(t * 1.05) * 0.8
    fxt = {k: '' for k in FXD_KEYS}
    fx_disp = {k: 'none' for k in FXD_KEYS}
    sid_fx = p.get("fx")
    if sid_fx == "celebrate":
        breathY = -abs(math.sin(t * 6.5)) * 12
        exShL = math.sin(t * 6.5) * 8
        exShR = -exShL
        fx_disp["CELEBRATE"] = "inline"
        fxt["CELEBRATE"] = f'transform="translate(0,{math.sin(t*4)*6:.1f})"'
    elif sid_fx == "nervous":
        exHRot = math.sin(t * 18) * 1.4
        exElR = math.sin(t * 12) * 8
        fx_disp["NERVOUS"] = "inline"
        fxt["NERVOUS"] = f'transform="translate(388,{160+((t*18)%16):.1f})"'
    elif sid_fx == "eureka":
        fx_disp["EUREKA"] = "inline"
        fxt["EUREKA"] = f'transform="translate(300,42) scale({1+math.sin(t*5)*.08:.3f})"'
    elif sid_fx == "thinking":
        fx_disp["THINKING"] = "inline"
        fxt["THINKING"] = f'transform="translate(394,{116+math.sin(t*3)*5:.1f})"'
    elif sid_fx == "facepalm":
        fx_disp["FACEPALM"] = "inline"
    elif sid_fx == "shocked":
        fx_disp["SHOCKED"] = "inline"

    if talk:
        exHY = math.sin(t * 11) * 1.5
        exHRot += math.sin(t * 3.8) * 2.8
        exElL += math.sin(t * 5.2) * 9
        exElR += math.cos(t * 5.6) * 9
        exWrL += math.sin(t * 7.5) * 6
        exWrR -= math.sin(t * 7.5) * 6

    if p["eyeMode"] == "happy":
        mouth = p["mouth"]
    else:
        mouth = TALK_CYCLE[int(t * 9.2) % len(TALK_CYCLE)] if talk else p["mouth"]

    totalBodyY = breathY + p["shY"]
    hy = p["headY"] + exHY + breathY * 0.35
    hRot = p["headRot"] + exHRot
    px, py = GAZE.get(p["gaze"], [0, 0])
    fShL = p["shL"] + exShL
    fElL = p["elL"] + exElL
    fWrL = p["wrL"] + exWrL
    fShR = p["shR"] + exShR
    fElR = p["elR"] + exElR
    fWrR = p["wrR"] + exWrR

    armL = (ARM_L.replace("{SH_L}", f"{fShL:.2f}").replace("{EL_L}", f"{fElL:.2f}")
                .replace("{WR_L}", f"{fWrL:.2f}")
                .replace("{HAND_L}", HAND_SVGS.get(p["handL"], HAND_SVGS["relaxed"]) + WRIST_CAP)
                .replace("{OF_J}", "inline" if outfit == "jacket" else "none")
                .replace("{OF_S}", "inline" if outfit == "shirt" else "none"))
    armR = (ARM_R.replace("{SH_R}", f"{fShR:.2f}").replace("{EL_R}", f"{fElR:.2f}")
                .replace("{WR_R}", f"{fWrR:.2f}")
                .replace("{HAND_R}", HAND_SVGS.get(p["handR"], HAND_SVGS["relaxed"]) + WRIST_CAP)
                .replace("{PROP}", PROPS_SVGS.get(prop, ""))
                .replace("{OF_J}", "inline" if outfit == "jacket" else "none")
                .replace("{OF_S}", "inline" if outfit == "shirt" else "none"))

    mdisp = {m: "none" for m in MOUTHS}
    mdisp[mouth] = "inline"
    eyedisp = {"EYE_NORMAL": "none", "EYE_HAPPY": "none", "EYE_SQUINT": "none", "EYE_WINK": "none"}
    eyedisp["EYE_" + p["eyeMode"].upper()] = "inline"

    vb, vw, vh = CROPS[crop]
    ow = out_w or vw
    oh = out_h or vh

    s = BASE
    rep = {
        "{VB}": vb, "{OW}": str(ow), "{OH}": str(oh),
        "{UP_T}": f'translate(300,{505+totalBodyY:.2f}) rotate({bodyLean:.2f})',
        "{HEAD_T}": f'translate({300+p["headX"]:.2f},{350+hy:.2f}) rotate({hRot:.2f})',
        "{BROWL_T}": f'translate(0,{p["browLY"]:.2f}) rotate({p["browLRot"]:.2f},263,193)',
        "{BROWR_T}": f'translate(0,{p["browRY"]:.2f}) rotate({p["browRRot"]:.2f},337,193)',
        "{PUP_T}": f'translate({px:.2f},{py:.2f})',
        "{BL_RY}": f"{blink_val(t, blink_times)*15:.2f}",
        "{SH_RX}": f"{86-max(0,-totalBodyY)*1.2:.1f}",
        "{SH_OP}": ".2" if shadow else "0",
        "{MOUST_T}": f'translate(300,{"266.8" if mouth in ("bigSmile","openA") else "269"})',
        "{OF_J}": "inline" if outfit == "jacket" else "none",
        "{OF_S}": "inline" if outfit == "shirt" else "none",
        "{ARMS_MID}": (armL if p["layerL"] == "mid" else "") + (armR if p["layerR"] == "mid" else ""),
        "{ARMS_FRONT}": (armL if p["layerL"] == "front" else "") + (armR if p["layerR"] == "front" else ""),
    }
    for k, v in eyedisp.items():
        rep["{(%s)}" % k if False else "{%s}" % k] = v
    for m in MOUTHS:
        rep["{M_%s}" % m] = mdisp[m]
    for k in FXD_KEYS:
        rep["{FX_%s}" % k] = fx_disp[k]
        rep["{FXT_%s}" % k] = fxt[k]
    for tok, v in rep.items():
        s = s.replace(tok, v)
    return s


FXD_KEYS = ["EUREKA", "NERVOUS", "THINKING", "CELEBRATE", "FACEPALM", "SHOCKED"]


def render_png(svg_str, path):
    cairosvg.svg2png(bytestring=svg_str.encode(), write_to=path)


def render_shot(shot_dir, fps, dur, pose_fn, crop="full", out_w=None, out_h=None,
                blink_times=None, start=0.0, shadow=True):
    """pose_fn(t) -> (pose, talk, outfit, prop, shadow). Writes f_0000.png ..."""
    os.makedirs(shot_dir, exist_ok=True)
    n = int(round(dur * fps))
    blink_times = blink_times or default_blinks(dur)
    for i in range(n):
        t = start + i / fps
        pose, talk, outfit, prop, _ = pose_fn(t)
        svg = frame_svg(t, pose, talk, blink_times, outfit, prop, crop,
                        shadow, out_w, out_h)
        render_png(svg, os.path.join(shot_dir, "f_%04d.png" % i))
    return n


def default_blinks(dur, seed=3):
    times, t = [], 1.6
    k = seed
    while t < dur:
        times.append(t)
        t += 2.6 + ((k * 37) % 17) / 10.0
        k += 1
    return times
