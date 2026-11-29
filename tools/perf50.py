"""v5.0 性能剖析：python3 tools/perf50.py BASE out.json page1 page2 ...
手机仿真（390×844，DPR 3，触屏）+ CPU 4 倍降速；真实触摸滚动手势（CDP synthesizeScrollGesture）与连续展开 details；
记录 rAF 帧间隔、长任务（PerformanceObserver longtask）以及 Chrome trace 中主线程各类事件耗时。"""
import sys, json, time
from playwright.sync_api import sync_playwright
BASE, OUT = sys.argv[1], sys.argv[2]; PAGES = sys.argv[3:]
INIT = """window.__lt=[];window.__fr=[];try{new PerformanceObserver(l=>{for(const e of l.getEntries())window.__lt.push([e.startTime,e.duration])}).observe({type:'longtask',buffered:true})}catch(e){}
window.__rec=function(on){if(on){window.__fr=[];let last=performance.now();const f=t=>{window.__fr.push(t-last);last=t;if(window.__recOn)requestAnimationFrame(f)};window.__recOn=true;window.__t0=performance.now();requestAnimationFrame(f)}else{window.__recOn=false;window.__t1=performance.now()}}"""
def stats(fr):
    fr = [x for x in fr[1:] if x > 0]
    if not fr: return {}
    s = sorted(fr); n = len(s)
    return {'frames': n, 'avg_ms': round(sum(s) / n, 1), 'p95_ms': round(s[int(n * .95) - 1], 1), 'max_ms': round(s[-1], 1),
            'jank_pct': round(100 * sum(1 for x in s if x > 25) / n, 1), 'fps': round(1000 * n / sum(s), 1)}
res = {}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for pid in PAGES:
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3, is_mobile=True, has_touch=True,
                            user_agent='Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36')
        pg = ctx.new_page(); pg.add_init_script(INIT); cdp = ctx.new_cdp_session(pg)
        cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
        t = time.time(); pg.goto(f'{BASE}/{pid}.html', wait_until='load'); load = round((time.time() - t) * 1000)
        pg.wait_for_timeout(1500)
        lt0 = pg.evaluate('window.__lt.length'); lt_load = pg.evaluate('window.__lt')
        b.start_tracing(page=pg, path=f'/tmp/trace-{pid}.json', categories=['devtools.timeline', 'disabled-by-default-devtools.timeline'])
        pg.evaluate('window.__rec(true)')
        for _ in range(4):
            cdp.send('Input.synthesizeScrollGesture', {'x': 195, 'y': 600, 'yDistance': -1800, 'speed': 1600, 'gestureSourceType': 'touch', 'repeatCount': 1})
        pg.evaluate('window.__rec(false)'); scroll = stats(pg.evaluate('window.__fr'))
        lt_scroll = pg.evaluate(f'window.__lt.slice({lt0}).filter(x=>x[0]>=window.__t0)')
        lt1 = pg.evaluate('window.__lt.length')
        pg.evaluate('window.__rec(true)')
        n = pg.evaluate("""(async()=>{const ds=[...document.querySelectorAll('main details')].filter(d=>!d.open).slice(0,12);for(const d of ds){d.scrollIntoView({block:'center'});d.open=true;await new Promise(r=>setTimeout(r,120))}return ds.length})()""")
        pg.wait_for_timeout(300); pg.evaluate('window.__rec(false)'); expand = stats(pg.evaluate('window.__fr'))
        lt_exp = pg.evaluate(f'window.__lt.slice({lt1})')
        b.stop_tracing()
        tr = json.load(open(f'/tmp/trace-{pid}.json')); ev = tr['traceEvents'] if isinstance(tr, dict) else tr
        agg = {}
        for e in ev:
            if e.get('ph') == 'X' and e.get('dur') and e['name'] in ('Layout', 'UpdateLayoutTree', 'Paint', 'PrePaint', 'Layerize', 'RasterTask', 'FunctionCall', 'EvaluateScript', 'ParseHTML', 'HitTest', 'Commit', 'FireAnimationFrame', 'TimerFire', 'EventDispatch'):
                agg[e['name']] = agg.get(e['name'], 0) + e['dur'] / 1000
        dom = pg.evaluate('document.getElementsByTagName("*").length')
        res[pid] = {'load_ms': load, 'dom': dom, 'load_longtasks': len(lt_load), 'load_lt_ms': round(sum(x[1] for x in lt_load)), 'scroll': scroll, 'scroll_longtasks': len(lt_scroll), 'scroll_lt_ms': round(sum(x[1] for x in lt_scroll)),
                    'expand_n': n, 'expand': expand, 'expand_longtasks': len(lt_exp), 'expand_lt_ms': round(sum(x[1] for x in lt_exp)),
                    'trace_ms': {k: round(v) for k, v in sorted(agg.items(), key=lambda x: -x[1])[:8]}}
        print(pid, json.dumps(res[pid], ensure_ascii=False)); ctx.close()
json.dump(res, open(OUT, 'w'), ensure_ascii=False, indent=1)
