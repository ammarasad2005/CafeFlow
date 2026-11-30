#!/usr/bin/env python3
"""Record the real CafeFlow walkthrough — beat-timed, with load-guards.
Logs T0 (beats start) and prints beat wall-clock times for trim mapping."""
import asyncio, os, time
from playwright.async_api import async_playwright

URL = "https://cafe-flow-fast.vercel.app"
OUT = "/tmp/walk/raw3"
os.makedirs(OUT, exist_ok=True)

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        ctx = await browser.new_context(
            viewport={"width": 375, "height": 758},
            device_scale_factor=2, is_mobile=True, has_touch=True,
            record_video_dir=OUT,
            record_video_size={"width": 375, "height": 758},
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
        )
        page = await ctx.new_page()
        wall = {"t0": None}

        async def hold(s, label=""):
            if label:
                print(f"  beat {label} at video t={time.time()-wall['t0']:.2f}", flush=True)
            await page.wait_for_timeout(int(s * 1000))

        t_start = time.time()
        await page.goto(URL, wait_until="networkidle", timeout=60000)
        # guard: entry content really rendered
        await page.wait_for_selector("text=Decide before the counter", timeout=30000)
        await page.wait_for_timeout(2600)     # entrance animations settle
        wall["t0"] = time.time()
        print(f"T0 at {wall['t0']-t_start:.2f}", flush=True)

        async def smooth_scroll_to(y, steps=3, pause=0.55):
            for i in range(1, steps + 1):
                await page.evaluate(f"window.scrollTo({{top: {y} * {i} / {steps}, behavior: 'smooth'}})")
                await page.wait_for_timeout(int(pause * 1000))

        # ---- BEATS (video-time targets in comments = raw t0 + offset) ----
        await hold(14.45)                                    # -> 202.2 entry idle
        await page.click("text=Peek today's board")          # click ~203.7
        await page.wait_for_selector("text=Seekh Kebab Roll", timeout=30000)
        await hold(2.0, "board-top")                         # board top hold
        await smooth_scroll_to(204, steps=3, pause=0.62)     # scroll 205.7-207.6
        await hold(2.6, "unavailable")                       # hold group 207.6-210.2
        await page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
        await hold(1.6)                                      # top again
        await page.click("button:has-text('Cafe Blue')")
        await page.wait_for_selector("text=Kung Pao", timeout=30000)
        await hold(2.0, "blue")                              # blue board
        await page.click("button:has-text('Cafe Red')")
        await page.wait_for_selector("text=Seekh Kebab Roll", timeout=30000)
        await hold(2.69, "red-back")

        await page.click("button:has-text('Add') >> nth=0")  # ~217 first add
        await page.wait_for_selector("text=Your order card", timeout=30000)
        await hold(4.0, "add1")
        await page.click("button:has-text('Add') >> nth=1")
        await hold(2.0, "add2")
        await page.click("button:has-text('Add') >> nth=2")
        await hold(5.0, "add3")

        await page.click("button:has-text('My card')")
        await page.wait_for_selector("text=Order total", timeout=30000)
        await hold(2.5, "mycard")
        await page.click("button:has-text('✕') >> nth=2")    # remove samosa
        await hold(4.5, "removed")

        await page.click("button:has-text('Done')")
        await page.wait_for_selector("text=Show this list at the counter", timeout=30000)
        await hold(13.5, "final")                            # hold to ~249
        await ctx.close()
        await browser.close()
        print(f"DONE total {time.time()-t_start:.2f}s", flush=True)

asyncio.run(main())
