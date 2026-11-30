#!/usr/bin/env python3
"""Capture final screen after Done, and remove-item interaction."""
import asyncio, json, os
from playwright.async_api import async_playwright

URL = "https://cafe-flow-fast.vercel.app"
OUT = "/tmp/explore"

async def shot(page, name):
    await page.screenshot(path=f"{OUT}/{name}.png", full_page=True)
    info = await page.evaluate("""() => ({
        heads: [...document.querySelectorAll('h1,h2,h3')].map(h=>(h.innerText||'').trim().slice(0,80)),
        body: document.body.innerText.slice(0, 600)
    })""")
    print(f"--- {name} ---")
    print(json.dumps(info, indent=1, ensure_ascii=False)[:1200])

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        ctx = await browser.new_context(viewport={"width": 375, "height": 758},
            device_scale_factor=2, is_mobile=True, has_touch=True,
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
        page = await ctx.new_page()
        await page.goto(URL, wait_until="networkidle", timeout=60000)
        await page.wait_for_timeout(2000)
        await page.click("text=Peek today's board")
        await page.wait_for_timeout(1500)
        for i in range(3):
            await page.click(f"button:has-text('Add') >> nth={i}")
            await page.wait_for_timeout(700)
        await page.click("button:has-text('My card')")
        await page.wait_for_timeout(1500)
        # remove one item
        await page.click("button:has-text('✕') >> nth=2")
        await page.wait_for_timeout(1200)
        await shot(page, "15-my-card-removed")
        # done
        await page.click("button:has-text('Done')")
        await page.wait_for_timeout(1800)
        await shot(page, "16-final-screen")
        # what's on final screen - full body text
        txt = await page.evaluate("() => document.body.innerText")
        print("FINAL BODY:", txt)
        await browser.close()

asyncio.run(main())
