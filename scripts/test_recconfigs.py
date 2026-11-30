#!/usr/bin/env python3
"""Test Playwright video configs: which yields full-bleed correct-aspect content."""
import asyncio, io, os, subprocess
import numpy as np
from PIL import Image
from playwright.async_api import async_playwright

URL = "https://cafe-flow-fast.vercel.app"
OUT = "/tmp/walk/vtest"
os.makedirs(OUT, exist_ok=True)

CONFIGS = [
    ("dpr1_size750", 1, {"width": 750, "height": 1516}),
    ("dpr1_size375", 1, {"width": 375, "height": 758}),
    ("dpr2_size375", 2, {"width": 375, "height": 758}),
]

async def rec(name, dpr, size):
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        ctx = await browser.new_context(
            viewport={"width": 375, "height": 758}, device_scale_factor=dpr,
            is_mobile=True, has_touch=True, record_video_dir=f"{OUT}/{name}",
            record_video_size=size,
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
        page = await ctx.new_page()
        await page.goto(URL, wait_until="networkidle", timeout=60000)
        await page.wait_for_timeout(3000)
        await page.click("text=Peek today's board")
        await page.wait_for_selector("text=Seekh Kebab Roll", timeout=30000)
        await page.wait_for_timeout(2000)
        await ctx.close()
        await browser.close()
    # analyze
    f = os.listdir(f"{OUT}/{name}")[0]
    path = f"{OUT}/{name}/{f}"
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v",
                         "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                        capture_output=True, text=True)
    dims = pr.stdout.strip()
    p2 = subprocess.run(["ffmpeg", "-ss", "4", "-i", path, "-frames:v", "1",
                         "-f", "image2", "-c:v", "png", "-"], capture_output=True)
    im = Image.open(io.BytesIO(p2.stdout)).convert("RGB")
    a = np.array(im); h, w, _ = a.shape
    rowstd = a.reshape(h, -1).std(axis=1)
    rows = np.where(rowstd > 8)[0]
    colstd = a.reshape(-1, w).std(axis=0) if False else a.transpose(2, 0, 1).reshape(3, -1).std(axis=0)
    cols = np.where(colstd > 8)[0]
    print(f"{name}: video={dims}  frame={w}x{h}  content rows {rows.min()}-{rows.max()}  cols {cols.min()}-{cols.max()}")

async def main():
    for name, dpr, size in CONFIGS:
        try:
            await rec(name, dpr, size)
        except Exception as e:
            print(f"{name}: FAILED {e}")

asyncio.run(main())
