#!/usr/bin/env python3
"""Record ONLY take1 (core flow, syncs to enhanced 04 narration) via record_sim."""
import asyncio, json, os, sys
sys.path.insert(0, "/home/z/my-project/scripts")
from playwright.async_api import async_playwright
import record_sim as R

OUT = "/tmp/walk/sim"


async def main():
    os.makedirs(OUT, exist_ok=True)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=["--force-color-profile=srgb"])
        log = lambda m: print(f"[take1] {m}", flush=True)
        for i in range(1, 4):
            ctx = None
            try:
                d = os.path.join(OUT, "take1")
                os.makedirs(d, exist_ok=True)
                ctx = await browser.new_context(
                    viewport={"width": 1920, "height": 1080},
                    record_video_dir=d,
                    record_video_size={"width": 1280, "height": 720},
                )
                await ctx.add_init_script(
                    f"try{{localStorage.setItem('sim:settings:v1', JSON.stringify({json.dumps(R.SETTINGS)}))}}catch(e){{}}"
                )
                t_ctx = __import__("time").monotonic()
                page = await ctx.new_page()
                await page.goto(R.SIM_URL, wait_until="networkidle", timeout=60000)
                await page.wait_for_timeout(2000)
                app = page.frame_locator("#appFrame")
                await R.wait_app_ready(app, log)
                await page.keyboard.press("p")
                await page.mouse.move(8, 8)
                await page.wait_for_timeout(7000)
                geo = await page.evaluate("""() => {
                    const r = document.getElementById('dScreen').getBoundingClientRect();
                    return {x:r.x, y:r.y, w:r.width, h:r.height}; }""")
                log(f"geometry: {geo}")
                t_setup = __import__("time").monotonic()
                narration_zero = t_setup + 0.8
                t0 = narration_zero - t_ctx
                log(f"narration t0={t0:.2f}")
                for t, action in await R.beats_take1(page, app, log):
                    delay = (narration_zero + t) - __import__("time").monotonic()
                    if delay > 0:
                        await asyncio.sleep(delay)
                    try:
                        await action()
                    except Exception as e:
                        log(f"beat t={t}: {type(e).__name__}: {e}")
                    await asyncio.sleep(0.15)
                remain = (narration_zero + 56.0) - __import__("time").monotonic()
                if remain > 0:
                    await asyncio.sleep(remain)
                video = await page.video.path()
                await ctx.close()
                R.verify(video, t0, [2.0, 9.5, 25.0, 38.5, 50.0],
                         f"{OUT}/verify_take1.jpg")
                json.dump({"take1": {"video": video, "t0": t0}},
                          open(f"{OUT}/plan1.json", "w"), indent=2)
                log(f"DONE {video}")
                await browser.close()
                return
            except Exception as e:
                log(f"attempt {i} FAILED: {type(e).__name__}: {e}")
                if ctx:
                    try:
                        await ctx.close()
                    except Exception:
                        pass
        await browser.close()
        raise SystemExit("all attempts failed")

asyncio.run(main())
