#!/usr/bin/env python3
"""Record walkthrough v4 — skeleton-proof:
1. warm-up page loads board fully (API warm)
2. recording page: wait entry guard + wait loading-skeleton detached
3. beat schedule identical to narration plan
4. post-verify frames (entry/board/counter signatures), retry up to 3x
"""
import asyncio, glob, os, subprocess, io, time
import numpy as np
from PIL import Image
from playwright.async_api import async_playwright

URL = "https://cafe-flow-fast.vercel.app"
OUT = "/tmp/walk/raw4"

def frame_sig(path_or_bytes, t=None):
    if t is None:
        r = subprocess.run(["ffmpeg", "-i", path_or_bytes, "-frames:v", "1",
                            "-f", "image2", "-c:v", "png", "-"], capture_output=True)
    else:
        r = subprocess.run(["ffmpeg", "-ss", str(t), "-i", path_or_bytes, "-frames:v", "1",
                            "-f", "image2", "-c:v", "png", "-"], capture_output=True)
    a = np.array(Image.open(io.BytesIO(r.stdout)).convert("RGB"))
    band = a[100:350, 20:354]
    navy = ((a[:, :, 0] < 70) & (a[:, :, 1] < 90) & (a[:, :, 2] > 90)).mean()
    return band.std(), navy * 100

def is_skeleton(std, navy):
    return std < 16 and navy < 9.5

async def attempt(idx):
    d = f"{OUT}/try{idx}"
    os.makedirs(d, exist_ok=True)
    async with async_playwright() as p:
        # warm-up (separate page)
        b0 = await p.chromium.launch()
        c0 = await b0.new_context(viewport={"width": 375, "height": 758})
        p0 = await c0.new_page()
        await p0.goto(URL, wait_until="networkidle", timeout=60000)
        try:
            await p0.wait_for_selector("text=Seekh Kebab Roll", timeout=30000)
        except Exception:
            pass
        await p0.wait_for_timeout(2500)
        await c0.close(); await b0.close()
        print("warm-up done", flush=True)

        browser = await p.chromium.launch()
        ctx = await browser.new_context(
            viewport={"width": 375, "height": 758}, device_scale_factor=1,
            is_mobile=True, has_touch=True,
            record_video_dir=d, record_video_size={"width": 375, "height": 758},
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
        page = await ctx.new_page()
        t0 = time.time()
        await page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_selector("text=Decide before the counter", timeout=60000)
        # wait skeleton gone (if it ever showed)
        try:
            await page.wait_for_selector("text=Loading today's board", state="detached", timeout=45000)
        except Exception:
            pass
        await page.wait_for_timeout(2500)          # entrance animations
        T0 = time.time() - t0
        print(f"T0={T0:.2f}", flush=True)

        async def hold(s, label=""):
            if label:
                print(f"  beat {label} at rel={time.time()-t0-T0:.2f}", flush=True)
            await page.wait_for_timeout(int(s * 1000))

        async def smooth_scroll_to(y, steps=3, pause=0.62):
            for i in range(1, steps + 1):
                await page.evaluate(f"window.scrollTo({{top: {y} * {i} / {steps}, behavior: 'smooth'}})")
                await page.wait_for_timeout(int(pause * 1000))

        await hold(14.45)
        await page.click("text=Peek today's board")
        await page.wait_for_selector("text=Seekh Kebab Roll", timeout=30000)
        await hold(2.0, "board-top")
        await smooth_scroll_to(204)
        await hold(2.6, "unavailable")
        await page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
        await hold(1.6)
        await page.click("button:has-text('Cafe Blue')")
        await page.wait_for_selector("text=Kung Pao", timeout=30000)
        await hold(2.0, "blue")
        await page.click("button:has-text('Cafe Red')")
        await page.wait_for_selector("text=Seekh Kebab Roll", timeout=30000)
        await hold(2.69, "red-back")
        await page.click("button:has-text('Add') >> nth=0")
        await page.wait_for_selector("text=Your order card", timeout=30000)
        await hold(4.0, "add1")
        await page.click("button:has-text('Add') >> nth=1")
        await hold(2.0, "add2")
        await page.click("button:has-text('Add') >> nth=2")
        await hold(5.0, "add3")
        await page.click("button:has-text('My card')")
        await page.wait_for_selector("text=Order total", timeout=30000)
        await hold(2.5, "mycard")
        await page.click("button:has-text('✕') >> nth=2")
        await hold(4.5, "removed")
        await page.click("button:has-text('Done')")
        await page.wait_for_selector("text=Show this list at the counter", timeout=30000)
        await hold(13.5, "final")
        await ctx.close()
        await browser.close()

    f = glob.glob(f"{d}/*.webm")[0]
    # total duration
    pr = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                         "-of", "csv=p=0", f], capture_output=True, text=True)
    dur = float(pr.stdout.strip())
    print(f"video {f} dur={dur:.2f}", flush=True)

    # verify: entry at rel 8 (video T0+8), board at rel 22, counter at rel 55
    ok = True
    for rel, want in [(8, "entry"), (20, "board"), (30, "board"), (55, "any")]:
        vt = T0 + rel
        if vt >= dur - 0.3:
            continue
        std, navy = frame_sig(f, vt)
        skel = is_skeleton(std, navy)
        print(f"  rel={rel} vt={vt:.1f} std={std:.0f} navy={navy:.1f} {'SKELETON!' if skel else want}", flush=True)
        if skel:
            ok = False
    return f, T0, ok

async def main():
    for i in range(1, 4):
        print(f"=== attempt {i} ===", flush=True)
        f, T0, ok = await attempt(i)
        if ok:
            print(f"VERIFIED {f} T0={T0:.2f}", flush=True)
            return
        print("attempt failed — retrying", flush=True)
    raise SystemExit("all attempts failed")

asyncio.run(main())
