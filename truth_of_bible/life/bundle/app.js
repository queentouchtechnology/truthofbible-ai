// Walk with Jesus: the screens. The journey map, and a level in four stages: Explore (follow the lights, play
// each short film, build its verse), Order (put the pictures in order), Match (tap the light where a verse
// happened) and Retell (tap the lights first to last). The app gives the data (from Frappe and the member's own
// Bible) through the bridge and keeps the progress; this page only plays.
'use strict';
(() => {
  const L = LIFE3D, { V, ez } = L, $ = s => document.querySelector(s);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  // ---- Bridge ----
  let bridgeReady = false; const waiting = [];
  window.addEventListener('flutterInAppWebViewPlatformReady', () => { bridgeReady = true; waiting.splice(0).forEach(f => f()) });
  const call = (name, data) => new Promise(res => { const go = () => { try { window.flutter_inappwebview.callHandler(name, data == null ? {} : data).then(res, () => res(null)) } catch (e) { res(null) } }; if (bridgeReady || (window.flutter_inappwebview && window.flutter_inappwebview.callHandler)) go(); else if (window.LIFE_DEMO) res(window.LIFE_DEMO(name, data)); else waiting.push(go) });

  let HOME = null, LV = null, era = 0;
  const views = { map: $('#map'), level: $('#level') };
  function theme(th) { if (!th) return; const r = document.documentElement.style; for (const [k, v] of Object.entries({ bg: th.bg, sf: th.sf, tx: th.tx, ac: th.ac, on: th.on })) if (v) r.setProperty('--' + k, v); document.documentElement.classList.toggle('lt', !th.dark) }
  function showView(v) { for (const k in views) views[k].hidden = k !== v; if (v === 'map') MAP3D.redraw() }

  // ---- The journey map ----
  let mapOk = null;
  function renderMap() {
    const h = HOME, s = h.stats || {}, eras = h.eras || [], lv = (h.levels || []).filter(l => l.era === era), cur = (h.levels || []).find(l => l.state === 'now');
    $('#mt').textContent = t('title'); $('#ms').textContent = t('sub', { n: (h.levels || []).length, e: eras.length });
    $('#mc').innerHTML = `<div class="pr"><b>${esc(t('level', { n: cur ? cur.n : (s.done || 0) }))}</b>${esc(t('of', { n: s.playable || (h.levels || []).length }))}</div><div class="bar"><i style="width:${Math.round(100 * (s.done || 0) / Math.max(1, s.playable || 1))}%"></i></div><div class="s3"><span><b>${s.done || 0}</b><small>${esc(t('done'))}</small></span><span><b>${s.xp || 0} XP</b><small>${esc(t('earned'))}</small></span><span><b>${s.due || 0}</b><small>${esc(t('remember'))}</small></span></div>`;
    const due = (h.levels || []).filter(l => l.due); const rv = $('#rv'); rv.hidden = !due.length;
    if (due.length) rv.innerHTML = `<i><svg viewBox="0 0 24 24"><path d="M4 12a8 8 0 1 0 3-6.2M4 4v4h4"/></svg></i><div><b>${esc(t('rq'))}</b><small>${esc(t('rqs', { n: due.length, m: Math.max(1, due.length) }))}</small></div><svg viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg>`;
    $('#eras').innerHTML = eras.map((e, i) => `<button data-e="${i}" class="${i === era ? 'on' : ''}">${esc(e.numeral)} · ${esc(e.title)}</button>`).join('');
    const E = eras[era] || {}, doneE = lv.filter(l => l.state === 'done'), soon = lv.length && lv.every(l => l.state === 'soon');
    $('#et').innerHTML = `<b>${esc(E.title || '')}</b>${esc(soon ? t('eraSoon') : (E.line || ''))}`;
    $('#ed').hidden = !doneE.length; if (doneE.length) $('#ed').textContent = t('eraDone', { a: doneE[0].n, b: doneE[doneE.length - 1].n });
    if (mapOk === null) mapOk = MAP3D.mount($('#pth'), (n, a) => openLevel(n, a === 'rev'), { verses: refs => call('verses', { refs }), openRef: ref => call('open_ref', { ref }), ret: () => ((HOME || {}).settings || {}).map_return || '', welcome: () => ((HOME || {}).settings || {}).map_welcome || '',
      // My walk (the ring button on the map): where you are, and the ways on from there.
      eraLook: () => (((HOME || {}).eras || [])[era] || {}).look || 'day',
      walk: () => { const h = HOME || {}, s = h.stats || {}, L = h.levels || [], c = L.find(l => l.state === 'now'), of = s.playable || L.length; return { cur: c ? c.n : 0, of, done: s.done || 0, xp: s.xp || 0, due: s.due || 0, pct: of ? (s.done || 0) / of : 0 } },
      walkDo: a => { const L = (HOME || {}).levels || []; if (a === 'close') call('close'); else if (a === 'review') { const d = L.find(l => l.due); if (d) openLevel(d.n, true) } else if (a === 'play') { const c = L.find(l => l.state === 'now'); if (c) openLevel(c.n, false) } },
      talkMode: () => ((HOME || {}).settings || {}).talk_mode || 'bible',
      versesEn: refs => ((HOME || {}).talk_en || {})[refs] || null,
      sayLines: refs => ((HOME || {}).say || {})[refs] || null,
      talkLines: () => ((HOME || {}).settings || {}).talk_lines || '',
      // Finding the way: the level to play now (any era), going to another era, and the eras before and after this one.
      current: () => { const c = ((HOME || {}).levels || []).find(l => l.state === 'now'); return c ? { n: c.n, era: c.era } : null },
      toEra: e => { era = e; renderMap(); const b = $(`#eras button[data-e="${e}"]`); if (b) b.scrollIntoView({ inline: 'center', block: 'nearest', behavior: 'smooth' }) },
      era: d => { const n = ((HOME || {}).eras || []).length, e = era + d; if (e < 0 || e >= n) return; era = e; renderMap(); const b = $(`#eras button[data-e="${e}"]`); if (b) b.scrollIntoView({ inline: 'center', block: 'nearest', behavior: 'smooth' }) },
      eraList: () => { const E = (HOME || {}).eras || [], LV = (HOME || {}).levels || []; return E.map((e, i) => { const l = LV.filter(x => x.era === i); return { i, numeral: e.numeral, title: e.title, total: l.length, done: l.filter(x => x.state === 'done').length, now: l.some(x => x.state === 'now'), open: l.some(x => x.state === 'done' || x.state === 'now'), soon: l.length > 0 && l.every(x => x.state === 'soon'), cur: i === era } }) },
      eraInfo: () => { const E = (HOME || {}).eras || []; return { cur: E[era], prev: E[era - 1], next: E[era + 1] } } });
    const focus = (lv.find(l => l.state === 'now') || lv.find(l => l.due) || doneE[doneE.length - 1] || lv[0] || {}).n;
    if (mapOk) MAP3D.show(lv, focus);
  }
  $('#eras').addEventListener('click', e => { const b = e.target.closest('button[data-e]'); if (!b) return; era = +b.dataset.e; renderMap(); b.scrollIntoView({ inline: 'center', block: 'nearest', behavior: 'smooth' }) });
  $('#rv').addEventListener('click', () => { const d = (HOME.levels || []).find(l => l.due); if (d) openLevel(d.n, true) });
  $('#mb').addEventListener('click', () => call('close'));
  // Sound on/off for this phone (TOB Life Settings can turn sounds off for everyone; then the button hides).
  const SND_ON = '<svg viewBox="0 0 24 24"><path d="M4 9v6h4l5 4V5L8 9H4z"/><path d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12"/></svg>', SND_OFF = '<svg viewBox="0 0 24 24"><path d="M4 9v6h4l5 4V5L8 9H4z"/><path d="M17 9l5 6M22 9l-5 6"/></svg>';
  { const ml = $('#mlt'); if (ml) ml.textContent = t('mapLoading') }
  window.lifeSndBtns = () => sndBtns();
  function sndBtns() { for (const b of document.querySelectorAll('.snd')) { b.hidden = !SOUND.enabled(); b.innerHTML = SOUND.muted() ? SND_OFF : SND_ON; b.setAttribute('aria-label', t(SOUND.muted() ? 'soundOn' : 'soundOff')) } }
  document.addEventListener('click', e => { const b = e.target.closest('.snd'); if (!b) return; e.stopPropagation(); SOUND.setMuted(!SOUND.muted()); sndBtns() }, true);

  // ---- The level ----
  let PF = null;
  // A long press anywhere must not select text or open a menu (both make the phone buzz).
  document.addEventListener('contextmenu', e => { if (!e.target.closest('input,textarea')) e.preventDefault() }); document.addEventListener('selectstart', e => { if (!e.target.closest('input,textarea')) e.preventDefault() });
  const cv = $('#cv'), lf = $('#lf'), lp = $('#lp'), sp = $('#spots'), stgEl = $('#stg'), fdv = $('#fdv'), tcEl = $('#tc'), lh = $('#lh');
  let R = null;
  try { R = new T.WebGLRenderer({ canvas: cv, antialias: true }); R.setPixelRatio(Math.min(1.75, devicePixelRatio || 1)); R.shadowMap.enabled = true; PF = L.perf(R, 'scene'); R.shadowMap.type = T.PCFSoftShadowMap; R.toneMapping = T.ACESFilmicToneMapping; R.toneMappingExposure = 1.08 } catch (e) { R = null }
  let S = null, VS = null, road = null, VIG = [], cam = new T.PerspectiveCamera(50, 1, .1, 140), vcam = new T.PerspectiveCamera(55, 1, .1, 140);
  const P = V(0, 0), Lk = V(0, 0), FP = V(0, 0), FL = V(0, 0), PV = V(0, 0), YAX = V(0, 1, 0), FL2 = FILMS.FL2;
  const SH = V(0, 0), SHP = V(0, 0), UP35 = V(0, .35, 0);
  let CP = V(0, 0), CT = V(0, 0), TMP = V(0, 0), camV = null, lastDt = .016, flySide = 1;
  let W = 0, Hh = 0, last = 0, vt = 0, tr = 0, focus = false, fcam = null, fk = 0, running = false;
  let N = 5, lv = 0, seen = new Set(), vg = 0, picked = [], bad = -1, slips = 0, mi = 0, mtry = 0, mt = [], mmsg = '', ri = 0, rslips = 0, playing = -1, review = false, weak = new Set(), thumbs = [], result = null;
  let spotEls = [], segs = [], actEls = [], tagEls = [];
  // Looking around the road: the camera orbits a point (CV now, CD wanted). Tap, pinch and drag move it.
  const CV = { t: V(0, 0), d: 10, y: 0, p: .4 }, CD = { t: V(0, 0), d: 10, y: 0, p: .4 }, OV = V(0, 0), RC = new T.Raycaster(), NDC = new T.Vector2();
  let looking = false, camInit = false, ovD = 10, found = new Set(), kinds = 0, bub = null, coached = false;
  const bubEl = document.createElement('div'); bubEl.className = 'bub'; lf.append(bubEl);
  const fdEl = document.createElement('div'); fdEl.className = 'fd'; lf.append(fdEl);
  const wrEl = document.createElement('button'); wrEl.className = 'wr'; wrEl.dataset.a = 'whole'; lf.append(wrEl);
  const SPK = '<svg viewBox="0 0 24 24" class="ic"><path d="M4 9v6h4l5 4V5L8 9zM16 9a4 4 0 010 6"/></svg>', XS = '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>';
  const HAND = '<svg viewBox="0 0 24 24"><path d="M9 11V5a1.5 1.5 0 013 0v5M12 10V8.5a1.5 1.5 0 013 0V11M15 10.5a1.5 1.5 0 013 0V15a6 6 0 01-6 6h-1a5 5 0 01-4-2l-3-4a1.5 1.5 0 012.3-1.9L9 15"/></svg>';
  const nm = k => { if (!k) return ''; const n = LV && LV.names ? LV.names[k] : null; if (n) return n; if (String(k).startsWith('ref:')) return (LV.refs || {})[k.slice(4)] || ((window.LIFE_LANG || 'en').startsWith('en') ? k.slice(4) : ''); return '' };

  function disposeLevel() {
    running = false; fadeAll(); fitD = 0; FILMS.clearFlames(); if (S) L.forget(S); if (VS) L.forget(VS); for (const v of VIG) L.dispose(v.g); VIG = []; if (S) S.traverse(n => { if (n.geometry && !L.isShared(n.geometry)) n.geometry.dispose(); if (n.material) (Array.isArray(n.material) ? n.material : [n.material]).forEach(x => x.dispose()) }); S = null; VS = null; road = null; thumbs = [];
    looking = false; camInit = false; OV.set(0, 0, 0); found = new Set(); bub = null; bubEl.classList.remove('on'); fdEl.classList.remove('on'); lf.classList.remove('look');
    sp.innerHTML = ''; spotEls = []; segs = []; actEls.forEach(a => a.remove()); tagEls.forEach(a => a.remove()); actEls = []; tagEls = []
  }
  async function openLevel(n, asReview) {
    if (!R) { toast(t('no3d')); return }
    showView('level'); lp.innerHTML = `<p class="ld">${esc(t('loading'))}</p>`; stgEl.innerHTML = ''; lh.querySelector('b').textContent = t('level', { n }); lh.querySelector('small').textContent = '';
    const d = await call('level', { n, review: !!asReview });
    if (!d || !d.moments || !d.moments.length) { lp.innerHTML = `<p class="ld">${esc(t('offline'))}</p><div class="row"><button class="pb s" data-a="map">${esc(t('toMap'))}</button><button class="pb" data-a="retry" data-n="${n}">${esc(t('retry'))}</button></div>`; return }
    if (window.MODELS) await MODELS.ready; // Real animals (if switched on) are ready before the road is built.
    disposeLevel(); LV = d; N = d.moments.length;
    lh.querySelector('b').textContent = `${t('level', { n: d.n })} · ${d.title}`; lh.querySelector('small').textContent = d.refs || '';
    S = new T.Scene(); road = ROAD.build(S, d.road || {}, d.moments); cam.fov = road.fov || 50; S.environment = L.env(R, (d.road || {}).kit === 'christmas' ? 'night' : ((d.road || {}).time || 'day'));
    VS = new T.Scene(); VIG = d.moments.map((m, i) => { const v = FILMS.build(VS, m.film || {}, i); FILMS.dress(v); return v });
    // The lights, numbered in story order, and the dotted path that joins them.
    const SVGN = 'http://www.w3.org/2000/svg', spl = document.createElementNS(SVGN, 'svg'); spl.setAttribute('class', 'spl'); segs = d.moments.slice(1).map(() => { const p = document.createElementNS(SVGN, 'path'); spl.append(p); return p }); sp.append(spl);
    spotEls = d.moments.map((m, i) => { const b = document.createElement('button'); b.className = 'spot'; b.dataset.i = i; b.setAttribute('aria-label', t('moment', { i: i + 1, n: N })); const lab = nm(m.name); b.innerHTML = `<i><b>${i + 1}</b><svg viewBox="0 0 24 24"><path d="M5 12l5 5 9-10"/></svg></i>${lab ? `<em>${esc(lab)}</em>` : ''}`; sp.append(b); return b });
    actEls = [0, 1, 2, 3].map(i => { const b = document.createElement('button'); b.className = 'act'; b.dataset.a = 'act'; b.dataset.i = i; b.setAttribute('aria-label', t('tapHere')); b.innerHTML = HAND; lf.append(b); return b });
    tagEls = [0, 1, 2, 3, 4, 5].map(() => { const x = document.createElement('div'); x.className = 'tag'; lf.append(x); return x });
    lifeReset(); review = !!d.review; if (review) { lv = 2; for (let i = 0; i < N; i++) seen.add(i) }
    kinds = new Set(L.touches().filter(e => rootOf(e.o) === S).map(e => e.kind)).size; wrEl.innerHTML = `<svg viewBox="0 0 24 24"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg>${esc(t('wholeRoad'))}`;
    W = 0; running = true; last = 0; requestAnimationFrame(loop); lifeRender();
    if (!coached) { coached = true; setTimeout(() => { if (LV && !vg) toast(t('tipTouch')) }, 1800) }
  }
  const rootOf = o => { while (o.parent) o = o.parent; return o };
  const seenBy = o => { for (let n = o; n; n = n.parent) if (!n.visible) return false; return true };
  // Where on the screen a touchable thing is, and how big it looks there.
  const OS = V(0, 0);
  function onScreen(e, w, h, up) { const a = e.o.localToWorld(OS.set(0, up == null ? e.y : up, 0)), d = a.distanceTo(cam.position); PV.copy(a).project(cam); if (PV.z > 1 || PV.z < -1) return null; const ppu = h / (2 * Math.tan(cam.fov * Math.PI / 360) * d); return { x: (PV.x + 1) / 2 * w, y: (1 - PV.y) / 2 * h, s: ppu, d, p: a.clone() } }
  // What was touched: the thing under the finger, or the nearest touchable thing close to it.
  function pick(x, y) {
    const w = cv.clientWidth, h = cv.clientHeight; NDC.set(x / w * 2 - 1, -(y / h) * 2 + 1); RC.setFromCamera(NDC, cam); RC.camera = cam;
    let hit = null; for (const q of RC.intersectObjects(S.children, true)) { if (q.object.isSprite || q.object.isPoints || q.object.isLineSegments || !seenBy(q.object)) continue; hit = q; break }
    let e = null; if (hit) { for (let n = hit.object; n; n = n.parent) if (n.userData.tk) { e = n.userData.tk; break } }
    if (!e) { let best = 1e9; for (const c of L.touches()) { if (rootOf(c.o) !== S || !seenBy(c.o)) continue; const o = onScreen(c, w, h); if (!o) continue; const r = Math.max(26, c.r * o.s), dd = Math.hypot(o.x - x, o.y - y); if (dd < r && dd / r + o.d * .004 < best) { best = dd / r + o.d * .004; e = c } } }
    return { e, pt: hit ? hit.point.clone() : null }
  }
  const SIDE = new Set(['dog', 'hen', 'camel', 'deer', 'goat', 'gazelle', 'donkey', 'sheep', 'boat']);
  const DIST = { person: 3, child: 2.6, story: 3, angel: 4, seller: 3, tree: 5.5, house: 6.5, water: 6.5, camel: 4.5, boat: 5, sheep: 3.2, net: 3.6, well: 4, stall: 4, deer: 3.6, goat: 3.2, gazelle: 3.6, hen: 2.4, dog: 2.6, doves: 3, donkey: 3.6, duck: 4, bird: 3.4, fire: 3.4, fisher: 3.6, teller: 3.4, napper: 3, ball: 3.4, butterfly: 2.6 };
  function lookAt(pt, d) { if (!looking) { CD.y = CV.y; CD.p = CV.p } looking = true; CD.t.copy(pt); CD.d = d; CD.p = Math.min(.75, Math.max(.36, CD.p)); lf.classList.add('look') }
  function wholeRoad() { looking = false; lf.classList.remove('look'); bub = null; bubEl.classList.remove('on') }
  function say(e) { const lines = String(t('say_' + (e.say || e.kind))).split('|'), s = lines[(e.n - 1) % lines.length]; if (!s || s === 'say_' + (e.say || e.kind)) return; bubEl.textContent = s; bub = { e, until: vt + 2.9 }; bubEl.classList.remove('on'); void bubEl.offsetWidth; bubEl.classList.add('on') }
  const POPS = { child: '💛', net: '💛', doves: '🤍', dog: '💛', hen: '💛', sheep: '💛', story: '✨', angel: '✨', seller: '✨', stall: '✨', ball: '⭐', teller: '✨' };
  function pops(x, y, ch, n) { for (let i = 0; i < n; i++) { const d = document.createElement('span'); d.className = 'pop'; d.textContent = ch; d.style.left = x + 'px'; d.style.top = y + 'px'; d.style.setProperty('--dx', ((i - (n - 1) / 2) * 22 + (Math.random() - .5) * 10) + 'px'); d.style.animationDelay = (i * .08) + 's'; lf.append(d); setTimeout(() => d.remove(), 1700) } }
  function tapRing(x, y) { const d = document.createElement('i'); d.className = 'tapr'; d.style.left = x + 'px'; d.style.top = y + 'px'; lf.append(d); setTimeout(() => d.remove(), 600) }
  function touchAt(x, y) {
    tapRing(x, y); const { e, pt } = pick(x, y);
    // A tap only touches: the camera stays where the fingers put it (pinch to come close).
    if (!e) return;
    L.poke(e, pt); SOUND.tap(e.kind, e.say); say(e); const w = cv.clientWidth, h = cv.clientHeight, o = onScreen(e, w, h, e.by); if (o && POPS[e.kind]) pops(o.x, o.y - 10, POPS[e.kind], 3);
    if (e.light != null) hintSpot(e.light);
    if (!found.has(e.kind)) { found.add(e.kind); fdEl.innerHTML = `✨ ${esc(t('found', { n: found.size, t: kinds }))}`; fdEl.classList.remove('on'); void fdEl.offsetWidth; fdEl.classList.add('on', 'new'); clearTimeout(fdEl._t); fdEl._t = setTimeout(() => fdEl.classList.remove('new'), 2400) }
  }
  // Fingers on the road: tap to touch and fly there, pinch to come close or go back, drag to look around.
  const PT = new Map(); let g0 = null, fvx = 0, fvy = 0;
  const canTouch = () => LV && road && !vg && fk < .02 && !lf.classList.contains('dim');
  cv.style.touchAction = 'none';
  cv.addEventListener('pointerdown', ev => { if (!canTouch()) return; cv.setPointerCapture(ev.pointerId); PT.set(ev.pointerId, { x: ev.clientX, y: ev.clientY }); if (PT.size === 1) g0 = { x: ev.clientX, y: ev.clientY, t: performance.now(), moved: false, px: ev.clientX, py: ev.clientY }; else if (PT.size === 2) { const [a, b] = [...PT.values()]; g0 = Object.assign(g0 || {}, { pinch: Math.hypot(a.x - b.x, a.y - b.y), mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2, moved: true }) } fvx = fvy = 0 });
  cv.addEventListener('pointermove', ev => {
    if (!PT.has(ev.pointerId) || !g0) return; PT.set(ev.pointerId, { x: ev.clientX, y: ev.clientY }); const r = cv.getBoundingClientRect();
    if (PT.size >= 2) { const [a, b] = [...PT.values()], d = Math.hypot(a.x - b.x, a.y - b.y), mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2; if (g0.pinch) zoomBy(d / g0.pinch, mx - r.left, my - r.top); if (g0.mx != null) panBy(mx - g0.mx, my - g0.my); g0.pinch = d; g0.mx = mx; g0.my = my; return }
    const dx = ev.clientX - g0.px, dy = ev.clientY - g0.py; g0.px = ev.clientX; g0.py = ev.clientY; g0.lt = performance.now(); if (Math.hypot(ev.clientX - g0.x, ev.clientY - g0.y) > 9) g0.moved = true; if (!g0.moved) return;
    if (looking) { CD.y -= dx * .008; CD.p = Math.min(1.25, Math.max(.12, CD.p + dy * .005)) } else panBy(dx, dy); fvx = dx; fvy = dy;
  });
  const up = ev => { if (!PT.has(ev.pointerId)) return; PT.delete(ev.pointerId); if (PT.size && g0) { const q = [...PT.values()][0]; g0.px = q.x; g0.py = q.y; g0.pinch = 0; g0.mx = null; if (PT.size >= 2) { const [a, b] = [...PT.values()]; g0.pinch = Math.hypot(a.x - b.x, a.y - b.y); g0.mx = (a.x + b.x) / 2; g0.my = (a.y + b.y) / 2 } } if (PT.size === 0 && g0) { if (!g0.moved || g0.pinch || performance.now() - (g0.lt || 0) > 90) fvx = fvy = 0; const r = cv.getBoundingClientRect(); if (!g0.moved && performance.now() - g0.t < 450 && canTouch()) touchAt(g0.x - r.left, g0.y - r.top); g0 = null } };
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
  cv.addEventListener('wheel', ev => { if (!canTouch()) return; ev.preventDefault(); const r = cv.getBoundingClientRect(); zoomBy(Math.exp(-ev.deltaY * .0016), ev.clientX - r.left, ev.clientY - r.top) }, { passive: false });
  function panBy(dx, dy) { const k = CV.d * .0024, cy = Math.cos(CV.y), sy = Math.sin(CV.y), mx = -(cy * dx - sy * dy) * k, mz = -(-sy * dx - cy * dy) * k; if (looking) { CD.t.x = Math.max(-12, Math.min(12, CD.t.x + mx)); CD.t.z = Math.max(-34, Math.min(12, CD.t.z + mz)) } else { OV.x = Math.max(-7, Math.min(7, OV.x + mx)); OV.z = Math.max(-24, Math.min(5, OV.z + mz)) } }
  function zoomBy(f, x, y) {
    if (!looking) { if (f <= 1) return; let { pt } = pick(x, y); if (!pt) pt = CV.t.clone(); looking = true; lf.classList.add('look'); const o = PV.copy(cam.position).sub(pt), d = o.length(); CV.t.copy(pt); CV.d = d; CV.y = Math.atan2(o.x, o.z); CV.p = Math.asin(o.y / d); CD.t.copy(pt); CD.d = d; CD.y = CV.y; CD.p = CV.p }
    CD.d = Math.max(1.3, Math.min(ovD * 1.02, CD.d / f)); if (f < 1 && CD.d >= ovD * .98) wholeRoad()
  }
  function backToMap() { try { SOUND.unduck(); SOUND.music(false); call('stop_speaking') } catch (_) { } disposeLevel(); LV = null; showView('map'); refreshHome() }
  async function refreshHome() { const h = await call('home'); if (h) { HOME = h; renderMap() } }

  // Where light i sits, and where the camera flies to see it close.
  function spotAt(i) { const m = LV.moments[i], a = m.at; if (Array.isArray(a)) return FL2.set(a[0], a[1], a[2]); const f = road.spots[a] || road.spots['s' + i]; return f ? f() : FL2.set(0, 2, -i * 6) }
  function nearLight(i) { const m = LV.moments[i], fg = road.figs && road.figs[i]; if (fg && m.fly !== 'stable') { const c = fg.c.clone(); return { p: c.clone().add(fg.d.clone().multiplyScalar(2.7)).add(V(0, .45, 0)), t: c.clone().add(V(0, .24 * 2.74, 0)) } } if (m.fly === 'stable' && road.flyStable) { const B = road.flyStable, d = B.p.distanceTo(B.l); return { p: B.p.clone(), t: B.l.clone().add(V(0, .24 * d, 0)) } } const T2 = spotAt(i).clone(); return { p: T2.clone().add(road.cam.p.clone().sub(T2).setLength(4)), t: T2.clone().add(V(0, .96, 0)) } }
  // The warm glow that covers a change of scene, like flying into the light.
  // Iris: warm light grows out of a point (the light you tapped) until it fills the screen, the scene changes behind
  // it, then a hole opens from the same point and the new scene shows through. Driven by frames, so it never jumps.
  const ezIn = q => q * q * q, ezOut = q => 1 - Math.pow(1 - q, 3);
  function tween(sec, f, done) { const t0 = performance.now(); const st = n => { const q = Math.min(1, (n - t0) / 1000 / sec); f(q); if (q < 1) requestAnimationFrame(st); else if (done) done() }; requestAnimationFrame(st) }
  function iris(fn, s, at) {
    const w = lf.clientWidth || innerWidth, h = lf.clientHeight || innerHeight, x = at ? at[0] : w / 2, y = at ? at[1] : h * .45, R = Math.hypot(Math.max(x, w - x), Math.max(y, h - y)) + 90;
    const set = (r, open) => { const m = open ? `radial-gradient(circle at ${x}px ${y}px,#0000 ${r}px,#000 ${r + 80}px)` : `radial-gradient(circle at ${x}px ${y}px,#000 ${r}px,#0000 ${r + 80}px)`; fdv.style.webkitMaskImage = m; fdv.style.maskImage = m };
    fdv.style.transition = 'none'; fdv.style.background = `radial-gradient(circle at ${x}px ${y}px,#fffaf0,#ffe2a0 22%,#e0a060 60%,#5a3040)`; set(-80, false); fdv.style.opacity = 1;
    tween(.42, q => set(-80 + (R + 80) * ezIn(q), false), () => { set(R + 200, false); fn(); requestAnimationFrame(() => requestAnimationFrame(() => tween(s + .15, q => set(-80 + (R + 80) * ezOut(q), true), () => { fdv.style.opacity = 0; fdv.style.webkitMaskImage = fdv.style.maskImage = '' }))) })
  }
  const lightPt = i => { cam.updateMatrixWorld(); PV.copy(spotAt(i)).project(cam); if (PV.z > 1 || Math.abs(PV.x) > 1.2 || Math.abs(PV.y) > 1.2) return null; return [(PV.x + 1) / 2 * cv.clientWidth, (1 - PV.y) / 2 * cv.clientHeight] };
  function melt(fn, s) { fdv.style.transition = 'opacity .3s ease-in'; fdv.style.opacity = 1; setTimeout(() => { fn(); requestAnimationFrame(() => { fdv.style.transition = `opacity ${s}s ease-out`; fdv.style.opacity = 0 }) }, 300) }
  function swapTo(n, then) {
    const go = () => { vg = n; SOUND.music(n > 0); if (n) VIG[n - 1].in0 = vt; if (then) then(); lifeRender() };
    if (n > 0 && vg === 0) { fcam = nearLight(n - 1); focus = true; setTimeout(() => iris(() => { go(); focus = false; fk = 0 }, .6, lightPt(n - 1)), LV.moments[n - 1].fly === 'stable' ? 1350 : (road.figs && road.figs[n - 1] ? 1900 : 800)); return }
    if (n === 0 && vg > 0) { fcam = nearLight(vg - 1); focus = false; iris(() => { go(); fk = 1 }, .7); return }
    iris(go, .5)
  }
  const pr = (v, i) => { const s = v.st.t[i]; return s == null ? 0 : Math.min(1, Math.max(0, (vt - s) / v.dur)) };
  const allDone = v => v.acts.every((_, i) => v.st.t[i] != null);
  const doneP = v => allDone(v) && v.acts.length ? Math.min(1, Math.max(0, (vt - Math.max(...v.st.t)) / 2.6 - v.dur / 2.6)) : (v.acts.length ? 0 : Math.min(1, Math.max(0, (vt - (v.in0 || 0)) / 2.6)));

  // The verse in 4 or 5 pieces: by words, or by letters where the language has no spaces.
  function chunkV(s) { s = String(s || '').replace(/[“”"]/g, '').trim(); const w = s.split(/\s+/); if (w.length < 4) { const a = [...s], k = Math.ceil(a.length / 4) || 1, o = []; for (let i = 0; i < a.length; i += k) o.push(a.slice(i, i + k).join('')); return o.length ? o : [s] } const n = w.length < 12 ? 4 : 5, out = []; let i = 0; for (let k = 0; k < n; k++) { const e = Math.round(w.length * (k + 1) / n); out.push(w.slice(i, e).join(' ')); i = e } return out.filter(Boolean) }
  function mix(n) { const o = [...Array(n).keys()]; for (let i = 0; i < n; i++) { const j = (i * 3 + 1) % n;[o[i], o[j]] = [o[j], o[i]] } if (n > 1 && o.every((x, i) => x === i)) o.reverse(); return o }
  function subt(s, v) { s = String(s || '').replace(/[“”"]/g, ''); const sp2 = s.split(' ').length > 3, w = sp2 ? s.split(' ') : [...s], J = sp2 ? ' ' : '', k = v.acts.filter((_, i) => v.st.t[i] != null).length, n = v.acts.length ? Math.round(w.length * k / v.acts.length) : w.length; return `<b>${esc(w.slice(0, n).join(J))}</b>${J}${esc(w.slice(n).join(J))}` }
  function openFilm(i) { const v = VIG[i]; v.st.t = []; v.auto = false; v.done = !v.acts.length; v.bi = 0; v.bad = -1; v.chunks = chunkV(LV.moments[i].text); v.ord = mix(v.chunks.length); swapTo(i + 1); if (!v.acts.length) setTimeout(() => lifeRender(), 2000) }

  function settings() { return Object.assign({ unlock: 80, order: 30, order_slip: 6, match: 35, retell: 35, retell_slip: 7 }, (LV && LV.settings) || {}) }
  function score() { const s = settings(), per = s.match / Math.max(1, LV.match.length); let m = 0; for (const x of mt) m += x === 1 ? per : x === 2 ? per * .43 : per * .14; const o = Math.max(0, s.order - s.order_slip * slips), r = Math.max(0, s.retell - s.retell_slip * rslips); m = Math.round(m); return { o, m, r, all: Math.min(100, o + m + r) } }
  function lifeReset() { lv = 0; seen = new Set(); vg = 0; picked = []; bad = -1; slips = 0; mi = 0; mtry = 0; mt = []; mmsg = ''; ri = 0; rslips = 0; playing = -1; review = false; weak = new Set(); result = null; for (const v of VIG) { v.st.t = []; v.done = false } }
  const MQ = () => review ? Math.min(LV.review_n || 3, LV.match.length) : LV.match.length;
  const PINS = { east: [64, 9], jerusalem: [24, 15], bethlehem: [26, 23], nazareth: [30, 5], galilee: [32, 4], egypt: [4, 42], judea: [22, 20], wilderness: [34, 24], temple: [24, 15], babylon: [68, 4], heaven: [40, 2], jordan: [34, 15], cana: [29, 4], capernaum: [35, 2], samaria: [27, 10], bethany: [26, 16], jericho: [31, 17], gadara: [38, 6], tyre: [27, 0], caesarea: [33, 0], emmaus: [21, 16], golgotha: [23, 15], gethsemane: [25, 15] };
  const mapSvg = pin => { const p = PINS[pin]; return `<svg class="mm" viewBox="0 0 70 46" aria-hidden="true"><path class="cst" d="M14 0C12 10 9 22 3 34L0 46"/><path class="rt" d="M33 3C33 10 29 20 30 28"/><circle class="lk" cx="33" cy="6" r="2.4"/><circle class="lk" cx="30" cy="30" r="2.6"/><circle cx="24" cy="15" r="2"/><circle cx="26" cy="23" r="1.6"/><circle cx="30" cy="5" r="1.6"/>${p ? `<circle class="pn" cx="${p[0]}" cy="${p[1]}" r="4.6"/>` : ''}</svg>` };

  let lpKey = '';
  // A spark flies from the verse to the light you matched; the light bursts when it lands.
  function spark(b) {
    const q = lp.querySelector('q') || lp, r0 = lf.getBoundingClientRect(), r1 = q.getBoundingClientRect(), r2 = b.getBoundingClientRect(), d = document.createElement('i'); d.className = 'spark'; lf.append(d);
    const x0 = r1.left + r1.width / 2 - r0.left, y0 = r1.top + 12 - r0.top, x1 = r2.left + r2.width / 2 - r0.left, y1 = r2.top + r2.height / 2 - r0.top;
    const an = d.animate([{ transform: `translate(${x0}px,${y0}px) scale(.5)`, opacity: 0 }, { transform: `translate(${(x0 + x1) / 2}px,${Math.min(y0, y1) - 70}px) scale(1.3)`, opacity: 1, offset: .5 }, { transform: `translate(${x1}px,${y1}px) scale(.8)`, opacity: 1 }], { duration: 700, easing: 'cubic-bezier(.45,0,.2,1)' });
    an.onfinish = () => { d.remove(); burst(b) }
  }
  const burst = b => { b.classList.remove('burst'); void b.offsetWidth; b.classList.add('burst'); setTimeout(() => b.classList.remove('burst'), 900) };
  function lifeRender() {
    if (!LV) return; const M = LV.moments;
    stgEl.innerHTML = [0, 1, 2, 3].map(i => `<span class="${i < lv ? 'ok' : i === lv ? 'on' : ''}">${i < lv ? '✓ ' : ''}${esc(t('st' + i))}</span>`).join('');
    const m0 = vg ? M[vg - 1] : null, place = m0 ? nm(m0.place) : '';
    tcEl.innerHTML = vg ? `<button class="x" data-a="close" aria-label="${esc(t('close'))}">${XS}</button><div class="tx">${place ? `<b>${esc(place)}</b>` : ''}<small><i></i>${esc(m0.show || m0.ref)} · ${t('ofN', { i: vg, n: N })}</small></div>${mapSvg(m0.pin)}` : '';
    lf.classList.toggle('movie', !!vg); sp.classList.toggle('show', !vg && (lv === 0 || lv === 2 || lv === 3)); sp.classList.toggle('ord', lv === 0); sp.classList.toggle('quiz', lv === 2 || lv === 3); lf.classList.toggle('dim', !vg && (lv === 1 || lv === 4));
    const nx0 = [...Array(N).keys()].find(i => !seen.has(i)); for (const b of spotEls) { const i = +b.dataset.i; b.classList.toggle('got', lv === 0 ? seen.has(i) : lv === 3 && i < ri); b.classList.toggle('weak', lv === 0 && weak.has(i)); b.classList.toggle('nx', lv === 0 && i === nx0); b.classList.toggle('lock', lv === 0 && !seen.has(i) && i > nx0) }
    const QN = MQ(); let h = '';
    if (vg && playing >= 0) { const s = M[playing]; h = `<small class="k">${t('ofN', { i: ri, n: N })}</small><q>${esc(s.text)}</q><small>${esc(s.show || s.ref)}</small>` }
    else if (vg) {
      const v = VIG[vg - 1], s = M[vg - 1];
      if (v.done && v.bi < v.chunks.length) h = `<small class="k">${esc(t('build', { i: v.bi, n: v.chunks.length }))}</small><p class="vb">${esc(v.chunks.slice(0, v.bi).join(' '))}<span class="gap"></span></p><div class="ch">${v.ord.filter(k => k >= v.bi).map(k => `<button data-a="chunk" data-i="${k}" class="${v.bad === k ? 'no' : ''}">${esc(v.chunks[k])}</button>`).join('')}</div><div class="row"><button class="pb s" data-a="listen">${SPK}${esc(t('hear'))}</button><small>${esc(s.show || s.ref)}</small></div>`;
      else if (v.done) h = `<q>${esc(s.text)}</q><div class="also"><span class="rf">${esc(s.show || s.ref)}</span>${(s.also || []).map(r => `<button data-a="ref" data-r="${esc(r.ref)}">${esc(t('readAlso', { r: r.show || r.ref }))}</button>`).join('')}</div><small>${esc(t('fromBible'))}</small><div class="row"><button class="pb s" data-a="listen">${SPK}${esc(t('listen'))}</button><button class="pb" data-a="go">${esc(vg < N ? t('nextBtn') : t('finishStory'))}</button></div>`;
      else h = `<p class="sb">${subt(s.text, v)}</p><div class="mv"><div class="d5">${v.acts.map((_, k) => `<i class="${v.st.t[k] != null ? 'on' : ''}"></i>`).join('')}</div><span class="tapi">${HAND}</span></div>`
    }
    else if (lv === 0) { if (!thumbs.length) makeThumbs(); const n = seen.size, nx = nx0, lab = nx != null ? nm(M[nx].name) : ''; h = `<small class="k">${esc(t('stage', { i: 1, s: t('st0') }))} · ${esc(t('moments', { n, t: N }))}</small><h3>${esc(n < N ? (n ? (lab ? t('nextLightN', { n: nx + 1, s: lab }) : t('nextLight', { n: nx + 1 })) : t('follow')) : t('seenAll'))}</h3><p>${esc(mmsg || (n < N ? (n ? t('pathHint') : t('startHint')) : t('orderNow')))}</p><div class="d5">${[...Array(N).keys()].map(i => `<i class="${seen.has(i) ? 'on' : ''}"></i>`).join('')}</div><div class="row">${n < N ? `<button class="pb s" data-a="hint">${esc(t('showWhere'))}</button>` : `<button class="pb" data-a="next">${esc(t('toOrder'))}</button>`}</div>` }
    else if (lv === 1) { const d = picked.length === N; h = `<small class="k">${esc(t('stage', { i: 2, s: t('st1') }))}</small><h3>${esc(d ? t('orderOk') : t('orderT'))}</h3><p>${esc(d ? t('orderDone') : t('orderHint'))}</p><div class="og" style="--n:${N > 4 ? 3 : 2}">${LV.order.map(i => { const p = picked.indexOf(i); return `<button data-a="pick" data-i="${i}" class="${p >= 0 ? 'on' : ''}${bad === i ? ' no' : ''}" aria-label="${esc(t('moment', { i: '?', n: N }))}"><img alt="" src="${thumbs[i] || ''}"><b>${p >= 0 ? p + 1 : ''}</b></button>` }).join('')}</div>${d ? `<div class="row"><button class="pb" data-a="next">${esc(t('toMatch'))}</button></div>` : ''}` }
    else if (lv === 2) { const d = mi >= QN, s = M[LV.match[Math.min(mi, QN - 1)]]; h = d ? `<small class="k">${esc(review ? t('rq') : t('stage', { i: 3, s: t('st2') }))}</small><h3>${esc(t('matched', { n: QN }))}</h3><p>${esc(review ? t('still') : t('matchDone'))}</p><div class="row"><button class="pb" data-a="next">${esc(review ? t('finish') : t('toRetell'))}</button></div>` : `<small class="k">${esc(review ? t('rq') : t('stage', { i: 3, s: t('st2') }))} · ${esc(t('ofN', { i: mi + 1, n: QN }))}</small><q>${esc(s.text)}</q><small>${esc(s.show || s.ref)}</small><p class="mh">${esc(mmsg || t('matchHint'))}</p><div class="bar"><i style="width:${mi / QN * 100}%"></i></div>` }
    else if (lv === 3) { h = ri >= N ? `<small class="k">${esc(t('stage', { i: 4, s: t('st3') }))}</small><h3>${esc(t('told'))}</h3><div class="d5">${'<i class="on"></i>'.repeat(N)}</div><div class="row"><button class="pb" data-a="next">${esc(t('seeScore'))}</button></div>` : `<small class="k">${esc(t('stage', { i: 4, s: t('st3') }))}</small><h3>${esc(t('retellT'))}</h3><p>${esc(mmsg || t('retellHint'))}</p><div class="d5">${[...Array(N).keys()].map(i => `<i class="${i < ri ? 'on' : ''}"></i>`).join('')}</div>` }
    else h = donePanel();
    lp.innerHTML = h;
    const key = lv + '|' + vg + '|' + (vg && VIG[vg - 1] ? (VIG[vg - 1].done ? 1 : 0) + (VIG[vg - 1].bi >= (VIG[vg - 1].chunks || []).length ? 2 : 0) : 0) + '|' + (playing >= 0);
    if (key !== lpKey && lp.animate) { lpKey = key; lp.animate([{ opacity: 0, transform: 'translateY(14px)' }, { opacity: 1, transform: 'none' }], { duration: 320, easing: 'cubic-bezier(.2,.8,.2,1)' }) }
  }
  function donePanel() {
    const s = settings(), r = result;
    if (review) { const days = r && r.next_days; return `<div class="dn"><div class="seal">${LV.n}</div><small class="k">${esc(t('checked'))}</small><h3>${esc(LV.title)}</h3><p>${!r ? esc(t('saving')) : r.next_days == null ? esc(t('reviewEnd')) : r.xp ? esc(t('reviewXp', { x: r.xp, d: days })) : esc(t('reviewNo', { d: days }))}</p>${r && r.where === 'phone' ? `<p class="nt">${esc(t(r.guest ? 'signIn' : 'phoneSaved'))}</p>` : ''}</div><div class="row"><button class="pb s" data-a="again">${esc(t('again'))}</button><button class="pb" data-a="map">${esc(t('toMap'))}</button></div>` }
    const sc = score(), ok = sc.all >= s.unlock, nx = LV.next, row = (n, v, m) => `<div><span>${esc(n)}</span><span class="bar"><i style="width:${m ? v / m * 100 : 0}%"></i></span><span>${v}/${m}</span></div>`;
    const head = ok ? (nx ? t('open', { n: nx.n }) : t('openLast')) : (nx ? t('almost', { p: s.unlock, n: nx.n }) : t('almostLast', { p: s.unlock }));
    const days = (r && r.next_days) || 1, xpl = !r ? t('saving') : ok ? (r.xp ? t('xpLine', { x: r.xp, d: days }) : t('xpLine0', { d: days })) : t('missLine');
    return `<div class="dn"><div class="seal sm">${sc.all}%</div><small class="k">${esc(head)}</small><h3>${esc(LV.title)}</h3></div><div class="mst">${row(t('scoreOrder'), sc.o, s.order)}${row(t('scoreMatch'), sc.m, s.match)}${row(t('scoreRetell'), sc.r, s.retell)}</div><p>${esc(xpl)}</p>${r && r.where === 'phone' ? `<p class="nt">${esc(t(r.guest ? 'signIn' : 'phoneSaved'))}</p>` : ''}<div class="row">${ok ? `<button class="pb s" data-a="again">${esc(t('again'))}</button>${nx && nx.has ? `<button class="pb" data-a="nextlevel" data-n="${nx.n}">${esc(t('nextLevel', { n: nx.n }))}</button>` : `<button class="pb" data-a="map">${esc(t('toMap'))}</button>`}` : `<button class="pb s" data-a="map">${esc(t('toMap'))}</button><button class="pb" data-a="study">${esc(t('study'))}</button>`}</div>`
  }
  async function finishLevel() {
    const sc = review ? null : score(); result = null; lifeRender();
    const firstRight = mt.filter(x => x === 1).length, payload = review ? { n: LV.n, kind: 'review', right: firstRight, asked: MQ(), score: Math.round(100 * firstRight / Math.max(1, MQ())) } : { n: LV.n, kind: 'play', score: sc.all, order: sc.o, match: sc.m, retell: sc.r, slips, rslips, tries: mt };
    result = (await call('result', payload)) || { where: 'phone' }; if (lv === 4) lifeRender()
  }

  // Pictures of each film's last moment, for the Order stage.
  function makeThumbs() { if (thumbs.length || !VIG.length) return; const t0 = vt; try { vt = 500; R.setScissorTest(false); R.setSize(240, 170, false); for (const v of VIG) { v.st.t = v.acts.map(() => 0); show(v); v.upd(vt, k => pr(v, k), 1); vcam.position.copy(v.s1.p); vcam.lookAt(v.s1.t); vcam.aspect = 240 / 170; vcam.updateProjectionMatrix(); R.render(VS, vcam); thumbs.push(cv.toDataURL('image/jpeg', .82)); v.st.t = []; v.upd(vt, k => pr(v, k), 0) } } catch (e) { thumbs = [] } vt = t0; W = 0 }
  function show(v) { for (const x of VIG) x.g.visible = x === v; VS.background = v.bgc || null; VS.fog = v.fog; VS.environment = L.env(R, v.envKind || 'night') }

  // ---- Taps ----
  function spotTap(b) {
    const i = +b.dataset.i, QN = MQ();
    if (lv === 0) { const nx = [...Array(N).keys()].find(k => !seen.has(k)); if (!seen.has(i) && i !== nx) { shake(b); const lab = nm(LV.moments[nx].name); mmsg = lab ? t('notYetN', { n: nx + 1, s: lab }) : t('notYet', { n: nx + 1 }); hintSpot(nx); lifeRender(); return } mmsg = ''; burst(b); openFilm(i); return }
    if (lv === 2 && mi < QN) { mtry++; if (i === LV.match[mi]) { if (lp.animate) spark(b); b.classList.add('yes'); setTimeout(() => b.classList.remove('yes'), 900); mt.push(mtry); mtry = 0; mi++; mmsg = '' } else { shake(b); if (mtry >= 2) { hintSpot(LV.match[mi]); mmsg = t('thisOne') } else mmsg = t('notThat') } lifeRender(); return }
    if (lv === 3 && playing < 0 && ri < N) { if (i === ri) { burst(b); const v = VIG[i]; v.st.t = v.acts.map((_, k) => vt + .6 + k * .8); v.auto = true; v.done = true; v.bi = 99; ri++; mmsg = ''; playing = i; swapTo(i + 1); setTimeout(() => swapTo(0, () => { playing = -1 }), (1.6 + v.acts.length * .8 + v.dur + 1.4) * 1000) } else { rslips++; shake(b); mmsg = t('retellNo'); lifeRender() } }
  }
  const shake = b => { b.classList.remove('no'); void b.offsetWidth; b.classList.add('no') };
  const hintSpot = i => { const s = spotEls[i]; if (!s) return; s.classList.add('hint'); setTimeout(() => s.classList.remove('hint'), 2700) };
  function actTap(k) { const v = VIG[vg - 1], n = vg - 1; if (!v || v.st.t[k] != null) return; v.st.t[k] = vt; if (allDone(v)) setTimeout(() => { v.done = true; if (vg === n + 1) lifeRender() }, (v.dur + 1.6) * 1000); lifeRender() }
  lf.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return; if (b.classList.contains('spot')) return spotTap(b); const a = b.dataset.a;
    if (a === 'act') return actTap(+b.dataset.i);
    if (a === 'back') { if (vg) { SOUND.unduck(); call('stop_speaking'); swapTo(0); return } if (looking) return wholeRoad(); return backToMap() }
    if (a === 'whole') return wholeRoad();
    if (a === 'map') return backToMap();
    if (a === 'retry') return openLevel(+b.dataset.n);
    if (a === 'nextlevel') return openLevel(+b.dataset.n);
    if (a === 'close') { SOUND.unduck(); call('stop_speaking'); swapTo(0); return }
    if (a === 'listen') { const s = LV.moments[vg - 1]; SOUND.duck(String(s.text || '').split(/\s+/).length * .42 + 1); call('speak', { text: s.text }); return }
    if (a === 'ref') { call('open_ref', { ref: b.dataset.r }); return }
    if (a === 'go') { SOUND.unduck(); call('stop_speaking'); const nx = vg; if (nx >= N) { swapTo(0); return } mmsg = ''; swapTo(0, () => setTimeout(() => hintSpot(nx), 500)); return }
    if (a === 'chunk') { const v = VIG[vg - 1], k = +b.dataset.i; if (k === v.bi) { v.bi++; v.bad = -1; if (v.bi >= v.chunks.length) seen.add(vg - 1) } else { v.bad = k; setTimeout(() => { v.bad = -1; lifeRender() }, 450) } lifeRender(); return }
    if (a === 'hint') { const s = [...Array(N).keys()].find(i => !seen.has(i)); if (s != null) hintSpot(s); return }
    if (a === 'again') { const rv = review; lifeReset(); review = rv; if (rv) { lv = 2; for (let i = 0; i < N; i++) seen.add(i) } lifeRender(); return }
    if (a === 'study') { const w = LV.match.filter((m, k) => mt[k] > 1); lifeReset(); weak = new Set(w); lifeRender(); return }
    if (a === 'next') { const QN = MQ(); if ((lv === 0 && seen.size < N) || (lv === 1 && picked.length < N) || (lv === 2 && mi < QN) || (lv === 3 && ri < N)) return; if (lv === 0) makeThumbs(); lv = lv === 2 && review ? 4 : lv + 1; mmsg = ''; if (lv === 4) { finishLevel(); return } }
    else if (a === 'pick') { const i = +b.dataset.i; if (picked.includes(i)) return; if (i === picked.length) { picked.push(i); bad = -1; if (picked.length === N) setTimeout(() => lp.querySelectorAll('.og button').forEach(el => { const k = picked.indexOf(+el.dataset.i); setTimeout(() => { el.classList.remove('flash'); void el.offsetWidth; el.classList.add('flash') }, 120 + k * 260) }), 60) } else { bad = i; slips++; setTimeout(() => { bad = -1; if (lv === 1) lifeRender() }, 500) } }
    lifeRender()
  });
  // The phone's back button: a film goes back to the road, a level to the map, the map closes.
  window.lifeBack = () => { if (views.level.hidden && window.lifeMapFull && window.lifeMapFull()) return true; if (!views.level.hidden) { if (vg) { swapTo(0); return true } if (looking) { wholeRoad(); return true } backToMap(); return true } return false };

  // ---- Drawing ----
  // Lights must always be easy to find: the camera backs off until every light sits between the header and the
  // panel, lights too close together are pushed apart, a light off the screen waits at the edge with an arrow,
  // and trees or roofs standing in front of a light turn see-through.
  let fitD = 0, fadeT = 0; const FADED = new Map(), SP2 = [];
  function spotBox(w, h) { const top = (lh.offsetHeight || 90) + 26, pb = lp.offsetHeight && !lf.classList.contains('look') ? lp.offsetTop - 24 : h - 30; return { l: 26, r: w - 26, t: top, b: Math.max(top + 120, Math.min(h - 30, pb)) } }
  function unfade(root) { const list = FADED.get(root); if (!list) return; for (const [n, m0, m1, cs] of list) { n.material = m0; n.castShadow = cs; m1.dispose() } FADED.delete(root) }
  function fadeAll() { for (const r of [...FADED.keys()]) unfade(r) }
  function fadeOccluders() {
    if (!S) return; const want = new Set(); cam.updateMatrixWorld();
    for (const b of spotEls) { const at = spotAt(+b.dataset.i), dir = PV.copy(at).sub(cam.position), dist = dir.length(); RC.set(cam.position, dir.normalize()); RC.camera = cam; RC.far = dist - .7;
      for (const hit of RC.intersectObject(S, true)) { const o = hit.object; if (!o.visible || o.isInstancedMesh || o.isSprite || o.isPoints || o.isLine) continue; if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere(); if (o.geometry.boundingSphere.radius * o.matrixWorld.getMaxScaleOnAxis() > 5) continue; let r = o; while (r.parent && r.parent !== S) r = r.parent; want.add(r) } }
    RC.far = Infinity;
    for (const r of [...FADED.keys()]) if (!want.has(r)) unfade(r);
    for (const r of want) { if (FADED.has(r)) continue; const list = []; r.traverse(n => { if (!n.isMesh || !n.material || Array.isArray(n.material)) return; const m1 = n.material.clone(); m1.transparent = true; m1.opacity = .22; m1.depthWrite = false; list.push([n, n.material, m1, n.castShadow]); n.material = m1; n.castShadow = false }); FADED.set(r, list) }
  }
  function placeSpots(w, h) {
    if (vg || fk > .02) { sp.style.opacity = 0; return } sp.style.opacity = 1; cam.updateMatrixWorld();
    const live = lv === 0 || lv === 2 || lv === 3, B = spotBox(w, h); let out = false, room = 1e9;
    spotEls.forEach((b, k) => { PV.copy(spotAt(+b.dataset.i)).project(cam); const back = PV.z > 1; let x = (PV.x + 1) / 2 * w, y = (1 - PV.y) / 2 * h; if (back) { x = w - x; y = B.b } SP2[k] = [x, y, back]; if (back || x < B.l || x > B.r || y < B.t || y > B.b) out = true; else room = Math.min(room, x - B.l, B.r - x, y - B.t, B.b - y) });
    // Back the camera off (or come back in) so all the lights fit.
    if (live && !looking) { if (out) fitD = Math.min(ovD * 1.1, fitD + ovD * .02); else if (room > 70 && fitD > 0) fitD = Math.max(0, fitD - ovD * .006) }
    // Push apart lights that would sit on top of each other.
    for (let it = 0; it < 4; it++) for (let a = 0; a < SP2.length; a++) for (let c = a + 1; c < SP2.length; c++) { const A = SP2[a], C = SP2[c], dx = C[0] - A[0], dy = C[1] - A[1], d = Math.hypot(dx, dy); if (d < 46) { const ux = d > .1 ? dx / d : 1, uy = d > .1 ? dy / d : 0, m = (46 - d) / 2; A[0] -= ux * m; A[1] -= uy * m; C[0] += ux * m; C[1] += uy * m } }
    spotEls.forEach((b, k) => { let [x, y, back] = SP2[k]; const cx = Math.max(B.l, Math.min(B.r, x)), cy = Math.max(B.t, Math.min(B.b, y)), edge = live && (back || cx !== x || cy !== y); b.classList.toggle('edge', edge); if (edge) { b.style.setProperty('--ar', Math.atan2(y - cy, x - cx) + 'rad'); x = cx; y = cy } b.style.visibility = !live && (back || x < 0 || x > w || y < 0 || y > h) ? 'hidden' : ''; b.style.left = x + 'px'; b.style.top = y + 'px' });
    if (live && (fadeT += lastDt) > .25) { fadeT = 0; fadeOccluders() } else if (!live && FADED.size) fadeAll();
    if (lv !== 0) return; const pts = spotEls.map(b => [parseFloat(b.style.left) || 0, parseFloat(b.style.top) || 0]), nx = [...Array(N).keys()].find(i => !seen.has(i));
    segs.forEach((p, k) => { const a = pts[k], c = pts[k + 1], mx = (a[0] + c[0]) / 2, my = Math.min(a[1], c[1]) - 28; p.setAttribute('d', `M${a[0].toFixed(1)} ${a[1].toFixed(1)}Q${mx.toFixed(1)} ${my.toFixed(1)} ${c[0].toFixed(1)} ${c[1].toFixed(1)}`); p.setAttribute('class', seen.has(k) && seen.has(k + 1) ? 'dn' : seen.has(k) && k + 1 === nx ? 'nx' : 'lk') })
  }
  function vigDraw(w, h) {
    const v = VIG[vg - 1]; show(v); v.upd(vt, k => pr(v, k), doneP(v)); FILMS.flicker(vt);
    const e = ez(doneP(v)); FP.lerpVectors(v.s0.p, v.s1.p, e); FL.lerpVectors(v.s0.t, v.s1.t, e);
    // The camera leans towards whatever is happening now, then settles back.
    let kk = -1, tk = -1e9; v.st.t.forEach((t0, k) => { if (t0 != null && t0 <= vt && t0 > tk) { tk = t0; kk = k } });
    if (kk >= 0) { const ts = vt - tk, cl = q => Math.min(1, Math.max(0, q)), wv = ez(cl(ts / 1.1)) * (1 - ez(cl((ts - v.dur - (v.auto ? .2 : .9)) / 1.4))), a = v.acts[kk];
      if (wv > 0) { SH.copy(FP).sub(FL); SH.y = 0; const who = (v.ak || [])[kk] === 'c'; SH.normalize().applyAxisAngle(YAX, who ? (kk % 2 ? .42 : -.42) : 0); SHP.copy(a).addScaledVector(SH, who ? 2.3 : 3.6).add(UP35); FP.lerp(SHP, wv * .62); FL.lerp(a, wv * .7) } }
    // A crane shot to begin: high, wide and to one side, sweeping down in an arc into the scene.
    let fovAdd = 0;
    if (v.in0 != null) { const q = Math.min(1, (vt - v.in0) / 2.6), sq = 1 - q * q * q * (q * (q * 6 - 15) + 10); if (sq > 0) { TMP.copy(FP).sub(FL).applyAxisAngle(YAX, .6 * sq).multiplyScalar(1 + 1.2 * sq); FP.copy(FL).add(TMP); FP.y += 2.4 * sq * sq; FL.y += .5 * sq; fovAdd = 9 * sq } }
    // Never quite still: a slow drift and the breath of a hand-held camera.
    FP.sub(FL).applyAxisAngle(YAX, .07 * Math.sin(vt * .19)).multiplyScalar(1 - .03 * Math.sin(vt * .27)).add(FL);
    const hx = .016 * (Math.sin(vt * 1.31) + .6 * Math.sin(vt * 2.93 + 1)), hy = .012 * (Math.sin(vt * 1.73 + 2) + .5 * Math.sin(vt * 3.71)); FP.x += hx; FP.y += hy; FL.x += hx * .4; FL.y += hy * .3;
    // The eye follows a moment late, like a person working the camera.
    if (camV !== v) { CP.copy(FP); CT.copy(FL); camV = v } else { CP.lerp(FP, 1 - Math.exp(-lastDt * 7)); CT.lerp(FL, 1 - Math.exp(-lastDt * 4.5)) }
    vcam.position.copy(CP); vcam.lookAt(CT); vcam.aspect = w / h; vcam.fov = (w < h ? 58 : 46) + fovAdd; vcam.updateProjectionMatrix(); vcam.updateMatrixWorld();
    actEls.forEach((b, i) => { const a = v.acts[i]; if (!a || v.auto || v.st.t[i] != null) { b.style.display = 'none'; return } PV.copy(a).project(vcam); b.style.display = 'grid'; b.style.left = ((PV.x + 1) / 2 * w) + 'px'; b.style.top = ((1 - PV.y) / 2 * h) + 'px' });
    tagEls.forEach((el, i) => { const tg = (v.tags || [])[i], name = tg ? nm(tg[0]) : ''; if (!tg || !name) { el.classList.remove('on'); return } const s = tg[2], on = s === -1 || (s === 'all' ? doneP(v) > 0 : v.st.t[s] != null && pr(v, s) > .5); tg[1](); PV.copy(FL2).project(vcam); el.textContent = name; el.style.left = ((PV.x + 1) / 2 * w) + 'px'; el.style.top = ((1 - PV.y) / 2 * h) + 'px'; el.classList.toggle('on', on && PV.z < 1) });
    R.render(VS, vcam)
  }
  function draw(dt) {
    const w = cv.clientWidth, h = cv.clientHeight; if (!w || !h) return; if (w !== W || h !== Hh) { W = w; Hh = h; R.setSize(w, h, false) }
    vt += dt; tr += dt; lastDt = dt || .016; L.idle(vt);
    if (vg) { actEls.forEach(b => b); vigDraw(w, h); return }
    actEls.forEach(b => b.style.display = 'none'); tagEls.forEach(el => el.classList.remove('on'));
    road.tick(dt);
    { const o = PV.copy(road.cam.p).sub(road.cam.l); ovD = o.length(); if (!looking) { CD.t.copy(road.cam.l).add(OV); CD.d = ovD + fitD; CD.y = Math.atan2(o.x, o.z); CD.p = Math.asin(o.y / ovD) } }
    if (!camInit) { CV.t.copy(CD.t); CV.d = CD.d; CV.y = CD.y; CV.p = CD.p; camInit = true }
    if (!PT.size && (Math.abs(fvx) > .3 || Math.abs(fvy) > .3)) { if (looking) CD.y -= fvx * .008; else panBy(fvx, fvy); fvx *= .9; fvy *= .9 }
    { const held = PT.size > 0, k1 = 1 - Math.exp(-dt * (held ? 12 : 3)), k2 = 1 - Math.exp(-dt * (held ? 11 : 2.4)); CV.t.lerp(CD.t, k1); CV.d += (CD.d - CV.d) * k2; let dy = CD.y - CV.y; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); CV.y += dy * k2; CV.p += (CD.p - CV.p) * k2 }
    Lk.copy(CV.t); P.set(Math.sin(CV.y) * Math.cos(CV.p), Math.sin(CV.p), Math.cos(CV.y) * Math.cos(CV.p)).multiplyScalar(CV.d).add(CV.t); P.x += Math.sin(tr * .25) * .3 * Math.min(1, CV.d / ovD);
    fk += ((focus ? 1 : 0) - fk > 0 ? 1 : -1) * Math.min(Math.abs((focus ? 1 : 0) - fk), dt / 1.2);
    cam.up.set(0, 1, 0); if (fk > 0 && fcam) { const fe = ez(fk), arc = Math.sin(Math.PI * fe); FP.copy(fcam.p); FL.copy(fcam.t); FL.y -= .24 * FP.distanceTo(FL); flySide = Math.sign(FP.x - road.cam.p.x) || flySide; const d = P.distanceTo(FP); P.lerp(FP, fe); P.y += arc * Math.min(2.2, d * .16); Lk.lerp(FL, ez(Math.min(1, fk * 1.3))); cam.up.set(-flySide * .07 * arc, 1, 0).normalize() }
    cam.aspect = w / h; cam.fov = (road.fov || 50) * (w < h ? 1.12 : .9); cam.updateProjectionMatrix(); cam.position.copy(P); cam.lookAt(Lk);
    roadSound(dt); L.camAt(cam.position); placeSpots(w, h); placeBub(w, h); if (PF) PF.tick(); R.render(S, cam)
  }
  let sndT = 0;
  function roadSound(dt) {
    if ((sndT += dt) < .4) return; sndT = 0; const rd = (LV && LV.road) || {}, night = rd.time === 'night' || rd.kit === 'christmas', heaven = rd.time === 'heaven', desert = rd.land === 'desert';
    const town = (rd.marks || []).filter(m => ['village', 'temple', 'gate', 'palace', 'house', 'well', 'desk'].includes(m)).length / Math.max(1, N);
    let fire = 0, water = 0; for (const e of L.touches()) { if (rootOf(e.o) !== S) continue; if (e.kind === 'fire' || e.kind === 'camp' || e.kind === 'water') { const d = e.o.getWorldPosition(PV).distanceTo(CV.t), k = Math.max(0, 1 - d / (e.kind === 'water' ? 7 : 4)); if (e.kind === 'water') water = Math.max(water, k); else fire = Math.max(fire, k) } }
    const f = vg ? .45 : 1; // The level's look sets the mood: rain and wind in a storm, no birds in sorrow or darkness, crowds at a festival.
    const lk = rd.time, storm = lk === 'storm', still = lk === 'sorrow' || lk === 'darkness';
    SOUND.mix({ wind: (storm ? 1 : lk === 'darkness' ? .7 : desert ? .9 : heaven ? .25 : .4) * f, birds: night || heaven || storm || still ? 0 : (lk === 'dawn' ? 1 : desert ? .25 : .8) * f, night: night || lk === 'darkness' ? f * (night ? 1 : .4) : 0, town: (lk === 'festival' ? 1 : town * (night ? .3 : still ? .4 : 1)) * f, fire: fire * f, water: water * f, sea: storm ? .9 * f : 0 })
  }
  function placeBub(w, h) { if (!bub) return; if (vt > bub.until || vg) { bub = null; bubEl.classList.remove('on'); return } cam.updateMatrixWorld(); const o = onScreen(bub.e, w, h, bub.e.by != null ? bub.e.by : bub.e.y + .8); if (!o) { bubEl.style.opacity = 0; return } bubEl.style.opacity = ''; bubEl.style.left = Math.max(70, Math.min(w - 70, o.x)) + 'px'; bubEl.style.top = Math.max(110, o.y) + 'px' }
  function loop(n) { if (!running) return; const dt = Math.min(.05, last ? (n - last) / 1000 : 0); last = n; if (!document.hidden) { draw(dt); if (window.MODELS) MODELS.tick() } requestAnimationFrame(loop) }

  function toast(s) { const d = $('#toast'); d.textContent = s; d.style.bottom = !views.level.hidden && lp.offsetHeight && !lf.classList.contains('look') ? (lp.offsetHeight + 28) + 'px' : ''; d.classList.add('on'); clearTimeout(d._t); d._t = setTimeout(() => d.classList.remove('on'), 3200) }

  // ---- Start ----
  (async () => {
    const h = await call('home'); if (!h) { $('#mc').textContent = t('offline'); const ml = $('#mlt'); if (ml) ml.textContent = t('offline'); return }
    HOME = h; SOUND.config(h.settings); if (window.MODELS) MODELS.config((h.settings || {}).models); L.quality((h.settings || {}).quality); sndBtns(); window.LIFE_LANG = (h.settings || {}).english_only ? 'en' : (h.lang || 'en'); document.documentElement.lang = window.LIFE_LANG; theme(h.theme);
    const cur = (h.levels || []).find(l => l.state === 'now') || (h.levels || [])[0]; era = cur ? cur.era : 0;
    showView('map'); renderMap(); if (h.open) openLevel(h.open, false)
  })();
})();
