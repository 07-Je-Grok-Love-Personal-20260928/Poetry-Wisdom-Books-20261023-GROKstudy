/* v5.1.0 图标记忆地图：懒加载（<template> 接近视口才生成）· 五种模式切换 · 遮盖自测 · 随机抽格 · 多图选择 */
(function () {
  var d = document, w = window;
  var RM = w.matchMedia ? w.matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
  function esc(x) { return String(x).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  var E = { I: [], P: [], S: [], K: [] }, C = {};
  function data(mm) { if (!mm.__d) { var s = mm.querySelector('script.mm-d'); if (s) mm.__d = JSON.parse(s.textContent); } return mm.__d || E; }
  function load(mm, cb) {                       // 地图数据放在 assets/mm/*.json，接近视口时才取
    if (mm.__d || mm.querySelector('script.mm-d')) { data(mm); return cb(); }
    var u = mm.getAttribute('data-src'); if (!u) { mm.__d = E; return cb(); }
    (mm.__q = mm.__q || []).push(cb); if (mm.__q.length > 1) return;
    var pr = C[u] || (C[u] = fetch(u).then(function (r) { if (!r.ok) throw r.status; return r.json(); }));
    pr.then(function (j) { mm.__d = j; }, function () { delete C[u]; mm.__d = null; })
      .then(function () { var q = mm.__q; mm.__q = null; if (mm.__d) q.forEach(function (f) { f(); }); });
  }
  function open(it, cls, i, extra) {          // 图块或词条的开始标签
    var a = ' data-num="' + esc(it.n) + '" style="--c:' + it.c + ';--i:' + i + '" title="' + esc(it.t || it.f || it.l) + '"';
    if (it.r) return '<button type="button" class="' + cls + ' sref" data-r="' + esc(it.r) + '" aria-haspopup="dialog" aria-expanded="false"' + a + '>';
    return '<a class="' + cls + '" href="' + esc(it.h) + '"' + (/^http/.test(it.h) ? ' target="_blank" rel="noopener"' : '') + a + '>';
  }
  function tile(it, i, full) {
    var cls = 'mm-t' + (full ? ' mm-tf' : '') + (it.d ? ' dim' : '');
    return open(it, cls, i) + '<span class="e" aria-hidden="true">' + it.i + '</span><span class="n">' + esc(it.n) + (it.b ? '<em class="bd">×' + it.b + '</em>' : '') + '</span><span class="l">' + esc(full ? (it.f || it.l) : it.l) + '</span>' + (it.w ? '<span class="v" style="--w:' + it.w + '"></span>' : '') + (it.r ? '</button>' : '</a>');
  }
  function grid(xs, full, k0) { var h = '<div class="mm-g' + (full ? ' mm-gf' : '') + '">'; for (var i = 0; i < xs.length; i++) h += tile(xs[i], (k0 || 0) + i, full); return h + '</div>'; }
  function bands(D, G, key, story) {
    var h = '<div class="mm-bands' + (story ? ' mm-story' : '') + '">', k = 0;
    G.forEach(function (g) {
      var xs = D.I.filter(function (x) { return x[key] === g[0]; }); if (!xs.length) return;
      h += '<div class="mm-band' + (story ? ' mm-sb' : '') + '" style="--c:' + g[3] + '"><div class="mm-bh"><b>' + esc(g[1]) + '</b><small>' + esc(g[2]) + (g[2] ? ' · ' : '') + xs.length + '</small></div>' + grid(xs, false, k) + '</div>';
      k += xs.length;
    });
    return h + '</div>';
  }
  function spec(D) {
    var n = D.I.length, cnt = {}, h = '<div class="mm-spec" aria-hidden="true">', j = 0, body = '<div class="mm-kws">';
    D.I.forEach(function (x) { cnt[x.k] = (cnt[x.k] || 0) + 1; });
    D.K.forEach(function (g) {
      var c = cnt[g[0]]; if (!c) return;
      h += '<i style="--c:' + g[2] + ';--f:' + (c / n).toFixed(4) + '" title="' + esc(g[1]) + ' ' + c + '"></i>';
      body += '<div class="mm-kg" style="--c:' + g[2] + '"><div class="mm-kh"><i></i><b>' + esc(g[1]) + '</b><em>' + c + '</em></div><div class="mm-cs">';
      D.I.forEach(function (x) { if (x.k !== g[0]) return; body += open(x, 'mm-c', j++) + '<b>' + esc(x.n) + '</b>' + esc(x.x || x.l) + (x.r ? '</button>' : '</a>'); });
      body += '</div></div>';
    });
    return h + '</div>' + body + '</div>';
  }
  function stamp(p) {
    if (!p || p.__ok) return;
    var mm = p.closest('.imap');
    if (!mm.__d && !mm.querySelector('script.mm-d')) { if (mm.getAttribute('data-src')) return load(mm, function () { stamp(p); }); }
    var D = data(mm), k = +p.getAttribute('data-k');
    p.innerHTML = k === 0 ? grid(D.I) : k === 1 ? grid(D.I, true) : k === 2 ? bands(D, D.P, 'p') : k === 3 ? bands(D, D.S, 's', true) : spec(D);
    p.__ok = 1;
    if (mm.__flt) applyFlt(mm, mm.__flt);
  }
  function applyFlt(mm, fk) {
    mm.__flt = fk || null;
    var D = data(mm), set = null;
    if (fk && D.F) {
      for (var i = 0; i < D.F.length; i++) if (D.F[i][0] === fk) { set = {}; D.F[i][3].forEach(function (n) { set[String(n)] = 1; }); break; }
    }
    mm.classList.toggle('mm-f-on', !!set);
    mm.querySelectorAll('.mm-t,.mm-c').forEach(function (el) {
      var hit = set && !!set[el.getAttribute('data-num')];
      el.classList.toggle('mm-hi', hit);
      el.classList.toggle('mm-out', !!set && !hit);
    });
    mm.querySelectorAll('.mm-fc').forEach(function (b) {
      var on = (b.getAttribute('data-fk') || '') === (fk || '');
      b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }
  function toggleFlts(mm, btn) {
    load(mm, function () {
      var D = data(mm); if (!D.F || !D.F.length) return;
      var bar = mm.querySelector('.mm-flts');
      if (!bar) {
        bar = d.createElement('div'); bar.className = 'mm-flts';
        var h = '<button type="button" class="mm-fc on" data-fk="" aria-pressed="true">全部 (' + D.I.length + ')</button>';
        D.F.forEach(function (f) { h += '<button type="button" class="mm-fc" data-fk="' + esc(f[0]) + '" style="--c:' + esc(f[2]) + '" aria-pressed="false">' + esc(f[1]) + '</button>'; });
        bar.innerHTML = h;
        var mb = mm.querySelector('.mm-bar'); mb.parentNode.insertBefore(bar, mb.nextSibling);
        btn.setAttribute('aria-pressed', 'true');
        return;
      }
      var show = bar.hidden; bar.hidden = !show; btn.setAttribute('aria-pressed', show ? 'true' : 'false');
      if (!show) applyFlt(mm, null);
    });
  }
  var rIC = w.requestIdleCallback || function (cb) { return setTimeout(cb, 60); };
  function boot(mm, sync) {
    if (mm.__boot) return; mm.__boot = 1;
    var run = function () {
      stamp(mm.querySelector('.mm-p:not([hidden])'));
      requestAnimationFrame(function () { mm.classList.add('mm-in'); });
    };
    if (sync) run(); else rIC(run, { timeout: 140 });
  }
  var io = 'IntersectionObserver' in w ? new IntersectionObserver(function (es) {
    es.forEach(function (x) { if (x.isIntersecting) { io.unobserve(x.target); boot(x.target); } });
  }, { rootMargin: '700px 0px' }) : null;
  function watch(root) { (root || d).querySelectorAll('.imap').forEach(function (mm) { if (mm.closest('[hidden]')) return; io ? io.observe(mm) : boot(mm); }); }
  w.__mmAll = function () { d.querySelectorAll('.imap').forEach(function (mm) { boot(mm, 1); mm.querySelectorAll('.mm-p').forEach(stamp); }); };

  function swap(mm, k) {
    var tabs = mm.querySelectorAll('.mm-m'), ps = mm.querySelectorAll('.mm-p');
    tabs.forEach(function (b, i) { var on = i === k; b.classList.toggle('on', on); b.setAttribute('aria-selected', on ? 'true' : 'false'); b.tabIndex = on ? 0 : -1; });
    ps.forEach(function (p, i) { if (i === k) { stamp(p); p.hidden = false; } else p.hidden = true; });
  }
  function mode(mm, k) {
    var cur = +(mm.querySelector('.mm-p:not([hidden])') || {}).getAttribute('data-k');
    if (cur === k) return;
    var keep = mm.getBoundingClientRect().top;
    var go = function () { swap(mm, k); };
    if (!RM.matches && mm.startViewTransition) { var vt = mm.startViewTransition(go); ['ready', 'finished', 'updateCallbackDone'].forEach(function (k) { vt[k] && vt[k].catch(function () {}); }); }      // 元素级视图过渡（支持的浏览器）
    else {
      go();
      if (!RM.matches) { var p = mm.querySelector('.mm-p:not([hidden])'); p.classList.remove('mm-sw'); void p.offsetWidth; p.classList.add('mm-sw'); }
    }
    // 切换后保持地图顶端位置不跳
    var dy = mm.getBoundingClientRect().top - keep; if (Math.abs(dy) > 2) w.scrollBy(0, dy);
  }
  function jump(a, e) {
    var h = a.getAttribute('href'); if (!h || h.charAt(0) !== '#') return;
    var id = decodeURIComponent(h.slice(1)), t = d.getElementById(id);
    if (!t && w.__lzAll) { w.__lzAll(); t = d.getElementById(id); }
    if (!t) return;
    e.preventDefault();
    for (var p = t.parentElement; p; p = p.parentElement) if (p.tagName === 'DETAILS' && !p.open) p.open = true;
    if (history.pushState) history.pushState(null, '', '#' + id);
    t.scrollIntoView({ block: 'start', behavior: RM.matches ? 'auto' : 'smooth' });
    t.classList.remove('mm-flash'); void t.offsetWidth; t.classList.add('mm-flash');
    setTimeout(function () { t.classList.remove('mm-flash'); }, 2400);
  }
  // 捕获阶段：先于经文弹窗处理「遮盖」状态下的第一次点击
  w.addEventListener('click', function (e) {
    var el = e.target.closest ? e.target.closest('.mm-t,.mm-c') : null;
    if (!el) return;
    var mm = el.closest('.imap');
    if (mm && mm.classList.contains('mm-q') && !el.classList.contains('rv')) {
      e.preventDefault(); e.stopPropagation(); el.classList.add('rv'); return;
    }
    if (el.tagName === 'A') jump(el, e);
  }, true);
  d.addEventListener('click', function (e) {
    var b = e.target.closest ? e.target.closest('.mm-m,.mm-x,.mm-pk,.mm-fc') : null;
    if (!b) return;
    if (b.classList.contains('mm-pk')) {
      var pk = b.closest('.mm-pick'), k = b.getAttribute('data-w');
      pk.querySelectorAll('.mm-pk').forEach(function (x) { var on = x === b; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on ? 'true' : 'false'); });
      pk.querySelectorAll('.mm-w').forEach(function (x) { x.hidden = x.getAttribute('data-w') !== k; });
      var m = pk.querySelector('.mm-w[data-w="' + k + '"] .imap'); if (m) boot(m);
      return;
    }
    var mm = b.closest('.imap');
    if (b.classList.contains('mm-m')) { mode(mm, [].indexOf.call(mm.querySelectorAll('.mm-m'), b)); return; }
    var a = b.getAttribute('data-a');
    if (a === 'quiz') {
      var on = !mm.classList.contains('mm-q'); mm.classList.toggle('mm-q', on); b.setAttribute('aria-pressed', on ? 'true' : 'false');
      mm.querySelectorAll('.rv').forEach(function (x) { x.classList.remove('rv'); });
    } else if (a === 'pick') {
      var p = mm.querySelector('.mm-p:not([hidden])'); stamp(p);
      var ts = p.querySelectorAll('.mm-t,.mm-c'); if (!ts.length) return;
      var old = p.querySelector('.mm-hit'); if (old) old.classList.remove('mm-hit');
      var t = ts[Math.floor(Math.random() * ts.length)];
      void t.offsetWidth; t.classList.add('mm-hit');
      var r = t.getBoundingClientRect();
      if (r.top < 70 || r.bottom > innerHeight) t.scrollIntoView({ block: 'center', behavior: RM.matches ? 'auto' : 'smooth' });
      t.focus({ preventScroll: true });
    } else if (a === 'flt') {
      toggleFlts(mm, b);
    } else if (b.classList.contains('mm-fc')) {
      applyFlt(mm, b.getAttribute('data-fk') || null);
    }
  });
  // 方向键在模式钮之间移动（tablist）
  d.addEventListener('keydown', function (e) {
    var b = e.target.closest ? e.target.closest('.mm-m') : null; if (!b) return;
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft' && e.key !== 'Home' && e.key !== 'End') return;
    var mm = b.closest('.imap'), bs = [].slice.call(mm.querySelectorAll('.mm-m')), i = bs.indexOf(b);
    i = e.key === 'Home' ? 0 : e.key === 'End' ? bs.length - 1 : (i + (e.key === 'ArrowRight' ? 1 : -1) + bs.length) % bs.length;
    e.preventDefault(); mode(mm, i); bs[i].focus();
  });
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', function () { watch(); }); else watch();
})();
