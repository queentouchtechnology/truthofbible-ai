// Walk with Jesus: the living land around the road. Birds in the sky and in the trees, a fowler's net,
// deer and goats in the woods, a lake with fishing boats (an oasis pond in the desert), camels drinking,
// girls drawing water at the well, cooking smoke, flowers, butterflies, drifting clouds and more houses,
// so the road looks like a real town and countryside seen from above. Plain three.js r158.
'use strict';
const SCENERY = (() => {
  const L = LIFE3D, { M, MT, MC, G, add, ball, box, V, limb, lathe, sprite, rnd, camel, sheep, palm, tree, lumpy, merge } = L;
  const TAU = Math.PI * 2;

  // ---- Where the lake goes: a place well away from the road and the lights. The ground dips under it. ----
  function pickLake(dRoad, stations, desert) {
    const cands = [[-7, -4], [7, -2], [-7, 3], [7.2, -9], [-7.2, -11], [7.4, -16], [-7.4, -20], [8.4, 5]];
    for (const [cx, cz] of cands) {
      const rx = desert ? 1.9 : 3.3, rz = desert ? 1.5 : 2.4;
      let ok = true; for (let k = 0; k < 16 && ok; k++) { const a = k / 16 * TAU, x = cx + Math.cos(a) * (rx + 1), z = cz + Math.sin(a) * (rz + 1); if (dRoad(x, z) < 1.9) ok = false }
      if (ok && stations.every(([a, b]) => Math.hypot(a - cx, b - cz) > rx + 2.4)) return { cx, cz, rx, rz, oasis: desert };
    }
    return null;
  }
  // How far the ground sinks at (x, z) so the water sits in a bowl.
  function dip(lake, x, z) { if (!lake) return 0; const q = Math.hypot((x - lake.cx) / (lake.rx + .9), (z - lake.cz) / (lake.rz + .9)); if (q >= 1) return 0; const k = 1 - q; return 1.3 * k * k * (3 - 2 * k) }

  // ---- Small builders ----
  const BIRD_BODY = () => G('birdbody', () => new T.SphereGeometry(1, 10, 6));
  const WING = () => G('birdwing', () => { const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute([0, 0, 0, .1, 0, .02, .02, 0, .3, 0, 0, 0, .02, 0, .3, -.08, 0, .06], 3)); g.computeVertexNormals(); return g });
  function bird(p, col = 0x2a2420, s = 1) {
    const g = new T.Group(); g.scale.setScalar(s); p.add(g); const m = MC('bird' + col, () => M(col, { roughness: .8, side: T.DoubleSide }));
    add(g, BIRD_BODY(), m, 0, 0, 0, [.11, .04, .04]).castShadow = false; add(g, BIRD_BODY(), m, .1, .02, 0, [.035, .03, .03]).castShadow = false;
    const w = []; for (const q of [-1, 1]) { const pv = new T.Group(); g.add(pv); const wm = new T.Mesh(WING(), m); wm.scale.set(1, 1, q); pv.add(wm); w.push(pv) }
    g.userData.wings = w;
    // A real bird when its model is ready (not the little butterflies); the code-made wings stay hidden.
    if (s >= .75 && window.MODELS) { const c = new T.Color(col), white = c.r > .8 && c.g > .8 && c.b > .8, md = MODELS.swap(g, white ? 'dove' : 'bird', .3, white ? {} : { color: col }); if (md) g.children.forEach(k => { if (k !== md) k.visible = false }) }
    return g;
  }
  const flap = (b, t, sp = 11, amp = .75) => { const [a, c] = b.userData.wings, v = Math.sin(t * sp) * amp; a.rotation.x = -v; c.rotation.x = v };
  // A deer, goat or gazelle: slender body, long legs, a head that dips to graze.
  function beast(p, kind) {
    const col = { deer: 0xa0703f, goat: 0x3a2f28, goat2: 0xe6dccb, gazelle: 0xc99a62, dog: 0xb57a44 }[kind] || 0xa0703f, m = MC('beast' + col, () => MT(col, 'hair', [2, 2], { roughness: .9 })), d = MC('hoof', () => M(0x2a1e18));
    const g = new T.Group(); p.add(g); const b = new T.Group(); g.add(b); const s = kind === 'deer' ? 1 : kind === 'gazelle' ? .85 : kind === 'dog' ? .5 : .7;
    add(b, ball, m, 0, .62 * s, 0, [.42 * s, .2 * s, .17 * s]); if (kind !== 'goat' && kind !== 'goat2') add(b, ball, MC('belly', () => M(0xeadfcf)), .02, .55 * s, 0, [.34 * s, .12 * s, .13 * s]);
    const neck = new T.Group(); neck.position.set(.32 * s, .7 * s, 0); b.add(neck); add(neck, limb([V(0, 0), V(.12 * s, .16 * s), V(.2 * s, .3 * s)], .085 * s, .06 * s, 6), m);
    add(neck, ball, m, .27 * s, .32 * s, 0, [.14 * s, .075 * s, .07 * s]); add(neck, ball, d, .4 * s, .3 * s, 0, [.03 * s, .03 * s, .03 * s]);
    for (const q of [-1, 1]) { add(neck, ball, d, .3 * s, .36 * s, q * .045 * s, [.016, .016, .012]); const e = add(neck, G('ear', () => new T.ConeGeometry(.03, .1, 6)), m, .18 * s, .4 * s, q * .06 * s); e.rotation.x = q * .7;
      if (kind === 'dog') { } else if (kind !== 'deer') { const h = add(neck, limb([V(.2 * s, .38 * s, q * .03), V(.14 * s, .55 * s, q * .05), V(.06 * s, .62 * s, q * .06)], .016, .006, 6), MC('horn', () => M(0x3a3028))); h.castShadow = false }
      else { add(neck, limb([V(.18 * s, .4 * s, q * .04), V(.15 * s, .6 * s, q * .12), V(.08 * s, .75 * s, q * .16)], .014, .007, 6), MC('antler', () => M(0x6a5038))); add(neck, limb([V(.155 * s, .55 * s, q * .1), V(.25 * s, .66 * s, q * .14)], .01, .005, 4), MC('antler', () => M(0x6a5038))) } }
    const tail = add(b, G('tail' + (kind === 'dog'), () => new T.ConeGeometry(.03, kind === 'dog' ? .32 : .1, 6)), m, -.42 * s, .7 * s, 0); tail.rotation.z = kind === 'dog' ? .9 : 2.2;
    const legs = []; for (const [lx, lz, ph] of [[.26, .09, 0], [.26, -.09, 3.14], [-.28, .09, .9], [-.28, -.09, 4.04]]) { const hip = new T.Group(); hip.position.set(lx * s, .6 * s, lz * s); b.add(hip); add(hip, limb([V(0, .05 * s), V(.01, -.28 * s), V(0, -.58 * s)], .045 * s, .02 * s, 6), m); add(hip, ball, d, .01, -.6 * s, 0, [.03, .02, .025]); legs.push({ hip, ph }) }
    if (kind === 'dog') { const hips = new Set(legs.map(l => l.hip)); b.children.forEach(c => { if (!hips.has(c)) c.position.y -= .27 * s }); legs.forEach(l => { l.hip.position.y -= .27 * s; l.hip.scale.y = .55 }); neck.scale.setScalar(1.15) }
    // A real deer, gazelle or dog when its model is ready; the code-made body stays hidden so its neck and legs can still be read.
    const mk = { deer: 'deer', gazelle: 'deer', dog: 'dog', goat: 'goat', goat2: 'goat2' }[kind], md = mk && window.MODELS && MODELS.swap(g, mk, kind === 'dog' ? .62 : kind === 'gazelle' ? .95 : /goat/.test(kind) ? .8 : 1.15); if (md) b.visible = false;
    return { g, b, neck, legs, s, tail };
  }
  // A small fishing boat: wooden hull, ribs, benches; one with a sail.
  function boat(p, sail) {
    const g = new T.Group(); p.add(g); const w = MC('hull', () => MT(0x6a4a30, 'wood', [3, 1], { side: T.DoubleSide })), w2 = MC('hull2', () => MT(0x8a6a44, 'wood', [3, 1]));
    add(g, G('hullg', () => new T.SphereGeometry(1, 24, 10, 0, TAU, Math.PI / 2, Math.PI / 2)), w, 0, .22, 0, [1.05, .34, .36]);
    add(g, G('rim', () => new T.TorusGeometry(1, .03, 6, 30)), w2, 0, .22, 0, [1.05, .36, 1]).rotation.x = Math.PI / 2;
    for (const x of [-.4, .35]) add(g, box, w2, x, .2, 0, [.1, .03, .62]);
    if (sail) { add(g, limb([V(.15, .2, 0), V(.15, 1.9, 0)], .025, .02, 4), w2); const sg = G('sail', () => { const q = new T.BufferGeometry(); q.setAttribute('position', new T.Float32BufferAttribute([.15, .45, 0, .15, 1.85, 0, -.7, .45, 0], 3)); q.setAttribute('uv', new T.Float32BufferAttribute([0, 0, 0, 1, 1, 0], 2)); q.computeVertexNormals(); return q }); add(g, sg, MC('sailm', () => MT(0xf0e6d0, 'cloth', [3, 3], { side: T.DoubleSide })), 0, 0, 0) }
    return g;
  }
  function oar(p) { const o = new T.Group(); p.add(o); add(o, limb([V(0, 0, 0), V(-.25, -.2, .7)], .015, .015, 4), wood()); add(o, box, wood(), -.27, -.22, .74, [.12, .02, .06]); return o }
  const wood = () => MC('oar', () => MT(0x7a5236, 'wood', [1, 2]));
  // A fowler's net strung between two poles, with a couple of birds caught in it.
  function fowlerNet(p, t) {
    const g = new T.Group(); p.add(g); for (const x of [-.9, .9]) add(g, limb([V(x, 0, 0), V(x, 1.7, 0)], .03, .025, 4), wood());
    const pts = []; for (let i = 0; i <= 8; i++) { const x = -.9 + i * .225; pts.push(x, .4, 0, x + .05 * Math.sin(i), 1.6, 0) } for (let j = 0; j <= 5; j++) { const y = .4 + j * .24; pts.push(-.9, y, 0, .9, y - .05 * Math.sin(j * 1.7), 0) }
    const lg = new T.BufferGeometry(); lg.setAttribute('position', new T.Float32BufferAttribute(pts, 3)); g.add(new T.LineSegments(lg, new T.LineBasicMaterial({ color: 0x5a4a38, transparent: true, opacity: .8 })));
    const caught = [bird(g, 0x6a5a48, 1.4), bird(g, 0x8a7a60, 1.3)]; caught[0].position.set(-.3, 1.1, .03); caught[1].position.set(.45, .8, .03);
    let free = -1; const ne = L.touch(g, 'net', { y: 1, by: 2, r: 1, on: e => { if (free < 0) free = e.t0 } });
    t(tt => caught.forEach((b, k) => { if (free >= 0) { const q = L.since({ t0: free }), a = q * .9 + k * 3; b.position.set(Math.cos(a) * 2.2 * Math.min(1, q / 2) + (1 - Math.min(1, q / 2)) * (k ? .45 : -.3), 1 + Math.min(1, q / 2) * 2.6 + .2 * Math.sin(tt + k), Math.sin(a) * 2.2 * Math.min(1, q / 2)); b.rotation.y = -a - Math.PI / 2; b.rotation.z = 0; flap(b, tt + k, 13, .85); return } flap(b, tt + k, 16, .5 * Math.max(0, Math.sin(tt * .9 + k * 2))); b.rotation.z = .2 * Math.sin(tt * 3 + k) }));
    void ne; return g;
  }
  // A hen and her chicks.
  function hen(p, col) { const g = new T.Group(); p.add(g); const b = new T.Group(); g.add(b); const m = MC('hen' + col, () => MT(col, 'thatch', [2, 2], { roughness: .9 })), red = MC('comb', () => M(0xc8302a)), yel = MC('beak', () => M(0xe0a030));
    add(b, ball, m, 0, .2, 0, [.17, .14, .12]); add(b, G('hentail', () => new T.ConeGeometry(.09, .22, 6)), m, -.17, .3, 0).rotation.z = .9;
    const hd = new T.Group(); hd.position.set(.13, .3, 0); b.add(hd); add(hd, ball, m, .02, .04, 0, [.07, .07, .065]); add(hd, box, red, .02, .12, 0, [.07, .04, .015]); add(hd, ball, red, .08, -.01, 0, [.02, .03, .015]); add(hd, G('beakc', () => new T.ConeGeometry(.02, .06, 6).rotateZ(-Math.PI / 2)), yel, .11, .05, 0);
    for (const q of [-1, 1]) { add(hd, ball, MC('eyeb', () => M(0x111111)), .06, .07, q * .04, [.012, .012, .012]); add(b, limb([V(0, .1, q * .05), V(.01, 0, q * .05)], .012, .01, 4), yel) } if (window.MODELS && MODELS.swap(g, 'hen', .42, { color: col })) b.visible = false; return { g, b, hd } } // A real hen when her model is ready.
  function chick(p) { const g = new T.Group(); p.add(g); const b = new T.Group(); g.add(b); const y = MC('chick', () => MT(0xf2d04a, 'thatch', [1, 1], { roughness: 1 })); add(b, ball, y, 0, .06, 0, [.06, .05, .05]); const hd = new T.Group(); hd.position.set(.05, .1, 0); b.add(hd); add(hd, ball, y, 0, 0, 0, [.035, .035, .035]); add(hd, G('cbeak', () => new T.ConeGeometry(.01, .025, 5).rotateZ(-Math.PI / 2)), MC('beak', () => M(0xe0a030)), .04, 0, 0); if (window.MODELS && MODELS.swap(g, 'chick', .17)) b.visible = false; return { g, b, hd } } // A real chick when its model is ready.
  // A silver fish that jumps out of the water and back in.
  function fishLeaper(S, tick) { const f = new T.Group(); S.add(f); f.visible = false; const m = MC('fish', () => M(0xb8c4cc, { metalness: .6, roughness: .3 })); add(f, ball, m, 0, 0, 0, [.16, .05, .035]); add(f, G('ftail', () => new T.ConeGeometry(.05, .09, 4).rotateZ(Math.PI / 2)), m, -.18, 0, 0);
    if (window.MODELS && MODELS.swap(f, 'fish', .38)) f.children.forEach(c => { if (!c.userData.mixer) c.visible = false }); // A real fish when its model is ready.
    let p0 = null, t0 = 0, now = 0; tick(t => { now = t; if (!p0) return; const q = (t - t0) / 1.1; if (q >= 1) { f.visible = false; const e = p0; p0 = null; L.burst(S, e.clone().add(V(.8, 0, 0)), 'splash', 8); return } f.visible = true; f.position.set(p0.x + .8 * q, p0.y + 1.1 * Math.sin(Math.PI * q), p0.z); f.rotation.z = Math.PI / 2 * (1 - 2 * q) * .9 });
    return p => { p0 = p.clone(); t0 = now } }
  let ZT = null; const zzzTex = () => { if (ZT) return ZT; const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'); x.font = 'bold 50px serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineWidth = 6; x.strokeStyle = '#2a3a5a'; x.strokeText('z', 32, 34); x.fillStyle = '#ffffff'; x.fillText('z', 32, 34); ZT = new T.CanvasTexture(c); ZT.userData.keep = 1; return ZT };
  // Flowers and grass: thousands of tiny things, drawn in two calls.
  function meadow(S, ctx, n, fl) {
    const tuft = G('roadtuft', () => { const b = []; for (let i = 0; i < 7; i++) { const c = new T.ConeGeometry(.025, .3 + (i % 3) * .08, 3); c.translate(0, .15, 0); c.rotateZ((i % 2 ? 1 : -1) * (.12 + (i % 3) * .1)); c.rotateY(i * .9); b.push(c) } return merge(b) });
    const im = new T.InstancedMesh(tuft, MC('rtuft' + ctx.desert, () => MT(ctx.desert ? 0xa89060 : 0x5f8a38, 'leaf', [1, 1], { roughness: 1 })), n), q = new T.Object3D(); let k = 0;
    for (let i = 0; i < n * 3 && k < n; i++) { const x = -13 + rnd() * 26, z = 13 - rnd() * 46; if (!ctx.ok(x, z, 1.4)) continue; q.position.set(x, ctx.h(x, z) - .02, z); q.rotation.y = rnd() * 6; q.scale.setScalar(.7 + rnd() * .9); q.updateMatrix(); im.setMatrixAt(k++, q.matrix) } im.count = k; im.receiveShadow = true; S.add(im);
    if (!fl) return; const fg = G('flower', () => new T.SphereGeometry(.05, 6, 4)), fm = new T.InstancedMesh(fg, new T.MeshStandardMaterial({ roughness: .6 }), fl), cols = [0xf2e6f0, 0xe8c23a, 0xd9463a, 0xa070d0, 0xffffff, 0xf2a0b8].map(c => new T.Color(c)); k = 0;
    for (let p = 0; p < 22 && k < fl; p++) { const cx = -12 + rnd() * 24, cz = 12 - rnd() * 44; if (!ctx.ok(cx, cz, 1.8)) continue; const col = cols[p % cols.length]; for (let i = 0; i < fl / 22 && k < fl; i++) { const x = cx + (rnd() - .5) * 2.4, z = cz + (rnd() - .5) * 2.4; if (!ctx.ok(x, z, 1.4)) continue; q.position.set(x, ctx.h(x, z) + .12, z); q.scale.setScalar(.6 + rnd() * .7); q.updateMatrix(); fm.setMatrixAt(k, q.matrix); fm.setColorAt(k++, col) } } fm.count = k; fm.castShadow = false; S.add(fm);
  }

  // ---- Everything, placed around the road ----
  function add2(S, ctx) {
    const { h, ok, tick, time, desert, lake, stations, marks, cam } = ctx, night = time === 'night', heaven = time === 'heaven';
    const at = (o, x, z, dy = 0) => { o.position.set(x, h(x, z) + dy, z); return o };
    const toCam = (x, z) => Math.atan2(-(cam.z - z), cam.x - x);
    const find = (x0, z0, r0, r1, clear = 1.6) => { for (let k = 0; k < 24; k++) { const a = rnd() * TAU, r = r0 + rnd() * (r1 - r0), x = x0 + Math.cos(a) * r, z = z0 + Math.sin(a) * r; if (ok(x, z, clear)) { ctx.take(x, z, clear * .6); return [x, z] } } return null };
    const anywhere = (clear = 2) => { for (let k = 0; k < 40; k++) { const x = -12 + rnd() * 24, z = 11 - rnd() * 42; if (ok(x, z, clear)) { ctx.take(x, z, clear * .8); return [x, z] } } return null };

    meadow(S, ctx, heaven ? 160 : night ? 260 : 420, heaven || night || desert ? (heaven ? 300 : 0) : 340);

    // Clouds drifting slowly across the sky.
    if (!night) { const cm = MC('cloud', () => new T.MeshStandardMaterial({ color: 0xffffff, roughness: 1, emissive: 0xffffff, emissiveIntensity: .35, transparent: true, opacity: .92 })); for (let i = 0; i < 6; i++) { const g = new T.Group(); S.add(g); for (let j = 0; j < 5; j++) add(g, G('cloudp' + (j % 2), () => lumpy(new T.SphereGeometry(1, 14, 10), .2, 1.3, j)), cm, (j - 2) * 1.1, (j % 2) * .45, (rnd() - .5) * .8, [1.3 + rnd() * .5, .8 + rnd() * .3, 1]).castShadow = false; const y = 17 + rnd() * 4, z0 = -44 - rnd() * 14, x0 = -24 + i * 9; g.position.set(x0, y, z0); g.scale.setScalar(1.2 + rnd()); tick(t => { g.position.x = ((x0 + t * .25 + 30) % 60) - 30 }) } }

    // Flocks wheeling in the sky (by day), each bird flapping, gliding and catching up.
    if (!night) for (let f = 0; f < (heaven ? 1 : 3); f++) { const n = 5 + f * 2, cx = -4 + f * 4, cz = -8 - f * 7, r = 5 + f * 1.8, y0 = 6.5 + f * 1.2, sp = .16 + f * .03, dir = f % 2 ? 1 : -1; for (let i = 0; i < n; i++) { const b = bird(S, f === 2 ? 0xf2f0ea : 0x3a3028, 1.5), row = Math.ceil(i / 2), side = i % 2 ? 1 : -1; tick(t => { const a = t * sp * dir - row * .07 * dir, rr = r + side * row * .38; b.position.set(cx + Math.cos(a) * rr, y0 + .25 * Math.sin(t * .6 + i) + row * .05, cz + Math.sin(a) * rr); b.rotation.y = Math.atan2(-Math.cos(a) * dir, -Math.sin(a) * dir) + (dir > 0 ? Math.PI : 0); const glide = Math.sin(t * .8 + i) > .3; flap(b, t + i * .3, glide ? 0 : 11, glide ? 0 : .8); if (glide) { b.userData.wings[0].rotation.x = -.15; b.userData.wings[1].rotation.x = .15 } }) } }

    // The lake (or an oasis pool in the desert): water, reeds, a boat or two, fishermen, drying nets, ducks.
    if (lake) {
      const { cx, cz, rx, rz, oasis } = lake; let wy = 1e9; for (let k = 0; k < 24; k++) { const a = k / 24 * TAU; wy = Math.min(wy, h(cx + Math.cos(a) * (rx + .2), cz + Math.sin(a) * (rz + .2))) } wy -= .12;
      const wg = new T.CircleGeometry(1, 48); wg.rotateX(-Math.PI / 2); const leap = fishLeaper(S, tick); const water = add(S, wg, new T.MeshStandardMaterial({ color: oasis ? 0x2f8aa0 : 0x2a6f9a, roughness: .05, metalness: .3, envMapIntensity: 1.7, transparent: true, opacity: .93 }), cx, wy, cz, [rx + .25, 1, rz + .25]); water.castShadow = false; water.receiveShadow = true; L.touch(water, 'water', { y: 0, by: .5, r: 2.5, on: (e, pt) => { const p = pt ? pt.clone() : water.position.clone(); p.y = wy + .03; L.burst(S, p, 'ring'); setTimeout(() => L.burst(S, p, 'ring'), 260); L.burst(S, p, 'splash', 10); leap(p) } });
      const glint = []; for (let i = 0; i < 9; i++) { const a = rnd() * TAU, r = rnd() * .8; glint.push(sprite(S, cx + Math.cos(a) * rx * r, wy + .03, cz + Math.sin(a) * rz * r, .5, .12, 0, 0xffffff)) } tick(t => glint.forEach((s, i) => { s.material.opacity = night ? 0 : .5 * Math.max(0, Math.sin(t * 1.3 + i * 2.1)) }));
      const reed = MC('reed', () => M(0x6f8a3e, { roughness: 1 })); for (let i = 0; i < (oasis ? 18 : 34); i++) { const a = rnd() * TAU, x = cx + Math.cos(a) * (rx + .15 + rnd() * .3), z = cz + Math.sin(a) * (rz + .15 + rnd() * .3); add(S, G('reed', () => new T.ConeGeometry(.03, .9, 4)), reed, x, h(x, z) + .4, z).rotation.set((rnd() - .5) * .3, 0, (rnd() - .5) * .3) }
      if (oasis) { for (let i = 0; i < 5; i++) { const a = i / 5 * TAU + .3, x = cx + Math.cos(a) * (rx + 1), z = cz + Math.sin(a) * (rz + 1); palm(S, x, h(x, z), z, .75 + rnd() * .2, rnd() > .5 ? 1 : -1) } }
      else {
        // A rowing boat going round, and a sailing boat with a man casting his net.
        for (let k = 0; k < 2; k++) { const bt = boat(S, k === 1), rower = L.person(bt, k ? .35 : -.05, .14, 0, .78, k ? 0x7a6a52 : 0x5a6a7a, { turban: 0xd8c8a8, beard: MC('bd', () => MT(0x2a1c17, 'hair', [2, 2])) }); rower.rotation.y = k ? Math.PI : 0; L.doing(rower, k ? 'cast' : 'row'); const oars = k ? [] : [oar(bt), oar(bt)]; const be = L.touch(bt, 'boat', { y: .4, by: 1.5, r: .9, on: () => { L.burst(S, bt.position.clone().setY(wy + .1), 'splash', 14); L.wave(rower) } }); oars.forEach((o, j) => { o.position.set(-.05, .35, j ? .25 : -.25); o.scale.z = j ? 1 : -1 });
          if (k === 0) { const mate = L.person(bt, -.6, .14, 0, .74, 0x8a6a4a, { turban: 0xe8dcc2 }); mate.rotation.y = 0; L.doing(mate, 'listen') }
          tick(t => { const a = t * (k ? .05 : .09) + k * 3, x = cx + Math.cos(a) * rx * (k ? .45 : .6), z = cz + Math.sin(a) * rz * (k ? .45 : .6); bt.position.set(x, wy - .1 + .03 * Math.sin(t * 1.6 + k), z); bt.rotation.y = Math.atan2(-Math.cos(a), -Math.sin(a)) + Math.PI; const qb = L.since(be); bt.rotation.z = .04 * Math.sin(t * 1.3 + k) + (qb < 1.6 ? .22 * Math.sin(qb * 9) * (1 - qb / 1.6) : 0); oars.forEach((o, j) => { o.rotation.y = .5 * Math.sin(t * 2.4); o.rotation.x = .15 * Math.cos(t * 2.4) }) }) }
        // A man fishing from the shore with a rod, and nets drying on poles.
        const sa = Math.atan2(cam.z - cz, cam.x - cx) + .9, fx = cx + Math.cos(sa) * (rx + .55), fz = cz + Math.sin(sa) * (rz + .55), fisher = at(L.person(S, 0, 0, 0, .9, 0x6d5a44, { turban: 0xb9a88a, beard: MC('bd', () => MT(0x2a1c17, 'hair', [2, 2])) }), fx, fz); fisher.rotation.y = Math.atan2(-(cz - fz), cx - fx); L.doing(fisher, 'fish'); const fe = fisher.userData.tk; fe.kind = 'fisher';
        const rod = new T.Group(); rod.position.set(fx, fisher.position.y + .9, fz); rod.rotation.y = fisher.rotation.y; S.add(rod); add(rod, limb([V(.3, 0, 0), V(1.2, .55, 0), V(2, .7, 0)], .015, .006, 8), wood()); const line = add(rod, new T.CylinderGeometry(.003, .003, 1, 3), MC('line', () => new T.MeshBasicMaterial({ color: 0xe8e0d0 })), 2, .2, 0, [1, 1.05, 1]); line.castShadow = false;
        fe.on = () => setTimeout(() => leap(rod.localToWorld(V(2, 0, 0)).setY(wy + .02).sub(V(.8, 0, 0))), 350); tick(t => { const q = L.since(fe); rod.rotation.z = .04 * Math.sin(t * .9) + (Math.sin(t * .23) > .92 ? .12 : 0) + (q < 1.4 ? .35 * Math.sin(Math.PI * q / 1.4) : 0) });
        const nx = cx + Math.cos(sa - .7) * (rx + 1.1), nz = cz + Math.sin(sa - .7) * (rz + 1.1); if (ok(nx, nz, 1.2)) { const ng = at(new T.Group(), nx, nz); S.add(ng); ng.rotation.y = toCam(nx, nz) + Math.PI / 2; for (const x of [-.7, .7]) add(ng, limb([V(x, 0, 0), V(x, 1.1, 0)], .025, .02, 4), wood()); const np = []; for (let i = 0; i <= 10; i++) { const x = -.7 + i * .14, sag = .25 * Math.sin(i / 10 * Math.PI); np.push(x, 1.05 - sag, 0, x, .35 - sag * .4, 0) } for (let j = 0; j < 4; j++) { const y = .45 + j * .17; for (let i = 0; i < 10; i++) { const x0 = -.7 + i * .14, s0 = .25 * Math.sin(i / 10 * Math.PI) * (1 - j * .2), s1 = .25 * Math.sin((i + 1) / 10 * Math.PI) * (1 - j * .2); np.push(x0, y + .55 - s0, 0, x0 + .14, y + .55 - s1, 0) } } const lg = new T.BufferGeometry(); lg.setAttribute('position', new T.Float32BufferAttribute(np, 3)); ng.add(new T.LineSegments(lg, new T.LineBasicMaterial({ color: 0x4a3c2c }))) }
        // Ducks paddling near the reeds.
        for (let i = 0; i < 4; i++) { const d = new T.Group(); S.add(d); add(d, ball, MC('duck', () => M(0x8a7050)), 0, 0, 0, [.12, .06, .07]); add(d, ball, MC('duckh', () => M(0x2f5a3a)), .1, .07, 0, [.045, .045, .045]); add(d, G('dbeak', () => new T.ConeGeometry(.015, .05, 5).rotateZ(-Math.PI / 2)), MC('beak', () => M(0xe0a030)), .16, .07, 0); const de = L.touch(d, 'duck', { y: .05, by: .45, r: .35, on: () => L.burst(S, d.position.clone(), 'splash', 8) }); tick(t => { const a = -t * .12 + i * .45, x = cx + Math.cos(a) * rx * .85, z = cz + Math.sin(a) * rz * .85; const qd = L.since(de); d.position.set(x + .1 * Math.sin(t + i), wy + .03 + (qd < 1.2 ? .12 * Math.abs(Math.sin(qd * 10)) * (1 - qd / 1.2) : 0), z); d.rotation.y = Math.atan2(Math.cos(a), Math.sin(a)) + (qd < 1.2 ? qd * 6 : 0) }) }
      }
      // Camels drinking at the water's edge, heads going down and up.
      const ca = Math.atan2(cam.z - cz, cam.x - cx) - .8; for (let k = 0; k < (oasis ? 3 : 2); k++) { const a = ca + k * .5, x = cx + Math.cos(a) * (rx + .9), z = cz + Math.sin(a) * (rz + .9); const c = camel(S, 0, 0, .55, [0xd6a873, 0xc79361, 0xe0ba8b][k], { c1: [0x7c1728, 0x34246b, 0x0d4c52][k], c2: 0xd98a2b, none: 1 }, -1, 0); at(c.g, x, z); c.g.rotation.y = Math.atan2(-(cz - z), cx - x); const ce = L.touch(c.g, 'camel', { y: 2.2, by: 3.6, r: 1.1 }); tick(t => { const d = .5 + .5 * Math.sin(t * .5 + k * 2), q = L.since(ce), up = q < 2.6 ? Math.sin(Math.PI * Math.min(1, q / 2.6)) : 0; c.neck.rotation.z = (-1.1 * d + .15) * (1 - up) + .35 * up }) }
    }

    // A grove at the edge: deer and goats wandering between the trees, grazing, now and then trotting.
    if (!heaven) { const g0 = anywhere(3.2); if (g0) { const [gx, gz] = g0; for (let i = 0; i < 6; i++) { const p = find(gx, gz, .5, 3.2, 1.2); if (p) (desert ? palm(S, p[0], h(p[0], p[1]), p[1], .6 + rnd() * .3, 1) : tree(S, p[0], p[1], .9 + rnd() * .5, [0x4f8a3e, 0x3f7a3a, 0x8a9a5e][i % 3])).position.y = h(p[0], p[1]) }
      const kinds = desert ? ['gazelle', 'gazelle', 'goat'] : ['deer', 'deer', 'goat', 'goat2']; kinds.forEach((kd, i) => { const bst = beast(S, kd); let p = find(gx, gz, .5, 3, 1) || [gx, gz], tgt = p.slice(), wait = rnd() * 4, moving = false, sp = kd === 'deer' || kd === 'gazelle' ? .6 : .35; at(bst.g, p[0], p[1]); let last = 0, seen = -99, flee = 0; const shy = kd === 'deer' || kd === 'gazelle', be = L.touch(bst.g, kd === 'goat2' ? 'goat' : kd, { y: .7 * bst.s, by: 1.3 * bst.s, r: .6 });
        tick(t => { const dt = Math.min(.05, t - last); last = t; if (be.t0 !== seen) { seen = be.t0; if (shy) { const q = find(gx, gz, 2.5, 4.5, 1); if (q) { tgt = q; moving = true; flee = 2.5 } } } flee = Math.max(0, flee - dt); const qg = L.since(be); bst.b.position.y = !shy && qg < 1.4 ? .18 * Math.abs(Math.sin(qg * 8)) * (1 - qg / 1.4) : 0; if (moving) { const dx = tgt[0] - p[0], dz = tgt[1] - p[1], dd = Math.hypot(dx, dz); if (dd < .05) { moving = false; wait = 2 + rnd() * 5 } else { const st = Math.min(dd, sp * dt * (flee > 0 ? 4 : dd > 1.5 ? 2 : 1)); p[0] += dx / dd * st; p[1] += dz / dd * st; bst.g.rotation.y = Math.atan2(-dz, dx) } } else if ((wait -= dt) <= 0) { const q = find(gx, gz, .3, 3.4, 1); if (q) { tgt = q; moving = true } else wait = 2 }
          at(bst.g, p[0], p[1]); const f = t * (moving ? (flee > 0 ? 18 : 9) : 0); bst.legs.forEach(l => { l.hip.rotation.z = moving ? .45 * Math.sin(f + l.ph) : 0 }); bst.neck.rotation.z = moving ? 0 : -.85 - .1 * Math.sin(t * 2 + i) }) });
      // Birds perched in the grove's trees, hopping now and then, and a fowler's net beside it.
      for (let i = 0; i < 5; i++) { const p = find(gx, gz, .5, 2.6, .9); if (!p) continue; const b = bird(S, [0x8a5a3a, 0x3a3a48, 0xc8a040][i % 3], 1.1), y0 = h(p[0], p[1]) + 1.9 + rnd() * .3; b.position.set(p[0], y0, p[1]); const pe = L.touch(b, 'bird', { y: 0, by: .35, r: .35 }); tick(t => { const qf = L.since(pe); if (qf < 4.5) { const a = qf * 2.2 + i; b.position.set(p[0] + Math.cos(a) * 1.3 * Math.sin(Math.PI * qf / 4.5), y0 + 1.6 * Math.sin(Math.PI * qf / 4.5), p[1] + Math.sin(a) * 1.3 * Math.sin(Math.PI * qf / 4.5)); b.rotation.y = -a - Math.PI / 2; flap(b, t, 16, .9); return } b.position.set(p[0], y0, p[1]); const hop = Math.max(0, Math.sin(t * 1.7 + i * 1.3)); b.position.y = y0 + (hop > .97 ? .08 : 0); b.rotation.y = Math.floor(t * .4 + i) * 1.3; flap(b, t, hop > .97 ? 18 : 0, .5) }) }
      if (!night) { const p = find(gx, gz, 2.4, 4.2, 1.4); if (p) { const net = at(fowlerNet(S, tick), p[0], p[1]); net.rotation.y = toCam(p[0], p[1]) + Math.PI / 2; const fw = at(L.person(S, 0, 0, 0, .88, 0x6a5a40, { turban: 0xc8b890, beard: MC('bd', () => MT(0x2a1c17, 'hair', [2, 2])) }), p[0] + .9, p[1] + .5); fw.rotation.y = toCam(p[0], p[1]) + .8; L.doing(fw, 'look') } } } }

    // The well: girls drawing water, one walking home with the jar on her head.
    if (!heaven) { const w0 = stations.map(([x, z], i) => marks[i] === 'village' || marks[i] === 'house' ? [x, z] : null).filter(Boolean)[0] || [0, -6], p = find(w0[0], w0[1], 3, 6, 1.8); if (p) {
      const [wx, wz] = p, wl = at(FILMS.prop(S, ['well', 0, 0]), wx, wz); wl.rotation.y = toCam(wx, wz); const frame = new T.Group(); wl.add(frame); for (const q of [-1, 1]) add(frame, limb([V(q * .6, .6, 0), V(q * .6, 1.5, 0)], .03, .03, 4), wood()); add(frame, limb([V(-.65, 1.45, 0), V(.65, 1.45, 0)], .035, .035, 4), wood()); const rope = add(frame, new T.CylinderGeometry(.008, .008, 1, 3), MC('rope', () => M(0xb09870)), 0, 1, 0, [1, .9, 1]); rope.castShadow = false;
      const g1 = L.person(wl, .2, 0, .75, .82, 0xb0705a, { veil: 0xe8d8b8 }); g1.rotation.y = Math.PI / 2; L.doing(g1, 'draw'); FILMS.prop(wl, ['jar', .55, .85, 0, .9]);
      const g2 = L.person(wl, -.75, 0, .5, .8, 0x6a7a9a, { veil: 0xd8c8a8 }); g2.rotation.y = .2; L.doing(g2, 'listen'); L.touch(wl, 'well', { y: .6, by: 1.8, r: .8, on: () => { L.burst(S, wl.localToWorld(V(0, .9, 0)), 'splash', 12); L.wave(g1); L.wave(g2) } });
      const home = find(wx, wz, 2.4, 4.4, 1.4); if (home && !night) { const walker = L.person(S, 0, 0, 0, .82, 0x9a5a6a, { veil: 0xe8dcc0 }); L.doing(walker, 'carry'); const jar = FILMS.prop(L.headOf(walker), ['jar', -.03, 0, .3, .9]); void jar; let last = 0, u = 0, dir = 1, pause = 0; tick(t => { const dt = Math.min(.05, t - last); last = t; if (pause > 0) { pause -= dt; L.doing(walker, 'listen') } else { L.doing(walker, 'carry'); u += dir * dt * .12; if (u >= 1 || u <= 0) { u = Math.max(0, Math.min(1, u)); dir *= -1; pause = 2.5 } } const x = wx + (home[0] - wx) * (.25 + .75 * u), z = wz + (home[1] - wz) * (.25 + .75 * u); at(walker, x, z); walker.rotation.y = Math.atan2(-(home[1] - wz) * dir, (home[0] - wx) * dir) }) } } }

    // More houses around the towns, so a village or Jerusalem reads as a town from above, with smoke from a cooking fire.
    if (!heaven) stations.forEach(([sx, sz], i) => { const m = marks[i]; if (!['village', 'temple', 'gate', 'palace', 'house'].includes(m)) return; const n = m === 'house' ? 1 : m === 'village' ? 2 : 3; for (let k = 0; k < n; k++) { const p = find(sx, sz, 4.4, 7.5, 2.2); if (!p) continue; const hs = FILMS.house(S, p[0], p[1], toCam(p[0], p[1]) + Math.PI / 2 + (rnd() - .5) * .5, [0xeadcc0, 0xe2d1b0, 0xd9c6a2, 0xf0e6d2][k % 4], .75 + rnd() * .35, night); hs.position.y = h(p[0], p[1]); roofKid(hs); if (k === 0 && rnd() > .3) { const fx = p[0] + 1.1, fz = p[1] + .8; if (ok(fx, fz, 1)) { const fr = at(FILMS.prop(S, ['fire', 0, 0, 0, .7]), fx, fz); L.touch(fr, 'fire', { y: .2, by: 1, r: .45, on: () => L.burst(S, fr.position.clone().add(V(0, .3, 0)), 'spark', 18) }); const puffs = [0, 1, 2, 3, 4].map(() => sprite(S, fx, 0, fz, .5, .5, 0, 0xd8d4cc)); const y0 = h(fx, fz); tick(t => puffs.forEach((s, j) => { const q = (t * .18 + j / 5) % 1; s.position.set(fx + .3 * q + .08 * Math.sin(t + j), y0 + .5 + q * 2.6, fz - .2 * q); s.scale.setScalar(.35 + q * 1.1); s.material.opacity = .28 * (1 - q) })) ; puffs.forEach(s => { s.material.blending = T.NormalBlending }) } } } });

    // Sheep grazing on the open grass, moving slowly, a shepherd boy watching.
    if (!heaven && !desert) { const p0 = anywhere(2.6); if (p0) { const flock = []; for (let i = 0; i < 6; i++) { const p = find(p0[0], p0[1], .2, 1.8, 1) || p0, s = at(sheep(S, 0, 0, rnd() * 6, .8), p[0], p[1]); flock.push([s, p, rnd() * 6]) } tick(t => flock.forEach(([s, p, ph], i) => { const a = t * .05 + ph, x = p[0] + .4 * Math.cos(a), z = p[1] + .4 * Math.sin(a); at(s, x, z); s.rotation.y = -a + Math.PI })); const sb = at(L.person(S, 0, 0, 0, .66, 0x9a7a5a, { turban: 0xe8dcc2, staff: 1 }), p0[0] + 1.6, p0[1] + .6); sb.rotation.y = toCam(p0[0], p0[1]); L.doing(sb, 'look') } }

    // The living land: real bushes, ferns, flowers and stones everywhere off the road, and field walls of piled stones;
    // stones and tough plants in the desert (nature kit, CC0).
    if (!heaven && window.MODELS) MODELS.dress(S, desert ? 40 : 64, () => anywhere(.6), h, 1, desert);
    // Butterflies over the flowers by day.
    cute(S, ctx, { at, toCam, find, anywhere, night, heaven, desert });
    if (!night && !desert) for (let i = 0; i < 6; i++) { const p = anywhere(1.4); if (!p) continue; const b = bird(S, [0xf2c23a, 0xffffff, 0xe0784a][i % 3], .6), y0 = h(p[0], p[1]) + .45, bf = L.touch(b, 'butterfly', { y: 0, by: .3, r: .3 }); tick(t => { const qb = L.since(bf), w = qb < 3 ? 1 + 2.5 * Math.sin(Math.PI * qb / 3) : 1; b.position.set(p[0] + .5 * w * Math.sin(t * .7 * w + i), y0 + .15 * Math.sin(t * 2.3 + i) + (w - 1) * .4, p[1] + .5 * w * Math.cos(t * .5 * w + i * 2)); b.rotation.y = t * .7 + i; flap(b, t, 22, 1) }) }
  }
  // A child pops up on a flat roof and waves when you touch a house.
  function roofKid(hs) { let kid = null, top = 0, cx = 0, cz = 0; const e = L.touch(hs, 'house', { y: 1.1, by: 2.4, r: 1.3, on: () => { if (!kid) { const bx = new T.Box3().setFromObject(hs); top = bx.max.y; cx = (bx.min.x + bx.max.x) / 2; cz = (bx.min.z + bx.max.z) / 2; kid = L.person(hs.parent, cx, top - .7, cz, .5, [0x9a6a4a, 0x6a7a9a, 0xb0705a][(e.n + 1) % 3], { turban: 0xe8dcc2 }); kid.userData.tk.kind = 'child'; kid.rotation.y = Math.atan2(-(CAMV().z - cz), CAMV().x - cx); kid.visible = false; ROOF.push([kid, e, () => top]) } kid.visible = true; L.wave(kid) } }); return e }
  const ROOF = []; let CAMREF = null; const CAMV = () => CAMREF || V(0, 8, 22);
  function roofTick() { for (const [kid, e, top] of ROOF) { const q = L.since(e); if (q > 3.6) { kid.visible = false; continue } kid.visible = true; const u = Math.min(1, q / .35) * Math.min(1, (3.6 - q) / .35); kid.position.y = top() - .72 + .5 * u } }
  // Little everyday joys between the houses: a hen and her chicks, a boy and his dog, a ball game, a grandfather's story, a nap, doves, a donkey.
  function cute(S, ctx, u) {
    const { h, tick, stations, marks, cam } = ctx, { at, toCam, find, night, heaven } = u; CAMREF = cam; if (heaven) return; tick(roofTick);
    const towns = stations.filter((_, i) => ['village', 'house', 'temple', 'gate', 'palace', 'well', 'desk'].includes(marks[i])), all = towns.length ? towns : stations;
    let ti = 0; const spot = (r0, r1, c) => { for (let k = 0; k < all.length * 2; k++) { const s0 = all[ti++ % all.length], p = find(s0[0], s0[1], r0, r1, c); if (p) return p } return u.anywhere(c) };
    const fig = (role, x, z, rot, pose) => { const g = new T.Group(); g.position.set(x, h(x, z), z); S.add(g); return FILMS.castIn(g, [role, 0, 0, rot, pose || 'stand', 0], { cast: [] }) };
    const walkLegs = (bst, on, sp, t) => bst.legs.forEach(l => { l.hip.rotation.z = on ? .5 * Math.sin(t * sp + l.ph) : 0 });
    // A hen pecking with her chicks behind her.
    if (!night) { const c = spot(2.4, 4.6, 1.6); if (c) { const hn = hen(S, rnd() > .5 ? 0xb5703a : 0xf0e6d6), ch = [0, 1, 2, 3].map(() => chick(S)), he = L.touch(hn.g, 'hen', { y: .25, by: .7, r: .45, on: () => L.burst(S, hn.g.position.clone().add(V(0, .3, 0)), 'feather', 8) }); ch.forEach(k => L.touch(k.g, 'hen', { y: .08, by: .45, r: .25, on: () => L.poke(he) }));
      tick(t => { const q = L.since(he), sc = q < 2.5 ? Math.sin(Math.PI * q / 2.5) : 0, a = t * .22; const pos = (aa, r) => [c[0] + Math.cos(aa) * r, c[1] + Math.sin(aa) * r]; let [x, z] = pos(a, .8); at(hn.g, x, z); hn.g.rotation.y = -a - Math.PI / 2; hn.b.position.y = q < 1.2 ? .2 * Math.abs(Math.sin(q * 9)) * (1 - q / 1.2) : 0; const pk = Math.max(0, Math.sin(t * 3.1)); hn.hd.rotation.z = -1 * (pk > .8 ? 1 : 0);
        ch.forEach((k, j) => { const aa = a - .32 * (j + 1) + sc * (j % 2 ? .6 : -.6), r = .8 + (j % 2 ? .12 : -.1) + sc * 1.1; [x, z] = pos(aa, r); at(k.g, x, z); k.g.rotation.y = -aa - Math.PI / 2; k.hd.rotation.z = Math.sin(t * 5 + j * 2) > .7 ? -.8 : 0; k.b.position.y = sc ? .05 * Math.abs(Math.sin(t * 16 + j)) : 0 }) }) } }
    // A boy throws a stick; his dog runs for it, brings it back and wags its tail.
    if (!night) { const c = spot(3, 5.4, 2.4); if (c) { const by = fig('boy', c[0], c[1], toCam(c[0], c[1]) + .9), dg = beast(S, 'dog'), stick = add(S, G('stick', () => new T.CylinderGeometry(.015, .015, .4, 5).rotateZ(Math.PI / 2)), wood(), 0, 0, 0), de = L.touch(dg.g, 'dog', { y: .35, by: .8, r: .45 }), home = [c[0] + .5, c[1] + .35]; let ang = rnd() * 6;
      tick(t => { const T7 = 7, k = Math.floor(t / T7), uu = t % T7, a0 = ang + k * 1.4, Q = [c[0] + Math.cos(a0) * 2, c[1] + Math.sin(a0) * 2], lerp2 = (A, B, q) => [A[0] + (B[0] - A[0]) * q, A[1] + (B[1] - A[1]) * q]; let dp = home, run = false, fwd = null, sp2 = null;
        if (uu < .5) { sp2 = [c[0] + .2, h(c[0], c[1]) + .75, c[1]]; L.doing(by, 'greet') } else if (uu < 1.4) { const q = (uu - .5) / .9, xz = lerp2(c, Q, q); sp2 = [xz[0], h(xz[0], xz[1]) + .6 + 1.3 * Math.sin(Math.PI * q) * (1 - q * .4), xz[1]]; L.doing(by, 'look') }
        if (uu > .3 && uu < 2.4) { const q = Math.min(1, (uu - .3) / 2); dp = lerp2(home, Q, q * q * (3 - 2 * q)); run = q < 1; fwd = [Q[0] - home[0], Q[1] - home[1]] } else if (uu >= 2.4 && uu < 2.7) { dp = Q } else if (uu >= 2.7 && uu < 4.7) { const q = (uu - 2.7) / 2; dp = lerp2(Q, home, q * q * (3 - 2 * q)); run = true; fwd = [home[0] - Q[0], home[1] - Q[1]] }
        if (uu >= 1.4 && uu < 2.55) sp2 = [Q[0], h(Q[0], Q[1]) + .03, Q[1]];
        at(dg.g, dp[0], dp[1]); if (fwd) dg.g.rotation.y = Math.atan2(-fwd[1], fwd[0]); else dg.g.rotation.y = Math.atan2(-(c[1] - home[1]), c[0] - home[0]);
        if (uu >= 2.55 && uu < 4.7) { const m = dg.neck.localToWorld(V(.32 * dg.s, .32 * dg.s, 0)); sp2 = [m.x, m.y, m.z] } else if (uu >= 4.7) { sp2 = [c[0] + .25, h(c[0], c[1]) + .03, c[1] + .2]; L.doing(by, 'praise') }
        if (sp2) stick.position.set(sp2[0], sp2[1], sp2[2]); stick.rotation.y = t * (uu > .5 && uu < 1.4 ? 9 : 0);
        const q = L.since(de); walkLegs(dg, run, 16, t); dg.b.position.y = (run ? .04 * Math.abs(Math.sin(t * 16)) : 0) + (q < 1.4 ? .2 * Math.abs(Math.sin(q * 8)) * (1 - q / 1.4) : 0); dg.tail.rotation.x = Math.sin(t * (uu > 4.7 || q < 2 ? 22 : 6)) * .6; dg.neck.rotation.z = uu >= 2.4 && uu < 2.7 ? -.7 : 0 }) } }
    // Two children tossing a ball.
    if (!night) { const c = spot(2.6, 4.8, 2); if (c) { const yw = toCam(c[0], c[1]) + Math.PI / 2, dx = Math.cos(yw) * .85, dz = -Math.sin(yw) * .85, A = [c[0] - dx, c[1] - dz], B = [c[0] + dx, c[1] + dz], ka = fig('boy', A[0], A[1], yw), kb = fig('child', B[0], B[1], yw + Math.PI), bl = add(S, ball, MC('ballm', () => MT(0xb8502a, 'cloth', [2, 2], { roughness: .7 })), 0, 0, 0, [.08, .08, .08]), anc = at(new T.Group(), c[0], c[1]); S.add(anc); let big = -99, seen = -99; const be = L.touch(anc, 'ball', { y: .8, by: 1.8, r: .7 }); [ka, kb].forEach(o => { o.userData.tk.on = () => { L.wave(ka); L.wave(kb) } });
      tick(t => { if (be.t0 !== seen) { seen = be.t0; big = t } const P = 1.5, n = Math.floor(t / P), q = (t % P) / P, from = n % 2 ? B : A, to = n % 2 ? A : B, hi = t - big < P * 1.2 ? 3.2 : .8, x = from[0] + (to[0] - from[0]) * q, z = from[1] + (to[1] - from[1]) * q; bl.position.set(x, h(x, z) + .62 + hi * Math.sin(Math.PI * q), z); L.doing(n % 2 ? kb : ka, q < .2 ? 'greet' : 'listen'); L.doing(n % 2 ? ka : kb, q > .7 ? 'hold' : 'look') }) } }
    // A grandfather telling a story, children sitting round him.
    { const c = spot(3, 5.6, 2.6); if (c) { const yw = toCam(c[0], c[1]) + Math.PI / 2, tr = tree(S, c[0] - Math.cos(yw) * 1.1, c[1] + Math.sin(yw) * 1.1, 1.1, 0x8a9a5e); tr.position.y = h(tr.position.x, tr.position.z); const el = fig('elder', c[0], c[1], yw, 'sit'); L.doing(el, 'speak'); el.userData.tk.kind = 'teller'; const kids = [];
      for (let j = 0; j < 4; j++) { const a = yw - .9 + j * .6, x = c[0] + Math.cos(a) * 1, z = c[1] - Math.sin(a) * 1, k = fig(j % 2 ? 'child' : 'boy', x, z, a + Math.PI, 'sit'); L.doing(k, 'listen'); kids.push(k) } el.userData.tk.on = () => kids.forEach(L.wave);
      if (night) FILMS.prop(S, ['fire', c[0] + Math.cos(yw) * .5, c[1] - Math.sin(yw) * .5, 0, .6]).position.y = h(c[0], c[1]) } }
    // A man asleep under a tree, little z's floating up. Touch him and he jumps up.
    if (!night) { const c = spot(3.4, 6, 2); if (c) { const tr = tree(S, c[0] + .3, c[1] - .6, 1.2, 0x4f8a3e); tr.position.y = h(tr.position.x, tr.position.z); const nm = fig('man2', c[0], c[1], toCam(c[0], c[1]) + Math.PI / 2, 'lie'), ne = nm.userData.tk; ne.kind = 'napper'; ne.y = .2; ne.by = 1.4; const y0 = nm.position.y, rx = nm.rotation.x, zs = [0, 1, 2].map(() => { const s = new T.Sprite(new T.SpriteMaterial({ map: zzzTex(), transparent: true, depthWrite: false })); S.add(s); return s });
      tick(t => { const q = L.since(ne), up = q < 3.4 ? Math.min(1, q / .25) * Math.min(1, (3.4 - q) / .4) : 0; nm.rotation.x = rx * (1 - up); nm.position.y = y0 * (1 - up) + .12 * up * Math.abs(Math.sin(q * 6)) * (q < 1 ? 1 : 0); L.doing(nm, up > .5 ? 'praise' : null); const hp = nm.localToWorld(V(0, 1.3, 0)); zs.forEach((s, j) => { const u2 = (t * .35 + j / 3) % 1; s.visible = up < .1; s.position.set(hp.x + .3 * u2 + .05 * Math.sin(t * 2 + j), hp.y + .2 + u2 * .9, hp.z); s.scale.setScalar(.16 + u2 * .22); s.material.opacity = Math.min(1, (1 - u2) * 2) }) }) } }
    // A girl scattering grain for the doves; they peck around her and fly up when touched.
    if (!night) { const c = spot(2.6, 5, 1.8); if (c) { const gl = L.person(S, 0, 0, 0, .68, 0xb0705a, { veil: 0xf0e2c4 }); at(gl, c[0], c[1]); gl.rotation.y = toCam(c[0], c[1]); L.doing(gl, 'greet'); const anc = at(new T.Group(), c[0], c[1]); S.add(anc); const dv = L.touch(anc, 'doves', { y: .15, by: 1.2, r: 1, on: () => L.burst(S, anc.position.clone().add(V(0, .4, 0)), 'feather', 10) }), ds = [];
      for (let j = 0; j < 6; j++) { const b = bird(S, j % 3 ? 0xf4f2ec : 0xb8b8c0, 1.25); ds.push([b, rnd() * 6, .45 + rnd() * .6]) } let lg = 0;
      tick(t => { if (t - lg > 2.2) { lg = t; L.burst(S, gl.localToWorld(V(.45, .8, -.2)), 'grain', 6) } const q = L.since(dv), fly = q < 3.6 ? Math.sin(Math.PI * q / 3.6) : 0; ds.forEach(([b, ph, r], j) => { const a = ph + t * .12 + fly * q * 1.6, rr = r + fly * 1.1, x = c[0] + Math.cos(a) * rr, z = c[1] + Math.sin(a) * rr; b.position.set(x, h(x, z) + .05 + fly * 1.8, z); b.rotation.y = fly ? -a - Math.PI / 2 : ph + Math.sin(t * .5 + j); b.rotation.z = fly ? 0 : (Math.sin(t * 4 + j * 1.7) > .5 ? -.6 : 0); if (fly) flap(b, t + j, 14, .9); else { b.userData.wings[0].rotation.x = -.05; b.userData.wings[1].rotation.x = .05 } }) }) } }
    // A donkey tied to a post: swishes, nods, brays and kicks when touched.
    { const c = spot(2.4, 4.4, 1.8); if (c) { const dk = L.donkey(S, 0, 0, .55, false); at(dk.g, c[0], c[1]); dk.g.rotation.y = toCam(c[0], c[1]) + Math.PI / 2; const px = c[0] + Math.cos(dk.g.rotation.y) * .55, pz = c[1] - Math.sin(dk.g.rotation.y) * .55; add(S, limb([V(px, h(px, pz), pz), V(px, h(px, pz) + .8, pz)], .03, .025, 5), wood()); const dke = L.touch(dk.g, 'donkey', { y: 1.1, by: 2.2, r: .7 });
      tick(t => { const q = L.since(dke); dk.neck.rotation.z = q < 2 ? .55 * Math.sin(Math.PI * Math.min(1, q / 2)) : .08 * Math.sin(t * .6) - .1 * (Math.sin(t * .23) > .6 ? 1 : 0); dk.legs.forEach(l => { l.hip.rotation.z = l.back && q < 1.2 ? -.9 * Math.max(0, Math.sin(q * 8)) : 0 }) }) } }
  }
  return { pickLake, dip, add: add2, bird, flap, boat, beast };
})();
