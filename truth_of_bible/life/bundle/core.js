// Walk with Jesus: the shared 3D pieces (people, animals, the stable, the star, glow sprites).
// The same wooden-figure look as the Christmas scene. Everything here is plain three.js r158.
'use strict';
const T = window.THREE;
const LIFE3D = (() => {
  const M = (c, o = {}) => new T.MeshStandardMaterial({ color: c, roughness: .82, ...o });
  // Flat-shaded pieces get real face normals instead of the GPU working them out per pixel: on some phones that sum
  // runs out of precision far away or on sharp screens and the piece turns black.
  const FLAT = new WeakMap(), flatGeo = g => { let f = FLAT.get(g); if (!f) { f = g.index ? g.toNonIndexed() : g.clone(); f.computeVertexNormals(); FLAT.set(g, f); if (typeof SHARED !== 'undefined' && SHARED.has(g)) SHARED.add(f) } return f };
  const add = (p, g, m, x = 0, y = 0, z = 0, s) => { if (m && (m.flatShading || (m.userData && m.userData.flat))) { m.userData.flat = true; if (m.flatShading) { m.flatShading = false; m.needsUpdate = true } g = flatGeo(g) } const o = new T.Mesh(g, m); o.position.set(x, y, z); if (s) o.scale.set(...s); o.castShadow = o.receiveShadow = true; p.add(o); return o };
  const ball = new T.SphereGeometry(1, 28, 20), box = new T.BoxGeometry(1, 1, 1), V = (x, y, z = 0) => new T.Vector3(x, y, z);
  const SHARED = new Set([ball, box]);
  // A limb, neck or trunk: a tube along points whose thickness changes from r0 to r1.
  function limb(pts, r0, r1, seg = 18) {
    const c = new T.CatmullRomCurve3(pts), g = new T.TubeGeometry(c, seg, 1, 12), p = g.attributes.position, q = V(0, 0), v = V(0, 0);
    for (let i = 0; i <= seg; i++) { c.getPointAt(i / seg, q); const r = r0 + (r1 - r0) * i / seg; for (let j = 0; j <= 12; j++) { const n = i * 13 + j; v.fromBufferAttribute(p, n).sub(q).multiplyScalar(r).add(q); p.setXYZ(n, v.x, v.y, v.z) } }
    g.computeVertexNormals(); return g
  }
  const lathe = a => new T.LatheGeometry(a.map(([x, y]) => new T.Vector2(x, y)), 28);
  function glowTex(stops, size = 256) { const c = document.createElement('canvas'); c.width = c.height = size; const x = c.getContext('2d'), g = x.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2); stops.forEach(([a, b]) => g.addColorStop(a, b)); x.fillStyle = g; x.fillRect(0, 0, size, size); return new T.CanvasTexture(c) }
  const soft = glowTex([[0, 'rgba(255,255,255,1)'], [.25, 'rgba(255,240,205,.55)'], [.6, 'rgba(255,205,130,.12)'], [1, 'rgba(255,200,120,0)']]);
  const sprite = (p, x, y, z, w, h, o = 1, c = 0xffffff) => { const s = new T.Sprite(new T.SpriteMaterial({ map: soft, color: c, transparent: true, opacity: o, blending: T.AdditiveBlending, depthWrite: false, fog: false })); s.position.set(x, y, z); s.scale.set(w, h, 1); p.add(s); return s };
  let seed = 5; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const reseed = n => { seed = n || 5 };
  const ez = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  const clamp01 = x => Math.min(1, Math.max(0, x));
  const seg = (p, a, b) => clamp01((p - a) / (b - a));


  // ---- Realism: noise, cloth/plaster/stone/sand textures drawn in code, image-based light, contact shadows ----
  const hsh = (x, y, z) => { let h = (x * 374761393 + y * 668265263 + z * 1274126177) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296 };
  const smt = t => t * t * (3 - 2 * t), lerp = (a, b, t) => a + (b - a) * t;
  function n3(x, y, z) { const X = Math.floor(x), Y = Math.floor(y), Z = Math.floor(z), u = smt(x - X), v = smt(y - Y), w = smt(z - Z); return lerp(lerp(lerp(hsh(X, Y, Z), hsh(X + 1, Y, Z), u), lerp(hsh(X, Y + 1, Z), hsh(X + 1, Y + 1, Z), u), v), lerp(lerp(hsh(X, Y, Z + 1), hsh(X + 1, Y, Z + 1), u), lerp(hsh(X, Y + 1, Z + 1), hsh(X + 1, Y + 1, Z + 1), u), v), w) }
  const fbm = (x, y, z, o = 4) => { let a = 0, k = .5, f = 1, t = 0; for (let i = 0; i < o; i++) { a += k * n3(x * f, y * f, z * f); t += k; k *= .5; f *= 2.03 } return a / t };
  // Tileable 2D noise for textures (period P cells).
  function n2(x, y, P) { const X = Math.floor(x), Y = Math.floor(y), u = smt(x - X), v = smt(y - Y), m = k => ((k % P) + P) % P, h = (a, b) => hsh(m(a), m(b), 7); return lerp(lerp(h(X, Y), h(X + 1, Y), u), lerp(h(X, Y + 1), h(X + 1, Y + 1), u), v) }
  const f2 = (x, y, P, o = 4) => { let a = 0, k = .5, t = 0; for (let i = 0; i < o; i++) { a += k * n2(x, y, P); t += k; x *= 2; y *= 2; P *= 2; k *= .5 } return a / t };
  const PAINT = {
    cloth: (u, v, X, Y) => .84 + .1 * f2(u * 6, v * 6, 6) + .05 * (((X >> 1) + (Y >> 1)) & 1) - .07 * f2(u * 3, v * 24, 3, 2),
    plaster: (u, v) => { const a = f2(u * 4, v * 4, 4), b = f2(u * 24, v * 24, 24, 2); return .78 + .18 * a + .08 * b - (f2(u * 3 + 9, v * 3, 3) > .66 ? .1 : 0) },
    stone: (u, v) => { const rv = v * 4, r = Math.floor(rv), uu = u * 2 + (r % 2) * .5, c = Math.floor(uu), fu = uu - c, fv = rv - r; if (fu < .025 || fu > .975 || fv < .05 || fv > .95) return .5 + .1 * f2(u * 32, v * 32, 32, 2); return .7 + .16 * hsh(c % 2, r, 3) + .12 * f2(u * 16, v * 16, 16) },
    sand: (u, v, X, Y) => .82 + .1 * f2(u * 12, v * 12, 12) + .05 * Math.sin((v * 5 + f2(u * 2, v * 2, 2) * 1.6) * 6.2832) + .07 * (hsh(X, Y, 3) - .5),
    grass: (u, v, X, Y) => .66 + .26 * f2(u * 8, v * 8, 8) + .16 * (hsh(X, Y, 5) - .5),
    wood: (u, v) => .74 + .1 * Math.sin((u * 12 + 2.5 * f2(u * 2, v * 3, 2)) * 6.2832) + .1 * f2(u * 4, v * 32, 4),
    bark: (u, v) => .62 + .26 * f2(u * 6, v * 20, 6) + .08 * Math.sin(v * 30 * 6.2832),
    hair: (u, v) => .72 + .28 * f2(u * 48, v * 3, 48, 2),
    skin: (u, v) => .94 + .06 * f2(u * 10, v * 10, 10),
    leaf: (u, v, X, Y) => .62 + .3 * f2(u * 16, v * 16, 16) + .12 * (hsh(X, Y, 9) - .5),
    thatch: (u, v) => .66 + .34 * f2(u * 3, v * 40, 3, 3),
  };
  const TX = {};
  function tex(kind, rx = 1, ry = 1) {
    const key = kind + ':' + rx + ':' + ry; if (TX[key]) return TX[key];
    let base = TX[kind];
    if (!base) { const n = 128, c = document.createElement('canvas'); c.width = c.height = n; const x = c.getContext('2d'), im = x.createImageData(n, n), f = PAINT[kind] || PAINT.plaster; for (let Y = 0; Y < n; Y++) for (let X = 0; X < n; X++) { const g = Math.max(0, Math.min(255, f(X / n, Y / n, X, Y) * 255)) | 0, i = (Y * n + X) * 4; im.data[i] = im.data[i + 1] = im.data[i + 2] = g; im.data[i + 3] = 255 } x.putImageData(im, 0, 0); base = TX[kind] = new T.CanvasTexture(c); base.wrapS = base.wrapT = T.RepeatWrapping; base.anisotropy = 4; base.userData.keep = 1 }
    if (rx === 1 && ry === 1) return base; const t = base.clone(); t.repeat.set(rx, ry); t.userData.keep = 1; t.needsUpdate = true; return (TX[key] = t)
  }
  // A material with a surface: the colour stays what it was, the texture adds grain and relief.
  const BUMP = { cloth: 1.2, plaster: 2.2, stone: 3, sand: 1.4, grass: 1.6, wood: 1.4, bark: 3, hair: 2, skin: .4, leaf: 1.6, thatch: 2.6 };
  function MT(c, kind, rep = [1, 1], o = {}) { const t = tex(kind, rep[0], rep[1]); return new T.MeshStandardMaterial({ color: new T.Color(c).multiplyScalar(1.16), roughness: .86, map: t, bumpMap: t, bumpScale: BUMP[kind] || 1, ...o }) }
  const MCACHE = {}; const MC = (k, f) => MCACHE[k] || (MCACHE[k] = f());
  const GC = {}; const G = (k, f) => { if (!GC[k]) { GC[k] = f(); SHARED.add(GC[k]) } return GC[k] };
  // A round thing pushed in and out by noise: rocks, hills, leaves. The same point always moves the same way, so there are no cracks.
  function lumpy(geo, amt, f = 1.6, sd = 0) { const p = geo.attributes.position, v = V(0, 0); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const k = 1 + amt * (fbm(v.x * f + sd, v.y * f, v.z * f, 3) - .5) * 2; p.setXYZ(i, v.x * k, v.y * k, v.z * k) } geo.computeVertexNormals(); return geo }
  // Light that comes from all around (sky above, warm ground below), so surfaces look round.
  const ENV = new Map();
  function env(R, kind = 'day') {
    if (!R) return null; let m = ENV.get(R); if (!m) ENV.set(R, m = {}); if (m[kind]) return m[kind];
    const P = { day: [0x9cc0ec, 0xf2e4c8, 0x8a7656, 1], dusk: [0x6a6a9a, 0xffbf86, 0x5a4034, .8], night: [0x1c2650, 0x5a4a72, 0x2a2018, .5], indoor: [0x2a2018, 0xffc488, 0x2a1d14, .55], heaven: [0xffe2b0, 0xfff3dc, 0x8a789a, 1], festival: [0x9cc0ec, 0xf2e4c8, 0x8a7656, 1.05], storm: [0x4a525c, 0x7a8290, 0x3a3a34, .55], sorrow: [0xb8bcc2, 0xd0d2d4, 0x6a6660, .8], darkness: [0x1a0c0a, 0x6a2a1a, 0x1a100a, .4], dawn: [0x7a7ab0, 0xffc8a0, 0x6a5a5a, .9] }[kind] || [0x9cc0ec, 0xf2e4c8, 0x8a7656, 1];
    const sc = new T.Scene(), g = new T.SphereGeometry(10, 32, 16), cs = [], top = new T.Color(P[0]), hor = new T.Color(P[1]), bot = new T.Color(P[2]), c = new T.Color(), q = g.attributes.position;
    for (let i = 0; i < q.count; i++) { const h = q.getY(i) / 10; if (h > 0) c.copy(hor).lerp(top, Math.pow(h, .6)); else c.copy(hor).lerp(bot, Math.min(1, -h * 3)); c.multiplyScalar(P[3]); cs.push(c.r, c.g, c.b) }
    g.setAttribute('color', new T.Float32BufferAttribute(cs, 3)); sc.add(new T.Mesh(g, new T.MeshBasicMaterial({ vertexColors: true, side: T.BackSide })));
    const sun = new T.Mesh(new T.SphereGeometry(1.6, 16, 8), new T.MeshBasicMaterial({ color: new T.Color(P[1]).multiplyScalar(5 * P[3]) })); sun.position.set(5, 6, 5); sc.add(sun);
    const pm = new T.PMREMGenerator(R), t = pm.fromScene(sc, .03).texture; pm.dispose(); g.dispose(); sun.geometry.dispose(); return (m[kind] = t)
  }
  // A soft dark patch on the ground under a person or animal: it makes them stand on the ground instead of floating.
  const blobTex = glowTex([[0, 'rgba(0,0,0,.62)'], [.45, 'rgba(0,0,0,.3)'], [1, 'rgba(0,0,0,0)']], 128); blobTex.userData.keep = 1;
  const blobG = new T.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), blobM = new T.MeshBasicMaterial({ map: blobTex, transparent: true, depthWrite: false });
  let BLOBS = [], LIVE = [], TK = [], FX = [], NOW = 0, LASTT = 0;
  const CAM = new T.Vector3(0, 8, 22), TV = new T.Vector3();
  // Things you can touch on the road: people, animals, trees, houses... Each answers in its own way.
  function touch(o, kind, opts) { const e = Object.assign({ o, kind, t0: -99, n: 0, y: .5, r: .8 }, opts || {}); o.userData.tk = e; TK.push(e); return e }
  const since = e => e ? NOW - e.t0 : 99;
  function poke(e, pt) { e.t0 = NOW; e.n++; if (e.a) { e.a.pk = NOW; e.a.kid = e.a.kid || e.kind === 'child' } if (e.on) try { e.on(e, pt) } catch (_) { } }
  // Little bursts: leaves falling, water splashing, sparks, a ripple on the water.
  const ringG = new T.RingGeometry(.8, 1, 32).rotateX(-Math.PI / 2);
  function burst(S, p, kind, n) {
    const C = { leaf: [0x5f9a40, .16, 1, 2.2], splash: [0xdff2ff, .14, 2.6, 1.1], spark: [0xffc24a, .18, 2.2, 1.2], gold: [0xffe08a, .2, 1.6, 1.4], feather: [0xf4efe6, .14, .8, 2.4], grain: [0xe8d49a, .08, 1.4, .9] }[kind];
    if (kind === 'ring') { const m = new T.Mesh(ringG, new T.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: .7, depthWrite: false })); m.position.copy(p); m.scale.setScalar(.1); S.add(m); FX.push({ s: m, ring: 1, age: 0, life: 1.6 }); return }
    if (!C) return; for (let i = 0; i < (n || 10); i++) { const s = sprite(S, p.x, p.y, p.z, C[1], C[1], 1, C[0]); if (kind === 'leaf' || kind === 'feather' || kind === 'grain') s.material.blending = T.NormalBlending; const a = rnd() * 6.283, u = .4 + rnd() * .8; FX.push({ s, v: new T.Vector3(Math.cos(a) * u * (kind === 'leaf' ? .5 : 1), C[2] * (.5 + rnd() * .6), Math.sin(a) * u * (kind === 'leaf' ? .5 : 1)), g: kind === 'leaf' || kind === 'feather' ? .9 : 5, age: 0, life: C[3] * (.7 + rnd() * .5), sway: kind === 'leaf' || kind === 'feather' ? rnd() * 6 : 0 }) }
  }
  function fxTick(dt) { for (let i = FX.length - 1; i >= 0; i--) { const f = FX[i]; f.age += dt; const q = f.age / f.life; if (q >= 1 || !f.s.parent) { if (f.s.parent) f.s.parent.remove(f.s); f.s.material.dispose(); FX.splice(i, 1); continue } if (f.ring) { f.s.scale.setScalar(.15 + q * 1.4); f.s.material.opacity = .7 * (1 - q); continue } f.v.y -= f.g * dt; if (f.sway) { f.v.y = Math.max(f.v.y, -.45); f.s.position.x += Math.sin(f.age * 4 + f.sway) * .01 } f.s.position.addScaledVector(f.v, dt); f.s.material.opacity = Math.min(1, (1 - q) * 2) } }
  // A person you touched turns to you and waves; a child jumps and cheers.
  function react(a, t, e) {
    const k = Math.min(1, e / .3) * Math.min(1, Math.max(0, (2.8 - e) / .45)), A = a.arms.slice(0, a.na), Rt = A[1], H = a.hd, mix = (o, v) => o + (v - o) * k;
    a.bd.updateMatrixWorld(); const v = a.bd.worldToLocal(TV.copy(CAM)); v.x -= H.position.x; v.y -= H.position.y; v.z -= H.position.z;
    H.rotation.y = mix(H.rotation.y, Math.max(-1.2, Math.min(1.2, Math.atan2(-v.z, v.x)))); H.rotation.z = mix(H.rotation.z, Math.max(-.4, Math.min(.5, Math.atan2(v.y, Math.hypot(v.x, v.z)))) * .7);
    if (a.kid) { a.bd.position.y = .2 * Math.abs(Math.sin(e * 7)) * k; A.forEach((m, i) => { m.rotation.z = mix(m.rotation.z, 2.2 + .35 * Math.sin(e * 13 + i * 3)) }) }
    else if (Rt) { Rt.rotation.z = mix(Rt.rotation.z, 2.3 + .4 * Math.sin(e * 10)); a.bd.position.y = mix(a.bd.position.y, 0) }
  }
  function blob(p, o, w = .9) { const m = new T.Mesh(blobG, blobM); m.position.set(o.position.x, .015, o.position.z); m.scale.set(w, 1, w); m.renderOrder = 1; p.add(m); BLOBS.push([o, m, w]); return m }
  // Every frame: people breathe and look around a little, and their shadows follow them.
  function idle(t) {
    const dt = Math.max(0, Math.min(.05, t - LASTT)); LASTT = t; NOW = t; fxTick(dt);
    for (const a of LIVE) { const p = a.ph; a.bd.scale.y = 1 + .009 * Math.sin(t * 1.6 + p); a.hd.rotation.y = .16 * Math.sin(t * .29 + p) * Math.sin(t * .11 + p * 2); a.hd.rotation.z = .05 * Math.sin(t * .43 + p); a.hd.rotation.x = .03 * Math.sin(t * .37 + p * 3); a.arms.forEach((m, i) => { m.rotation.z = .035 * Math.sin(t * .8 + p + i * 1.3); if (i < a.na) m.rotation.y = 0 }); if (a.act) doAct(a, t, p); if (a.pk != null) { const e = t - a.pk; if (e > 2.8) { a.pk = null; if (!a.act || !/praise|bless|walk|run|carry|walktalk/.test(a.act)) a.bd.position.y = 0 } else react(a, t, e) } }
    // Trees shake when touched; sheep hop.
    for (const e of TK) { const q = t - e.t0; if (q > 1.6 || q < 0) continue; if (e.kind === 'tree') { const d = 1 - q / 1.6; e.o.rotation.z = .07 * Math.sin(q * 26) * d; e.o.rotation.x = .05 * Math.sin(q * 21 + 1) * d } else if (e.hop) e.hop.position.y = .14 * Math.abs(Math.sin(q * 9)) * (1 - q / 1.6) }
    for (const [o, b, w] of BLOBS) { b.position.x = o.position.x; b.position.z = o.position.z; const k = clamp01(1 - Math.max(0, o.position.y) / 1.6), s = w * (.55 + .45 * k); b.visible = o.visible && k > .05; b.scale.set(s, 1, s) }
  }
  // What a person keeps doing while you look at the road from far away: writing, reading, speaking, bowing, praising...
  function doAct(a, t, p) {
    const A = a.arms.slice(0, a.na), Lf = A[0], Rt = A[1], H = a.hd, B = a.bd, up = v => A.forEach(m => { m.rotation.z = v });
    switch (a.act) {
      case 'write': if (Rt) { Rt.rotation.z = .32 + .07 * Math.sin(t * 8 + p); Rt.rotation.y = .14 * Math.sin(t * 3.3 + p) } if (Lf) Lf.rotation.z = .28; H.rotation.z = -.32 + .04 * Math.sin(t * .7 + p); H.rotation.y *= .3; break;
      case 'read': up(.42 + .03 * Math.sin(t * 1.1 + p)); H.rotation.z = -.3; H.rotation.y = .14 * Math.sin(t * .5 + p); break;
      case 'speak': { const s1 = Math.max(0, Math.sin(t * 2.1 + p)), s2 = Math.max(0, Math.sin(t * 1.6 + p + 2)); if (Rt) Rt.rotation.z = .2 + .8 * s1; if (Lf) Lf.rotation.z = .12 + .5 * s2; H.rotation.z = .07 * Math.sin(t * 4.1 + p); break }
      case 'greet': if (Rt) Rt.rotation.z = .55 + .45 * (.5 + .5 * Math.sin(t * 1.4 + p)); if (Lf) Lf.rotation.z = .3; break;
      // Moods for people talking on the map: amazed, glad (clapping), thinking (hand at the chin), unsure (shrug), sad,
      // nodding along, and telling a story with big hands.
      case 'wow': { const s2 = .5 + .5 * Math.sin(t * 2.6 + p); up(.95 + .25 * s2); H.rotation.z = .2; B.rotation.z = .08; B.position.y = .02 * s2; break }
      case 'joy': { const s2 = Math.sin(t * 9 + p); if (Rt) Rt.rotation.z = .9 + .18 * s2; if (Lf) Lf.rotation.z = .9 - .18 * s2; B.position.y = .035 * Math.abs(Math.sin(t * 4.5 + p)); H.rotation.z = .12; break }
      case 'think': if (Rt) Rt.rotation.z = 1.05 + .05 * Math.sin(t * .9 + p); if (Lf) Lf.rotation.z = .35; H.rotation.z = -.16; H.rotation.y = .18 * Math.sin(t * .5 + p); break;
      case 'doubt': { const s2 = .5 + .5 * Math.sin(t * 1.7 + p); up(.5 + .25 * s2); H.rotation.y = .3 * Math.sin(t * 1.1 + p); H.rotation.z = .1 * s2; break }
      case 'sad': up(.08); H.rotation.z = -.3; B.rotation.z = -.08; break;
      case 'nod': H.rotation.z = -.05 + .16 * Math.max(0, Math.sin(t * 3.2 + p)); up(.15); break;
      case 'tell': { const s1 = Math.max(0, Math.sin(t * 2.4 + p)), s2 = Math.max(0, Math.sin(t * 1.9 + p + 2)); if (Rt) Rt.rotation.z = .3 + 1.1 * s1; if (Lf) Lf.rotation.z = .2 + .8 * s2; H.rotation.z = .1 * Math.sin(t * 3.3 + p); B.rotation.z = .05 * s1; break }
      case 'listen': H.rotation.z = -.04 + .09 * Math.max(0, Math.sin(t * 1.5 + p)); up(.12); break;
      case 'bow': case 'pray': { const b = .5 + .5 * Math.sin(t * .8 + p); B.rotation.z = -(a.act === 'bow' ? .26 : .1) * b; up(.38 + .14 * b); H.rotation.z = -.22 * b; break }
      case 'kneel': B.rotation.z = -.16 - .1 * (.5 + .5 * Math.sin(t * .7 + p)); up(.5); H.rotation.z = -.15; break;
      case 'praise': { const u = .5 + .5 * Math.sin(t * 1.8 + p); up(1.25 + .2 * u); H.rotation.z = .25; B.position.y = .03 * u; break }
      case 'bless': if (Rt) Rt.rotation.z = 1.15 + .15 * Math.sin(t * 1.5 + p); if (Lf) Lf.rotation.z = .2; B.position.y = .05 * Math.sin(t * 1.4 + p); break;
      case 'hold': up(.32); B.rotation.x = .05 * Math.sin(t * 1.2 + p); H.rotation.z = -.22; break;
      case 'walk': { const s2 = Math.sin(t * 3.6 + p); A.forEach((m, i) => { m.rotation.z = .22 * s2 * (i ? 1 : -1) }); B.position.y = .025 * Math.abs(s2); break }
      case 'look': H.rotation.y = .6 * Math.sin(t * .7 + p); break;
      case 'point': if (Lf) { Lf.rotation.y = .95; Lf.rotation.z = .45 + .06 * Math.sin(t * 1.3 + p) } H.rotation.y = .25; break;
      case 'raise': A.forEach((m, i) => { m.rotation.y = i ? -.55 : .55; m.rotation.z = 1.2 + .08 * Math.sin(t * .9 + p) }); H.rotation.z = .28; break;
      case 'row': { const s2 = Math.sin(t * 2.4); up(.45 + .3 * s2); B.rotation.z = -.12 * s2; break }
      case 'cast': { const s2 = Math.max(0, Math.sin(t * .9 + p)); up(.3 + 1.1 * s2 * s2); B.rotation.z = -.1 + .15 * s2; break }
      case 'fish': up(.55); H.rotation.z = -.12; break;
      case 'draw': { const s2 = Math.sin(t * 2.2 + p); if (Rt) Rt.rotation.z = 1 + .5 * s2; if (Lf) Lf.rotation.z = 1 - .5 * s2; B.rotation.z = -.08; H.rotation.z = -.2; break }
      case 'carry': { const s2 = Math.sin(t * 3.4 + p); if (Rt) Rt.rotation.z = 2.3; if (Lf) Lf.rotation.z = .2 * s2; B.position.y = .02 * Math.abs(s2); H.rotation.y = 0; H.rotation.z = 0; break }
      case 'walktalk': { const s2 = Math.sin(t * 3.6 + p); if (Lf) Lf.rotation.z = .2 * s2; if (Rt) Rt.rotation.z = .3 + .5 * Math.max(0, Math.sin(t * 2 + p)); B.position.y = .025 * Math.abs(s2); H.rotation.y = .5; break }
      case 'run': { const s2 = Math.sin(t * 9 + p); A.forEach((m, i) => { m.rotation.z = .5 * s2 * (i ? 1 : -1) + .3 }); B.position.y = .06 * Math.abs(s2); H.rotation.z = .1; break }
    }
  }
  const headOf = o => { const a = LIVE.find(x => x.g === o); return a ? a.hd : o };
  function doing(o, kind) { const a = LIVE.find(x => x.g === o); if (a) a.act = kind || null }
  const rootOf = o => { while (o.parent) o = o.parent; return o };
  function forget(root) { LIVE = LIVE.filter(a => rootOf(a.g) !== root); BLOBS = BLOBS.filter(b => rootOf(b[0]) !== root); TK = TK.filter(e => rootOf(e.o) !== root); FX = FX.filter(f => { if (rootOf(f.s) === root) { f.s.material.dispose(); return false } return true }) }
  function merge(list) { const pos = [], nor = []; for (let g of list) { if (g.index) g = g.toNonIndexed(); pos.push(...g.attributes.position.array); nor.push(...g.attributes.normal.array) } const m = new T.BufferGeometry(); m.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); m.setAttribute('normal', new T.Float32BufferAttribute(nor, 3)); return m }

  const skin = M(0xb07a55), gold = M(0xffc24a, { metalness: .8, roughness: .26 }), dark = M(0x2b1d18), wood = MT(0x7a5236, 'wood', [1, 2], { roughness: .9 });

  // A person of first-century Judea and Galilee: a tunic of wool or linen (to the ankles, or to the knees with legs and sandals),
  // belt, sleeves and hands, a head with face, eyes, brows, nose, ears, hair and beard, and what they wear on top.
  // Faces +x; face(o,a) turns them. The inner groups (body, head, arms) move by themselves, so acts can still move the whole person.
  // Options (all optional):
  //   age: 'child' | 'young' | 'adult' | 'elder'       skin: 0-5      hair: 'short' | 'curly' | 'long' | 'bald'   hairC: 'black' | 'brown' | 'grey' | 'white'
  //   beard: a material (old way) or true; beardS: 'short' | 'full' | 'long'; beardC: a colour (string or number)
  //   dress: 'long' | 'work' | 'short' | 'roman' | 'priest' | 'highpriest'
  //   head: 'cloth' (head cloth tied with a cord) | 'turban' | 'priest' | 'helmet' | 'diadem' | 'veil' | 'shawl'; cloth, band: colours
  //   mantle: colour (outer cloak over one shoulder), tassels: true | 'long', trim: colour; tefillin, scroll, net, shield, staff, spear
  //   Old options still work: veil, turban (becomes a head cloth unless wrap is set), mitre (a priest), helmet (a Roman soldier),
  //   crown, halo, wings, cape, sash, arms: 0. A light beard makes an elder.
  const SKINS = [0xc08d66, 0xb07a55, 0xa8754e, 0x9e6a47, 0x8d5a3b, 0x74492f];
  const HAIRS = { black: 0x1c130e, brown: 0x3a2418, grey: 0x8f8a84, white: 0xe2ded6 };
  const P_LONG = [[0, 0], [.35, 0], [.37, .035], [.32, .36], [.27, .7], [.25, .82], [.265, 1.0], [.27, 1.1], [.21, 1.21], [.09, 1.28], [0, 1.29]];
  const P_SHORT = [[0, .42], [.31, .42], [.32, .45], [.28, .62], [.25, .82], [.265, 1.0], [.27, 1.1], [.21, 1.21], [.09, 1.28], [0, 1.29]];
  const robeGeo = short => G(short ? 'robeS' : 'robe', () => {
    const prof = short ? P_SHORT : P_LONG, fold = short ? .04 : .07, y0 = prof[0][1];
    const g = new T.LatheGeometry(prof.map(([x, y]) => new T.Vector2(x, y)), 56), p = g.attributes.position, v = V(0, 0);
    for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const r = Math.hypot(v.x, v.z); if (r < 1e-4) continue; const a = Math.atan2(v.z, v.x), h = clamp01(1 - (v.y - y0) / (1.05 - y0)), f = 1 + fold * h * (Math.sin(a * 9) + .5 * Math.sin(a * 19 + 1.3)) + .015 * Math.sin(a * 5 + v.y * 6); p.setXYZ(i, v.x * f, v.y < y0 + .04 && !short ? v.y + .012 * Math.sin(a * 13) : v.y, v.z * f) }
    g.computeVertexNormals(); return g
  });
  const part = (key, prof, a0, len, seg = 36) => G(key, () => new T.LatheGeometry(prof.map(([x, y]) => new T.Vector2(x, y)), seg, a0, len));
  const SLEEVE = q => G('sleeve' + q, () => limb([V(0, 0, 0), V(.1, -.19, q * .03), V(.27, -.21, -q * .07), V(.36, -.18, -q * .15)], .062, .082, 14));
  function wingGeo() { return G('wing', () => { const s = new T.Shape(); s.moveTo(0, 0); s.bezierCurveTo(-.1, .35, -.35, .8, -.82, 1.02); s.lineTo(-.7, .82); s.lineTo(-.78, .7); s.lineTo(-.62, .55); s.lineTo(-.7, .42); s.lineTo(-.5, .3); s.lineTo(-.56, .16); s.bezierCurveTo(-.4, .05, -.2, -.02, 0, 0); return new T.ExtrudeGeometry(s, { depth: .025, bevelEnabled: true, bevelThickness: .01, bevelSize: .012, bevelSegments: 1, curveSegments: 10 }) }) }
  const fine = o => { o.castShadow = false; return o };
  const wool = (c, rep = [7, 3], o) => MT(c, 'cloth', rep, { roughness: .95, ...o });
  const steel = () => MC('steel', () => M(0xb9bec4, { metalness: .85, roughness: .32 })), bronze = () => MC('bronze', () => M(0xb08a3a, { metalness: .8, roughness: .3 }));
  const goldW = () => MC('goldw', () => M(0xffc24a, { metalness: .85, roughness: .22 }));
  let netM = null;
  function netMat() {
    if (netM) return netM; const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'); x.strokeStyle = '#e8dcc0'; x.lineWidth = 3;
    for (let i = 0; i <= 128; i += 16) { x.beginPath(); x.moveTo(i, 0); x.lineTo(i, 128); x.stroke(); x.beginPath(); x.moveTo(0, i); x.lineTo(128, i); x.stroke() }
    const t = new T.CanvasTexture(c); t.wrapS = t.wrapT = T.RepeatWrapping; t.repeat.set(3, 3);
    return netM = new T.MeshStandardMaterial({ map: t, alphaTest: .4, transparent: true, side: T.DoubleSide, roughness: 1, color: 0xd8cba8 })
  }
  const lightBeard = m => { if (!m || !m.color) return false; const h = {}; m.color.getHSL(h); return h.l > .6 };
  function person(p, x, y, z, s, robe, o = {}) {
    const g = new T.Group(); g.position.set(x, y, z); g.scale.setScalar(s); p.add(g);
    const near = s >= .5; // small details (tassels, sandal straps) only where they can be seen
    // Old options become the new looks.
    const elderly = o.age === 'elder' || (o.age == null && lightBeard(o.beard));
    const age = o.age || (elderly ? 'elder' : 'adult'), child = age === 'child', elder = age === 'elder', young = age === 'young';
    const dress = o.dress || (o.helmet ? 'roman' : o.mitre ? 'priest' : 'long');
    const roman = dress === 'roman', priest = dress === 'priest' || dress === 'highpriest', short = !o.wings && (child || roman || dress === 'work' || dress === 'short');
    const head = o.head || (o.helmet ? 'helmet' : o.mitre ? 'priest' : o.veil ? 'veil' : o.turban ? (o.wrap ? 'turban' : 'cloth') : null);
    const covered = head === 'veil' || head === 'shawl';
    const bd = new T.Group(); g.add(bd);
    if (child) bd.scale.set(.92, .8, .92);
    if (elder) bd.rotation.z = -.06;
    const m = wool(priest ? 0xf4f0e6 : robe, [7, 3]);
    const tone = o.skin ?? ((robe >>> 3) % 6), sk = MC('skin' + tone, () => MT(SKINS[tone] ?? SKINS[1], 'skin', [2, 2], { roughness: .6 }));
    const hc = o.hairC || (elder ? 'grey' : tone % 3 === 1 ? 'brown' : 'black'), hairM = MC('hair' + hc, () => MT(HAIRS[hc] ?? hc, 'hair', [2, 2], { roughness: .92 }));
    const leather = MC('leather', () => MT(0x4a3020, 'wood', [1, 1], { roughness: .7 })), eyeW = MC('eyew', () => new T.MeshStandardMaterial({ color: 0xeee6da, roughness: .3 })), eyeD = MC('eyed', () => new T.MeshStandardMaterial({ color: 0x1a120e, roughness: .15 }));
    const rb = add(bd, robeGeo(short), m); rb.scale.set(.8, 1, 1); rb.rotation.y = (rnd() - .5) * .5;
    add(bd, ball, m, 0, 1.12, 0, [.19, .14, .285]);
    // Feet: sandals; priests serve barefoot. Short tunics show the legs.
    if (short) for (const q of [-1, 1]) {
      add(bd, G('leg', () => limb([V(0, .5, 0), V(.01, .25, 0), V(0, .07, 0)], .056, .044, 8)), sk, 0, 0, q * .1);
      if (roman) add(bd, G('greave', () => new T.CylinderGeometry(.06, .052, .26, 14)), bronze(), .005, .22, q * .1);
      fine(add(bd, ball, leather, .06, .03, q * .1, [.11, .032, .055]));
      if (near) fine(add(bd, G('strap', () => new T.TorusGeometry(.05, .009, 6, 16).rotateX(Math.PI / 2)), leather, 0, .1, q * .1));
    } else for (const q of [-1, 1]) fine(add(bd, ball, priest ? sk : leather, .2, .03, q * .1, [.09, .032, .05]));
    // Belt: leather, a rope for workers, a wide woven sash for priests.
    if (!o.sash && !o.cape && !o.wings && !roman && !priest) { const bc = o.belt ?? (dress === 'work' ? 0xb8a47a : new T.Color(robe).multiplyScalar(.5).getHex()); const r = add(bd, G('belt', () => new T.TorusGeometry(.238, .02, 8, 40)), MC('belt' + bc, () => wool(bc, [10, 1])), 0, .82, 0); r.rotation.x = 1.57; r.scale.set(.86, 1, 1) }
    if (priest) { const sc = o.sash || 0x3a4f9a, sm = MC('psash' + sc, () => wool(sc, [10, 1])); const r = add(bd, G('pbelt', () => new T.TorusGeometry(.238, .045, 8, 40)), sm, 0, .82, 0); r.rotation.x = 1.57; r.scale.set(.86, 1, 1); for (const q of [-1, 1]) add(bd, G('sashend', () => limb([V(.2, .8, 0), V(.23, .55, 0), V(.22, .35, 0)], .03, .025, 6)), sm, 0, 0, q * .05) }
    else if (o.sash) { const r = add(bd, G('sash', () => new T.TorusGeometry(.238, .028, 8, 40)), wool(o.sash, [10, 1]), 0, .8, 0); r.rotation.x = 1.57; r.scale.set(.86, 1, 1) }
    // Mantle: the outer cloak, over the back and one shoulder, with blue-threaded tassels at its corners (Numbers 15:38).
    if (o.mantle && !roman) {
      const mm = wool(o.mantle, [6, 3], { side: T.DoubleSide });
      add(bd, part(short ? 'mantleS' : 'mantle', [[.17, 1.25], [.27, 1.13], [.3, .9], [.33, .6], [.35, short ? .5 : .32]], Math.PI / 2 + .75, Math.PI * 2 - 1.5), mm, -.05, 0, 0).scale.set(.9, 1, 1);
      add(bd, G('drape', () => limb([V(.3, .6, -.26), V(.37, .85, -.1), V(.31, 1.08, .13), V(.1, 1.26, .24)], .13, .1, 16)), mm).scale.set(.62, 1, 1);
      if (o.trim) add(bd, G('trim', () => limb([V(.36, .6, -.38), V(.44, .85, -.2), V(.37, 1.08, .04), V(.14, 1.28, .16)], .02, .02, 14)), M(o.trim, { metalness: .6, roughness: .35 })).scale.set(.62, 1, 1);
      if (o.tassels && near) { const tl = o.tassels === 'long' ? .22 : .12, tw = MC('tassel', () => M(0xe8e0cc)), tb = MC('tblue', () => M(0x2a4f8f)), yb = short ? .52 : .36; for (const q of [-1, 1]) for (const k of [0, 1]) fine(add(bd, G('tassel' + tl, () => limb([V(0, 0, 0), V(.01, -tl, 0)], .012, .009, 3)), k ? tb : tw, .22 - k * .07, yb, q * (.27 + k * .04))) }
    }
    // Roman soldier: iron strips on the body, shoulder plates, a skirt of leather strips, a red cloak.
    if (roman) {
      for (let i = 0; i < 5; i++) { const r = add(bd, G('lor' + i, () => new T.TorusGeometry(.262 - i * .004, .03, 6, 36)), steel(), 0, .86 + i * .065, 0); r.rotation.x = 1.57; r.scale.set(.86, 1, 1) }
      for (const q of [-1, 1]) add(bd, G('pauld', () => new T.SphereGeometry(.13, 16, 10, 0, Math.PI * 2, 0, 1.3)), steel(), 0, 1.17, q * .21).scale.set(1, .7, 1);
      if (near) for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2; fine(add(bd, box, leather, Math.cos(a) * .22, .68, Math.sin(a) * .26, [.07, .16, .012])).rotation.y = -a + Math.PI / 2 }
      add(bd, part('rcloak', [[.2, 1.22], [.3, .95], [.36, .5], [.38, .42]], Math.PI / 2 + .9, Math.PI * 2 - 1.8), MC('rcloak' + (o.cape || 0x8a1f22), () => wool(o.cape || 0x8a1f22, [6, 3], { side: T.DoubleSide })), -.07, 0, 0);
    }
    // High priest: blue robe under a gold ephod and the breastplate of twelve stones (Exodus 28).
    if (dress === 'highpriest') {
      add(bd, part('hpblue', [[.262, 1.2], [.28, .95], [.29, .62]], 0, Math.PI * 2, 40), MC('hpblue', () => wool(0x2c3f86, [6, 2])), 0, 0, 0).scale.set(.83, 1, 1);
      add(bd, part('ephod', [[.272, 1.16], [.285, .9], [.29, .72]], 0, Math.PI * 2, 40), MC('ephod', () => M(0xc9a24a, { metalness: .5, roughness: .45 })), 0, 0, 0).scale.set(.85, 1, 1);
      fine(add(bd, box, MC('bplate', () => M(0xd8b45a, { metalness: .7, roughness: .3 })), .235, 1.02, 0, [.02, .2, .17]));
      [0xb5303f, 0x2f8a5a, 0xd9b23a, 0x2f62b5, 0x7a3fa0, 0xe8e0d0, 0xc0603a, 0x3a9a9a, 0x9a3a6a, 0xd0c040, 0x3a5aa0, 0x6aa04a].forEach((c, i) => fine(add(bd, box, MC('gem' + c, () => M(c, { roughness: .2, metalness: .1 })), .248, 1.09 - Math.floor(i / 3) * .045, (i % 3 - 1) * .05, [.012, .034, .036])));
    }
    if (o.cape && !roman) add(bd, part('cape', [[.2, 1.22], [.3, .95], [.36, .5], [.4, .04]], Math.PI / 2 + .8, Math.PI * 2 - 1.6), wool(o.cape, [6, 3], { side: T.DoubleSide }), -.06, 0, 0);
    // Neck and head. Children have a bigger head for their size.
    add(bd, G('neck', () => limb([V(0, 1.18, 0), V(.03, 1.38, 0)], .056, .05, 4)), sk);
    const hd = new T.Group(); hd.position.set(.03, 1.335, 0); bd.add(hd);
    if (child) hd.scale.set(.98, .98 / .8, .98); else hd.scale.setScalar(.8);
    add(hd, ball, sk, 0, .13, 0, [.165, .2, .158]); add(hd, ball, sk, .045, .06, 0, [.128, .11, .124]);
    fine(add(hd, G('nose', () => new T.ConeGeometry(.026, .075, 10).rotateZ(-Math.PI / 2)), sk, .178, .115, 0));
    const brow = elder ? MC('browW', () => M(0xd8d2c8)) : hairM;
    for (const q of [-1, 1]) { fine(add(hd, ball, sk, -.005, .12, q * .156, [.026, .044, .02])); fine(add(hd, ball, eyeW, .141, .152, q * .058, [.022, .016, .021])); fine(add(hd, ball, eyeD, .159, .152, q * .058, [.011, .013, .011])); fine(add(hd, box, brow, .157, .188, q * .058, [.014, .013, .05])).rotation.x = q * .12 }
    // Hair: short, curly, long, or a bald crown with a fringe.
    const hair = o.hair || (elder && !covered && !head ? 'bald' : 'short');
    if (!head || head === 'diadem') {
      if (hair === 'bald') add(hd, ball, hairM, -.05, .1, 0, [.14, .1, .162]);
      else { add(hd, ball, hairM, -.028, .16, 0, [.162, .19, .166]); if (hair === 'curly') for (let i = 0; i < 16; i++) { const a = i * 2.4; fine(add(hd, ball, hairM, -.05 + Math.cos(a) * .06, .25 + Math.sin(i) * .05, Math.sin(a) * .126, [.05, .05, .05])) } if (hair === 'long') add(hd, ball, hairM, -.1, -.02, 0, [.11, .24, .15]) }
    } else if (covered) add(hd, ball, hairM, .05, .26, 0, [.07, .035, .1]);
    // Beard: none for women, children and Roman soldiers.
    const bc = o.beardC != null ? MC('bdc' + o.beardC, () => MT(HAIRS[o.beardC] ?? new T.Color(o.beardC).getHex(), 'hair', [2, 2], { roughness: .92 })) : (o.beard && o.beard.isMaterial ? o.beard : elder ? MC('hairwhite', () => MT(HAIRS.white, 'hair', [2, 2], { roughness: .92 })) : hairM);
    const bs = covered || child || roman ? null : o.beardS || (o.beard || o.beardC != null ? (elder ? 'long' : young ? 'short' : 'full') : null);
    if (bs === 'short') add(hd, ball, bc, .07, .05, 0, [.115, .09, .13]);
    if (bs === 'full') { add(hd, ball, bc, .085, .025, 0, [.105, .14, .128]); fine(add(hd, box, bc, .16, .085, 0, [.022, .022, .1])) }
    if (bs === 'long') { add(hd, ball, bc, .085, -.02, 0, [.1, .21, .12]); add(hd, ball, bc, .11, -.15, 0, [.06, .12, .07]); fine(add(hd, box, bc, .16, .085, 0, [.022, .022, .1])) }
    // What they wear on the head.
    if (covered) { const vc = o.veil ?? 0xd9c9a6, v = wool(vc, [5, 3], { side: T.DoubleSide }); add(hd, ball, v, -.05, .15, 0, [.2, .238, .206]); add(bd, part(head === 'shawl' ? 'shawl' : 'veil', [[.13, 1.5], [.215, 1.28], [.29, 1.0], [.33, .72], [.35, head === 'shawl' ? .7 : .55]], Math.PI / 2 + .75, Math.PI * 2 - 1.5, 30), v, -.06, 0, 0).scale.set(.9, 1, 1) }
    if (head === 'cloth') { const cc = o.cloth ?? o.turban ?? 0xd8ccb0, c = wool(cc, [5, 3], { side: T.DoubleSide }); add(hd, ball, c, -.04, .17, 0, [.19, .2, .19]); add(hd, part('hcloth', [[.16, .2], [.2, -.05], [.23, -.3]], Math.PI / 2 + 1.1, Math.PI * 2 - 2.2, 24), c, -.05, 0, 0); const bn = o.band ?? 0x4a3020, b = add(hd, G('band', () => new T.TorusGeometry(.172, .02, 8, 30)), MC('band' + bn, () => wool(bn, [6, 1])), -.03, .22, 0); b.rotation.x = 1.57; b.rotation.y = -.15 }
    if (head === 'turban' || head === 'priest') { const t = wool(head === 'priest' ? (o.mitre ?? 0xf4f0e6) : (o.cloth ?? o.turban ?? 0xd8ccb0), [8, 2]), n = head === 'priest' ? 4 : 2; for (let i = 0; i < n; i++) { const w = add(hd, G('tbw' + i, () => new T.TorusGeometry(.155 - i * .012, .066, 10, 30)), t, -.015, .2 + i * .06, 0); w.rotation.x = 1.57 + (i % 2 ? -.1 : .12) } add(hd, ball, t, -.015, .2 + n * .06, 0, [.13, .08, .13]) }
    if (dress === 'highpriest') fine(add(hd, box, goldW(), .17, .29, 0, [.015, .045, .14]));
    if (o.tefillin) fine(add(hd, box, MC('tef', () => M(0x141210, { roughness: .4 })), .13, .31, 0, [.06, .06, .06]));
    if (head === 'diadem') { const d = add(hd, G('diadem', () => new T.TorusGeometry(.17, .022, 8, 32)), goldW(), -.02, .26, 0); d.rotation.x = 1.57; d.rotation.y = -.12 }
    if (head === 'helmet') {
      add(hd, G('galea', () => new T.SphereGeometry(.205, 24, 12, 0, Math.PI * 2, 0, 1.55)), steel(), -.03, .2, 0);
      add(hd, part('neckg', [[.2, .2], [.25, .08]], Math.PI + .6, Math.PI - 1.2, 16), steel(), -.03, 0, 0);
      for (const q of [-1, 1]) fine(add(hd, box, bronze(), .06, .07, q * .17, [.1, .16, .015]));
      add(hd, box, MC('crest', () => M(0xb5303f, { roughness: .9 })), -.03, .44, 0, o.crest === 'across' ? [.06, .1, .4] : [.3, .09, .04]);
    }
    if (o.crown) { add(hd, new T.CylinderGeometry(.17, .15, .1, 28, 1, true), M(0xffc24a, { metalness: .85, roughness: .22, side: T.DoubleSide }), -.03, .39, 0); for (let i = 0; i < 7; i++) fine(add(hd, G('crownpt', () => new T.ConeGeometry(.04, .13, 8)), gold, -.03 + Math.cos(i * .9) * .165, .49, Math.sin(i * .9) * .165)) }
    // Arms. Short tunics have short sleeves and bare forearms.
    const arms = [];
    if (o.arms !== 0) for (const q of [-1, 1]) {
      const a = new T.Group(); a.position.set(0, 1.15, q * .255); bd.add(a);
      if (short) { add(a, G('ssl' + q, () => limb([V(0, 0, 0), V(.06, -.12, q * .02)], .07, .075, 6)), m); add(a, G('farm' + q, () => limb([V(.04, -.1, q * .02), V(.1, -.19, q * .03), V(.27, -.21, -q * .07), V(.36, -.18, -q * .15)], .046, .04, 12)), sk) }
      else add(a, SLEEVE(q), m);
      add(a, ball, sk, .4, -.17, -q * .165, [.052, .034, .06]); fine(add(a, ball, sk, .415, -.15, -q * .135, [.02, .02, .032])); arms.push(a);
    }
    if (o.staff) add(bd, G('staff', () => limb([V(.42, 0, -.14), V(.45, 1.0, -.15), V(.42, 1.95, -.14)], .026, .02, 8)), wood);
    if (o.spear) { if (roman) { add(bd, G('pilum', () => limb([V(.46, 0, -.14), V(.46, 2.1, -.14)], .02, .016, 6)), wood); add(bd, G('piluml', () => limb([V(.46, 2.1, -.14), V(.46, 2.45, -.14)], .009, .007, 4)), steel()); add(bd, G('pilumh', () => new T.ConeGeometry(.03, .1, 6)), steel(), .46, 2.5, -.14) } else { add(bd, G('spear', () => limb([V(.46, 0, -.14), V(.46, 2.3, -.14)], .022, .018, 6)), wood); add(bd, G('spearhd', () => new T.ConeGeometry(.04, .16, 8)), M(0xcfd3d8, { metalness: .8, roughness: .25 }), .46, 2.37, -.14) } }
    if (o.shield) add(bd, G('scutum', () => new T.CylinderGeometry(.55, .55, 1.0, 24, 1, true, -.6, 1.2)), MC('scutum', () => M(0x9a2a22, { roughness: .7, side: T.DoubleSide })), -.05, .82, .66).rotation.y = Math.PI / 2 + .5;
    if (o.scroll) add(bd, G('scroll', () => new T.CylinderGeometry(.035, .035, .32, 12).rotateX(Math.PI / 2)), MC('scrollm', () => M(0xe8dcb8)), .4, .95, 0);
    if (o.net) { add(bd, ball, MC('netb', () => MT(0xcdbf98, 'thatch', [4, 4], { roughness: 1 })), -.12, 1.2, .2, [.12, .09, .15]); if (near) add(bd, G('netp', () => new T.PlaneGeometry(.35, .7)), netMat(), -.24, .85, .2).rotation.y = 1.57 }
    if (o.wings) { const w = MC('wingm', () => MT(0xfffaf0, 'thatch', [3, 3], { emissive: 0xfff2d0, emissiveIntensity: .3, side: T.DoubleSide, roughness: .7 })); for (const q of [-1, 1]) { const f = add(bd, wingGeo(), w, -.14, .98, q * .1); f.rotation.y = q * .8; f.rotation.x = q * .12; f.scale.setScalar(1.15); f.castShadow = false; arms.push(f) } }
    if (o.halo) { sprite(g, 0, 1.2, 0, 2.6, 3, .55, 0xfff0c0); const l = new T.PointLight(0xfff0d0, 6, 6, 1.6); l.position.set(.4, 1.3, 0); g.add(l); g.userData.light = l }
    const a = { g, bd, hd, arms, na: o.arms !== 0 ? 2 : 0, act: null, ph: rnd() * 6.283, kid: child || s < .72 }; LIVE.push(a); touch(g, o.wings ? 'angel' : child || s < .72 ? 'child' : 'person', { a, y: 1.0, by: 1.75, r: .5 });
    return g
  }
  // A baby in swaddling clothes (Luke 2:7).
  function baby(p, x, y, z, s = 1) {
    const g = new T.Group(); g.position.set(x, y, z); g.scale.setScalar(s); p.add(g); const cl = M(0xfff6e6);
    add(g, ball, cl, .05, .1, 0, [.27, .1, .115]).rotation.z = .06; add(g, ball, cl, -.2, .135, 0, [.115, .1, .11]); add(g, ball, skin, -.215, .16, .035, [.085, .085, .08]);
    return g
  }
  function camel(p, x, z, s, hide, rob, gift, off) {
    const g = new T.Group(); g.position.set(x, 0, z); g.scale.setScalar(s); p.add(g); const b = new T.Group(); g.add(b); const m = MT(hide, 'skin', [3, 3], { roughness: .9 }), mz = M(new T.Color(hide).multiplyScalar(.72));
    add(b, ball, m, 0, 1.72, 0, [.98, .5, .42]); add(b, ball, m, .6, 1.72, 0, [.45, .5, .38]); add(b, ball, m, -.62, 1.76, 0, [.44, .46, .38]); add(b, ball, m, -.05, 2.1, 0, [.52, .48, .3]);
    const neck = new T.Group(); neck.position.set(.88, 1.75, 0); b.add(neck); add(neck, limb([V(-.1, -.02), V(.3, -.1), V(.55, .2), V(.62, .62), V(.68, .92)], .27, .13), m);
    add(neck, ball, m, .78, 1, 0, [.25, .17, .15]); add(neck, ball, m, 1, .92, 0, [.17, .115, .115]); add(neck, ball, mz, 1.12, .9, 0, [.05, .05, .075]);
    for (const q of [-1, 1]) { add(neck, ball, dark, .86, 1.06, q * .135, [.03, .036, .02]); const e = add(neck, new T.ConeGeometry(.05, .15, 10), m, .62, 1.17, q * .1); e.rotation.z = .5 }
    const br = M(rob.c1); for (const a of [.92, .7]) { const t = add(neck, new T.TorusGeometry(a > .9 ? .135 : .16, .018, 8, 24), br, a, .96 + (a < .8 ? .02 : 0), 0); t.rotation.y = 1.57 }
    for (let i = 0; i < 5; i++) add(neck, ball, gold, .36 + i * .07, .02 + i * .12, .2 - i * .012, [.035, .035, .035]);
    add(b, limb([V(-1.02, 1.85), V(-1.2, 1.55), V(-1.18, 1.2)], .05, .03), mz); add(b, ball, mz, -1.18, 1.13, 0, [.06, .11, .06]);
    const bl = add(b, ball, M(rob.c1), -.05, 1.86, 0, [.68, .6, .475]); bl.geometry = new T.SphereGeometry(1, 30, 16, 0, 7, 0, 1.75); add(b, new T.SphereGeometry(1, 30, 16, 0, 7, 0, 1.45), M(rob.c2), -.05, 1.9, 0, [.56, .6, .465]);
    const ed = add(b, new T.TorusGeometry(1, .03, 8, 60), gold, -.05, 1.76, 0, [.68, .475, 1]); ed.rotation.x = 1.57;
    for (let i = 0; i < 9; i++) { const a = .35 + i * .3; add(b, ball, gold, -.05 + Math.cos(a) * .66, 1.68, Math.sin(a) * .47, [.026, .06, .026]) }
    const r = rob.none ? null : person(b, -.02, 2.18, 0, .92, rob.robe, rob); const gi = new T.Group(); gi.position.set(.5, 1.02, 0); (r || b).add(gi);
    if (gift === 0) { add(gi, box, gold, 0, .03, 0, [.2, .14, .26]); const l = add(gi, new T.CylinderGeometry(.1, .1, .26, 16, 1, false, 0, 3.14), gold, 0, .1, 0); l.rotation.set(1.57, 0, 1.57) }
    else if (gift === 1) add(gi, lathe([[0, 0], [.08, 0], [.11, .1], [.06, .18], [.08, .22], [.03, .3], [0, .36]]), gold, 0, -.06, 0); else if (gift === 2) add(gi, lathe([[0, 0], [.07, 0], [.12, .09], [.1, .2], [.045, .25], [.06, .3], [0, .31]]), M(0x7fc4c9, { metalness: .3, roughness: .25 }), 0, -.06, 0);
    const legs = []; for (const [lx, lz, ph1] of [[.6, .22, 0], [.6, -.22, 3.14], [-.62, .22, .9], [-.62, -.22, 4.04]]) { const hip = new T.Group(); hip.position.set(lx, 1.62, lz); b.add(hip); add(hip, limb([V(0, .14), V(.02, -.3), V(0, -.78)], .26, .1), m); const kn = new T.Group(); kn.position.y = -.78; hip.add(kn); add(kn, ball, m, 0, 0, 0, [.1, .1, .09]); add(kn, limb([V(0, 0), V(0, -.4), V(.01, -.74)], .08, .06), m); add(kn, ball, mz, .05, -.77, 0, [.14, .06, .11]); legs.push({ hip, kn, ph1, back: lx < 0 }) }
    return { g, b, neck, r, gi, legs, off: off || 0, x, z }
  }
  // A donkey: smaller than a camel, no hump, long ears. Optionally Mary rides it.
  const DK_BACK = .76; // Back of the model donkey (1.38 long), where the rider sits.
  function donkey(p, x, z, s, rider, child) {
    const g = new T.Group(); g.position.set(x, 0, z); g.scale.setScalar(s); p.add(g); const b = new T.Group(); g.add(b); const m = MT(0x8a8178, 'hair', [3, 3]), mz = M(0x5f5850), lt = M(0xd8d2c8);
    add(b, ball, m, 0, 1.05, 0, [.62, .3, .27]); add(b, ball, lt, .05, .93, 0, [.5, .16, .22]);
    const neck = new T.Group(); neck.position.set(.5, 1.12, 0); b.add(neck); add(neck, limb([V(0, 0), V(.2, .2), V(.3, .42)], .17, .11), m);
    add(neck, ball, m, .42, .46, 0, [.2, .12, .11]); add(neck, ball, lt, .58, .41, 0, [.09, .07, .08]); for (const q of [-1, 1]) { add(neck, ball, dark, .44, .52, q * .085, [.022, .026, .016]); const e = add(neck, new T.ConeGeometry(.04, .24, 8), m, .3, .66, q * .07); e.rotation.z = .35; e.rotation.x = q * .25 }
    add(b, limb([V(-.6, 1.1), V(-.72, .85), V(-.7, .6)], .035, .02), mz);
    add(b, box, M(0x7c1728), -.02, 1.33, 0, [.5, .05, .56]);
    const legs = []; for (const [lx, lz, ph1] of [[.4, .14, 0], [.4, -.14, 3.14], [-.42, .14, .9], [-.42, -.14, 4.04]]) { const hip = new T.Group(); hip.position.set(lx, .95, lz); b.add(hip); add(hip, limb([V(0, .05), V(0, -.42)], .1, .06), m); const kn = new T.Group(); kn.position.y = -.42; hip.add(kn); add(kn, limb([V(0, 0), V(0, -.5)], .05, .04), m); add(kn, ball, mz, .02, -.52, 0, [.06, .04, .06]); legs.push({ hip, kn, ph1, back: lx < 0 }) }
    // A real donkey when its model is ready: the shapes above stay (hidden) so the rider, baskets and head positions still work.
    const md = window.MODELS && MODELS.swap(g, 'donkey', 1.38); if (md) { b.children.forEach(c => c.visible = false); add(b, box, M(0x7c1728), -.04, DK_BACK + .02, 0, [.42, .04, .5]) }
    let r = null; if (rider) { r = person(b, -.05, md ? DK_BACK - .2 : 1.12, 0, .78, 0xe6d6c4, { veil: 0x2f62b5 }); if (child) baby(r, .34, .9, 0, 1.1) }
    return { g, b, neck, r, legs, off: 0, x, z, seat: md ? DK_BACK - .2 : 1.12 } // seat: where a rider sits on this donkey.
  }
  function sheep(p, x, z, r = 0, s = 1) {
    const g0 = new T.Group(); g0.position.set(x, 0, z); g0.rotation.y = r; g0.scale.setScalar(s); p.add(g0); const g = new T.Group(); g0.add(g); touch(g0, 'sheep', { hop: g, y: .4, by: .7, r: .45 }); const f = MC('wool', () => MT(0xf3e9d8, 'thatch', [2, 2], { roughness: 1 })), d = M(0x5a4236);
    if (window.MODELS && MODELS.swap(g, 'sheep', .72)) return g0; // A real sheep when its model is ready.
    for (let i = 0; i < 16; i++) add(g, ball, f, (rnd() - .5) * .36, .32 + (rnd() - .5) * .14, (rnd() - .5) * .18, [.12, .11, .11]); add(g, ball, d, .31, .4, 0, [.1, .075, .07]); add(g, ball, f, .25, .47, 0, [.07, .06, .07]);
    for (const a of [-.13, .13]) for (const b of [-.07, .07]) add(g, limb([V(a, .25, b), V(a, 0, b)], .028, .024), d); return g0
  }
  function palm(p, x, y, z, s, l = 1) {
    const g = new T.Group(); g.position.set(x, y, z); g.scale.setScalar(s); p.add(g); add(g, limb([V(0, 0), V(.12 * l, 1.4), V(.4 * l, 2.8), V(.75 * l, 4)], .17, .1, 24), MC('palmbark', () => MT(0x6d4c36, 'bark', [2, 8])));
    const leaf = MC('palmleaf', () => MT(0x4d7a45, 'leaf', [3, 1], { side: T.DoubleSide, roughness: .75 })); for (let i = 0; i < 11; i++) { const f = new T.PlaneGeometry(2, .46, 14, 3), q = f.attributes.position; for (let n = 0; n < q.count; n++) { const u = (q.getX(n) + 1) / 2, v = q.getY(n); q.setXYZ(n, u * 2, .62 * Math.sin(u * 2.1) - u * u * 1.35 - Math.abs(v) * .5, v * Math.sin(Math.PI * Math.min(1, u * .92 + .08)) * (1 + .25 * Math.sin(u * 40))) } f.computeVertexNormals(); const mm = add(g, f, leaf, .75 * l, 4, 0); mm.rotation.y = i / 11 * 6.283 + .2; mm.rotation.z = (i % 3 - 1) * .2 - .05 }
    for (let i = 0; i < 6; i++) add(g, ball, MC('dates', () => M(0x8a4a1e, { roughness: .5 })), .75 * l + Math.cos(i) * .14, 3.85, Math.sin(i) * .14, [.06, .08, .06]);
    g.userData.s = rnd() * 6; touch(g, 'tree', { y: 3.2, by: 4.3, r: 1.2, on: e => burst(rootOf(e.o), e.o.localToWorld(new T.Vector3(0, 3.6, 0)), 'leaf', 12) }); return g
  }
  // Trees: a twisted trunk and clumps of leaves. Olive trees (grey-green) are lower and wider.
  const CLUMP = i => G('clump' + i, () => lumpy(new T.SphereGeometry(1, 22, 16), .3, 1.4, i * 7.3));
  function tree(p, x, z, s = 1, c = 0x4f8a3e) {
    const g = new T.Group(); g.position.set(x, 0, z); g.scale.setScalar(s); p.add(g); const olive = c === 0x8a9a5e, col = olive ? 0x7c8c5a : c;
    // A real olive or shade tree from the nature kit when it is ready; otherwise the tree made in code.
    const real = window.MODELS && MODELS.prop(g, olive ? 'olive' : 'tree', olive ? 2.1 : 2.5);
    if (!real) {
      const bark = MC('bark' + olive, () => MT(olive ? 0x6a5a48 : 0x5e4430, 'bark', [2, 3])), lf = MC('leaf' + col, () => MT(col, 'leaf', [3, 3], { roughness: .85 }));
      const tw = (rnd() - .5) * .3; add(g, limb([V(0, 0), V(.1 + tw, .35, .06), V(-.06, .7, -.05), V(.04 + tw, 1.05, 0)], olive ? .2 : .14, .08, 14), bark);
      for (let i = 0; i < 3; i++) { const a = i * 2.1 + rnd(); add(g, limb([V(.03, .9, 0), V(Math.cos(a) * .3, 1.2, Math.sin(a) * .3), V(Math.cos(a) * .52, 1.42, Math.sin(a) * .52)], .07, .03, 8), bark) }
      const n = olive ? 7 : 6; for (let i = 0; i < n; i++) { const a = i / n * 6.283 + rnd(), r = i ? (olive ? .55 : .42) : 0, k = (olive ? .42 : .48) + rnd() * .16; const cl = add(g, CLUMP(i % 3), lf, Math.cos(a) * r, (olive ? 1.45 : 1.6) + (i ? rnd() * .3 : .35), Math.sin(a) * r, [k * 1.1, k * (olive ? .7 : .9), k * 1.1]); cl.rotation.y = rnd() * 6 }
    }
    touch(g, 'tree', { y: 1.4, by: 2.3, r: .9, on: e => burst(rootOf(e.o), e.o.localToWorld(new T.Vector3(0, 1.7, 0)), 'leaf', 14) });
    return g
  }
  // The Christmas stable: open front, thatch roof, the manger with the child, Mary, Joseph and sheep.
  function stable(p, x, y, z, s, o = {}) {
    const st = new T.Group(); st.position.set(x, y, z); st.scale.setScalar(s); p.add(st);
    const w2 = MT(0x6f4c36, 'wood', [1, 3]), w3 = MT(0x553828, 'wood', [1, 3]); for (const [px, pz] of [[-1.5, .9], [1.5, .9], [-1.5, -1], [1.5, -1]]) add(st, limb([V(px, 0, pz), V(px + .03, 1, pz), V(px, 2, pz)], .09, .075), w3);
    for (let i = 0; i < 11; i++) add(st, box, i % 2 ? w2 : w3, -1.5 + i * .3, .95, -1.05, [.28, 1.9, .06]);
    for (let i = 0; i < 6; i++) for (const q of [-1, 1]) add(st, box, i % 2 ? w3 : w2, q * 1.55, .2 + i * .3, -.4, [.06, .27, 1.25]);
    add(st, box, w3, 0, 2, .95, [3.4, .12, .12]);
    const th = [MT(0xcf9f58, 'thatch', [1, 1], { roughness: 1 }), MT(0xb98a48, 'thatch', [1, 1], { roughness: 1 }), MT(0xdcae66, 'thatch', [1, 1], { roughness: 1 })];
    for (const q of [-1, 1]) for (let r = 0; r < 6; r++) for (let i = 0; i < 13; i++) { const oo = add(st, box, th[(i * 7 + r * 3) % 3], q * (.18 + r * .33), 2.95 - r * .185 + (i % 2) * .015, -1.3 + i * .21, [.52, .05, .2]); oo.rotation.z = -q * .51 + (rnd() - .5) * .06; oo.rotation.y = (rnd() - .5) * .12 }
    for (let i = 0; i < 40; i++) { const oo = add(st, box, th[i % 3], -1.3 + rnd() * 2.6, .03 + rnd() * .05, -.8 + rnd() * 2.1, [.32, .018, .018]); oo.rotation.y = rnd() * 3 }
    const mg = new T.Group(); mg.position.set(0, 0, .35); st.add(mg); for (const q of [-1, 1]) { const a = add(mg, box, w2, 0, .36, q * .17, [.86, .26, .05]); a.rotation.x = q * .42; for (const e of [-1, 1]) { const l = add(mg, box, w3, e * .34, .2, 0, [.06, .52, .05]); l.rotation.x = q * .6 } }
    for (let i = 0; i < 30; i++) { const oo = add(mg, box, th[i % 3], -.38 + rnd() * .76, .45 + rnd() * .06, -.17 + rnd() * .34, [.26, .016, .016]); oo.rotation.set(0, rnd() * 3, (rnd() - .5) * .6) }
    const child = o.child === false ? null : baby(mg, 0, .45, 0); if (child) sprite(mg, -.1, .66, -.1, 1.5, 1.5, .6, 0xffe0a0);
    const ma = o.mary === false ? null : person(st, -.78, 0, .42, .74, 0xe6d6c4, { veil: 0x2f62b5 }); if (ma) ma.rotation.y = -.15;
    const jo = o.joseph === false ? null : person(st, .86, 0, .2, .92, 0x4f6b5a, { beard: M(0x3a251b), turban: 0xd9c39a, staff: 1 }); if (jo) jo.rotation.y = Math.PI + .25;
    if (o.sheep !== false) { const s1 = sheep(st, -1.25, 1.45, -.3); if (o.sheep !== 1) sheep(st, 1.3, 1.5, 3.6); void s1 }
    const l1 = new T.PointLight(0xffb468, 17, 9, 1.6); l1.position.set(0, 1.35, .9); st.add(l1); const l2 = new T.PointLight(0xffe2a6, 5, 3, 1.6); l2.position.set(-.05, 1, .75); st.add(l2); sprite(st, 0, 1.1, -.6, 4.6, 3.6, .42, 0xffa850);
    st.userData = { l1, l2, mg, child, mary: ma, joseph: jo }; return st
  }
  // The star with its cross of light.
  function star(p, x, y, z, s = 1) {
    const g = new T.Group(); g.position.set(x, y, z); g.scale.setScalar(s); p.add(g); const halo = sprite(g, 0, 0, 0, 11, 11, .55, 0xffdca0);
    const sh = [sprite(g, 0, 0, .1, .75, 13, 1), sprite(g, 0, 0, .1, 8, .6, 1), sprite(g, 0, 0, .1, 2.6, 2.6, 1)];
    const d = [sprite(g, 0, 0, .1, .35, 5, .8), sprite(g, 0, 0, .1, .35, 5, .8)]; d[0].material.rotation = .785; d[1].material.rotation = -.785;
    g.userData = { halo, sh }; return g
  }
  function twinkle(st, t) { const u = 1 + .08 * Math.sin(t * 1.7) + .03 * Math.sin(t * 5.1), sh = st.userData.sh; sh[0].scale.y = 13 * u; sh[1].scale.x = 8 * u; sh[2].scale.setScalar(2.6 * u) }
  // Sky dome: night (deep blue with a warm band), dusk, day or heaven (gold light).
  const SKY = {
    night: ['vec3(.90,.52,.36)', 'vec3(.34,.30,.55)', 'vec3(.07,.12,.33)', 'vec3(.02,.04,.13)'],
    dusk: ['vec3(.98,.66,.42)', 'vec3(.72,.48,.55)', 'vec3(.30,.32,.60)', 'vec3(.10,.14,.36)'],
    day: ['vec3(.96,.90,.78)', 'vec3(.78,.86,.95)', 'vec3(.52,.70,.92)', 'vec3(.30,.52,.86)'],
    heaven: ['vec3(1.,.93,.72)', 'vec3(.98,.80,.50)', 'vec3(.55,.40,.62)', 'vec3(.12,.10,.30)'],
    // The looks a level can have beyond the time of day (TOB Life Event → Look).
    storm: ['vec3(.42,.45,.50)', 'vec3(.30,.33,.38)', 'vec3(.20,.22,.27)', 'vec3(.12,.13,.17)'],
    sorrow: ['vec3(.80,.80,.80)', 'vec3(.70,.72,.74)', 'vec3(.58,.61,.65)', 'vec3(.46,.49,.54)'],
    darkness: ['vec3(.55,.20,.10)', 'vec3(.30,.12,.08)', 'vec3(.12,.05,.05)', 'vec3(.04,.02,.02)'],
    dawn: ['vec3(1.,.82,.55)', 'vec3(.98,.66,.62)', 'vec3(.55,.55,.80)', 'vec3(.28,.34,.66)'],
    festival: ['vec3(.97,.92,.80)', 'vec3(.80,.89,.97)', 'vec3(.55,.74,.95)', 'vec3(.32,.56,.90)'],
  };
  // Each look: whether stars show, and its fog colour.
  const LOOK = { storm: { stars: 0, fog: 0x4a525c }, sorrow: { stars: 0, fog: 0xa9adb2 }, darkness: { stars: 1, fog: 0x2a1410 }, dawn: { stars: 0, fog: 0xe8c0a8 }, festival: { stars: 0, fog: 0xdfe8f0 } };
  function sky(scene, kind = 'night', r = 100, stars = true) {
    const c = SKY[kind] || SKY.night;
    const m = new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, fog: false, vertexShader: 'varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: `varying vec3 p;void main(){float h=normalize(p).y;vec3 a=${c[0]},b=${c[1]},c=${c[2]},d=${c[3]};vec3 o=mix(a,b,smoothstep(-.02,.09,h));o=mix(o,c,smoothstep(.07,.22,h));o=mix(o,d,smoothstep(.22,.6,h));gl_FragColor=vec4(o,1.);}` });
    const dome = new T.Mesh(new T.SphereGeometry(r, 40, 24), m); scene.add(dome); let pts = null;
    if (stars && kind !== 'day') { const n = 360, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) { const u = rnd() * 6.283, h = .12 + rnd() * .8, rr = r * .9 * Math.sqrt(1 - h * h); a.set([Math.cos(u) * rr, h * r * .9, Math.sin(u) * rr], i * 3) } const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(a, 3)); pts = new T.Points(g, new T.PointsMaterial({ map: soft, size: r / 90, transparent: true, opacity: kind === 'dusk' ? .45 : .85, depthWrite: false, blending: T.AdditiveBlending, fog: false })); scene.add(pts) }
    return [dome, pts].filter(Boolean)
  }
  // Light for an outdoor or indoor place.
  function lights(scene, kind) {
    const L = [];
    if (kind === 'day') { L.push(new T.HemisphereLight(0xeaf3ff, 0x8a7a5a, 1.25)); const s = new T.DirectionalLight(0xfff1d6, 2.6); s.position.set(8, 14, 9); L.push(s) }
    else if (kind === 'dusk') { L.push(new T.HemisphereLight(0xffd8b0, 0x5a3a2a, 1.1)); const s = new T.DirectionalLight(0xffc48a, 2.4); s.position.set(-9, 6, 6); L.push(s) }
    else if (kind === 'indoor') { L.push(new T.HemisphereLight(0xffe2c0, 0x3a2a20, .75)); const s = new T.DirectionalLight(0xffd59a, 1.4); s.position.set(5, 9, 6); L.push(s) }
    else if (kind === 'heaven') { L.push(new T.HemisphereLight(0xfff2d0, 0x6a5a8a, 1.3)); const s = new T.DirectionalLight(0xffe7b0, 2.2); s.position.set(0, 12, 8); L.push(s) }
    else if (kind === 'festival') { L.push(new T.HemisphereLight(0xf2f6ff, 0x8a7a5a, 1.35)); const s = new T.DirectionalLight(0xfff0d0, 2.8); s.position.set(8, 14, 9); L.push(s) }
    else if (kind === 'storm') { L.push(new T.HemisphereLight(0x8a96a8, 0x3a3a34, .9)); const s = new T.DirectionalLight(0xb8c4d4, 1.1); s.position.set(-6, 12, 6); L.push(s) }
    else if (kind === 'sorrow') { L.push(new T.HemisphereLight(0xd4d8dc, 0x6a6660, 1.05)); const s = new T.DirectionalLight(0xe2e2e0, 1.2); s.position.set(4, 14, 8); L.push(s) }
    else if (kind === 'darkness') { L.push(new T.HemisphereLight(0x8a4a3a, 0x2a1810, .55)); const s = new T.DirectionalLight(0xc0603f, 1.0); s.position.set(-6, 9, 6); L.push(s) }
    else if (kind === 'dawn') { L.push(new T.HemisphereLight(0xffd8c8, 0x6a5a6a, 1.15)); const s = new T.DirectionalLight(0xffc890, 2.4); s.position.set(-10, 4, 6); L.push(s) }
    else { L.push(new T.HemisphereLight(0x8fa6ff, 0x5a3a2a, 1.0)); const s = new T.DirectionalLight(0xffd59a, 2.2); s.position.set(9, 11, 7); L.push(s); const r = new T.DirectionalLight(0x7f9bff, 1.3); r.position.set(-8, 5, -9); L.push(r) }
    const key = L[1]; key.castShadow = true; key.shadow.mapSize.set(2048, 2048); Object.assign(key.shadow.camera, { left: -10, right: 10, top: 10, bottom: -8, near: 1, far: 45 }); key.shadow.bias = -.0006; key.shadow.normalBias = .03;
    for (const l of L) scene.add(l); return L
  }
  // Weather for a look: rain and lightning for a storm, drifting dark dust for darkness at noon. It moves by itself
  // (each frame, from the clock), so any scene can have it: a film, a road, the map.
  function weather(scene, kind, lights) {
    if (kind !== 'storm' && kind !== 'darkness') return null;
    const n = kind === 'storm' ? 900 : 260, a = new Float32Array(n * 3), sp = new Float32Array(n);
    for (let i = 0; i < n; i++) { a.set([-14 + rnd() * 28, rnd() * 12, -18 + rnd() * 24], i * 3); sp[i] = .7 + rnd() * .6 }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(a, 3));
    const pts = new T.Points(g, new T.PointsMaterial({ color: kind === 'storm' ? 0xcfd8e4 : 0x3a2418, size: kind === 'storm' ? .05 : .07, transparent: true, opacity: kind === 'storm' ? .7 : .5, depthWrite: false }));
    pts.frustumCulled = false; scene.add(pts); let last = 0, flash = 0; const hemi = (lights || []).find(l => l.isHemisphereLight), base = hemi ? hemi.intensity : 0;
    pts.onBeforeRender = () => {
      const now = performance.now() / 1000, dt = last ? Math.min(.05, now - last) : 0; last = now; const fall = kind === 'storm' ? 9 : .6;
      for (let i = 0; i < n; i++) { let y = a[i * 3 + 1] - fall * sp[i] * dt; if (kind === 'storm') a[i * 3] += 1.6 * dt; else a[i * 3] += Math.sin(now + i) * .002; if (y < 0) { y = 12; a[i * 3] = -14 + rnd() * 28 } a[i * 3 + 1] = y }
      g.attributes.position.needsUpdate = true;
      if (hemi && kind === 'storm') { if (flash <= 0 && rnd() < .004) flash = .35; if (flash > 0) { flash -= dt; hemi.intensity = base + (flash > .25 || (flash > .1 && flash < .16) ? 3.2 : 0) } else hemi.intensity = base }
    };
    return pts
  }
  const looks = { stars: k => k === 'night' || k === 'dusk' || k === 'heaven' || !!(LOOK[k] && LOOK[k].stars), fog: k => LOOK[k] ? LOOK[k].fog : null, has: k => !!LOOK[k] };
  // Frees what a group made (shared geometries stay).
  function dispose(o) {
    o.traverse(n => { if (n.userData.shared) return; if (n.geometry && !SHARED.has(n.geometry)) n.geometry.dispose(); // Real animal models share their shapes across scenes.
      const m = n.material; if (m) (Array.isArray(m) ? m : [m]).forEach(x => { if (x.map && x.map !== soft && !x.map.userData.keep) x.map.dispose(); x.dispose() }) });
    const dead = new Set(); o.traverse(n => dead.add(n)); LIVE = LIVE.filter(a => !dead.has(a.g)); BLOBS = BLOBS.filter(b => !dead.has(b[0]) && !dead.has(b[1])); TK = TK.filter(e => !dead.has(e.o));
    if (o.parent) o.parent.remove(o)
  }
  // a: the angle that turns a figure (looking along +x) towards (dx, dz).
  const faceTo = (dx, dz) => Math.atan2(-dz, dx);
  // Keeps fingers feeling light on slower phones: when frames get slow the picture drops to fewer pixels (and comes
  // back when there is room), and shadows are redrawn every second or fourth frame instead of every frame.
  // How sharp: TOB Life Settings › Picture quality (scene, map, and the lowest it may drop to on slow phones).
  const Q = { scene: 2, map: 2, min: 1 };
  function quality(c) { for (const k of ['scene', 'map', 'min']) { const v = parseFloat((c || {})[k]); if (v > 0) Q[k] = Math.min(3, Math.max(.5, v)) } }
  function perf(R, kind) {
    const SZ = new T.Vector2(), tops = () => Math.min(typeof kind === 'number' ? kind : Q[kind] || 2, devicePixelRatio || 1), lows = () => Math.min(Q.min, tops());
    let pr = tops(), avg = 16, n = 0, f = 0, last = 0; R.setPixelRatio(pr);
    R.shadowMap.autoUpdate = false; R.shadowMap.needsUpdate = true;
    return { tick() { const now = performance.now(), ms = last ? Math.min(100, now - last) : 16; last = now; avg += (ms - avg) * .08;
      if (++n > 45) { n = 0; const was = pr, top = tops(), lo = lows(); if (pr > top) pr = top; else if (avg > 27 && pr > lo) pr = Math.max(lo, pr - .2); else if (avg < 17.5 && pr < top) pr = Math.min(top, pr + .1); if (pr !== was) { R.getSize(SZ); R.setPixelRatio(pr); R.setSize(SZ.x, SZ.y, false) } }
      R.shadowMap.needsUpdate = f++ % (avg > 22 ? 4 : 2) === 0 }, reset() { last = 0 } };
  }
  return { perf, touch, poke, since, burst, touches: () => TK, camAt: v => CAM.copy(v), live: o => LIVE.find(x => x.g === o), wave: o => { const a = LIVE.find(x => x.g === o); if (a) a.pk = NOW }, doing, headOf, MT, MC, G, tex, lumpy, fbm, n3, env, blob, idle, forget, merge, quality, isShared: g => SHARED.has(g), T, M, add, ball, box, V, limb, lathe, glowTex, soft, sprite, rnd, reseed, ez, clamp01, seg, skin, gold, dark, wood, person, baby, camel, donkey, sheep, palm, tree, stable, star, twinkle, sky, lights, weather, looks, dispose, faceTo }
})();
