"""v5.1 QA：图标记忆地图。9 宽度 × 全部页面 × 每张地图（含选择器里的每一张）× 5 种模式 × 2 轮（再加遮盖、抽格），
每个状态跑重叠/溢出/裁切检测（qa2 的 CHECK，范围限于地图所在的节）、图块文字是否被截断；并在 390×844、1440×900 测一屏占比。
用法：python3 tools/qa51.py BASE [--pages a,b] [--widths ...] [--out file]"""
import sys, os, json, time
src = open(os.path.join(os.path.dirname(__file__), 'qa2.py')).read()
_hdr = src[:src.index('def interact')]
_g = {'__file__': os.path.join(os.path.dirname(os.path.abspath(__file__)), 'qa2.py')}; _argv = sys.argv; sys.argv = [sys.argv[0]]; exec(_hdr, _g); sys.argv = _argv
CHECK0 = _g['CHECK']
from playwright.sync_api import sync_playwright
args = sys.argv[1:]
BASE = next((a for a in args if a.startswith('http')), 'http://localhost:8851')
def opt(k, d): return args[args.index(k) + 1].split(',') if k in args else d
D = os.path.join(os.path.dirname(__file__), '..', 'docs')
PAGES = opt('--pages', [f[:-5] for f in sorted(os.listdir(D)) if f.endswith('.html') and 'class="imap ' in open(os.path.join(D, f)).read()])
WIDTHS = [int(w) for w in opt('--widths', ['320', '360', '390', '414', '768', '1024', '1280', '1440', '1920'])]
OUTF = opt('--out', [os.path.join(os.path.dirname(__file__), '..', 'qa', 'qa51.json')])[0]
TRUNC = r'''(sid) => { const s = document.getElementById(sid), bad = [];
  for (const m of s.querySelectorAll('.imap')) { if (!m.offsetParent) continue;
    for (const l of m.querySelectorAll('.mm-p:not([hidden]) .mm-t .l, .mm-p:not([hidden]) .mm-c')) { if (!l.offsetParent || l.closest('.mm-hit')) continue;
      if (l.scrollWidth > l.clientWidth + 1) bad.push('trunc ' + l.textContent.slice(0, 12) + ' ' + l.scrollWidth + '/' + l.clientWidth); }
    const r = m.getBoundingClientRect(); if (r.right > document.documentElement.clientWidth + 1 || r.left < -1) bad.push('map-x ' + Math.round(r.left) + '→' + Math.round(r.right)); }
  return bad.slice(0, 8); }'''
FIT = r'''(sid) => { const s = document.getElementById(sid), m = [...s.querySelectorAll('.imap')].find(x => x.offsetParent);
  const p = m.querySelector('.mm-p:not([hidden])'), g = p.querySelector('.mm-g') || p, h2 = s.querySelector('h2');
  const top = h2.getBoundingClientRect().top, gr = g.getBoundingClientRect();
  return {grid: Math.round(gr.height), block: Math.round(gr.bottom - top), map: Math.round(m.getBoundingClientRect().height), avail: innerHeight - 58, n: m.querySelectorAll('.mm-p:not([hidden]) .mm-t').length}; }'''
rep = {}; fit = {}; stats = dict(states=0, issues=0, maps=0, modes=0, quiz=0, picks=0, jserr=0)
with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--disable-dev-shm-usage'])
    for w in WIDTHS:
        mobile = w < 800; H = 844 if w == 390 else (900 if w >= 800 else 860)
        ctx = br.new_context(viewport={'width': w, 'height': H}, device_scale_factor=1, is_mobile=mobile, has_touch=mobile)
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('JS ' + str(e)))
        def run_page(pg, pid, errs):
            errs.clear(); t0 = time.time()
            pg.goto(f'{BASE}/{pid}.html', wait_until='load'); pg.wait_for_timeout(200)
            pg.add_style_tag(content='*,*:before,*:after{transition:none!important;animation-duration:0s!important;animation-delay:0s!important}.sec{content-visibility:visible!important}')
            sids = pg.evaluate('[...document.querySelectorAll("section.mm-sec")].map(s=>s.id)')
            for sid in sids:
                CHECK = CHECK0.replace("document.querySelectorAll('main *')", f"document.querySelectorAll('#{sid} *')")
                pg.evaluate(f'document.getElementById("{sid}").scrollIntoView({{block:"start"}})'); pg.wait_for_timeout(120)
                npk = pg.evaluate(f'document.querySelectorAll("#{sid} .mm-pk").length') or 1
                for k in range(npk):
                    if npk > 1: pg.evaluate(f'document.querySelectorAll("#{sid} .mm-pk")[{k}].click()')
                    name = pg.evaluate(f'(()=>{{const m=[...document.querySelectorAll("#{sid} .imap")].find(x=>x.offsetParent);return m.dataset.mm}})()')
                    stats['maps'] += 1
                    def chk(tag):
                        c = pg.evaluate(CHECK); t = pg.evaluate(TRUNC, sid)
                        n = len(c['over']) + len(c['ov']) + len(c['clip']) + (1 if c['sw'] > c['vw'] + 1 else 0) + len(t)
                        stats['states'] += 1; stats['issues'] += n
                        if n: rep.setdefault(f'{w}/{pid}/{name}', {})[tag] = {k2: c[k2] for k2 in ('over', 'ov', 'clip') if c[k2]} | ({'sw': [c['sw'], c['vw']]} if c['sw'] > c['vw'] + 1 else {}) | ({'trunc': t} if t else {})
                    for cyc in range(2):
                        for mo in list(range(5)) + [0]:
                            pg.evaluate(f'(()=>{{const m=[...document.querySelectorAll("#{sid} .imap")].find(x=>x.offsetParent);m.querySelectorAll(".mm-m")[{mo}].click()}})()'); pg.wait_for_timeout(40)
                            stats['modes'] += 1
                            if cyc == 0 or mo in (1, 4): chk(f'c{cyc}m{mo}')
                            if cyc == 0 and mo == 0 and w in (390, 1440):
                                pg.evaluate(f'(()=>{{const s=document.getElementById("{sid}");scrollTo(0,s.getBoundingClientRect().top+scrollY-58)}})()'); pg.wait_for_timeout(60)
                                fit[f'{w}/{pid}/{name}'] = pg.evaluate(FIT, sid)
                    # 遮盖 + 抽格 + 取消遮盖
                    pg.evaluate(f'(()=>{{const m=[...document.querySelectorAll("#{sid} .imap")].find(x=>x.offsetParent);m.querySelector("[data-a=quiz]").click();m.querySelector("[data-a=pick]").click();m.querySelector("[data-a=pick]").click()}})()'); pg.wait_for_timeout(60)
                    stats['quiz'] += 1; stats['picks'] += 2; chk('quiz+pick')
                    pg.evaluate(f'(()=>{{const m=[...document.querySelectorAll("#{sid} .imap")].find(x=>x.offsetParent);m.querySelector("[data-a=quiz]").click()}})()')
            if errs: rep.setdefault(f'{w}/{pid}', {})['js'] = errs[:5]; stats['jserr'] += len(errs)
            print(w, pid, len(sids), f'{time.time() - t0:.1f}s', 'issues so far', stats['issues'], flush=True)

        for pid in PAGES:
            for attempt in range(3):
                try: run_page(pg, pid, errs); break
                except Exception as ex:
                    print('retry', w, pid, str(ex)[:120], flush=True)
                    try: pg.close()
                    except Exception: pass
                    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append('JS ' + str(e)))
        ctx.close()
    br.close()
json.dump({'stats': stats, 'fit': fit, 'issues': rep}, open(OUTF, 'w'), ensure_ascii=False, indent=1)
print(json.dumps(stats))
