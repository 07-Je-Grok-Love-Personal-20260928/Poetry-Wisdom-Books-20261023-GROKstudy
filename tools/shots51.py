# v5.1.0：图标记忆地图截图 + 一屏测量。用法：python3 tools/shots51.py BASE [page#sec ...]
import sys, json
from playwright.sync_api import sync_playwright
BASE = sys.argv[1].rstrip('/')
OUT = '/workspace/shots/v51/'
JOBS = sys.argv[2:] or ['job.html#j-mm']
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for job in JOBS:
        page_, sid = job.split('#'); mode = 0; W = 390
        if '@' in sid: sid, rest = sid.split('@'); W, mode = [int(x) for x in rest.split(',')] if ',' in rest else (int(rest), 0)
        H = 844 if W < 700 else 900
        ctx = b.new_context(viewport={'width': W, 'height': H}, device_scale_factor=2 if W < 700 else 1, is_mobile=W < 700, has_touch=W < 700)
        pg = ctx.new_page(); pg.goto(f'{BASE}/{page_}', wait_until='load'); pg.wait_for_timeout(400)
        pg.evaluate(f"""()=>{{const s=document.getElementById('{sid}');s.scrollIntoView({{block:'start',behavior:'instant'}});}}""")
        pg.wait_for_timeout(600)
        if mode: pg.evaluate(f"""()=>{{const s=document.getElementById('{sid}');[...s.querySelectorAll('.imap')].find(x=>x.offsetParent).querySelectorAll('.mm-m')[{mode}].click()}}"""); pg.wait_for_timeout(700)
        pg.evaluate(f"""()=>{{const s=document.getElementById('{sid}');window.scrollTo(0, s.getBoundingClientRect().top+scrollY-58)}}"""); pg.wait_for_timeout(500)
        m = pg.evaluate(f"""()=>{{const s=document.getElementById('{sid}'),mm=[...s.querySelectorAll('.imap')].find(x=>x.offsetParent);const p=mm.querySelector('.mm-p:not([hidden])');
            const r=mm.getBoundingClientRect(),g=p.getBoundingClientRect(),h=s.getBoundingClientRect();return {{sec:Math.round(h.height),map:Math.round(r.height),grid:Math.round(g.height),vh:innerHeight,dw:document.documentElement.scrollWidth}}}}""")
        name = f'{page_.replace(".html","")}-{sid}-m{mode}-{W}.png'
        pg.screenshot(path=OUT + name)
        print(name, json.dumps(m)); ctx.close()
    b.close()
