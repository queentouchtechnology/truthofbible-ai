// Walk with Jesus: everyday life on the journey map. Farmers ploughing and reaping, threshing and treading grapes,
// builders raising a house, a busy market, women at the well and washing at the water, people going to the synagogue,
// priests round the Temple, soldiers on guard, elders at the gate, campfires in the desert, riders and carts on the road,
// islands with ferries, a harbour and lighthouses. Every scene keeps its own place, moves only while it is in view and
// answers a touch. Some groups talk about the level's verses (the map shows what they say when you come close).
'use strict';
const TOWN = (() => {
  const L = LIFE3D, { M, add, ball, V, limb, rnd } = L;
  // A beam of light that fades out along its length.
  let BT = null; const BEAMTEX = () => { if (BT) return BT; const c = document.createElement('canvas'); c.width = 4; c.height = 64; const x = c.getContext('2d'), g = x.createLinearGradient(0, 0, 0, 64); g.addColorStop(0, '#ffffff'); g.addColorStop(.35, '#7a7a7a'); g.addColorStop(1, '#000000'); x.fillStyle = g; x.fillRect(0, 0, 4, 64); BT = new T.CanvasTexture(c); BT.userData.keep = 1; return BT };
  // The welcome banner: gold letters on deep red cloth (the words come from TOB Life Settings).
  function BANNER(text) {
    const c = document.createElement('canvas'); c.width = 512; c.height = 166; const tx = new T.CanvasTexture(c); tx.colorSpace = T.SRGBColorSpace; tx.anisotropy = 4;
    const draw = () => { const x = c.getContext('2d'); x.fillStyle = '#7a1f24'; x.fillRect(0, 0, 512, 166); x.strokeStyle = '#c9a227'; x.lineWidth = 8; x.strokeRect(10, 10, 492, 146); x.fillStyle = '#f3d27a'; let f = 64; x.font = `700 ${f}px Poppins, "Noto Sans Tamil", sans-serif`; while (x.measureText(text).width > 450 && f > 22) { f -= 2; x.font = `700 ${f}px Poppins, "Noto Sans Tamil", sans-serif` } x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(text, 256, 86); tx.needsUpdate = true };
    draw(); if (document.fonts && document.fonts.ready) document.fonts.ready.then(draw);
    return new T.MeshStandardMaterial({ map: tx, side: T.DoubleSide, roughness: .85 });
  }
  const MCm = (k, c, o) => L.MC('tw' + k, () => M(c, o || {}));
  const box0 = () => L.G('twbox0', () => new T.BoxGeometry(1, 1, 1).translate(0, .5, 0));
  const cyl = (r0, r1, h, n = 10) => L.G('twc' + r0 + '_' + r1 + '_' + h + '_' + n, () => new T.CylinderGeometry(r0, r1, h, n).translate(0, h / 2, 0));
  function stripes(key, cols, n, vertical) {
    return L.MC('twt' + key, () => { const c = document.createElement('canvas'); c.width = 64; c.height = 128; const x = c.getContext('2d'); for (let i = 0; i < n; i++) { x.fillStyle = cols[i % cols.length]; if (vertical) x.fillRect(i * 64 / n, 0, 64 / n + 1, 128); else x.fillRect(0, i * 128 / n, 64, 128 / n + 1) } for (let i = 0; i < 500; i++) { x.fillStyle = 'rgba(0,0,0,' + (Math.random() * .1).toFixed(3) + ')'; x.fillRect(Math.random() * 64, Math.random() * 128, 2, 2) } const t = new T.CanvasTexture(c); t.wrapS = t.wrapT = T.RepeatWrapping; t.userData.keep = 1; return t });
  }
  const tmat = (key, tex, o) => L.MC('twm' + key, () => new T.MeshStandardMaterial(Object.assign({ map: tex, roughness: .95 }, o || {})));

  // An ox or a horse: body, neck and head, four legs that walk. Faces +x like everyone else.
  function quad(par, kind) {
    const C = { ox: 0x8a5a3a, ox2: 0xd8ccb8, horse: 0x7a4a2a, horse2: 0xe8e2d6, horse3: 0x2e2622 }[kind] || 0x8a5a3a, ox = kind.indexOf('ox') === 0;
    const m = L.MC('twq' + C, () => L.MT(C, 'hair', [2, 2], { roughness: .85 })), dk = MCm('hoof', 0x2a1e18), mn = MCm('mane', 0x2a1f18, { roughness: 1 });
    const g = new T.Group(); par.add(g); const b = new T.Group(); g.add(b); const H = ox ? .7 : .9;
    add(b, ball, m, 0, H, 0, ox ? [.6, .32, .3] : [.55, .26, .22]);
    const neck = new T.Group(); neck.position.set(ox ? .5 : .42, H + .05, 0); b.add(neck);
    if (ox) { add(neck, ball, m, .1, .02, 0, [.2, .2, .18]); add(neck, ball, m, .3, -.05, 0, [.17, .14, .13]); add(neck, ball, dk, .45, -.09, 0, [.05, .05, .08]); for (const q of [-1, 1]) { const hn = add(neck, L.G('twhorn', () => new T.ConeGeometry(.03, .2, 6)), MCm('horn', 0xe8dcc0), .22, .13, q * .14); hn.rotation.x = q * -1.1 } add(b, ball, m, .32, H + .17, 0, [.14, .1, .18]) }
    else { add(neck, limb([V(0, 0), V(.14, .22), V(.26, .42)], .12, .08), m); add(neck, ball, m, .38, .44, 0, [.22, .09, .09]).rotation.z = -.5; add(neck, box0(), mn, .08, .08, 0, [.07, .38, .03]).rotation.z = -.55; for (const q of [-1, 1]) add(neck, L.G('twear', () => new T.ConeGeometry(.025, .09, 5)), m, .28, .58, q * .04); add(b, limb([V(-.55, H + .05), V(-.68, H - .15), V(-.66, H - .45)], .05, .03), mn) }
    const legs = []; for (const [lx, lz, ph] of [[.36, .13, 0], [.36, -.13, 3.14], [-.38, .13, 1.4], [-.38, -.13, 4.5]]) { const hip = new T.Group(); hip.position.set(lx, H - .08, lz); b.add(hip); add(hip, limb([V(0, .04), V(0, -(H - .08) * .52)], ox ? .1 : .08, .055), m); const kn = new T.Group(); kn.position.y = -(H - .08) * .52; hip.add(kn); add(kn, limb([V(0, 0), V(0, -(H - .08) * .46)], .045, .035), m); add(kn, ball, dk, .01, -(H - .08) * .48, 0, [.055, .035, .055]); legs.push({ hip, kn, ph }) }
    // Real oxen and horses when their models are ready; the shapes above stay hidden so the plough, cart and legs still work.
    const mk = { ox: 'ox', ox2: 'cow', horse: 'horse', horse2: 'whitehorse', horse3: 'horse' }[kind]; if (mk && window.MODELS && MODELS.swap(g, mk, ox ? 1.3 : 1.35)) b.children.forEach(c => c.visible = false); // Riders added later stay visible.
    return { g, b, neck, legs, H };
  }
  function gait(a, t, sp, amp = .35) { a.legs.forEach(l => { l.hip.rotation.z = amp * Math.sin(t * sp + l.ph); l.kn.rotation.z = -amp * 1.4 * Math.max(0, Math.cos(t * sp + l.ph)) }); a.b.position.y = .02 * Math.abs(Math.sin(t * sp)) }
  function donkeyGait(d, t, sp = 5) { d.b.position.y = .03 * Math.sin(t * sp * 2); for (const l of d.legs) { l.hip.rotation.z = .3 * Math.sin(t * sp + l.ph1); l.kn.rotation.z = -.6 * Math.max(0, Math.cos(t * sp + l.ph1)) } }

  function build(X) {
    const { S3, hAt: H0, dRoad, dRiver, edge, levels, LMP, curve, BR, TICK, USED, SP, SEA, Z0, Z1, cam, olive, palm2 } = X;
    // Ground height, also on the little islands out at sea (a sandy dome with a grassy top).
    const ISLE = [], H = (x, z) => { for (const i of ISLE) { const q = ((x - i.x) / i.rx) ** 2 + ((z - i.z) / i.rz) ** 2; if (q < 1) return Math.max(SEA - .3 + .5 * Math.sqrt(1 - q), q < .49 ? SEA - .05 + .26 * Math.sqrt(1 - q / .49) : -9) } return H0(x, z) };
    const SC = typeof SCENERY !== 'undefined' ? SCENERY : null, VG = [], TALKS = [], N = levels.length, len = (N - 1) * SP + 11;
    const BEARD = L.MC('twbeard', () => L.MT(0x2a1c17, 'hair', [2, 2])), GREY = L.MC('twgrey', () => L.MT(0xa8a29a, 'hair', [2, 2]));
    const wood = L.MC('twwood', () => L.MT(0x7a5636, 'wood', [1, 2], { roughness: .9 })), stone = L.MC('twstone', () => L.MT(0xd2bf98, 'stone', [1, 1], { roughness: .95 })), clay = MCm('clay', 0xb8774a), dark = MCm('dark', 0x2a1e18), leaf = L.MC('twleaf', () => L.MT(0x4f7f3a, 'leaf', [1, 1], { roughness: .9 })), rope = MCm('rope', 0xc8b088), white = MCm('white', 0xf4efe4);
    const FLAT = () => L.G('twflat', () => L.lumpy(new T.SphereGeometry(1, 10, 6), .3, 1.5, 2));
    const isFree = (x, z, r) => USED.every(u => Math.hypot(x - u[0], z - u[1]) > r + u[2]);
    // Dry ground all the way round: at the farthest thing or person of a scene and half way there. Looking only at the
    // middle put wine presses and people in the sea.
    const dry = (x, z, q) => { for (let i = 0; i < 16; i++) { const a = i * Math.PI / 8, c = Math.cos(a), s = Math.sin(a); if (H(x + c * q, z + s * q) < SEA + .06 || H(x + c * q * .55, z + s * q * .55) < SEA + .06) return false } return true };
    // A free, fairly flat place for a scene near the given stretch of road; `q` is how far the scene really reaches.
    function spot(r, z0, z1, q = r) {
      for (let k = 0; k < 150; k++) { const e = edge((z0 + z1) / 2), x = (rnd() - .5) * 2 * (e - r - .5), z = z0 + rnd() * (z1 - z0), h = H(x, z); if (dRoad(x, z) < r + .7 || dRiver(x, z) < r + .4 || Math.abs(x) > edge(z) - r - .45 || h < -.08 || h > 1.2) continue; if (Math.abs(H(x + r * .7, z) - H(x - r * .7, z)) > .4 || Math.abs(H(x, z + r * .7) - H(x, z - r * .7)) > .4) continue; if (!isFree(x, z, r) || !dry(x, z, q)) continue; USED.push([x, z, r]); return [x, z] }
      return null;
    }
    // The last dry ground on one side of the island, and a free place there.
    function shoreAt(side, z) { let a = edge(z) - 2.2, b = edge(z) + 2.2; for (let k = 0; k < 20; k++) { const m = (a + b) / 2; if (H(side * m, z) > SEA) a = m; else b = m } return side * a }
    function shoreSpot(r, z0, z1, side0, q = 0) { for (let k = 0; k < 60; k++) { const side = side0 || (rnd() > .5 ? 1 : -1), z = z0 + rnd() * (z1 - z0), xs = shoreAt(side, z), x = xs - side * Math.max(r * .6 + .2, q ? q + .15 : 0); if (dRoad(x, z) < r + .5 || dRiver(x, z) < r || !isFree(x, z, r) || H(x, z) < SEA || (q && !dry(x, z, q))) continue; USED.push([x, z, r]); return [x, z, side, xs] } return null }

    // A scene: one group in its own place. Touching it (or anyone in it) gives its line.
    function scene(x, z, say, yb = .5) { const R = new T.Group(); R.position.set(x, 0, z); S3.add(R); const v = { R, x, z, ticks: [], say }; VG.push(v); if (say) v.e = L.touch(R, 'scene', { say, y: H(x, z) + yb, by: H(x, z) + yb + .8, r: .9 }); return v }
    const put = (v, geo, mat, x, z, dy = 0, s) => add(v.R, geo, mat, x - v.x, H(x, z) + dy, z - v.z, s);
    const up = (x, z) => Math.max(H(x, z), SEA + .02); // nobody ever stands under the water
    const place = (v, o, x, z, dy = 0) => { o.position.set(x - v.x, up(x, z) + dy, z - v.z); return o };
    const face = (o, dx, dz) => { o.rotation.y = Math.atan2(-dz, dx) };
    const P2 = (v, r, cx = v.x, cz = v.z) => (a, b) => [cx + a * Math.cos(r) + b * Math.sin(r), cz - a * Math.sin(r) + b * Math.cos(r)];
    const tag = (p, say, kind) => { const e = p.userData.tk; if (e) { if (say) e.say = say; if (kind) e.kind = kind } return p };
    function man(v, x, z, robe, o, act, s = .34) { const p = L.person(v.R, x - v.x, up(x, z), z - v.z, s, robe, o || {}); if (act) L.doing(p, act); return tag(p, v.say) }
    const FOLK = [[0xd9ccae, { turban: 0xd8c8a8, beard: BEARD, mantle: 0x34507a }], [0x9a5a6a, { veil: 0xe8dcc0 }], [0x4f6b5a, { turban: 0xe8dcc2, beard: BEARD }], [0x6a7a9a, { veil: 0xd8c8a8 }], [0x9a3b2e, { age: 'young', hair: 'curly' }], [0xb07a4a, { veil: 0x7a3a3a }], [0xcdbb98, { turban: 0xe0d0b0, beard: GREY, mantle: 0x6b5a44 }], [0x3f6a7a, { veil: 0xefe6d2 }], [0x8a6a4a, { turban: 0xc8b890, dress: 'work' }], [0x5c5048, { head: 'shawl', veil: 0x34507a, age: 'elder' }]];
    const WOMEN = FOLK.filter(f => f[1].veil), MEN = FOLK.filter(f => !f[1].veil), pick = (a, k) => a[((k % a.length) + a.length) % a.length];
    const folk = (v, x, z, k, act, s) => { const [rb, o] = pick(FOLK, k); return man(v, x, z, rb, o, act, s) };
    const woman = (v, x, z, k, act, s) => { const [rb, o] = pick(WOMEN, k); return man(v, x, z, rb, o, act, s) };
    const male = (v, x, z, k, act, s) => { const [rb, o] = pick(MEN, k); return man(v, x, z, rb, o, act, s) };
    const kid = (v, x, z, k, act) => tag(folk(v, x, z, k + 3, act, .23), 'kids', 'child');
    const sit = (p, s = .34) => { p.position.y -= .32 * s; return p };
    const onHead = (p, geo, mat, y = .42, s) => add(L.headOf(p), geo, mat, 0, y, 0, s);
    const talk = (ps, v, ret) => { TALKS.push({ ps, v, ret: !!ret, base: ps.map(p => (L.live(p) || {}).act || null), off: Math.floor(rnd() * 5) }) };
    function patch(v, W, D, r, mat, cx = v.x, cz = v.z, lift = .03) { const g = new T.PlaneGeometry(W, D, Math.ceil(W * 4), Math.ceil(D * 4)); g.rotateX(-Math.PI / 2); const p = g.attributes.position, c = Math.cos(r), s = Math.sin(r); for (let i = 0; i < p.count; i++) { const a = p.getX(i), b = p.getZ(i), x = cx + a * c + b * s, z = cz - a * s + b * c; p.setXYZ(i, x - v.x, H(x, z) + lift, z - v.z) } g.computeVertexNormals(); const m = new T.Mesh(g, mat); m.receiveShadow = true; v.R.add(m); return m }
    function fence(v, W, D, r, cx = v.x, cz = v.z) {
      const Q = P2(v, r, cx, cz), per = [[-W / 2, -D / 2], [W / 2, -D / 2], [W / 2, D / 2], [-W / 2, D / 2], [-W / 2, -D / 2]];
      for (let s = 0; s < 4; s++) { const [a0, b0] = per[s], [a1, b1] = per[s + 1], n = Math.max(1, Math.round(Math.hypot(a1 - a0, b1 - b0) / .45)); for (let k = 0; k < n; k++) { if (s === 0 && k === Math.floor(n / 2)) continue; const [x0, z0] = Q(a0 + (a1 - a0) * k / n, b0 + (b1 - b0) * k / n), [x1, z1] = Q(a0 + (a1 - a0) * (k + 1) / n, b0 + (b1 - b0) * (k + 1) / n); put(v, cyl(.012, .014, .16, 5), wood, x0, z0).castShadow = false; const rl = put(v, box0(), wood, (x0 + x1) / 2, (z0 + z1) / 2, .1, [Math.hypot(x1 - x0, z1 - z0), .018, .018]); rl.rotation.y = Math.atan2(-(z1 - z0), x1 - x0); rl.castShadow = false } }
    }
    function smoke(v, x, y, z, n = 4, sc = 1) { const ps = []; for (let i = 0; i < n; i++) { const s = L.sprite(v.R, x - v.x, y, z - v.z, .3, .3, .5, 0xd8d4cc); s.material.blending = T.NormalBlending; ps.push(s) } v.ticks.push(t => ps.forEach((s, i) => { const q = (t * .22 + i / n) % 1; s.position.set(x - v.x + q * .3 * sc + .04 * Math.sin(t + i), y + q * 1.3 * sc, z - v.z); s.scale.setScalar((.16 + q * .55) * sc); s.material.opacity = .42 * (1 - q) * Math.min(1, q * 6) })) }
    function glow(v, x, y, z, s = .4) { const a = L.sprite(v.R, x - v.x, y, z - v.z, s, s, .9, 0xffa040), b = L.sprite(v.R, x - v.x, y, z - v.z, s * .45, s * .6, 1, 0xfff0b0); v.ticks.push(t => { const f = .85 + .15 * Math.sin(t * 13) * Math.sin(t * 7.3); a.scale.setScalar(s * f); b.scale.set(s * .45 * f, s * .6 * f, 1) }); return a }
    const every = (v, sec, f) => { let k = -1; v.ticks.push(t => { const q = Math.floor(t / sec); if (q !== k) { k = q; f(t) } }) };
    const lp = (p, dx = 0, dy = .5, dz = 0) => p.position.clone().add(V(dx, dy, dz));

    // ---- The scenes ----
    const S = {
      // Two oxen pull the plough up and down the furrows; the farmer walks behind.
      plough(v) {
        const r = rnd() * 3.14, W = 2.2, D = 1.4, Q = P2(v, r); patch(v, W, D, r, tmat('furrow', stripes('furrow', ['#7c5a3a', '#94704c'], 20))); fence(v, W + .15, D + .15, r);
        const ox = [quad(v.R, 'ox'), quad(v.R, 'ox2')]; ox.forEach(o => { o.g.scale.setScalar(.3); L.touch(o.g, 'scene', { say: 'ox', y: .8, by: 1.5, r: .45 }) });
        const pl = new T.Group(); v.R.add(pl); add(pl, limb([V(-.05, .03), V(.25, .1), V(.5, .16)], .012, .012), wood); add(pl, limb([V(-.05, .03), V(-.17, .2)], .01, .01), wood); add(pl, L.G('twshare', () => new T.ConeGeometry(.025, .08, 4).rotateZ(-Math.PI / 2)), MCm('iron', 0x5a5a5a, { metalness: .6, roughness: .5 }), -.02, .02, 0);
        const yoke = add(v.R, box0(), wood, 0, 0, 0, [.03, .03, .3]), fm = male(v, v.x, v.z, 0, 'walk'); { const [ax, az] = Q(-W / 2 - .3, D / 2 + .2), [bx2, bz2] = Q(-W / 2 - .3, D / 2 - .2), a1 = male(v, ax, az, 5, 'listen'), a2 = woman(v, bx2, bz2, 4, 'speak'); face(a1, bx2 - ax, bz2 - az); face(a2, ax - bx2, az - bz2); talk([a1, a2], v) }
        v.ticks.push(t => { const ph = (t / 8) % 4, row = Math.floor(ph), u = ph - row, dir = row % 2 ? -1 : 1, a = (-W / 2 + .45) + (W - 1.1) * (dir > 0 ? u : 1 - u), b = -D / 2 + .3 + row * (D - .6) / 3, ry = r + (dir > 0 ? 0 : Math.PI);
          for (let k = 0; k < 2; k++) { const [x, z] = Q(a + .42 * dir, b + (k ? .1 : -.1)); place(v, ox[k].g, x, z); ox[k].g.rotation.y = ry; gait(ox[k], t, 5) }
          const [yx, yz] = Q(a + .6 * dir, b); place(v, yoke, yx, yz, .22); yoke.rotation.y = ry; const [px, pz] = Q(a, b); place(v, pl, px, pz); pl.rotation.y = ry; const [fx, fz] = Q(a - .22 * dir, b); place(v, fm, fx, fz); fm.rotation.y = ry });
      },
      // Golden wheat: reapers cut along the edge, sheaves stand in stooks, a woman gleans behind them.
      harvest(v) {
        const r = rnd() * 3.14, W = 2.1, D = 1.4, Q = P2(v, r), cut = -W / 2 + W * .55; patch(v, W, D, r, MCm('stubble', 0xc9a85a, { roughness: 1 })); fence(v, W + .15, D + .15, r);
        const n = 260, im = new T.InstancedMesh(L.G('twstalk', () => new T.ConeGeometry(.022, .26, 4).translate(0, .13, 0)), MCm('wheat', 0xe6bd4c, { roughness: .85 }), n), d = new T.Object3D();
        for (let i = 0; i < n; i++) { const a = -W / 2 + .06 + rnd() * (cut + W / 2 - .06), b = -D / 2 + .06 + rnd() * (D - .12), [x, z] = Q(a, b); d.position.set(x - v.x, H(x, z) + .02, z - v.z); d.rotation.set((rnd() - .5) * .35, rnd() * 3, (rnd() - .5) * .35); d.scale.setScalar(.8 + rnd() * .5); d.updateMatrix(); im.setMatrixAt(i, d.matrix) } im.castShadow = im.receiveShadow = true; v.R.add(im);
        for (let k = 0; k < 3; k++) { const [x, z] = Q(cut + .3 + k * .28, -D / 2 + .3 + (k % 2) * .6); for (let j = 0; j < 3; j++) { const s = put(v, cyl(.04, .05, .24, 6), MCm('sheaf', 0xd9b04a), x + Math.cos(j * 2.1) * .04, z + Math.sin(j * 2.1) * .04); s.rotation.set(Math.sin(j * 2.1) * .25, 0, -Math.cos(j * 2.1) * .25) } }
        const rp = [male(v, v.x, v.z, 1, 'bow'), male(v, v.x, v.z, 2, 'bow')], gl = woman(v, v.x, v.z, 0, 'bow');
        v.ticks.push(t => { rp.forEach((p, k) => { const [x, z] = Q(cut + .06, -D / 2 + .25 + ((t * .05 + k * .5) % 1) * (D - .5)); place(v, p, x, z); p.rotation.y = r + Math.PI }); const [gx, gz] = Q(cut + .6 + .2 * Math.sin(t * .1), .3 * Math.sin(t * .07)); place(v, gl, gx, gz); gl.rotation.y = r + Math.PI / 2 + Math.sin(t * .2) });
        every(v, 2.2, t => L.burst(v.R, lp(rp[Math.floor(t / 2.2) % 2], -.1, .15), 'grain', 5));
        v.e.on = () => rp.forEach(p => L.burst(v.R, lp(p, -.1, .2), 'grain', 10)); talk([...rp, gl], v);
      },
      // An ox walks round the threshing floor; a man tosses the grain and the wind takes the chaff.
      thresh(v) {
        put(v, cyl(.78, .8, .06, 28), stone, v.x, v.z, -.02); put(v, cyl(.7, .7, .015, 28), MCm('chaff', 0xe2c77a, { roughness: 1 }), v.x, v.z, .04); put(v, cyl(.025, .03, .35, 6), wood, v.x, v.z);
        put(v, L.G('twheap', () => new T.ConeGeometry(.28, .22, 14).translate(0, .11, 0)), MCm('grain', 0xd8b65a), v.x + .95, v.z + .3);
        const ox = quad(v.R, 'ox'); ox.g.scale.setScalar(.3); L.touch(ox.g, 'scene', { say: 'ox', y: .8, by: 1.5, r: .45 }); const rp = add(v.R, box0(), rope, 0, 0, 0, [.5, .01, .01]);
        const wn = male(v, v.x - .98, v.z + .2, 3, 'cast'); face(wn, 1, -.2); const bk = woman(v, v.x - .9, v.z - .32, 1, 'listen'); face(bk, .3, 1); add(bk, cyl(.14, .1, .1, 10), MCm('basket', 0xa8844a), .3, .55, 0); talk([wn, bk], v);
        v.ticks.push(t => { const a = t * .55, x = v.x + Math.cos(a) * .48, z = v.z + Math.sin(a) * .48; place(v, ox.g, x, z, .04); ox.g.rotation.y = Math.atan2(-Math.cos(a), -Math.sin(a)); gait(ox, t, 5); rp.position.set((x - v.x) / 2, H(v.x, v.z) + .26, (z - v.z) / 2); rp.rotation.y = Math.atan2(-(z - v.z), x - v.x); rp.scale.x = .48 });
        every(v, 2.3, () => L.burst(v.R, lp(wn, .2, .6), 'grain', 9)); v.e.on = () => L.burst(v.R, V(0, H(v.x, v.z) + .3, 0), 'grain', 18);
      },
      // Rows of vines, a watchtower, pickers with baskets and a man treading grapes in the press.
      vineyard(v) {
        const r = rnd() * 3.14, W = 2.2, D = 1.5, Q = P2(v, r), rows = 4, gr = MCm('grape', 0x5a2a6a, { roughness: .4 }); patch(v, W, D, r, MCm('vsoil', 0x9a7a52, { roughness: 1 })); fence(v, W + .15, D + .15, r);
        for (let k = 0; k < rows; k++) { const b = -D / 2 + .25 + k * (D - .5) / (rows - 1); for (let j = 0; j < 6; j++) { const [x, z] = Q(-W / 2 + .3 + j * (W - .8) / 5, b); put(v, cyl(.012, .014, .26, 5), wood, x, z).castShadow = false; put(v, L.G('twvine', () => L.lumpy(new T.SphereGeometry(1, 10, 8), .25, 2, 4)), leaf, x, z, .24, [.13, .1, .1]); if (j % 2 === 0) put(v, ball, gr, x + .05, z + .06, .16, [.035, .05, .035]).castShadow = false } const [x0, z0] = Q(-W / 2 + .3, b), [x1, z1] = Q(W / 2 - .5, b), w = put(v, box0(), wood, (x0 + x1) / 2, (z0 + z1) / 2, .22, [Math.hypot(x1 - x0, z1 - z0), .008, .008]); w.rotation.y = r; w.castShadow = false }
        const [tx, tz] = Q(W / 2 - .18, -D / 2 + .22); put(v, cyl(.18, .22, .8, 10), stone, tx, tz); put(v, cyl(.25, .25, .05, 10), wood, tx, tz, .8); const wt = male(v, tx, tz, 4, 'look', .3); wt.position.y += .85;
        const pk = [woman(v, v.x, v.z, 2, 'carry'), male(v, v.x, v.z, 0, 'carry')]; pk.forEach(p => onHead(p, cyl(.13, .1, .12, 10), MCm('basket', 0xa8844a)));
        const [wx, wz] = Q(-W / 2 - .05, D / 2 + .42), pr = put(v, box0(), stone, wx, wz, 0, [.5, .14, .5]); pr.rotation.y = r; const ju = put(v, box0(), MCm('juice', 0x6a1a3a, { roughness: .2 }), wx, wz, .14, [.44, .005, .44]); ju.rotation.y = r; const tr = male(v, wx, wz, 2, 'run'); tr.position.y += .12; { const [gx, gz] = Q(-W / 2 - .45, D / 2 + .1), gw = woman(v, gx, gz, 1, 'speak'); face(gw, wx - gx, wz - gz); talk([gw, tr], v) }
        v.ticks.push(t => pk.forEach((p, k) => { const lane = -D / 2 + .25 + (k * 2 + .5) * (D - .5) / (rows - 1), ph = (t * .06 + k * .5) % 2, u = ph < 1 ? ph : 2 - ph, [x, z] = Q(-W / 2 + .3 + u * (W - .8), lane); place(v, p, x, z); p.rotation.y = r + (ph < 1 ? 0 : Math.PI) }));
        every(v, 1.6, () => L.burst(v.R, lp(tr, 0, .05), 'splash', 3));
      },
      // The olive press: a donkey walks round, turning the heavy stone; jars of oil wait in a row.
      press(v) {
        put(v, cyl(.42, .45, .2, 20), stone, v.x, v.z); put(v, cyl(.36, .36, .01, 20), MCm('oil', 0x8a8a2a, { roughness: .15, metalness: .2 }), v.x, v.z, .19); put(v, cyl(.03, .03, .5, 6), wood, v.x, v.z, .1);
        const arm = new T.Group(); v.R.add(arm); place(v, arm, v.x, v.z, .34); add(arm, box0(), wood, .45, 0, 0, [.9, .03, .03]); const wh = add(arm, L.G('twwheel', () => new T.CylinderGeometry(.15, .15, .08, 16).rotateX(Math.PI / 2)), stone, .22, -.05, 0);
        const dk = L.donkey(v.R, 0, 0, .26, false, false); tag(dk.g); L.touch(dk.g, 'scene', { say: 'donkey', y: 1.1, by: 2.2, r: .5 });
        for (let k = 0; k < 4; k++) put(v, cyl(.06, .045, .17, 10), clay, v.x - .8 + k * .16, v.z + .78); const wk = male(v, v.x + .35, v.z - .85, 3, 'hold'); face(wk, 0, 1); const w2 = woman(v, v.x + .6, v.z - .7, 3, 'listen'); face(w2, -1, -.3); talk([wk, w2], v);
        if (olive) { olive(v.x - .9, v.z - .7, .7); olive(v.x + 1, v.z + .6, .65) }
        v.ticks.push(t => { const a = t * .4, x = v.x + Math.cos(a) * .9, z = v.z + Math.sin(a) * .9; arm.rotation.y = -a; wh.rotation.z = -t * 1.5; place(v, dk.g, x, z); dk.g.rotation.y = Math.atan2(-Math.cos(a), -Math.sin(a)); donkeyGait(dk, t, 4) });
      },
      // A house going up: walls rise stone by stone, then beams and a flat roof. A man carries stones; a mason works.
      build(v) {
        const r = rnd() * 3.14, Q = P2(v, r), W = .9, D = .7, Hh = .48, h0 = H(v.x, v.z), wall = L.MC('twmud', () => L.MT(0xd9c4a0, 'stone', [2, 1], { roughness: .95 }));
        patch(v, 1.4, 1.2, r, MCm('dirt', 0xb59a72, { roughness: 1 }));
        const walls = [[0, -D / 2, W, 0], [0, D / 2, W, 0], [-W / 2, 0, D, 1], [W / 2, 0, D, 1]].map(([a, b, l, q]) => { const [x, z] = Q(a, b), m = add(v.R, box0(), wall, x - v.x, h0, z - v.z, [l + .07, Hh, .07]); m.rotation.y = r + q * Math.PI / 2; return m });
        const beams = [0, 1, 2, 3, 4].map(k => { const [x, z] = Q(-W / 2 + .1 + k * .175, 0), b = add(v.R, box0(), wood, x - v.x, h0 + Hh, z - v.z, [.035, .035, D + .14]); b.rotation.y = r; return b }), roof = add(v.R, box0(), MCm('roof', 0xc7a77a), 0, h0 + Hh + .035, 0, [W + .14, .05, D + .14]); roof.rotation.y = r;
        const lg = new T.Group(), [lx, lz] = Q(.18, -D / 2 - .16); v.R.add(lg); place(v, lg, lx, lz); lg.rotation.y = r; const ig = new T.Group(); ig.rotation.x = .32; lg.add(ig); for (const q of [-1, 1]) add(ig, box0(), wood, q * .07, 0, 0, [.02, .56, .02]); for (let k = 0; k < 5; k++) add(ig, box0(), wood, 0, .08 + k * .1, 0, [.14, .012, .012]);
        for (let k = 0; k < 7; k++) { const [x, z] = Q(.85 + (k % 3) * .1, .4 + Math.floor(k / 3) * .1); put(v, box0(), wall, x, z, (k > 4 ? .08 : 0), [.09, .08, .09]).rotation.y = rnd() }
        const cr = male(v, v.x, v.z, 1, 'carry'), st = onHead(cr, box0(), wall, .38, [.25, .2, .25]), ms = male(v, v.x, v.z, 2, 'draw'); { const [x, z] = Q(-.22, -D / 2 - .2); place(v, ms, x, z); ms.rotation.y = r - Math.PI / 2 } { const [x, z] = Q(-.62, -D / 2 - .35), ow = male(v, x, z, 6, 'speak'); face(ow, Math.cos(r), -Math.sin(r)); talk([ow, ms], v) }
        v.bonus = 0; v.e.on = () => { v.bonus += 3; L.burst(v.R, V(0, h0 + Hh * .8, 0), 'grain', 14) };
        v.ticks.push(t => { const tt = (t + v.bonus) % 46, pr = Math.min(1, tt / 34); walls.forEach(m => { m.scale.y = Hh * (.12 + .88 * pr) }); beams.forEach((b, k) => { b.visible = pr > .84 + k * .03 }); roof.visible = tt > 37;
          const ph = (t * .12) % 2, u = ph < 1 ? ph : 2 - ph, [ax, az] = Q(.8, .3), [bx, bz] = Q(.12, -D / 2 - .3); place(v, cr, ax + (bx - ax) * u, az + (bz - az) * u); face(cr, (bx - ax) * (ph < 1 ? 1 : -1), (bz - az) * (ph < 1 ? 1 : -1)); st.visible = ph < 1 });
        every(v, 3.1, () => L.burst(v.R, V(0, h0 + Hh * .6, 0), 'grain', 5));
      },
      // A market square: stalls with striped awnings, fruit, pots, cloth and fish; sellers call out, shoppers go round.
      market(v) {
        patch(v, 2.3, 2.3, 0, L.MC('twpave', () => L.MT(0xd8c8a4, 'stone', [3, 3], { roughness: .95 })));
        const AW = [['#b8342a', '#f2e6cc'], ['#2f5d8a', '#f2e6cc'], ['#3c7a3a', '#efe2c2'], ['#c8892a', '#f6ecd2']], GD = [[0xe8902a, 'b'], [0xa8202a, 'b'], [0x6a9a3a, 'b'], [0xb8774a, 'p'], [0x3a6aa8, 'c'], [0xd8c8a8, 'c'], [0x9a9aa8, 'f']], fronts = [];
        for (let k = 0; k < 4; k++) { const an = k * Math.PI / 2 + .4, x = v.x + Math.cos(an) * .85, z = v.z + Math.sin(an) * .85, g = new T.Group(); v.R.add(g); place(v, g, x, z); g.rotation.y = Math.atan2(Math.sin(an), -Math.cos(an)); fronts.push([v.x + Math.cos(an) * .42, v.z + Math.sin(an) * .42, an]);
          add(g, box0(), wood, .12, 0, 0, [.26, .2, .6]); for (const [px, pz] of [[-.22, -.3], [-.22, .3], [.26, -.3], [.26, .3]]) add(g, cyl(.012, .012, .5, 5), wood, px, 0, pz).castShadow = false; add(g, box0(), tmat('aw' + k, stripes('aw' + k, AW[k], 8, true)), .02, .48, 0, [.62, .02, .74]).rotation.z = -.12;
          for (let j = 0; j < 6; j++) { const [c, kd] = GD[(k * 2 + j) % GD.length], gz = -.22 + j * .09; if (kd === 'b') for (let q = 0; q < 3; q++) add(g, ball, MCm('fr' + c, c, { roughness: .5 }), .07 + (q % 2) * .06, .22 + (q > 1 ? .04 : 0), gz, [.03, .03, .03]).castShadow = false; else if (kd === 'p') add(g, cyl(.035, .025, .08, 8), clay, .12, .2, gz); else if (kd === 'c') add(g, box0(), MCm('cl' + c, c), .12, .2, gz, [.16, .03, .07]); else add(g, ball, MCm('fish', c, { metalness: .4, roughness: .3 }), .12, .21, gz, [.07, .015, .025]) }
          const [rb, o] = pick(FOLK, k * 3 + 1), sl = tag(L.person(g, -.16, 0, 0, .34, rb, o), 'market'); L.doing(sl, 'speak') }
        const shop = [0, 1, 2, 3].map(k => folk(v, v.x, v.z, k + 2, 'walk'));
        v.ticks.push(t => shop.forEach((p, k) => { const q = (t + k * 4.3) / 7, i = Math.floor(q), u = q - i, A = fronts[(i + k) % 4], B = fronts[(i + k + 1 + (k % 2)) % 4], mv = u < .45, w = mv ? u / .45 : 1; place(v, p, A[0] + (B[0] - A[0]) * w, A[1] + (B[1] - A[1]) * w); if (mv) { face(p, B[0] - A[0], B[1] - A[1]); L.doing(p, 'walk') } else { face(p, Math.cos(B[2]), Math.sin(B[2])); L.doing(p, 'greet') } }));
        const f1 = male(v, v.x - .14, v.z + .02, 5, 'speak'), f2 = woman(v, v.x + .14, v.z - .02, 3, 'listen'); face(f1, 1, -.1); face(f2, -1, .1); talk([f1, f2], v);
        const dk = L.donkey(v.R, 0, 0, .26, false, false); place(v, dk.g, v.x + 1.25, v.z - .3); dk.g.rotation.y = 1.2; for (const q of [-1, 1]) add(dk.b, cyl(.16, .12, .3, 10), MCm('basket', 0xa8844a), -.05, .85, q * .3); L.touch(dk.g, 'scene', { say: 'donkey', y: 1.1, by: 2.2, r: .5 });
        v.e.on = () => L.burst(v.R, V(0, H(v.x, v.z) + .5, 0), 'gold', 12);
      },
      // Women washing clothes at the water's edge; washing laid on the grass and hung on a line.
      wash(v, side, xs) {
        const ws = [-.42, 0, .42].map((dz, k) => { const p = woman(v, xs - side * .12, v.z + dz, k, 'draw'); p.position.y = Math.max(p.position.y, SEA) - .1; face(p, side, 0); return p });
        for (const p of ws) put(v, FLAT(), MCm('wrock', 0x8a8478), v.x + p.position.x + side * .16, v.z + p.position.z, 0, [.13, .04, .11]).position.y = SEA + .01;
        const CL = [0xf4efe4, 0x2f62b5, 0xb8342a, 0xe8c84a, 0x6a9a6a]; for (let k = 0; k < 4; k++) put(v, box0(), MCm('cl' + CL[k], CL[k]), v.x - side * .25 + (k % 2) * .18 * -side, v.z - .3 + k * .2, .02, [.16, .01, .12]).castShadow = false;
        const px = v.x - side * .6, pa = [v.z - .5, v.z + .5]; pa.forEach(z => put(v, cyl(.014, .016, .45, 5), wood, px, z)); const ln = put(v, box0(), rope, px, v.z, .42, [.006, .006, 1]); ln.castShadow = false;
        const hang = [0, 1, 2, 3].map(k => { const g = new T.Group(); v.R.add(g); place(v, g, px, v.z - .36 + k * .24, .42); add(g, L.G('twcloth', () => new T.PlaneGeometry(.18, .2).translate(0, -.1, 0)), MCm('hc' + CL[k + 1], CL[k + 1], { side: T.DoubleSide }), 0, 0, 0).rotation.y = Math.PI / 2; return g });
        put(v, cyl(.12, .09, .1, 10), MCm('basket', 0xa8844a), v.x, v.z + .7);
        v.ticks.push(t => hang.forEach((g, k) => { g.rotation.z = .25 * Math.sin(t * 1.3 + k) })); every(v, 1.7, t => L.burst(v.R, lp(ws[Math.floor(t) % 3], side * .2, .08), 'splash', 5)); talk(ws, v);
      },
      // The village well: a bucket goes up and down, women talk while they wait, others carry jars home on their heads.
      well(v) {
        put(v, cyl(.2, .22, .2, 16), stone, v.x, v.z); put(v, cyl(.16, .16, .005, 16), MCm('wellw', 0x1a3a4a, { roughness: .1 }), v.x, v.z, .17); for (const q of [-1, 1]) put(v, cyl(.015, .015, .46, 5), wood, v.x, v.z + q * .2); put(v, box0(), wood, v.x, v.z, .44, [.02, .02, .44]);
        const bu = put(v, cyl(.04, .035, .06, 8), wood, v.x, v.z, .3), rp = put(v, box0(), rope, v.x, v.z, .3, [.006, .14, .006]);
        put(v, box0(), stone, v.x + .5, v.z + .32, 0, [.4, .08, .14]); put(v, box0(), MCm('wellw2', 0x4a8aa8, { roughness: .1 }), v.x + .5, v.z + .32, .08, [.36, .004, .1]);
        for (let k = 0; k < 2; k++) { const s = L.sheep(v.R, 0, 0, 0, .4); place(v, s, v.x + .4 + k * .22, v.z + .55); s.rotation.y = Math.PI / 2 + (k - .5) * .3 }
        const dr = woman(v, v.x - .3, v.z, 0, 'draw'), wa = woman(v, v.x - .32, v.z + .36, 1, 'listen'); face(dr, 1, 0); face(wa, .6, -1); add(wa, cyl(.07, .05, .18, 10), clay, .2, .45, -.12); talk([dr, wa], v);
        const dir = rnd() * 6.28, cr = [woman(v, v.x, v.z, 2, 'carry'), woman(v, v.x, v.z, 3, 'carry')]; cr.forEach(p => onHead(p, cyl(.085, .065, .2, 10), clay));
        v.ticks.push(t => { const q = .5 + .5 * Math.sin(t * .8); bu.position.y = H(v.x, v.z) + .14 + .26 * q; rp.position.y = bu.position.y + .06; rp.scale.y = .38 - bu.position.y + H(v.x, v.z); cr.forEach((p, k) => { const ph = (t * .07 + k) % 2, u = ph < 1 ? ph : 2 - ph, d = .45 + u * 1.1, x = v.x + Math.cos(dir + k * .5) * d, z = v.z + Math.sin(dir + k * .5) * d; place(v, p, x, z); face(p, Math.cos(dir + k * .5) * (ph < 1 ? 1 : -1), Math.sin(dir + k * .5) * (ph < 1 ? 1 : -1)) }) });
      },
      // The synagogue: people walk in for the Sabbath, an elder reads at the door, two teachers walk round talking.
      synagogue(v) {
        const r = rnd() * 3.14, Q = P2(v, r), g = new T.Group(); v.R.add(g); place(v, g, v.x, v.z); g.rotation.y = r;
        add(g, box0(), stone, 0, 0, 0, [1, .5, .75]); add(g, box0(), MCm('roof2', 0xc7b088), 0, .5, 0, [1.1, .06, .85]); for (let k = 0; k < 4; k++) add(g, cyl(.03, .03, .45, 8), white, .56, 0, -.3 + k * .2); add(g, box0(), white, .58, .45, 0, [.18, .04, .86]); add(g, box0(), stone, .7, 0, 0, [.22, .05, .7]); add(g, box0(), dark, .505, 0, 0, [.02, .27, .16]); for (const q of [-1, 1]) add(g, box0(), dark, 0, .28, q * .38, [.08, .1, .01]);
        add(g, box0(), MCm('gold', 0xe3c25e, { metalness: .6, roughness: .35 }), .51, .38, 0, [.01, .06, .06]);
        const door = Q(.62, 0), start = Q(1.9, 0), goers = [0, 1, 2, 3].map(k => folk(v, v.x, v.z, k + 1, 'walk'));
        v.ticks.push(t => goers.forEach((p, k) => { const q = ((t * .045 + k * .25) % 1), w = Math.min(1, q / .8), x = start[0] + (door[0] - start[0]) * w + Math.sin(r) * (k % 2 ? .08 : -.08) * (1 - w), z = start[1] + (door[1] - start[1]) * w + Math.cos(r) * (k % 2 ? .08 : -.08) * (1 - w); place(v, p, x, z); face(p, door[0] - start[0], door[1] - start[1]); p.visible = q < .8 }));
        const [ex, ez] = Q(.75, .48), el = man(v, ex, ez, 0xe8e0d0, { turban: 0xf4efe4, beard: GREY }, 'read'); face(el, -Math.sin(r), -Math.cos(r));
        const tc = [man(v, v.x, v.z, 0xf2ecdc, { turban: 0xf6f0e0, beard: GREY }, 'walktalk'), man(v, v.x, v.z, 0x3f5a8a, { turban: 0xf0e6d0, beard: BEARD }, 'walktalk')];
        v.ticks.push(t => tc.forEach((p, k) => { const a = -t * .12 - k * .32, x = Math.cos(a) * 1.05, z = Math.sin(a) * .85, [wx, wz] = Q(x, z); place(v, p, wx, wz); const [nx, nz] = Q(Math.cos(a - .05) * 1.05, Math.sin(a - .05) * .85); face(p, nx - wx, nz - wz) })); talk(tc, v);
      },
      // A potter at the wheel, pots drying in a row and a little kiln smoking.
      potter(v) {
        put(v, cyl(.04, .05, .14, 8), wood, v.x + .16, v.z); const wh = put(v, cyl(.12, .12, .03, 16), stone, v.x + .16, v.z, .14), pot = put(v, L.G('twpot', () => new T.LatheGeometry([[0, 0], [.05, 0], [.07, .04], [.06, .09], [.035, .12], [.04, .14]].map(([a, b]) => new T.Vector2(a, b)), 12)), clay, v.x + .16, v.z, .17);
        const pt = sit(male(v, v.x - .1, v.z, 4, 'hold')); face(pt, 1, 0); const by = woman(v, v.x + .05, v.z + .42, 0, 'listen'); face(by, .2, -1); talk([pt, by], v); for (let k = 0; k < 5; k++) put(v, L.G('twpot'), clay, v.x - .5 + k * .2, v.z + .5, 0, [1.2, 1.2 + (k % 2) * .4, 1.2]);
        put(v, L.G('twkiln', () => new T.SphereGeometry(.3, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2)), clay, v.x + .6, v.z - .55); smoke(v, v.x + .6, H(v.x, v.z) + .3, v.z - .55, 3, .7); glow(v, v.x + .6, H(v.x + .6, v.z - .55) + .08, v.z - .3, .25);
        v.ticks.push(t => { wh.rotation.y = t * 6; pot.rotation.y = t * 6; const g = (t % 20) / 20; pot.scale.set(1, .4 + .8 * g, 1) });
      },
      // A carpenter's yard: sawing planks, shavings flying, a boy helping, a new yoke and a stool finished.
      carpenter(v) {
        put(v, box0(), wood, v.x, v.z, 0, [.5, .18, .2]); const pl = put(v, box0(), MCm('plank', 0xd8b07a), v.x, v.z, .18, [.6, .025, .12]); pl.rotation.y = .1;
        const cp = male(v, v.x, v.z - .24, 0, 'draw'); face(cp, 0, 1); const bo = kid(v, v.x + .35, v.z + .25, 1, 'hold'); face(bo, -1, -.3);
        for (let k = 0; k < 4; k++) { const lg = put(v, L.G('twlog', () => new T.CylinderGeometry(.05, .05, .6, 8).rotateZ(Math.PI / 2)), wood, v.x - .55, v.z + .2 + (k % 2) * .1, .05 + Math.floor(k / 2) * .09); lg.rotation.y = 1.57 }
        put(v, box0(), wood, v.x + .5, v.z - .4, .12, [.18, .03, .18]); for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) put(v, box0(), wood, v.x + .5 + a * .07, v.z - .4 + b * .07, 0, [.025, .12, .025]); put(v, box0(), wood, v.x - .3, v.z - .45, .02, [.5, .04, .04]);
        every(v, 1.4, () => L.burst(v.R, V(0, H(v.x, v.z) + .25, 0), 'grain', 5)); tag(cp, 'carpenter'); talk([cp, bo], v);
      },
      // The smith: a glowing forge, sparks flying from the anvil.
      smith(v) {
        put(v, box0(), stone, v.x - .35, v.z, 0, [.35, .25, .35]); glow(v, v.x - .35, H(v.x, v.z) + .3, v.z, .4); smoke(v, v.x - .35, H(v.x, v.z) + .35, v.z, 3, .8);
        put(v, box0(), MCm('iron', 0x5a5a5a, { metalness: .6, roughness: .5 }), v.x + .1, v.z, 0, [.08, .14, .08]); put(v, box0(), MCm('iron', 0x5a5a5a), v.x + .1, v.z, .14, [.18, .05, .08]);
        const sm = male(v, v.x + .32, v.z + .05, 1, 'draw'); face(sm, -1, 0); const cu = male(v, v.x + .55, v.z + .45, 4, 'listen'); face(cu, -.6, -1); talk([sm, cu], v); for (let k = 0; k < 3; k++) put(v, box0(), MCm('iron', 0x5a5a5a), v.x + .45, v.z - .35 + k * .08, 0, [.2, .02, .03]);
        every(v, 1, () => L.burst(v.R, V(.1, H(v.x, v.z) + .22, 0), 'spark', 7)); v.e.on = () => L.burst(v.R, V(.1, H(v.x, v.z) + .25, 0), 'spark', 22);
      },
      // The baker: a clay oven with fire inside and smoke, a woman kneading, a stack of warm bread.
      baker(v) {
        put(v, L.G('twoven', () => new T.SphereGeometry(.28, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2)), clay, v.x, v.z); put(v, box0(), dark, v.x + .26, v.z, .02, [.03, .12, .14]); glow(v, v.x + .3, H(v.x, v.z) + .08, v.z, .3); smoke(v, v.x, H(v.x, v.z) + .3, v.z, 4, .8);
        const bk = woman(v, v.x + .5, v.z + .35, 0, 'draw'); bk.position.y -= .1; face(bk, 0, -1); put(v, box0(), wood, v.x + .5, v.z + .2, 0, [.3, .06, .2]);
        for (let k = 0; k < 6; k++) put(v, cyl(.07, .07, .015, 12), MCm('bread', 0xc8904a), v.x + .65, v.z - .3, .01 + k * .016).castShadow = false; const ch = kid(v, v.x + .9, v.z - .2, 2, 'look'); face(ch, -1, 0); const nb = woman(v, v.x + .85, v.z + .3, 2, 'listen'); face(nb, -1, 0); talk([bk, nb], v);
      },
      // Children playing: running round in a ring, one in the middle counting.
      kids(v) {
        const ks = [0, 1, 2, 3].map(k => kid(v, v.x, v.z, k, 'run')), mid = kid(v, v.x, v.z, 5, 'praise');
        v.ticks.push(t => ks.forEach((p, k) => { const a = t * .9 + k * Math.PI / 2; place(v, p, v.x + Math.cos(a) * .45, v.z + Math.sin(a) * .45); p.rotation.y = Math.atan2(-Math.cos(a), -Math.sin(a)) }));
        put(v, ball, MCm('ballr', 0xc8402a), v.x + .7, v.z + .2, .04, [.04, .04, .04]);
      },
      // A camp in the desert: a fire with travellers sitting round it, tents, camels resting.
      camp(v, sea) {
        const h0 = H(v.x, v.z); if (typeof FILMS !== 'undefined' && FILMS.prop) FILMS.prop(v.R, ['fire', 0, 0, h0, .32]); glow(v, v.x, h0 + .12, v.z, .45); smoke(v, v.x, h0 + .3, v.z, 4, .9);
        for (let k = 0; k < 8; k++) put(v, FLAT(), MCm('wrock', 0x8a8478), v.x + Math.cos(k * .785) * .2, v.z + Math.sin(k * .785) * .2, 0, [.05, .035, .05]);
        const ss = [0, 1, 2, 3].map(k => { const a = k * Math.PI / 2 + .3, p = sit(folk(v, v.x + Math.cos(a) * .42, v.z + Math.sin(a) * .42, k, 'listen')); face(p, -Math.cos(a), -Math.sin(a)); return p }); talk(ss, v);
        for (let k = 0; k < 2; k++) { const a = k * 2.4 + 1, x = v.x + Math.cos(a) * 1.05, z = v.z + Math.sin(a) * 1.05; put(v, L.G('twtent', () => new T.ConeGeometry(.36, .48, 6).translate(0, .24, 0)), tmat('tent' + k, stripes('tent' + k, k ? ['#8a5a3a', '#e6d6b4'] : ['#5a3a6a', '#e8d8b8'], 10, true)), x, z) }
        if (sea && SC) { const bt = SC.boat(v.R, true); bt.scale.setScalar(.36); place(v, bt, v.x + .9, v.z - .6, .03); bt.rotation.set(0, .7, .15) } else if (L.camel) for (let k = 0; k < 2; k++) { const c = L.camel(v.R, 0, 0, .2, [0xd6a873, 0xc79361][k], { none: 1 }, -1, 0), a = -1 - k * .7; place(v, c.g, v.x + Math.cos(a) * 1.1, v.z + Math.sin(a) * 1.1); c.g.rotation.y = a; L.touch(c.g, 'scene', { say: 'camel', y: 2.2, by: 3.6, r: .5 }) }
        patch(v, .5, .35, .4, MCm('rug', 0x8a2a2a, { roughness: 1 }), v.x + .55, v.z - .55, .02); v.e.on = () => L.burst(v.R, V(0, h0 + .25, 0), 'spark', 18);
      },
      // Shepherds sitting on stones with their staffs, talking while the flock grazes; the dog lies watching.
      shepherds(v) {
        const sh = [0, 1].map(k => { const a = k * Math.PI + .5, x = v.x + Math.cos(a) * .24, z = v.z + Math.sin(a) * .24; put(v, FLAT(), MCm('wrock', 0x8a8478), x, z, 0, [.08, .06, .08]); const p = sit(male(v, x, z, k + 3, 'listen')); face(p, -Math.cos(a), -Math.sin(a)); add(p, cyl(.02, .02, 1.5, 5), wood, .18, 0, .22).castShadow = false; return p });
        const st = male(v, v.x + .12, v.z + .42, 4, 'listen'); face(st, -.2, -1); add(st, cyl(.02, .02, 1.6, 5), wood, .2, 0, .22).castShadow = false; talk([...sh, st], v);
        const fl = []; for (let k = 0; k < 7; k++) { const a = rnd() * 6.28, d = .65 + rnd() * .5, s2 = L.sheep(v.R, 0, 0, 0, .4); fl.push([s2, v.x + Math.cos(a) * d, v.z + Math.sin(a) * d, rnd() * 6]) }
        if (SC) { const dg = SC.beast(v.R, 'dog'); dg.g.scale.setScalar(.42); place(v, dg.g, v.x - .45, v.z + .1); dg.g.rotation.y = .4; dg.neck.rotation.z = -.5; L.touch(dg.g, 'scene', { say: 'dog', y: .4, by: .9, r: .3 }) }
        v.ticks.push(t => fl.forEach(([o, x, z, ph]) => { const a = t * .05 + ph, xx = x + .18 * Math.cos(a), zz = z + .18 * Math.sin(a); place(v, o, xx, zz); o.rotation.y = -a + Math.PI }));
      },
      // Fishermen on the beach mending their nets beside the boat, talking as they work.
      nets(v, side, xs) {
        const nt = put(v, L.G('twnet2', () => new T.PlaneGeometry(.95, .6, 10, 6).rotateX(-Math.PI / 2)), MCm('net', 0x6a5a48, { wireframe: true }), v.x, v.z, .03); nt.castShadow = false;
        if (SC) { const bt = SC.boat(v.R, false); bt.scale.setScalar(.36); place(v, bt, xs - side * .3, v.z + .75); bt.position.y = Math.max(bt.position.y, SEA) + .02; bt.rotation.set(0, side > 0 ? 0 : Math.PI, .18) }
        const fm = [[-.42, -.1], [.42, .1], [0, -.42]].map(([dx, dz], k) => { const p = sit(male(v, v.x + dx, v.z + dz, k + 1, 'draw')); face(p, -dx, -dz); return p }); talk(fm, v);
        for (let k = 0; k < 2; k++) { put(v, cyl(.08, .06, .08, 10), MCm('basket', 0xa8844a), v.x - side * .55, v.z - .4 + k * .2); put(v, ball, MCm('fish', 0x9a9aa8, { metalness: .4, roughness: .3 }), v.x - side * .55, v.z - .4 + k * .2, .09, [.05, .015, .02]) }
        v.e.on = () => L.burst(v.R, V(0, H(v.x, v.z) + .2, 0), 'splash', 10);
      },
      // Two strangers meet at the roadside: one with a staff and a bundle, one leading a donkey. They greet and talk.
      strangers(v) {
        const a = rnd() * 6.28, p1 = male(v, v.x + Math.cos(a) * .17, v.z + Math.sin(a) * .17, 0, 'greet'), p2 = folk(v, v.x - Math.cos(a) * .17, v.z - Math.sin(a) * .17, 5, 'listen'); face(p1, -Math.cos(a), -Math.sin(a)); face(p2, Math.cos(a), Math.sin(a));
        add(p1, cyl(.02, .02, 1.55, 5), wood, .2, 0, .22).castShadow = false; add(p1, ball, MCm('sack', 0xd8c8a0), -.22, .95, 0, [.16, .2, .18]); talk([p1, p2], v);
        if (rnd() > .4) { const dk = L.donkey(v.R, 0, 0, .26, false, false); place(v, dk.g, v.x - Math.cos(a) * .5 + Math.sin(a) * .2, v.z - Math.sin(a) * .5 - Math.cos(a) * .2); dk.g.rotation.y = Math.atan2(Math.sin(a), Math.cos(a)) + 1.2; L.touch(dk.g, 'scene', { say: 'donkey', y: 1.1, by: 2.2, r: .5 }) }
      },
      // Neighbours outside a house: two sitting on the bench, one standing with a jar, talking in the shade.
      neighbours(v) {
        const r = rnd() * 6.28, Q = P2(v, r); if (typeof FILMS !== 'undefined') { const [hx, hz] = Q(-.55, 0), hs = FILMS.house(v.R, hx - v.x, hz - v.z, r + Math.PI / 2, 0xeadcc0, .34, false); hs.position.y = H(hx, hz) }
        const [bx, bz] = Q(.05, 0), bn = put(v, box0(), wood, bx, bz, 0, [.12, .1, .55]); bn.rotation.y = r;
        const sit2 = [-.14, .14].map((b, k) => { const [x, z] = Q(.05, b), p = sit(woman(v, x, z, k, 'listen')); p.position.y += .05; p.rotation.y = r; return p }), [mx, mz] = Q(.45, .05), st = male(v, mx, mz, 6, 'speak'); st.rotation.y = r + Math.PI; add(st, cyl(.07, .05, .18, 10), clay, .2, .45, -.12); talk([st, ...sit2], v);
        if (olive) { const [ox, oz] = Q(.2, .7); olive(ox, oz, .6) }
      },
      // Teachers of the law round a table with an open scroll, pointing and discussing.
      leaders(v) {
        put(v, box0(), wood, v.x, v.z, 0, [.4, .22, .3]); put(v, box0(), MCm('scroll', 0xead9b2), v.x, v.z, .22, [.34, .01, .2]); for (const q of [-1, 1]) put(v, L.G('twrod', () => new T.CylinderGeometry(.02, .02, .24, 8).rotateX(Math.PI / 2)), MCm('rod', 0xd8c39a), v.x + q * .17, v.z, .24);
        const RB = [[0xf2ecdc, { turban: 0xf6f0e0, beard: GREY }, 'read'], [0x3f5a8a, { turban: 0xf0e6d0, beard: BEARD }, 'speak'], [0x6a4a7a, { turban: 0xe8dcc2, beard: GREY }, 'listen']];
        const ls = RB.map(([rb, o, act], k) => { const a = k * 2.1 + .4, p = man(v, v.x + Math.cos(a) * .36, v.z + Math.sin(a) * .36, rb, o, act); face(p, -Math.cos(a), -Math.sin(a)); return tag(p, 'leaders') }); talk(ls, v);
      },
      // A quiet place to pray: a few people on a rock above the sea, one kneeling, one with hands raised.
      prayer(v) {
        put(v, FLAT(), MCm('wrock', 0x8a8478), v.x, v.z, -.02, [.55, .14, .45]);
        const ps = [['kneel', -.18, .05], ['praise', .15, -.12], ['pray', .1, .22]].map(([act, dx, dz], k) => { const p = folk(v, v.x + dx, v.z + dz, k + 2, act); p.position.y = H(v.x, v.z) + .1 - (act === 'kneel' ? .1 : 0); face(p, 1, .2 * k); return tag(p, 'prayer') }); talk(ps, v);
        every(v, 4, () => L.burst(v.R, V(0, H(v.x, v.z) + .9, 0), 'gold', 4));
      },
      // Building a new boat on the beach: the hull up on wooden blocks, two men hammering, planks waiting.
      boatyard(v) {
        if (SC) { const bt = SC.boat(v.R, false); bt.scale.setScalar(.5); place(v, bt, v.x, v.z, .14); bt.rotation.set(0, .3, 0) } for (const q of [-1, 1]) put(v, box0(), wood, v.x + q * .25, v.z + q * .07, 0, [.08, .14, .2]).rotation.y = .3;
        const bw = [male(v, v.x + .1, v.z + .38, 1, 'draw'), male(v, v.x - .25, v.z - .35, 3, 'draw')]; face(bw[0], -.2, -1); face(bw[1], .3, 1); talk(bw, v);
        for (let k = 0; k < 4; k++) put(v, box0(), MCm('plank', 0xd8b07a), v.x + .65, v.z + .15, k * .025, [.6, .02, .08]).rotation.y = .3 + k * .05;
        every(v, 1.2, t => L.burst(v.R, lp(bw[Math.floor(t / 1.2) % 2], -.15, .3), 'grain', 4));
      },
      // A family picnic in the palm shade: bread and fish on a rug, children running round.
      picnic(v) {
        patch(v, .7, .5, .3, MCm('rug2', 0x2f5d8a, { roughness: 1 }), v.x, v.z, .02);
        for (let k = 0; k < 4; k++) put(v, cyl(.06, .06, .015, 12), MCm('bread', 0xc8904a), v.x - .12 + k * .08, v.z, .03).castShadow = false; put(v, ball, MCm('fish', 0x9a9aa8, { metalness: .4, roughness: .3 }), v.x + .15, v.z + .08, .04, [.07, .015, .025]).castShadow = false;
        const fam = [[0, -.38], [2.1, -.38], [4.2, -.38]].map(([a], k) => { const x = v.x + Math.cos(a) * .4, z = v.z + Math.sin(a) * .32, p = sit(k === 1 ? woman(v, x, z, k, 'listen') : male(v, x, z, k + 2, 'listen')); face(p, -Math.cos(a), -Math.sin(a)); return tag(p, 'picnic') }); talk(fam, v);
        const ks = [0, 1].map(k => kid(v, v.x, v.z, k + 1, 'run')); v.ticks.push(t => ks.forEach((p, k) => { const a = t * .8 + k * Math.PI; place(v, p, v.x + Math.cos(a) * .9, v.z + Math.sin(a) * .7); p.rotation.y = Math.atan2(-Math.cos(a), -Math.sin(a)) }));
      },
      // People on a hillside looking up at the eastern sky, talking about Jesus coming back. A soft light shines in the clouds.
      watchers(v) {
        const ps = [['look', -.2, .1], ['praise', .15, -.15], ['pray', .2, .2], ['look', -.05, -.32]].map(([act, dx, dz], k) => { const p = folk(v, v.x + dx, v.z + dz, k + 1, act); face(p, .6, -.8); return tag(p, 'watchers') }); talk(ps, v, true);
        ps.forEach(p => { const a = L.live(p); if (a && a.act === 'look') a.hd.rotation.z = .5 });
        const sky = new T.Group(); place(v, sky, v.x + .9, v.z - 1.2, 2.4); v.R.add(sky); const cm = MCm('glowcloud', 0xfffaf0, { emissive: 0xfff2d0, emissiveIntensity: .7, transparent: true, opacity: .85 }); for (let k = 0; k < 4; k++) add(sky, L.G('twcl' + (k % 2), () => L.lumpy(new T.SphereGeometry(1, 12, 9), .2, 1.3, k)), cm, (k - 1.5) * .28, (k % 2) * .08, 0, [.3, .18, .22]).castShadow = false;
        const gl = L.sprite(sky, 0, 0, 0, 1.6, 1.6, .8, 0xfff0c0), rays = new T.Mesh(L.G('twrays', () => new T.ConeGeometry(.6, 2.2, 16, 1, true).translate(0, -1.1, 0)), new T.MeshBasicMaterial({ color: 0xfff4d0, transparent: true, opacity: .12, depthWrite: false, blending: T.AdditiveBlending, side: T.DoubleSide })); sky.add(rays);
        v.ticks.push(t => { gl.scale.setScalar(1.5 + .25 * Math.sin(t * .8)); rays.material.opacity = .09 + .05 * Math.sin(t * .8); sky.position.y = H(v.x + .9, v.z - 1.2) + 2.4 + .08 * Math.sin(t * .4) });
        every(v, 3, () => L.burst(v.R, V(.9, H(v.x, v.z) + 2.2, -1.2), 'gold', 5));
      },
      // An Egyptian shaduf on the river bank: the long pole dips the bucket and swings the water up.
      shaduf(v, side) {
        put(v, cyl(.02, .025, .4, 6), wood, v.x, v.z); const arm = new T.Group(); v.R.add(arm); place(v, arm, v.x, v.z, .4); add(arm, box0(), wood, -.2, 0, 0, [.9, .02, .02]).position.x = .2; add(arm, ball, MCm('wrock', 0x8a8478), -.22, 0, 0, [.08, .07, .07]);
        const bu = add(arm, cyl(.04, .03, .06, 8), wood, .62, -.12, 0), wk = male(v, v.x + side * .35, v.z + .1, 4, 'draw'); face(wk, -side, 0);
        v.ticks.push(t => { arm.rotation.y = side > 0 ? 0 : Math.PI; arm.rotation.z = -.35 + .35 * Math.sin(t * .9) });
      },
    };

    // ---- Which scenes go where ----
    const KIND = m => ({ temple: 'city', palace: 'city', gate: 'city', scroll: 'city', desk: 'city', pyramid: 'desert', tent: 'desert', desert: 'desert', village: 'village', house: 'village', well: 'village' }[m] || 'green');
    const LIST = { green: ['plough', 'harvest', 'vineyard', 'thresh', 'press'], village: ['build', 'well', 'synagogue', 'baker', 'potter', 'carpenter', 'kids'], city: ['market', 'synagogue', 'smith', 'build', 'baker'], desert: ['camp', 'well', 'camp'] };
    const MIX = { green: 'village', village: 'green', city: 'village', desert: 'desert' }, CNT = {}, R = { plough: 1.35, harvest: 1.3, vineyard: 1.45, thresh: 1.1, press: 1.05, build: 1.05, market: 1.35, synagogue: 1.25, well: 1, potter: .85, carpenter: .8, smith: .75, baker: .85, kids: .7, camp: 1.15 };
    // How far each scene's things and people reach from its middle (measured): all of it has to stand on dry ground.
    const REACH = { plough: 1.8, harvest: 1.5, vineyard: 1.95, thresh: 1.15, press: 1.25, build: 1.3, market: 1.45, synagogue: 1.05, well: .95, potter: .95, carpenter: .9, smith: .85, baker: 1.05, kids: .9, camp: 1.25, shepherds: .8, neighbours: .7, leaders: .5, watchers: .7 };
    const next = c => { CNT[c] = (CNT[c] || 0) + 1; return LIST[c][(CNT[c] - 1) % LIST[c].length] };
    const make = (k, z0, z1) => { const p = spot(R[k] || 1, z0, z1, REACH[k]); if (!p) return; try { S[k](scene(p[0], p[1], k === 'kids' ? 'kids' : k)) } catch (e) { window.MAP_ERR = String(e && e.stack || e) } };
    // Every stop gets two scenes from its kind of land, one group that talks (shepherds, neighbours, teachers, a camp),
    // and two strangers meeting at the roadside.
    const TALKER = { green: 'shepherds', village: 'neighbours', city: 'leaders', desert: 'camp' };
    Object.assign(R, { shepherds: 1.1, neighbours: 1, leaders: .6, strangers: .55 });
    function roadside(z0, z1) { for (let k = 0; k < 80; k++) { const x = (rnd() - .5) * 2 * (edge((z0 + z1) / 2) - 1), z = z0 + rnd() * (z1 - z0), d = dRoad(x, z), h = H(x, z); if (d < 1.15 || d > 1.7 || h < -.05 || dRiver(x, z) < .8 || !isFree(x, z, .5)) continue; USED.push([x, z, .5]); return [x, z] } return null }
    levels.forEach((lv, i) => { const c = KIND(lv.mark), z0 = -i * SP - 3, z1 = -i * SP + 3; make(next(c), z0, z1); make(next(MIX[c]), z0, z1); make(TALKER[c], z0, z1); if (c === 'desert') make('camp', z0, z1); const rs = roadside(z0 + .5, z1 - .5); if (rs) S.strangers(scene(rs[0], rs[1], 'strangers')) });
    // At the beach, by turns: women washing clothes and fishermen mending nets. And at the river on the way to Egypt.
    for (let k = 0, n = Math.max(3, Math.round(N / 3)); k < n; k++) { const z = -(k + .3) * len / n, kd = ['wash', 'nets', 'camp'][k % 3], p = shoreSpot(.8, z - 2, z + 2, 0, { nets: .6, camp: 1.15 }[kd]); if (p) { const v = scene(p[0], p[1], kd); if (kd === 'camp') S.camp(v, true); else S[kd](v, p[2], p[3]) } }
    for (const br of BR || []) if (br.river) { const rv = br.river, q = rv[Math.floor(rv.length * .55)], q2 = rv[Math.floor(rv.length * .75)]; for (const [pt, k] of [[q, 'wash'], [q2, 'shaduf']]) { const sd = -br.side, x = pt.x + sd * .55, z = pt.z; if (H(x, z) > SEA && isFree(x, z, .6) && dRoad(x, z) > .7) { USED.push([x, z, .6]); const v = scene(x, z, k); if (k === 'wash') S.wash(v, -sd, pt.x + sd * .32); else S.shaduf(v, sd) } } }

    R.watchers = .7; for (let i = 2; i < N; i += 4) make('watchers', -i * SP - 3, -i * SP + 3);
    levels.forEach((lv, i) => { const zc = -i * SP; if (TALKS.some(g => Math.abs(g.v.z - zc) < 3.2)) return; for (const [a, b] of [[-3, 3], [-4, 4]]) { const rs = roadside(zc + a, zc + b) || spot(.6, zc + a, zc + b); if (rs) { S.strangers(scene(rs[0], rs[1], 'strangers')); break } } });
    // ---- Jerusalem: soldiers on guard, priests round the Temple, pilgrims going up, elders at the gate ----
    const soldier = (v, x, z, act) => { const p = man(v, x, z, 0x9a2a24, { helmet: 1, spear: 1, shield: 1 }, act); tag(p, 'soldier'); return p };
    levels.forEach((lv, i) => { const m = lv.mark, P = LMP[i]; if (!P || !['temple', 'gate', 'palace'].includes(m)) return;
      const v = scene(P[0], P[1], null); const toRoad = Math.sign(-P[2] || 1);
      // Two guards stand at the front; two march back and forth.
      for (const q of [-1, 1]) { const g = soldier(v, P[0] + toRoad * 1.25, P[1] + q * .55, 'hold'); face(g, toRoad, 0) }
      const pat = [0, 1].map(k => soldier(v, P[0], P[1], 'walk')); v.ticks.push(t => pat.forEach((p, k) => { const ph = (t * .08) % 2, u = ph < 1 ? ph : 2 - ph, z = P[1] - 1.5 + u * 3; place(v, p, P[0] + toRoad * (1.35 + k * .22), z); face(p, 0, ph < 1 ? 1 : -1) }));
      if (m === 'gate') { for (const q of [-1, 1]) { const g = soldier(v, P[0] + q * .5, P[1], 'look'); g.position.y += 1.07 } const el = [0, 1].map(k => { const p = sit(man(v, P[0] + toRoad * .9 - .2 + k * .4, P[1] + .75, k ? 0x5a5a7a : 0x7a5236, { turban: 0xe8dcc2, beard: GREY }, 'listen')); tag(p, 'elders'); return p }); face(el[0], 1, 0); face(el[1], -1, 0); put(v, box0(), stone, P[0] + toRoad * .9, P[1] + .75, 0, [.6, .08, .12]); talk(el, v) }
      if (m === 'temple') {
        // The city wall with towers round the Temple, open where the road comes to the gate; a fortress tower; houses packed in.
        const W = L.MC('twcity', () => L.MT(0xd8c49a, 'stone', [3, 1], { roughness: .95 })), pts = []; for (let a = 0; a < 6.28; a += .2) { const x = P[0] + Math.cos(a) * 2.75, z = P[1] + Math.sin(a) * 2.4, ok = dRoad(x, z) > 1.15 && H(x, z) > -.05 && Math.abs(x) < edge(z) - .3; pts.push(ok ? [x, z] : null) }
        pts.forEach((q, k) => { const q2 = pts[(k + 1) % pts.length]; if (!q || !q2) { if (q) { const t1 = put(v, box0(), W, q[0], q[1], -.05, [.32, .85, .32]); t1.rotation.y = rnd() } return } const l = Math.hypot(q2[0] - q[0], q2[1] - q[1]), w = put(v, box0(), W, (q[0] + q2[0]) / 2, (q[1] + q2[1]) / 2, -.05, [l + .04, .5, .14]); w.rotation.y = Math.atan2(-(q2[1] - q[1]), q2[0] - q[0]); if (k % 4 === 0) put(v, box0(), W, q[0], q[1], -.05, [.28, .7, .28]); else for (let j = 0; j < 2; j++) { const c = put(v, box0(), W, q[0] + (q2[0] - q[0]) * (j + .5) / 2, q[1] + (q2[1] - q[1]) * (j + .5) / 2, .45, [.07, .08, .14]); c.rotation.y = w.rotation.y } });
        { const ax = P[0] - toRoad * 1.6, az = P[1] - 1.45; put(v, box0(), W, ax, az, -.05, [.7, .7, .6]); for (const [dx, dz] of [[-.3, -.25], [.3, -.25], [-.3, .25], [.3, .25]]) put(v, box0(), W, ax + dx, az + dz, .6, [.16, .38, .16]); const sx = soldier(v, ax + .2, az, 'look'); sx.position.y += .72 }
        if (typeof FILMS !== 'undefined') for (let k = 0; k < 14; k++) { const a = k * .45 + .2, d = 1.85 + (k % 3) * .22, x = P[0] + Math.cos(a) * d, z = P[1] + Math.sin(a) * d * .85; if (dRoad(x, z) < 1.1 || H(x, z) < 0) continue; const hs = FILMS.house(v.R, x - v.x, z - v.z, a + Math.PI / 2, [0xeadcc0, 0xe2d1b0, 0xd9c6a2, 0xf0e6d2][k % 4], .22 + (k % 2) * .05, false); hs.position.y = H(x, z) }
        const crowd = [0, 1, 2, 3, 4, 5].map(k => folk(v, P[0], P[1], k, 'walk')); v.ticks.push(t => crowd.forEach((p, k) => { const a = (k % 2 ? 1 : -1) * t * .05 + k * 1.05, x = P[0] + Math.cos(a) * 1.55, z = P[1] + Math.sin(a) * 1.35; place(v, p, x, z); p.rotation.y = k % 2 ? Math.atan2(-Math.cos(a), -Math.sin(a)) : Math.atan2(Math.cos(a), Math.sin(a)) }));
        // The Mount of Olives across the valley: an olive grove and people watching the sky (Acts 1:11).
        { let mo = null; for (let k = 0; k < 40 && !mo; k++) { const a = rnd() * 6.28, x = P[0] + Math.cos(a) * 4, z = P[1] + Math.sin(a) * 3.4; if (dRoad(x, z) > 1.4 && H(x, z) > 0 && Math.abs(x) < edge(z) - .8 && isFree(x, z, .8)) mo = [x, z] } if (mo) { USED.push([mo[0], mo[1], .8]); if (olive) for (let k = 0; k < 3; k++) olive(mo[0] + Math.cos(k * 2.1) * .75, mo[1] + Math.sin(k * 2.1) * .65, .6); S.watchers(scene(mo[0], mo[1], 'watchers')) } }
        const pr = [0, 1, 2].map(k => tag(man(v, P[0], P[1], 0xf4efe4, { turban: 0xf8f4ea, beard: k ? GREY : BEARD }, 'walktalk'), 'priest'));
        v.ticks.push(t => pr.forEach((p, k) => { const a = t * .07 + k * .35, x = P[0] + Math.cos(a) * 1.75, z = P[1] + Math.sin(a) * 1.45; place(v, p, x, z); p.rotation.y = Math.atan2(-Math.cos(a), -Math.sin(a)) })); talk(pr, v);
        const pg = [0, 1, 2, 3].map(k => tag(folk(v, P[0], P[1], k, 'walk'), 'pilgrim')); const lamb = L.sheep(pg[1], .3, 0, 0, .9); lamb.position.y = .55;
        v.ticks.push(t => pg.forEach((p, k) => { const q = (t * .035 + k * .22) % 1, x = P[0] + toRoad * (3 - q * 1.7), z = P[1] + 1.2 - q * .9 + (k % 2) * .15; place(v, p, x, z); face(p, -toRoad * 1.7, -.9); p.visible = q < .92 }));
      }
    });

    // ---- On the main road: soldiers riding, a farmer on a donkey, an ox cart ----
    {
      const Q = V(0, 0), TG = V(0, 0), go = [];
      for (let k = 0; k < 2; k++) { const hs = quad(S3, k ? 'horse3' : 'horse'); hs.g.scale.setScalar(.36); const rd = L.person(hs.b, -.04, hs.H + .1, 0, .95, 0x9a2a24, { helmet: 1 }); const e = L.touch(hs.g, 'scene', { say: 'horse', y: 1.3, by: 2.4, r: .5 }); go.push({ o: hs, e, u0: .1 + k * .015, sp: .0045, lane: .22, horse: 1 }) }
      { const dk = L.donkey(S3, 0, 0, .3, false, false), rd = L.person(dk.b, -.05, dk.seat || 1.12, 0, .8, 0x7a5236, { turban: 0xd8c8a8, beard: BEARD }); L.touch(dk.g, 'scene', { say: 'donkey', y: 1.1, by: 2.2, r: .5 }); go.push({ d: dk, u0: .55, sp: -.0018, lane: -.25 }) }
      { const ox = quad(S3, 'ox'); ox.g.scale.setScalar(.3); const cart = new T.Group(); S3.add(cart); add(cart, box0(), wood, -.1, .1, 0, [.5, .1, .32]); const wl = []; for (const q of [-1, 1]) { const w = add(cart, L.G('twcw', () => new T.CylinderGeometry(.12, .12, .03, 14).rotateX(Math.PI / 2)), MCm('wheel', 0x5a3a24), -.1, .12, q * .19); wl.push(w) } add(cart, box0(), wood, .3, .12, 0, [.5, .02, .03]); for (let k = 0; k < 4; k++) add(cart, ball, MCm('sack', 0xd8c8a0), -.22 + (k % 2) * .14, .24, -.07 + Math.floor(k / 2) * .14, [.07, .06, .06]); const dr = L.person(cart, .05, .1, 0, .3, 0x4f6b5a, { turban: 0xe8dcc2, beard: BEARD }); dr.position.y = .12; L.touch(cart, 'scene', { say: 'cart', y: .3, by: .9, r: .45 }); go.push({ o: ox, cart, wl, u0: .32, sp: .0011, lane: .27 }) }
      TICK.push(t => go.forEach(g => { const u = (((g.u0 + t * g.sp) % 1) + 1) % 1; curve.getPointAt(u, Q); curve.getTangentAt(u, TG); const nx = -TG.z, nz = TG.x, x = Q.x + nx * g.lane, z = Q.z + nz * g.lane, ry = g.sp > 0 ? Math.atan2(-TG.z, TG.x) : Math.atan2(TG.z, -TG.x), h = H(x, z) + .02;
        if (g.d) { g.d.g.position.set(x, h, z); g.d.g.rotation.y = ry; donkeyGait(g.d, t, 5); return }
        g.o.g.position.set(x, h, z); g.o.g.rotation.y = ry; const rear = g.e ? L.since(g.e) : 9; gait(g.o, t, g.horse ? 9 : 5, g.horse ? .5 : .35); g.o.b.rotation.z = rear < 1.4 ? .5 * Math.sin(Math.PI * rear / 1.4) : 0;
        if (g.cart) { const bx = x - Math.cos(ry) * .45, bz = z + Math.sin(ry) * .45; g.cart.position.set(bx, H(bx, bz) + .02, bz); g.cart.rotation.y = ry; g.wl.forEach(w => { w.rotation.z = -t * 2 }) } }));
    }

    // ---- The sea: lighthouses at both ends, islands with ferries, a harbour ----
    function lighthouse(side, z) {
      const xs = shoreAt(side, z), x = xs - side * .45; USED.push([x, z, .7]); const v = scene(x, z, 'beacon', 1.6), h0 = H(x, z), rd = MCm('lhred', 0xb83a2a);
      add(v.R, cyl(.36, .42, .22, 14), stone, 0, h0, 0); add(v.R, cyl(.2, .28, 1.45, 14), white, 0, h0 + .2, 0); for (const y of [.55, 1.1]) add(v.R, cyl(.25, .27, .14, 14), rd, 0, h0 + y, 0); add(v.R, cyl(.3, .3, .05, 14), dark, 0, h0 + 1.65, 0); add(v.R, cyl(.13, .13, .24, 10), MCm('lamp', 0xfff2c0, { emissive: 0xffd070, emissiveIntensity: 1.2 }), 0, h0 + 1.7, 0); add(v.R, L.G('twlhr', () => new T.ConeGeometry(.2, .2, 10).translate(0, .1, 0)), rd, 0, h0 + 1.94, 0); add(v.R, box0(), dark, side * .02, h0 + .2, 0, [.02, .24, .1]).position.x = (side > 0 ? -1 : 1) * .27;
      const gl = L.sprite(v.R, 0, h0 + 1.82, 0, 1.2, 1.2, .9, 0xffd890), bm = new T.Group(); bm.position.set(0, h0 + 1.82, 0); v.R.add(bm); const bmM = new T.MeshBasicMaterial({ color: 0xfff0b8, map: BEAMTEX(), transparent: true, opacity: .16, depthWrite: false, blending: T.AdditiveBlending, side: T.DoubleSide, fog: false }); for (const q of [-1, 1]) { const c = new T.Mesh(L.G('twbeam', () => new T.ConeGeometry(.28, 4, 14, 1, true).translate(0, -2, 0)), bmM); c.rotation.z = q * Math.PI / 2; bm.add(c) }
      const kp = man(v, x - side * .1, z + .4, 0x4f6b5a, { turban: 0xe8dcc2, beard: GREY }, 'look'); face(kp, side, 0);
      VG.pop(); TICK.push(t => { bm.rotation.y = t * .7; const f = L.since(v.e); gl.scale.setScalar(1.2 + (f < 1.2 ? 2.4 * Math.sin(Math.PI * f / 1.2) : .15 * Math.sin(t * 3))); bmM.opacity = .1 + (f < 1.2 ? .22 : 0) });
    }
    lighthouse(-1, Z0 - 1.4); lighthouse(1, Z1 + 1.6);
    // ---- Where the journey starts: a ship has come in at the end of the road. Travellers walk down the
    // gangplank and along the pier, up through a gate with a welcome banner, onto the road to the first stop.
    {
      const s0 = curve.getPointAt(0), t0 = curve.getTangentAt(0), ux = -t0.x, uz = -t0.z, ul = Math.hypot(ux, uz) || 1, dx = ux / ul, dz = uz / ul, nx = -dz, nz = dx;
      const at = (a, b) => [s0.x + dx * a + nx * b, s0.z + dz * a + nz * b];
      // How far the land goes before the sea, along the road's line.
      let land = 0; for (let k = 0; k < 40; k++) { const [x, z] = at(k * .1, 0); if (H(x, z) < SEA + .05) { land = k * .1; break } }
      const [cx, cz] = at(land + 1.2, 0), v = scene(cx, cz, 'ship', .6), deckY = SEA + .32, yaw = Math.atan2(dx, dz); USED.push([cx, cz, 2.6]);
      const at2 = (a, b) => { const [x, z] = at(a, b); return [x - v.x, z - v.z] };
      // The pier: planks on posts from the shore out into the sea.
      const PL = 3.1, pier = new T.Group(); { const [x, z] = at2(land + PL / 2 - .35, 0); pier.position.set(x, deckY, z); pier.rotation.y = yaw; v.R.add(pier) }
      add(pier, box0(), wood, 0, -.05, 0, [.85, .06, PL]); for (let k = 0; k < 6; k++) for (const q of [-1, 1]) add(pier, cyl(.04, .045, 1.5, 6), MCm('post', 0x5a3e28), q * .4, -1.45, -PL / 2 + .2 + k * (PL - .4) / 5);
      for (let k = 0; k < 9; k++) add(pier, box0(), MCm('plank', 0x8a6644), 0, .01, -PL / 2 + .17 + k * .34, [.86, .012, .02]);
      for (const [a, b, sx] of [[-.9, .3, 1], [-.7, .32, .8], [.6, -.3, 1]]) add(pier, box0(), MCm('crate', 0x9a7a52), b, 0, a, [.2 * sx, .18 * sx, .2 * sx]);
      add(pier, cyl(.08, .06, .2, 8), clay, -.3, 0, -1.1); add(pier, cyl(.07, .05, .18, 8), clay, -.32, 0, -.9);
      // The ship, tied up alongside, rocking a little: a rounded hull, a deck, a mast and a striped sail.
      const ship = new T.Group(); { const [x, z] = at2(land + 1.8, .95); ship.position.set(x, SEA, z); ship.rotation.y = yaw; v.R.add(ship) }
      const hullG = L.G('twhull', () => { const g = new T.CylinderGeometry(.42, .42, 2.3, 18, 6, false, Math.PI / 2, Math.PI); g.rotateX(Math.PI / 2); g.rotateZ(Math.PI); const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const z = p.getZ(i), q = Math.max(0, Math.abs(z) - .55) / .6; p.setX(i, p.getX(i) * (1 - .8 * q * q)); p.setY(i, p.getY(i) * (1 - .25 * q) + .12 * q * q) } g.computeVertexNormals(); return g });
      const hull = add(ship, hullG, MCm('hull', 0x6a4426), 0, .2, 0); hull.scale.set(1, .9, 1);
      add(ship, box0(), MCm('deck', 0x9a7650), 0, .18, 0, [.7, .04, 1.5]); add(ship, box0(), MCm('hullband', 0x2f4d6a), 0, .14, 0, [.86, .06, 1.62]);
      add(ship, cyl(.035, .045, 1.9, 8), wood, 0, .2, -.1); add(ship, cyl(.02, .02, 1.2, 6), wood, 0, 1.75, -.1).rotation.z = Math.PI / 2;
      const sailM = L.MC('twsail', () => { const c = document.createElement('canvas'); c.width = 64; c.height = 64; const x = c.getContext('2d'); x.fillStyle = '#efe4cc'; x.fillRect(0, 0, 64, 64); x.fillStyle = '#a8433a'; for (const y of [10, 30, 50]) x.fillRect(0, y, 64, 7); const tx = new T.CanvasTexture(c); tx.colorSpace = T.SRGBColorSpace; tx.userData.keep = 1; return new T.MeshStandardMaterial({ map: tx, side: T.DoubleSide, roughness: .9 }) });
      const sailG = L.G('twsailg', () => { const g = new T.PlaneGeometry(1.1, 1.05, 8, 4), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i); p.setZ(i, .16 * (1 - (x / .55) ** 2)) } g.computeVertexNormals(); return g });
      const sail = add(ship, sailG, sailM, 0, 1.2, -.02); sail.castShadow = false; for (const q of [-1, 1]) add(ship, box0(), MCm('hull', 0x6a4426), q * .36, .18, 0, [.07, .16, 1.5]); for (const q of [-1, 1]) { const post = add(ship, L.G('twpost', () => new T.TorusGeometry(.22, .045, 6, 10, Math.PI / 1.6)), MCm('hull', 0x6a4426), 0, .38, q * .82); post.rotation.y = Math.PI / 2; post.rotation.z = q > 0 ? -.4 : Math.PI + .4 }
      const flag = add(ship, L.G('twflag', () => new T.PlaneGeometry(.22, .12).translate(.11, 0, 0)), MCm('flag', 0xc9a227, { side: T.DoubleSide }), 0, 2.05, -.1); flag.castShadow = false;
      for (let k = 0; k < 3; k++) add(ship, box0(), MCm('crate', 0x9a7a52), (k - 1) * .2, .2, .45, [.16, .14, .16]);
      const sailor = man({ R: ship, x: 0, z: 0, say: 'ship' }, 0, -.55, 0x3f5a7a, { turban: 0xe8dcc2, beard: BEARD }, 'wave'); sailor.position.y = .2;
      // The gangplank from the deck down to the pier.
      { const [x, z] = at2(land + 1.75, .52); const gp = add(v.R, box0(), MCm('plank', 0x8a6644), x, deckY - .02, z, [.5, .03, .22]); gp.rotation.y = yaw + Math.PI / 2; gp.rotation.z = .1 }
      // Travellers off the ship: down the plank, along the pier, through the gate and up the road.
      const route = [at(land + 1.75, .95), at(land + 1.75, .2), at(land - .2, 0), at(-.4, 0), ...[0, .018, .036, .055].map(u => { const p = curve.getPointAt(u); return [p.x, p.z] })], segs = []; let tot = 0;
      for (let k = 1; k < route.length; k++) { const l = Math.hypot(route[k][0] - route[k - 1][0], route[k][1] - route[k - 1][1]); segs.push(l); tot += l }
      const walkAt = q => { let d = q * tot; for (let k = 0; k < segs.length; k++) { if (d <= segs[k]) { const f = d / segs[k], a = route[k], b = route[k + 1]; return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, b[0] - a[0], b[1] - a[1], k] } d -= segs[k] } const e = route[route.length - 1]; return [e[0], e[1], 0, -1, segs.length] };
      const trav = [0, 1, 2, 3, 4].map(k => { const p = k === 2 ? woman(v, cx, cz, k, 'walk') : k === 4 ? kid(v, cx, cz, k, 'walk') : male(v, cx, cz, k, 'walk'); if (k === 1) onHead(p, cyl(.12, .1, .1, 8), MCm('bundle', 0xa8844a)); return p });
      v.ticks.push(t => trav.forEach((p, k) => { const q = ((t * .028 + k * .2) % 1), [x, z, ddx, ddz, sg] = walkAt(q), onBoat = sg <= 1, y = sg <= 2 ? deckY + (onBoat ? .06 * Math.sin(t * .9) : 0) - .02 : H(x, z); p.position.set(x - v.x, Math.max(y, sg <= 2 ? deckY - .02 : -9), z - v.z); face(p, ddx, ddz); p.visible = q < .96 && q > .02 }));
      // A dock hand carrying a crate up and down the pier.
      const dh = male(v, cx, cz, 5, 'carry'); onHead(dh, box0(), MCm('crate', 0x9a7a52), .38, [.18, .14, .18]);
      v.ticks.push(t => { const ph = (t * .08) % 2, u = ph < 1 ? ph : 2 - ph, [x, z] = at(land + 1.9 - u * 2.1, -.25); dh.position.set(x - v.x, u > .8 ? H(x, z) : deckY - .02, z - v.z); face(dh, ph < 1 ? -dx : dx, ph < 1 ? -dz : dz) });
      v.ticks.push(t => { ship.rotation.z = .035 * Math.sin(t * .9); ship.rotation.x = .015 * Math.sin(t * .63); ship.position.y = SEA + .03 * Math.sin(t * .9 + 1); flag.rotation.y = .4 * Math.sin(t * 2.3); sailor.rotation.y = Math.PI / 2 + .3 * Math.sin(t * .5) });
      // The gate at the top of the beach: two stone towers, a beam, and a banner that sways in the wind.
      const [gx, gz] = at(-.55, 0), gv = scene(gx, gz, 'welcome', 1.2); USED.push([gx, gz, 1.3]); const gy = H(gx, gz);
      const gate = new T.Group(); gate.position.set(0, gy, 0); gate.rotation.y = yaw; gv.R.add(gate);
      for (const q of [-1, 1]) { add(gate, box0(), stone, q * .72, 0, 0, [.32, 1.45, .32]); add(gate, box0(), stone, q * .72, 1.45, 0, [.4, .1, .4]); for (const c of [-1, 1]) add(gate, box0(), stone, q * .72 + c * .12, 1.55, 0, [.1, .1, .4]) }
      add(gate, box0(), wood, 0, 1.3, 0, [1.8, .1, .12]);
      const BW = 1.3, ban = add(gate, L.G('twbanner', () => { const g = new T.PlaneGeometry(BW, .42, 10, 2); g.translate(0, -.21, 0); return g }), BANNER(X.welcome || 'Welcome'), 0, 1.28, .07); ban.castShadow = false;
      const bp = ban.geometry.attributes.position, b0 = Float32Array.from(bp.array);
      gv.ticks.push(t => { for (let i = 0; i < bp.count; i++) { const x = b0[i * 3], y = b0[i * 3 + 1]; bp.setZ(i, (-y) * .12 * Math.sin(t * 1.7 + x * 2.2)) } bp.needsUpdate = true });
      for (const q of [-1, 1]) { const [x, z] = at(-.55, q * 1.05); palm2(x + nx * q * .1, z + nz * q * .1, .55) }
      // A guard at the gate who greets the travellers.
      const gd = man(gv, gx + nx * .45 - dx * .1, gz + nz * .45 - dz * .1, 0x8a2a2a, { turban: 0xc9a227 }, 'greet'); face(gd, -nx, -nz);
    }

    if (SC) {
      // Islands out at sea, each with its own life: a campfire, fishermen at their nets, people praying, a boat being
      // built, shepherds, a family picnic. Some have a ferry to the mainland. Tap an island to fly down to it.
      const NI = Math.max(4, Math.round(N / 2.5)), ACT = ['camp', 'nets', 'prayer', 'boatyard', 'shepherds', 'picnic'];
      for (let k = 0; k < NI; k++) { const side = k % 2 ? 1 : -1, z = -(k + .5) * len / NI + 1, rx = 2.1 + rnd() * .4, rz = 1.6 + rnd() * .3, ix = side * (edge(z) + 3.4 + rx + rnd()), xs = shoreAt(side, z), top = SEA + .2; ISLE.push({ x: ix, z, rx, rz });
        const base = add(S3, L.G('twisl' + (k % 3), () => L.lumpy(new T.SphereGeometry(1, 24, 14), .12, 1.6, k)), MCm('isand', 0xe6d3a2, { roughness: 1 }), ix, SEA - .3, z, [rx, .5, rz]); base.receiveShadow = true; L.touch(base, 'scene', { say: 'island', y: 1, by: 2.6, r: 2 });
        add(S3, L.G('twisg', () => L.lumpy(new T.SphereGeometry(1, 20, 12), .15, 1.8, 5)), MCm('igrass', 0x7aa84e, { roughness: 1 }), ix, SEA - .05, z, [rx * .7, .26, rz * .7]).receiveShadow = true;
        for (let j = 0; j < 3; j++) { const a = j * 2.1 + k, px = ix + Math.cos(a) * rx * .72, pz = z + Math.sin(a) * rz * .72; L.palm(S3, px, H(px, pz), pz, .22 + rnd() * .06, j % 2 ? 1 : -1) }
        if (k % 3 === 1 && typeof FILMS !== 'undefined') { const hx = ix + side * rx * .35, hz = z - rz * .3, hs = FILMS.house(S3, hx, hz, side > 0 ? Math.PI / 2 : -Math.PI / 2, 0xeadcc0, .3, false); hs.position.y = H(hx, hz) - .02; L.touch(hs, 'house', { y: 1.2, by: 2.4, r: .5 }) }
        const act = ACT[k % ACT.length]; try { if (act === 'nets') { const v = scene(ix - side * rx * .5, z + .2, 'nets'); S.nets(v, -side, ix - side * rx * .93) } else { const v = scene(ix - side * .2, z + .1, act); if (act === 'camp') S.camp(v, true); else S[act](v) } } catch (e) { window.MAP_ERR = String(e && e.stack || e) }
        if (k >= 3) continue;
        const ip = ix - side * (rx - .1), mp = xs + side * .6; for (const [px, l] of [[ip, .7], [mp, .9]]) { add(S3, box0(), wood, px - side * (px === ip ? -.1 : .2), SEA + .08, z, [l, .04, .24]).castShadow = false; for (const q of [-1, 1]) add(S3, cyl(.02, .02, .5, 5), wood, px, SEA - .4, z + q * .12) }
        const bt = SC.boat(S3, true); bt.scale.setScalar(.4); [0, 1].forEach(j => { const [rb, o] = pick(FOLK, k + j); L.person(bt, -.25 + j * .3, .14, j ? .06 : -.06, .78, rb, o) }); const be = L.touch(bt, 'scene', { say: 'ferry', y: .4, by: 1.5, r: .6, on: () => L.burst(S3, bt.position.clone(), 'splash', 10) });
        const A = mp + side * .55, B = ip - side * .45; TICK.push(t => { const C = 24, q = ((t + k * 7) % C) / C, seg = q < .125 ? 0 : q < .5 ? (q - .125) / .375 : q < .625 ? 1 : 1 - (q - .625) / .375, e = seg * seg * (3 - 2 * seg), x = A + (B - A) * e, out = q < .5 ? 1 : -1; bt.position.set(x, SEA - .03 + .02 * Math.sin(t * 1.6 + k), z + .25 * Math.sin(e * Math.PI) * out); bt.rotation.y = (B - A) * out > 0 ? 0 : Math.PI; bt.rotation.z = .03 * Math.sin(t * 1.3 + k) + (L.since(be) < 1.2 ? .2 * Math.sin(L.since(be) * 9) * (1 - L.since(be) / 1.2) : 0) }) }
      // The harbour: a pier with boats tied up, a man fishing off the end, nets drying, baskets of fish.
      const hp = shoreSpot(.9, -len * .45, -len * .3); if (hp) { const [x, z, side, xs] = hp, v = scene(x, z, 'harbour');
        const pe = side * 1.5; add(v.R, box0(), wood, xs + pe / 2 - x, SEA + .1, 0, [Math.abs(pe) + .3, .04, .3]); for (let k = 0; k < 4; k++) for (const q of [-1, 1]) add(v.R, cyl(.02, .02, .55, 5), wood, xs - x + side * (k * .45), SEA - .42, q * .14);
        const bts = [0, 1].map(k => { const b = SC.boat(v.R, k === 0); b.scale.setScalar(.36); b.position.set(xs - x + side * (.5 + k * .55), SEA - .03, (k ? -.38 : .38)); b.rotation.y = side > 0 ? 0 : Math.PI; return b }); v.ticks.push(t => bts.forEach((b, k) => { b.position.y = SEA - .03 + .025 * Math.sin(t * 1.4 + k * 2); b.rotation.z = .04 * Math.sin(t * 1.1 + k) }));
        const fs = man(v, xs + side * 1.35, z, 0x6d5a44, { turban: 0xd8c8a8, beard: BEARD }, 'fish'); fs.position.set(xs - x + side * 1.35, SEA + .12 - .1, 0); face(fs, side, 0);
        for (let k = 0; k < 2; k++) { const nx = x - side * .2, nz = z - .5 + k * .5; for (const q of [-1, 1]) put(v, cyl(.014, .016, .4, 5), wood, nx, nz + q * .22); const nt = put(v, L.G('twnet', () => new T.PlaneGeometry(.44, .3).translate(0, -.15, 0)), MCm('net', 0x6a5a48, { wireframe: true }), nx, nz, .4); nt.rotation.y = Math.PI / 2 }
        for (let k = 0; k < 3; k++) { put(v, cyl(.08, .06, .08, 10), MCm('basket', 0xa8844a), x + side * .25 + k * .05, z + .35 - k * .18); put(v, ball, MCm('fish', 0x9a9aa8, { metalness: .4, roughness: .3 }), x + side * .25 + k * .05, z + .35 - k * .18, .09, [.05, .015, .02]) }
        const hb = male(v, x - side * .3, z + .3, 2, 'carry'); onHead(hb, cyl(.12, .09, .08, 10), MCm('basket', 0xa8844a)); v.ticks.push(t => { const ph = (t * .1) % 2, u = ph < 1 ? ph : 2 - ph, xx = xs - side * .1 - side * u * 1.2; place(v, hb, xx, z + .45); face(hb, -side * (ph < 1 ? 1 : -1), 0) });
      }
    }


    // The living land on the big island too: real bushes, ferns, flowers, stones and field walls between the scenes.
    if (window.MODELS) { const MZ = Z0 - 1, MN = -len + 2; MODELS.dress(S3, Math.round(len * 2.2), () => { for (let k = 0; k < 30; k++) { const z = MN + rnd() * (MZ - MN), e = edge(z), x = (rnd() - .5) * 2 * (e - .6); if (dRoad(x, z) < 1 || dRiver(x, z) < .6 || H(x, z) < SEA + .08 || !isFree(x, z, .25)) continue; return [x, z] } return null }, H, .38) }

    // ---- The forest: its own island out at sea, with tall pines, shade trees and olives, bushes, ferns and rocks,
    // and the wild animals of the hills: a stag and deer, foxes, wolves, a husky and an alpaca, all walking about.
    // Real models first; the shapes made in code only if a model is missing.
    const MD = window.MODELS; if (SC && (!MD || MD.CFG.forest)) try {
      const NI = Math.max(4, Math.round(N / 2.5)), z = -(1 + .5) * len / NI + 1, side = -1, rx = 4.6, rz = 4, ix = side * (edge(z) + 4.4 + rx); ISLE.push({ x: ix, z, rx, rz });
      add(S3, L.G('twforest', () => L.lumpy(new T.SphereGeometry(1, 32, 18), .1, 1.4, 11)), MCm('isand', 0xe6d3a2, { roughness: 1 }), ix, SEA - .3, z, [rx, .5, rz]).receiveShadow = true;
      add(S3, L.G('twforestg', () => L.lumpy(new T.SphereGeometry(1, 28, 14), .12, 1.6, 13)), MCm('fgrass', 0x5d8c3e, { roughness: 1 }), ix, SEA - .05, z, [rx * .82, .28, rz * .82]).receiveShadow = true;
      const v = scene(ix, z, 'forest', .6), inside = q => { for (let k = 0; k < 40; k++) { const a = rnd() * 6.283, r = Math.sqrt(rnd()) * q; const x = ix + Math.cos(a) * rx * r, zz = z + Math.sin(a) * rz * r; if (H(x, zz) > SEA + .05) return [x, zz] } return [ix, z] };
      // Trees: real pines, shade trees and olives up to the setting; the forest keeps its own count.
      const nT = MD ? MD.CFG.ftrees : 14, TK = ['pine', 'tree', 'pine', 'olive'];
      for (let k = 0; k < nT; k++) { const [x, zz] = inside(.72), kind = TK[k % TK.length], hgt = kind === 'pine' ? .95 + rnd() * .4 : kind === 'tree' ? .8 + rnd() * .25 : .6;
        const g = new T.Group(); v.R.add(g); place(v, g, x, zz); const real = MD && MD.prop(g, kind, hgt, { cap: nT }); if (!real) { g.parent.remove(g); const t = L.tree(v.R, x - v.x, zz - v.z, .32, kind === 'olive' ? 0x8a9a5e : 0x4f8a3e); t.position.y = H(x, zz) } }
      for (let k = 0; k < 16; k++) { const [x, zz] = inside(.85), kind = ['bush', 'fern', 'bushf', 'rock', 'plant', 'flowers'][k % 6]; const g = new T.Group(); v.R.add(g); place(v, g, x, zz); if (!(MD && MD.prop(g, kind, null, { cap: 16 }))) v.R.remove(g); else g.scale.multiplyScalar(.45) }
      // The animals: each walks to a free spot, waits a while, then goes on; wolves and foxes sometimes run.
      const WILD = [['stag', 1.7, .32, 'deer'], ['deer', 1.45, .34, 'deer'], ['deer', 1.45, .34, 'deer'], ['fox', .8, .5, 'dog'], ['wolf', 1.15, .55, 'dog'], ['wolf', 1.15, .55, 'dog'], ['husky', .95, .5, 'dog'], ['alpaca', 1.5, .25, null]];
      const herd = []; for (const [k, ln, sp, code] of WILD) { const hd = new T.Group(); v.R.add(hd); hd.scale.setScalar(.3); const [x, zz] = inside(.6); place(v, hd, x, zz);
        let ok = MD && MD.put(hd, k, ln, { force: 1 }); if (!ok && code) { const b = SC.beast(hd, code); b.g.scale.setScalar(code === 'dog' ? 1 : .9); ok = b.g } if (!ok) { v.R.remove(hd); continue }
        L.touch(hd, 'scene', { say: k, y: .3, by: .8, r: .35 }); herd.push({ hd, sp, x, z: zz, tx: x, tz: zz, wait: rnd() * 4, run: 1 }) }
      v.ticks.push((t, dt) => { for (const a of herd) { const dx = a.tx - a.x, dz = a.tz - a.z, d = Math.hypot(dx, dz);
        if (d < .05) { if ((a.wait -= dt) < 0) { const p = inside(.62); a.tx = p[0]; a.tz = p[1]; a.wait = 2 + rnd() * 6; a.run = a.sp > .45 && rnd() < .3 ? 2.6 : 1 } continue }
        const st = Math.min(d, a.sp * a.run * dt); a.x += dx / d * st; a.z += dz / d * st; place(v, a.hd, a.x, a.z); face(a.hd, dx, dz) } });
    } catch (e) { window.MAP_ERR = String(e && e.stack || e) }

    TALKS.forEach((g, i) => { if (i % 6 === 3) g.ret = true });
    // Only the larger shapes (robes, bodies, walls) cast real shadows; small parts would cost a lot on phones for nothing.
    // Far away, the tiny parts (faces, hands, sandals, fruit) are a pixel or two: they are hidden then and come back up close.
    const SV = new T.Vector3(), SQ = new T.Quaternion(), TINY = []; for (const v of VG) { v.R.updateMatrixWorld(true); v.R.traverse(o => { if (!o.isMesh || o.isInstancedMesh) return; if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere(); o.matrixWorld.decompose(SV.set(0, 0, 0), SQ, SV); const sz = o.geometry.boundingSphere.radius * Math.max(SV.x, SV.y, SV.z); if (sz < .13) o.castShadow = false; if (sz < .045) TINY.push(o) }) }
    let far = null;
    // Each scene moves only while you can see it.
    TICK.push((t, dt) => { const c = cam(), f = c.d > 9.5; if (f !== far) { far = f; for (const o of TINY) o.visible = !f } for (const v of VG) { const on = Math.hypot(v.x - c.x, v.z - c.z) < c.r && Math.hypot(v.x - c.px, H(v.x, v.z) - c.py, v.z - c.pz) < 27; if (v.R.visible !== on) v.R.visible = on; if (on) for (const f of v.ticks) f(t, dt) } });
    return { TALKS };
  }
  return { build };
})();
