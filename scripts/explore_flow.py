#!/usr/bin/env python3
"""Explore CafeFlow interactions: add, bar, my card, confirm, final, stall tabs."""
import asyncio, json, os
from playwright.async_api import async_playwright

URL = "https://cafe-flow-fast.vercel.app"
OUT = "/tmp/explore"

async def shot(page, name):
    await page.screenshot(path=f"{OUT}/{name}.png", full_page=True)
    info = await page.evaluate("""() => ({
        url: location.href,
        heads: [...document.querySelectorAll('h1,h2,h3')].map(h=>(h.innerText||'').trim().slice(0,80)),
        btns: [...document.querySelectorAll('button')].map(b=>(b.innerText||'').trim().slice(0,40)).slice(0,30),
        body: document.body.innerText.slice(0, 700)
    })""")
    print(f"--- {name} ---")
    print(json.dumps(info, indent=1, ensure_ascii=False)[:1600])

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
        await page.wait_for_timeout(1800)

        # Cafe Blue tab
        await page.click("button:has-text('Cafe Blue')")
        await page.wait_for_timeout(1500)
        await shot(page, "10-board-blue")

        # back to red, add items
        await page.click("button:has-text('Cafe Red')")
        await page.wait_for_timeout(1200)
        add_btns = await page.query_selector_all("button:has-text('Add')")
        print("add buttons:", len(add_btns))
        await add_btns[0].click()  # Seekh Kebab Roll
        await page.wait_for_timeout(1500)
        await shot(page, "11-after-add-1")

        # check bar & add more
        info = await page.evaluate("() => document.body.innerText.slice(0,500)")
        print("BODY after add:", info)
        add_btns = await page.query_selector_all("button:has-text('Add')")
        if len(add_btns) > 1:
            await add_btns[1].click()  # Biryani
            await page.wait_for_timeout(900)
        add_btns = await page.query_selector_all("button:has-text('Add')")
        if len(add_btns) > 2:
            await add_btns[2].click()
            await page.wait_for_timeout(900)
        await shot(page, "12-after-add-3")

        # quantity stepper? find all buttons now
        btns = await page.evaluate("[...document.querySelectorAll('button')].map(b=>(b.innerText||'').trim())")
        print("BUTTONS:", btns)

        # open My Card
        card_btn = await page.query_selector("button:has-text('My card'), a:has-text('My card'), button:has-text('order card')")
        print("card btn:", bool(card_btn))
        if card_btn:
            await card_btn.click()
            await page.wait_for_timeout(1800)
            await shot(page, "13-my-card")

        # confirm
        conf = await page.query_selector("button:has-text('Confirm')")
        print("confirm:", bool(conf))
        if conf:
            await conf.click()
            await page.wait_for_timeout(1800)
            await shot(page, "14-final")

        await browser.close()

asyncio.run(main())
