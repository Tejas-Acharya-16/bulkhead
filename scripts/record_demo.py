import asyncio, glob, os, shutil
from playwright.async_api import async_playwright

URL = "http://localhost:8000/"
W, H = 1280, 720
CAP_CSS = """
#demo-cap{position:fixed;left:0;right:0;bottom:0;z-index:99999;background:rgba(24,35,61,.94);color:#fbfcfa;
 font:600 26px/1.35 'Atkinson Hyperlegible',system-ui,sans-serif;padding:14px 40px 16px;text-align:center}
#demo-cap b{color:#f4d6df}
.demo-flash{outline:4px solid #c93a63 !important;outline-offset:3px !important}
"""

async def cap(pg, html):
    await pg.evaluate("""(h)=>{let c=document.getElementById('demo-cap');
      if(!c){c=document.createElement('div');c.id='demo-cap';document.body.appendChild(c);} c.innerHTML=h;}""", html)

async def click(pg, sel, hold=600):
    loc = pg.locator(sel).first
    await loc.scroll_into_view_if_needed()
    await loc.evaluate("e=>e.classList.add('demo-flash')")
    await pg.wait_for_timeout(hold)
    await loc.click()
    await loc.evaluate("e=>e.classList.remove('demo-flash')")

async def scroll_to(pg, sel, block="start"):
    await pg.evaluate("([s,b])=>document.querySelector(s).scrollIntoView({behavior:'smooth',block:b})", [sel, block])
    await pg.wait_for_timeout(900)

async def scene(p, name, body):
    ctx = await p.chromium.launch()
    c = await ctx.new_context(bypass_csp=True, viewport={"width": W, "height": H}, record_video_dir=f"raw_{name}", record_video_size={"width": W, "height": H})
    pg = await c.new_page()
    await pg.goto(URL, wait_until="networkidle")
    await pg.add_style_tag(content=CAP_CSS)
    await body(pg)
    await c.close(); await ctx.close()
    f = glob.glob(f"raw_{name}/*.webm")[0]
    shutil.move(f, f"{name}.webm"); shutil.rmtree(f"raw_{name}")

async def s1(pg):
    await cap(pg, "<b>Bulkhead.</b> Every insider holds a different slice of the exam's questions. A leak names who held it.")
    await pg.wait_for_timeout(3500)
    await cap(pg, "9 pm, three days before the exam. A seller shows <b>5 questions</b> to prove his leak is real.")
    await click(pg, "#samples-before button[data-kind=seller_sample]")
    await pg.wait_for_timeout(3000)
    await cap(pg, "One click.")
    await click(pg, "#decode")
    await pg.wait_for_timeout(1500)
    await scroll_to(pg, "#b-verdict-line")
    await cap(pg, "All 5 are in <b>one person's slice</b>: Chemistry back-translator 2. Nobody else holds more than 3.")
    await pg.wait_for_timeout(5000)
    await scroll_to(pg, "#people", "center")
    await pg.wait_for_timeout(2500)
    await scroll_to(pg, "#b-resp-h")
    await cap(pg, "Everything he saw is <b>struck from the draw</b>. The new paper holds none of it. The exam goes ahead.")
    await pg.wait_for_timeout(5500)
    await scroll_to(pg, "#b-ev-h")
    await cap(pg, "The evidence: each question in the text, and the three people who saw it.")
    await pg.wait_for_timeout(4000)
    await pg.evaluate("window.scrollTo({top:0,behavior:'smooth'})"); await pg.wait_for_timeout(900)
    await cap(pg, "The 2026 shape: real questions hidden among three times as many fake ones.")
    await click(pg, "#samples-before button[data-kind=guess_2026]")
    await pg.wait_for_timeout(1200)
    await click(pg, "#decode")
    await pg.wait_for_timeout(1500)
    await scroll_to(pg, "#b-verdict-line")
    await cap(pg, "Same answer: the fakes don't hide him.")
    await pg.wait_for_timeout(3500)
    await pg.evaluate("window.scrollTo({top:0,behavior:'smooth'})"); await pg.wait_for_timeout(900)
    await cap(pg, "And when there is no leak, it <b>names nobody</b>.")
    await click(pg, "#samples-before button[data-kind=no_leak]")
    await pg.wait_for_timeout(1000)
    await click(pg, "#decode")
    await pg.wait_for_timeout(1500)
    await scroll_to(pg, "#b-verdict-line")
    await pg.wait_for_timeout(3500)

async def s2(pg):
    await click(pg, "#tab-scan")
    await pg.wait_for_timeout(800)
    await cap(pg, "If the paper never surfaces, the <b>results</b> still show it. Here a tuition batch of 25 in City 1 was fed one slice.")
    await pg.wait_for_timeout(4500)
    await scroll_to(pg, "#heat", "center")
    await cap(pg, "The scan tests all 27 slices in every city. One cell stands out: that slice, that city. 10,000 simulated candidates.")
    await pg.wait_for_timeout(6000)
    await pg.evaluate("window.scrollTo({top:0,behavior:'smooth'})"); await pg.wait_for_timeout(900)
    await click(pg, "#samples-scan button:nth-child(4)")
    await cap(pg, "No leak: nothing stands out, and nobody is named.")
    await pg.wait_for_timeout(1000)
    await scroll_to(pg, "#heat", "center")
    await pg.wait_for_timeout(3500)

async def s3(pg):
    await click(pg, "#tab-after")
    await pg.wait_for_timeout(700)
    await cap(pg, "Pen-and-paper exams: a guess paper found after the exam names the <b>print line</b>, so only that line re-sits.")
    await click(pg, "#samples-after button[data-kind=line]")
    await pg.wait_for_timeout(1200)
    await click(pg, "#decode")
    await pg.wait_for_timeout(1500)
    await scroll_to(pg, "#verdict-line")
    await pg.wait_for_timeout(5000)
    await scroll_to(pg, "#retest-share", "center")
    await cap(pg, "12.5% re-sit instead of everyone. Every number here can be rerun from the open code.")
    await pg.wait_for_timeout(4500)

async def main():
    async with async_playwright() as p:
        await scene(p, "s1", s1)
        await scene(p, "s2", s2)
        await scene(p, "s3", s3)

asyncio.run(main())
