/* 基因组凝望 · 研读档案 — interactions (no dependencies) */
(function () {
  'use strict';
  var doc = document.documentElement;
  var STORE = 'gg-lang';

  /* ---------- language ---------- */
  function applyLang(lang, persist) {
    doc.setAttribute('data-lang', lang);
    doc.setAttribute('lang', lang === 'zh' ? 'zh-CN' : 'en');
    document.querySelectorAll('[data-setlang]').forEach(function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-setlang') === lang ? 'true' : 'false');
    });
    var titles = { zh: document.body.getAttribute('data-title-zh'), en: document.body.getAttribute('data-title-en') };
    if (titles[lang]) document.title = titles[lang];
    if (persist) { try { localStorage.setItem(STORE, lang); } catch (e) {} }
    document.querySelectorAll('[data-ph-zh]').forEach(function (el) {
      el.setAttribute('placeholder', el.getAttribute(lang === 'zh' ? 'data-ph-zh' : 'data-ph-en') || '');
    });
    /* <option> cannot hold the language spans, so swap its text directly */
    document.querySelectorAll('option[data-zh]').forEach(function (el) {
      el.textContent = el.getAttribute(lang === 'zh' ? 'data-zh' : 'data-en') || '';
    });
    document.querySelectorAll('[data-aria-zh]').forEach(function (el) {
      el.setAttribute('aria-label', el.getAttribute(lang === 'zh' ? 'data-aria-zh' : 'data-aria-en') || '');
    });
    document.dispatchEvent(new CustomEvent('gg:lang', { detail: { lang: lang } }));
  }
  var saved = null;
  try { saved = localStorage.getItem(STORE); } catch (e) {}
  var initial = saved || ((navigator.language || 'zh').toLowerCase().indexOf('zh') === 0 ? 'zh' : 'en');
  applyLang(initial === 'en' ? 'en' : 'zh', false);
  document.addEventListener('click', function (ev) {
    var t = ev.target.closest ? ev.target.closest('[data-setlang]') : null;
    if (!t) return;
    ev.preventDefault();
    applyLang(t.getAttribute('data-setlang'), true);
  });

  /* ---------- idiogram tooltip ---------- */
  var tip = null;
  function ensureTip() {
    if (!tip) { tip = document.createElement('div'); tip.className = 'idiogram-tip'; tip.setAttribute('role', 'tooltip'); document.body.appendChild(tip); }
    return tip;
  }
  function showTip(el, x, y) {
    var t = ensureTip();
    var lang = doc.getAttribute('data-lang');
    var title = el.getAttribute(lang === 'en' && el.getAttribute('data-title-en') ? 'data-title-en' : 'data-title-zh') || el.getAttribute('aria-label') || '';
    var st = el.getAttribute('data-status');
    var stText = (window.__UI && window.__UI[lang]) ? window.__UI[lang]['st-' + st] : st;
    t.innerHTML = '';
    var s = document.createElement('span'); s.className = 't-seq'; s.textContent = '#' + el.getAttribute('data-seq') + '  ' + stText; t.appendChild(s);
    t.appendChild(document.createTextNode(title));
    t.classList.add('show');
    var r = t.getBoundingClientRect();
    var left = Math.min(window.innerWidth - r.width - 12, Math.max(12, x - r.width / 2));
    var top = y - r.height - 14; if (top < 8) top = y + 18;
    t.style.left = left + 'px'; t.style.top = top + 'px';
  }
  function hideTip() { if (tip) tip.classList.remove('show'); }
  document.querySelectorAll('.band').forEach(function (b) {
    b.addEventListener('mouseenter', function (e) { showTip(b, e.clientX, e.clientY); });
    b.addEventListener('mousemove', function (e) { showTip(b, e.clientX, e.clientY); });
    b.addEventListener('mouseleave', hideTip);
    b.addEventListener('focus', function () { var r = b.getBoundingClientRect(); showTip(b, r.left + r.width / 2, r.top); });
    b.addEventListener('blur', hideTip);
  });
  window.addEventListener('scroll', hideTip, { passive: true });

  /* ---------- catalog: filter + search ---------- */
  var grid = document.getElementById('cat-grid');
  if (grid) {
    var cards = Array.prototype.slice.call(grid.querySelectorAll('.ccard'));
    var state = { sec: 'all', status: 'all', approach: 'all', q: '', sort: 'default' };
    var fullText = null, fullTextLoading = false;
    function loadFullText() {
      if (fullText || fullTextLoading) return;
      fullTextLoading = true;
      if (countEl) countEl.setAttribute('data-loading', '1');
      fetch('../assets/search-index.json').then(function (r) { return r.ok ? r.json() : null; }).then(function (j) { fullText = j || {}; fullTextLoading = false; if (countEl) countEl.removeAttribute('data-loading'); if (state.q) apply(); }).catch(function () { fullTextLoading = false; if (countEl) countEl.removeAttribute('data-loading'); });
    }
    var countEl = document.getElementById('cat-count');
    var emptyEl = document.getElementById('cat-empty');
    var qInput = document.getElementById('cat-q');
    function norm(s) { return (s || '').toLowerCase().normalize('NFKC'); }
    function apply() {
      var lang = doc.getAttribute('data-lang');
      var shown = 0;
      var terms = norm(state.q).split(/\s+/).filter(Boolean);
      cards.forEach(function (c) {
        var ok = true;
        if (state.sec !== 'all' && c.getAttribute('data-sec') !== state.sec) ok = false;
        if (state.status !== 'all') {
          var st = c.getAttribute('data-status');
          if (state.status === 'supported' && st !== 'finding') ok = false;
          if (state.status === 'testing' && c.getAttribute('data-testing') !== '1') ok = false;
        }
        if (state.approach !== 'all' && c.getAttribute('data-approach') !== state.approach) ok = false;
        if (ok && terms.length) {
          var hay = norm(c.getAttribute('data-search-en')) + ' ' + norm(c.getAttribute('data-search-zh'));
          var id = c.getAttribute('data-id');
          if (fullText && fullText[id]) hay += ' ' + norm(fullText[id][0]) + ' ' + norm(fullText[id][1]);
          ok = terms.every(function (t) { return hay.indexOf(t) !== -1; });
        }
        c.hidden = !ok; if (ok) shown++;
      });
      var fmt = (window.__UI && window.__UI[lang] && window.__UI[lang].showing) || '{n} / {t}';
      var txt = fmt.replace('{n}', shown).replace('{t}', cards.length);
      if (state.q && !fullText && fullTextLoading) txt += (lang === 'zh' ? ' · 正在加载全文索引…' : ' · loading full-text index…');
      if (countEl) countEl.textContent = txt;
      var cm = document.getElementById('cat-count-m'); if (cm) cm.textContent = txt;
      if (emptyEl) emptyEl.hidden = shown !== 0;
    }
    document.querySelectorAll('[data-filter]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var key = btn.getAttribute('data-filter'); var val = btn.getAttribute('data-val');
        state[key] = val;
        document.querySelectorAll('[data-filter="' + key + '"]').forEach(function (x) { x.setAttribute('aria-pressed', x === btn ? 'true' : 'false'); });
        apply();
      });
    });
    var timer = null;
    if (qInput) {
      qInput.addEventListener('focus', loadFullText);
      qInput.addEventListener('input', function () { loadFullText(); clearTimeout(timer); timer = setTimeout(function () { state.q = qInput.value; apply(); }, 90); });
    }
    var ft = document.getElementById('filter-toggle'), fbox = document.getElementById('filters');
    if (ft && fbox) ft.addEventListener('click', function () { var open = fbox.classList.toggle('open'); ft.setAttribute('aria-expanded', open ? 'true' : 'false'); });
    /* sorting (works on the DOM nodes themselves; hidden cards stay in place) */
    var sortSel = document.getElementById('cat-sort');
    var DIFF_ORDER = { low: 0, medium: 1, high: 2 };
    function applySort() {
      var mode = state.sort;
      var nodes = Array.prototype.slice.call(grid.querySelectorAll('.ccard'));
      if (mode === 'default') nodes.sort(function (a, b) { return (+a.getAttribute('data-seq')) - (+b.getAttribute('data-seq')); });
      else {
        var dir = mode === 'diff-asc' ? 1 : -1;
        nodes.sort(function (a, b) {
          var da = (DIFF_ORDER[a.getAttribute('data-diff')] || 0) - (DIFF_ORDER[b.getAttribute('data-diff')] || 0);
          if (da !== 0) return da * dir;
          return (+a.getAttribute('data-seq')) - (+b.getAttribute('data-seq'));
        });
      }
      var frag = document.createDocumentFragment();
      nodes.forEach(function (n) { frag.appendChild(n); });
      grid.appendChild(frag);
    }
    if (sortSel) sortSel.addEventListener('change', function () { state.sort = sortSel.value; applySort(); apply(); });
    var reset = document.getElementById('cat-reset');
    if (reset) reset.addEventListener('click', function () {
      state = { sec: 'all', status: 'all', approach: 'all', q: '', sort: 'default' };
      if (sortSel) sortSel.value = 'default';
      applySort();
      if (qInput) qInput.value = '';
      document.querySelectorAll('[data-filter]').forEach(function (x) { x.setAttribute('aria-pressed', x.getAttribute('data-val') === 'all' ? 'true' : 'false'); });
      apply();
    });
    document.addEventListener('gg:lang', apply);
    // prefill from URL
    try {
      var p = new URLSearchParams(location.search);
      ['sec', 'status', 'approach'].forEach(function (k) {
        if (p.get(k)) { var b = document.querySelector('[data-filter="' + k + '"][data-val="' + p.get(k) + '"]'); if (b) b.click(); }
      });
      if (p.get('q')) { qInput.value = p.get('q'); state.q = p.get('q'); loadFullText(); }
      var srt = p.get('sort');
      if (srt && sortSel && /^(default|diff-asc|diff-desc)$/.test(srt)) { sortSel.value = srt; state.sort = srt; applySort(); }
    } catch (e) {}
    apply();
    // warm the full-text index once the page is idle so the first keystroke feels instant
    if ('requestIdleCallback' in window) { requestIdleCallback(function () { loadFullText(); }, { timeout: 2500 }); } else { setTimeout(loadFullText, 900); }
  }

  /* ---------- detail: scrollspy ---------- */
  var railLinks = Array.prototype.slice.call(document.querySelectorAll('.rail a[href^="#"]'));
  if (railLinks.length && 'IntersectionObserver' in window) {
    var map = {};
    railLinks.forEach(function (a) { var el = document.querySelector(a.getAttribute('href')); if (el) map[el.id] = a; });
    var visible = {};
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { visible[en.target.id] = en.isIntersecting ? en.boundingClientRect.top : null; });
      var best = null, bestTop = Infinity;
      Object.keys(visible).forEach(function (id) { if (visible[id] !== null && visible[id] >= -80 && visible[id] < bestTop) { bestTop = visible[id]; best = id; } });
      if (!best) { Object.keys(map).forEach(function (id) { var el = document.getElementById(id); if (el && el.getBoundingClientRect().bottom > 120) { if (!best) best = id; } }); }
      railLinks.forEach(function (a) { a.classList.toggle('active', best !== null && a.getAttribute('href') === '#' + best); });
    }, { rootMargin: '-70px 0px -55% 0px', threshold: [0, 0.01] });
    Object.keys(map).forEach(function (id) { io.observe(document.getElementById(id)); });
  }

  /* ---------- detail: citation links open the evidence block ---------- */
  document.addEventListener('click', function (ev) {
    var a = ev.target.closest ? ev.target.closest('a.cite[data-ref]') : null;
    if (!a) return;
    var target = document.getElementById(a.getAttribute('data-ref'));
    if (target) {
      ev.preventDefault();
      target.scrollIntoView({ behavior: 'smooth', block: 'center' });
      target.classList.add('flash');
      if (target.tagName === 'DETAILS') target.open = true;
      setTimeout(function () { target.classList.remove('flash'); }, 1800);
      history.replaceState(null, '', '#' + target.id);
    }
  });

  /* ---------- detail: copy link ---------- */
  document.querySelectorAll('[data-copy]').forEach(function (b) {
    b.addEventListener('click', function () {
      var lang = doc.getAttribute('data-lang');
      var txt = b.getAttribute('data-copy');
      var done = function () { var old = b.textContent; b.textContent = (window.__UI[lang] ? window.__UI[lang].copied : 'Copied'); setTimeout(function () { b.textContent = old; }, 1600); };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).then(done, function () {});
    });
  });

  /* ---------- keyboard: "/" focuses search ---------- */
  document.addEventListener('keydown', function (ev) {
    if (ev.key === '/' && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) {
      var q = document.getElementById('cat-q'); if (q) { ev.preventDefault(); q.focus(); }
    }
  });
})();
