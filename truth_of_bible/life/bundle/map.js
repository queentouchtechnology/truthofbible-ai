// Walk with Jesus: the journey map. A floating island with a winding road; one stop per level of the era,
// each with a small landmark from its Frappe row (temple, stable, village, desert …). Drag to travel the road.
'use strict';
const MAP3D = (() => {
  const L = LIFE3D, { M, add, ball, box, V, limb, rnd, sheep, stable, gold } = L;
  let R2 = null, S3 = null, c3 = null, sun = null, holder = null, cv2 = null, ui3 = [], raf = 0, fz = 0, vz = 0, drag = null, zMin = 0, zMax = 1, RS = [], hint = null, built = '', TICK = [], mt = 0, lastF = 0, CD3 = { x: 0, y: 0, z: 0, yaw: 0, p: .75, d: 18.4 }, CC3 = null, vx = 0, bub = null, bubEl = null, mapHAt = null; const FP3 = V(0, 0), PT3 = new Map();
  const SP = 6, XS = [-2.4, 0, 2.4, 0];
  const G = { M: '#9E3B2F', K: '#B7862E', L: '#4E7A4A', J: '#2F5D8A' };

  function clear() { TICK = []; CC3 = null; bub = null; if (S3) { L.forget(S3); S3.traverse(n => { if (n.geometry && n.geometry !== ball && n.geometry !== box && !L.isShared(n.geometry)) n.geometry.dispose(); if (n.material) (Array.isArray(n.material) ? n.material : [n.material]).forEach(x => x.dispose()) }); } S3 = null; ui3.forEach(u => { u.b.remove(); u.l.remove() }); ui3 = [] }

  function mount(el, onPick) {
    holder = el; holder.innerHTML = ''; cv2 = document.createElement('canvas'); holder.append(cv2);
    try { R2 = new T.WebGLRenderer({ canvas: cv2, antialias: true }) } catch (e) { R2 = null; holder.textContent = t('no3d'); return false }
    R2.setPixelRatio(Math.min(1.5, devicePixelRatio || 1)); R2.shadowMap.enabled = true; R2.shadowMap.type = T.PCFSoftShadowMap; R2.toneMapping = T.ACESFilmicToneMapping; R2.toneMappingExposure = 1.05;
    hint = document.createElement('div'); hint.className = 'm3h'; hint.textContent = t('drag'); holder.append(hint);
    bubEl = document.createElement('div'); bubEl.className = 'bub'; holder.append(bubEl);
    // One button to see the map on the whole screen, and back.
    const EXP = '<svg viewBox="0 0 24 24"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg>', SHR = '<svg viewBox="0 0 24 24"><path d="M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5"/></svg>';
    const fsb = document.createElement('button'); fsb.className = 'm3f'; holder.append(fsb);
    const setFull = on => { holder.classList.toggle('full', on); fsb.innerHTML = on ? SHR : EXP; fsb.setAttribute('aria-label', t(on ? 'smallMap' : 'fullMap')); if (c3) { size(); go() } };
    fsb.addEventListener('click', e => { e.stopPropagation(); setFull(!holder.classList.contains('full')) }); setFull(false);
    window.lifeMapFull = () => { if (holder.classList.contains('full')) { setFull(false); return true } return false }; cv2.style.touchAction = 'none';
    // Free camera: one finger moves anywhere, two fingers pinch to zoom, twist to turn and slide up or down to tilt.
    // With a mouse: drag to move, right-drag or Shift-drag to turn and tilt, wheel to zoom.
    cv2.addEventListener('contextmenu', e => e.preventDefault());
    cv2.addEventListener('pointerdown', e => { PT3.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (PT3.size === 1) drag = { y: e.clientY, x: e.clientX, x0: e.clientX, y0: e.clientY, t: performance.now(), moved: 0, turn: e.button === 2 || e.shiftKey }; else if (PT3.size === 2) { const [a, b] = [...PT3.values()]; drag = Object.assign(drag || {}, { two: { d: Math.hypot(a.x - b.x, a.y - b.y), a: Math.atan2(b.y - a.y, b.x - a.x), my: (a.y + b.y) / 2 }, moved: 99 }) } vx = vz = 0; try { cv2.setPointerCapture(e.pointerId) } catch (_) { } hint.style.opacity = 0 });
    cv2.addEventListener('pointermove', e => {
      if (!drag || !PT3.has(e.pointerId)) return; PT3.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (PT3.size >= 2) { const [a, b] = [...PT3.values()], d = Math.hypot(a.x - b.x, a.y - b.y), an = Math.atan2(b.y - a.y, b.x - a.x), my = (a.y + b.y) / 2, o = drag.two; if (o) { CD3.d = clD(CD3.d * o.d / Math.max(1, d)); let da = an - o.a; da = Math.atan2(Math.sin(da), Math.cos(da)); CD3.yaw -= da; CD3.p = clP(CD3.p + (my - o.my) * .006) } drag.two = { d, a: an, my }; go(); return }
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY; drag.moved += Math.abs(dx) + Math.abs(dy); if (drag.moved <= 8) return;
      if (drag.turn || e.buttons === 2) { CD3.yaw -= dx * .008; CD3.p = clP(CD3.p + dy * .005); go(); return }
      const k = CD3.d * .0021, cy = Math.cos(CD3.yaw), sy = Math.sin(CD3.yaw), mx = -(cy * dx) * k + (-sy) * (-dy) * k, mz = -(-sy * dx) * k + (-cy) * (-dy) * k; CD3.x = clX(CD3.x + mx); CD3.z = cl(CD3.z + mz); CD3.y = 0; vx = mx; vz = mz; go() });
    const up = e => { PT3.delete(e.pointerId); if (PT3.size) { if (drag) drag.two = null; return } if (drag && drag.moved <= 8 && performance.now() - drag.t < 450) { const r = cv2.getBoundingClientRect(); tapAt(drag.x0 - r.left, drag.y0 - r.top) } drag = null; go() }; cv2.addEventListener('pointerup', up); cv2.addEventListener('pointercancel', up);
    holder.addEventListener('wheel', e => { e.preventDefault(); if (e.shiftKey) CD3.yaw -= e.deltaY * .004; else CD3.d = clD(CD3.d * Math.exp(e.deltaY * .0012)); hint.style.opacity = 0; go() }, { passive: false });
    holder.addEventListener('click', e => { const b = e.target.closest('.m3n'); if (b && !b.disabled) onPick(+b.dataset.n, b.dataset.a) });
    new ResizeObserver(() => { size(); go() }).observe(holder); return true
  }
  const cl = z => Math.min(zMax + 2, Math.max(zMin - 4, z)), clX = x => Math.max(-9, Math.min(9, x)), clD = d => Math.max(3.2, Math.min(30, d)), clP = p => Math.max(.3, Math.min(1.38, p));
  function size() { if (!R2) return; const w = holder.clientWidth || 360, h = holder.clientHeight || 520; R2.setSize(w, h, false); c3.aspect = w / h; c3.updateProjectionMatrix() }

  // levels: [{n, title, state:'done'|'now'|'lock'|'soon', score, due, mark, g:'ML'}]; focus: the level to start at.
  function show(levels, focus) {
    if (!R2) return; const key = JSON.stringify(levels.map(l => [l.n, l.state, l.score, l.due, l.mark]));
    if (key === built && S3) { jump(focus); return }
    clear(); built = key; L.reseed(7);
    S3 = new T.Scene(); S3.environment = L.env(R2, 'day'); S3.background = new T.Color(0xcfe4f2); S3.fog = new T.Fog(0xcfe4f2, 30, 80); c3 = new T.PerspectiveCamera(46, 1, .1, 140);
    S3.add(new T.HemisphereLight(0xeaf3ff, 0x7a6a4a, 1.15)); sun = new T.DirectionalLight(0xfff1d6, 2.5); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); Object.assign(sun.shadow.camera, { left: -15, right: 15, top: 15, bottom: -15, near: 1, far: 60 }); sun.shadow.normalBias = .04; S3.add(sun, sun.target);
    const N = Math.max(2, levels.length), NP = levels.map((_, i) => V(XS[i % 4], 0, -i * SP)); if (NP.length < 2) NP.push(V(0, 0, -SP));
    const curve = new T.CatmullRomCurve3([V(-1.6, 0, 5), ...NP, V(.8, 0, -(N - 1) * SP - 6)]); RS = curve.getSpacedPoints(Math.max(200, N * 40));
    const dRoad = (x, z) => { let m = 1e9; const i0 = Math.max(0, Math.floor((-z + 5) / ((N - 1) * SP + 11) * RS.length) - 40), i1 = Math.min(RS.length, i0 + 80); for (let i = i0; i < i1; i++) { const dx = x - RS[i].x, dz = z - RS[i].z, q = dx * dx + dz * dz; if (q < m) m = q } return Math.sqrt(m) };
    const ZR = -(Math.floor(N / 2) * SP + 3), Z0 = 6.5, Z1 = -(N - 1) * SP - 8, edge = z => 6.2 + .45 * Math.sin(z * .7) + .3 * Math.sin(z * 1.9 + 1), SEA = -.35, coast = (x, z) => Math.min(edge(z) - Math.abs(x), z - (Z1 + .4 * Math.cos(x * .6)), (Z0 - .4 * Math.cos(x * .5)) - z);
    const hAt = (x, z) => { const c = coast(x, z); if (c < -1.6) return -1.4; const d = dRoad(x, z), k = Math.min(1, Math.max(0, (d - 1.3) / 3)), e = k * k * (3 - 2 * k); let h = (.3 * Math.sin(x * .42 + z * .23) + .2 * Math.sin(x * .9 - z * .55 + 1) + .1 * Math.sin(x * 1.7 + z * 1.3) + .9 * Math.max(0, Math.sin(z * .19 + 1)) * Math.min(1, Math.abs(x) / 4)) * e; const r = Math.abs(z - ZR); if (r < 1.5) h = Math.min(h, -.62 + r * .3); if (c < 1.8) { const k = Math.min(1, Math.max(0, (c + 1.6) / 3.4)), e2 = k * k * (3 - 2 * k); h = h * e2 + (1 - e2) * -1.4 + .25 * e2 * (1 - e2) } return h }; mapHAt = hAt;
    // Ground colours follow each level's land: green fields, stone city, sand desert.
    const LAND = { temple: 0xcfbd8e, palace: 0xcfbd8e, gate: 0xcfbd8e, pyramid: 0xe6c58c, tent: 0xe0bf86, desert: 0xe6c58c, river: 0x9cba62, stable: 0x9cba62, field: 0x86b85a };
    { const LEN = Z0 - Z1 + 12, zc = (Z0 + Z1) / 2, rows = Math.min(760, Math.round(LEN * 3.4)), tg = new T.PlaneGeometry(22, LEN, 110, rows); tg.rotateX(-Math.PI / 2); tg.translate(0, 0, zc);
      const pa = tg.attributes.position, col = new Float32Array(pa.count * 3), cc = new T.Color(), c2 = new T.Color(), rock = new T.Color(0xb3a58a), base = new T.Color(0x86b85a);
      for (let i = 0; i < pa.count; i++) { const x = pa.getX(i), z = pa.getZ(i), h = hAt(x, z); pa.setY(i, h); const f = Math.min(levels.length - 1, Math.max(0, -z / SP)), a = Math.floor(f), b = Math.min(levels.length - 1, a + 1), w = f - a;
        cc.set(LAND[(levels[a] || {}).mark] || base.getHex()); c2.set(LAND[(levels[b] || {}).mark] || base.getHex()); cc.lerp(c2, w * w * (3 - 2 * w));
        if (h > 1) cc.lerp(rock, Math.min(.6, (h - 1) / 2)); const cs = coast(x, z); if (cs < 1.1 && h < .25) cc.lerp(c2.set(0xe9d8aa), Math.min(1, (1.1 - cs) / .7)); if (h < SEA - .05) cc.set(0xf2e2b4).lerp(c2.set(0x2a7a9a), Math.min(1, (SEA - h) / 1.05)); cc.offsetHSL(0, 0, (Math.sin(x * 3.1 + z * 2.3) * .5 + .5) * .05 - .025); col.set([cc.r, cc.g, cc.b], i * 3) }
      tg.setAttribute('color', new T.BufferAttribute(col, 3)); tg.computeVertexNormals(); const tm = new T.Mesh(tg, L.MT(0xdcdcdc, 'grass', [18, 120], { vertexColors: true, roughness: 1 })); tm.receiveShadow = true; S3.add(tm);
      // The sea all round, catching the sky, with little glints.
      const sea = add(S3, new T.PlaneGeometry(140, LEN + 120), new T.MeshStandardMaterial({ color: 0x1f9cc4, roughness: .08, metalness: .2, envMapIntensity: 1.6, transparent: true, opacity: .82 }), 0, SEA, zc); sea.rotation.x = -Math.PI / 2; sea.castShadow = false; sea.receiveShadow = true; L.touch(sea, 'water', { y: 0, by: .5, r: 1, on: (e, pt) => { if (!pt) return; const q = pt.clone(); q.y = SEA + .02; L.burst(S3, q, 'ring'); setTimeout(() => L.burst(S3, q, 'ring'), 250); L.burst(S3, q, 'splash', 10) } });
      const gl = []; for (let i = 0; i < 40; i++) { const x = (rnd() > .5 ? 1 : -1) * (7.5 + rnd() * 6), z = 6 - rnd() * (LEN - 6); gl.push(L.sprite(S3, x, SEA + .03, z, .6, .12, 0, 0xffffff)) } TICK.push(t => gl.forEach((g, i) => { g.material.opacity = .55 * Math.max(0, Math.sin(t * 1.2 + i * 1.7)) })) }
    const ribbon = (w, y, c) => { const n = RS.length, p = new Float32Array(n * 6), idx = []; for (let i = 0; i < n; i++) { const a = RS[Math.max(0, i - 1)], b = RS[Math.min(n - 1, i + 1)], tx = b.x - a.x, tz = b.z - a.z, l = Math.hypot(tx, tz) || 1, nx = -tz / l, nz = tx / l, q = RS[i]; p.set([q.x + nx * w, y, q.z + nz * w, q.x - nx * w, y, q.z - nz * w], i * 6); if (i < n - 1) { const k = i * 2; idx.push(k, k + 2, k + 1, k + 1, k + 2, k + 3) } } const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setIndex(idx); g.computeVertexNormals(); const m = new T.Mesh(g, new T.MeshStandardMaterial({ color: c, roughness: .95 })); m.receiveShadow = true; S3.add(m) };
    ribbon(1.2, .04, 0x9a7650); ribbon(.95, .07, 0xead2a2); const dash = new T.MeshBasicMaterial({ color: 0xfffaf0 }); for (let i = 10; i < RS.length - 10; i += 8) { const q = RS[i], b = RS[i + 1], m = add(S3, box, dash, q.x, .09, q.z, [.07, .01, .35]); m.castShadow = false; m.rotation.y = Math.atan2(b.x - q.x, b.z - q.z) }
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
      temple(x, z) { const J = grp(); add(J, box, st1, 0, .4, 0, [2.2, .8, 1.8]); add(J, box, wh, .15, 1.3, 0, [.5, 1, .7]); add(J, box, wh, .45, 1.5, 0, [.12, 1.4, .95]); add(J, box, gd, .45, 2.22, 0, [.14, .06, 1]); for (let i = 0; i < 7; i++) add(J, new T.CylinderGeometry(.04, .04, .4, 6), wh, -.95 + i * .3, .98, .8); P(J, x, z, -.1); for (let i = 0; i < 6; i++) house2(x - 1.6 + rnd() * 3.2, z - 1.6 - rnd() * 1.2, rnd() * .4, [0xeadcc0, 0xe2d1b0][i % 2], .5 + rnd() * .3) },
      palace(x, z) { const H = grp(); for (const [a, b, h] of [[0, 0, 1.6], [.55, .1, 1.3], [.25, .55, 1.1]]) { add(H, box, st2, a, h / 2, b, [.4, h, .4]); add(H, box, st1, a, h + .04, b, [.48, .08, .48]) } add(H, box, st1, .3, .35, .25, [1, .7, .8]); P(H, x, z) },
      gate(x, z) { const W = grp(); for (const q of [-1, 1]) { add(W, box, st2, q * .5, .5, 0, [.38, 1, .38]); add(W, box, st1, q * .5, 1.03, 0, [.46, .08, .46]) } add(W, box, st2, 0, .75, 0, [.7, .3, .3]); add(W, box, st2, -1.4, .35, 0, [1.6, .7, .2]); P(W, x, z) },
      stable(x, z) { const s = stable(S3, 0, 0, 0, .4, {}); s.rotation.y = -.5; P(s, x, z); for (let i = 0; i < 4; i++) { const g = grp(); add(g, ball, M(0xfbf6ec), 0, .14, 0, [.16, .11, .11]); add(g, ball, M(0x5a4236), .15, .17, 0, [.06, .05, .05]); g.rotation.y = rnd() * 6; P(g, x - 1.2 + rnd() * 2, z + .8 + rnd() * 1.2) } },
      field(x, z) { for (let i = 0; i < 6; i++) { const g = grp(); add(g, ball, M(0xfbf6ec), 0, .14, 0, [.16, .11, .11]); add(g, ball, M(0x5a4236), .15, .17, 0, [.06, .05, .05]); g.rotation.y = rnd() * 6; P(g, x - 1 + rnd() * 2, z - 1 + rnd() * 2) } },
      village(x, z) { for (let i = 0; i < 5; i++) house2(x - 1 + rnd() * 2, z - 1 + rnd() * 2, rnd() * .6, [0xeadcc0, 0xe2d1b0][i % 2], .8 + rnd() * .4) },
      house(x, z) { house2(x, z, .2, 0xeadcc0, 1.3); olive(x + .9, z - .4, .8) },
      hill(x, z) { const g = grp(); add(g, ball, fl(0x7f9a5a), 0, -.2, 0, [1.4, .9, 1.2]); P(g, x, z); olive(x - .3, z, .8).position.y += .6; olive(x + .4, z + .3, .7).position.y += .5 },
      pyramid(x, z) { for (const [a, b, s] of [[0, 0, 1.1], [1.2, -1, .8], [-.9, -1.3, .7]]) { const g = grp(); add(g, new T.ConeGeometry(1, 1.1, 4), fl(0xd8b06c), 0, .55, 0).rotation.y = .785; g.scale.setScalar(s); P(g, x + a, z + b, -.05) } palm2(x + 1.4, z + .8, .8) },
      river(x, z) { const rv = add(S3, new T.PlaneGeometry(4, 1.3), new T.MeshStandardMaterial({ color: 0x4b9fd0, roughness: .2, metalness: .1 }), x, hAt(x, z) + .06, z); rv.rotation.x = -Math.PI / 2; rv.castShadow = false },
      scroll(x, z) { const g = grp(); add(g, box, M(0x7a5236), 0, .25, 0, [.8, .5, .4]); add(g, box, M(0xead9b2), 0, .52, 0, [.7, .03, .34]); for (const q of [-1, 1]) add(g, new T.CylinderGeometry(.05, .05, .42, 10), M(0xd8c39a), q * .36, .55, 0).rotation.x = Math.PI / 2; P(g, x, z) },
      light(x, z) { const g = grp(); L.sprite(g, 0, 1.2, 0, 1.6, 3, .7, 0xfff0c0); L.sprite(g, 0, 1.2, 0, .5, 2.4, .9, 0xffffff); P(g, x, z) },
      tree(x, z) { const g = grp(); add(g, new T.CylinderGeometry(.1, .16, .9, 7), M(0x6b4a2e), 0, .45, 0); add(g, new T.IcosahedronGeometry(.8, 1), fl(0x4f8a3e), 0, 1.4, 0); for (let i = 0; i < 6; i++) add(g, ball, M(0xffd36a, { emissive: 0xffc04a, emissiveIntensity: .6 }), -.5 + rnd(), 1.1 + rnd() * .7, -.4 + rnd() * .8, [.08, .08, .08]); P(g, x, z) },
      tent(x, z) { const g = grp(); add(g, new T.ConeGeometry(.6, .8, 6), fl(0x8a6a4a), 0, .4, 0); P(g, x, z) },
      desk(x, z) { house2(x, z, -.2, 0xe2d1b0, 1.1) }, garden(x, z) { for (let i = 0; i < 4; i++) tree(x - 1 + rnd() * 2, z - 1 + rnd() * 2, .8) }, well(x, z) { const g = grp(); add(g, new T.CylinderGeometry(.3, .32, .3, 12), M(0xa8987e), 0, .15, 0); P(g, x, z) },
    };
    levels.forEach((lv, i) => { const p = NP[i], side = p.x > .5 ? -1 : p.x < -.5 ? 1 : (i % 2 ? 1 : -1), f = LM[lv.mark]; if (f) f(p.x + side * 2.6, p.z - .6) });
    // The river where the road crosses mid-way, with a bridge.
    { 
      const bi = RS.reduce((b, q, i) => Math.abs(q.z - ZR) < Math.abs(RS[b].z - ZR) ? i : b, 0), bq = RS[bi], bn = RS[Math.min(RS.length - 1, bi + 1)], br = grp(), wd = M(0x7a5636), wd2 = M(0x5a3a24); add(br, box, wd, 0, .08, 0, [1.5, .12, 3.1]); for (const q of [-1, 1]) { add(br, box, wd2, q * .72, .32, 0, [.08, .08, 3.1]); for (let i = 0; i < 5; i++) add(br, box, wd2, q * .72, .2, -1.45 + i * .72, [.08, .32, .08]) } br.position.set(bq.x, 0, bq.z); br.rotation.y = Math.atan2(bn.x - bq.x, bn.z - bq.z); S3.add(br) }
    for (let i = 0; i < N * 5; i++) { const x = -5.6 + rnd() * 11.2, z = 4 - rnd() * ((N - 1) * SP + 10); if (dRoad(x, z) > 1.8 && Math.abs(x) < edge(z) - .4) { const land = LAND[(levels[Math.min(levels.length - 1, Math.max(0, Math.round(-z / SP)))] || {}).mark]; if (land === 0xe6c58c || land === 0xe0bf86) palm2(x, z, .7 + rnd() * .4); else if (i % 5 === 0) cyp(x, z); else if (i % 3 === 0) olive(x, z, .8 + rnd() * .3); else tree(x, z, .7 + rnd() * .45) } }
    for (let i = 0; i < Math.ceil(N * 1.2); i++) { const g = grp(), m = new T.MeshStandardMaterial({ color: 0xffffff, roughness: 1, emissive: 0xffffff, emissiveIntensity: .25 }); for (let j = 0; j < 4; j++) add(g, L.G('mcloud' + (j % 2), () => L.lumpy(new T.SphereGeometry(1, 14, 10), .2, 1.3, j)), m, (j - 1.5) * .5, (j % 2) * .15, rnd() * .3, [.45, .32, .35]).castShadow = false; const x0 = (i % 2 ? 1 : -1) * (7.4 + rnd() * 2); g.position.set(x0, 1.5 + rnd() * 2.2, 4 - i * 5.2); S3.add(g); TICK.push(t => { g.position.x = x0 + 1.2 * Math.sin(t * .05 + i) }) }
    for (const p of NP) add(S3, new T.CylinderGeometry(.6, .64, .08, 24), M(0xf7f0e0), p.x, .1, p.z).castShadow = false;
    try { life(levels, curve, hAt, dRoad, edge, N, LAND, tree) } catch (e) { window.MAP_ERR = String(e && e.stack || e) }
    // Level markers and names ride on the road.
    ui3 = levels.map((lv, i) => {
      const b = document.createElement('button'); b.className = 'm3n ' + (lv.state === 'done' ? 'dn' : lv.state === 'now' ? 'now' : 'lock'); b.dataset.n = lv.n;
      if (lv.state === 'now') b.dataset.a = 'play'; else if (lv.state === 'done') b.dataset.a = lv.due ? 'rev' : 'play'; else b.disabled = true;
      b.textContent = lv.n; b.setAttribute('aria-label', t('level', { n: lv.n }) + ', ' + lv.title);
      const l = document.createElement('div'); l.className = 'm3l' + (lv.state === 'now' ? ' now' : '');
      const line = lv.state === 'done' ? t('learned', { p: lv.score }) : lv.state === 'now' ? (lv.next ? t('play', { n: lv.next }) : t('playLast')) : lv.state === 'soon' ? t('soon') : (lv.prev ? t('opensAt', { p: lv.unlock, n: lv.prev }) : t('locked'));
      l.innerHTML = `<span class="gs">${[...(lv.g || '')].map(c => `<i style="background:${G[c] || '#888'}"></i>`).join('')}</span>${esc(lv.title)}<small>${esc(line)}</small>${lv.due ? `<span class="rm">${esc(t('rememberTag'))}</span>` : ''}`;
      holder.append(b, l); return { b, l, p: NP[i].clone().setY(.15) }
    });
    zMin = -(N - 1) * SP - 1; zMax = 1; size(); jump(focus)
  }
  function jump(focus) { const i = Math.max(0, ui3.findIndex(u => +u.b.dataset.n === focus)), z = cl(-i * SP); Object.assign(CD3, { x: roadX(z) * .35, y: 0, z, yaw: 0, p: .75, d: 18.4 }); CC3 = null; go() }
  const roadX = z => { let b = RS[0]; for (const q of RS) if (Math.abs(q.z - z) < Math.abs(b.z - z)) b = q; return b ? b.x : 0 };
  const PV3 = V(0, 0), CP = V(0, 0), CT = V(0, 0);
  function frame() {
    raf = 0; if (!S3 || !R2 || !holder.getClientRects().length) return; const now = performance.now(), dt = Math.min(.05, lastF ? (now - lastF) / 1000 : .016); lastF = now; mt += dt; L.idle(mt); for (const f of TICK) f(mt, dt);
    if (!drag && (Math.abs(vz) > .002 || Math.abs(vx) > .002)) { CD3.x = clX(CD3.x + vx); CD3.z = cl(CD3.z + vz); vx *= .9; vz *= .9 } const w = holder.clientWidth || 360, h = holder.clientHeight || 520;
    if (!CC3) CC3 = Object.assign({}, CD3); { const k1 = 1 - Math.exp(-dt * (drag ? 14 : 3.2)), k2 = 1 - Math.exp(-dt * (drag ? 12 : 2.6)); CC3.x += (CD3.x - CC3.x) * k1; CC3.y += (CD3.y - CC3.y) * k1; CC3.z += (CD3.z - CC3.z) * k1; let dy = CD3.yaw - CC3.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); CC3.yaw += dy * k2; CC3.p += (CD3.p - CC3.p) * k2; CC3.d += (CD3.d - CC3.d) * k2 }
    CT.set(CC3.x, CC3.y, CC3.z); CP.set(Math.sin(CC3.yaw) * Math.cos(CC3.p), Math.sin(CC3.p), Math.cos(CC3.yaw) * Math.cos(CC3.p)).multiplyScalar(CC3.d).add(CT);
    c3.position.copy(CP); c3.lookAt(CT); L.camAt(CP); sun.position.set(CT.x + 6, 15, CT.z + 7); sun.target.position.copy(CT); R2.render(S3, c3); c3.updateMatrixWorld();
    for (const u of ui3) { PV3.copy(u.p).project(c3); const vis = PV3.z < 1 && PV3.y > -1.2 && PV3.y < 1.15, x = (PV3.x + 1) / 2 * w, y = (1 - PV3.y) / 2 * h, s = Math.min(1.1, Math.max(.62, 17 / c3.position.distanceTo(u.p))); for (const e of [u.b, u.l]) { e.style.display = vis ? '' : 'none'; e.style.left = x + 'px'; e.style.top = y + 'px'; e.style.setProperty('--s', s.toFixed(3)) } }
    if (bub) { if (mt > bub.until) { bub = null; bubEl.classList.remove('on') } else { const a = bub.e.o.localToWorld(PV3.set(0, bub.e.by != null ? bub.e.by : bub.e.y + .8, 0)); a.project(c3); bubEl.style.left = Math.max(70, Math.min(w - 70, (a.x + 1) / 2 * w)) + 'px'; bubEl.style.top = Math.max(60, (1 - a.y) / 2 * h) + 'px' } }
    raf = requestAnimationFrame(frame)
  }
  // Touching the map: the thing under the finger answers, and the camera comes down close to it.
  const RC3 = new T.Raycaster(), N3 = new T.Vector2(), rootOf = o => { while (o.parent) o = o.parent; return o };
  function tapAt(x, y) {
    if (!S3) return; const w = holder.clientWidth, h = holder.clientHeight; N3.set(x / w * 2 - 1, -(y / h) * 2 + 1); RC3.setFromCamera(N3, c3); RC3.camera = c3; let hit = null, e = null;
    for (const q of RC3.intersectObjects(S3.children, true)) { if (q.object.isSprite || q.object.isLineSegments) continue; hit = q; break }
    if (hit) for (let n = hit.object; n; n = n.parent) if (n.userData.tk) { e = n.userData.tk; break }
    if (!e || e.kind === 'water') { let best = 1e9; for (const c of L.touches()) { if (rootOf(c.o) !== S3 || c.kind === 'water') continue; const a = c.o.localToWorld(PV3.set(0, c.y, 0)), d = a.distanceTo(c3.position); a.project(c3); if (a.z > 1) continue; const px = (a.x + 1) / 2 * w, py = (1 - a.y) / 2 * h, ppu = h / (2 * Math.tan(c3.fov * Math.PI / 360) * d), r = Math.max(24, c.r * ppu), dd = Math.hypot(px - x, py - y); if (dd < r && dd / r < best) { best = dd / r; e = c } } if (!e && hit && hit.object.userData.tk) e = hit.object.userData.tk }
    if (!e) { if (hit && hit.point) { CD3.x = clX(hit.point.x); CD3.z = cl(hit.point.z); CD3.y = 0; go() } return }
    L.poke(e, hit ? hit.point : null); const lines = String(t('say_' + (e.say || e.kind))).split('|'), sx = lines[(e.n - 1) % lines.length]; if (sx && sx.indexOf('say_') !== 0) { bubEl.textContent = sx; bub = { e, until: mt + 2.9 }; bubEl.classList.remove('on'); void bubEl.offsetWidth; bubEl.classList.add('on') }
    FP3.copy(e.kind === 'water' && hit ? hit.point : e.o.localToWorld(V(0, e.y, 0))); Object.assign(CD3, { x: clX(FP3.x), y: Math.max(0, FP3.y), z: cl(FP3.z), d: Math.min(CD3.d, 5.5), p: Math.min(CD3.p, .7) }); hint.style.opacity = 0; go()
  }
  // Life on the island: people on the road, shepherds and sheep, camels in the desert, deer in the woods, boats on the sea, birds.
  function life(levels, curve, hAt, dRoad, edge, N, LAND, tree) {
    const SC = typeof SCENERY !== 'undefined' ? SCENERY : null, len = (N - 1) * SP + 11, Q = V(0, 0), TG = V(0, 0), at = (o, x, z) => { o.position.set(x, hAt(x, z), z); return o };
    const free = (r0, z0, z1) => { for (let k = 0; k < 30; k++) { const x = (rnd() - .5) * 2 * 5.2, z = z0 + rnd() * (z1 - z0); if (dRoad(x, z) > r0 && Math.abs(x) < edge(z) - 1 && hAt(x, z) > -.1) return [x, z] } return null };
    const folk = [[0x7a5236, { turban: 0xd8c8a8, beard: 1 }], [0x9a5a6a, { veil: 0xe8dcc0 }], [0x4f6b5a, { turban: 0xe8dcc2 }], [0x6a7a9a, { veil: 0xd8c8a8 }], [0x8a6a4a, { turban: 0xc8b890, staff: 1 }]];
    // Travellers on the road, both ways.
    for (let i = 0; i < Math.max(4, Math.round(N * .6)); i++) { const [rb, o] = folk[i % folk.length], p = L.person(S3, 0, 0, 0, .34, rb, Object.assign({}, o, { beard: o.beard ? L.MT(0x2a1c17, 'hair', [2, 2]) : undefined })); L.doing(p, 'walk'); const u0 = rnd(), sp = (.0016 + rnd() * .0018) * (i % 2 ? 1 : -1), lane = (i % 2 ? .28 : -.28);
      TICK.push(t => { const u = (((u0 + t * sp) % 1) + 1) % 1; curve.getPointAt(u, Q); curve.getTangentAt(u, TG); const nx = -TG.z, nz = TG.x, x = Q.x + nx * lane, z = Q.z + nz * lane; p.position.set(x, hAt(x, z) + .02, z); p.rotation.y = sp > 0 ? Math.atan2(-TG.z, TG.x) : Math.atan2(TG.z, -TG.x) }) }
    // Shepherds with their sheep near fields and stables, and here and there on the grass.
    levels.forEach((lv, i) => { if (!['field', 'stable', 'hill', 'village', 'house', 'garden'].includes(lv.mark) && i % 3) return; const c = free(2, -i * SP - 2.5, -i * SP + 2.5); if (!c) return; const fl = []; for (let k = 0; k < 5; k++) { const s = L.sheep(S3, 0, 0, rnd() * 6, .42); fl.push([s, c[0] + (rnd() - .5) * 1.4, c[1] + (rnd() - .5) * 1.4, rnd() * 6]) } const sh = at(L.person(S3, 0, 0, 0, .36, 0x8a6a4a, { turban: 0xe8dcc2, staff: 1 }), c[0] + .9, c[1] + .4); sh.rotation.y = -.9; L.doing(sh, 'look');
      TICK.push(t => fl.forEach(([s, x, z, ph]) => { const a = t * .06 + ph, xx = x + .3 * Math.cos(a), zz2 = z + .3 * Math.sin(a); at(s, xx, zz2); s.rotation.y = -a + Math.PI })) });
    // A camel caravan where the road crosses desert.
    const di = levels.findIndex(lv => LAND[lv.mark] === 0xe6c58c || LAND[lv.mark] === 0xe0bf86); if (di >= 0) { const cams = [0, 1, 2].map(k => { const c = L.camel(S3, 0, 0, .2, [0xd6a873, 0xc79361, 0xe0ba8b][k], { c1: [0x7c1728, 0x34246b, 0x0d4c52][k], c2: 0xd98a2b, none: k > 0 ? 1 : 0, robe: 0x6a4a8a, turban: 0xe8dcc2 }, -1, 0); L.touch(c.g, 'camel', { y: 2.2, by: 3.6, r: .5 }); return c }); const u0 = Math.max(0, (di * SP + 5 - 3) / len);
      TICK.push(t => cams.forEach((c, k) => { const u = Math.min(.999, u0 + ((t * .0012 + .02 - k * .012) % .08 + .08) % .08); curve.getPointAt(u, Q); curve.getTangentAt(u, TG); c.g.position.set(Q.x + .3, hAt(Q.x + .3, Q.z), Q.z); c.g.rotation.y = Math.atan2(-TG.z, TG.x); const f = t * 4 + k; (c.legs || []).forEach(l => { if (l.hip) l.hip.rotation.z = .3 * Math.sin(f + (l.ph1 || l.ph || 0)) }) })) }
    if (!SC) return;
    // Deer in a wood.
    for (let k = 0; k < 2; k++) { const c = free(2.4, -(N - 1) * SP * (k ? .7 : .25) - 2, -(N - 1) * SP * (k ? .7 : .25) + 2); if (!c) continue; for (let j = 0; j < 3; j++) { const x = c[0] + (rnd() - .5) * 2, z = c[1] + (rnd() - .5) * 2; if (hAt(x, z) > 0) tree(x, z, .9 + rnd() * .3) } for (let j = 0; j < 2; j++) { const b = SC.beast(S3, j ? 'goat2' : 'deer'); b.g.scale.setScalar(.42); const be = L.touch(b.g, j ? 'goat' : 'deer', { y: .7 * b.s, by: 1.3 * b.s, r: .5 }); let p = [c[0] + j * .6, c[1]], tg = p.slice(), wait = 2, last = 0, seen = -99; TICK.push(t => { const dt = Math.min(.05, t - last); last = t; if (be.t0 !== seen) { seen = be.t0; tg = [c[0] + (rnd() - .5) * 3, c[1] + (rnd() - .5) * 3] } const dx = tg[0] - p[0], dz = tg[1] - p[1], dd = Math.hypot(dx, dz), mv = dd > .05; if (mv) { const st = Math.min(dd, dt * (L.since(be) < 2 ? 1.2 : .25)); p[0] += dx / dd * st; p[1] += dz / dd * st; b.g.rotation.y = Math.atan2(-dz, dx) } else if ((wait -= dt) < 0) { wait = 2 + rnd() * 4; tg = [c[0] + (rnd() - .5) * 2.2, c[1] + (rnd() - .5) * 2.2] } at(b.g, p[0], p[1]); b.legs.forEach(l => { l.hip.rotation.z = mv ? .45 * Math.sin(t * 10 + l.ph) : 0 }); b.neck.rotation.z = mv ? 0 : -.85 }) } }
    // Fishing boats on the sea.
    for (let k = 0; k < Math.max(3, Math.round(N / 3)); k++) { const bt = SC.boat(S3, k % 2 === 0); bt.scale.setScalar(.42); const fm = L.person(bt, k % 2 ? -.05 : .35, .14, 0, .78, 0x6d5a44, { turban: 0xd8c8a8 }); L.doing(fm, k % 2 ? 'row' : 'cast'); const side = k % 2 ? 1 : -1, z0 = 2 - k * (len / Math.max(3, Math.round(N / 3))), be = L.touch(bt, 'boat', { y: .4, by: 1.5, r: .7, on: () => L.burst(S3, bt.position.clone(), 'splash', 10) });
      TICK.push(t => { const x = side * (8.6 + 1.2 * Math.sin(t * .05 + k)), z = z0 + 1.6 * Math.sin(t * .04 + k * 2), q = L.since(be); bt.position.set(x, -.38 + .03 * Math.sin(t * 1.5 + k), z); bt.rotation.y = side > 0 ? Math.PI / 2 : -Math.PI / 2; bt.rotation.z = .04 * Math.sin(t * 1.2 + k) + (q < 1.5 ? .25 * Math.sin(q * 9) * (1 - q / 1.5) : 0) }) }
    // Birds wheeling over wherever you are looking.
    for (let f = 0; f < 2; f++) for (let i = 0; i < 6; i++) { const b = SC.bird(S3, f ? 0xf2f0ea : 0x3a3028, .9), be = L.touch(b, 'bird', { y: 0, by: .4, r: .3 }), row = Math.ceil(i / 2), sd = i % 2 ? 1 : -1; TICK.push(t => { const a = t * (.14 + f * .03) * (f ? 1 : -1) - row * .08, r = 3.4 + f * 1.4 + sd * row * .25, sc = L.since(be) < 3 ? 1.8 : 1; b.position.set(CT.x + Math.cos(a) * r * sc + (f ? 1.5 : -1.5), 3.4 + f * .8 + .2 * Math.sin(t + i), CT.z + Math.sin(a) * r * sc); b.rotation.y = -a - Math.PI / 2 + (f ? 0 : Math.PI); SC.flap(b, t + i * .3, Math.sin(t * .7 + i) > .4 ? 0 : 11, .8) }) }
  }
  const go = () => { if (!raf) { lastF = 0; raf = requestAnimationFrame(frame) } };
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  return { mount, show, redraw: go }
})();
