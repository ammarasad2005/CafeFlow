#!/usr/bin/env python3
"""Full-length RGBA overlay sequences for the demo (segB1) and features (segB2)
segments: mascot + conversation clouds on transparent 1280x720, 15 fps.

Outputs /tmp/overlay/b1/f_*.png and /tmp/overlay/b2/f_*.png
"""
import json, os, sys

sys.path.insert(0, "/home/z/my-project/scripts/slides")
sys.path.insert(0, "/home/z/my-project/scripts/puppet")
import build_slides as BS
from design import W, H

TL = json.load(open("/tmp/work/tl.json"))
FPS = 15


def render_overlay(name, dur, shots):
    outdir = f"/tmp/overlay/{name}"
    os.makedirs(outdir, exist_ok=True)
    n = int(round(dur * FPS))
    for i in range(n):
        t = i / FPS
        gt_start = {"b1": TL["offB1"], "b2": TL["offB2"]}[name]
        gt = gt_start + t
        canvas = BS.Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for shot in shots:
            BS.paste_meteor(canvas, shot, gt)
        for b in TL["bubbles"]:
            if b["anchor"] in shots:
                BS.paste_cloud(canvas, b, gt)
        # fast path: fully transparent frame
        if not canvas.getbbox():
            canvas.save(f"{outdir}/f_%04d.png" % i, optimize=True)
        else:
            canvas.save(f"{outdir}/f_%04d.png" % i)
        if i % 150 == 0:
            print(f"{name}: {i}/{n}", flush=True)
    print(f"{name}: {n} frames done")


def main():
    render_overlay("b1", TL["b1"], ["hook_demo", "done_demo", "reg_done"])
    render_overlay("b2", TL["b2"],
                   ["corner_features_a", "corner_features_b", "reg_features"])


if __name__ == "__main__":
    main()
