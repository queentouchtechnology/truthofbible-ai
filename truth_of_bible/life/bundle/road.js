// Walk with Jesus: the road of a level, where the five lights wait in story order.
// Two kits: "christmas" (the Christmas road to Bethlehem: desert night, the stable, the star, the gate of Jerusalem
// and Herod's palace) and "road" (any place: a winding road with a landmark at each light).
'use strict';
const ROAD = (() => {
  const L = LIFE3D, { M, add, ball, box, V, limb, sprite, rnd, person, camel, donkey, sheep, palm, tree, stable, star, twinkle, gold, wood } = L;
  const P2 = V(0, 0);

  function christmas(S, road) {
    L.reseed(5); L.sky(S, 'night', 100, true); L.lights(S, 'night'); S.fog = new T.Fog(0x33406f, 22, 62);
    const out = { cam: { p: V(.4, 3, 20), l: V(1, 1.6, -6) }, fov: 50, upd: [], spots: {} };
    // Sand. The near dunes slide past; the far ones stay.
    const H = (x, z) => .22 * Math.sin(x * .55 + z * .35) + .13 * Math.sin(x * 1.1 - z * .8 + 1) + .05 * Math.sin(x * 2.3 + z * 1.9);
    const sand = M(0xc99a6b, { roughness: .95 }), nearG = new T.PlaneGeometry(34, 22, 100, 66); nearG.rotateX(-Math.PI / 2);
    add(S, nearG, sand, 0, 0, 4.5).castShadow = false;
    function flow(d) { const p = nearG.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i) + 4.5, e = Math.min(1, Math.max(0, (z + 6.5) / 4)); p.setY(i, H(x + d, z) * e + .02 * Math.sin((x + d) * 7 + z * 3 + Math.sin(z * 2)) * e - (1 - e) * .25) } nearG.computeVertexNormals(); p.needsUpdate = true }
    function dune(w, z, y, amp, f, ph0, c) { const g = new T.PlaneGeometry(w, 14, 90, 14); g.rotateX(-Math.PI / 2); const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), q = p.getZ(i); p.setY(i, y + amp * Math.sin(x * f + ph0 + q * .15) + amp * .5 * Math.sin(x * f * 2.1 + ph0 * 2 + q * .3) - Math.pow(q / 7, 2) * 1.6) } g.computeVertexNormals(); add(S, g, M(c, { roughness: 1 }), 0, 0, z).castShadow = false }
    dune(60, -13, .25, .35, .3, .6, 0xb98a66); dune(80, -26, 1.2, .8, .17, 2.2, 0x8d7486); dune(110, -42, 2.6, 1.4, .11, .4, 0x6f6b95);
    // Bethlehem: small houses with lit windows.
    { const w = [0xd9b48a, 0xc79e78, 0xb98f72], lit = new T.MeshBasicMaterial({ color: 0xffc76a, fog: false });
      for (let i = 0; i < 20; i++) { const x = -13 + i * 1.45 + rnd() * .7, b = 1 + rnd() * 1.1, h = .8 + rnd() * 1.5, z = -24 - rnd() * 4, m = M(w[i % 3]); const y = 1.3 + .5 * Math.sin(x * .17 + 2.2); add(S, box, m, x, y + h / 2, z, [b, h, 1.2]); if (i % 4 === 1) add(S, new T.SphereGeometry(.5, 20, 12, 0, 7, 0, 1.57), m, x, y + h, z, [b * .8, b * .8, 1]); for (let j = 0; j < 2; j++) if (rnd() > .25) add(S, box, lit, x - b * .2 + j * b * .4, y + h * (.45 + rnd() * .25), z + .62, [.15, .24, .04]).castShadow = false } }
    const palms = [palm(S, .2, -.1, -17, 1.05, -1), palm(S, 11.6, 0, -20, 1.25, 1), palm(S, -7.2, .1, -14, .9, 1)];
    // Who walks the road: the wise men on camels with a servant and his lamp, or Mary on a donkey with Joseph.
    const K = [], walkers = []; let guide = null, lamp = null, ll = null;
    if (road.travelers === 'magi' || road.travelers == null) {
      const R = [{ robe: 0x9c2233, c1: 0x7c1728, c2: 0xd98a2b, cape: 0xb5303f, crown: 1, beard: M(0xe9e2d6) }, { robe: 0x4a2f86, c1: 0x34246b, c2: 0x3f9aa3, cape: 0x5d3da3, turban: 0xf0e2c4, beard: M(0x2a1c17) }, { robe: 0x116a5e, c1: 0x0d4c52, c2: 0xc9562f, cape: 0x168374, turban: 0xd9913a, beard: M(0x4a3021) }];
      K.push(camel(S, 1.35, .7, .86, 0xd6a873, R[0], 0, 0), camel(S, -1.05, -.35, .86, 0xc79361, R[1], 1, 1.7), camel(S, -3.3, -1.4, .86, 0xe0ba8b, R[2], 2, 3.1));
      guide = person(S, 3.25, 0, 1.15, .86, 0x8d6a4a, { turban: 0xe8dcc2, beard: M(0x2a1c17), staff: 1 });
      lamp = new T.Group(); lamp.position.set(.5, .92, .12); guide.add(lamp); add(lamp, ball, new T.MeshBasicMaterial({ color: 0xffdf9a }), 0, -.16, 0, [.07, .1, .07]); add(lamp, new T.ConeGeometry(.09, .08, 12), gold, 0, -.04, 0); sprite(lamp, 0, -.15, .05, 1.5, 1.5, .75, 0xffc070); ll = new T.PointLight(0xffa94a, 9, 6, 1.7); ll.position.set(0, -.1, .3); lamp.add(ll);
      out.spots.gift = () => K[1].gi.getWorldPosition(P2); out.spots.rider = () => K[0].r.getWorldPosition(P2).add(V(0, 1.2, 0));
    } else if (road.travelers === 'family') {
      const dk = donkey(S, .6, .5, 1.05, true); K.push(dk); const jo = person(S, 1.9, 0, .9, .95, 0x4f6b5a, { beard: M(0x3a251b), turban: 0xd9c39a, staff: 1 }); walkers.push({ o: jo, x: 1.9, z: .9, off: 2 });
      guide = jo; out.spots.rider = () => dk.r.getWorldPosition(P2).add(V(0, 1.3, 0)); out.spots.gift = out.spots.rider;
    }
    const bits = []; for (let i = 0; i < 30; i++) { const z = -3.5 + rnd() * 8.6, x = -13 + rnd() * 26; let o; if (i % 3) { const s = .05 + rnd() * .12; o = add(S, ball, M(0x9b7a5e), x, 0, z, [s * 1.4, s * .8, s]) } else { o = new T.Group(); S.add(o); for (let j = 0; j < 6; j++) { const l = add(o, new T.ConeGeometry(.018, .28 + rnd() * .2, 5), M(0x7f8a58), (j - 2.5) * .035, .12, 0); l.rotation.z = (2.5 - j) * .17 } } bits.push({ o, x, z }) }
    const st = stable(S, 5.6, .1, -16, 1.55, road.stable || {});
    const sr = star(S, 5.5, 9.5, -30); const beam = sprite(S, 5.6, 5.4, -19, 3, 13, .2, 0xffdf9f);
    // Shepherds' field: sheep and a fire near the road (Luke 2:8).
    if ((road.marks || []).includes('field')) { for (let i = 0; i < 9; i++) sheep(S, -6.4 + rnd() * 3, -6.5 + rnd() * 3, rnd() * 6, .8); FILMS.prop(S, ['fire', -4.6, -4.6]); person(S, -5.2, 0, -4.1, .8, 0x8d6a4a, { turban: 0xe8dcc2, beard: M(0x2a1c17), staff: 1 }).rotation.y = .3; person(S, -4, 0, -5.4, .78, 0x6d5a44, { turban: 0xb9a88a, beard: M(0x4a3021), staff: 1 }).rotation.y = 2.4 }
    // The gate of Jerusalem and Herod's palace on the hill, where lights 2 and 3 of the wise men sit.
    { const pw = M(0xe8cfa4), P3 = new T.Group(); P3.position.set(-1.5, 1.2, -27); S.add(P3); add(P3, box, pw, 0, 2.5, 0, [3.4, 5, 2]); add(P3, box, M(0xd4b98e), 0, 5.1, 0, [3.7, .25, 2.2]); for (let i = 0; i < 5; i++) add(P3, box, M(0xd4b98e), -1.6 + i * .8, 5.4, 1, [.3, .4, .3]);
      add(P3, new T.SphereGeometry(1, 24, 12, 0, 7, 0, 1.57), M(0xffc24a, { metalness: .6, roughness: .35 }), 0, 5.25, 0, [1.1, 1.2, 1.1]);
      const lw = new T.MeshBasicMaterial({ color: 0xffc76a, fog: false }); add(P3, box, lw, 0, 3.4, 1.01, [1.1, 1.3, .04]).castShadow = false; for (const x of [-1.15, 1.15]) add(P3, box, lw, x, 3.5, 1.01, [.4, .7, .04]).castShadow = false; for (const x of [-1.1, 0, 1.1]) add(P3, box, lw, x, 1.6, 1.01, [.35, .55, .04]).castShadow = false;
      add(P3, box, M(0xcbb084), 0, 2.65, 1.2, [1.6, .15, .45]); sprite(P3, 0, 3.4, 1.3, 3, 3, .45, 0xffb35c) }
    { const gw = M(0xd9bf94), G = new T.Group(); G.position.set(-6.5, 0, -19); G.scale.setScalar(1.2); S.add(G);
      for (const q of [-1, 1]) { add(G, box, gw, q * 1.5, 2, 0, [1.3, 4, 1.3]); add(G, box, M(0xcbb084), q * 1.5, 4.15, 0, [1.5, .3, 1.5]); for (let i = 0; i < 3; i++) add(G, box, M(0xcbb084), q * 1.5 + (i - 1) * .45, 4.45, .55, [.25, .3, .25]); add(G, box, gw, q * 2.9, 1, -.3, [1.6, 2, .9]) }
      add(G, box, gw, 0, 3.3, 0, [1.8, 1.4, 1.2]); add(G, box, new T.MeshBasicMaterial({ color: 0xffb35c, fog: false }), 0, 1.15, .62, [1.4, 2.3, .05]).castShadow = false; add(G, box, M(0x5a3a24), -.62, 1.15, .75, [.12, 2.3, .6]); add(G, box, M(0x5a3a24), .62, 1.15, .75, [.12, 2.3, .6]);
      sprite(G, 0, 1.3, 1, 3.4, 3, .5, 0xffa850); for (const q of [-1, 1]) sprite(G, q * .95, 2.5, .8, .7, .9, .9, 0xffb35c); const gl = new T.PointLight(0xffa04a, 10, 10, 1.6); gl.position.set(0, 1.6, 1.6); G.add(gl) }
    const nD = 110, dp = new Float32Array(nD * 3); for (let i = 0; i < nD; i++) dp.set([-8 + rnd() * 16, rnd() * 6, -5 + rnd() * 11], i * 3); const dg = new T.BufferGeometry(); dg.setAttribute('position', new T.BufferAttribute(dp, 3)); S.add(new T.Points(dg, new T.PointsMaterial({ map: L.soft, size: .13, color: 0xffd798, transparent: true, opacity: .8, depthWrite: false, blending: T.AdditiveBlending })));
    let t = 0;
    out.tick = (dt) => {
      t += dt; const d = t * .62; flow(d);
      for (const c of K) { const f = t * 2.25 + c.off; c.g.position.y = H(c.x + d, c.z) - .02; c.b.position.y = .035 * Math.sin(f * 2); c.b.rotation.z = .022 * Math.sin(f); c.neck.rotation.z = .05 * Math.sin(f + .9); if (c.r) c.r.rotation.z = -.03 * Math.sin(f); for (const g of c.legs) { const q = f + g.ph1; g.hip.rotation.z = .3 * Math.sin(q); g.kn.rotation.z = -.62 * Math.max(0, Math.cos(q)) * (g.back ? .9 : 1) } }
      if (guide) { const f = t * 3.4; guide.position.y = H(guide.position.x + d, guide.position.z) + .03 * Math.abs(Math.sin(f)); guide.rotation.x = .03 * Math.sin(f) } if (lamp) { lamp.rotation.z = .18 * Math.sin(t * 1.7); ll.intensity = 9 + 1.4 * Math.sin(t * 9) + Math.sin(t * 23) }
      for (const b of bits) { const x = ((b.x - d + 13) % 26 + 26) % 26 - 13; b.o.position.set(x, H(x + d, b.z) * Math.min(1, Math.max(0, (b.z + 6.5) / 4)) + .01, b.z) }
      for (const p of palms) p.rotation.z = .02 * Math.sin(t * .9 + p.userData.s);
      twinkle(sr, t); beam.material.opacity = .15 + .05 * Math.sin(t * 1.7); st.userData.l1.intensity = 17 + 2 * Math.sin(t * 7) + 2 * Math.sin(t * 17);
      for (let i = 0; i < nD; i++) { dp[i * 3] -= dt * (.25 + .1 * (i % 4)); dp[i * 3 + 1] += dt * .08 * Math.sin(t + i); if (dp[i * 3] < -8) dp[i * 3] += 16 } dg.attributes.position.needsUpdate = true; FILMS.flicker(t)
    };
    // Named places for the lights; a light can also give its own [x, y, z].
    Object.assign(out.spots, { star: () => P2.copy(sr.position), gate: () => P2.set(-6.5, 4, -18.3), palace: () => P2.set(-1.5, 4.6, -25.8), stable: () => P2.set(5.6, 3.6, -16), manger: () => P2.set(6.9, 1.7, -14.4), town: () => P2.set(-9.5, 3.6, -25), field: () => P2.set(-4.8, 1.8, -5.2), sky: () => P2.set(-3.2, 7, -12), host: () => P2.set(.5, 8.6, -22) });
    out.flyStable = { p: V(5.1, 2.5, .6), l: V(5.6, 1.1, -16) };
    return out
  }

  // A winding road through any land, with a landmark beside each light.
  const STATIONS = [[-2.4, 7.5], [2.6, .8], [-2.4, -6.2], [2.8, -13.6], [-.6, -21.5]];
  function generic(S, road) {
    L.reseed(11 + (road.seed || 0)); const time = road.time || 'day'; L.sky(S, time, 100, L.looks.stars(time)); L.weather(S, time, L.lights(S, time === 'heaven' ? 'heaven' : time));
    const fogc = { day: 0xdfe8f0, dusk: 0x8a6a72, night: 0x33406f, heaven: 0xf2dcae }[time] || L.looks.fog(time) || 0xdfe8f0; S.fog = new T.Fog(fogc, 26, 70);
    const out = { cam: { p: V(0, 8.2, 22), l: V(0, .6, -5) }, fov: 50, upd: [], spots: {} };
    const pts = [V(-4, 0, 22), ...STATIONS.map(([x, z]) => V(x * .45, 0, z)), V(1.5, 0, -34)], curve = new T.CatmullRomCurve3(pts), RS = curve.getSpacedPoints(300);
    const dRoad = (x, z) => { let m = 1e9; for (let i = 0; i < RS.length; i += 2) { const dx = x - RS[i].x, dz = z - RS[i].z, q = dx * dx + dz * dz; if (q < m) m = q } return Math.sqrt(m) };
    const LAKE = (typeof SCENERY !== 'undefined') && road.time !== 'heaven' ? SCENERY.pickLake(dRoad, STATIONS, road.land === 'desert') : null, occ = [];
    const hAt0 = (x, z) => { const d = dRoad(x, z), k = Math.min(1, Math.max(0, (d - 1.4) / 3)), e = k * k * (3 - 2 * k); return (.35 * Math.sin(x * .32 + z * .21) + .25 * Math.sin(x * .7 - z * .45 + 1) + .5 * Math.max(0, Math.abs(x) - 9) * .25) * e };
    const hAt = (x, z) => hAt0(x, z) - (LAKE ? SCENERY.dip(LAKE, x, z) : 0), wet = (x, z) => LAKE && SCENERY.dip(LAKE, x, z) > 0, used = (x, z, c) => occ.some(([a, b, r]) => Math.hypot(a - x, b - z) < r + c * .5);
    const pal = { day: [0x8fbf62, 0xc9b98a], dusk: [0x8a8a5a, 0xb08a6a], night: [0x5a6a4a, 0x8a7a66], heaven: [0xb8c88a, 0xe8d8a8], storm: [0x5a6a4a, 0x7a7466], sorrow: [0x8a947a, 0xa8a496], darkness: [0x4a3a2a, 0x5a4434], dawn: [0x9fbf6a, 0xd8b890], festival: [0x8fbf62, 0xc9b98a] }[time] || [0x8fbf62, 0xc9b98a];
    const desert = road.land === 'desert';
    { const tg = new T.PlaneGeometry(60, 70, 90, 100); tg.rotateX(-Math.PI / 2); tg.translate(0, 0, -6); const pa = tg.attributes.position, col = new Float32Array(pa.count * 3), cc = new T.Color(), a = new T.Color(desert ? 0xd8b880 : pal[0]), b = new T.Color(desert ? 0xc99a6b : pal[1]);
      for (let i = 0; i < pa.count; i++) { const x = pa.getX(i), z = pa.getZ(i), h = hAt(x, z); pa.setY(i, h); cc.copy(a).lerp(b, Math.min(1, Math.max(0, .5 + .5 * Math.sin(x * .2 + z * .13)))); cc.offsetHSL(0, 0, (Math.sin(x * 3.1 + z * 2.3) * .5 + .5) * .05 - .025); col.set([cc.r, cc.g, cc.b], i * 3) }
      tg.setAttribute('color', new T.BufferAttribute(col, 3)); const tf = tg.toNonIndexed(); tf.computeVertexNormals(); const tm = new T.Mesh(tf, new T.MeshStandardMaterial({ vertexColors: true, roughness: 1 })); tm.receiveShadow = true; S.add(tm) }
    const ribbon = (w, y, c) => { const n = RS.length, p = new Float32Array(n * 6), idx = []; for (let i = 0; i < n; i++) { const a = RS[Math.max(0, i - 1)], b = RS[Math.min(n - 1, i + 1)], tx = b.x - a.x, tz = b.z - a.z, l = Math.hypot(tx, tz) || 1, nx = -tz / l, nz = tx / l, q = RS[i]; p.set([q.x + nx * w, y, q.z + nz * w, q.x - nx * w, y, q.z - nz * w], i * 6); if (i < n - 1) { const k = i * 2; idx.push(k, k + 2, k + 1, k + 1, k + 2, k + 3) } } const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setIndex(idx); g.computeVertexNormals(); const m = new T.Mesh(g, new T.MeshStandardMaterial({ color: c, roughness: .95 })); m.receiveShadow = true; S.add(m) };
    ribbon(1.35, .05, 0x9a7650); ribbon(1.1, .08, 0xe6cc98);
    // Landmarks.
    const marks = road.marks || [], tops = [];
    MARK.h = hAt; STATIONS.forEach(([x, z], i) => { const m = marks[i] || 'none', g = new T.Group(); g.position.set(x, hAt(x, z), z); S.add(g); const top = MARK[m] ? MARK[m](g, time) : 1.2; tops.push(V(x, g.position.y + top + .7, z)) });
    // Trees, palms and stones off the road.
    for (let i = 0; i < 46; i++) { const x = -13 + rnd() * 26, z = 12 - rnd() * 44; if (dRoad(x, z) < 2.2 || wet(x, z) || STATIONS.some(([a, b]) => Math.hypot(a - x, b - z) < 2.6)) continue; const s = .7 + rnd() * .5; if (desert || (time !== 'day' && i % 3 === 0)) palm(S, x, hAt(x, z), z, s * .7, rnd() > .5 ? 1 : -1); else tree(S, x, z, s, [0x4f8a3e, 0x5a9a48, 0x6f9a4a][i % 3]).position.y = hAt(x, z) }
    // People on the road (optional): the family, or travellers.
    const walkers = []; out.walkers = walkers;
    if (road.travelers === 'family') { const dk = donkey(S, 0, 0, .9, true, true), jo = person(S, 0, 0, 0, .9, 0x4f6b5a, { beard: M(0x3a251b), turban: 0xd9c39a, staff: 1 }); walkers.push({ w: dk, o: dk.g, u: .02 }, { o: jo, u: .035 }) }
    let t = 0; const tmp = V(0, 0), tan = V(0, 0);
    out.tick = dt => { t += dt; for (const k of walkers) { const u = (k.u + t * .006) % .5; curve.getPointAt(u, tmp); curve.getTangentAt(u, tan); k.o.position.set(tmp.x, hAt(tmp.x, tmp.z), tmp.z); k.o.rotation.y = Math.atan2(-tan.z, tan.x); if (k.w) { const f = t * 3; k.w.b.position.y = .03 * Math.sin(f * 2); for (const g of k.w.legs) { const q = f + g.ph1; g.hip.rotation.z = .3 * Math.sin(q); g.kn.rotation.z = -.6 * Math.max(0, Math.cos(q)) } } else k.o.position.y += .03 * Math.abs(Math.sin(t * 6)) } FILMS.flicker(t); for (const f of MARK.tick) f(t) };
    // Town life: people walking the road and talking as they go, market stalls with sellers and buyers, friends talking, children playing.
    if (time !== 'heaven') {
      const folk = ['man', 'woman', 'man2', 'woman2', 'elder', 'messenger', 'woman', 'shepherd2', 'man'], amb = []; let fi = road.seed || 0; const who = () => folk[fi++ % folk.length];
      const free = (x, z) => dRoad(x, z) > 1.7 && Math.abs(x) < 12 && !wet(x, z) && !used(x, z, 1.4) && STATIONS.every(([a, b]) => Math.hypot(a + .9 - x, b + 1.1 - z) > 1.7 && Math.hypot(a - x, b - z) > 1.9);
      const near = (x0, z0, r0, r1) => { for (let k = 0; k < 18; k++) { const a = rnd() * 6.283, r = r0 + rnd() * (r1 - r0), x = x0 + Math.cos(a) * r, z = z0 + Math.sin(a) * r; if (free(x, z)) { occ.push([x, z, 1.2]); return [x, z] } } return null };
      const toCam = (x, z) => Math.atan2(out.cam.p.x - x, out.cam.p.z - z), spot = (x, z) => { const g = new T.Group(); g.position.set(x, hAt(x, z), z); g.rotation.y = toCam(x, z); S.add(g); return g };
      // On the road, both ways: alone or two together, one talking.
      const nW = time === 'night' ? 2 : 3;
      for (let k = 0; k < nW; k++) { const pair = k % 3 === 1, dir = k % 2 ? 1 : -1, lane = dir * (.15 + rnd() * .7), u0 = rnd(), sp = .002 + rnd() * .003; for (let j = 0; j < (pair ? 2 : 1); j++) { const o = FILMS.figure(S, who(), 0, 0, 0, 0); L.doing(o, pair && j ? 'walktalk' : 'walk'); amb.push({ o, u0, sp, dir, lane: lane - j * .38 * dir, lag: j * .004 }) } }
      const marksHere = new Set(['village', 'temple', 'gate', 'house', 'palace', 'well', 'desk']);
      STATIONS.forEach(([sx, sz], i) => {
        if (!marksHere.has(marks[i]) || time === 'night' && i % 2) return;
        let p = i % 2 ? null : near(sx, sz, 2.8, 4.2); if (p && time !== 'night') { const g = spot(p[0], p[1]); const aw = stall(g, i); const sl = FILMS.figure(g, i % 2 ? 'woman2' : 'man', 0, 0, -.6, -Math.PI / 2); L.doing(sl, 'speak'); const ts = sl.userData.tk; if (ts) ts.kind = 'seller'; L.touch(g, 'stall', { say: 'seller', y: .7, by: 2, r: .9, on: e => { L.poke(ts); L.burst(S, g.localToWorld(V(0, .8, .25)), 'gold', 12) } }); MARK.tick.push(() => { const q = L.since(g.userData.tk); aw.rotation.x = .24 + (q < 1.2 ? .12 * Math.sin(q * 18) * (1 - q / 1.2) : 0) }); const by = FILMS.figure(g, who(), .2, 0, .78, Math.PI / 2); L.doing(by, 'listen'); if (i % 3 === 0) { const b2 = FILMS.figure(g, 'boy', -.5, 0, .85, Math.PI / 2 + .3); L.doing(b2, 'look') } }
        p = near(sx, sz, 2.6, 4); if (p) { const g = spot(p[0], p[1]); const a = FILMS.figure(g, who(), -.36, 0, 0, 0), b = FILMS.figure(g, who(), .36, 0, 0, Math.PI); L.doing(a, 'speak'); L.doing(b, i % 2 ? 'greet' : 'listen') }
        p = time === 'night' || i % 3 ? null : near(sx, sz, 3, 4.6); if (p) { const g = spot(p[0], p[1]), kids = [0, 1, 2].map(k => { const o = FILMS.figure(g, k === 1 ? 'boy' : 'child', 0, 0, 0, 0); L.doing(o, 'run'); return o }); kids.forEach(o => { const e = o.userData.tk; if (e) e.on = () => kids.forEach(L.wave) }); kids.forEach((o, k) => MARK.tick.push(t => { const a = t * (1.5 + k * .1) + k * 2.1, r = .55 + .12 * Math.sin(t * .7 + k); o.position.set(Math.cos(a) * r, 0, Math.sin(a) * r); o.rotation.y = Math.atan2(-Math.cos(a), -Math.sin(a)) })) }
      });
      const tmp2 = V(0, 0), tan2 = V(0, 0), t0 = out.tick; let ta = 0;
      out.tick = dt => { if (t0) t0(dt); ta += dt; for (const a of amb) { const u = (((a.u0 - a.lag * a.dir + ta * a.sp * a.dir) % 1) + 1) % 1; curve.getPointAt(u, tmp2); curve.getTangentAt(u, tan2); const nx = -tan2.z, nz = tan2.x, x = tmp2.x + nx * a.lane, z = tmp2.z + nz * a.lane; a.o.position.set(x, hAt(x, z), z); a.o.rotation.y = a.dir > 0 ? Math.atan2(-tan2.z, tan2.x) : Math.atan2(tan2.z, -tan2.x) } };
    }
    if ((typeof SCENERY !== 'undefined')) try { SCENERY.add(S, { h: hAt, ok: (x, z, c = 1.6) => dRoad(x, z) > c && Math.abs(x) < 12.5 && z < 13 && z > -34 && !wet(x, z) && !used(x, z, c) && STATIONS.every(([a, b]) => Math.hypot(a - x, b - z) > 2 && Math.hypot(a + .9 - x, b + 1.1 - z) > 1.6), take: (x, z, r) => occ.push([x, z, r]), tick: f => MARK.tick.push(f), time, desert, lake: LAKE, stations: STATIONS, marks, cam: out.cam.p }) } catch (e) { window.ROAD_ERR = String(e && e.stack || e) }
    tops.forEach((v, i) => { out.spots['s' + i] = () => P2.copy(v) });
    return out
  }
  // A market stall: four posts, a striped cloth roof, a counter with baskets of fruit and bread, and jars.
  const AWN = {};
  function awning(i) { if (AWN[i]) return AWN[i]; const [a, b] = [['#b5303f', '#f0e2c4'], ['#2f62b5', '#efe6d0'], ['#116a5e', '#e8d8b0'], ['#d9913a', '#f6efe0']][i % 4], c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'); for (let k = 0; k < 8; k++) { x.fillStyle = k % 2 ? a : b; x.fillRect(k * 8, 0, 8, 64) } const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.userData.keep = 1; return (AWN[i] = new T.MeshStandardMaterial({ map: t, roughness: .9, side: T.DoubleSide })) }
  function stall(g, i) {
    for (const [px, pz, h] of [[-.72, -.42, 1.7], [.72, -.42, 1.7], [-.72, .42, 1.45], [.72, .42, 1.45]]) add(g, box, wood, px, h / 2, pz, [.06, h, .06]);
    const aw = add(g, box, awning(i), 0, 1.6, 0, [1.65, .03, 1.05]); aw.rotation.x = .24; aw.castShadow = true;
    add(g, box, L.MT(0x7a5236, 'wood', [2, 1]), 0, .5, .25, [1.4, .07, .5]); add(g, box, L.MT(0x6b4a30, 'wood', [2, 1]), 0, .25, .5, [1.4, .5, .03]);
    const fruit = [0xe08a2a, 0x7a9a3a, 0x6a2a5a, 0xd8c24a, 0xb87a40]; for (let k = 0; k < 5; k++) { const bx = -.52 + k * .26; add(g, new T.CylinderGeometry(.1, .08, .07, 12, 1, true), L.MT(0xb08a50, 'thatch', [2, 1], { side: T.DoubleSide }), bx, .57, .25); for (let j = 0; j < 6; j++) add(g, ball, M(fruit[(k + i) % 5], { roughness: .55 }), bx + (rnd() - .5) * .12, .6 + rnd() * .03, .25 + (rnd() - .5) * .12, [.035, .035, .035]).castShadow = false }
    FILMS.prop(g, ['jar', .92, .15]); FILMS.prop(g, ['jar', 1.05, -.12, 0, .8]); return aw
  }
  // Landmark models. Each returns its height, so the light can sit just above it.
  const MARK = {
    tick: [],
    temple(g) { const st = M(0xd8c49a), wh = M(0xf6efe0), gd = M(0xe3c25e, { metalness: .6, roughness: .35 }); add(g, box, st, 0, .4, 0, [3, .8, 2.4]); add(g, box, wh, .2, 1.4, 0, [1.2, 1.3, 1.2]); add(g, box, wh, .75, 1.7, 0, [.3, 1.9, 1.5]); add(g, box, gd, .75, 2.7, 0, [.34, .08, 1.55]); add(g, box, gd, .2, 2.1, 0, [1.25, .06, 1.25]); for (let i = 0; i < 7; i++) add(g, new T.CylinderGeometry(.05, .05, .5, 6), wh, -1.3 + i * .38, 1.05, 1.1); return 2.8 },
    house(g, time) { FILMS.house(g, 0, 0, -.3, 0xe2d1b0, .9, time !== 'day'); return 1.8 },
    village(g, time) { FILMS.house(g, -1, .3, .3, 0xeadcc0, .7, time !== 'day'); FILMS.house(g, .9, -.4, -.4, 0xe2d1b0, .75, time !== 'day'); FILMS.house(g, 0, -1.4, 0, 0xd9c6a2, .8, time !== 'day'); return 1.7 },
    stable(g) { stable(g, 0, 0, 0, .9, {}); return 2.8 },
    palace(g) { const pw = M(0xe8cfa4); add(g, box, pw, 0, 1.6, 0, [2.4, 3.2, 1.6]); add(g, new T.SphereGeometry(.8, 20, 10, 0, 7, 0, 1.57), M(0xffc24a, { metalness: .6, roughness: .35 }), 0, 3.2, 0); add(g, box, new T.MeshBasicMaterial({ color: 0xffc76a, fog: false }), 0, 2, .81, [.8, .9, .04]); return 4 },
    gate(g) { const gw = M(0xd9bf94); for (const q of [-1, 1]) add(g, box, gw, q * 1.1, 1.4, 0, [.9, 2.8, .9]); add(g, box, gw, 0, 2.3, 0, [1.4, .9, .8]); add(g, box, new T.MeshBasicMaterial({ color: 0xffb35c, fog: false }), 0, .8, .41, [1, 1.6, .04]); return 2.9 },
    hill(g) { add(g, ball, M(0x7f9a5a, { flatShading: true, roughness: 1 }), 0, -.4, 0, [2.6, 1.6, 2.2]); tree(g, -.6, -.3, .7, 0x8a9a5e).position.y = 1; tree(g, .7, .2, .6, 0x8a9a5e).position.y = .9; return 2.2 },
    field(g) { for (let i = 0; i < 6; i++) sheep(g, -1.2 + rnd() * 2.4, -.8 + rnd() * 1.6, rnd() * 6, .7); FILMS.prop(g, ['fire', 0, .9]); return 1 },
    scroll(g) { add(g, box, wood, 0, .5, 0, [1.4, 1, .6]); const s = FILMS.prop(g, ['scroll', 0, 0, 1.02, 1.3]); s.userData.shine.material.opacity = .5; for (const k of ['pm', 'rl', 'rr']) void k; const u = s.userData; u.pm.scale.x = 1; u.rl.position.x = -.55; u.rr.position.x = .55; return 1.4 },
    light(g) { const p = FILMS.prop(g, ['light', 0, 0]); p.scale.setScalar(.9); return 3.6 },
    tree(g) { const t2 = tree(g, 0, 0, 2.2, 0x4f8a3e); for (let i = 0; i < 9; i++) sprite(t2, -.6 + rnd() * 1.2, 1 + rnd() * .8, -.4 + rnd() * .8, .4, .4, .9, 0xffe7a0); return 4.2 },
    pyramid(g) { for (const [x, z, s] of [[0, 0, 1.6], [1.6, -1, 1.1], [-1.4, -1.3, 1]]) { const m = add(g, new T.ConeGeometry(1, 1.1, 4), M(0xd8b06c, { flatShading: true }), x, .55 * s, z, [s, s, s]); m.rotation.y = .785 } palm(g, 1.8, 0, 1, .5, 1); return 1.9 },
    // A stream that lies on the ground: it bends, narrows to nothing at both ends and follows every dip,
    // with muddy banks, reeds and stones (a flat blue plate floated over the hills before).
    river(g) { const h = MARK.h || (() => g.position.y), gx = g.position.x, gz = g.position.z, gy = g.position.y, ry = rnd() * .6 - .3;
      const strip = (W, lift, mat) => { const geo = new T.PlaneGeometry(5.4, W, 48, 6); geo.rotateX(-Math.PI / 2); const pa = geo.attributes.position, c = Math.cos(ry), sn = Math.sin(ry);
        for (let i = 0; i < pa.count; i++) { const u = pa.getX(i) / 2.7, taper = Math.sqrt(Math.max(0, 1 - u * u)), x = pa.getX(i), z = pa.getZ(i) * taper + .35 * Math.sin(u * 2.6), wx = gx + x * c + z * sn, wz = gz - x * sn + z * c; pa.setZ(i, z); pa.setY(i, h(wx, wz) - gy + lift) }
        geo.computeVertexNormals(); const m = add(g, geo, mat, 0, 0, 0); m.rotation.y = ry; m.castShadow = false; m.receiveShadow = true; return m };
      strip(1.9, .025, M(0x8a7a52, { roughness: 1 })); strip(1.15, .05, M(0x4b9fd0, { roughness: .15, metalness: .15 }));
      const rd = M(0x6f8a4a, { roughness: 1 }), st = M(0x9a8f80, { roughness: 1 });
      for (let i = 0; i < 16; i++) { const x = -2.3 + rnd() * 4.6, u = x / 2.7, side = i % 2 ? 1 : -1, z = (.62 + rnd() * .2) * side * Math.sqrt(Math.max(0, 1 - u * u)) + .35 * Math.sin(u * 2.6), c = Math.cos(ry), sn = Math.sin(ry), lx = x * c + z * sn, lz = -x * sn + z * c; const o = add(g, i % 3 ? new T.ConeGeometry(.04, .6, 5) : ball, i % 3 ? rd : st, lx, h(gx + lx, gz + lz) - gy + (i % 3 ? .3 : .04), lz); if (!(i % 3)) o.scale.set(.12, .07, .1) }
      return .8 },
    tent(g) { add(g, new T.ConeGeometry(1.1, 1.4, 6), M(0x8a6a4a, { flatShading: true }), 0, .7, 0); add(g, box, M(0x3a2a20), .7, .4, .55, [.3, .8, .04]); return 1.6 },
    garden(g) { for (let i = 0; i < 5; i++) tree(g, -1.2 + rnd() * 2.4, -1 + rnd() * 2, .7 + rnd() * .3, 0x5a9a48); return 2 },
    well(g) { FILMS.prop(g, ['well', 0, 0]); return 1 },
    desk(g) { FILMS.prop(g, ['table', 0, 0]); FILMS.prop(g, ['lampoil', .4, 0, .86]); return 1.4 },
    none() { return 1.2 },
  };

  // Who already stands at a place on the road, so a light named after them never needs a second figure.
  const HERE = { christmas: { field: ['shepherds'], rider: ['joseph', 'mary', 'wise_men'], gift: ['wise_men', 'gifts'], stable: ['jesus', 'the_child', 'mary', 'joseph'], manger: ['jesus', 'the_child'], palace: ['herod'] }, road: { stable: ['jesus', 'the_child', 'mary', 'joseph'] } };
  const GROUND = new T.Raycaster(), DOWN = V(0, -1, 0); GROUND.camera = new T.PerspectiveCamera();
  // The ground under a point: the lowest flat surface, or a step or platform less than a metre above it (never a roof or a tree top).
  function groundAt(S, x, z, skip) { GROUND.set(V(x, 60, z), DOWN); const ys = []; for (const h of GROUND.intersectObjects(S.children, true)) { if (skip.has(h.object) || h.object.isSprite || h.object.isPoints || h.object.isInstancedMesh || !h.face) continue; const n = h.face.normal.clone().transformDirection(h.object.matrixWorld); if (n.y > .6) ys.push(h.point.y) } if (!ys.length) return 0; const lo = Math.min(...ys); return Math.max(...ys.filter(y => y - lo < .95)) }
  // A light named after a person: a little stage beside it with that person doing what they do in their film
  // (Luke writing at his table, Zechariah with his tablet, Simeon holding the child, shepherds kneeling), turned to face the road camera.
  // Groups bring up to three; things they use come too. Tapping the light flies the camera in close to them.
  const DOING = { write: 'write', open: 'read', speak: 'speak', bow: 'bow', kneel: 'kneel', praise: 'praise', leap: 'praise', glow: 'praise', walk: 'walk', lift: 'hold', meet: 'greet', turn: 'look', appear: 'bless', descend: 'bless', rise: 'look', wake: 'look', smoke: 'pray', light: 'pray', grow: 'pray' };
  const SMALL = new Set(['table', 'scroll', 'map', 'tablet', 'book', 'manger', 'bed', 'chest', 'jar', 'fire', 'lampoil', 'altar', 'lamp', 'doves', 'harp', 'well', 'stone', 'sheep']);
  function doingOf(f, k) {
    const cast = f.cast || [], acts = f.acts || [], props = f.props || [], c = cast[k];
    if (c[0] === 'baby' || c[0] === 'child' || c[0] === 'sheep' || /^donkey|^camel/.test(c[0])) return null;
    if (c[4] === 'kneel') return 'kneel';
    for (const a of acts) if (a.on === 'c' + k && DOING[a.do]) return DOING[a.do];
    for (const a of acts) { if (typeof a.on !== 'string' || a.on[0] !== 'p') continue; const pr = props[+a.on.slice(1)]; if (pr && Math.hypot(pr[1] - c[1], pr[2] - c[2]) < 1.3) return a.do === 'write' ? 'write' : 'read' }
    if (acts.some(a => a.to === 'c' + k)) return 'listen';
    if (cast.some((o, j) => j !== k && (o[0] === 'baby' || o[0] === 'child') && Math.hypot(o[1] - c[1], o[2] - c[2]) < .9)) return 'hold';
    return cast.length > 1 ? 'speak' : 'pray';
  }
  function people(S, out, road, moments) {
    if (!moments || !moments.length) return; const camP = out.cam.p, skip = new Set(), placed = new Set(); S.updateMatrixWorld(true); out.figs = {};
    moments.forEach((m, i) => { try {
      const key = m.name, f = m.film || {}, cast = f.cast || [], tags = f.tags || []; if (!key) return;
      const spotKey = Array.isArray(m.at) ? null : (m.at && out.spots[m.at] ? m.at : 's' + i), mark = spotKey && /^s\d+$/.test(spotKey) ? (road.marks || [])[+spotKey.slice(1)] : spotKey;
      if (((HERE[road.kit === 'christmas' ? 'christmas' : 'road'] || {})[mark] || []).includes(key)) return;
      const at = Array.isArray(m.at) ? V(m.at[0], m.at[1], m.at[2]) : (out.spots[spotKey] ? out.spots[spotKey]().clone() : null); if (!at) return;
      const idx = cast.findIndex((c, k) => tags.some(t => t[0] === key && t[1] === 'c' + k) || FILMS.AUTO[c[0]] === key);
      // Angels named at a light in the sky hover there, blessing.
      if (key === 'heavenly_host' || (idx >= 0 && cast[idx][0] === 'angel' && (mark === 'sky' || mark === 'host'))) {
        const n = key === 'heavenly_host' ? 3 : 1; for (let k = 0; k < n; k++) { const off = k - (n - 1) / 2, x = at.x + off * 1.3, z = at.z + (k % 2) * .6, y = at.y - 2.1 - (k % 2) * .5, o = FILMS.figure(S, 'angel', x, y, z, Math.atan2(-(camP.z - z), camP.x - x)); L.doing(o, k % 2 ? 'praise' : 'bless'); if (o.userData.tk) { o.userData.tk.kind = 'angel'; o.userData.tk.light = i } MARK.tick.push(t => { o.position.y = y + .18 * Math.sin(t * 1.4 + k * 1.7) }) }
        out.figs[i] = { c: V(at.x, at.y - 1.1, at.z), d: V(camP.x - at.x, 0, camP.z - at.z).normalize() }; return
      }
      if (idx < 0) return;
      const base = r => String(r).replace(/\d+$/, ''), r0 = cast[idx][0], ks = [idx];
      if (/s$/.test(key) || key === 'people') cast.forEach((c, k) => { if (k !== idx && ks.length < 3 && (base(c[0]) === base(r0) || (base(r0) === 'shepherd' && c[0] === 'boy'))) ks.push(k) });
      cast.forEach((c, k) => { if (!ks.includes(k) && ks.length < 4 && ((c[0] === 'baby' || c[0] === 'child') && ks.some(j => Math.hypot(cast[j][1] - c[1], cast[j][2] - c[2]) < 1.2) || ((r0 === 'baby' || r0 === 'child') && c[0] === 'mary'))) ks.push(k) });
      const c0 = cast[idx], ox = c0[1], oz = c0[2], x = at.x + .9, z = at.z + 1.1, gy = groundAt(S, x, z, skip);
      const st = new T.Group(); st.position.set(x, gy, z); st.rotation.y = Math.atan2(camP.x - x, camP.z - z); st.scale.setScalar(.9); S.add(st);
      const rel = { cast: cast.map(c => [c[0], c[1] - ox, c[2] - oz]), props: (f.props || []).map(p => [p[0], p[1] - ox, p[2] - oz]) };
      const objs = ks.map(k => { const c = cast[k], o = FILMS.castIn(st, [c[0], c[1] - ox, c[2] - oz, c[3] == null ? 'cam' : c[3], c[4] === 'hide' ? 'stand' : (c[4] || 'stand'), c[5] || 0], rel); o.visible = true; L.doing(o, doingOf(f, k)); placed.add(c[0]); const e = o.userData.tk; if (e) { e.kind = 'story'; e.light = i } return o });
      (f.props || []).forEach(pr => { if (!SMALL.has(pr[0]) || !ks.some(k => Math.hypot(cast[k][1] - pr[1], cast[k][2] - pr[2]) < 1.4)) return; const o = FILMS.prop(st, [pr[0], pr[1] - ox, pr[2] - oz, pr[3] || 0, pr[4] || 1, pr[5] || 0]); FILMS.openProp(o.userData) });
      // Turn the little stage so the main person is seen three-quarters from the front, from the road camera.
      const yawCam = Math.atan2(-(camP.z - z), camP.x - x); st.rotation.y = yawCam - objs[0].rotation.y + (i % 2 ? .5 : -.5);
      st.traverse(n => skip.add(n)); st.updateMatrixWorld(true);
      const hc = objs[0].getWorldPosition(V(0, 0)); hc.y += 1.05 * .9 * objs[0].scale.x; const yw = st.rotation.y + objs[0].rotation.y + (i % 2 ? -.25 : .25); out.figs[i] = { c: hc, d: V(Math.cos(yw), 0, -Math.sin(yw)) };
    } catch (e) { window.ROAD_ERR = String(e && e.stack || e) } });
    // The family walking the road would be a second Mary or Joseph when one already stands at a light.
    if (road.kit !== 'christmas' && (placed.has('mary') || placed.has('joseph'))) for (const k of out.walkers || []) k.o.visible = false;
  }
  function nightTown(S, out) {
    S.updateMatrixWorld(true); const skip = new Set(), cam = out.cam.p, folk = ['man', 'woman', 'elder', 'man2', 'woman2', 'messenger'];
    [[-5.4, -16.6], [-7.6, -16.9], [-8.6, -23.4], [-10.6, -23.2]].forEach(([x, z], k) => { const g = new T.Group(); g.position.set(x, groundAt(S, x, z, skip), z); g.rotation.y = Math.atan2(cam.x - x, cam.z - z); S.add(g); const a = FILMS.figure(g, folk[k % 6], -.36, 0, 0, 0), b = FILMS.figure(g, folk[(k + 3) % 6], .36, 0, 0, Math.PI); L.doing(a, 'speak'); L.doing(b, k % 2 ? 'greet' : 'listen'); if (k % 2 === 0) FILMS.prop(g, ['lamp', 0, -.5, 0, .7]); g.traverse(n => skip.add(n)) });
  }
  function build(S, road, moments) { MARK.tick.length = 0; road = road || {}; const out = road.kit === 'christmas' ? christmas(S, road) : generic(S, road); if (road.kit === 'christmas') try { nightTown(S, out) } catch (e) { window.ROAD_ERR = String(e && e.stack || e) } try { people(S, out, road, moments) } catch (e) { window.ROAD_ERR = String(e && e.stack || e) } const t0 = out.tick; let tt = 0; out.tick = dt => { tt += dt; if (t0) t0(dt); for (const f of MARK.tick) f(tt) }; return out }
  return { build }
})();
