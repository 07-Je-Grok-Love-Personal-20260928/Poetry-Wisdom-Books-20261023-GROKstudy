"""Build-time Scripture reference detection → <span class="sref" data-r="书|章|节">…</span>.
RCUV text is NOT bundled; the browser fetches it on demand from bible.fhl.net."""
import re

# (FHL simplified abbr, FHL traditional abbr, chapters, full names, extra abbrs)
BOOKS = [
 ('创','創',50,['创世记','创世纪'],[]), ('出','出',40,['出埃及记'],[]), ('利','利',27,['利未记'],[]),
 ('民','民',36,['民数记'],[]), ('申','申',34,['申命记'],[]), ('书','書',24,['约书亚记'],[]),
 ('士','士',21,['士师记'],[]), ('得','得',4,['路得记'],[]), ('撒上','撒上',31,['撒母耳记上'],[]),
 ('撒下','撒下',24,['撒母耳记下'],[]), ('王上','王上',22,['列王纪上','列王记上'],[]), ('王下','王下',25,['列王纪下','列王记下'],[]),
 ('代上','代上',29,['历代志上'],[]), ('代下','代下',36,['历代志下'],[]), ('拉','拉',10,['以斯拉记'],[]),
 ('尼','尼',13,['尼希米记'],[]), ('斯','斯',10,['以斯帖记'],[]), ('伯','伯',42,['约伯记'],[]),
 ('诗','詩',150,['诗篇'],[]), ('箴','箴',31,['箴言'],[]), ('传','傳',12,['传道书'],[]),
 ('歌','歌',8,['雅歌'],[]), ('赛','賽',66,['以赛亚书'],[]), ('耶','耶',52,['耶利米书'],[]),
 ('哀','哀',5,['耶利米哀歌','哀歌'],[]), ('结','結',48,['以西结书'],[]), ('但','但',12,['但以理书'],[]),
 ('何','何',14,['何西阿书'],[]), ('珥','珥',3,['约珥书'],[]), ('摩','摩',9,['阿摩司书'],[]),
 ('俄','俄',1,['俄巴底亚书'],[]), ('拿','拿',4,['约拿书'],[]), ('弥','彌',7,['弥迦书'],[]),
 ('鸿','鴻',3,['那鸿书'],[]), ('哈','哈',3,['哈巴谷书'],[]), ('番','番',3,['西番雅书'],[]),
 ('该','該',2,['哈该书'],[]), ('亚','亞',14,['撒迦利亚书'],[]), ('玛','瑪',4,['玛拉基书'],[]),
 ('太','太',28,['马太福音'],[]), ('可','可',16,['马可福音'],[]), ('路','路',24,['路加福音'],[]),
 ('约','約',21,['约翰福音'],[]), ('徒','徒',28,['使徒行传'],[]), ('罗','羅',16,['罗马书'],[]),
 ('林前','林前',16,['哥林多前书'],[]), ('林后','林後',13,['哥林多后书'],[]), ('加','加',6,['加拉太书'],[]),
 ('弗','弗',6,['以弗所书'],[]), ('腓','腓',4,['腓立比书'],[]), ('西','西',4,['歌罗西书'],[]),
 ('帖前','帖前',5,['帖撒罗尼迦前书'],[]), ('帖后','帖後',3,['帖撒罗尼迦后书'],[]), ('提前','提前',6,['提摩太前书'],[]),
 ('提后','提後',4,['提摩太后书'],[]), ('多','多',3,['提多书'],[]), ('门','門',1,['腓利门书'],[]),
 ('来','來',13,['希伯来书'],[]), ('雅','雅',5,['雅各书'],[]), ('彼前','彼前',5,['彼得前书'],[]),
 ('彼后','彼後',3,['彼得后书'],[]), ('约一','約一',5,['约翰一书','约翰壹书'],['约壹']), ('约二','約二',1,['约翰二书','约翰贰书'],['约贰']),
 ('约三','約三',1,['约翰三书','约翰叁书'],['约叁']), ('犹','猶',1,['犹大书'],[]), ('启','啟',22,['启示录'],[]),
]
NAME = {}          # surface form -> (abbr, kind)  kind: F full, A multi-char abbr, S single-char abbr
CHAPS = {}; TRAD = {}
for ab, tr, ch, full, extra in BOOKS:
    CHAPS[ab] = ch; TRAD[ab] = tr
    for f in full: NAME[f] = (ab, 'F')
    for a in [ab] + extra: NAME.setdefault(a, (ab, 'A' if len(a) > 1 else 'S'))
# single-char abbrs that may stand without a colon (chapter-only), i.e. the five books
LOOSE = set('诗伯箴传歌')
# words in which a single-char abbreviation is not a book name
BADPRE = {'歌': '诗唱颂赞凯挽民儿情恋哀雅', '诗': '写作首吟', '约': '大契婚盟立旧新守', '可': '不许即认',
          '来': '后未从起出过上下回将本原带', '出': '演支杰', '书': '读念全本此该诸', '路': '道走公一',
          '多': '许很更太最好', '何': '如任为几奈', '亚': '东西南', '加': '增更追附参',
          '西': '东', '但': '不非', '民': '人选公国', '拿': '捉', '番': '一几轮', '哈': '笑', '门': '入出'}
_names = sorted(NAME, key=len, reverse=True)
DASH = r'[-–—~～]'
V = r'\d{1,3}[a-c上下]?'
VLIST = rf'{V}(?:\s?{DASH}\s?{V}(?![\d:：]))?(?:[,，、]\s?{V}(?![\d:：])(?:\s?{DASH}\s?{V}(?![\d:：]))?)*'
CV = lambda k: rf'(?P<{k}ch>\d{{1,3}})\s?[:：]\s?(?P<{k}v>{VLIST})(?:\s?{DASH}\s?(?P<{k}c2>\d{{1,3}})[:：]\d{{1,3}})?'
RX = re.compile(rf'(?P<b>{"|".join(map(re.escape, _names))})(?P<sp>\s?)(?:第\s?)?'
                rf'(?:{CV('m')}|(?P<c>\d{{1,3}})(?:\s?(?P<cd>{DASH})\s?(?P<c2>\d{{1,3}}))?(?P<pian>\s?[篇章])?)')
CONT = re.compile(rf'(?P<sep>\s?[；;]\s?|\s?[,，、]\s?)(?:{CV('n')})')
STOP_AFTER = re.compile(r'\s?(?:年|月|日|世纪|万|千|百|岁|个|位|次|卷|首|节|%|km|公里|米|倍|天|人|种|条|项|点|处)')

def _norm(v):
    v = re.sub(DASH, '-', v); v = re.sub(r'\s', '', v)
    v = re.sub(r'[a-c上下]', '', v); return v.replace('，', ',').replace('、', ',')

def _span(text, ab, ch, sec):
    return f'<span class="sref" role="button" tabindex="0" aria-expanded="false" aria-haspopup="dialog" data-r="{ab}|{ch}|{sec}">{text}</span>'

def tag_text(t):
    out = []; i = 0
    for m in RX.finditer(t):
        if m.start() < i: continue
        b = m.group('b'); ab, kind = NAME[b]
        pre = t[m.start() - 1] if m.start() else ''
        if kind == 'S' and pre and pre in BADPRE.get(b, ''): continue
        if not m.group('mch') and kind != 'F' and m.group('sp'): continue  # chapter-only space only for full names
        if m.group('mch'):                                   # chapter:verse
            ch = int(m.group('mch')); sec = _norm(m.group('mv'))
            if m.group('mc2'): sec = sec.split(',')[0].split('-')[0] + '-'     # crosses chapters: first chapter onwards
        else:
            ch = int(m.group('c'))
            if kind == 'S' and b not in LOOSE: continue
            if m.group('cd') and int(m.group('c2')) - ch > 4: continue     # structural ranges (诗42–72) are not refs
            if STOP_AFTER.match(t, m.end()) and not m.group('pian'): continue
            if m.group('cd') and int(m.group('c2')) <= ch: continue
            sec = ''
        if not 1 <= ch <= CHAPS[ab]: continue
        if t[m.end():m.end()+1].isdigit(): continue
        out.append(t[i:m.start()]); out.append(_span(m.group(0), ab, ch, sec)); i = m.end()
        # continuations “；45:6”, “、11:3”
        while True:
            c = CONT.match(t, i)
            if not c or not 1 <= int(c.group('nch')) <= CHAPS[ab] or t[c.end():c.end()+1].isdigit(): break
            sec2 = _norm(c.group('nv'))
            if c.group('nc2'): sec2 = sec2.split(',')[0].split('-')[0] + '-'
            out.append(c.group('sep')); out.append(_span(c.group(0)[len(c.group('sep')):], ab, int(c.group('nch')), sec2)); i = c.end()
    out.append(t[i:]); return ''.join(out)

SKIP = {'a', 'script', 'style', 'svg', 'template', 'title', 'summary', 'button', 'textarea', 'code', 'select', 'option', 'label', 'nav', 'head'}
TOK = re.compile(r'(<!--.*?-->|<[^>]+>)', re.S)
def tag_html(html):
    parts = TOK.split(html); stack = []; out = []
    for p in parts:
        if not p: continue
        if p[0] == '<':
            m = re.match(r'<(/?)([a-zA-Z][\w-]*)', p)
            if m:
                name = m.group(2).lower()
                if name in SKIP and not p.endswith('/>'):
                    if m.group(1):
                        if name in stack:
                            while stack and stack.pop() != name: pass
                    else: stack.append(name)
                elif 'class="sref' in p or 'class="vref-skip' in p: stack.append('span')
                elif m.group(1) and name == 'span' and stack and stack[-1] == 'span': stack.pop()
            out.append(p)
        elif stack or not re.search(r'\d', p): out.append(p)
        else: out.append(tag_text(p))
    return ''.join(out)

if __name__ == '__main__':
    for s in ['（诗23:1-3；45:6、7）', '伯38–41', '约前970年', '约 1000 年', '诗篇第 23 篇', '林前1:24、30', '西2:3', '约壹4:8',
              '来1:8-9', '撒下15–16', '诗42–72', '传12:13-14', '诗119篇', '约伯记 42:5–6', '唱歌3首', '诗1 与诗2', '创1:1–2:3', '可12:36', '多2倍', '箴1:7，9:10', '主日 26', 'HC 26–28']:
        print(s, '→', tag_text(s))
