// Walk with Jesus: the journey map. A floating island with a winding road; one stop per level of the era,
// each with a small landmark from its Frappe row (temple, stable, village, desert …). Drag to travel the road.
'use strict';
const MAP3D = (() => {
  const L = LIFE3D, { M, add, ball, box, V, limb, rnd, sheep, stable, gold } = L;
  let R2 = null, S3 = null, c3 = null, sun = null, holder = null, cv2 = null, ui3 = [], raf = 0, fz = 0, vz = 0, drag = null, zMin = 0, zMax = 1, RS = [], hint = null, built = '', TICK = [], mt = 0, lastF = 0, CD3 = { x: 0, y: 0, z: 0, yaw: 0, p: .75, d: 18.4 }, CC3 = null, vx = 0, bub = null, bubEl = null, mapHAt = null; const FP3 = V(0, 0), PT3 = new Map();
  const SP = 6, XS = [-2.4, 0, 2.4, 0];
  let TALKS = [], TALK = null, OPT = {}, talkEl = null, emoEl = null, vcard = null; const TCACHE = {};
  const G = { M: '#9E3B2F', K: '#B7862E', L: '#4E7A4A', J: '#2F5D8A' };

  function clear() { TICK = []; CC3 = null; RING = null; if (EV) EV.hidden = true; UX.forEach(u => u.b.remove()); UX = []; bub = null; hideTalk(); TALKS = []; if (S3) { L.forget(S3); S3.traverse(n => { if (n.geometry && n.geometry !== ball && n.geometry !== box && !L.isShared(n.geometry)) n.geometry.dispose(); if (n.material) (Array.isArray(n.material) ? n.material : [n.material]).forEach(x => x.dispose()) }); } S3 = null; ui3.forEach(u => { u.b.remove(); u.l.remove() }); ui3 = [] }

  // Little moving waves on the sea: a soft ripple pattern that tiles and slides slowly.
  let WV = null;
  function waveTex() { if (WV) return WV; const n = 256, c = document.createElement('canvas'); c.width = c.height = n; const x = c.getContext('2d'), im = x.createImageData(n, n); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const u = i / n * 6.283, v = j / n * 6.283, h = Math.sin(u * 3 + Math.sin(v * 2) * 1.2) * .35 + Math.sin(v * 5 + u * 2) * .25 + Math.sin((u - v) * 7) * .15 + Math.sin(u * 11 + v * 4) * .1, g = Math.round(128 + h * 110), k = (j * n + i) * 4; im.data[k] = im.data[k + 1] = im.data[k + 2] = g; im.data[k + 3] = 255 } x.putImageData(im, 0, 0); WV = new T.CanvasTexture(c); WV.wrapS = WV.wrapT = T.RepeatWrapping; WV.repeat.set(70, 70); WV.userData.keep = 1; return WV }
  // White surf where the water meets the sand, breathing in and out, and a few rocks with spray.
  function shore(hAt, edge, Z0, Z1, SEA) {
    const pts = [], find = (x0, z0, dx, dz) => { let a = 0, b = 3; for (let k = 0; k < 18; k++) { const m = (a + b) / 2; if (hAt(x0 + dx * m, z0 + dz * m) > SEA) a = m; else b = m } return [x0 + dx * a, z0 + dz * a] };
    const z0 = Z1 + 1.2, z1 = Z0 - 1.2; for (let z = z1; z >= z0; z -= .35) pts.push(find(edge(z) - 1.6, z, 1, 0)); for (let x = 5; x >= -5; x -= .35) pts.push(find(x, Z1 + 1.6, 0, -1)); for (let z = z0; z <= z1; z += .35) pts.push(find(-edge(z) + 1.6, z, -1, 0)); for (let x = -5; x <= 5; x += .35) pts.push(find(x, Z0 - 1.6, 0, 1)); pts.push(pts[0]);
    const band = (w, off, op) => { const n = pts.length, p = new Float32Array(n * 6), idx = []; for (let i = 0; i < n; i++) { const a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)], tx = b[0] - a[0], tz = b[1] - a[1], l = Math.hypot(tx, tz) || 1, nx = tz / l, nz = -tx / l, q = pts[i]; p.set([q[0] + nx * (off - w), SEA + .015, q[1] + nz * (off - w), q[0] + nx * (off + w), SEA + .015, q[1] + nz * (off + w)], i * 6); if (i < n - 1) { const k = i * 2; idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2) } } const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setIndex(idx); const m = new T.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: op, depthWrite: false, side: T.DoubleSide }); const me = new T.Mesh(g, m); me.renderOrder = 2; S3.add(me); return me };
    const f1 = band(.12, .05, .75), f2 = band(.1, .45, .35); TICK.push(t => { f1.material.opacity = .55 + .25 * Math.sin(t * 1.1); f2.material.opacity = .3 * Math.max(0, Math.sin(t * 1.1 - 1.4)); const s2 = 1 + .012 * Math.sin(t * 1.1 - 1.4); f2.scale.set(s2, 1, 1) });
    const rk = L.MC('maprock', () => L.MT(0x8a8070, 'stone', [2, 2], { roughness: .95 })); for (let i = 0; i < 10; i++) { const q = pts[Math.floor(rnd() * (pts.length - 1))], a = pts[Math.min(pts.length - 1, pts.indexOf(q) + 1)], tx = a[0] - q[0], tz = a[1] - q[1], l = Math.hypot(tx, tz) || 1, x = q[0] + tz / l * (.5 + rnd() * .6), z = q[1] - tx / l * (.5 + rnd() * .6), r = add(S3, L.G('maprk' + (i % 3), () => L.lumpy(new T.SphereGeometry(1, 12, 9), .35, 1.6, i)), rk, x, SEA + .02, z, [.22 + rnd() * .2, .16 + rnd() * .14, .2 + rnd() * .2]); r.rotation.y = rnd() * 6; const sp = L.sprite(S3, x, SEA + .15, z, .5, .3, 0, 0xffffff); sp.material.blending = T.NormalBlending; TICK.push(t => { const u = Math.max(0, Math.sin(t * 1.1 + i)); sp.material.opacity = .7 * u * u; sp.scale.set(.4 + .4 * u, .2 + .3 * u, 1); sp.position.y = SEA + .1 + .15 * u }) }
  }
  function mount(el, onPick, opt) {
    OPT = opt || {}; holder = el; const ld = holder.querySelector('.m3load'); holder.innerHTML = ''; cv2 = document.createElement('canvas'); holder.append(cv2); if (ld) holder.append(ld);
    try { R2 = new T.WebGLRenderer({ canvas: cv2, antialias: true }) } catch (e) { R2 = null; holder.textContent = t('no3d'); return false }
    R2.setPixelRatio(Math.min(1.5, devicePixelRatio || 1)); R2.shadowMap.enabled = true; PF2 = L.perf(R2, 'map'); R2.shadowMap.type = T.PCFSoftShadowMap; R2.toneMapping = T.ACESFilmicToneMapping; R2.toneMappingExposure = 1.05;
    hint = document.createElement('div'); hint.className = 'm3h'; hint.textContent = t('drag'); holder.append(hint);
    bubEl = document.createElement('div'); bubEl.className = 'bub'; holder.append(bubEl);
    // What people say to each other when you come close: a verse from the level, from the Bible on the phone. Tap to open it.
    talkEl = document.createElement('button'); talkEl.className = 'vt'; holder.append(talkEl); emoEl = document.createElement('div'); emoEl.className = 'emo'; holder.append(emoEl); vcard = document.createElement('button'); vcard.className = 'vcard'; holder.append(vcard); vcard.addEventListener('click', e => { e.stopPropagation(); const r = vcard.dataset.ref; if (r && OPT.openRef) OPT.openRef(r) }); talkEl.addEventListener('click', e => { e.stopPropagation(); const r = talkEl.dataset.ref; if (r && OPT.openRef) OPT.openRef(r) });
    const fsb = document.createElement('button'); fsb.className = 'm3f'; holder.append(fsb); const sb = document.createElement('button'); sb.className = 'snd m3s'; sb.hidden = true; holder.append(sb); if (window.lifeSndBtns) window.lifeSndBtns();
    // For anyone who gets lost: back to the start view (the needle shows how far the map is turned), and fly to the level
    // to play now (it glows). The way to other eras is the sign at each end of the road.
    const nav = document.createElement('div'); nav.className = 'm3nav';
    nav.innerHTML = `<button class="m3r" aria-label="${esc(t('recenter'))}"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path class="nd" d="M12 5l2.6 7H9.4z" fill="#E2B24C" stroke="none"/><path d="M12 19l-2.6-7h5.2z" fill="#ffffff88" stroke="none"/></svg></button><button class="m3c" aria-label="${esc(t('myLevel'))}"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3.2" fill="currentColor"/><path d="M12 1v4M12 19v4M1 12h4M19 12h4"/></svg><b></b></button><button class="m3v" aria-label="${esc(t('eras'))}"><svg viewBox="0 0 24 24"><path d="M3 7l6-3 6 3 6-3v13l-6 3-6-3-6 3z"/><path d="M9 4v13M15 7v13"/></svg></button>`;
    holder.append(nav);
    // All the eras in one short list: one tap goes to any of them (the road-end signs only reach the next one).
    EV = document.createElement('div'); EV.className = 'm3list'; EV.hidden = true; holder.append(EV);
    nav.querySelector('.m3v').addEventListener('click', e => { e.stopPropagation(); eraList(EV.hidden) });
    EV.addEventListener('click', e => { e.stopPropagation(); const r = e.target.closest('[data-e]'); if (r) { eraList(false); if (OPT.toEra) OPT.toEra(+r.dataset.e) } else if (e.target.closest('.x') || e.target === EV) eraList(false) }); NAVR = nav.querySelector('.m3r'); NAVC = nav.querySelector('.m3c');
    NAVR.addEventListener('click', e => { e.stopPropagation(); recenter() }); NAVC.addEventListener('click', e => { e.stopPropagation(); toCurrent() });
    // The map always fills the screen. The top button is My walk: a ring that fills as levels are done, with the
    // number of verses waiting to be remembered; it opens a short sheet with the details and the way out.
    holder.classList.add('full'); FSB = fsb; fsb.className = 'm3f m3p'; fsb.setAttribute('aria-label', t('myWalk'));
    fsb.addEventListener('click', e => { e.stopPropagation(); walkSheet(MW.hidden) });
    MW = document.createElement('div'); MW.className = 'm3list mw'; MW.hidden = true; holder.append(MW);
    MW.addEventListener('click', e => { e.stopPropagation(); const a = e.target.closest('[data-w]'); if (a) { walkSheet(false); if (OPT.walkDo) OPT.walkDo(a.dataset.w) } else if (e.target.closest('.x') || e.target === MW) walkSheet(false) });
    window.lifeMapFull = () => { if (EV && !EV.hidden) { EV.hidden = true; return true } if (MW && !MW.hidden) { MW.hidden = true; return true } return false }; cv2.style.touchAction = 'none';
    // Free camera: one finger moves anywhere, two fingers pinch to zoom, twist to turn and slide up or down to tilt.
    // With a mouse: drag to move, right-drag or Shift-drag to turn and tilt, wheel to zoom.
    cv2.addEventListener('contextmenu', e => e.preventDefault());
    cv2.addEventListener('pointerdown', e => { PT3.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (PT3.size === 1) drag = { y: e.clientY, x: e.clientX, x0: e.clientX, y0: e.clientY, t: performance.now(), moved: 0, turn: e.button === 2 || e.shiftKey }; else if (PT3.size === 2) { const [a, b] = [...PT3.values()]; drag = Object.assign(drag || {}, { two: { d: Math.hypot(a.x - b.x, a.y - b.y), a: Math.atan2(b.y - a.y, b.x - a.x), mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2, tilt: null }, moved: 99 }) } vx = vz = 0; try { cv2.setPointerCapture(e.pointerId) } catch (_) { } hint.style.opacity = 0 });
    cv2.addEventListener('pointermove', e => {
      if (!drag || !PT3.has(e.pointerId)) return; PT3.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (PT3.size >= 2) { const [a, b] = [...PT3.values()], d = Math.hypot(a.x - b.x, a.y - b.y), an = Math.atan2(b.y - a.y, b.x - a.x), mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2, o = drag.two;
        if (o) { const ddx = mx - o.mx, ddy = my - o.my, dd = d - o.d; let da = an - o.a; da = Math.atan2(Math.sin(da), Math.cos(da));
          // Both fingers sliding up or down together, without pinching: tilt. Anything else: pinch to zoom, twist to turn, and the land follows the fingers.
          const big = Math.abs(ddy) > 3 || Math.abs(ddx) > 3 || Math.abs(dd) > 3 || Math.abs(da) > .02, vert = Math.abs(ddy) > 2.2 * Math.abs(dd) && Math.abs(ddy) > 2 * Math.abs(ddx) && Math.abs(da) < .03 && Math.abs(Math.sin(an)) < .5, tilt = o.tilt != null ? o.tilt : big ? vert : null;
          if (tilt) CD3.p = clP(CD3.p + ddy * .006);
          else if (tilt === false) { const d0 = CD3.d; CD3.d = clD(CD3.d * o.d / Math.max(1, d)); CD3.yaw -= da; const r = cv2.getBoundingClientRect(), k = CD3.d * .0021, cy = Math.cos(CD3.yaw), sy = Math.sin(CD3.yaw);
            // keep the spot between the fingers under the fingers while zooming
            const fx = (mx - r.left) / r.width - .5, fy = (my - r.top) / r.height - .5, z = 1 - CD3.d / d0, gx = fx * d0 * .9, gz = fy * d0 * .9 / Math.max(.4, Math.sin(CD3.p));
            CD3.x = clX(CD3.x - (cy * ddx + sy * ddy) * k + (cy * gx + sy * gz) * z); CD3.z = cl(CD3.z - (-sy * ddx + cy * ddy) * k + (-sy * gx + cy * gz) * z) }
          if (tilt !== null) drag.two = { d, a: an, mx, my, tilt } } else drag.two = { d, a: an, mx, my, tilt: null }; go(); return }
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY; drag.moved += Math.abs(dx) + Math.abs(dy); if (drag.moved <= 8) return;
      if (drag.turn || e.buttons === 2) { CD3.yaw -= dx * .008; CD3.p = clP(CD3.p + dy * .005); go(); return }
      const k = CD3.d * .0021, cy = Math.cos(CD3.yaw), sy = Math.sin(CD3.yaw), mx = -(cy * dx) * k + (-sy) * dy * k, mz = -(-sy * dx) * k + (-cy) * dy * k; CD3.x = clX(CD3.x + mx); CD3.z = cl(CD3.z + mz); CD3.y = 0; vx = mx; vz = mz; go() });
    const up = e => { PT3.delete(e.pointerId); if (PT3.size) { if (drag) { drag.two = null; const q = [...PT3.values()][0]; drag.x = q.x; drag.y = q.y; if (PT3.size >= 2) { const [a, b] = [...PT3.values()]; drag.two = { d: Math.hypot(a.x - b.x, a.y - b.y), a: Math.atan2(b.y - a.y, b.x - a.x), mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2, tilt: null } } } return } if (drag && drag.moved <= 8 && performance.now() - drag.t < 450) { const r = cv2.getBoundingClientRect(); tapAt(drag.x0 - r.left, drag.y0 - r.top) } drag = null; go() }; cv2.addEventListener('pointerup', up); cv2.addEventListener('pointercancel', up);
    holder.addEventListener('wheel', e => { e.preventDefault(); if (e.shiftKey) CD3.yaw -= e.deltaY * .004; else CD3.d = clD(CD3.d * Math.exp(e.deltaY * .0012)); hint.style.opacity = 0; go() }, { passive: false });
    holder.addEventListener('click', e => { const x = e.target.closest('.m3x'); if (x) { if (OPT.era) OPT.era(+x.dataset.d); return }
      const b = e.target.closest('.m3n'); if (!b) return;
      if (b.dataset.a === 'lock' || b.dataset.a === 'soon') { const cur = OPT.current && OPT.current(); tip(b.dataset.a === 'soon' ? t('soon') : cur ? t('lockedTap', { n: cur.n }) : t('locked')); if (cur && b.dataset.a === 'lock') setTimeout(toCurrent, 900); return }
      onPick(+b.dataset.n, b.dataset.a) });
    new ResizeObserver(() => { size(); go() }).observe(holder); return true
  }
  const cl = z => Math.min(zMax + 2, Math.max(zMin - 4, z)), clX = x => Math.max(-21, Math.min(21, x)), clD = d => Math.max(3.2, Math.min(30, d)), clP = p => Math.max(.32, Math.min(1.3, p));
  function size() { if (!R2) return; const w = holder.clientWidth || 360, h = holder.clientHeight || 520; R2.setSize(w, h, false); c3.aspect = w / h; c3.updateProjectionMatrix() }

  // levels: [{n, title, state:'done'|'now'|'lock'|'soon', score, due, mark, g:'ML'}]; focus: the level to start at.
  function show(levels, focus) {
    if (!R2) return; const key = JSON.stringify(levels.map(l => [l.n, l.state, l.score, l.due, l.mark]));
    if (key === built && S3) { START = focus; jump(focus); navState(); return }
    // Building the island takes a moment on a phone: show the loading card first, build on the next tick, then fade it out.
    built = key; holder.classList.add('loading'); clearTimeout(show.t); show.t = setTimeout(async () => { if (window.MODELS) await MODELS.ready; try { buildMap(levels, focus) } catch (e) { window.MAP_ERR = String(e && e.stack || e) } requestAnimationFrame(() => requestAnimationFrame(() => holder.classList.remove('loading'))) }, 60)
  }
  function buildMap(levels, focus) {
    clear(); L.reseed(7);
    S3 = new T.Scene(); S3.environment = L.env(R2, 'day'); S3.background = new T.Color(0xcfe4f2); S3.fog = new T.Fog(0xcfe4f2, 30, 80); c3 = new T.PerspectiveCamera(46, 1, .1, 140);
    const HEMI = new T.HemisphereLight(0xeaf3ff, 0x7a6a4a, 1.15); S3.add(HEMI); sun = new T.DirectionalLight(0xfff1d6, 2.5); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); Object.assign(sun.shadow.camera, { left: -15, right: 15, top: 15, bottom: -15, near: 1, far: 60 }); sun.shadow.normalBias = .04; S3.add(sun, sun.target);
    // The era's look (TOB Life Era → Look) colours the whole island: grey for the cross, sunrise for the resurrection.
    // Kept soft so the road and the lights stay easy to see.
    { const LK = (OPT.eraLook && OPT.eraLook()) || 'day', P = { dusk: [0xe9c2a4, 0xffd8b0, 1.05, 0xffc48a, 2.2], night: [0x34446e, 0xa8b8ff, .95, 0xc8d4ff, 1.4], storm: [0x7a828e, 0xb0bac8, .95, 0xc8d0dc, 1.3], sorrow: [0xb9bdc2, 0xdadcde, 1.05, 0xe6e6e4, 1.5], darkness: [0x5a3a30, 0xc89a8a, .8, 0xe0906a, 1.3], dawn: [0xf2c8b4, 0xffe0d0, 1.1, 0xffcf9a, 2.3], heaven: [0xfff0cc, 0xfff6e0, 1.25, 0xffecc0, 2.3], festival: [0xd6ecfa, 0xf2f6ff, 1.25, 0xfff0d0, 2.7] }[LK];
      if (P) { S3.background.set(P[0]); S3.fog.color.set(P[0]); HEMI.color.set(P[1]); HEMI.intensity = P[2]; sun.color.set(P[3]); sun.intensity = P[4] } }
    const N = Math.max(2, levels.length); let MAINRS = null;
    // Side roads, from each level's Way on the journey map (Frappe): a trip leaves the main road and comes back in one level;
    // out ... back keeps the travellers away (to Egypt) until the level where they come back to the same road.
    const OFF = [], BR = []; { let cur = null; levels.forEach((lv, i) => { const r = lv.route || '', sd = lv.side === 'left' ? -1 : lv.side === 'right' ? 1 : (BR.length % 2 ? 1 : -1), w = lv.way || 'road';
      if (r === 'trip') { const b = { a: i, b: i, trip: 1, ways: [w], side: sd }; BR.push(b); OFF[i] = b }
      else if (r === 'out') { cur = { a: i, b: levels.length, ways: [w], side: sd }; BR.push(cur); OFF[i] = cur }
      else if (r === 'away' && cur) { OFF[i] = cur; cur.ways.push(w) }
      else if (r === 'back' && cur) { cur.b = i; cur.ways.push(w); cur = null } }) }
    const MX = i => OFF[i] ? -OFF[i].side * 1.9 : XS[i % 4];
    const MP = levels.map((_, i) => V(MX(i), 0, -i * SP)); if (MP.length < 2) MP.push(V(0, 0, -SP));
    const curve = new T.CatmullRomCurve3([V(-1.6, 0, 5), ...MP, V(.8, 0, -(N - 1) * SP - 6)]); RS = curve.getSpacedPoints(Math.max(200, N * 40)); MAINRS = RS;
    const mainAt = z => { let b = RS[0]; for (const q of RS) if (Math.abs(q.z - z) < Math.abs(b.z - z)) b = q; return b.clone() }, NP = MP.map(p => p.clone());
    for (const br of BR) {
      const s = br.side, za = -br.a * SP, zb = -br.b * SP, pts = [mainAt(za + 2.7)];
      if (br.trip) { pts.push(V(s * 3.3, 0, za + 1.5), V(s * 4.6, 0, za), V(s * 3.3, 0, za - 1.5), mainAt(za - 2.7)); NP[br.a] = V(s * 4.6, 0, za) }
      else { pts.push(V(s * 3.4, 0, za + 1.4)); for (let j = br.a; j < br.b; j++) { const p = V(s * (4.5 + (j % 2 ? -.35 : .35)), 0, -j * SP); pts.push(p); NP[j] = p.clone() } if (br.b < levels.length) pts.push(V(s * 3.3, 0, zb + 2), mainAt(zb + .8)) }
      if (br.ways.includes('hills')) { const out = [pts[0]]; for (let k = 1; k < pts.length; k++) { out.push(pts[k - 1].clone().lerp(pts[k], .5).add(V(k % 2 ? .55 : -.55, 0, 0))); out.push(pts[k]) } pts.splice(0, pts.length, ...out) }
      br.curve = new T.CatmullRomCurve3(pts); br.pts = br.curve.getSpacedPoints(Math.max(60, Math.round(br.curve.getLength() * 6))); br.z0 = Math.min(...br.pts.map(p => p.z)) - 3; br.z1 = Math.max(...br.pts.map(p => p.z)) + 3;
      // A river beside the side road, coming in from the sea.
      if (br.ways.includes('river')) { const n0 = br.pts.length, rp = br.pts.filter((_, k) => k % 4 === 0 && k > n0 * .18 && k < n0 * .8).map(p => V(p.x - s * 1.25, 0, p.z)); rp.unshift(V(s * 8, 0, rp[0].z + 2.2), V(s * 5.2, 0, rp[0].z + 1.4)); br.river = new T.CatmullRomCurve3(rp).getSpacedPoints(200); br.ford = br.river.find(q => near(br.pts, q.x, q.z) < .25) }
      br.look = br.ways.includes('desert') ? 'desert' : br.ways.includes('wilderness') ? 'wild' : br.ways.includes('hills') ? 'hills' : 'road';
    }
    function near(P, x, z) { let m = 1e9; for (let i = 0; i < P.length; i++) { const dx = x - P[i].x, dz = z - P[i].z, q = dx * dx + dz * dz; if (q < m) m = q } return Math.sqrt(m) }
    // A stop marked "river" gets real water: a stream carved into the land from a spring by the stop to the
    // nearest shore (the sea shows through wherever the land dips below it), or a pond beside a side road.
    const LMR = []; levels.forEach((lv, i) => { if (lv.mark !== 'river') return; const p = NP[i];
      if (OFF[i]) { const x = (p.x + MX(i)) / 2, z = p.z - .9; LMR.push({ i, pts: new T.CatmullRomCurve3([V(x - .5, 0, z + .3), V(x, 0, z - .1), V(x + .5, 0, z + .25)]).getSpacedPoints(30), z0: z - 3, z1: z + 3 }); return }
      const sd = p.x > .5 ? -1 : p.x < -.5 ? 1 : (i % 2 ? 1 : -1), x = p.x + sd * 2.6, z = p.z - .6, o = Math.sign(x) || sd;
      const pts = new T.CatmullRomCurve3([V(x - o * .7, 0, z + .9), V(x + o * .2, 0, z + .1), V(x + o * 1.6, 0, z + .5), V(o * 4.4, 0, z - .2), V(o * 6.4, 0, z + .4), V(o * 9, 0, z + .2)]).getSpacedPoints(120);
      LMR.push({ i, pts, z0: Math.min(...pts.map(q => q.z)) - 2, z1: Math.max(...pts.map(q => q.z)) + 2 }) });
    const dRiver = (x, z) => { let m = 9; for (const br of BR) if (br.river && z > br.z0 - 3 && z < br.z1 + 3) m = Math.min(m, near(br.river, x, z)); for (const r of LMR) if (z > r.z0 && z < r.z1) m = Math.min(m, near(r.pts, x, z)); return m };
    const dRoad = (x, z) => { let m = dMain(x, z); for (const br of BR) if (z > br.z0 && z < br.z1) m = Math.min(m, near(br.pts, x, z)); return m };
    const dMain = (x, z) => { let m = 1e9; const i0 = Math.max(0, Math.floor((-z + 5) / ((N - 1) * SP + 11) * RS.length) - 40), i1 = Math.min(RS.length, i0 + 80); for (let i = i0; i < i1; i++) { const dx = x - RS[i].x, dz = z - RS[i].z, q = dx * dx + dz * dz; if (q < m) m = q } return Math.sqrt(m) };
    const ZR = -(Math.floor(N / 2) * SP + 3), Z0 = 6.5, Z1 = -(N - 1) * SP - 8, edge = z => 6.2 + .45 * Math.sin(z * .7) + .3 * Math.sin(z * 1.9 + 1), SEA = -.35, coast = (x, z) => Math.min(edge(z) - Math.abs(x), z - (Z1 + .4 * Math.cos(x * .6)), (Z0 - .4 * Math.cos(x * .5)) - z);
    const hAt = (x, z) => { const c = coast(x, z); if (c < -1.6) return -1.4; const d = dRoad(x, z), k = Math.min(1, Math.max(0, (d - 1.3) / 3)), e = k * k * (3 - 2 * k); let h = (.3 * Math.sin(x * .42 + z * .23) + .2 * Math.sin(x * .9 - z * .55 + 1) + .1 * Math.sin(x * 1.7 + z * 1.3) + .9 * Math.max(0, Math.sin(z * .19 + 1)) * Math.min(1, Math.abs(x) / 4)) * e; const r = Math.abs(z - ZR); if (r < 1.5) h = Math.min(h, -.62 + r * .3); const dv = dRiver(x, z); if (dv < 1) h = Math.min(h, -.62 + dv * .62); for (const br of BR) if (br.look === 'hills') { const q = Math.hypot(x - br.side * 5.4, z + br.a * SP); if (q < 2.6) h += 1.5 * (1 - q / 2.6) * (1 - q / 2.6) * e } if (c < 1.8) { const k = Math.min(1, Math.max(0, (c + 1.6) / 3.4)), e2 = k * k * (3 - 2 * k); h = h * e2 + (1 - e2) * -1.4 + .25 * e2 * (1 - e2) } return h }; mapHAt = hAt; SNDAT = (x, z) => ({ sea: Math.max(0, Math.min(1, 1 - coast(x, z) / 3.5)), water: Math.max(0, 1 - dRiver(x, z) / 2.2) });
    // Ground colours follow each level's land: green fields, stone city, sand desert.
    const LAND = { temple: 0xcfbd8e, palace: 0xcfbd8e, gate: 0xcfbd8e, pyramid: 0xe6c58c, tent: 0xe0bf86, desert: 0xe6c58c, river: 0x9cba62, stable: 0x9cba62, field: 0x86b85a };
    { const LEN = Z0 - Z1 + 12, zc = (Z0 + Z1) / 2, rows = Math.min(760, Math.round(LEN * 3.4)), tg = new T.PlaneGeometry(22, LEN, 110, rows); tg.rotateX(-Math.PI / 2); tg.translate(0, 0, zc);
      const pa = tg.attributes.position, col = new Float32Array(pa.count * 3), cc = new T.Color(), c2 = new T.Color(), rock = new T.Color(0xb3a58a), base = new T.Color(0x86b85a);
      for (let i = 0; i < pa.count; i++) { const x = pa.getX(i), z = pa.getZ(i), h = hAt(x, z); pa.setY(i, h); const f = Math.min(levels.length - 1, Math.max(0, -z / SP)), a = Math.floor(f), b = Math.min(levels.length - 1, a + 1), w = f - a;
        cc.set(LAND[(levels[a] || {}).mark] || base.getHex()); c2.set(LAND[(levels[b] || {}).mark] || base.getHex()); cc.lerp(c2, w * w * (3 - 2 * w));
        if (h > 1) cc.lerp(rock, Math.min(.6, (h - 1) / 2)); const cs = coast(x, z); if (cs < 1.1 && h < .25) cc.lerp(c2.set(0xe9d8aa), Math.min(1, (1.1 - cs) / .7)); if (h < SEA - .05) cc.set(0xf2e2b4).lerp(c2.set(0x2a7a9a), Math.min(1, (SEA - h) / 1.05)); cc.offsetHSL(0, 0, (Math.sin(x * 3.1 + z * 2.3) * .5 + .5) * .05 - .025); col.set([cc.r, cc.g, cc.b], i * 3) }
      tg.setAttribute('color', new T.BufferAttribute(col, 3)); tg.computeVertexNormals(); const tm = new T.Mesh(tg, L.MT(0xdcdcdc, 'grass', [18, 120], { vertexColors: true, roughness: 1 })); tm.receiveShadow = true; S3.add(tm);
      // The sea all round, catching the sky, with little glints.
      const wv = waveTex(), sea = add(S3, new T.PlaneGeometry(420, 420), new T.MeshStandardMaterial({ color: 0x1b93bd, roughness: .16, metalness: .15, envMapIntensity: 1.5, transparent: true, opacity: .84, bumpMap: wv, bumpScale: 2.2 }), 0, SEA, zc); const bed = add(S3, new T.PlaneGeometry(420, 420), new T.MeshBasicMaterial({ color: 0x2a7a9a }), 0, -1.46, zc); bed.rotation.x = -Math.PI / 2; bed.castShadow = false; TICK.push(t => { wv.offset.set(t * .006, t * .004); sea.position.x = bed.position.x = CT.x; sea.position.z = bed.position.z = CT.z }); sea.rotation.x = -Math.PI / 2; sea.castShadow = false; sea.receiveShadow = true; L.touch(sea, 'water', { y: 0, by: .5, r: 1, on: (e, pt) => { if (!pt) return; const q = pt.clone(); q.y = SEA + .02; L.burst(S3, q, 'ring'); setTimeout(() => L.burst(S3, q, 'ring'), 250); L.burst(S3, q, 'splash', 10) } });
      shore(hAt, edge, Z0, Z1, SEA); const gl = []; for (let i = 0; i < 40; i++) { const x = (rnd() > .5 ? 1 : -1) * (7.5 + rnd() * 6), z = 6 - rnd() * (LEN - 6); gl.push(L.sprite(S3, x, SEA + .03, z, .6, .12, 0, 0xffffff)) } TICK.push(t => gl.forEach((g, i) => { g.material.opacity = .55 * Math.max(0, Math.sin(t * 1.2 + i * 1.7)) })) }
    const ribbon = (w, y, c, RS = MAINRS) => { const n = RS.length, p = new Float32Array(n * 6), idx = []; for (let i = 0; i < n; i++) { const a = RS[Math.max(0, i - 1)], b = RS[Math.min(n - 1, i + 1)], tx = b.x - a.x, tz = b.z - a.z, l = Math.hypot(tx, tz) || 1, nx = -tz / l, nz = tx / l, q = RS[i]; p.set([q.x + nx * w, y, q.z + nz * w, q.x - nx * w, y, q.z - nz * w], i * 6); if (i < n - 1) { const k = i * 2; idx.push(k, k + 2, k + 1, k + 1, k + 2, k + 3) } } const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setIndex(idx); g.computeVertexNormals(); const m = new T.Mesh(g, new T.MeshStandardMaterial({ color: c, roughness: .95 })); m.receiveShadow = true; S3.add(m) };
    ribbon(1.0, .04, 0x9a7650); ribbon(.8, .07, 0xead2a2);
    const LOOK = { road: [.72, 0x9a7650, .55, 0xe2c896], desert: [.7, 0xc49a5e, .52, 0xead29c], hills: [.64, 0x8a6a48, .46, 0xd6bd8a], wild: [.66, 0x7a5a3a, .46, 0xb89a72] };
    for (const br of BR) { const L2 = LOOK[br.look]; ribbon(L2[0], .035, L2[1], br.pts); ribbon(L2[2], .06, L2[3], br.pts) } const dash = new T.MeshBasicMaterial({ color: 0xfffaf0 }); for (let i = 10; i < RS.length - 10; i += 8) { const q = RS[i], b = RS[i + 1], m = add(S3, box, dash, q.x, .09, q.z, [.07, .01, .35]); m.castShadow = false; m.rotation.y = Math.atan2(b.x - q.x, b.z - q.z) }
    const P = (o, x, z, dy = 0) => { o.position.set(x, hAt(x, z) + dy, z); S3.add(o); return o }, grp = () => new T.Group(), fl = c => M(c, { flatShading: true });
    const tree = (x, z, s = 1) => { const g = L.tree(S3, x, z, s * .52, [0x4f8a3e, 0x5a9a48, 0x6f9a4a][Math.floor(rnd() * 3)]); g.position.y = hAt(x, z); g.rotation.y = rnd() * 6; return g };
    const olive = (x, z, s = 1) => { const g = L.tree(S3, x, z, s * .45, 0x8a9a5e); g.position.y = hAt(x, z); g.rotation.y = rnd() * 6; return g };
    const cyp = (x, z, s = 1) => { const g = grp(); add(g, new T.CylinderGeometry(.03, .05, .3, 6), M(0x5e4430), 0, .15, 0); add(g, L.lumpy(new T.SphereGeometry(1, 14, 12), .18, 2.4, 3), L.MC('cypm', () => L.MT(0x3c6a3a, 'leaf', [2, 4], { roughness: .9 })), 0, .85, 0, [.24, .75, .24]); g.scale.setScalar(s); L.touch(g, 'tree', { y: .8, by: 1.7, r: .35 }); return P(g, x, z) };
    const palm2 = (x, z, s = 1) => { const g = L.palm(S3, x, hAt(x, z), z, s * .3, rnd() > .5 ? 1 : -1); return g };
    const palmOld = (x, z, s = 1) => { const g = grp(); add(g, limb([V(0, 0), V(.08, .6), V(.2, 1.3)], .07, .05), M(0x7a5636)); for (let i = 0; i < 6; i++) { const l = add(g, new T.SphereGeometry(.5, 8, 4), fl(0x4f8a45), .2 + Math.cos(i) * .3, 1.3, Math.sin(i) * .3, [.6, .06, .16]); l.rotation.set(0, i, -.3) } g.scale.setScalar(s); return P(g, x, z) };
    const house2 = (x, z, r = 0, c = 0xeadcc0, s = 1) => { const g = FILMS.house(S3, x, z, r, c, s * .42, false); g.position.y = hAt(x, z); L.touch(g, 'house', { y: 1.2, by: 2.4, r: .5 }); return g };
    const houseOld = (x, z, r = 0, c = 0xeadcc0, s = 1) => { const g = grp(); add(g, box, M(c), 0, .3, 0, [.6, .6, .55]); add(g, box, M(0xc7a77a), 0, .62, 0, [.66, .05, .6]); add(g, box, M(0x6b4a2e), 0, .15, .28, [.14, .3, .02]); g.rotation.y = r; g.scale.setScalar(s); return P(g, x, z) };
    const st1 = M(0xd8c49a), st2 = M(0xcbb48a), wh = M(0xf6efe0), gd = M(0xe3c25e, { metalness: .6, roughness: .35 });
    const LM = {
      // Herod's Temple: the great platform with porches of columns round it, the inner court, the tall white and gold
      // sanctuary, the altar with smoke going up, broad steps, and houses round about.
      temple(x, z) { const J = grp(), col = L.G('mtcol', () => new T.CylinderGeometry(.035, .04, .34, 8).translate(0, .17, 0)), smk = [];
        add(J, box, st2, 0, .25, 0, [2.7, .5, 2.3]); for (const q of [-1, 1]) { for (let i = 0; i < 11; i++) add(J, col, wh, -1.25 + i * .25, .5, q * 1.05); add(J, box, st1, 0, .87, q * 1.05, [2.6, .05, .16]) } for (let i = 0; i < 9; i++) add(J, col, wh, -1.25, .5, -1 + i * .25); add(J, box, st1, -1.25, .87, 0, [.16, .05, 2.2]);
        add(J, box, st1, .1, .62, 0, [1.4, .24, 1.15]); add(J, box, wh, .2, 1.15, 0, [.62, .85, .62]); add(J, box, wh, .55, 1.32, 0, [.12, 1.2, .84]); add(J, box, gd, .55, 1.95, 0, [.14, .06, .86]); add(J, box, gd, .615, 1.12, 0, [.01, .46, .26]); for (let i = 0; i < 7; i++) add(J, box, gd, .25 - .05, 1.6, -.27 + i * .09, [.02, .02, .02]);
        add(J, box, st1, .95, .8, 0, [.24, .14, .24]); add(J, box, st1, 1.5, .12, 0, [.35, .24, 1.1]); P(J, x, z, -.1);
        for (let i = 0; i < 4; i++) { const sp = L.sprite(S3, x + .95, 0, z, .3, .3, .5, 0xd8d4cc); sp.material.blending = T.NormalBlending; smk.push(sp) } const y0 = hAt(x, z) + .8; TICK.push(t => smk.forEach((sp, i) => { const q = (t * .2 + i / 4) % 1; sp.position.set(x + .95 + q * .3, y0 + q * 1.4, z); sp.scale.setScalar(.15 + q * .5); sp.material.opacity = .4 * (1 - q) * Math.min(1, q * 6) }));
        for (let i = 0; i < 6; i++) house2(x - 1.6 + rnd() * 3.2, z - 1.6 - rnd() * 1.2, rnd() * .4, [0xeadcc0, 0xe2d1b0][i % 2], .5 + rnd() * .3) },
      palace(x, z) { const H = grp(); for (const [a, b, h] of [[0, 0, 1.6], [.55, .1, 1.3], [.25, .55, 1.1]]) { add(H, box, st2, a, h / 2, b, [.4, h, .4]); add(H, box, st1, a, h + .04, b, [.48, .08, .48]) } add(H, box, st1, .3, .35, .25, [1, .7, .8]); P(H, x, z) },
      gate(x, z) { const W = grp(); for (const q of [-1, 1]) { add(W, box, st2, q * .5, .5, 0, [.38, 1, .38]); add(W, box, st1, q * .5, 1.03, 0, [.46, .08, .46]) } add(W, box, st2, 0, .75, 0, [.7, .3, .3]); add(W, box, st2, -1.4, .35, 0, [1.6, .7, .2]); P(W, x, z) },
      stable(x, z) { const s = stable(S3, 0, 0, 0, .4, {}); s.rotation.y = -.5; P(s, x, z); for (let i = 0; i < 4; i++) { const g = grp(); add(g, ball, M(0xfbf6ec), 0, .14, 0, [.16, .11, .11]); add(g, ball, M(0x5a4236), .15, .17, 0, [.06, .05, .05]); g.rotation.y = rnd() * 6; P(g, x - 1.2 + rnd() * 2, z + .8 + rnd() * 1.2) } },
      field(x, z) { for (let i = 0; i < 6; i++) { const g = grp(); add(g, ball, M(0xfbf6ec), 0, .14, 0, [.16, .11, .11]); add(g, ball, M(0x5a4236), .15, .17, 0, [.06, .05, .05]); g.rotation.y = rnd() * 6; P(g, x - 1 + rnd() * 2, z - 1 + rnd() * 2) } },
      village(x, z) { for (let i = 0; i < 5; i++) house2(x - 1 + rnd() * 2, z - 1 + rnd() * 2, rnd() * .6, [0xeadcc0, 0xe2d1b0][i % 2], .8 + rnd() * .4) },
      house(x, z) { house2(x, z, .2, 0xeadcc0, 1.3); olive(x + .9, z - .4, .8) },
      hill(x, z) { const g = grp(); add(g, ball, fl(0x7f9a5a), 0, -.2, 0, [1.4, .9, 1.2]); P(g, x, z); olive(x - .3, z, .8).position.y += .6; olive(x + .4, z + .3, .7).position.y += .5 },
      pyramid(x, z) { for (const [a, b, s] of [[0, 0, 1.1], [1.2, -1, .8], [-.9, -1.3, .7]]) { const g = grp(); add(g, new T.ConeGeometry(1, 1.1, 4), fl(0xd8b06c), 0, .55, 0).rotation.y = .785; g.scale.setScalar(s); P(g, x + a, z + b, -.05) } palm2(x + 1.4, z + .8, .8) },
      // The water itself is carved into the land (LMR above); here only reeds, palms, stones and a washing woman.
      river(x, z) { const rd = M(0x6f8a3e, { roughness: 1 }), st = M(0x9a8f80, { roughness: 1 }), r = LMR.find(q => Math.hypot(q.pts[0].x - x, q.pts[0].z - z) < 3); if (!r) return; r.pts.forEach((q, k) => { if (k % 3 || hAt(q.x, q.z) < -1) return; for (const o of [-.5, .5]) { const a = q.x + (rnd() - .5) * .3, b = q.z + o * (k % 2 ? 1 : .8); if (hAt(a, b) > SEA - .08 && dRoad(a, b) > .9) add(S3, L.G('mreed', () => new T.ConeGeometry(.025, .5, 4)), rd, a, hAt(a, b) + .22, b).castShadow = false } if (k % 7 === 3) { const a = q.x + (rnd() - .5) * .9, b = q.z + (rnd() > .5 ? .55 : -.55); if (hAt(a, b) > SEA) add(S3, ball, st, a, hAt(a, b) + .03, b, [.09, .05, .07]) } }); for (const k of [8, 30]) { const q = r.pts[Math.min(r.pts.length - 1, k)], a = q.x, b = q.z - .9; if (dRoad(a, b) > 1 && hAt(a, b) > SEA + .05) palm2(a, b, .7) } },
      scroll(x, z) { const g = grp(); add(g, box, M(0x7a5236), 0, .25, 0, [.8, .5, .4]); add(g, box, M(0xead9b2), 0, .52, 0, [.7, .03, .34]); for (const q of [-1, 1]) add(g, new T.CylinderGeometry(.05, .05, .42, 10), M(0xd8c39a), q * .36, .55, 0).rotation.x = Math.PI / 2; P(g, x, z) },
      light(x, z) { const g = grp(); L.sprite(g, 0, 1.2, 0, 1.6, 3, .7, 0xfff0c0); L.sprite(g, 0, 1.2, 0, .5, 2.4, .9, 0xffffff); P(g, x, z) },
      tree(x, z) { const g = grp(); add(g, new T.CylinderGeometry(.1, .16, .9, 7), M(0x6b4a2e), 0, .45, 0); add(g, new T.IcosahedronGeometry(.8, 1), fl(0x4f8a3e), 0, 1.4, 0); for (let i = 0; i < 6; i++) add(g, ball, M(0xffd36a, { emissive: 0xffc04a, emissiveIntensity: .6 }), -.5 + rnd(), 1.1 + rnd() * .7, -.4 + rnd() * .8, [.08, .08, .08]); P(g, x, z) },
      tent(x, z) { const g = grp(); add(g, new T.ConeGeometry(.6, .8, 6), fl(0x8a6a4a), 0, .4, 0); P(g, x, z) },
      desk(x, z) { house2(x, z, -.2, 0xe2d1b0, 1.1) }, garden(x, z) { for (let i = 0; i < 4; i++) tree(x - 1 + rnd() * 2, z - 1 + rnd() * 2, .8) }, well(x, z) { const g = grp(); add(g, new T.CylinderGeometry(.3, .32, .3, 12), M(0xa8987e), 0, .15, 0); P(g, x, z) },
    };
    // Where each landmark stands (and which side of the road), kept so new scenes and trees leave room for it.
    const LMP = [], USED = [];
    levels.forEach((lv, i) => { const p = NP[i], f = LM[lv.mark]; let x, z, sd; if (OFF[i]) { x = (p.x + MX(i)) / 2; z = p.z - .9; sd = Math.sign(MX(i) - p.x) || 1 } else { sd = p.x > .5 ? -1 : p.x < -.5 ? 1 : (i % 2 ? 1 : -1); x = p.x + sd * 2.6; z = p.z - .6 } LMP[i] = [x, z, sd]; if (!f) return; USED.push([x, z, lv.mark === 'temple' ? 3.1 : 1.5]); f(x, z) });
    // Where the river crosses the side road: a little wooden bridge.
    for (const br of BR) if (br.ford) { const k = br.pts.reduce((b, q, i) => q.distanceTo(br.ford) < br.pts[b].distanceTo(br.ford) ? i : b, 0), q = br.pts[k], q2 = br.pts[Math.min(br.pts.length - 1, k + 1)], b2 = grp(), wd = M(0x7a5636), wd2 = M(0x5a3a24); add(b2, box, wd, 0, .1, 0, [1, .1, 2.6]); for (const o of [-1, 1]) { add(b2, box, wd2, o * .48, .3, 0, [.06, .06, 2.6]); for (let i = 0; i < 4; i++) add(b2, box, wd2, o * .48, .2, -1.2 + i * .8, [.06, .28, .06]) } b2.position.set(q.x, 0, q.z); b2.rotation.y = Math.atan2(q2.x - q.x, q2.z - q.z); S3.add(b2) }
    // Along a river: reeds and palms on its banks.
    for (const br of BR) if (br.river) { const rd = M(0x6f8a3e, { roughness: 1 }); br.river.forEach((q, k) => { if (k % 3 || hAt(q.x, q.z) < -1) return; for (const o of [-.5, .5]) { const x = q.x + o * (k % 2 ? 1 : .85), z = q.z + (rnd() - .5) * .3; if (hAt(x, z) > SEA - .1 && dRoad(x, z) > .9) add(S3, L.G('mreed', () => new T.ConeGeometry(.025, .5, 4)), rd, x, hAt(x, z) + .22, z).castShadow = false } if (k % 18 === 0) { const x = q.x - br.side * 1.25, z = q.z; if (dRoad(x, z) > .9 && hAt(x, z) > 0) palm2(x, z, .6 + rnd() * .3) } }) }
    // The river where the road crosses mid-way, with a bridge.
    { 
      const bi = RS.reduce((b, q, i) => Math.abs(q.z - ZR) < Math.abs(RS[b].z - ZR) ? i : b, 0), bq = RS[bi], bn = RS[Math.min(RS.length - 1, bi + 1)], br = grp(), wd = M(0x7a5636), wd2 = M(0x5a3a24); add(br, box, wd, 0, .08, 0, [1.5, .12, 3.1]); for (const q of [-1, 1]) { add(br, box, wd2, q * .72, .32, 0, [.08, .08, 3.1]); for (let i = 0; i < 5; i++) add(br, box, wd2, q * .72, .2, -1.45 + i * .72, [.08, .32, .08]) } br.position.set(bq.x, 0, bq.z); br.rotation.y = Math.atan2(bn.x - bq.x, bn.z - bq.z); S3.add(br) }
    for (const br of BR) if (ZR > br.z0 + 3 && ZR < br.z1 - 3) { const bi = br.pts.reduce((b, q, i) => Math.abs(q.z - ZR) < Math.abs(br.pts[b].z - ZR) ? i : b, 0), bq = br.pts[bi], bn = br.pts[Math.min(br.pts.length - 1, bi + 1)], b2 = grp(); add(b2, box, M(0x7a5636), 0, .08, 0, [1.1, .12, 3.1]); b2.position.set(bq.x, 0, bq.z); b2.rotation.y = Math.atan2(bn.x - bq.x, bn.z - bq.z); S3.add(b2) }
    // Everyday life: fields, builders, markets, wells, synagogues, camps, riders, islands and lighthouses (town.js).
    TALKS = []; if (typeof TOWN !== 'undefined') try { const tw = TOWN.build({ welcome: (OPT.welcome && OPT.welcome()) || t('welcome'), S3, hAt, dRoad, dRiver, edge, levels, LMP, curve, BR, TICK, USED, SP, SEA, Z0, Z1, olive, palm2, cam: () => ({ x: CT.x, z: CT.z, r: 6 + (CC3 ? CC3.d : 18) * .85, d: CC3 ? CC3.d : 18, px: CP.x, py: CP.y, pz: CP.z }) }); TALKS = tw.TALKS.map(g => { const i = Math.min(levels.length - 1, Math.max(0, Math.round(-g.v.z / SP))); return Object.assign(g, { stop: i, refs: g.ret && OPT.ret ? (OPT.ret() || levels[i].talk || '') : (levels[i].talk || ''), angle: g.ret && OPT.ret && OPT.ret() ? 'ret' : 'now', part: 0 }) });
      // Groups at the same stop never repeat each other: the first tells the start of the event, the second the rest of it,
      // the third looks back at the stop before, the next ones talk about Jesus coming again.
      const seen = {}; TALKS.forEach(g => { if (g.angle !== 'now') return; const r = seen[g.stop] = (seen[g.stop] || 0) + 1, prev = levels[g.stop - 1];
        if (r === 2) g.part = 1; else if (r === 3 && prev && prev.talk) Object.assign(g, { angle: 'back', refs: prev.talk }); else if (r >= 3 && OPT.ret && OPT.ret()) Object.assign(g, { angle: 'ret', refs: OPT.ret() }); else if (r >= 3) g.part = r % 2 }) } catch (e) { window.MAP_ERR = String(e && e.stack || e) }
    const roomy = (x, z) => USED.every(u => Math.hypot(x - u[0], z - u[1]) > u[2] + .6);
    for (let i = 0; i < N * 5; i++) { const x = -5.6 + rnd() * 11.2, z = 4 - rnd() * ((N - 1) * SP + 10); if (dRoad(x, z) > 1.8 && dRiver(x, z) > 1.4 && Math.abs(x) < edge(z) - .4 && roomy(x, z)) { const land = LAND[(levels[Math.min(levels.length - 1, Math.max(0, Math.round(-z / SP)))] || {}).mark]; if (land === 0xe6c58c || land === 0xe0bf86) palm2(x, z, .7 + rnd() * .4); else if (i % 5 === 0) cyp(x, z); else if (i % 3 === 0) olive(x, z, .8 + rnd() * .3); else tree(x, z, .7 + rnd() * .45) } }
    for (let i = 0; i < Math.ceil(N * 1.2); i++) { const g = grp(), m = new T.MeshStandardMaterial({ color: 0xffffff, roughness: 1, emissive: 0xffffff, emissiveIntensity: .25 }); for (let j = 0; j < 4; j++) add(g, L.G('mcloud' + (j % 2), () => L.lumpy(new T.SphereGeometry(1, 14, 10), .2, 1.3, j)), m, (j - 1.5) * .5, (j % 2) * .15, rnd() * .3, [.45, .32, .35]).castShadow = false; const x0 = (i % 2 ? 1 : -1) * (6 + rnd() * 5); g.position.set(x0, 6 + rnd() * 2.5, 4 - i * 5.2); g.scale.setScalar(1.3 + rnd() * .6); m.transparent = true; m.opacity = .8; m.depthWrite = false; S3.add(g); TICK.push(t => { g.position.x = x0 + 1.2 * Math.sin(t * .05 + i); const d = g.position.distanceTo(CP), dt2 = Math.hypot(g.position.x - CT.x, g.position.z - CT.z); m.opacity = .8 * Math.min(1, Math.max(0, (d - 6) / 8)) * Math.min(1, Math.max(.15, (dt2 - 2) / 6)); g.visible = m.opacity > .02 }) }
    for (const p of NP) add(S3, new T.CylinderGeometry(.6, .64, .08, 24), M(0xf7f0e0), p.x, .1, p.z).castShadow = false;
    try { life(levels, curve, hAt, (x, z) => roomy(x, z) ? dRoad(x, z) : 0, edge, N, LAND, tree, BR) } catch (e) { window.MAP_ERR = String(e && e.stack || e) }
    // Level markers and names ride on the road.
    ui3 = levels.map((lv, i) => {
      const b = document.createElement('button'); b.className = 'm3n ' + (lv.state === 'done' ? 'dn' : lv.state === 'now' ? 'now' : 'lock'); b.dataset.n = lv.n;
      if (lv.state === 'now') b.dataset.a = 'play'; else if (lv.state === 'done') b.dataset.a = lv.due ? 'rev' : 'play'; else b.dataset.a = lv.state === 'soon' ? 'soon' : 'lock'; // A locked level still answers a tap.
      b.textContent = lv.n; b.setAttribute('aria-label', t('level', { n: lv.n }) + ', ' + lv.title);
      const l = document.createElement('div'); l.className = 'm3l' + (lv.state === 'now' ? ' now' : '');
      const line = lv.state === 'done' ? t('learned', { p: lv.score }) : lv.state === 'now' ? (lv.next ? t('play', { n: lv.next }) : t('playLast')) : lv.state === 'soon' ? t('soon') : (lv.prev ? t('opensAt', { p: lv.unlock, n: lv.prev }) : t('locked'));
      l.innerHTML = `<span class="gs">${[...(lv.g || '')].map(c => `<i style="background:${G[c] || '#888'}"></i>`).join('')}</span>${esc(lv.title)}<small>${esc(line)}</small>${lv.due ? `<span class="rm">${esc(t('rememberTag'))}</span>` : ''}`;
      holder.append(b, l); return { b, l, p: NP[i].clone().setY(.15) }
    });
    // Signs at both ends of the road: the era before and the era after, so nobody thinks the story stops here.
    UX = []; const ei = OPT.eraInfo ? OPT.eraInfo() : null;
    if (ei) for (const [d, e, p] of [[-1, ei.prev, V(-1.6, .2, 4.2)], [1, ei.next, V(.8, .2, -(N - 1) * SP - 5)]]) { if (!e) continue; const b = document.createElement('button'); b.className = 'm3x' + (d > 0 ? ' nx' : ''); b.dataset.d = d;
      b.innerHTML = d > 0 ? `<small>${esc(t('nextEra'))}</small>${esc(e.numeral)} · ${esc(e.title)} →` : `<small>${esc(t('prevEra'))}</small>← ${esc(e.numeral)} · ${esc(e.title)}`; holder.append(b); UX.push({ b, p }) }
    START = focus; zMin = -(N - 1) * SP - (ei && ei.next ? 5 : 1); zMax = ei && ei.prev ? 4.5 : 1; size(); jump(focus); navState()
  }
  // The buttons that help people find their way (see mount).
  let NAVR = null, NAVC = null, EV = null, MW = null, FSB = null, UX = [], START = 0, GLOW = null, tipT = 0;
  function ringState() {
    const w = OPT.walk && OPT.walk(); if (!FSB || !w) return; const C = 2 * Math.PI * 17, f = Math.max(0, Math.min(1, w.pct || 0));
    FSB.innerHTML = `<svg class="rg" viewBox="0 0 40 40"><circle cx="20" cy="20" r="17"/><circle class="on" cx="20" cy="20" r="17" stroke-dasharray="${(C * f).toFixed(1)} ${C.toFixed(1)}"/></svg><span>${w.done}</span>${w.due ? `<b>${w.due}</b>` : ''}`
  }
  function walkSheet(on) {
    if (!MW) return; if (!on) { MW.hidden = true; return } if (EV) EV.hidden = true;
    const w = (OPT.walk && OPT.walk()) || {};
    MW.innerHTML = `<div class="sh"><div class="hd"><b>${esc(t('myWalk'))}</b><button class="x" aria-label="close"><svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg></button></div>
<div class="mwb"><div class="n">${esc(t('level', { n: w.cur || w.done || 0 }))} <small>${esc(t('of', { n: w.of || 0 }))}</small></div><u><s style="width:${Math.round((w.pct || 0) * 100)}%"></s></u></div>
<div class="mws"><div><b>${w.done || 0}</b><small>${esc(t('done'))}</small></div><div><b>${w.xp || 0}</b><small>${esc(t('xpEarned'))}</small></div><div><b>${w.due || 0}</b><small>${esc(t('remember'))}</small></div></div>
<div class="mwa">${w.due ? `<button data-w="review">${esc(t(w.due === 1 ? 'remember1' : 'rememberN', { n: w.due }))}</button>` : ''}${w.cur ? `<button class="p" data-w="play">${esc(t('playN', { n: w.cur }))}</button>` : ''}</div>
<button class="mwx" data-w="close"><svg viewBox="0 0 24 24"><path d="M20 12H4M10 6l-6 6 6 6"/></svg>${esc(t('backTimeline'))}</button></div>`;
    MW.hidden = false
  }
  function eraList(on) {
    if (!EV) return; if (!on) { EV.hidden = true; return }
    const L0 = (OPT.eraList && OPT.eraList()) || []; if (!L0.length) return;
    EV.innerHTML = `<div class="sh"><div class="hd"><b>${esc(t('eras'))}</b><button class="x" aria-label="close"><svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg></button></div><div class="ls">${L0.map(e => `<button data-e="${e.i}" class="${e.cur ? 'on' : ''}${e.open ? '' : ' lk'}"><i>${esc(e.numeral)}</i><span><b>${esc(e.title)}</b><small>${e.open ? esc(t('eraDoneOf', { a: e.done, b: e.total })) : esc(t(e.soon ? 'soon' : 'locked'))}${e.now ? ` · <em>${esc(t('eraNow'))}</em>` : ''}</small><u><s style="width:${e.total ? Math.round(e.done / e.total * 100) : 0}%"></s></u></span>${e.cur ? `<q>${esc(t('eraHere'))}</q>` : e.open ? '' : '<svg class="lock" viewBox="0 0 24 24"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>'}</button>`).join('')}</div></div>`;
    EV.hidden = false; const c = EV.querySelector('.on'); if (c) c.scrollIntoView({ block: 'center' })
  }
  function tip(s) { hint.textContent = s; hint.style.opacity = 1; clearTimeout(tipT); tipT = setTimeout(() => { hint.style.opacity = 0 }, 3200) }
  function navState() {
    ringState();
    const cur = OPT.current && OPT.current();
    if (NAVC) { NAVC.hidden = !cur; NAVC.querySelector('b').textContent = cur ? cur.n : '' }
  }
  function flyTo(i, d = 9) { const p = ui3[i].p; Object.assign(CD3, { x: clX(p.x), y: 0, z: cl(p.z), yaw: 0, p: .7, d }); hint.style.opacity = 0; go() }
  function glow(n) { const u = ui3.find(u => +u.b.dataset.n === n); if (!u) return; u.b.classList.remove('seek'); u.l.classList.remove('seek'); void u.b.offsetWidth; u.b.classList.add('seek'); u.l.classList.add('seek'); setTimeout(() => { u.b.classList.remove('seek'); u.l.classList.remove('seek') }, 3300) }
  // Back to the view the map opened with: straight, tilted, the whole stretch of road in sight. The camera glides there.
  function recenter() { const i = Math.max(0, ui3.findIndex(u => +u.b.dataset.n === START)), z = cl(-i * SP); Object.assign(CD3, { x: roadX(z) * .35, y: 0, z, yaw: 0, p: .75, d: 18.4 }); go() }
  // To the level to play now, even when it is on another era's island: the map changes era first, then flies.
  function toCurrent() { const cur = OPT.current && OPT.current(); if (!cur) return; const i = ui3.findIndex(u => +u.b.dataset.n === cur.n);
    if (i >= 0) { flyTo(i); setTimeout(() => glow(cur.n), 800) } else if (OPT.toEra) { GLOW = cur.n; OPT.toEra(cur.era) } }
  function jump(focus) { const i = Math.max(0, ui3.findIndex(u => +u.b.dataset.n === focus)), z = cl(-i * SP); Object.assign(CD3, { x: roadX(z) * .35, y: 0, z, yaw: 0, p: .75, d: 18.4 }); CC3 = null; go();
    if (GLOW != null) { const n = GLOW, k = ui3.findIndex(u => +u.b.dataset.n === n); GLOW = null; if (k >= 0) setTimeout(() => { flyTo(k); setTimeout(() => glow(n), 800) }, 250) } }
  const roadX = z => { let b = RS[0]; for (const q of RS) if (Math.abs(q.z - z) < Math.abs(b.z - z)) b = q; return b ? b.x : 0 };
  const PV3 = V(0, 0), CP = V(0, 0), CT = V(0, 0); let PF2 = null, SNDAT = null, sndT = 0;
  function frame() {
    raf = 0; if (!S3 || !R2 || !holder.getClientRects().length) return; const now = performance.now(), dt = Math.min(.05, lastF ? (now - lastF) / 1000 : .016); lastF = now; mt += dt; L.idle(mt); for (const f of TICK) f(mt, dt);
    if (!drag && (Math.abs(vz) > .002 || Math.abs(vx) > .002)) { CD3.x = clX(CD3.x + vx); CD3.z = cl(CD3.z + vz); vx *= .9; vz *= .9 } const w = holder.clientWidth || 360, h = holder.clientHeight || 520;
    if (!CC3) CC3 = Object.assign({}, CD3); { const k1 = 1 - Math.exp(-dt * (drag ? 14 : 3.2)), k2 = 1 - Math.exp(-dt * (drag ? 12 : 2.6)); CC3.x += (CD3.x - CC3.x) * k1; CC3.y += (CD3.y - CC3.y) * k1; CC3.z += (CD3.z - CC3.z) * k1; let dy = CD3.yaw - CC3.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); CC3.yaw += dy * k2; CC3.p += (CD3.p - CC3.p) * k2; CC3.d += (CD3.d - CC3.d) * k2 }
    CT.set(CC3.x, CC3.y, CC3.z); CP.set(Math.sin(CC3.yaw) * Math.cos(CC3.p), Math.sin(CC3.p), Math.cos(CC3.yaw) * Math.cos(CC3.p)).multiplyScalar(CC3.d).add(CT);
    c3.position.copy(CP); c3.lookAt(CT); L.camAt(CP); sun.position.set(CT.x + 6, 15, CT.z + 7); sun.target.position.copy(CT); if (PF2) PF2.tick(); if (window.MODELS) MODELS.tick(); R2.render(S3, c3); c3.updateMatrixWorld();
    for (const u of ui3) { PV3.copy(u.p).project(c3); const vis = PV3.z < 1 && PV3.y > -1.2 && PV3.y < 1.15, x = (PV3.x + 1) / 2 * w, y = (1 - PV3.y) / 2 * h, s = Math.min(1.1, Math.max(.62, 17 / c3.position.distanceTo(u.p))); for (const e of [u.b, u.l]) { e.style.display = vis ? '' : 'none'; e.style.left = x + 'px'; e.style.top = y + 'px'; e.style.setProperty('--s', s.toFixed(3)) } }
    for (const u of UX) { PV3.copy(u.p).project(c3); const vis = PV3.z < 1 && PV3.y > -1.2 && PV3.y < 1.15; u.b.style.display = vis ? '' : 'none'; u.b.style.left = (PV3.x + 1) / 2 * w + 'px'; u.b.style.top = (1 - PV3.y) / 2 * h + 'px' }
    if (NAVR) { const nd = NAVR.querySelector('svg'); nd.style.transform = `rotate(${(-CC3.yaw * 57.3).toFixed(1)}deg)`; NAVR.classList.toggle('off', Math.abs(Math.atan2(Math.sin(CC3.yaw), Math.cos(CC3.yaw))) > .3 || Math.abs(CC3.d - 18.4) > 6 || Math.abs(CC3.z - CD3.z) > 30) }
    if (bub) { if (mt > bub.until) { bub = null; bubEl.classList.remove('on') } else { const a = bub.e.o.localToWorld(PV3.set(0, bub.e.by != null ? bub.e.by : bub.e.y + .8, 0)); a.project(c3); bubEl.style.left = Math.max(70, Math.min(w - 70, (a.x + 1) / 2 * w)) + 'px'; bubEl.style.top = Math.max(60, (1 - a.y) / 2 * h) + 'px' } }
    if ((sndT += dt) > .5 && typeof SOUND !== 'undefined') { sndT = 0; const near = Math.max(.25, Math.min(1, 1.5 - CC3.d / 16)), a = SNDAT ? SNDAT(CT.x, CT.z) : { sea: 0, water: 0 }; let town = 0, fire = 0, flock = 0; for (const e of L.touches()) { if (rootOf(e.o) !== S3) continue; const k = e.kind; if (!['market', 'synagogue', 'well', 'build', 'leaders', 'neighbours', 'potter', 'smith', 'baker', 'carpenter', 'kids', 'camp', 'fire', 'sheep', 'shepherds'].includes(k)) continue; const d = e.o.getWorldPosition(PV3).distanceTo(CT), q = Math.max(0, 1 - d / 5); if (k === 'camp' || k === 'fire') fire = Math.max(fire, q); else if (k === 'sheep' || k === 'shepherds') flock = Math.max(flock, q); else town = Math.max(town, q) }
      SOUND.mix({ wind: .35 + .3 * (1 - near), birds: .75 * near + .15, sea: Math.max(a.sea, .25 * (1 - near)), water: a.water * near, town: town * near, fire: fire * near, night: 0 }) }
    talkTick(w, h); raf = requestAnimationFrame(frame)
  }
  // People who stand or walk together talk about the level's verses when the camera is close to them.
  // The lines people say around the verses. Frappe's list wins ("first: …", "next: …", "reply: …", "end: …", one per line).
  // The lines people say around the verses. Frappe's list wins: one per line, "first: …", "next: …", "reply: …", "end: …",
  // "back: …" (a group remembering the stop before) or "ret: …" (Jesus coming again). A mood in brackets after the colon,
  // like "reply: [wow] Really?", sets the face and the body: wow, joy, think, doubt, sad, praise, tell.
  const MOOD = { wow: ['😮', 'wow'], joy: ['😊', 'joy'], think: ['🤔', 'think'], doubt: ['🤨', 'doubt'], sad: ['😢', 'sad'], praise: ['🙌', 'praise'], tell: ['', 'tell'] };
  function talkLines() {
    const K = ['first', 'next', 'reply', 'end', 'back', 'ret'], out = {};
    for (const k of K) out[k] = String(t('talk_' + k) || '').split('|').map(x => x.trim()).filter(x => x && x.indexOf('talk_') !== 0);
    const fr = String((OPT.talkLines && OPT.talkLines()) || '').trim();
    if (fr) { const got = {}; fr.split(/\n+/).forEach(l => { const m = l.match(/^\s*(first|next|reply|end|back|ret)\s*:\s*(.+)$/i); if (m) (got[m[1].toLowerCase()] = got[m[1].toLowerCase()] || []).push(m[2].trim()) }); Object.assign(out, got) }
    for (const k of K) out[k] = out[k].map(x => { const m = x.match(/^\[(\w+)\]\s*(.*)$/); return m && MOOD[m[1].toLowerCase()] ? { s: m[2], m: m[1].toLowerCase() } : { s: x, m: '' } });
    return out
  }
  // Who says what. People speak English among themselves; the verse they are talking about is shown to the member on a
  // card of its own, from the member's Bible. Two ways for their words (TOB Life Settings → How people talk):
  //   written: the event's own conversation lines from Frappe (Life Event → What people say), one per verse;
  //   bible:   the verse from an English Bible, with a lead-in ("My father told me:").
  // Written lines win where an event has them; anything missing falls back to the English Bible.
  function talkScript(g, vs, en) {
    const W = talkLines(), n = g.ps.length, pick = (a, i) => a.length ? a[(i + g.off) % a.length] : { s: '', m: '' }, S = []; let who = g.off % n;
    const secs = tx => Math.min(14, 4.5 + String(tx).length / 40), h = Math.ceil(vs.length / 2), mode = (OPT.talkMode && OPT.talkMode()) || 'bible';
    const SAY = (OPT.sayLines && OPT.sayLines(g.refs)) || null, SV = SAY ? Object.values(SAY) : [], ix = vs.map((v, i) => i);
    let use = vs.length >= 4 ? (g.part ? ix.slice(h) : ix.slice(0, h)) : ix; if (g.part && vs.length < 4) use = ix.slice(Math.min(vs.length - 1, 1)).concat(ix.slice(0, 1));
    use = use.slice(0, 5);
    use.forEach((k, i) => {
      const v = vs[k], e = en && en[k], said = mode === 'written' && SAY ? (SAY[e ? e.ref : ''] || SV[k]) : null;
      const lead = i === 0 ? pick(g.angle === 'back' ? W.back : g.angle === 'ret' ? W.ret : g.part ? W.next : W.first, 0) : pick(W.next, i);
      let line = '', mood = lead.m || 'tell', ld = lead.s;
      if (said) { const m = String(said).match(/^\[(\w+)\]\s*(.*)$/); line = m && MOOD[m[1].toLowerCase()] ? m[2] : String(said); if (m && MOOD[m[1].toLowerCase()]) mood = m[1].toLowerCase(); ld = '' }
      else if (e) line = '“' + String(e.text).trim() + '”';
      S.push({ who, v, line, lead: ld, mood, secs: secs(String(v.text).length > line.length ? v.text : line) + 1 });
      if (n > 1) { const r = (who + 1 + (i % Math.max(1, n - 1))) % n, ln = pick(i === use.length - 1 ? W.end : W.reply, i); if (ln.s) S.push({ who: r === who ? (who + 1) % n : r, reply: ln.s, mood: ln.m || (i === use.length - 1 ? 'joy' : 'wow'), secs: 3 }); who = (who + 1 + (i % 2)) % n }
    });
    return S
  }
  const TCOL = ['#E2B24C', '#4FB8AC', '#E57F93', '#9A86E8'];
  let RING = null;
  function ringAt(p, col) {
    if (!S3) return; if (!RING || RING.parent !== S3) { RING = new T.Mesh(new T.RingGeometry(.11, .17, 40), new T.MeshBasicMaterial({ transparent: true, opacity: .85, depthWrite: false, side: T.DoubleSide })); RING.rotation.x = -Math.PI / 2; RING.renderOrder = 3; S3.add(RING) }
    RING.material.color.set(col); RING.userData.p = p; RING.visible = true
  }
  const g0 = g => Math.abs(Math.round(g.v.x * 7 + g.v.z * 3));
  function hideTalk() { if (TALK) TALK.g.ps.forEach((p, j) => L.doing(p, TALK.g.base[j])); TALK = null; if (talkEl) talkEl.classList.remove('on'); if (vcard) vcard.classList.remove('on'); if (RING) RING.visible = false; if (emoEl) emoEl.classList.remove('on') }
  function talkTick(w, h) {
    if (!TALKS.length || !OPT.verses || !CC3 || CC3.d > 7.5) { hideTalk(); return }
    let best = null, bd = 2.8; for (const g of TALKS) { if (!g.v.R.visible || !g.refs) continue; const d = Math.hypot(g.v.x - CT.x, g.v.z - CT.z); if (d < bd) { bd = d; best = g } }
    if (!best) { hideTalk(); return }
    const vs = TCACHE[best.refs]; if (vs === undefined) { TCACHE[best.refs] = null; Promise.resolve(OPT.verses(best.refs)).then(r => { TCACHE[best.refs] = Array.isArray(r) ? r.filter(x => x && x.text) : [] }, () => { TCACHE[best.refs] = [] }); return } if (!vs || !vs.length) { hideTalk(); return }
    // A real conversation: one person starts the story in the event's verses (in the phone's Bible language), the others
    // react and carry it on, verse after verse, in order. The lines around the verses come from Frappe (TOB Life Settings
    // → Map talk lines), or the app's own words; they follow the English-only switch like every other word.
    if (!TALK || TALK.g !== best) { hideTalk(); const en = OPT.versesEn ? OPT.versesEn(best.refs) : null; TALK = { g: best, t0: mt, k: -1, s: talkScript(best, vs, Array.isArray(en) ? en : null), at: 0, end: 0 } }
    if (mt >= TALK.end) { TALK.k++; const tn = TALK.s[TALK.k % TALK.s.length], sp0 = best.ps[tn.who % best.ps.length]; TALK.sp = sp0; TALK.end = mt + tn.secs;
      // The one talking acts out the mood (telling, amazed, glad, unsure…); the others listen in their own way: nodding,
      // thinking, amazed. Faces are small emoji over the heads, as the figures have none of their own.
      const RE = ['listen', 'think', 'nod', 'wow'], mo = MOOD[tn.mood] || MOOD.tell;
      best.ps.forEach((p, j) => L.doing(p, p === sp0 ? mo[1] : (best.base[j] === 'walktalk' ? 'walktalk' : best.base[j] === 'walk' ? 'walk' : tn.v ? RE[(j + TALK.k) % RE.length] : 'nod')));
      // The speaker's colour: a glowing ring at their feet, the edge of their bubble and the dot on the verse card match,
      // so the member sees who is talking about which verse.
      const col = TCOL[tn.who % TCOL.length]; talkEl.style.setProperty('--sc', col); ringAt(sp0, col);
      if (tn.v) { const tx = String(tn.v.text).trim(), cut = x => x.length > 190 ? x.slice(0, 187).replace(/\s+\S*$/, '') + '…' : x;
        talkEl.className = 'vt sp'; talkEl.innerHTML = `${tn.lead ? `<em>${esc(tn.lead)}</em>` : ''}${tn.line ? `<p>${esc(cut(tn.line))}</p>` : ''}`; talkEl.dataset.ref = tn.v.ref || '';
        if (!tn.line && !tn.lead) talkEl.className = 'vt sp off';
        vcard.style.setProperty('--sc', col); vcard.innerHTML = `<div class="h"><i></i>${esc(t('talkAbout'))}</div><p>${esc(tx)}</p><small><span>${esc(tn.v.ref || '')}</span><span class="mr">${esc(t('readMore'))}</span></small>`; vcard.dataset.ref = tn.v.ref || ''; vcard.classList.remove('on'); void vcard.offsetWidth; { const p = vcard.querySelector('p'); vcard.classList.toggle('long', !!(tn.v.ref && OPT.openRef) && p.scrollHeight > p.clientHeight + 2) } vcard.classList.add('on') }
      else { talkEl.className = 'vt rp'; talkEl.innerHTML = `${mo[0] ? `<i>${mo[0]}</i>` : ''}<p>${esc(tn.reply)}</p>`; talkEl.dataset.ref = '' }
      // One listener shows a face while a verse is told.
      TALK.emo = null; TALK.emc = false; if (tn.v && best.ps.length > 1 && TALK.k % 2 === 0) { const j = (tn.who + 1 + TALK.k) % best.ps.length, f = ['🙂', '🤔', '😮', '🙏'][(TALK.k / 2 + g0(best)) % 4 | 0]; if (best.ps[j] !== sp0) { TALK.emo = best.ps[j]; emoEl.textContent = f; emoEl.classList.remove('on'); void emoEl.offsetWidth; emoEl.classList.add('on') } }
      if (!TALK.emo) emoEl.classList.remove('on')
      void talkEl.offsetWidth; talkEl.classList.add('on') }
    const sp = TALK.sp;
    if (RING && RING.visible && RING.userData.p) { RING.userData.p.getWorldPosition(RING.position); S3.worldToLocal(RING.position); RING.position.y += .04; const k = 1 + .08 * Math.sin(mt * 5); RING.scale.set(k, k, k); RING.material.opacity = .65 + .25 * Math.sin(mt * 5) }
    const a = sp.localToWorld(PV3.set(0, 1.75, 0)); a.project(c3); let box = null; if (a.z > 1) talkEl.style.opacity = 0; else {
      const bw = talkEl.offsetWidth, bh = talkEl.offsetHeight, x = Math.max(120, Math.min(w - 176, (a.x + 1) / 2 * w)), y = Math.max(bh + 46, Math.min((1 - a.y) / 2 * h, vcard.classList.contains('on') ? vcard.offsetTop : h));
      talkEl.style.opacity = ''; talkEl.style.left = x + 'px'; talkEl.style.top = y + 'px'; if (bw) box = { l: x - bw / 2, r: x + bw / 2, t: y - bh - BUB_UP, b: y } }
    if (TALK.emo) { const b = TALK.emo.localToWorld(PV3.set(0, 1.55, 0)); b.project(c3);
      const q = emoSpot(b.z > 1 ? -99 : (b.x + 1) / 2 * w, (1 - b.y) / 2 * h, box, w, vcard.classList.contains('on') ? vcard.offsetTop : h, TALK.emc); TALK.emc = q.corner; emoEl.style.left = q.x + 'px'; emoEl.style.top = q.y + 'px' }
  }
  // Where a listener's face goes: over their head while that place is free. When the bubble, the verse card or the edge
  // of the screen is in the way, on the bubble's top corner on their side, clear of the words. It stays there until the
  // next turn (`stay`), so it doesn't jump while the map moves. (x, y) is the face's bottom middle; it is 22px and rises.
  const BUB_UP = 14, EMO = { side: 15, up: 38 };
  function emoSpot(x, y, box, w, floor, stay) {
    const off = x < EMO.side || x > w - EMO.side || y < EMO.up || y > floor;
    const hit = box && x + EMO.side > box.l && x - EMO.side < box.r && y > box.t && y - EMO.up < box.b;
    if (!box || !(off || hit || stay)) return { x, y, corner: false };
    return { x: Math.max(EMO.side, Math.min(w - EMO.side, x < (box.l + box.r) / 2 ? box.l + 6 : box.r - 6)), y: Math.max(EMO.up, box.t + 6), corner: true }
  }
  // Touching the map: the thing under the finger answers, and the camera comes down close to it.
  const RC3 = new T.Raycaster(), N3 = new T.Vector2(), rootOf = o => { while (o.parent) o = o.parent; return o };
  function tapAt(x, y) {
    if (!S3) return; const w = holder.clientWidth, h = holder.clientHeight; N3.set(x / w * 2 - 1, -(y / h) * 2 + 1); RC3.setFromCamera(N3, c3); RC3.camera = c3; let hit = null, e = null;
    for (const q of RC3.intersectObjects(S3.children, true)) { if (q.object.isSprite || q.object.isLineSegments) continue; hit = q; break }
    if (hit) for (let n = hit.object; n; n = n.parent) if (n.userData.tk) { e = n.userData.tk; break }
    if (!e || e.kind === 'water') { let best = 1e9; for (const c of L.touches()) { if (rootOf(c.o) !== S3 || c.kind === 'water') continue; const a = c.o.localToWorld(PV3.set(0, c.y, 0)), d = a.distanceTo(c3.position); a.project(c3); if (a.z > 1) continue; const px = (a.x + 1) / 2 * w, py = (1 - a.y) / 2 * h, ppu = h / (2 * Math.tan(c3.fov * Math.PI / 360) * d), r = Math.max(24, c.r * ppu), dd = Math.hypot(px - x, py - y); if (dd < r && dd / r < best) { best = dd / r; e = c } } if (!e && hit && hit.object.userData.tk) e = hit.object.userData.tk }
    if (!e) return;
    L.poke(e, hit ? hit.point : null); if (typeof SOUND !== 'undefined') SOUND.tap(e.kind, e.say); const lines = String(t('say_' + (e.say || e.kind))).split('|'), sx = lines[(e.n - 1) % lines.length]; if (sx && sx.indexOf('say_') !== 0) { bubEl.textContent = sx; bub = { e, until: mt + 2.9 }; bubEl.classList.remove('on'); void bubEl.offsetWidth; bubEl.classList.add('on') }
    hint.style.opacity = 0; go()
  }
  // Life on the island: people on the road, shepherds and sheep, camels in the desert, deer in the woods, boats on the sea, birds.
  function life(levels, curve, hAt, dRoad, edge, N, LAND, tree, BR) {
    const SEA = -.35;
    const SC = typeof SCENERY !== 'undefined' ? SCENERY : null, len = (N - 1) * SP + 11, Q = V(0, 0), TG = V(0, 0), at = (o, x, z) => { o.position.set(x, hAt(x, z), z); return o };
    const free = (r0, z0, z1) => { for (let k = 0; k < 30; k++) { const x = (rnd() - .5) * 2 * 5.2, z = z0 + rnd() * (z1 - z0); if (dRoad(x, z) > r0 && Math.abs(x) < edge(z) - 1 && hAt(x, z) > -.1) return [x, z] } return null };
    const folk = [[0x7a5236, { turban: 0xd8c8a8, beard: 1 }], [0x9a5a6a, { veil: 0xe8dcc0 }], [0x4f6b5a, { turban: 0xe8dcc2 }], [0x6a7a9a, { veil: 0xd8c8a8 }], [0x8a6a4a, { turban: 0xc8b890, staff: 1 }]];
    // Travellers on the road, both ways.
    for (let i = 0; i < Math.max(4, Math.round(N * .6)); i++) { const [rb, o] = folk[i % folk.length], p = L.person(S3, 0, 0, 0, .34, rb, Object.assign({}, o, { beard: o.beard ? L.MT(0x2a1c17, 'hair', [2, 2]) : undefined })); L.doing(p, 'walk'); const u0 = rnd(), sp = (.0016 + rnd() * .0018) * (i % 2 ? 1 : -1), lane = (i % 2 ? .28 : -.28);
      TICK.push(t => { const u = (((u0 + t * sp) % 1) + 1) % 1; curve.getPointAt(u, Q); curve.getTangentAt(u, TG); const nx = -TG.z, nz = TG.x, x = Q.x + nx * lane, z = Q.z + nz * lane; p.position.set(x, hAt(x, z) + .02, z); p.rotation.y = sp > 0 ? Math.atan2(-TG.z, TG.x) : Math.atan2(TG.z, -TG.x) }) }
    // On each side road: a family with the donkey (Mary holding the child) on long journeys, two walking together on a trip.
    for (const br of BR || []) { const long = !br.trip, grp2 = []; if (long) { const dk = L.donkey(S3, 0, 0, .32, true, true); L.touch(dk.g, 'donkey', { y: 1.1, by: 2.2, r: .5 }); grp2.push({ o: dk.g, w: dk, lag: 0 }); const jo = L.person(S3, 0, 0, 0, .34, 0x4f6b5a, { turban: 0xd9c39a, staff: 1, beard: L.MT(0x3a251b, 'hair', [2, 2]) }); L.doing(jo, 'walk'); grp2.push({ o: jo, lag: .025, side: .3 }) }
      else { [[0x9a5a6a, { veil: 0xe8dcc0 }], [0x6a7a9a, { veil: 0xd8c8a8 }]].forEach(([rb, o], k) => { const p = L.person(S3, 0, 0, 0, .34, rb, o); L.doing(p, k ? 'walktalk' : 'walk'); grp2.push({ o: p, lag: k * .02, side: k ? .25 : -.05 }) }) }
      const len2 = br.curve.getLength(); TICK.push(t => { const span = 1, ph = (t * .5 / len2) % (2 * span), dir = ph < span ? 1 : -1; grp2.forEach(g => { const u = Math.min(.999, Math.max(0, (dir > 0 ? ph : 2 * span - ph) - g.lag * dir)); br.curve.getPointAt(u, Q); br.curve.getTangentAt(u, TG); const x = Q.x - TG.z * (g.side || 0), z = Q.z + TG.x * (g.side || 0); g.o.position.set(x, hAt(x, z) + .02, z); g.o.rotation.y = dir > 0 ? Math.atan2(-TG.z, TG.x) : Math.atan2(TG.z, -TG.x); if (g.w) { const f = t * 5; g.w.b.position.y = .03 * Math.sin(f * 2); for (const l of g.w.legs) { l.hip.rotation.z = .3 * Math.sin(f + l.ph1); l.kn.rotation.z = -.6 * Math.max(0, Math.cos(f + l.ph1)) } } }) });
      // A little boat on the river.
      if (br.river) { const SC2 = typeof SCENERY !== 'undefined' ? SCENERY : null; if (SC2) { const bt = SC2.boat(S3, false); bt.scale.setScalar(.3); const rw = L.person(bt, -.05, .14, 0, .78, 0x5a6a7a, { turban: 0xd8c8a8 }); L.doing(rw, 'row'); L.touch(bt, 'boat', { y: .4, by: 1.5, r: .5, on: () => L.burst(S3, bt.position.clone(), 'splash', 8) }); const RV = br.river, n = RV.length; TICK.push(t => { const ph = (t * .02) % 2, u = ph < 1 ? ph : 2 - ph, i = Math.min(n - 2, Math.floor(u * (n - 1) * .85)), q = RV[i], q2 = RV[i + 1]; bt.position.set(q.x, -.4 + .02 * Math.sin(t * 2), q.z); bt.rotation.y = Math.atan2(-(q2.z - q.z), q2.x - q.x) + (ph < 1 ? 0 : Math.PI) }) } } }
    // Shepherds with their sheep near fields and stables, and here and there on the grass.
    levels.forEach((lv, i) => { if (!['field', 'stable', 'hill', 'village', 'house', 'garden'].includes(lv.mark) && i % 3) return; const c = free(2, -i * SP - 2.5, -i * SP + 2.5); if (!c) return; const fl = []; for (let k = 0; k < 5; k++) { const s = L.sheep(S3, 0, 0, rnd() * 6, .42); fl.push([s, c[0] + (rnd() - .5) * 1.4, c[1] + (rnd() - .5) * 1.4, rnd() * 6]) } const sh = at(L.person(S3, 0, 0, 0, .36, 0x8a6a4a, { turban: 0xe8dcc2, staff: 1 }), c[0] + .9, c[1] + .4); sh.rotation.y = -.9; L.doing(sh, 'look');
      TICK.push(t => fl.forEach(([s, x, z, ph]) => { const a = t * .06 + ph, xx = x + .3 * Math.cos(a), zz2 = z + .3 * Math.sin(a); at(s, xx, zz2); s.rotation.y = -a + Math.PI })) });
    // A camel caravan where the road crosses desert.
    const dbr = (BR || []).find(b => b.look === 'desert'), di = dbr ? -1 : levels.findIndex(lv => LAND[lv.mark] === 0xe6c58c || LAND[lv.mark] === 0xe0bf86); if (dbr) { const cams = [0, 1, 2].map(k => { const c = L.camel(S3, 0, 0, .2, [0xd6a873, 0xc79361, 0xe0ba8b][k], { c1: [0x7c1728, 0x34246b, 0x0d4c52][k], c2: 0xd98a2b, none: k > 0 ? 1 : 0, robe: 0x6a4a8a, turban: 0xe8dcc2 }, -1, 0); L.touch(c.g, 'camel', { y: 2.2, by: 3.6, r: .5 }); return c }); TICK.push(t => cams.forEach((c, k) => { const u = Math.min(.999, ((t * .006 + .5 - k * .03) % 1 + 1) % 1); dbr.curve.getPointAt(u, Q); dbr.curve.getTangentAt(u, TG); const x = Q.x + TG.z * .35, z = Q.z - TG.x * .35; c.g.position.set(x, hAt(x, z), z); c.g.rotation.y = Math.atan2(-TG.z, TG.x); const f = t * 4 + k; (c.legs || []).forEach(l => { if (l.hip) l.hip.rotation.z = .3 * Math.sin(f + (l.ph1 || l.ph || 0)) }) })) } if (di >= 0) { const cams = [0, 1, 2].map(k => { const c = L.camel(S3, 0, 0, .2, [0xd6a873, 0xc79361, 0xe0ba8b][k], { c1: [0x7c1728, 0x34246b, 0x0d4c52][k], c2: 0xd98a2b, none: k > 0 ? 1 : 0, robe: 0x6a4a8a, turban: 0xe8dcc2 }, -1, 0); L.touch(c.g, 'camel', { y: 2.2, by: 3.6, r: .5 }); return c }); const u0 = Math.max(0, (di * SP + 5 - 3) / len);
      TICK.push(t => cams.forEach((c, k) => { const u = Math.min(.999, u0 + ((t * .0012 + .02 - k * .012) % .08 + .08) % .08); curve.getPointAt(u, Q); curve.getTangentAt(u, TG); c.g.position.set(Q.x + .3, hAt(Q.x + .3, Q.z), Q.z); c.g.rotation.y = Math.atan2(-TG.z, TG.x); const f = t * 4 + k; (c.legs || []).forEach(l => { if (l.hip) l.hip.rotation.z = .3 * Math.sin(f + (l.ph1 || l.ph || 0)) }) })) }
    if (!SC) return;
    // Deer in a wood.
    for (let k = 0; k < 2; k++) { const c = free(2.4, -(N - 1) * SP * (k ? .7 : .25) - 2, -(N - 1) * SP * (k ? .7 : .25) + 2); if (!c) continue; for (let j = 0; j < 3; j++) { const x = c[0] + (rnd() - .5) * 2, z = c[1] + (rnd() - .5) * 2; if (hAt(x, z) > 0) tree(x, z, .9 + rnd() * .3) } for (let j = 0; j < 2; j++) { const b = SC.beast(S3, j ? 'goat2' : 'deer'); b.g.scale.setScalar(.42); const be = L.touch(b.g, j ? 'goat' : 'deer', { y: .7 * b.s, by: 1.3 * b.s, r: .5 }); let p = [c[0] + j * .6, c[1]], tg = p.slice(), wait = 2, last = 0, seen = -99; TICK.push(t => { const dt = Math.min(.05, t - last); last = t; if (be.t0 !== seen) { seen = be.t0; tg = [c[0] + (rnd() - .5) * 3, c[1] + (rnd() - .5) * 3] } const dx = tg[0] - p[0], dz = tg[1] - p[1], dd = Math.hypot(dx, dz), mv = dd > .05; if (mv) { const st = Math.min(dd, dt * (L.since(be) < 2 ? 1.2 : .25)); p[0] += dx / dd * st; p[1] += dz / dd * st; b.g.rotation.y = Math.atan2(-dz, dx) } else if ((wait -= dt) < 0) { wait = 2 + rnd() * 4; tg = [c[0] + (rnd() - .5) * 2.2, c[1] + (rnd() - .5) * 2.2] } at(b.g, p[0], p[1]); b.legs.forEach(l => { l.hip.rotation.z = mv ? .45 * Math.sin(t * 10 + l.ph) : 0 }); b.neck.rotation.z = mv ? 0 : -.85 }) } }
    // Fishing boats on the sea.
    for (let k = 0; k < Math.max(3, Math.round(N / 3)); k++) { const bt = SC.boat(S3, k % 2 === 0); bt.scale.setScalar(.42); const fm = L.person(bt, k % 2 ? -.05 : .35, .14, 0, .78, 0x6d5a44, { turban: 0xd8c8a8 }); L.doing(fm, k % 2 ? 'row' : 'cast'); const side = k % 2 ? 1 : -1, z0 = 2 - k * (len / Math.max(3, Math.round(N / 3))), be = L.touch(bt, 'boat', { y: .4, by: 1.5, r: .7, on: () => L.burst(S3, bt.position.clone(), 'splash', 10) });
      TICK.push(t => { const x = side * (8.6 + 1.2 * Math.sin(t * .05 + k)), z = z0 + 1.6 * Math.sin(t * .04 + k * 2), q = L.since(be); bt.position.set(x, -.38 + .03 * Math.sin(t * 1.5 + k), z); bt.rotation.y = side > 0 ? Math.PI / 2 : -Math.PI / 2; bt.rotation.z = .04 * Math.sin(t * 1.2 + k) + (q < 1.5 ? .25 * Math.sin(q * 9) * (1 - q / 1.5) : 0) }) }
    // Dolphins leaping out at sea, in twos and threes.
    const dm = L.MC('dolphin', () => L.MT(0x5f7080, 'skin', [2, 2], { roughness: .35 })), db = L.MC('dolphinb', () => M(0xd8dde2, { roughness: .4 }));
    for (let k = 0; k < 3; k++) { const side = k % 2 ? 1 : -1, zc = -k * len / 3 - 2, pod = [], anc = new T.Group(); S3.add(anc); for (let j = 0; j < 2 + (k % 2); j++) { const g = new T.Group(); S3.add(g); add(g, ball, dm, 0, 0, 0, [.32, .08, .08]); add(g, ball, db, .02, -.03, 0, [.26, .05, .06]); add(g, L.G('dfin', () => new T.ConeGeometry(.04, .12, 4)), dm, -.02, .1, 0).rotation.z = -.4; add(g, L.G('dtail', () => new T.ConeGeometry(.06, .12, 4).rotateZ(Math.PI / 2)), dm, -.36, 0, 0).scale.set(1, .4, 1.6); add(g, L.G('dnose', () => new T.ConeGeometry(.03, .1, 6).rotateZ(-Math.PI / 2)), dm, .36, -.01, 0); pod.push(g) }
      const de = L.touch(anc, 'dolphin', { y: 0, by: .8, r: 1.2 }); TICK.push(t => { const big = L.since(de) < 3 ? 1.8 : 1; anc.position.set(side * 9.4, SEA, zc + 2 * Math.sin(t * .03 + k)); pod.forEach((g, j) => { const P = 2.6, q = ((t + j * .45 + k) % P) / P, x = anc.position.x + side * (.4 * j) + Math.sin(t * .05 + j) * .5, z = anc.position.z - 2 + q * 4 + j * .5, y = SEA - .25 + Math.sin(Math.PI * Math.min(1, q * 1.6)) * .6 * big * (q < .62 ? 1 : 0); g.position.set(x, y, z); g.rotation.set(0, -Math.PI / 2, (q < .62 ? Math.cos(Math.PI * q * 1.6) * .9 : -.4)); g.visible = y > SEA - .2; if (q > .6 && q < .63) L.burst(S3, V(x, SEA + .02, z), 'splash', 5) }) }) }
    // Seagulls circling over the beaches.
    for (let k = 0; k < 4; k++) { const side = k % 2 ? 1 : -1, cz = -k * len / 4 - 1; for (let j = 0; j < 3; j++) { const b = SC.bird(S3, 0xf6f6f2, .8); L.touch(b, 'bird', { y: 0, by: .35, r: .3 }); TICK.push(t => { const a = t * (.35 + j * .05) + j * 2 + k, r = 1.2 + j * .4; b.position.set(side * (edge(cz) + .4) + Math.cos(a) * r, 1.8 + .3 * Math.sin(t * .8 + j), cz + Math.sin(a) * r); b.rotation.y = -a - Math.PI / 2; SC.flap(b, t + j, Math.sin(t * .9 + j) > .2 ? 0 : 9, .7) }) } }
    // Flocks wheeling over the land. Each has its own fixed home along the road (never tied to the camera), and drifts a little.
    const NF = Math.max(2, Math.round(len / 12));
    for (let f = 0; f < NF; f++) { const hx = (f % 2 ? 1.8 : -1.8), hz = -(f + .5) * len / NF, wh = f % 2 ? 1 : -1, white = f % 3 === 1; for (let i = 0; i < 6; i++) { const b = SC.bird(S3, white ? 0xf2f0ea : 0x3a3028, .9), be = L.touch(b, 'bird', { y: 0, by: .4, r: .3 }), row = Math.ceil(i / 2), sd = i % 2 ? 1 : -1; TICK.push(t => { const a = t * (.14 + (f % 3) * .03) * wh - row * .08 * wh, r = 3 + (f % 2) * 1.2 + sd * row * .25, sc = L.since(be) < 3 ? 1.8 : 1, cx = hx + 1.2 * Math.sin(t * .05 + f * 1.7), cz = hz + 1.5 * Math.cos(t * .04 + f); b.position.set(cx + Math.cos(a) * r * sc, 3.4 + (f % 2) * .8 + .2 * Math.sin(t + i), cz + Math.sin(a) * r * sc); b.rotation.y = -a - Math.PI / 2 + (wh > 0 ? 0 : Math.PI); SC.flap(b, t + i * .3, Math.sin(t * .7 + i) > .4 ? 0 : 11, .8) }) } }
  }
  const go = () => { if (!raf) { lastF = 0; raf = requestAnimationFrame(frame) } };
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  return { mount, show, redraw: go }
})();
