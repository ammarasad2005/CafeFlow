#!/usr/bin/env python3
"""Record the CafeFlow D6 walkthrough through the live device simulator
(https://cafe-flow-fast.vercel.app/simulator) at presentation-grade settings.

Take 1 — core flow (syncs to enhanced narration 04, 54.35s)
Take 2 — after-counter features (placeholder for user-recorded VO, ~53s)

Output: /tmp/walk/sim/{take1,take2}/attemptN/*.webm + plan.json + verify strips
"""
import asyncio, io, json, os, subprocess, time
import numpy as np
from PIL import Image
from playwright.async_api import async_playwright

BASE = "https://cafe-flow-fast.vercel.app"
SIM_URL = f"{BASE}/simulator?device=iphone-16-pro&appearance=light&mode=standalone&backdrop=navy&url=%2F"
ROOT = "/tmp/walk/sim"

SETTINGS = {
    "deviceId": "iphone-16-pro", "custom": {"w": 390, "h": 844},
    "finish": {"iphone-16-pro": 1}, "orientation": "portrait", "zoom": "fit",
    "displayMode": "standalone", "appearance": "light",
    "frame": True, "shell": True, "statusBar": True,
    "battery": 82, "charging": False, "lowPower": False, "showPct": True,
    "wifi": True, "cellular": 4, "netType": "5G", "airplane": False,
    "time24": False, "freezeTime": True,
    "notifIcons": False, "notifText": "Your order card is ready. Show it at the counter.",
    "keyboard": False, "autoKeyboard": True, "showTouches": True, "dragScroll": True,
    "hideDevIndicator": True, "shotMode": "device", "shotScale": "device",
    "backdrop": "navy", "caption": False, "sidebar": True,
    "appUrl": "/", "groups": {"application": False},
}

SEED_JS = """() => {
  const f = document.getElementById('appFrame');
  const doc = f.contentDocument; if (!doc) return 'no-doc';
  const now = new Date();
  const mk = (day, hh, mm, stallId, stallName, items) => ({
    id: 'o_seed_' + day + '_' + hh + ('' + mm).padStart(2, '0'),
    placedAt: new Date(now.getFullYear(), now.getMonth(), day, hh, mm).toISOString(),
    stallId, stallName, items,
    total: items.reduce((s, i) => s + i.price * i.qty, 0)
  });
  const I = (id, name, price, qty = 1) => ({ id, name, price, qty });
  const orders = [
    mk(3,  9, 15, 'red', 'Cafe Red',  [I('R4','Chai',70,2), I('R3','Samosa',80)]),
    mk(4, 13,  5, 'blue','Cafe Blue', [I('B1','Kung Pao Chicken Wrap',400)]),
    mk(5, 12, 40, 'red', 'Cafe Red',  [I('R2','Chicken Biryani',320), I('R4','Chai',70)]),
    mk(7,  9, 20, 'red', 'Cafe Red',  [I('R4','Chai',70)]),
    mk(8, 13, 10, 'blue','Cafe Blue', [I('B2','Peanut Noodle Bowl',380), I('B5','Mango Lassi',150)]),
    mk(10,12, 30, 'red', 'Cafe Red',  [I('R1','Seekh Kebab Roll',250,2)]),
    mk(11, 9, 10, 'red', 'Cafe Red',  [I('R4','Chai',70,2), I('R3','Samosa',80,2)]),
    mk(13,13,  0, 'blue','Cafe Blue', [I('B3','Sesame Chicken Rice',350)]),
    mk(14,12, 50, 'red', 'Cafe Red',  [I('R2','Chicken Biryani',320)]),
    mk(17, 9, 25, 'red', 'Cafe Red',  [I('R4','Chai',70), I('R3','Samosa',80)]),
    mk(18,13, 15, 'blue','Cafe Blue', [I('B1','Kung Pao Chicken Wrap',400), I('B5','Mango Lassi',150)]),
    mk(19,12, 35, 'red', 'Cafe Red',  [I('R1','Seekh Kebab Roll',250), I('R4','Chai',70)]),
    mk(21, 9,  5, 'red', 'Cafe Red',  [I('R4','Chai',70,2)]),
    mk(24,12, 45, 'blue','Cafe Blue', [I('B2','Peanut Noodle Bowl',380)]),
    mk(26,13, 20, 'red', 'Cafe Red',  [I('R2','Chicken Biryani',320), I('R3','Samosa',80)]),
    mk(27, 9, 30, 'red', 'Cafe Red',  [I('R4','Chai',70)])
  ];
  doc.defaultView.localStorage.setItem('cafeflow.orders.v1', JSON.stringify(orders));
  doc.defaultView.document.cookie = 'cafeflow.device=1; max-age=31536000; path=/; SameSite=Lax';
  return 'seeded ' + orders.length;
}"""


def frame_png(video, t):
    r = subprocess.run(["ffmpeg", "-ss", str(t), "-i", video, "-frames:v", "1",
                        "-f", "image2", "-c:v", "png", "-"], capture_output=True)
    return r.stdout


def verify(video, t0, marks, out):
    tiles = []
    for m in marks:
        png = frame_png(video, max(0.0, t0 + m))
        im = Image.open(io.BytesIO(png)).convert("RGB")
        app = np.array(im)[40:680, 495:785]
        print(f"verify t0+{m:>4}s: mean={app.mean():5.0f} std={app.std():5.0f}", flush=True)
        im.thumbnail((320, 180))
        tiles.append(im)
    W, H = 320, 180
    strip = Image.new("RGB", (W * len(tiles), H))
    for i, im in enumerate(tiles):
        strip.paste(im, (i * W, 0))
    strip.save(out, quality=82)
    print(f"strip -> {out}", flush=True)


async def wait_app_ready(app, log):
    await app.locator(".cf-btn.cf-primary").first.wait_for(timeout=45000)
    for _ in range(40):
        if await app.locator(".cf-skel").count() == 0:
            break
        await asyncio.sleep(0.25)


async def scroll_app(page, px, log):
    r = await page.evaluate(f"""() => {{
        const d = document.getElementById('appFrame').contentDocument;
        const se = d.scrollingElement;
        const before = se.scrollTop;
        se.scrollTo({{top: before + {px}, behavior: 'smooth'}});
        return before; }}""")
    await asyncio.sleep(0.55)
    after = await page.evaluate(
        "document.getElementById('appFrame').contentDocument.scrollingElement.scrollTop")
    log(f"scroll {px:+d}: {r} -> {after}")


async def wait_h1(app, text, tries=10):
    for _ in range(tries):
        try:
            h1 = await app.locator("h1").first.inner_text(timeout=800)
            if text.lower() in h1.lower():
                return True
        except Exception:
            pass
        await asyncio.sleep(0.4)
    return False


async def beats_take1(page, app, log):
    async def s(px):
        await scroll_app(page, px, log)

    async def go_board():
        await app.locator(".cf-btn.cf-primary.cf-block").click()
        if not await wait_h1(app, "Today's board"):
            log("retry: go_board")
            await app.locator(".cf-btn.cf-primary.cf-block").click()
            await wait_h1(app, "Today's board", 14)

    async def go_card():
        await app.locator(".cf-cardbar .cf-btn.cf-primary").click()
        if not await wait_h1(app, "My card"):
            log("retry: go_card")
            await app.locator(".cf-cardbar .cf-btn.cf-primary").click()
            await wait_h1(app, "My card", 14)

    async def go_done():
        await app.locator(".cf-btn.cf-primary.cf-block").click()
        if not await wait_h1(app, "Show this list"):
            log("retry: go_done")
            await app.locator(".cf-btn.cf-primary.cf-block").click()
            await wait_h1(app, "Show this list", 14)

    return [
        (8.0,  go_board),
        (11.8, lambda: s(300)),
        (20.2, lambda: s(-300)),
        (22.6, lambda: app.locator(".cf-item:not(.off) .cf-btn.cf-add").first.click()),
        (30.5, lambda: app.locator(".cf-item:not(.off) .cf-btn.cf-add").nth(1).click()),
        (36.0, go_card),
        (40.0, lambda: app.locator(".cf-btn.cf-remove").nth(1).click()),
        (43.8, go_done),
    ]


async def beats_take2(page, app, log):
    async def s(px):
        await scroll_app(page, px, log)

    async def open_insights_done():
        await app.locator(".cf-ghost.cf-block").first.click()   # Insights (logs order)
        await wait_h1(app, "Your insights")

    async def type_budget():
        inp = app.locator(".cf-input")
        await inp.click()
        await inp.press_sequentially("6000", delay=65)

    async def reload_app():
        await page.evaluate(
            "document.getElementById('appFrame').contentWindow.location.reload()")
        await app.locator(".cf-btn.cf-primary").first.wait_for(timeout=30000)
        await asyncio.sleep(0.8)

    async def insights_from_entry():
        await app.locator(".cf-btn.cf-ghost.cf-block").first.click()
        await wait_h1(app, "Your insights")

    return [
        (2.5,  open_insights_done),
        (10.0, lambda: s(420)),
        (12.0, type_budget),
        (14.5, lambda: app.locator(".cf-btn.cf-primary", has_text="Set budget").click()),
        (22.0, lambda: s(430)),
        (30.0, lambda: s(520)),
        (37.0, lambda: s(-1600)),
        (39.0, reload_app),
        (44.0, insights_from_entry),
    ]


async def beats_take2_v2(page, app, log):
    """Starts on the DONE screen (Rs 250 card). Logs the order live."""
    async def s(px):
        await scroll_app(page, px, log)

    async def open_insights_done():
        await app.locator(".cf-ghost.cf-block").first.click()   # Insights (logs order)
        await R_wait_insights(app)

    async def type_budget():
        inp = app.locator(".cf-input")
        await inp.click()
        await inp.press_sequentially("6000", delay=65)

    async def reload_app():
        await page.evaluate(
            "document.getElementById('appFrame').contentWindow.location.reload()")
        await app.locator(".cf-btn.cf-primary").first.wait_for(timeout=30000)
        await asyncio.sleep(0.8)

    async def insights_from_entry():
        await app.locator(".cf-btn.cf-ghost.cf-block").first.click()
        await R_wait_insights(app)

    return [
        (2.5,  open_insights_done),
        (10.0, lambda: s(420)),
        (12.0, type_budget),
        (14.5, lambda: app.locator(".cf-btn.cf-primary", has_text="Set budget").click()),
        (22.0, lambda: s(430)),
        (30.0, lambda: s(520)),
        (37.0, lambda: s(-1600)),
        (39.0, reload_app),
        (44.0, insights_from_entry),
    ]


async def R_wait_insights(app):
    for _ in range(14):
        try:
            h1 = await app.locator("h1").first.inner_text(timeout=800)
            if "insights" in h1.lower():
                return True
        except Exception:
            pass
        await asyncio.sleep(0.4)
    return False


async def attempt(browser, tag, take, beats_fn, total, log):
    for i in range(1, 4):
        ctx = None
        try:
            d = os.path.join(ROOT, tag)
            os.makedirs(d, exist_ok=True)
            ctx = await browser.new_context(
                viewport={"width": 1920, "height": 1080},
                record_video_dir=d, record_video_size={"width": 1280, "height": 720},
            )
            await ctx.add_init_script(
                f"try{{localStorage.setItem('sim:settings:v1', JSON.stringify({json.dumps(SETTINGS)}))}}catch(e){{}}"
            )
            t_ctx = time.monotonic()
            page = await ctx.new_page()
            await page.goto(SIM_URL, wait_until="networkidle", timeout=60000)
            await page.wait_for_timeout(2000)

            app = page.frame_locator("#appFrame")
            await wait_app_ready(app, log)

            # present mode + let the hint toast / control bar fade
            await page.keyboard.press("p")
            await page.mouse.move(8, 8)
            await page.wait_for_timeout(7000)

            geo = await page.evaluate("""() => {
                const r = document.getElementById('dScreen').getBoundingClientRect();
                return {x:r.x, y:r.y, w:r.width, h:r.height}; }""")
            log(f"geometry: {geo}")

            if take == 2:
                log(f"seed: {await page.evaluate(SEED_JS)}")
                await page.wait_for_timeout(400)

            t_setup_done = time.monotonic()
            narration_zero = t_setup_done + 0.8
            t0 = narration_zero - t_ctx
            log(f"narration starts at video t={t0:.2f}s; driving beats")

            for t, action in await beats_fn(page, app, log):
                delay = (narration_zero + t) - time.monotonic()
                if delay > 0:
                    await asyncio.sleep(delay)
                try:
                    await action()
                except Exception as e:
                    log(f"beat t={t}: {type(e).__name__}: {e}")
                await asyncio.sleep(0.15)
            remain = (narration_zero + total) - time.monotonic()
            if remain > 0:
                await asyncio.sleep(remain)
            log("take complete, closing context")

            video = await page.video.path()
            await ctx.close()
            log(f"video saved: {video} (t0={t0:.2f})")
            return video, t0
        except Exception as e:
            log(f"attempt {i} FAILED: {type(e).__name__}: {e}")
            if ctx:
                try:
                    await ctx.close()
                except Exception:
                    pass
    raise RuntimeError(f"{tag}: all attempts failed")


async def main():
    os.makedirs(ROOT, exist_ok=True)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=["--force-color-profile=srgb"])
        log = lambda m: print(f"[run] {m}", flush=True)

        v1, t01 = await attempt(browser, "take1", 1, beats_take1, 56.0, log)
        verify(v1, t01, [2.0, 9.5, 25.0, 38.5, 50.0], f"{ROOT}/verify_take1.jpg")

        v2, t02 = await attempt(browser, "take2", 2, beats_take2, 53.5, log)
        verify(v2, t02, [1.0, 7.0, 18.0, 33.0, 48.0], f"{ROOT}/verify_take2.jpg")

        json.dump({"take1": {"video": v1, "t0": t01},
                   "take2": {"video": v2, "t0": t02}},
                  open(f"{ROOT}/plan.json", "w"), indent=2)
        await browser.close()
        print("ALL DONE")


if __name__ == "__main__":
    asyncio.run(main())
