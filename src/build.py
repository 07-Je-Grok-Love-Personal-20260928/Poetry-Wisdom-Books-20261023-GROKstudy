# -*- coding: utf-8 -*-
import os, sys, json, shutil, importlib, re
sys.path.insert(0, os.path.dirname(__file__))
import lib, shell
OUT = os.path.join(os.path.dirname(__file__), '..', 'docs')
ACC = dict(index='#5ab0ff', job='#ff9f43', psalms='#3ddc97', **{'psalms-love': '#ff7eb6', 'psalms-devotional': '#3ddc97', 'psalms-love-read': '#ff7eb6', 'psalms-devotional-read': '#3ddc97'}, proverbs='#f5b83d', eccl='#2fd3d3', song='#ff7eb6', topics='#3ddc97', confessions='#5ab0ff', creeds='#b48cff', compare='#ff6b6b', memory='#ff7eb6', guide='#f5b83d', sources='#a9b4c6')
MOD = dict(index='p_bible', job='p_job', psalms='p_psalms', **{'psalms-love': 'p_psalms_love', 'psalms-devotional': 'p_psalms_dev', 'psalms-love-read': 'p_psalms_love_read', 'psalms-devotional-read': 'p_psalms_dev_read'}, proverbs='p_proverbs', eccl='p_eccl', song='p_song', topics='p_topics', confessions='p_conf', creeds='p_creeds', compare='p_compare', memory='p_memory', guide='p_guide', sources='p_sources')
only = sys.argv[1:]
os.makedirs(OUT + '/assets', exist_ok=True)
shutil.copytree(os.path.join(os.path.dirname(__file__), '..', 'static'), OUT + '/assets', dirs_exist_ok=True)

# v5.0.0：离线备用经文（1919 和合本，公版）：诗篇全卷 + 本站已引用经节；仅在线取 RCUV 失败时才下载
def _cuv_fb():
    import re, sref
    root = os.path.join(os.path.dirname(__file__), '..', 'data')
    fb = {'诗': {}}
    for c, vs in json.load(open(os.path.join(root, 'psalms_cuv.json'))).items():
        fb['诗'][int(c)] = {i + 1: t for i, t in enumerate(vs)}
    for k, vs in json.load(open(os.path.join(root, 'cuv.json'))).items():
        m = re.match(r'(\D+?)\s?(\d+)[:：]', k)
        if not m or m.group(1) not in sref.NAME: continue
        ab = sref.NAME[m.group(1)][0]; ch = int(m.group(2))
        for v, t in vs: fb.setdefault(ab, {}).setdefault(ch, {}).setdefault(int(v), t)
    json.dump(fb, open(OUT + '/assets/cuv-fb.json', 'w'), ensure_ascii=False, separators=(',', ':'))
_cuv_fb()

def lz_weeks(html, keep=3):
    """v5.0.0：家庭灵修阅读版 366 天——除前几周外，每周的卡片放进 <template>，由 v5.js 接近视口时再渲染。"""
    out = []; pos = 0; k = 0
    for m in re.finditer(r'<div class="dcg">', html):
        if m.start() < pos: continue
        i = m.end(); depth = 1
        for t in re.finditer(r'<div\b|</div>', html[i:]):
            depth += 1 if t.group(0) == '<div' else -1
            if depth == 0: j = i + t.start(); break
        inner = html[i:j]; k += 1
        out.append(html[pos:m.start()])
        if k <= keep: out.append(html[m.start():j + 6])
        else:
            n = inner.count('class="dc"')
            out.append(f'<div class="dcg" data-lzwk data-n="{n}" style="--n:{n}"><template>{inner}</template></div>')
        pos = j + 6
    out.append(html[pos:]); return ''.join(out)
for pid, _, _, _ in shell.PAGES:
    if only and pid not in only: continue
    try: mod = importlib.import_module(MOD[pid])
    except ModuleNotFoundError as e:
        print('skip', pid, e); continue
    hr, main = mod.build()
    import v5mods, mm51; main = v5mods.inject(pid, main); main = mm51.inject(pid, main)
    _html = shell.page(pid, hr, main, ACC[pid])
    if pid == 'psalms-devotional-read': _html = lz_weeks(_html)
    _html = _html.replace('<h4>', '<h4 aria-level="3">')   # v5.0.0：卡片小标题在无障碍树中按第 3 级处理，标题层级连续
    open(f'{OUT}/{pid}.html', 'w').write(_html)
    print('built', pid, len(main))
if not only:
    open(OUT + '/assets/search.js', 'w').write('window.PW_IDX=' + json.dumps(shell.S_IDX, ensure_ascii=False, separators=(',', ':')) + ';')
    json.dump(sorted(set(lib.CUV_USED)), open(os.path.join(OUT, '..', 'data', 'cuv_used.json'), 'w'), ensure_ascii=False, indent=0)
open(OUT + '/.nojekyll', 'w').write('')

open(os.path.join(OUT,'404.html'),'w').write("""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>404 · 诗歌智慧书</title><link rel="stylesheet" href="assets/app.css"></head><body><main style="max-width:640px;margin:15vh auto;padding:24px;text-align:center"><div style="font-size:64px">📖</div><h1>找不到此页</h1><p>“你的话是我脚前的灯，是我路上的光。”（诗119:105）</p><p><a href="index.html">← 回到首页</a></p></main></body></html>""")
open(os.path.join(OUT,'netlify.toml'),'w').write("""[[headers]]\n  for = "/assets/*"\n  [headers.values]\n    Cache-Control = "public, max-age=3600"\n""")

def _min_css(css):
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    css = re.sub(r'\s+', ' ', css)
    css = re.sub(r'\s*([{}:;,>~])\s*', r'\1', css)
    css = css.replace(';}', '}')
    return css.strip()

def _min_js(js):
    # Safe JS minifier: strip /* */ comments and full-line // comments + leading/trailing whitespace per line
    out = []
    i = 0; n = len(js)
    while i < n:
        c = js[i]
        if c in ('"', "'", '`'):
            q = c; j = i + 1
            while j < n:
                if js[j] == '\\': j += 2; continue
                if js[j] == q: j += 1; break
                j += 1
            out.append(js[i:j]); i = j; continue
        if c == '/' and i + 1 < n and js[i+1] == '*':
            j = js.find('*/', i + 2)
            i = (j + 2) if j >= 0 else n
            continue
        out.append(c); i += 1
    lines = []
    for ln in ''.join(out).splitlines():
        st = ln.strip()
        if not st or st.startswith('//'): continue
        lines.append(st)
    return '\n'.join(lines) + '\n'

for _fn in ('app.css',):
    _fp = os.path.join(OUT, 'assets', _fn)
    if os.path.exists(_fp):
        _raw = open(_fp).read()
        open(_fp, 'w').write(_min_css(_raw))
for _fn in ('app.js', 'v5.js', 'mm51.js', 'map.js'):
    _fp = os.path.join(OUT, 'assets', _fn)
    if os.path.exists(_fp):
        _raw = open(_fp).read()
        open(_fp, 'w').write(_min_js(_raw))

open(os.path.join(OUT,'bible.html'),'w').write('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=index.html"><title>圣经 · 诗歌智慧书</title><script>location.replace("index.html"+location.hash);</script></head><body><p>正在跳转到 <a href="index.html">圣经 · 诗歌智慧书</a>…</p></body></html>')
