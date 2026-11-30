#!/usr/bin/env python3
"""Probe: (1) does the Peek click navigate? (2) which element scrolls on board?"""
import asyncio, json
from playwright.async_api import async_playwright

SIM_URL = "https://cafe-flow-fast.vercel.app/simulator?device=iphone-16-pro&appearance=light&mode=standalone&backdrop=navy&url=%2F"

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={"width": 1920, "height": 1080})
        await ctx.add_init_script(
            "try{const s={deviceId:'iphone-16-pro',displayMode:'standalone',appearance:'light',backdrop:'navy',frame:true,shell:true,statusBar:true,freezeTime:true,showTouches:true,hideDevIndicator:true,appUrl:'/'};"
            "localStorage.setItem('sim:settings:v1', JSON.stringify(s))}catch(e){}")
        page = await ctx.new_page()
        await page.goto(SIM_URL, wait_until="networkidle", timeout=60000)
        await page.wait_for_timeout(2500)
        app = page.frame_locator("#appFrame")
        await app.locator(".cf-btn.cf-primary").first.wait_for(timeout=30000)
        await page.keyboard.press("p")
        await page.wait_for_timeout(4000)

        # 1) click Peek and observe
        await app.locator(".cf-btn.cf-primary.cf-block").click()
        for i in range(8):
            await page.wait_for_timeout(500)
            h1 = await app.locator("h1").first.inner_text()
            print(f"after Peek +{0.5*(i+1)}s: h1 = {h1!r}")
            if "board" in h1.lower():
                break

        # 2) scroll candidates on board
        info = await page.evaluate("""() => {
            const d = document.getElementById('appFrame').contentDocument;
            const cands = ['.cf-main', '.cf-view', '.cf-app', '.cf-root', 'body',
                           'html', 'document.scrollingElement'];
            const out = {};
            for (const c of cands) {
                const el = c.includes('document') ? d.scrollingElement : d.querySelector(c);
                if (!el) { out[c] = 'missing'; continue; }
                out[c] = {sh: el.scrollHeight, ch: el.clientHeight, st: el.scrollTop,
                          canSet: undefined};
            }
            const m = d.querySelector('.cf-main');
            if (m) { m.scrollTop = 300; out['.cf-main'].canSet = m.scrollTop; }
            const se = d.scrollingElement;
            if (se) { se.scrollTop = 300; out['document.scrollingElement'].canSet = se.scrollTop; }
            return out; }""")
        print(json.dumps(info, indent=1))

        # 3) wheel at center — where does it scroll?
        before = await page.evaluate(
            "document.getElementById('appFrame').contentDocument.scrollingElement.scrollTop")
        await page.mouse.move(960, 530)
        await page.mouse.wheel(0, 500)
        await page.wait_for_timeout(800)
        after = await page.evaluate(
            "document.getElementById('appFrame').contentDocument.scrollingElement.scrollTop")
        print(f"wheel: scrollingElement {before} -> {after}")
        m2 = await page.evaluate(
            "document.getElementById('appFrame').contentDocument.querySelector('.cf-main').scrollTop")
        print(f"after wheel .cf-main scrollTop = {m2}")
        await b.close()

asyncio.run(main())
