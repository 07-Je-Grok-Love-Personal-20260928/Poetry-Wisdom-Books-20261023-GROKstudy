# -*- coding: utf-8 -*-
"""v5.1.0：图标记忆地图（五种模式：一屏图块 · 完整标题 · 结构 · 圣约脉络 · 关键词谱）。
做法参考姊妹站 three-forms-of-unity-study-continental-GROKstudy 的 mmap5.py，改为：五个模式都放在 <template> 里，
接近视口才生成（lazy-init）；书卷章节图块点开即弹出该章经文（RCUV 现取）；信条标题逐字取自 CCI。"""
import json, os, re, html as H
from collections import Counter
import mm51data as D
import mm51sis as SIS
from lib import HC, BC, CD, CR, NOTE
ROOT = os.path.join(os.path.dirname(__file__), '..')
VC = {k: {int(c): n for c, n in v.items()} for k, v in json.load(open(os.path.join(ROOT, 'data', 'vcount.json'))).items()}
def e(s): return H.escape(str(s), quote=True)
def rows(s): return [l.split('|') for l in s.strip().split('\n')]

# ---------- 图块 ----------
def tile(it, i, full=False):
    lab = it['full'] if full else it['lab']
    tip = it.get('tip') or it['full']
    st = f'--c:{it["col"]};--i:{i}'
    bar = f'<span class="v" style="--w:{it["w"]:.3f}"></span>' if it.get('w') else ''
    bd = f'<span class="bd">×{it["badge"]}</span>' if it.get('badge') else ''
    inner = f'<span class="e" aria-hidden="true">{it["ic"]}</span><span class="n">{e(it["num"])}</span><span class="l">{e(lab)}</span>{bd}{bar}'
    cls = 'mm-t' + (' mm-tf' if full else '') + (' dim' if it.get('dim') else '')
    if it.get('ref'):
        return (f'<button type="button" class="{cls} sref" data-r="{e(it["ref"])}" aria-haspopup="dialog" aria-expanded="false" '
                f'style="{st}" title="{e(tip)}">{inner}</button>')
    ext = ' target="_blank" rel="noopener"' if it['href'].startswith('http') else ''
    return f'<a class="{cls}" href="{e(it["href"])}"{ext} style="{st}" title="{e(tip)}">{inner}</a>'
def chip(it, i, txt=None):
    t = txt if txt is not None else it['lab']
    a = (f'button type="button" class="mm-c sref" data-r="{e(it["ref"])}" aria-haspopup="dialog" aria-expanded="false"' if it.get('ref')
         else f'a class="mm-c" href="{e(it["href"])}"' + (' target="_blank" rel="noopener"' if it['href'].startswith('http') else ''))
    tag = a.split()[0]
    return f'<{a} style="--c:{it["col"]};--i:{i}" title="{e(it.get("tip") or it["full"])}"><b>{e(it["num"])}</b>{e(t)}</{tag}>'
def grid(its, full=False, start=0):
    return f'<div class="mm-g{" mm-gf" if full else ""}">' + ''.join(tile(x, start + k, full) for k, x in enumerate(its)) + '</div>'
def bands(groups, its, key, story=False):
    out = []; k = 0
    for g in groups:
        gk, name, desc, col = g[0], g[1], g[2], g[3]
        sel = [x for x in its if x[key] == gk]
        if not sel: continue
        out.append(f'<div class="mm-band{" mm-sb" if story else ""}" style="--c:{col}"><div class="mm-bh"><b>{e(name)}</b><small>{e(desc)}{" · " if desc else ""}{len(sel)}</small></div>'
                   f'{grid(sel, start=k)}</div>')
        k += len(sel)
    return f'<div class="mm-bands{" mm-story" if story else ""}">' + ''.join(out) + '</div>'
def spectrum(groups, its, key, txt=None):
    n = len(its); c = Counter(x[key] for x in its)
    seg = ''.join(f'<i style="--c:{col};--f:{c[k] / n:.4f}" title="{e(name)} {c[k]}"></i>' for k, name, col in groups if c[k])
    out = [f'<div class="mm-spec" aria-hidden="true">{seg}</div><div class="mm-kws">']; j = 0
    for k, name, col in groups:
        sel = [x for x in its if x[key] == k]
        if not sel: continue
        out.append(f'<div class="mm-kg" style="--c:{col}"><div class="mm-kh"><i></i><b>{e(name)}</b><em>{len(sel)}</em></div><div class="mm-cs">'
                   + ''.join(chip(x, j + q, (txt(x) if txt else None)) for q, x in enumerate(sel)) + '</div></div>')
        j += len(sel)
    return ''.join(out) + '</div>'

MODES = ['一屏图块', '完整标题', '三部结构', '圣约脉络', '关键词谱']
def _j(x): return json.dumps(x, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
def mmap(mid, its, legend, stats, data, modes=None, size=None, note='', filters=None):
    """data: (parts, story, kw, kwkey, kwtxt, partkey)；五个模式的 HTML 由 mm51.js 从内嵌 JSON 现场生成（懒加载）。"""
    modes = modes or MODES
    parts, story, kw, kwkey, kwtxt, partkey = data
    n = len(its)
    size = size or ('xl' if n > 90 else 'l' if n > 44 else 'm' if n > 14 else 's')
    leg = ''.join(f'<span style="--c:{c}"><i></i>{e(t)}</span>' for t, c in legend)
    stt = ''.join(f'<span><b>{e(a)}</b>{e(b)}</span>' for a, b in stats)
    tabs = ''.join(f'<button type="button" class="mm-m{" on" if k == 0 else ""}" role="tab" id="mm-{mid}-t{k}" aria-controls="mm-{mid}-p{k}" '
                   f'aria-selected="{"true" if k == 0 else "false"}" tabindex="{0 if k == 0 else -1}">{e(m)}</button>' for k, m in enumerate(modes))
    pp = ''.join(f'<div class="mm-p" id="mm-{mid}-p{k}" role="tabpanel" aria-labelledby="mm-{mid}-t{k}" data-k="{k}"{"" if k == 0 else " hidden"}></div>' for k in range(5))
    I = []
    for x in its:
        o = {'n': x['num'], 'l': x['lab'], 'i': x['ic'], 'c': x['col'], 'p': x[partkey], 's': x['st'], 'k': x[kwkey]}
        if x['full'] != x['lab']: o['f'] = x['full']
        t = x.get('tip') or x['full']
        if t and t != o.get('f', x['lab']): o['t'] = t
        if x.get('ref'): o['r'] = x['ref']
        else: o['h'] = x['href']
        if x.get('w'): o['w'] = round(x['w'], 3)
        if x.get('badge'): o['b'] = x['badge']
        if x.get('dim'): o['d'] = 1
        if kwtxt: o['x'] = kwtxt(x)
        I.append(o)
    payload = {'I': I, 'P': [list(g[:4]) for g in parts], 'S': [list(g[:4]) for g in story], 'K': [list(g[:3]) for g in kw]}
    if filters: payload['F'] = filters
    dj = _j(payload)
    import hashlib
    from lib import VERSION
    hx = hashlib.sha1(dj.encode()).hexdigest()[:12]
    od = os.path.join(os.path.dirname(__file__), '..', 'docs', 'assets', 'mm'); os.makedirs(od, exist_ok=True)
    with open(os.path.join(od, hx + '.json'), 'w') as fh: fh.write(dj)
    return (f'<div class="imap mz-{size}" id="mm-{mid}" data-mm="{mid}" data-src="assets/mm/{hx}.json" style="--n:{n}">'
            f'<div class="mm-top"><div class="mm-st">{stt}</div><div class="mm-tools"><button type="button" class="mm-x" data-a="quiz" aria-pressed="false" title="遮住标题，点一下图块再显示" aria-label="遮盖标题自测">🙈<span> 遮盖</span></button>'
            f'<button type="button" class="mm-x" data-a="pick" title="随机抽一格来背" aria-label="随机抽一格">🎲<span> 抽一格</span></button>'
            + (f'<button type="button" class="mm-x" data-a="flt" aria-pressed="false" title="按题注、弥赛亚诗篇、新约引用高亮筛选" aria-label="筛选高亮">🏷️<span> 筛选</span></button>' if filters else '')
            + f'</div><div class="mm-leg">{leg}</div></div>'
            f'<div class="mm-bar"><div class="mm-ms" role="tablist" aria-label="记忆地图模式">{tabs}</div></div>{pp}'
            f'</div>'
            + (NOTE('图标记忆地图 · ' + mid, note) if note else ''))
def five(its, parts, story, kw, kwkey='kw', kwtxt=None, partkey='part'):
    return (parts, story, kw, kwkey, kwtxt, partkey)

STD_NOTE = ('五种看法：①一屏图块——短标题完整显示、不截断；②完整标题；③按本书（本文件）自己的结构分组；④圣约脉络——放回救赎历史、指向基督；'
            '⑤关键词谱——上方色带是各类所占比例。🙈 遮盖可自测，🎲 抽一格随机点一格来背。短标题与图标是本站学习用语（「」式概括），不是经文或信条原文。')
def vw(bk, c):
    m = max(VC[bk].values()); return (VC[bk][c] / m) ** .5

# ---------- 书卷章节图 ----------
def _book(bk, src, full, parts, story, kw, kwcol=3, pid='', legend=None, extra_stats=(), mode3='结构分段', ref=True, href=None):
    its = []
    pc = {}
    for p in parts:
        for c in range(p[1], p[2] + 1): pc[c] = p
    for r in rows(src):
        n = int(r[0]); p = pc[n]
        it = dict(num=n, lab=r[1], ic=r[2], kw=r[kwcol], st=r[4], part=p[0], col=p[3], w=vw(bk, n),
                  full=full[n] if isinstance(full, dict) else full(n), tip=None)
        it['tip'] = f'{D_BOOKN[bk]} {n} 章 · 共 {VC[bk][n]} 节 · {it["full"]}'
        if href: it['href'] = href(n)
        else: it['ref'] = f'{bk}|{n}|'
        its.append(it)
    pg = [(p[0], p[0], (p[4] if len(p) > 4 else '') or (f'{p[1]}–{p[2]}' if p[1] != p[2] else f'{p[1]}'), p[3]) for p in parts]
    return its, pg
D_BOOKN = {'伯': '约伯记', '诗': '诗篇', '箴': '箴言', '传': '传道书', '歌': '雅歌'}

def job(href=None):
    its, pg = _book('伯', D.JOB, D.JOB_FULL, D.JOB_PARTS, D.JOB_STORY, D.JOB_SPK, href=href)
    sp = {k: c for k, _, c in D.JOB_SPK}
    pane = five(its, pg, D.JOB_STORY, D.JOB_SPK)
    return mmap('job', its, D.JOB_LEG, [('42', '章'), ('1070', '节'), ('10', '段结构'), ('8', '位说话者')], pane,
                ['一屏图块', '完整标题', '十段结构', '圣约脉络', '说话者谱'], note=STD_NOTE + ' 约伯记：点图块弹出该章经文（和合本修订版，现取）。28 章「智慧之歌」的说话者有不同理解，本图单列。')
PSA_SUP = None
def _core():
    from dev_core import CORE
    return CORE
PSA_DAVID = [3,4,5,6,7,8,9,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,34,35,36,37,38,39,40,41,51,52,53,54,55,56,57,58,59,60,61,62,63,64,65,68,69,70,86,101,103,108,109,110,122,124,131,133,138,139,140,141,142,143,144,145]
PSA_FILTERS = [
    ['mess', '👑 弥赛亚诗篇', '#b48cff', [2,8,16,22,24,31,40,41,45,48,69,72,87,102,109,110,118,132]],
    ['nt', '📖 新约高频引用', '#3ddc97', [2,8,16,22,34,40,69,95,110,118]],
    ['dav', '🎵 大卫标题 (73)', '#f5b83d', PSA_DAVID],
    ['hist', '📍 大卫生平标题 (13)', '#ff6b6b', [3,7,18,34,51,52,54,56,57,59,60,63,142]],
    ['ak', '🏛️ 亚萨·可拉 (23)', '#5ab0ff', [42,44,45,46,47,48,49,50,73,74,75,76,77,78,79,80,81,82,83,84,85,87,88]],
    ['asc', '🚶 上行之诗 (15)', '#2fd3d3', list(range(120, 135))],
    ['pen', '💔 七篇忏悔诗 (7)', '#ff7eb6', [6,32,38,51,102,130,143]],
]
def psalms(href=None):
    core = _core()
    its, pg = _book('诗', D.PSA, lambda n: core[n], [(p[0], p[1], p[2], p[3], f'{p[1]}–{p[2]} · {p[4]}') for p in D.PSA_PARTS], D.PSA_STORY, D.PSA_GEN, href=href)
    for it in its: it['tip'] = f'诗篇 {it["num"]} 篇 · 共 {VC["诗"][it["num"]]} 节 · {it["full"]}'
    pane = five(its, pg, D.PSA_STORY, D.PSA_GEN)
    return mmap('psalms' + ('-dr' if href else ''), its, [(p[0] + '·' + p[4][0], p[3]) for p in D.PSA_PARTS], [('150', '篇'), ('2461', '节'), ('5', '卷'), ('11', '类体裁')], pane,
                ['一屏图块', '完整标题', '五卷结构', '圣约脉络', '体裁谱'],
                note=STD_NOTE + ' 诗篇：完整标题模式用本站为每篇写的一句话核心；体裁与脉络分类只取一个主类，许多诗篇兼有几类。点击右上角「🏷️ 筛选」可按题注分类、弥赛亚诗篇、新约高频引用叠加高亮。图块下方的细条＝该篇节数（开方比例）。',
                filters=PSA_FILTERS)
def proverbs(href=None):
    its, pg = _book('箴', D.PRO, D.PRO_FULL, D.PRO_PARTS, D.PRO_STORY, D.PRO_KW, href=href)
    pane = five(its, pg, D.PRO_STORY, D.PRO_KW)
    return mmap('proverbs', its, [(p[0].split('（')[0], p[3]) for p in D.PRO_PARTS], [('31', '章'), ('915', '节'), ('7', '段·序+六集'), ('7', '类主题')], pane,
                ['一屏图块', '完整标题', '序言+六集', '圣约脉络', '主题谱'], note=STD_NOTE + ' 箴言：22 章跨两个集子（22:17 起为「智慧人的言语」），本图按章首归入所罗门的箴言；主题只取每章最显著的一类。')
def eccl(href=None):
    its, pg = _book('传', D.ECC, D.ECC_FULL, D.ECC_PARTS, D.ECC_STORY, D.ECC_KW, href=href)
    pane = five(its, pg, D.ECC_STORY, D.ECC_KW)
    return mmap('eccl', its, [(p[0], p[3]) for p in D.ECC_PARTS], [('12', '章'), ('222', '节'), ('4', '段结构'), ('7', '个关键词')], pane,
                ['一屏图块', '完整标题', '四段结构', '圣约脉络', '关键词谱'], note=STD_NOTE + ' 传道书的分段按章近似（序诗 1:1–11、寻索 1:12–6:12、劝勉 7:1–12:8、结语 12:9–14）。')
def song(href=None):
    its, pg = _book('歌', D.SONG, D.SONG_FULL, D.SONG_PARTS, D.SONG_STORY, D.SONG_KW, href=href)
    pane = five(its, pg, D.SONG_STORY, D.SONG_KW)
    return mmap('song', its, [(p[0], p[3]) for p in D.SONG_PARTS], [('8', '章'), ('117', '节'), ('4', '段'), ('6', '组意象')], pane,
                ['一屏图块', '完整标题', '四段结构', '圣约脉络', '意象谱'], note=STD_NOTE + ' 雅歌的段落界线在章中（如 2:7、3:5、5:1、8:4），本图按章近似；意象谱只取每章最显著的意象。')

# ---------- 五卷总图 ----------
def bible():
    pc = {k: c for k, _, c in D.BIBLE_PARTS}
    its = [dict(num=r[4].split(' ')[0], lab=r[1].replace(' ', ''), ic=r[2], part=r[3], col=pc[r[3]], kw=r[5], st=r[6], href=r[7],
                full=D.BIBLE_FULL[r[0]], tip=f'{r[4]} · {D.BIBLE_FULL[r[0]]}') for r in rows(D.BIBLE)]
    for it, r in zip(its, rows(D.BIBLE)): it['num'] = r[4].split(' ', 1)[1]
    pg = [(k, n, '', c) for k, n, c in D.BIBLE_PARTS]
    pane = five(its, pg, D.BIBLE_STORY, D.BIBLE_KW)
    return mmap('bible', its, [(n, c) for _, n, c in D.BIBLE_PARTS], [('5', '卷'), ('243', '章'), ('26', '段结构'), ('6', '条主线')], pane,
                ['一屏图块', '完整标题', '五卷结构', '圣约脉络', '主线谱'], size='m',
                note=STD_NOTE + ' 五卷总图：圣约脉络按成书或故事背景的时代排列——约伯记的成书年代、传道书与雅歌的作者归属都有不同看法（见各卷页「时间」一节）。点图块进入该卷的章节地图。')

# ---------- 全站导航图 ----------
def nav():
    import shell
    P = {p[0]: p for p in shell.PAGES}
    po = {pid: (k, c) for k, pids, c in D.NAV_PARTS for pid in pids}
    st = {pid: g[0] for g in D.NAV_STORY for pid in g[2]}
    its = []
    for i, pid in enumerate(D.NAV_PATH, 1):
        _, ic, name, sub = P[pid]
        its.append(dict(num=i, lab=name, ic=ic, part=po[pid][0], col=po[pid][1], st=st[pid], kw=po[pid][0], href=f'{pid}.html', full=f'{name} · {sub}', tip=f'{name} · {sub}'))
    pg = [(k, k, '', c) for k, _, c in D.NAV_PARTS]
    sg = [(g[0], g[1], '', g[3]) for g in D.NAV_STORY]
    pane = five(its, pg, sg, [(k, k, c) for k, _, c in D.NAV_PARTS], kwtxt=lambda x: x['full'].split(' · ', 1)[1])
    return mmap('nav', its, [(k, c) for k, _, c in D.NAV_PARTS], [('17', '页'), ('5', '卷'), ('4', '本诗篇读本'), ('3', '篇信经')], pane,
                ['一屏图块', '完整标题', '五组页面', '学习路径', '内容谱'], size='m', note=STD_NOTE + ' 全站导航图：编号＝建议的学习顺序。')

# ---------- 三大信经（逐句） ----------
def creeds(base=''):
    def lines(k):
        out = []
        for para in CR[k]['text'].split('\n\n'):
            out += [x for x in para.split('\n') if x.strip()]
        return out
    col = {'ap': 'var(--blue)', 'ni': 'var(--gold)', 'at': 'var(--purple)'}
    its = []
    # 使徒信经 12 句、尼西亚信经 15 句：完整标题＝本站诵读版的 CCI 原文分句
    for code, data, stl, kwl, name in (('ap', D.AP, D.AP_ST, D.AP_KW, '使徒信经'), ('ni', D.NI, D.NI_ST, D.NI_KW, '尼西亚信经')):
        for i, (lab, ic) in enumerate(data, 1):
            its.append(dict(num=f'{"使" if code == "ap" else "尼"}{i}', lab=lab, ic=ic, part=code, col=col[code], st=stl[i - 1], kw=kwl[i - 1],
                            href=f'{base}#cr-{code}-{i}', full='', tip=''))
    for i, (lab, ic, a, b) in enumerate(D.AT, 1):
        its.append(dict(num=f'亚{a}' + (f'–{b}' if b != a else ''), lab=lab, ic=ic, part='at', col=col['at'], st=D.AT_ST[i - 1], kw=D.AT_KW[i - 1],
                        href=f'{base}#cr-at-{a}', full=D.AT_FULL[i - 1], tip=f'亚他那修信经 · {D.AT_FULL[i - 1]}'))
    return its, col
def creeds_map(base='', mid='creeds', page_lines=None):
    its, col = creeds(base)
    # 完整标题：逐字使用页面上的 CCI 分句（page_lines 由 inject 从 creeds 页读入）
    for it in its:
        if it['part'] in ('ap', 'ni'):
            k = int(it['num'][1:]); t = page_lines[it['part']][k - 1]
            it['full'] = t; it['tip'] = ('使徒信经' if it['part'] == 'ap' else '尼西亚信经') + f' 第 {k} 句 · {t}'
    pg = [('ap', '使徒信经', '12 句', col['ap']), ('ni', '尼西亚信经', '15 句', col['ni']), ('at', '亚他那修信经', '42 句 · 11 组', col['at'])]
    pane = five(its, pg, D.CR_STORY, D.CR_KW)
    return mmap(mid, its, [('使徒信经', col['ap']), ('尼西亚信经', col['ni']), ('亚他那修信经', col['at'])], [('3', '篇信经'), ('69', '句'), ('38', '格'), ('5', '段信仰脉络')], pane,
                ['一屏图块', '完整标题', '三经结构', '信仰脉络', '关键词谱'], size='m',
                note=STD_NOTE + ' 三大信经：完整标题模式中使徒信经、尼西亚信经各句逐字取自 CCI《赞美手册》中文版（与本站诵读版同一分句）；亚他那修信经按 11 组列出句号范围。点图块跳到诵读版中的该句。')

# ---------- 三项联合信条 ----------
def _cites():
    W = json.load(open(os.path.join(ROOT, 'wref.json')))
    c = Counter()
    for k, es in W.items():
        for kind, num, fn, ref in es: c[(kind, str(num))] += 1
    return c
def hc_map(local=True, cited=None):
    cited = cited or Counter()
    lds = HC['lordsdays']
    pc = {'总纲': 'var(--gold)', '困苦': 'var(--red)', '拯救': 'var(--blue)', '感恩': 'var(--green)'}
    its = []
    for ld in lds:
        n = ld['number']; qs = [q['q'] for q in ld['questions']]
        t, part, mn, _ = SIS.HC52[n]
        cnt = sum(cited[('HC', str(q))] for q in qs)
        qr = f'第 {qs[0]} 问' if len(qs) == 1 else f'第 {qs[0]}–{qs[-1]} 问'
        href = (f'#cf-hc{n}' if local else f'confessions.html#cf-hc{n}') if cnt else ld['url']
        its.append(dict(num=n, lab=SIS.HC_SHORT[n], ic=SIS.HC_EMO[n], part=part, col=pc[part], kw=part, mn=mn, href=href, badge=cnt, dim=not cnt,
                        full=f'{ld["title"]} · {qr} · {t}', tip=f'{ld["title"]}（CCI）· {qr} · {t}' + (f' · 五卷书引用 {cnt} 处' if cnt else ' · 未引五卷书，点开 CCI 原文')))
    for name, cap, lo, hi, col in SIS.HC_STORY:
        for it in its[lo - 1:hi]: it['st'] = name
    pg = [('总纲', '总纲', '唯一的安慰 · 主日 1', pc['总纲']), ('困苦', '困苦', '认识罪与愁苦 · 主日 2–4', pc['困苦']),
          ('拯救', '拯救', '信经与圣礼 · 主日 5–31', pc['拯救']), ('感恩', '感恩', '十诫与主祷文 · 主日 32–52', pc['感恩'])]
    sg = [(name, name, cap + (f' · 主日 {lo}' if lo == hi else f' · 主日 {lo}–{hi}'), col.replace('#c9a227', pc['总纲']).replace('#c45c5c', pc['困苦']).replace('#5b8def', pc['拯救']).replace('#3fa07a', pc['感恩']))
          for name, cap, lo, hi, col in SIS.HC_STORY]
    pane = five(its, pg, sg, [(k, k, c) for k, c in pc.items()], kwtxt=lambda x: x['mn'])
    tot = sum(x['badge'] for x in its)
    return mmap('hc', its, [(k, c) for k, c in pc.items()], [('129', '问'), ('52', '主日'), (str(tot), '处引五卷书'), ('3', '部分')], pane,
                ['一屏图块', '完整标题', '三部结构', '圣约脉络', '关键词谱'], size='l',
                note=STD_NOTE + ' 海德堡 52 主日：「主日N」与问号取自 CCI；短标题、主题标题、口诀沿用本站姊妹站《三项联合信条》的学习标题（同一作者），不是 CCI 原文。'
                     '×N＝该主日的脚注引用五卷诗歌智慧书的次数；灰色图块＝没有引用，点开到 CCI 原文。')
def bc_map(local=True, cited=None):
    cited = cited or Counter()
    gc = {}
    for g, name, col, lo, hi, _ in SIS.BC_GROUPS:
        for n in range(lo, hi + 1): gc[n] = (g, name, col)
    its = []
    for a in BC['articles']:
        n = a['number']; cnt = cited[('BC', str(n))]
        href = (f'#cf-bc{n}' if local else f'confessions.html#cf-bc{n}') if cnt else a['url']
        its.append(dict(num=n, lab=SIS.BC_SHORT[n], ic=SIS.BC_EMO[n], part=gc[n][0], col=gc[n][2], kw=gc[n][0], mn=SIS.BC37[n][1], href=href, badge=cnt, dim=not cnt,
                        full=a['title'], tip=a['title'] + '（CCI）' + (f' · 五卷书引用 {cnt} 处' if cnt else ' · 未引五卷书，点开 CCI 原文')))
    for name, lo, hi in SIS.BC_STORY:
        for it in its[lo - 1:hi]: it['st'] = name
    pg = [(g, name, f'第 {lo}–{hi} 条', col) for g, name, col, lo, hi, _ in SIS.BC_GROUPS]
    sg = [(name, name, f'第 {lo}–{hi} 条', gc[lo][2]) for name, lo, hi in SIS.BC_STORY]
    pane = five(its, pg, sg, [(g, name, col) for g, name, col, *_ in SIS.BC_GROUPS], kwtxt=lambda x: x['mn'])
    tot = sum(x['badge'] for x in its)
    return mmap('bc', its, [(name, col) for _, name, col, *_ in SIS.BC_GROUPS], [('37', '条'), ('7', '组'), (str(tot), '处引五卷书')], pane,
                ['一屏图块', '完整标题', '七组结构', '教义脉络', '关键词谱'], size='m',
                note=STD_NOTE + ' 比利时信条：完整标题模式的条目标题逐字取自 CCI；短标题、分组与口诀沿用本站姊妹站的学习标题（不是 CCI 原文）。')
def cd_map(local=True, cited=None):
    cited = cited or Counter()
    its = []; idx = {}
    for h, hd in enumerate(CD['heads']):
        arts = [a for a in hd['articles'] if a['title'] != '错谬反驳']
        for i, a in enumerate(arts, 1):
            assert a['number'] == i, (h, i)
            key = f'{h}-{i}'; cnt = cited[('CD', key)]
            href = (f'#cf-cd{key}' if local else f'confessions.html#cf-cd{key}') if cnt else a['url']
            it = dict(num=f'{["一", "二", "三四", "五"][h]}·{i}', lab=D.CD_SHORT[h][i - 1], ic=D.CD_EMO[h][i - 1], part=f'h{h}', col=D.CD_HEAD[h][2], href=href,
                      badge=cnt, dim=not cnt, full=f'{hd["title"].split(" ")[0]} · {a["title"]}', tip=f'{hd["title"]} · {a["title"]}（CCI）')
            its.append(it); idx[(h, i)] = it
    for k, name, desc, col, keys in D.CD_STORY:
        for kk in keys: idx[kk]['st'] = k
    for k, name, col, keys in D.CD_KW:
        for kk in keys: idx[kk]['kw'] = k
    pg = [(f'h{h}', f'{a} · {b}', CD['heads'][h]['title'].split(' ', 1)[1], c) for h, (a, b, c) in enumerate(D.CD_HEAD)]
    sg = [(k, name, desc, col) for k, name, desc, col, _ in D.CD_STORY]
    pane = five(its, pg, sg, [(k, name, col) for k, name, col, _ in D.CD_KW])
    tot = sum(x['badge'] for x in its)
    return mmap('cd', its, [(f'{a}·{b}', c) for a, b, c in D.CD_HEAD], [('4', '项教义'), ('59', '条'), (str(tot), '处引五卷书')], pane,
                ['一屏图块', '完整标题', '四项结构', '教义脉络', '关键词谱'], size='l',
                note=STD_NOTE + ' 多特信经：第三、四项合为一项；完整标题模式的项名与条目标题逐字取自 CCI，不含各项末尾的「错谬反驳」。'
                     '「教义脉络」用后世的 TULIP 记忆法分组（不是多特信经原有的分法）。')

# ---------- 诗篇读本：家庭灵修 53 周 · 爱上诗篇 52 单元 ----------
def _psa():
    return {int(r[0]): r for r in rows(D.PSA)}
def weeks(base=''):
    idx = json.load(open(os.path.join(ROOT, 'data', 'devotional_index.json')))
    ps = _psa(); bk = lambda p: next(i for i, (_, a, b, _, _) in enumerate(D.PSA_PARTS) if a <= p <= b)
    APX = {'a1': ('附录一 · 基督', 'var(--pink)', '✝️'), 'a2': ('附录二 · 节令', 'var(--teal)', '📅'), 'a3': ('附录三 · 圣餐', 'var(--orange)', '🍞')}
    its = []
    for w in range(1, 54):
        days = list(range(7 * w - 6, min(7 * w, 366) + 1)); es = [idx[d - 1] for d in days]
        pl = [int(x['ps']) if x['sec'] == 'main' else int(x['kv'][0]) for x in es]
        first = es[0]
        if first['sec'] == 'main':
            mains = [int(x['ps']) for x in es if x['sec'] == 'main']
            lab = f'诗{mains[0]}' + (f'–{mains[-1]}' if mains[-1] != mains[0] else '')
            b = bk(mains[0]); part = f'b{b + 1}'; col = D.PSA_PARTS[b][3]; ic = ps[mains[0]][2]
            pname = D.PSA_PARTS[b][0]
        else:
            pname, col, ic = APX[first['sec']]; part = first['sec']; lab = pname.split(' · ')[1]
        apx = sorted({x['sec'] for x in es if x['sec'] != 'main'})
        full = f'第 {days[0]}–{days[-1]} 天 · ' + '、'.join(sorted({f'诗{p}' for p in pl}, key=lambda s: int(s[1:]))[:8]) + ('……' if len(set(pl)) > 8 else '')
        st = Counter(ps[p][4] for p in pl).most_common(1)[0][0]
        kw = Counter(ps[p][3] for p in pl).most_common(1)[0][0]
        its.append(dict(num=w, lab=lab, ic=ic, part=part, col=col, st=st, kw=kw, href=f'{base}#day-{days[0]}', full=full,
                        tip=f'第 {w} 周 · {full}' + (' · 含' + '、'.join(APX[a][0] for a in apx) if apx and first['sec'] == 'main' else '')))
    pg = [(f'b{i + 1}', p[0], f'诗篇 {p[1]}–{p[2]}', p[3]) for i, p in enumerate(D.PSA_PARTS)] + [(k, v[0], '', v[1]) for k, v in APX.items()]
    pane = five(its, pg, D.PSA_STORY, D.PSA_GEN)
    return mmap('weeks', its, [(p[0], p[3]) for p in D.PSA_PARTS] + [('附录', 'var(--pink)')], [('53', '周'), ('366', '天'), ('150', '篇'), ('3', '个附录')], pane,
                ['一屏图块', '完整标题', '五卷 · 附录', '圣约脉络', '体裁谱'], size='l',
                note=STD_NOTE + ' 家庭灵修 53 周：第 N 周＝第 7N−6 至 7N 天（第 53 周只有 365–366 两天）；图块显示该周第一天所在的诗篇范围或附录；'
                     '脉络与体裁取该周各篇的多数类。点图块跳到该周第一天。')
LOVE_IC = {'front': '📣', 'c1': '✨', 'c2': '🌊', 'c3': '🧗', 'c4': '🔁', 'c5': '🗣️', 'c6': '🎶', 'c7': '🏛️', 'c8': '🧭',
           'b1': '👑', 'b2': '🏰', 'b3': '⚡', 'b4': '🕊️', 'b5': '🎉', 'c44': '🎆', 'post': '📚', 'bio': '👤'}
LOVE_LAB = {'front': '推荐语', 'c1': '诗篇魅力', 'c2': '诗篇114', 'c3': '诗篇难点', 'c4': '循环主题', 'c5': '说话者', 'c6': '诗歌形态', 'c7': '大结构', 'c8': '十个问题',
            'b1': '卷一·信', 'b2': '卷二·委', 'b3': '卷三·危', 'b4': '卷四·慰', 'b5': '卷五·庆', 'c44': '最后五篇', 'post': '后记', 'bio': '作者简介'}
def love(local_ids=None):
    import p_psalms_love_read as L
    import viz_love as VL
    U, T = L.U, L.T
    po = L.part_of_key([x['key'] for x in U])
    ps = _psa(); its = []
    for i, x in enumerate(U, 1):
        k = x['key']; part = po[k]
        if k[0] == 'p' and k[1:].isdigit():
            n = int(k[1:]); lab, ic, st, kw = ps[n][1], ps[n][2], ps[n][4], ps[n][3]
            num = f'诗{n}'
        else:
            lab, ic = LOVE_LAB[k], LOVE_IC[k]; st = kw = 'guide'; num = str(i)
        href = f'psalms-love-read.html#r-{k}'
        if local_ids is not None:
            cand = {'c': lambda: f'l-i{k[1:]}', 'b': lambda: f'l-{k}'}.get(k[0])
            lid = None
            if k[0] == 'c' and k[1:].isdigit() and int(k[1:]) <= 8: lid = f'l-i{k[1:]}'
            elif k in ('b1', 'b2', 'b3', 'b4', 'b5'): lid = f'l-{k}'
            elif k == 'c44' or (k[0] == 'p' and k[1:].isdigit() and int(k[1:]) >= 146): lid = 'l-final'
            elif k[0] == 'p' and k[1:].isdigit():
                n = int(k[1:]); b = next(j for j, p in enumerate(D.PSA_PARTS) if p[1] <= n <= p[2]); lid = f'l-b{b + 1}-{n}'
            if lid and lid in local_ids: href = '#' + lid
        elif True: href = f'#r-{k}'
        its.append(dict(num=num, lab=lab, ic=ic, part=part, col=VL.PCOL[part], st=st, kw=kw, href=href, full=T[k][0], tip=f'{x["num"]} · {x["title"]} · {T[k][0]}'))
    pg = [(p, VL.PNAME[p], '', VL.PCOL[p]) for p in ('intro', 'b1', 'b2', 'b3', 'b4', 'b5', 'final', 'back')]
    sg = [('guide', '导论与后记', '怎样读诗篇', 'var(--pink)')] + D.PSA_STORY
    kg = [('guide', '导论与后记', 'var(--pink)')] + D.PSA_GEN
    pane = five(its, pg, sg, kg)
    return mmap('love', its, [(VL.PNAME[p], VL.PCOL[p]) for p in ('intro', 'b1', 'b2', 'b3', 'b4', 'b5', 'final', 'back')], [('52', '单元'), ('8', '章导论'), ('35', '篇细读'), ('5', '卷')], pane,
                ['一屏图块', '完整标题', '原书结构', '圣约脉络', '体裁谱'], size='l',
                note=STD_NOTE + ' 爱上诗篇 52 单元：顺序按原书目录；短标题与完整标题（一句核心）都是本站的概括，不是原书文字；诗篇单元的体裁与脉络用本站诗篇地图的分类。')

# ---------- 注入 ----------
def sec(sid, title, body):
    from shell import S
    return S(sid, '🗺️', title, body, 'mm-sec')
def picker(maps, pid):
    """多张地图：顶部一排选择钮，一次只显示一张。maps: (key, 名称, html)"""
    btn = ''.join(f'<button type="button" class="mm-pk{" on" if i == 0 else ""}" data-w="{k}" aria-pressed="{"true" if i == 0 else "false"}">{e(n)}</button>' for i, (k, n, _) in enumerate(maps))
    ws = ''.join(f'<div class="mm-w" data-w="{k}"{"" if i == 0 else " hidden"}>{h}</div>' for i, (k, n, h) in enumerate(maps))
    return f'<div class="mm-pick" id="mmpick-{pid}"><div class="mm-pks" role="group" aria-label="选择记忆地图">{btn}</div>{ws}</div>'
def _after(main, sid, html):
    i = main.find(f'<section id="{sid}"')
    assert i >= 0, sid
    j = main.find('</section>', i)
    # 跳过嵌套 section
    depth = main.count('<section', i + 1, j)
    while depth:
        k = j; j = main.find('</section>', j + 1); depth = depth - 1 + main.count('<section', k, j)
    return main[:j + 10] + html + main[j + 10:]
def _creed_lines(main):
    out = {}
    for code, cid in (('ap', 'cr-apostles'), ('ni', 'cr-nicene'), ('at', 'cr-athanasian')):
        i = main.find(f'id="{cid}"'); j = main.find('class="conf cci"', i)
        out[code] = [re.sub('<[^>]+>', '', p) for p in re.findall(r'<p>(.*?)</p>', main[i:j])]
    return out
CREED_LINES = None
def _add_creed_ids(main):
    def rep(m):
        cid = m.group(1); code = {'cr-apostles': 'ap', 'cr-nicene': 'ni', 'cr-athanasian': 'at'}[cid]
        seg = m.group(0); k = [0]
        def p(mm): k[0] += 1; return f'<p id="cr-{code}-{k[0]}">'
        return re.sub(r'<p>', p, seg)
    return re.sub(r'<div class="creed" id="(cr-apostles|cr-nicene|cr-athanasian)">.*?(?=<div class="conf cci">)', rep, main, flags=re.S)
def _add_conf_ids(main):
    seen = set(); bcn = {a['title']: a['number'] for a in BC['articles']}
    cdn = {}
    for h, hd in enumerate(CD['heads']):
        arts = [a for a in hd['articles'] if a['title'] != '错谬反驳']
        for i, a in enumerate(arts, 1): cdn[(hd['title'], a['title'])] = f'{h}-{i}'
    def rep(m):
        cls, head = m.group(1), m.group(2)
        if cls == 'hc':
            k = 'hc' + re.search(r'主日(\d+)', head).group(1)
        elif cls == 'bc':
            mm = re.search(r'📗 BC (.*?) <span', head)
            if not mm: return m.group(0)          # 简介里的 BC 4 原文框，不是引用
            k = f'bc{bcn[H.unescape(mm.group(1))]}'
        else:
            mm = re.search(r'📕 CD (.*?) · (.*?) <span', head)
            kk = mm and cdn.get((H.unescape(mm.group(1)), H.unescape(mm.group(2))))
            if not kk: return m.group(0)          # 「错谬反驳」中的引用不单列
            k = 'cd' + kk
        if k in seen: return m.group(0)
        seen.add(k); return m.group(0).replace(f'<div class="conf {cls}">', f'<div class="conf {cls}" id="cf-{k}">', 1)
    return re.sub(r'<div class="conf (hc|bc|cd)"><div class="conf-h">(.*?)</div>', rep, main, flags=re.S)
def _parts(pid):
    import shell
    pp = shell.PAGE_PARTS.get(pid)
    if not pp or 'mm' in pp[0][2]: return
    a = list(pp[0]); a[2] = tuple(a[2]) + ('mm',); pp = [tuple(a)] + list(pp[1:])
    shell.PAGE_PARTS[pid] = pp

def topics_map():
    its = [
        dict(num='1.1', lab='日内瓦诗篇', ic='⛪', part='wors', col='#3ddc97', st='grace', kw='wors', href='#t-w1', full='1562 年《日内瓦诗篇集》与欧陆改革宗教会秩序'),
        dict(num='1.2', lab='敬拜三节奏', ic='🎶', part='wors', col='#3ddc97', st='grace', kw='wors', href='#t-w2', full='罪（诗51/130）—救赎（诗22/110）—感恩（诗116/150）'),
        dict(num='1.3', lab='信条与祷告', ic='📜', part='wors', col='#3ddc97', st='grace', kw='conf', href='#t-w3', full='HC 116 祷告感恩 · WCF 21.5 以感恩的心吟唱诗篇'),
        dict(num='2.1', lab='忠心不偶像', ic='⚖️', part='voc', col='#f5b83d', st='walk', kw='voc', href='#t-v1', full='箴言的殷勤忠心 × 传道书拆毁成功偶像'),
        dict(num='2.2', lab='家庭与教养', ic='👨‍👩‍👧', part='voc', col='#f5b83d', st='walk', kw='voc', href='#t-v2', full='箴1:8；22:6；歌8:6–7 · HC 104 / HC 108–109'),
        dict(num='2.3', lab='工作与理财', ic='💼', part='voc', col='#f5b83d', st='walk', kw='voc', href='#t-v2', full='箴3:9；22:29；传5:10 · HC 110–111（第八诫）'),
        dict(num='2.4', lab='言语与公义', ic='💬', part='voc', col='#f5b83d', st='walk', kw='conf', href='#t-v2', full='箴12:18；15:1；18:21 · HC 112（第九诫）'),
        dict(num='3.1', lab='哀歌四步', ic='🕊️', part='lam', col='#b48cff', st='hope', kw='lam', href='#t-l1', full='呼求神 → 诚实倾诉 → 抓住应许 → 归回赞美（诗13；88）'),
        dict(num='3.2', lab='牧养对照', ic='🤝', part='lam', col='#b48cff', st='hope', kw='lam', href='#t-l2', full='拒绝机械报应论，先同哭倾听，指向天父护理'),
        dict(num='3.3', lab='唯一安慰', ic='🛡️', part='lam', col='#b48cff', st='hope', kw='conf', href='#t-l3', full='HC 1 唯一安慰 · HC 27–28 护理 · BC 13 护理与受限的恶'),
        dict(num='4.1', lab='专题翻卡', ic='🃏', part='mem', col='#5ab0ff', st='hope', kw='mem', href='#t-mem', full='6 张核心专题记忆翻卡'),
        dict(num='4.2', lab='10题自测', ic='📝', part='mem', col='#5ab0ff', st='hope', kw='mem', href='#t-mem', full='10 题专题自测＋错题重做'),
    ]
    pg = [('wors', '专题一：公共敬拜', '唱诗篇与三节奏', '#3ddc97'), ('voc', '专题二：日常呼召', '家庭·工作·理财·言语', '#f5b83d'),
          ('lam', '专题三：哀歌与牧养', '苦难神学与唯一安慰', '#b48cff'), ('mem', '速记与自测', '翻卡·10题自测', '#5ab0ff')]
    st = [('grace', '敬拜与恩典', '在圣约会众中唱诗篇', '#3ddc97'), ('walk', '感恩与圣召', '十诫与日常忠心', '#f5b83d'), ('hope', '苦难与盼望', '哀歌中的天父护理', '#b48cff')]
    kw = [('wors', '公共敬拜', '#3ddc97'), ('voc', '日常呼召', '#f5b83d'), ('lam', '哀歌牧养', '#b48cff'), ('conf', '信条依据', '#5ab0ff'), ('mem', '速记自测', '#ff7eb6')]
    pane = five(its, pg, st, kw)
    return mmap('topics', its, [('敬拜', '#3ddc97'), ('呼召', '#f5b83d'), ('哀歌', '#b48cff'), ('自测', '#5ab0ff')],
                [('3', '大专题'), ('12', '个要点'), ('7', '条信条'), ('10', '道自测')], pane,
                ['一屏图块', '完整标题', '三大专题', '救赎脉络', '主题谱'], size='s',
                note=STD_NOTE + ' 专题深读地图：点任意图块直达对应小节。')

def inject(pid, main):
    global CREED_LINES
    B = dict(job=('j', job, '约伯记 42 章'), psalms=('p', psalms, '诗篇 150 篇'), proverbs=('r', proverbs, '箴言 31 章'), eccl=('e', eccl, '传道书 12 章'), song=('s', song, '雅歌 8 章'))
    if pid in B:
        p, fn, t = B[pid]; _parts(pid)
        main = _after(main, f'{p}-core', sec(f'{p}-mm', f'图标记忆地图 · {t}', fn()))
    elif pid == 'index':
        _parts(pid); main = _after(main, 'b-core', sec('b-mm', '图标记忆地图 · 五卷 26 段', bible()))
    elif pid == 'guide':
        main = _after(main, 'i-five', sec('i-mm', '图标记忆地图 · 全站 17 页', nav()))
    elif pid == 'topics':
        _parts(pid); main = _after(main, 't-wors', sec('t-mm', '图标记忆地图 · 三大专题', topics_map()))
    elif pid == 'creeds':
        CREED_LINES = _creed_lines(main); main = _add_creed_ids(main)
        main = _after(main, 'c-how', sec('c-mm', '图标记忆地图 · 三大信经 38 格', creeds_map('', 'creeds', CREED_LINES)))
    elif pid == 'compare':
        _parts(pid); main = _after(main, 'x-over', sec('x-mm', '图标记忆地图 · 三大信经 38 格', creeds_map('creeds.html', 'creeds-x', _cl())))
    elif pid == 'confessions':
        main = _add_conf_ids(main); c = _cites()
        main = _after(main, 'f-intro', sec('f-mm', '图标记忆地图 · 三项联合信条', picker([('hc', '海德堡 52 主日', hc_map(True, c)), ('bc', '比利时信条 37 条', bc_map(True, c)), ('cd', '多特信经 59 条', cd_map(True, c))], pid)))
    elif pid == 'psalms-love':
        _parts(pid); ids = set(re.findall(r'id="([^"]+)"', main))
        main = _after(main, 'l-core', sec('l-mm', '图标记忆地图 · 爱上诗篇 52 单元', love(ids)))
    elif pid == 'psalms-love-read':
        _parts(pid); main = _after(main, 'r-note', sec('r-mm', '图标记忆地图 · 爱上诗篇 52 单元', love()))
    elif pid == 'psalms-devotional':
        _parts(pid); main = _after(main, 'd-core', sec('d-mm', '图标记忆地图 · 家庭灵修 53 周', weeks('psalms-devotional-read.html')))
    elif pid == 'psalms-devotional-read':
        main = _after(main, 'dr-note', sec('dr-mm', '图标记忆地图 · 53 周 · 150 篇', picker([('wk', '53 周', weeks('')), ('ps', '150 篇', psalms(lambda n: f'#dr-p{n}'))], pid)))
    elif pid == 'memory':
        c = _cites()
        maps = [('bible', '五卷总图', bible()), ('job', '约伯记', job()), ('psalms', '诗篇', psalms()), ('proverbs', '箴言', proverbs()), ('eccl', '传道书', eccl()),
                ('song', '雅歌', song()), ('love', '爱上诗篇', love(set())), ('weeks', '家庭灵修', weeks('psalms-devotional-read.html')),
                ('creeds', '三大信经', creeds_map('creeds.html', 'creeds-m', _cl())), ('hc', '海德堡', hc_map(False, c)), ('bc', '比利时', bc_map(False, c)), ('cd', '多特', cd_map(False, c)),
                ('topics', '专题深读', topics_map()), ('nav', '全站导航', nav())]
        # 速记中心里的地图 id 与各页不同，避免重复 id
        maps = [(k, n, h.replace('id="mm-', 'id="mmm-').replace('aria-controls="mm-', 'aria-controls="mmm-').replace('aria-labelledby="mm-', 'aria-labelledby="mmm-')) for k, n, h in maps]
        main = _after(main, 'm-table', sec('m-mm', '图标记忆地图 · 全部 14 张', picker(maps, pid)))
    return main
def _cl():
    global CREED_LINES
    if CREED_LINES is None:
        import p_creeds
        _, m = p_creeds.build(); CREED_LINES = _creed_lines(m)
    return CREED_LINES
