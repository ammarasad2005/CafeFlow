#!/usr/bin/env python3
"""Explore the CafeFlow device simulator at presentation-grade settings and
verify the app is fully drivable inside the iframe (for the walkthrough recording).

Checks:
 1. /simulator with URL overrides (iphone-16-pro, light, standalone, navy backdrop)
 2. Present mode (P) — sidebar/toolbar hidden, device centered
 3. Bridge connected (full-featured same-origin proxy)
 4. App drivable via frameLocator: entry -> board -> add item -> order bar
 5. localStorage seeding of order history works (insights demo data)
 6. Measure #dScreen geometry + record screenshots
"""
import asyncio, json, os
from playwright.async_api import async_playwright

BASE = "https://cafe-flow-fast.vercel.app"
SIM_URL = f"{BASE}/simulator?device=iphone-16-pro&appearance=light&mode=standalone&backdrop=navy&url=%2F"
OUT = "/tmp/sim_explore"
os.makedirs(OUT, exist_ok=True)

SETTINGS = {
    "deviceId": "iphone-16-pro",
    "custom": {"w": 390, "h": 844},
    "finish": {"iphone-16-pro": 1},          # Natural Titanium
    "orientation": "portrait",
    "zoom": "fit",
    "displayMode": "standalone",
    "appearance": "light",
    "frame": True,
    "shell": True,
    "statusBar": True,
    "battery": 82, "charging": False, "lowPower": False, "showPct": True,
    "wifi": True, "cellular": 4, "netType": "5G", "airplane": False,
    "time24": False, "freezeTime": True,
    "notifIcons": False, "notifText": "Your order card is ready. Show it at the counter.",
    "keyboard": False, "autoKeyboard": True,
    "showTouches": True, "dragScroll": True,
    "hideDevIndicator": True,
    "shotMode": "device", "shotScale": "device",
    "backdrop": "navy", "caption": False, "sidebar": True,
    "appUrl": "/", "groups": {"application": False},
}

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--force-color-profile=srgb"])
        ctx = await browser.new_context(viewport={"width": 1920, "height": 1080})
        await ctx.add_init_script(
            f"try{{localStorage.setItem('sim:settings:v1', JSON.stringify({json.dumps(SETTINGS)}))}}catch(e){{}}"
        )
        page = await ctx.new_page()
        await page.goto(SIM_URL, wait_until="networkidle", timeout=60000)
        await page.wait_for_timeout(2500)

        # present mode on
        st = await page.get_attribute("#sim", "class")
        if "presenting" not in (st or ""):
            await page.keyboard.press("p")
            await page.wait_for_timeout(800)
        print("sim class:", await page.get_attribute("#sim", "class"))
        print("bridge pill:", await page.get_attribute("#bridgePill", "data-state"),
              "|", await page.inner_text("#bridgePill"))

        # device screen geometry
        box = await page.evaluate("""() => {
            const r = document.getElementById('dScreen').getBoundingClientRect();
            const f = document.getElementById('appFrame').getBoundingClientRect();
            const b = document.getElementById('device').getBoundingClientRect();
            return {screen: {x:r.x,y:r.y,w:r.width,h:r.height},
                    frame: {x:f.x,y:f.y,w:f.width,h:f.height},
                    device: {x:b.x,y:b.y,w:b.width,h:b.height}}; }""")
        print("geometry:", json.dumps(box))
        print("stage backdrop:", await page.get_attribute("#stage", "data-backdrop"))

        await page.screenshot(path=f"{OUT}/01_present_navy.png", type="jpeg", quality=80)

        # drive the app inside the iframe
        app = page.frame_locator("#appFrame")
        await app.locator(".cf-btn.cf-primary").wait_for(timeout=30000)
        await page.wait_for_timeout(1200)
        await page.screenshot(path=f"{OUT}/02_entry.png", type="jpeg", quality=80)

        await app.locator(".cf-btn.cf-primary").click()   # See today's board
        await app.locator("h1", has_text="Today's board").wait_for(timeout=20000)
        await page.wait_for_timeout(1500)
        await page.screenshot(path=f"{OUT}/03_board.png", type="jpeg", quality=80)

        # add first item -> order card bar
        await app.locator(".cf-item:not(.off) .cf-btn.cf-add").first.click()
        await page.wait_for_timeout(900)
        bar = await app.locator(".cf-bar, [class*=bar]").count()
        print("order bar nodes:", bar)
        await page.screenshot(path=f"{OUT}/04_item_added.png", type="jpeg", quality=80)

        # seed demo order history into the app origin (same-origin proxy => same localStorage)
        seed = await page.evaluate("""async () => {
            const f = document.getElementById('appFrame');
            const doc = f.contentDocument, win = f.contentWindow;
            if (!doc || !win) return 'no-frame-doc';
            const now = Date.now();
            const mk = (day, hh, mm, stallId, stallName, items) => {
                const total = items.reduce((s,i)=>s+i.price*i.qty,0);
                return {id:'o_seed_'+day+'_'+hh+mm, placedAt: new Date(new Date().getFullYear(), new Date().getMonth(), day, hh, mm).toISOString(),
                        stallId, stallName, items, total};
            };
            const orders = [
                mk(3,9,15,'red','Cafe Red',[{id:'R4',name:'Chai',price:70,qty:2},{id:'R3',name:'Samosa',price:80,qty:1}]),
                mk(4,13,5,'blue','Cafe Blue',[{id:'B1',name:'Kung Pao Chicken Wrap',price:400,qty:1}]),
                mk(5,12,40,'red','Cafe Red',[{id:'R2',name:'Chicken Biryani',price:320,qty:1},{id:'R4',name:'Chai',price:70,qty:1}]),
                mk(7,9,20,'red','Cafe Red',[{id:'R4',name:'Chai',price:70,qty:1}]),
                mk(8,13,10,'blue','Cafe Blue',[{id:'B2',name:'Peanut Noodle Bowl',price:380,qty:1},{id:'B5',name:'Mango Lassi',price:150,qty:1}]),
                mk(10,12,30,'red','Cafe Red',[{id:'R1',name:'Seekh Kebab Roll',price:250,qty:2}]),
                mk(11,9,10,'red','Cafe Red',[{id:'R4',name:'Chai',price:70,qty:2},{id:'R3',name:'Samosa',price:80,qty:2}]),
                mk(13,13,0,'blue','Cafe Blue',[{id:'B3',name:'Sesame Chicken Rice',price:350,qty:1}]),
                mk(14,12,50,'red','Cafe Red',[{id:'R2',name:'Chicken Biryani',price:320,qty:1}]),
                mk(17,9,25,'red','Cafe Red',[{id:'R4',name:'Chai',price:70,qty:1},{id:'R3',name:'Samosa',price:80,qty:1}]),
                mk(18,13,15,'blue','Cafe Blue',[{id:'B1',name:'Kung Pao Chicken Wrap',price:400,qty:1},{id:'B5',name:'Mango Lassi',price:150,qty:1}]),
                mk(19,12,35,'red','Cafe Red',[{id:'R1',name:'Seekh Kebab Roll',price:250,qty:1},{id:'R4',name:'Chai',price:70,qty:1}]),
                mk(21,9,5,'red','Cafe Red',[{id:'R4',name:'Chai',price:70,qty:2}]),
                mk(24,12,45,'blue','Cafe Blue',[{id:'B2',name:'Peanut Noodle Bowl',price:380,qty:1}]),
                mk(26,13,20,'red','Cafe Red',[{id:'R2',name:'Chicken Biryani',price:320,qty:1},{id:'R3',name:'Samosa',price:80,qty:1}]),
                mk(27,9,30,'red','Cafe Red',[{id:'R4',name:'Chai',price:70,qty:1}]),
            ];
            doc.defaultView.localStorage.setItem('cafeflow.orders.v1', JSON.stringify(orders));
            doc.defaultView.document.cookie = 'cafeflow.device=1; max-age=31536000; path=/; SameSite=Lax';
            return 'seeded ' + orders.length;
        }""")
        print("seed:", seed)

        # open insights via header button
        await app.locator(".cf-navbtn").click()
        await app.locator("h1", has_text="Your insights").wait_for(timeout=15000)
        await page.wait_for_timeout(1200)
        await page.screenshot(path=f"{OUT}/05_insights_top.png", type="jpeg", quality=80)

        # scroll insights to bottom (daily chart, items, privacy card)
        await page.evaluate("""() => {
            const f = document.getElementById('appFrame');
            const d = f.contentDocument.querySelector('.cf-main') || f.contentDocument.scrollingElement;
            if (d) d.scrollTop = d.scrollHeight; }""")
        await page.wait_for_timeout(700)
        await page.screenshot(path=f"{OUT}/06_insights_bottom.png", type="jpeg", quality=80)

        # check whether daily chart is visible without scrolling issues
        info = await page.evaluate("""() => {
            const d = document.getElementById('appFrame').contentDocument;
            const cols = d.querySelectorAll('.cf-ins-cols .cf-ins-col');
            const cards = [...d.querySelectorAll('.cf-ins-card h2')].map(h=>h.textContent);
            return {cols: cols.length, cards}; }""")
        print("insights:", json.dumps(info))
        await browser.close()

asyncio.run(main())
