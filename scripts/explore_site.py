#!/usr/bin/env python3
"""Explore CafeFlow live product: map routes, screens, controls."""
import asyncio, json, os
from playwright.async_api import async_playwright

URL = "https://cafe-flow-fast.vercel.app"
OUT = "/tmp/explore"
os.makedirs(OUT, exist_ok=True)

async def dump(page, name):
    await page.screenshot(path=f"{OUT}/{name}.png", full_page=True)
    info = await page.evaluate("""() => {
        const txt = e => (e.innerText||'').trim().slice(0,120);
        const btns = [...document.querySelectorAll('button,a[role=button],a')].map(b => ({tag:b.tagName, text:txt(b), href:b.getAttribute('href')||''}));
        const heads = [...document.querySelectorAll('h1,h2,h3')].map(h => ({tag:h.tagName, text:txt(h)}));
        return {url:location.href, title:document.title, heads, btns:btns.slice(0,60), bodyLen:document.body.innerText.length};
    }""")
    print(json.dumps(info, indent=1, ensure_ascii=False)[:3000])
    print("="*60)

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        ctx = await browser.new_context(
            viewport={"width": 375, "height": 758},
            device_scale_factor=2, is_mobile=True, has_touch=True,
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
        )
        page = await ctx.new_page()
        await page.goto(URL, wait_until="networkidle", timeout=60000)
        await page.wait_for_timeout(2500)
        await dump(page, "01-entry")

        # find primary CTA
        cta = await page.query_selector("text=Peek today")
        if not cta:
            cta = await page.query_selector("a[href*='board']")
        print("CTA found:", bool(cta))
        if cta:
            await cta.click()
            await page.wait_for_timeout(3000)
            await dump(page, "02-board-top")

        # scroll through the board
        h = await page.evaluate("document.body.scrollHeight")
        print("board scrollHeight:", h)
        step = 0
        for y in range(0, h, 600):
            await page.evaluate(f"window.scrollTo(0,{y})")
            await page.wait_for_timeout(700)
            await page.screenshot(path=f"{OUT}/03-board-scroll-{step:02d}.png")
            step += 1
        await dump(page, "04-board-bottom")

        # list all links on board
        links = await page.evaluate("[...document.querySelectorAll('a')].map(a=>({t:(a.innerText||'').trim().slice(0,60), h:a.getAttribute('href')}))")
        print("LINKS:", json.dumps(links, ensure_ascii=False))

        await browser.close()

asyncio.run(main())
