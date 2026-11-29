/* v5.0.0 · 经文弹出卡（和合本修订版，点击时向 bible.fhl.net 取文；不在本站存储）+ 页脚「来源与说明」 */
(function () {
  'use strict';
  var B = {"创":["创世记","創"],"出":["出埃及记","出"],"利":["利未记","利"],"民":["民数记","民"],"申":["申命记","申"],"书":["约书亚记","書"],"士":["士师记","士"],"得":["路得记","得"],"撒上":["撒母耳记上","撒上"],"撒下":["撒母耳记下","撒下"],"王上":["列王纪上","王上"],"王下":["列王纪下","王下"],"代上":["历代志上","代上"],"代下":["历代志下","代下"],"拉":["以斯拉记","拉"],"尼":["尼希米记","尼"],"斯":["以斯帖记","斯"],"伯":["约伯记","伯"],"诗":["诗篇","詩"],"箴":["箴言","箴"],"传":["传道书","傳"],"歌":["雅歌","歌"],"赛":["以赛亚书","賽"],"耶":["耶利米书","耶"],"哀":["耶利米哀歌","哀"],"结":["以西结书","結"],"但":["但以理书","但"],"何":["何西阿书","何"],"珥":["约珥书","珥"],"摩":["阿摩司书","摩"],"俄":["俄巴底亚书","俄"],"拿":["约拿书","拿"],"弥":["弥迦书","彌"],"鸿":["那鸿书","鴻"],"哈":["哈巴谷书","哈"],"番":["西番雅书","番"],"该":["哈该书","該"],"亚":["撒迦利亚书","亞"],"玛":["玛拉基书","瑪"],"太":["马太福音","太"],"可":["马可福音","可"],"路":["路加福音","路"],"约":["约翰福音","約"],"徒":["使徒行传","徒"],"罗":["罗马书","羅"],"林前":["哥林多前书","林前"],"林后":["哥林多后书","林後"],"加":["加拉太书","加"],"弗":["以弗所书","弗"],"腓":["腓立比书","腓"],"西":["歌罗西书","西"],"帖前":["帖撒罗尼迦前书","帖前"],"帖后":["帖撒罗尼迦后书","帖後"],"提前":["提摩太前书","提前"],"提后":["提摩太后书","提後"],"多":["提多书","多"],"门":["腓利门书","門"],"来":["希伯来书","來"],"雅":["雅各书","雅"],"彼前":["彼得前书","彼前"],"彼后":["彼得后书","彼後"],"约一":["约翰一书","約一"],"约二":["约翰二书","約二"],"约三":["约翰三书","約三"],"犹":["犹大书","猶"],"启":["启示录","啟"]};
  var API = 'https://bible.fhl.net/json/qb.php', READ = 'https://bible.fhl.net/new/read.php';
  var mem = {}, pop, scrim, cur = null, raf = 0, fbData = null;
  var mq = window.matchMedia('(max-width: 640px)');
  function el(t, c, h) { var e = document.createElement(t); if (c) e.className = c; if (h != null) e.innerHTML = h; return e; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function parse(r) { var a = r.split('|'); return { b: a[0], c: +a[1], s: a[2] || '' }; }
  function label(p, txt) { return (B[p.b] ? B[p.b][0] : p.b) + ' ' + p.c + (p.s ? ':' + p.s.replace(/-$/, ' 起').replace(/,/g, '、') : '') ; }
  function chapUrl(p) { return READ + '?VERSION1=rcuv&strongflag=-1&TABFLAG=1&chineses=' + encodeURIComponent(B[p.b] ? B[p.b][1] : p.b) + '&chap=' + p.c; }
  function want(p) {            // set of verse numbers or null = all / {from:n}
    if (!p.s) return null;
    if (/-$/.test(p.s)) return { from: parseInt(p.s, 10) };
    var set = {}; p.s.split(',').forEach(function (x) { var m = x.split('-'); var a = +m[0], b = +(m[1] || m[0]); for (var i = a; i <= b && i < a + 200; i++) set[i] = 1; });
    return set;
  }
  function keep(w, v) { return !w || (w.from ? v >= w.from : w[v]); }
  function clean(t) {
    var sup = '';
    var i = t.indexOf('</b>'); if (i >= 0) { sup = t.slice(0, i).replace(/<[^>]+>/g, ''); t = t.slice(i + 4); }
    t = t.replace(/<h2>[\s\S]*?<\/h2>/g, '').replace(/[(（]\s*\[\s*\d+\.\d+\s*\][^)）]*[)）]/g, '').replace(/（#[^）]*?\|）/g, '')
      .replace(/<\/?u>/g, '').replace(/\n/g, '').replace(/(<br\s*\/?>\s*)+$/g, '').replace(/^(\s*<br\s*\/?>)+/g, '')
      .replace(/(<br\s*\/?>\s*){2,}/g, '<br>').replace(/<(?!br\s*\/?>)[^>]+>/g, '').replace(/裏/g, '里');
    return { sup: sup.replace(/裏/g, '里'), t: t.trim() };
  }
  function get(url, ms) {
    var ctl = window.AbortController ? new AbortController() : null, tm = setTimeout(function () { ctl && ctl.abort(); }, ms);
    return fetch(url, { signal: ctl && ctl.signal, mode: 'cors', credentials: 'omit' }).then(function (r) { clearTimeout(tm); if (!r.ok) throw r.status; return r.json(); });
  }
  function fhl(p, ver) {
    var exact = p.s && !/-$/.test(p.s);
    var url = API + '?chineses=' + encodeURIComponent(p.b) + '&chap=' + p.c + (exact ? '&sec=' + encodeURIComponent(p.s) : '') + '&version=' + ver + '&gb=1&strong=0';
    return get(url, 7000).then(function (d) {
      if (!d || d.status !== 'success' || !d.record || !d.record.length) throw 'empty';
      var w = want(p), vs = [];
      d.record.forEach(function (r) { if (+r.chap === p.c && keep(w, +r.sec)) { var c = clean(r.bible_text || ''); if (c.t || c.sup) vs.push({ v: +r.sec, t: c.t, sup: c.sup }); } });
      if (!vs.length) throw 'empty';
      return { ver: ver === 'rcuv' ? '和合本修订版' : '和合本', code: ver, vs: vs };
    });
  }
  function local(p) {         // 本站随附的 1919 和合本（公版）子集，仅在线取文失败时使用
    var load = fbData ? Promise.resolve(fbData) : get(document.querySelector('script[src*="v5.js"]').src.replace(/v5\.js.*$/, 'cuv-fb.json'), 8000).then(function (d) { return (fbData = d); });
    return load.then(function (d) {
      var ch = d[p.b] && d[p.b][p.c]; if (!ch) throw 'nolocal';
      var w = want(p), vs = [];
      Object.keys(ch).map(Number).sort(function (a, b) { return a - b; }).forEach(function (v) { if (keep(w, v)) vs.push({ v: v, t: esc(ch[v]) }); });
      if (!vs.length) throw 'nolocal';
      return { ver: '和合本', code: 'cuv-local', vs: vs };
    });
  }
  function load(r) {
    if (mem[r]) return Promise.resolve(mem[r]);
    try { var s = sessionStorage.getItem('pwv:' + r); if (s) return Promise.resolve(mem[r] = JSON.parse(s)); } catch (e) {}
    var p = parse(r);
    return fhl(p, 'rcuv').catch(function () { return fhl(p, 'unv'); }).catch(function () { return local(p); }).then(function (res) {
      mem[r] = res; try { sessionStorage.setItem('pwv:' + r, JSON.stringify(res)); } catch (e) {} return res;
    });
  }
  function build() {
    pop = el('div', 'vpop'); pop.id = 'vpop'; pop.setAttribute('role', 'dialog'); pop.setAttribute('aria-modal', 'false'); pop.tabIndex = -1; pop.hidden = true;
    pop.innerHTML = '<i class="vp-arrow" aria-hidden="true"></i><div class="vp-h"><b class="vp-t"></b><span class="vp-v"></span><button type="button" class="vp-x" aria-label="关闭经文">✕</button></div><div class="vp-b"></div><div class="vp-f"></div>';
    scrim = el('div', 'vp-scrim'); scrim.hidden = true;
    document.body.appendChild(scrim); document.body.appendChild(pop);
    pop.querySelector('.vp-x').addEventListener('click', function () { close(true); });
    scrim.addEventListener('click', function () { close(false); });
  }
  function render(p, res, maxN) {
    var vs = res.vs, n = vs.length, lim = p.s ? 60 : 12, html = '';
    vs.slice(0, lim).forEach(function (x) { html += (x.sup ? '<p class="vp-sup">' + x.sup + '</p>' : '') + (x.t ? '<p><sup>' + x.v + '</sup>' + x.t + '</p>' : ''); });
    if (n > lim) html += '<p class="vp-more">…… 本章共 ' + n + ' 节，下方链接可读整章。</p>';
    pop.querySelector('.vp-b').innerHTML = html;
    pop.querySelector('.vp-v').textContent = res.ver;
    pop.querySelector('.vp-v').className = 'vp-v ' + (res.code === 'rcuv' ? 'is-r' : 'is-c');
    pop.querySelector('.vp-f').innerHTML = '<a href="' + chapUrl(p) + '" target="_blank" rel="noopener">信望爱站 · 读整章 ↗</a><span>' + (res.code === 'rcuv' ? '和合本修订版（2010）' : '和合本（1919）· 离线备用') + '</span>';
  }
  function place() {
    raf = 0; if (!cur || pop.hidden) return;
    if (mq.matches) { pop.classList.add('sheet'); pop.style.transform = ''; return; }
    pop.classList.remove('sheet');
    var r = cur.getBoundingClientRect(), vw = document.documentElement.clientWidth, vh = window.innerHeight;
    if (r.bottom < 0 || r.top > vh) { close(false); return; }
    var w = pop.offsetWidth, h = pop.offsetHeight, gap = 10;
    var below = vh - r.bottom, above = r.top, up = below < h + gap + 8 && above > below;
    var top = up ? r.top - h - gap : r.bottom + gap;
    top = Math.max(8, Math.min(top, vh - h - 8));
    var cx = r.left + Math.min(r.width, 160) / 2, left = Math.max(8, Math.min(cx - w / 2, vw - w - 8));
    pop.style.transform = 'translate3d(' + Math.round(left) + 'px,' + Math.round(top) + 'px,0)';
    pop.classList.toggle('up', up);
    pop.querySelector('.vp-arrow').style.left = Math.max(14, Math.min(cx - left, w - 14)) + 'px';
  }
  function onMove() { if (!raf) raf = requestAnimationFrame(place); }
  function open(t) {
    if (!pop) build();
    if (cur && cur !== t) cur.setAttribute('aria-expanded', 'false');
    cur = t; t.setAttribute('aria-expanded', 'true'); t.setAttribute('aria-controls', 'vpop');
    var r = t.getAttribute('data-r'), p = parse(r);
    pop.querySelector('.vp-t').textContent = label(p);
    pop.setAttribute('aria-label', label(p));
    pop.querySelector('.vp-v').textContent = ''; pop.querySelector('.vp-f').innerHTML = '';
    pop.querySelector('.vp-b').innerHTML = '<p class="vp-skel"></p><p class="vp-skel"></p><p class="vp-skel s"></p>';
    pop.hidden = false; scrim.hidden = !mq.matches;
    requestAnimationFrame(function () { pop.classList.add('on'); scrim.classList.add('on'); });
    place();
    pop.focus({ preventScroll: true });
    window.addEventListener('scroll', onMove, { passive: true }); window.addEventListener('resize', onMove, { passive: true });
    load(r).then(function (res) { if (cur === t) { render(p, res); place(); } })
      .catch(function () { if (cur === t) { pop.querySelector('.vp-b').innerHTML = '<p class="vp-err">暂时无法取得经文（网络或服务暂不可用）。</p>'; pop.querySelector('.vp-f').innerHTML = '<a href="' + chapUrl(p) + '" target="_blank" rel="noopener">到信望爱站阅读 ↗</a>'; place(); } });
  }
  function close(refocus) {
    if (!cur) return; var t = cur; cur = null;
    t.setAttribute('aria-expanded', 'false');
    pop.classList.remove('on'); scrim.classList.remove('on'); pop.hidden = true; scrim.hidden = true;
    window.removeEventListener('scroll', onMove); window.removeEventListener('resize', onMove);
    if (refocus) t.focus({ preventScroll: true });
  }
  function hit(e) { var t = e.target; return t && t.closest ? t.closest('.sref') : null; }
  document.addEventListener('click', function (e) {
    var t = hit(e);
    if (t) { e.preventDefault(); e.stopPropagation(); if (cur === t) close(false); else open(t); return; }
    if (cur && pop && !pop.contains(e.target)) close(false);
  }, true);
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && cur) { e.preventDefault(); close(true); return; }
    var t = hit(e); if (t && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); e.stopPropagation(); if (cur === t) close(true); else open(t); }
  }, true);
  if (mq.addEventListener) mq.addEventListener('change', onMove);
  window.__vpop = { load: load, open: open, close: close };

  /* 页脚「来源与说明」：从目录或 #srcnotes 进入时自动展开 */
  function openNotes() { var d = document.getElementById('srcnotes'); if (d && location.hash === '#srcnotes') { d.open = true; d.scrollIntoView({ block: 'start' }); } }
  window.addEventListener('hashchange', openNotes); openNotes();
  document.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('a[href="#srcnotes"]'); if (a) { var d = document.getElementById('srcnotes'); if (d) d.open = true; } });
})();
/* v5.0.0 · 故事播放器（SVG/CSS，无视频）+ 进入视口动画 */
(function () {
  'use strict';
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function initSP(f) {
    if (f.__sp) return; f.__sp = 1;
    var pts = f.getAttribute('data-sp').split(';').map(function (p) { return p.split(',').map(Number); });
    var n = pts.length, i = 0, timer = 0;
    var nodes = f.querySelectorAll('.sp-node'), segs = f.querySelectorAll('.sp-seg'), chips = f.querySelectorAll('.sp-chip'), caps = f.querySelectorAll('.sp-caps li');
    var dot = f.querySelector('.sp-dot'), bar = f.querySelector('.sp-prog i'), num = f.querySelector('.sp-n'), play = f.querySelector('.sp-play');
    function go(k, fromUser) {
      i = Math.max(0, Math.min(n - 1, k));
      for (var a = 0; a < n; a++) { nodes[a].classList.toggle('on', a <= i); nodes[a].classList.toggle('act', a === i); caps[a].classList.toggle('act', a === i); if (a === i) chips[a].setAttribute('aria-current', 'step'); else chips[a].removeAttribute('aria-current'); }
      for (var b = 0; b < segs.length; b++) segs[b].classList.toggle('on', b < i);
      dot.style.transform = 'translate(' + pts[i][0] + 'px,' + pts[i][1] + 'px)';
      bar.style.transform = 'scaleX(' + (n > 1 ? i / (n - 1) : 1) + ')';
      num.textContent = (i + 1) + ' / ' + n;
      if (fromUser && chips[i].scrollIntoView) { var c = chips[i].parentNode; c.scrollTo({ left: chips[i].offsetLeft - c.clientWidth / 2 + chips[i].offsetWidth / 2, behavior: reduce ? 'auto' : 'smooth' }); }
    }
    function stop() { clearInterval(timer); timer = 0; play.textContent = '▶ 播放'; play.setAttribute('aria-pressed', 'false'); }
    function start() { if (i >= n - 1) go(0); play.textContent = '⏸ 暂停'; play.setAttribute('aria-pressed', 'true'); timer = setInterval(function () { if (i >= n - 1) stop(); else go(i + 1, true); }, 3600); }
    f.addEventListener('click', function (e) {
      var t = e.target.closest('[data-a],.sp-chip,.sp-node'); if (!t) return;
      var a = t.getAttribute('data-a');
      if (a === 'play') { timer ? stop() : start(); return; }
      stop();
      if (a === 'prev') go(i - 1, true); else if (a === 'next') go(i + 1, true); else go(+t.getAttribute('data-i'), true);
    });
    f.__stop = stop;
    go(0);
  }
  var io = 'IntersectionObserver' in window ? new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      var t = e.target;
      if (e.isIntersecting) { if (t.matches('.sp')) initSP(t); else { t.classList.add('v5in'); io.unobserve(t); } }
      else if (t.__stop) t.__stop();
    });
  }, { rootMargin: '200px 0px' }) : null;
  function boot() {
    var els = document.querySelectorAll('.sp,.hp-card,.v5-hand');
    for (var k = 0; k < els.length; k++) { if (io) io.observe(els[k]); else if (els[k].matches('.sp')) initSP(els[k]); else els[k].classList.add('v5in'); }
  }
  window.__spAll = function () { document.querySelectorAll('.sp').forEach(initSP); document.querySelectorAll('.hp-card,.v5-hand').forEach(function (e) { e.classList.add('v5in'); }); };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();

/* v5.0.0 · 366 天渐进渲染：周卡片先放在 <template>，接近视口时再盖章（深链接与打印前全部盖章） */
(function () {
  'use strict';
  var ph = document.querySelectorAll('[data-lzwk]'); if (!ph.length) return;
  function stamp(el) {
    if (!el.hasAttribute('data-lzwk')) return;
    var t = el.querySelector('template'); if (!t) return;
    el.appendChild(t.content); t.remove(); el.removeAttribute('data-lzwk'); el.removeAttribute('data-n'); el.style.removeProperty('--n');
    if (window.__dchkApply) window.__dchkApply(el);
  }
  window.__lzAll = function () { document.querySelectorAll('[data-lzwk]').forEach(stamp); };
  window.addEventListener('beforeprint', window.__lzAll);
  if (!('IntersectionObserver' in window)) { window.__lzAll(); return; }
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { io.unobserve(e.target); q.push(e.target); } });
    pump();
  }, { rootMargin: '1200px 0px' });
  var q = [], busy = false, ric = window.requestIdleCallback || function (f) { return setTimeout(function () { f({ timeRemaining: function () { return 8; }, didTimeout: false }); }, 32); };
  function pump() { if (busy || !q.length) return; busy = true; ric(function (dl) { do { stamp(q.shift()); } while (q.length && dl.timeRemaining() > 6); busy = false; if (q.length) pump(); }, { timeout: 600 }); }
  ph.forEach(function (el) { io.observe(el); });
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href^="#"]'); if (!a) return;
    var id = decodeURIComponent(a.getAttribute('href').slice(1)); if (id && !document.getElementById(id)) window.__lzAll();
  }, true);
  if (location.hash && !document.getElementById(decodeURIComponent(location.hash.slice(1)))) window.__lzAll();
})();
