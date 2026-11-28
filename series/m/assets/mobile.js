/* The phone edition: the sheet of a part's documents, the contents, the folds, the bar, and swipes between slides. */
(function () {
  'use strict';
  var d0 = document;
  if (location.hash === '#look') {      // a screenshot of the whole page, on every page of the edition (the first page too): every picture fetched and painted now, the page walked once, then back to the top
    var fo = d0.querySelectorAll('.fold:not(.list) > .ft'); for (var u = 0; u < fo.length; u++) fo[u].checked = true;      // every fold open but a long list's, so that what it holds is in the picture
    var im = d0.images; for (var q = 0; q < im.length; q++) { im[q].loading = 'eager'; im[q].decoding = 'sync'; }
    var y = 0, H = d0.documentElement.scrollHeight;
    (function walk() { window.scrollTo(0, y); y += 500; if (y < H + 500) setTimeout(walk, 40); else window.scrollTo(0, 0); })();
  }      // for a screenshot of the whole page: every crop now
  var el = d0.getElementById('pd'); if (!el) return;
  var D = JSON.parse(el.textContent), sheet = d0.getElementById('sheet'), scrim = d0.getElementById('scrim'), toc = d0.getElementById('contents');
  var opened = false, CJK = /[⺀-鿿＀-￯]/g;
  function zh(s) { var m = String(s || '').match(CJK); return !!m && m.length > 0.3 * String(s).replace(/\s/g, '').length; }
  function E(tag, at, kids) {
    var e = d0.createElement(tag);
    for (var k in at || {}) { if (at[k] == null) continue; if (k === 'text') e.textContent = at[k]; else e.setAttribute(k, at[k]); }
    (kids || []).forEach(function (c) { if (c != null && c !== false) e.appendChild(typeof c === 'string' ? d0.createTextNode(c) : c); });
    return e;
  }
  function kindLine(d) { return d.o === true ? 'Not on the record · ' + d.kw : d.o === false ? 'On the record · ' + d.kw : 'Kind not given'; }
  function card(id, words) {
    var d = D.docs[id], c = E('div', {'class': 'dc'});
    c.appendChild(E('div', {'class': 'kd'}, [E('i', {'class': 'dot' + (d.o === true ? ' o' : d.o === null ? ' u' : '')}), E('span', {text: kindLine(d)})]));
    c.appendChild(E('div', {'class': 'nm' + (zh(d.n) ? ' zh' : ''), lang: zh(d.n) ? 'zh-Hans' : null, text: d.n + (d.d ? ' (' + d.d + ')' : '')}));
    if (d.a) c.appendChild(E('a', {'class': 'ad', href: d.a, target: '_blank', rel: 'noopener noreferrer', text: (d.s || 'Open') + ' ↗'}));
    else c.appendChild(E('div', {'class': 'na', text: (d.s ? d.s + ' · ' : '') + d.na}));
    if (words && words.length) {
      var qw = E('div', {'class': 'qw'}, [E('span', {text: 'In its words, on the image'})]);
      words.forEach(function (w) { qw.appendChild(E('blockquote', {'class': zh(w) ? 'zh' : null, lang: zh(w) ? 'zh-Hans' : null, text: w})); });
      c.appendChild(qw);
    }
    return c;
  }
  function mark(k) {
    var all = d0.querySelectorAll('[data-k]');
    for (var i = 0; i < all.length; i++) all[i].classList.toggle('sel', all[i].getAttribute('data-k') === k);
  }
  function lock(on) { d0.documentElement.style.overflow = on ? 'hidden' : ''; d0.body.style.overflow = on ? 'hidden' : ''; }
  function showPart(k) {
    var p = D.parts[k]; if (!p) return false;
    sheet.innerHTML = '';
    var n = p.r.length;
    sheet.appendChild(E('div', {'class': 'grab'}, [E('span', {'class': 'kick', text: 'This part of the slide'}), E('button', {'class': 'x', type: 'button', 'data-close': '1', text: 'Close'})]));
    sheet.appendChild(E('h2', {text: p.l}));
    sheet.appendChild(E('p', {'class': 'cnt', text: n + ' ' + (n === 1 ? 'document' : 'documents')}));
    p.r.forEach(function (r) { if (D.docs[r[0]]) sheet.appendChild(card(r[0], r[1])); });
    sheet.hidden = false; scrim.hidden = false; sheet.scrollTop = 0; lock(true); mark(k);
    var x = sheet.querySelector('.x'); if (x) x.focus({preventScroll: true});
    return true;
  }
  function closeAll() { sheet.hidden = true; scrim.hidden = true; d0.body.classList.remove('toc-open'); lock(false); }
  function route() {
    var h = decodeURIComponent(location.hash || ''), m;
    if ((m = /^#p-(.+)$/.exec(h)) && D.parts[m[1]]) { d0.body.classList.remove('toc-open'); showPart(m[1]); return; }
    if (h === '#contents') { sheet.hidden = true; scrim.hidden = false; d0.body.classList.add('toc-open'); lock(true);
      var c = toc.querySelector('li.cur > a') || toc.querySelector('a'); if (c) c.scrollIntoView({block: 'center'}); return; }
    closeAll();
  }
  // opening pushes one history entry, so that the back button closes the sheet first
  d0.addEventListener('click', function (ev) {
    var t = ev.target.closest ? ev.target.closest('[data-k],[data-close],[data-open]') : null; if (!t) return;
    if (t.hasAttribute('data-close')) { ev.preventDefault(); if (opened) { opened = false; history.back(); } else { history.replaceState(null, '', location.pathname + location.search); closeAll(); } return; }
    var to = t.hasAttribute('data-open') ? '#contents' : '#p-' + t.getAttribute('data-k');
    ev.preventDefault();
    if (location.hash === to) { route(); return; }
    if (location.hash && /^#(p-|contents)/.test(location.hash)) history.replaceState(null, '', to); else { history.pushState(null, '', to); opened = true; }
    route();
  });
  d0.addEventListener('keydown', function (ev) {
    var t = ev.target;
    if ((ev.key === 'Enter' || ev.key === ' ') && t && t.matches && t.matches('span.pt[data-k]')) { ev.preventDefault(); t.click(); }
    if (ev.key === 'Escape' && (!sheet.hidden || d0.body.classList.contains('toc-open'))) { if (opened) { opened = false; history.back(); } else { history.replaceState(null, '', location.pathname); closeAll(); } }
  });
  scrim.addEventListener('click', function () { if (opened) { opened = false; history.back(); } else { history.replaceState(null, '', location.pathname); closeAll(); } });
  window.addEventListener('popstate', function () { opened = /^#(p-|contents)/.test(location.hash) && opened; route(); });
  window.addEventListener('hashchange', route);
  var sp = d0.querySelectorAll('span.pt[data-k]'); for (var i = 0; i < sp.length; i++) { sp[i].setAttribute('role', 'link'); sp[i].setAttribute('tabindex', '0'); }
  // folds: no "Read all" where the block is short; frames that fit lose their hint
  function tidy() {
    var fs = d0.querySelectorAll('.fold'); for (var i = 0; i < fs.length; i++) { var b = fs[i].querySelector('.fb'), c = fs[i].querySelector('.ft');
      if (!c.checked) fs[i].classList.toggle('short', b.scrollHeight <= b.clientHeight + 2); }
    var fr = d0.querySelectorAll('.frame'); for (var j = 0; j < fr.length; j++) fr[j].classList.toggle('fits', fr[j].scrollWidth <= fr[j].clientWidth + 2);
  }
  tidy(); window.addEventListener('resize', tidy);
  // swipes left and right flip, as the arrows do: never inside a frame that moves sideways, never with a sheet open, never zoomed in
  var t0 = null;
  d0.addEventListener('touchstart', function (ev) {
    if (ev.touches.length !== 1 || !sheet.hidden || d0.body.classList.contains('toc-open')) { t0 = null; return; }
    var t = ev.touches[0], f = ev.target.closest ? ev.target.closest('.frame') : null;
    t0 = f ? null : {x: t.clientX, y: t.clientY, t: Date.now()};
  }, {passive: true});
  d0.addEventListener('touchend', function (ev) {
    if (!t0) return; var t = ev.changedTouches[0], dx = t.clientX - t0.x, dy = t.clientY - t0.y, dt = Date.now() - t0.t; t0 = null;
    if (dt > 700 || Math.abs(dx) < 70 || Math.abs(dx) < 2 * Math.abs(dy)) return;
    if (window.visualViewport && window.visualViewport.scale > 1.05) return;
    var a = d0.querySelector(dx < 0 ? '.bar a.nx' : '.bar a.pv'); if (a) location.href = a.getAttribute('href');
  }, {passive: true});
  route();
})();
