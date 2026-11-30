#!/usr/bin/env python3
"""12s diagnostic: entry 0-10s wall, click Peek at 10s. Logs h1 every second."""
import asyncio, os, time
from playwright.async_api import async_playwright

URL = "https://cafe-flow-fast.vercel.app"
OUT = "/tmp/walk/diag"
os.makedirs(OUT, exist_ok=True)

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        ctx = await browser.new_context(
            viewport={"width": 375, "height": 758}, device_scale_factor=1,
            is_mobile=True, has_touch=True,
            record_video_dir=OUT, record_video_size={"width": 375, "height": 758},
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
        page = await ctx.new_page()
        t0 = time.time()
        await page.goto(URL, wait_until="networkidle", timeout=60000)
        await page.wait_for_selector("text=Decide before the counter", timeout=30000)
        print(f"t={time.time()-t0:.1f} guard-passed", flush=True)
        for i in range(10):
            await page.wait_for_timeout(1000)
            h1 = await page.evaluate("() => (document.querySelector('h1')||{}).innerText || '(none)'")
            print(f"t={time.time()-t0:.1f} h1={h1}", flush=True)
        await page.click("text=Peek today's board")
        await page.wait_for_selector("text=Seekh Kebab Roll", timeout=30000)
        print(f"t={time.time()-t0:.1f} board-loaded", flush=True)
        await page.wait_for_timeout(1500)
        await ctx.close()
        await browser.close()
        print("done", flush=True)

asyncio.run(main())
