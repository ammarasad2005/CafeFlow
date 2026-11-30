#!/usr/bin/env python3
"""Record the real CafeFlow product walkthrough — beat-timed to the narration.
Output: /tmp/walkthrough_raw.webm (750x1516, 2x DPR). Beat schedule starts at T0
(after entry screen settles); total beat span 60s."""
import asyncio, os, time
from playwright.async_api import async_playwright

URL = "https://cafe-flow-fast.vercel.app"
OUT = "/tmp/walk/raw"
os.makedirs(OUT, exist_ok=True)

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--force-prefers-reduced-motion=no"])
        ctx = await browser.new_context(
            viewport={"width": 375, "height": 758},
            device_scale_factor=2, is_mobile=True, has_touch=True,
            record_video_dir=OUT,
            record_video_size={"width": 750, "height": 1516},
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
        )
        page = await ctx.new_page()
        t0 = time.time()
        await page.goto(URL, wait_until="networkidle", timeout=60000)
        # let entrance animations finish
        await page.wait_for_timeout(2600)
        print(f"T0 at {time.time()-t0:.2f}s", flush=True)

        async def hold(s):
            await page.wait_for_timeout(int(s * 1000))

        async def smooth_scroll_to(y, steps=3, pause=0.55):
            for i in range(1, steps + 1):
                await page.evaluate(f"window.scrollTo({{top: {y} * {i} / {steps}, behavior: 'smooth'}})")
                await page.wait_for_timeout(int(pause * 1000))

        # ---- BEATS (local seconds, aligned to narration) ----
        await hold(14.45)                                  # entry screen idle
        await page.click("text=Peek today's board")        # -> board
        await hold(2.0)                                    # board top hold
        await smooth_scroll_to(204, steps=3, pause=0.62)   # scroll to unavailable
        await hold(2.6)                                    # hold unavailable group
        await page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
        await hold(1.6)                                    # back at top
        await page.click("button:has-text('Cafe Blue')")   # blue board
        await hold(2.0)
        await page.click("button:has-text('Cafe Red')")    # back to red
        await hold(2.69)

        await page.click("button:has-text('Add') >> nth=0")  # first add (bar entrance)
        await hold(4.0)
        await page.click("button:has-text('Add') >> nth=1")  # biryani
        await hold(2.0)
        await page.click("button:has-text('Add') >> nth=2")  # samosa
        await hold(5.0)

        await page.click("button:has-text('My card')")       # my card
        await hold(2.5)
        await page.click("button:has-text('✕') >> nth=2")    # remove samosa
        await hold(4.5)

        await page.click("button:has-text('Done')")          # final screen
        await hold(14.0)                                     # hold to L60
        await ctx.close()                                    # flush video
        await browser.close()
        print(f"DONE total {time.time()-t0:.2f}s", flush=True)

asyncio.run(main())
