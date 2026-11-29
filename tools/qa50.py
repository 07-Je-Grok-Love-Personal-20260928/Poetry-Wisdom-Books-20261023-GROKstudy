"""v5.0 QA：9 个宽度 × 16 页 × 多轮点击（details 开/合 3 轮、目录三级、目录抽屉、地图视图、故事播放器、经文弹出卡 开/再点关/点外关/Esc），
每个状态都跑溢出/重叠/裁切检测（复用 qa2 的 CHECK，扩展到页脚）。用法：python3 tools/qa50.py BASE [--pages a,b] [--widths ...] [--shots]"""
import sys, os, json, time, re
src = open(os.path.join(os.path.dirname(__file__), 'qa2.py')).read()
_hdr = src[:src.index('def interact')]
_g = {'__file__': os.path.join(os.path.dirname(os.path.abspath(__file__)), 'qa2.py')}; _argv = sys.argv; sys.argv = [sys.argv[0]]; exec(_hdr, _g); sys.argv = _argv
CHECK = _g['CHECK'].replace("document.querySelectorAll('main *')", "document.querySelectorAll('main *, footer.foot *')")
TOCCHK = _g['TOCCHK']
from playwright.sync_api import sync_playwright
args = sys.argv[1:]
BASE = next((a for a in args if a.startswith('http')), 'http://localhost:8820')
def opt(k, d): return args[args.index(k) + 1].split(',') if k in args else d
D = os.path.join(os.path.dirname(__file__), '..', 'docs')
PAGES = opt('--pages', [f[:-5] for f in sorted(os.listdir(D)) if f.endswith('.html')])
WIDTHS = [int(w) for w in opt('--widths', ['320', '360', '390', '414', '768', '1024', '1280', '1440', '1920'])]
SHOTS = '--shots' in args
OUT = os.path.join(os.path.dirname(__file__), '..', 'qa'); SH = '/workspace/shots/v50/qa'; os.makedirs(SH, exist_ok=True)
POPCHK = r'''() => { const p = document.getElementById('vpop'); if (!p || p.hidden) return {open: false};
  const r = p.getBoundingClientRect(), vw = document.documentElement.clientWidth, vh = innerHeight, b = p.querySelector('.vp-b'), bad = [];
  if (r.left < -1 || r.right > vw + 1) bad.push('pop-x ' + Math.round(r.left) + '→' + Math.round(r.right) + '/' + vw);
  if (r.top < -1 || r.bottom > vh + 1) bad.push('pop-y ' + Math.round(r.top) + '→' + Math.round(r.bottom) + '/' + vh);
  if (b.scrollWidth > b.clientWidth + 2) bad.push('pop-hscroll');
  const t = document.querySelector('.sref[aria-expanded=true]');
  return {open: true, bad, ver: p.querySelector('.vp-v').textContent, txt: b.innerText.slice(0, 30), aria: !!t}; }'''
def summarize(c):
    return len(c.get('over', [])) + len(c.get('ov', [])) + len(c.get('clip', [])) + (1 if c.get('sw', 0) > c.get('vw', 0) + 1 else 0)
rep = {}; stats = dict(states=0, issues=0, pops=0, pop_ok=0, pop_bad=0, rcuv=0, toggles=0)
with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--disable-dev-shm-usage'])
    for w in WIDTHS:
        mobile = w < 800
        ctx = br.new_context(viewport={'width': w, 'height': 860 if mobile else 900}, device_scale_factor=1, is_mobile=mobile, has_touch=mobile)
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('JS ' + str(e)))
        for pid in PAGES:
            errs.clear(); R = {}; t0 = time.time()
            pg.goto(f'{BASE}/{pid}.html', wait_until='load'); pg.wait_for_timeout(250)
            pg.add_style_tag(content='*,*:before,*:after{transition:none!important;animation-duration:0s!important;animation-delay:0s!important}.sec,details *{content-visibility:visible!important}')
            pg.evaluate('document.querySelectorAll(".reveal").forEach(s=>s.classList.add("inview"));window.__vzAll&&__vzAll();window.__spAll&&__spAll()')
            pg.evaluate('document.querySelectorAll(".mapfig").forEach(f=>window.PW_mountScene&&PW_mountScene(f))')
            def chk(tag):
                c = pg.evaluate(CHECK); n = summarize(c); stats['states'] += 1; stats['issues'] += n
                if n: R[tag] = {k: c[k] for k in ('over', 'ov', 'clip') if c.get(k)} | ({'sw': [c['sw'], c['vw']]} if c['sw'] > c['vw'] + 1 else {})
                return n
            chk('initial')
            for cyc in range(3):
                pg.evaluate('document.querySelectorAll("main details, footer details").forEach(d=>d.open=true)'); stats['toggles'] += 1; chk(f'open{cyc}')
                pg.evaluate('document.querySelectorAll("main details, footer details").forEach(d=>d.open=false)'); stats['toggles'] += 1; chk(f'closed{cyc}')
            pg.evaluate('document.querySelectorAll("main details, footer details").forEach(d=>d.open=true)')
            # 故事播放器：每个前进 3 步、后退 1 步
            nsp = pg.evaluate('(()=>{const s=[...document.querySelectorAll(".sp")];s.forEach(f=>{const n=f.querySelector("[data-a=next]"),b=f.querySelector("[data-a=prev]");n.click();n.click();n.click();b.click()});return s.length})()')
            if nsp: chk('players')
            # 地图：地形 → 情景，讲解前进两步
            nm = pg.evaluate('(()=>{const f=[...document.querySelectorAll(".mapfig")];f.forEach(m=>{const b=m.querySelector(".mt[data-v=base]"),s=m.querySelector(".mt[data-v=scene]");b&&b.click();s&&s.click();const n=m.querySelector(".st-b[data-a=next]");n&&(n.click(),n.click())});return f.length})()')
            if nm: pg.wait_for_timeout(200); chk('maps')
            # 目录：抽屉 + 三级切换（3 → 1 → 2 → 3）
            if pg.locator('#tocbtn').count() and w <= 1100: pg.click('#tocbtn'); pg.wait_for_timeout(150)
            if pg.locator('#toc .toc-lv').count():
                for lv in ('3', '1', '2', '3'):
                    pg.click(f'#toc .toc-lv button[data-lv="{lv}"]'); pg.wait_for_timeout(120)
                    t = pg.evaluate(TOCCHK); stats['states'] += 1
                    if t['bad']: R[f'toc{lv}'] = t['bad']; stats['issues'] += len(t['bad'])
                chk('toc-open')
                if w <= 1100: pg.click('#tocbtn') if pg.locator('#tocbtn').is_visible() else pg.keyboard.press('Escape'); pg.wait_for_timeout(150)
            pg.evaluate('document.documentElement.classList.remove("toc-open")')
            # 经文弹出卡：3 处（首、中、末）× 打开 → 检查 → 再点关闭；外点关闭；Esc
            refs = pg.locator('main .sref'); vis = pg.evaluate('[...document.querySelectorAll("main .sref")].map((e,i)=>[i,e.getClientRects().length>0&&getComputedStyle(e).visibility!=="hidden"&&!e.closest("details:not([open]),[hidden],.sp-caps li:not(.act)")]).filter(x=>x[1]).map(x=>x[0])')
            k = len(vis); picks = sorted({vis[0], vis[k // 2], vis[-1]}) if k else []
            for j, ix in enumerate(picks):
                r = refs.nth(ix)
                try:
                    r.scroll_into_view_if_needed(timeout=3000)
                    r.dispatch_event('click'); stats['pops'] += 1
                    try: pg.wait_for_selector('#vpop .vp-v:not(:empty), #vpop .vp-err', timeout=9000)
                    except Exception: pass
                    pc = pg.evaluate(POPCHK)
                    if pc.get('open') and not pc['bad'] and pc['aria']: stats['pop_ok'] += 1
                    else: stats['pop_bad'] += 1; R[f'pop{j}'] = pc
                    if pc.get('ver') == '和合本修订版': stats['rcuv'] += 1
                    if SHOTS and j == 0 and pid in ('job', 'psalms', 'confessions') and w in (320, 768, 1440): pg.screenshot(path=f'{SH}/pop-{pid}-{w}.png')
                    how = j % 3
                    if how == 0: r.dispatch_event('click')
                    elif how == 1: pg.mouse.click(2, 200) if not mobile else pg.evaluate('document.querySelector(".vp-scrim").click()')
                    else: pg.keyboard.press('Escape')
                    pg.wait_for_timeout(80)
                    if not pg.evaluate("document.getElementById('vpop').hidden"): stats['pop_bad'] += 1; R[f'popclose{j}'] = 'still open'
                except Exception as e: R[f'poperr{j}'] = str(e)[:80]
            chk('final')
            if SHOTS and w in (320, 390, 768, 1440): pg.screenshot(path=f'{SH}/{pid}-{w}.jpg', type='jpeg', quality=60)
            if errs: R['errors'] = errs[:5]
            rep[f'{pid}@{w}'] = R
            print(f'{pid}@{w}: {sum(1 for k in R if k != "errors")} problem-states, errs={len(errs)} ({time.time()-t0:.1f}s)', flush=True)
        ctx.close()
    br.close()
json.dump(dict(stats=stats, rep=rep), open(os.path.join(OUT, 'qa50.json'), 'w'), ensure_ascii=False, indent=1)
print('STATS', json.dumps(stats))
