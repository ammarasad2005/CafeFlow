#!/usr/bin/env python3
"""Render frame sequences for the SECOND mascot ("the Regular").

Drives the uploaded Presenter Studio HTML in headless chromium with
requestAnimationFrame disabled; a deterministic renderAt(t) port of
animateLoop (settled pose + procedural overlays + deterministic blink)
is applied per frame. The SVG element is screenshotted with transparent
background, cropped to a fixed content box and resized to the shot's
target size.

Usage: python3 render_reg.py [shot ...]   (default: all reg_* shots)
Output: /tmp/puppet2/<shot>/f_0000.png ... 15 fps RGBA (final paste size)
"""
import json, os, sys
from PIL import Image

TL = json.load(open("/tmp/work/tl.json"))
FPS = 15
HTML = "file:///home/z/my-project/upload/gemini-code-1796163011208.html"
OUT = "/tmp/puppet2"

VIEWBOX = {"chest": (120, 30, 720, 600), "full": (0, 0, 960, 1480)}

# shot -> (preset, prop, badge_idx, crop, target_h)
SPEC = {
    "reg_problem":  ("shrug",    "mug",     None, "chest", 228),
    "reg_d5":       ("shocked",  None,      2,    "chest", 166),
    "reg_done":     ("celebrate",None,      None, "chest", 232),
    "reg_features": ("pointR",   "pointer", 5,    "chest", 234),
    "reg_endcard":  ("wave",     None,      None, "full",  218),
}

RENDER_AT = r"""
(window.__renderAt = (t, blinkTimes) => {
  const set = (id, attr, val) => document.getElementById(id).setAttribute(attr, val);
  const P = window.__target, preset = window.__preset;
  const GZ = {center:[0,0], right:[4.2,.3], left:[-4.2,.3],
              up:[2.2,-3.2], side:[-4.5,-.5]}[P.gaze] || [0,0];
  const gx = GZ[0] + Math.sin(t*.7)*.4, gy = GZ[1] + Math.cos(t*.9)*.2;
  let bounceY = 0, gRel = 0, gRsh = 0, shLift = 0;
  if (preset === "wave"){ gRel += Math.sin(t*7.5)*18; gRsh += Math.sin(t*7.5)*4; }
  if (preset === "celebrate"){ bounceY = -Math.abs(Math.sin(t*6.2))*12; }
  if (preset === "shrug"){ shLift = 12; }
  const breath = Math.sin(t*1.9)*2.2;
  let blinkVal = 0;
  for (const bt of blinkTimes){
    const dt = (t - bt)*1000;
    if (dt >= 0 && dt < 75) blinkVal = dt/75;
    else if (dt >= 75 && dt < 170) blinkVal = 1-(dt-75)/95;
  }
  set("charRoot","transform",`translate(0,${bounceY.toFixed(2)})`);
  set("upperBody","transform",`translate(0,${breath.toFixed(2)}) rotate(${P.bodyLean.toFixed(2)} 480 760)`);
  set("headGroup","transform",`translate(0,4) rotate(${P.headTilt.toFixed(2)} 480 340)`);
  set("browL","transform",`translate(0,${(-P.browL).toFixed(2)})`);
  set("browR","transform",`translate(0,${(-P.browR).toFixed(2)})`);
  set("legLGroup","transform",`translate(428,780) rotate(${P.lLeg.toFixed(2)})`);
  set("legRGroup","transform",`translate(532,780) rotate(${P.rLeg.toFixed(2)})`);
  set("shinL","transform",`translate(0,285) rotate(${(-P.lLeg*.6).toFixed(2)})`);
  set("shinR","transform",`translate(0,285) rotate(${(-P.rLeg*.6).toFixed(2)})`);
  set("armLGroup","transform",`translate(346,${(446-shLift).toFixed(2)}) rotate(${P.lSh.toFixed(2)})`);
  set("upperScaleL","transform",`scale(1,${P.lUs.toFixed(3)})`);
  set("forearmL","transform",`translate(0,${(132*P.lUs).toFixed(2)}) rotate(${P.lEl.toFixed(2)})`);
  set("handL","transform",`translate(0,122) rotate(${P.lWr.toFixed(2)})`);
  set("propMugL","transform",`translate(-10,20) rotate(${(-(P.lSh+P.lEl+P.lWr+P.bodyLean)).toFixed(2)})`);
  set("armRGroup","transform",`translate(614,${(446-shLift).toFixed(2)}) rotate(${(P.rSh+gRsh).toFixed(2)})`);
  set("upperScaleR","transform",`scale(1,${P.rUs.toFixed(3)})`);
  set("forearmR","transform",`translate(0,${(132*P.rUs).toFixed(2)}) rotate(${(P.rEl+gRel).toFixed(2)})`);
  set("handR","transform",`translate(0,122) rotate(${P.rWr.toFixed(2)})`);
  window.updateEyesSVG(P.eye, blinkVal, gx, gy);
  window.updateMouthSVG(0, 1, P.mouth);
}); 0
"""

SETUP_JS = r"""
() => {
  el("bgSelect").value = "transparent";
  el("bgSelect").dispatchEvent(new Event("change"));
  el("stageBox").style.background = "transparent";
  el("stageBox").style.backgroundImage = "none";
  document.body.style.background = "transparent";
  el("groundShadow").style.display = "none";
  const r = document.getElementById("characterSvg").getBoundingClientRect();
  window.__elW = r.width; window.__elH = r.height;
  return [r.width, r.height];
}
"""

CONFIGURE_JS = r"""
([preset, prop, badge, crop]) => {
  el("camSelect").value = crop;
  el("camSelect").dispatchEvent(new Event("change"));
  applyPreset(preset);
  for (const id of ["chkMug", "chkPointer"]){
    const c = document.getElementById(id);
    c.checked = false; c.dispatchEvent(new Event("change"));
  }
  if (prop){
    const c = document.getElementById(prop === "mug" ? "chkMug" : "chkPointer");
    c.checked = true; c.dispatchEvent(new Event("change"));
  }
  const sel = document.getElementById("reactionSelect");
  sel.selectedIndex = badge || 0;
  sel.dispatchEvent(new Event("change"));
  window.__target = Object.assign({}, target);
  window.__preset = preset;
}
"""


def default_blinks(dur):
    times, t, k = [], 1.6, 3
    while t < dur:
        times.append(round(t, 3))
        t += 2.6 + ((k * 37) % 17) / 10.0
        k += 1
    return times


def render_shot(page, name):
    preset, prop, badge, crop, target_h = SPEC[name]
    meta = TL["shots"][name]
    dur = meta["t1"] - meta["t0"]
    n = int(round(dur * FPS))
    outdir = os.path.join(OUT, name)
    os.makedirs(outdir, exist_ok=True)
    for f in os.listdir(outdir):
        os.remove(os.path.join(outdir, f))

    page.evaluate(CONFIGURE_JS, [preset, prop, badge, crop])
    el_w, el_h = page.evaluate("() => [window.__elW, window.__elH]")
    vx, vy, vw, vh = VIEWBOX[crop]
    s = min(el_w / vw, el_h / vh)
    cw, ch = vw * s, vh * s
    ox, oy = (el_w - cw) / 2, (el_h - ch) / 2
    box = (ox, oy, ox + cw, oy + ch)

    blinks = default_blinks(dur + 0.2)
    raws = []
    for i in range(n):
        t = i / FPS
        page.evaluate("([t, b]) => window.__renderAt(t, b)", [t, blinks])
        p = os.path.join(outdir, "raw_%04d.png" % i)
        page.locator("#characterSvg").screenshot(path=p, omit_background=True)
        raws.append(p)
        if i % 30 == 0:
            print(f"{name}: {i}/{n}", flush=True)

    # fixed content-box crop, then union alpha bbox, then resize
    frames = [Image.open(p).convert("RGBA").crop(box) for p in raws]
    u = None
    for im in frames:
        bb = im.split()[3].getbbox()
        if bb:
            u = bb if u is None else (min(u[0], bb[0]), min(u[1], bb[1]),
                                      max(u[2], bb[2]), max(u[3], bb[3]))
    for i, (im, p) in enumerate(zip(frames, raws)):
        im2 = im.crop(u)
        tw2 = max(1, round(im2.width * target_h / im2.height))
        im2.resize((tw2, target_h), Image.LANCZOS).save(
            os.path.join(outdir, "f_%04d.png" % i))
        os.remove(p)
    print(f"{name}: {n} frames -> {outdir} (final {tw2}x{target_h})")


def main():
    from playwright.sync_api import sync_playwright
    names = sys.argv[1:] or list(SPEC.keys())
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--force-color-profile=srgb"])
        page = b.new_page(viewport={"width": 1100, "height": 1600})
        page.add_init_script("window.requestAnimationFrame = function(){return 0;};")
        page.goto(HTML)
        page.wait_for_timeout(500)
        page.evaluate(SETUP_JS)
        page.evaluate(RENDER_AT)
        for name in names:
            render_shot(page, name)
        b.close()


if __name__ == "__main__":
    main()
