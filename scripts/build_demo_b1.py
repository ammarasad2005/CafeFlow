#!/usr/bin/env python3
"""Rebuild segB1 deterministically: take1 webm -> CFR PNGs -> PIL punch-zoom head
+ mascot overlay + clouds -> encode. (The ffmpeg zoompan+concat graph shifted
content; PNG pipeline is exact.)

Output: /tmp/work/v2_segB1.mp4  (video only; audio muxed in assembly_v2)
"""
import json, os, subprocess, sys

sys.path.insert(0, "/home/z/my-project/scripts/slides")
sys.path.insert(0, "/home/z/my-project/scripts/puppet")
import build_slides as BS
from design import W, H

TL = json.load(open("/tmp/work/tl.json"))
BASE = "/tmp/demo/b1"
OUT = "/tmp/work/v2_segB1.mp4"


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-2000:])
        raise SystemExit("FAILED: " + " ".join(cmd[:8]))


def main():
    os.makedirs(BASE, exist_ok=True)
    take = TL["take1"]["video"]
    t0 = TL["take1"]["t0"]
    b1 = TL["b1"]
    offB1 = TL["offB1"]

    # 1) decode to CFR 30fps PNGs
    if not os.path.exists(f"{BASE}/done_decode"):
        run(["ffmpeg", "-y", "-v", "error",
             "-ss", f"{t0 - 0.4:.2f}", "-to", f"{t0 - 0.4 + b1:.2f}", "-i", take,
             "-vf", "fps=30", "-q:v", "2", f"{BASE}/b_%05d.png"])
        open(f"{BASE}/done_decode", "w").write("1")
    frames = sorted(f for f in os.listdir(BASE) if f.startswith("b_"))
    n = len(frames)
    print(f"decoded {n} frames ({n/30:.2f}s)")

    # 2) composite: punch-zoom head (1.0s) + mascot overlays + clouds
    for i in range(n):
        t = i / 30.0
        img = BS.Image.open(f"{BASE}/b_{i+1:05d}.png").convert("RGBA")
        if t < 1.0:  # punch-in zoom 1.10 -> 1.00
            p = t / 1.0
            z = 1.10 - 0.10 * p
            zw, zh = int(W * z), int(H * z)
            big = img.resize((zw, zh), BS.Image.LANCZOS)
            img = big.crop(((zw - W) // 2, (zh - H) // 2,
                            (zw - W) // 2 + W, (zh - H) // 2 + H))
        else:
            img = img.crop((0, 0, W, H))
        canvas = img.convert("RGBA")
        gt = offB1 + t
        for shot in ["hook_demo", "done_demo"]:
            BS.paste_meteor(canvas, shot, gt)
        for bub in TL["bubbles"]:
            if bub["anchor"] in ("hook_demo", "done_demo"):
                BS.paste_cloud(canvas, bub, gt)
        canvas.convert("RGB").save(f"{BASE}/c_{i:05d}.png")
        if i % 300 == 0:
            print(f"composite {i}/{n}", flush=True)

    # 3) encode
    run(["ffmpeg", "-y", "-v", "error", "-framerate", "30",
         "-i", f"{BASE}/c_%05d.png", "-r", "30",
         "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
         "-pix_fmt", "yuv420p", OUT])
    d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", OUT], capture_output=True, text=True)
    print(f"segB1 rebuilt: {d.stdout.strip()}s")


if __name__ == "__main__":
    main()
