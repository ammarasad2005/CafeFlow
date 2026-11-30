#!/usr/bin/env python3
"""Take 2 v2 — features segment with honest live order logging.

Setup (trimmed out of the final cut): entry -> board -> Add Seekh Kebab Roll
(Rs 250, matching take 1's ending card) -> My card -> Done screen.
Narration beats: Done -> tap Insights (order logged live, toast) -> stats ->
set budget 6000 -> pacing bar -> daily chart / most ordered -> recent orders /
privacy -> reload (persistence + PWA note) -> insights from entry.
"""
import asyncio, json, os, sys, time
sys.path.insert(0, "/home/z/my-project/scripts")
from playwright.async_api import async_playwright
import record_sim as R

OUT = "/tmp/walk/sim"


async def setup_to_done(app, log):
    await app.locator(".cf-btn.cf-primary.cf-block").click()          # Peek board
    await R.wait_h1(app, "Today's board", 14)
    await app.locator(".cf-item:not(.off) .cf-btn.cf-add").first.click()  # Roll 250
    await asyncio.sleep(0.6)
    await app.locator(".cf-cardbar .cf-btn.cf-primary").click()       # My card
    await R.wait_h1(app, "My card", 14)
    await app.locator(".cf-btn.cf-primary.cf-block").click()          # Done
    await R.wait_h1(app, "Show this list", 14)
    log("setup: on Done screen with Rs 250 card")


async def main():
    os.makedirs(OUT, exist_ok=True)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=["--force-color-profile=srgb"])
        log = lambda m: print(f"[take2v2] {m}", flush=True)
        for i in range(1, 4):
            ctx = None
            try:
                d = os.path.join(OUT, "take2")
                os.makedirs(d, exist_ok=True)
                ctx = await browser.new_context(
                    viewport={"width": 1920, "height": 1080},
                    record_video_dir=d,
                    record_video_size={"width": 1280, "height": 720},
                )
                await ctx.add_init_script(
                    f"try{{localStorage.setItem('sim:settings:v1', JSON.stringify({json.dumps(R.SETTINGS)}))}}catch(e){{}}"
                )
                t_ctx = time.monotonic()
                page = await ctx.new_page()
                await page.goto(R.SIM_URL, wait_until="networkidle", timeout=60000)
                await page.wait_for_timeout(2000)
                app = page.frame_locator("#appFrame")
                await R.wait_app_ready(app, log)
                await page.keyboard.press("p")
                await page.mouse.move(8, 8)
                await page.wait_for_timeout(7000)
                log(f"seed: {await page.evaluate(R.SEED_JS)}")
                await page.wait_for_timeout(400)
                await setup_to_done(app, log)
                await page.wait_for_timeout(600)

                narration_zero = time.monotonic() + 0.8
                t0 = narration_zero - t_ctx
                log(f"narration t0={t0:.2f}")

                for t, action in await R.beats_take2_v2(page, app, log):
                    delay = (narration_zero + t) - time.monotonic()
                    if delay > 0:
                        await asyncio.sleep(delay)
                    try:
                        await action()
                    except Exception as e:
                        log(f"beat t={t}: {type(e).__name__}: {e}")
                    await asyncio.sleep(0.15)
                remain = (narration_zero + 53.5) - time.monotonic()
                if remain > 0:
                    await asyncio.sleep(remain)
                video = await page.video.path()
                await ctx.close()
                R.verify(video, t0, [1.0, 5.5, 18.0, 33.0, 48.0],
                         f"{OUT}/verify_take2.jpg")
                json.dump({"take2": {"video": video, "t0": t0}},
                          open(f"{OUT}/plan2.json", "w"), indent=2)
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
