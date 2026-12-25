// Walk with Jesus: real 3D animal models (CC0, Quaternius) with their own skeletons and animations.
// Each animal is a three.js JSON scene in models/<name>.js, fetched once; THREE.ObjectLoader builds it once,
// and every animal after that is a light copy that shares its shapes and colours.
// The scene code builds animals as before; when a model is ready it takes the place of the shapes made in code.
'use strict';
const MODELS = (() => {
  const OL = new T.ObjectLoader(), LIVE = [], WAIT = {}, TPL = {}; window.MODEL_DATA = window.MODEL_DATA || {}; const DATA = window.MODEL_DATA;
  // Settings (on/off, how many per scene, which animals load first) come from the server; these are only the fallbacks.
  // TOB Life Settings (Real animals and plants) sends these with the home data; these are only the fallbacks.
  const CFG = { on: true, swap: true, max: 150, each: 70, birds: 60, forest: true, ftrees: 24, first: ['sheep', 'donkey', 'deer', 'goat', 'dog', 'bird', 'hen', 'ox', 'cow', 'horse', 'whitehorse', 'chick', 'fish', 'stag', 'fox', 'wolf', 'husky', 'alpaca', 'pine', 'olive', 'tree', 'rock'], wait: 3, plants: true, trees: 24, rocks: 400, dress: 100 };
  const Q = { idle: 'Idle', eat: 'Eating', walk: 'Walk', run: 'Gallop' };
  // Each model: its file, how long it is in metres, and which of its animations to use.
  const KIND = {
    // Ultimate Animated Animals (Quaternius, CC0): standing, grazing, walking and galloping.
    donkey: { src: 'donkey', len: 1.45, clips: Q }, ox: { src: 'bull', len: 2.1, clips: Q }, cow: { src: 'cow', len: 2, clips: Q },
    horse: { src: 'horse', len: 2.1, clips: Q }, whitehorse: { src: 'horse_white', len: 2.1, clips: Q }, deer: { src: 'deer', len: 1.45, clips: Q },
    stag: { src: 'stag', len: 1.7, clips: Q }, alpaca: { src: 'alpaca', len: 1.5, clips: Q }, dog: { src: 'shibainu', len: .8, clips: Q },
    husky: { src: 'husky', len: .95, clips: Q }, fox: { src: 'fox', len: .8, clips: Q }, wolf: { src: 'wolf', len: 1.15, clips: Q },
    // Older Quaternius packs (CC0): sheep, small birds, chicks and fish.
    sheep: { src: 'sheep', len: 1.05, clips: { idle: 'Idle', jump: 'Jump' } }, bird: { src: 'bird', len: .42, color: 0x6a5a48, belly: 0xd8c8b0, clips: { fly: 'ArmatureAction' }, fly: 1 },
    dove: { src: 'bird', len: .4, color: 0xf2eee6, belly: 0xffffff, clips: { fly: 'ArmatureAction' }, fly: 1 }, chick: { src: 'chick', len: .2, clips: { idle: 'ArmatureAction' } },
    fish: { src: 'fish', len: .35, clips: { swim: 'Swim' }, fly: 1 },
    // A hen (Quaternius, CC0, from Poly Pizza): stands, walks and pecks; only her feathers take the scene's colour.
    hen: { src: 'hen', len: .42, clips: { idle: 'Idle', walk: 'Walk', eat: 'Bite_Front' }, paint: ['Chicken_Main'] },
    // No free goat model exists, so goats are the hornless deer in goat colours: dark brown and cream.
    goat: { src: 'deer', len: 1, clips: Q, tint: { Main: 0x3a2f28, Main_Light: 0x5a4a3e, Main_Dark: 0x2a221c } },
    goat2: { src: 'deer', len: 1, clips: Q, tint: { Main: 0xe6dccb, Main_Light: 0xf4eee2, Main_Dark: 0xc4b8a4 } },
  };
  // Plants and rocks from the Stylized Nature MegaKit (Quaternius, CC0): still models, sized by height, a few shapes each.
  const PROP = {
    olive: { src: ['n_twistedtree_1', 'n_twistedtree_3'], h: 2.1 }, tree: { src: ['n_commontree_1', 'n_commontree_3'], h: 2.4 },
    bush: { src: ['n_bush_common'], h: .6 }, bushf: { src: ['n_bush_common_flowers'], h: .6 }, rock: { src: ['n_rock_medium_1', 'n_rock_medium_2'], h: .25 },
    pine: { src: ['n_pine_1', 'n_pine_3'], h: 3 }, flowers: { src: ['n_flower_3_group', 'n_flower_4_group'], h: .3 }, plant: { src: ['n_plant_1_big'], h: .5 }, fern: { src: ['n_fern_1'], h: .4 },
    // Medieval Village MegaKit (Quaternius, CC0): only the pieces that also fit a first-century village.
    cart: { src: ['v_prop_wagon'], h: .9 }, crate: { src: ['v_prop_crate'], h: .4 }, stairs: { src: ['v_stairs_exterior_straight'], h: 1.2 }, wallstone: { src: ['v_wall_unevenbrick_straight'], h: 1.6 },
    arch: { src: ['v_wall_arch'], h: 1.8 }, fence: { src: ['v_prop_woodenfence_single'], h: .6 }, doorwall: { src: ['v_wall_plaster_door_round'], h: 1.8 }, vine: { src: ['v_prop_vine2'], h: 1 },
  };
  for (const [k, P] of Object.entries(PROP)) P.src.forEach((f, i) => KIND[k + i] = { src: f, prop: 1 });
  function load(k) { if (PROP[k]) return Promise.all(PROP[k].src.map((f, i) => load(k + i))).then(r => r.every(Boolean)); return load1(k) }
  function load1(k) { const K = KIND[k]; if (!K) return Promise.resolve(false); const f = K.src; if (DATA[f]) return Promise.resolve(true);
    return WAIT[f] || (WAIT[f] = new Promise(ok => { const s = document.createElement('script'); s.src = 'models/' + f + '.js'; s.onload = () => ok(!!DATA[f]); s.onerror = () => { delete WAIT[f]; ok(false) }; document.head.appendChild(s) })) }
  const has = k => !!(KIND[k] && DATA[KIND[k].src]);
  // Small copies of the kits' textures (models/tex), loaded once and shared; glTF textures are not flipped and they tile.
  const TL = new T.TextureLoader(), TEX = {}, texOf = f => { const n = /_C\.png$|^Flowers|^Leaves\.png|VineLeaf/.test(f) ? f : f.replace('.png', '.jpg'); return TEX[n] || (TEX[n] = (() => { const t = TL.load('models/tex/' + n); t.colorSpace = T.SRGBColorSpace; t.flipY = false; t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = 4; return t })()) };
  // The animals most scenes need start loading straight away; scenes wait for them a few seconds at most.
  let readyP = null;
  function start() { if (readyP) return readyP; const list = CFG.first.filter(k => PROP[k] ? CFG.plants : CFG.on);
    return readyP = list.length ? Promise.race([Promise.all(list.map(load)), new Promise(r => setTimeout(r, Math.max(0, CFG.wait) * 1000))]) : Promise.resolve() }
  // The settings from the server; loading starts once they are known (or the first time a scene asks).
  function config(o) { if (!o || readyP) return; for (const k of Object.keys(CFG)) if (o[k] != null && o[k] !== '') CFG[k] = typeof CFG[k] === 'boolean' ? !!+o[k] : Array.isArray(CFG[k]) ? String(o[k]).split(/[,\s]+/).map(x => x.trim().toLowerCase()).filter(Boolean) : +o[k]; start() }
  // Phong from the file becomes the same physically lit material as the rest of the scene; vertex colours stay.
  function look(o, K, col) {
    let i = 0;
    o.traverse(n => {
      if (!n.isMesh) return; n.castShadow = true; n.receiveShadow = false; n.frustumCulled = true; // Skinned meshes measure their own pose, so off-screen animals cost nothing.
      const conv = m => { const tx = m.userData && m.userData.tex, cut = tx && m.userData.cut, s = new T.MeshStandardMaterial({ color: tx ? 0xffffff : m.color, map: tx ? texOf(tx) : null, alphaTest: cut ? .5 : 0, vertexColors: !!n.geometry.attributes.color, roughness: .82, metalness: 0, side: cut ? T.DoubleSide : T.FrontSide });
        if (K.prop) { n.receiveShadow = true; n.frustumCulled = true }
        if (K.tint && K.tint[m.name] != null) s.color.setHex(K.tint[m.name]);
        else if (col != null && K.paint) { if (K.paint.includes(m.name)) s.color.setHex(col) } else if (col != null) s.color.setHex(i++ === 0 ? col : (K.belly || col)); return s };
      n.material = Array.isArray(n.material) ? n.material.map(conv) : conv(n.material);
    });
  }
  // The real size of an animal as drawn: every vertex after its bones move it (a plain bounding box misses the bone scale).
  function skinBox(o) { o.updateMatrixWorld(true); const b = new T.Box3(), v = new T.Vector3(); o.traverse(n => { if (!n.isMesh) return; if (n.skeleton) n.skeleton.update(); const q = n.geometry.attributes.position, st = Math.max(1, Math.floor(q.count / 400)); for (let i = 0; i < q.count; i += st) { v.fromBufferAttribute(q, i); if (n.isSkinnedMesh) n.applyBoneTransform(i, v); v.applyMatrix4(n.matrixWorld); b.expandByPoint(v) } }); return b }
  // One built model per animal (and colour); the rest are copies.
  function tpl(k, col) {
    const K = KIND[k], key = k + ':' + (col == null ? '' : col); if (TPL[key]) return TPL[key]; if (!has(k)) return null;
    const o = OL.parse(DATA[K.src]); look(o, K, col != null ? col : K.color); o.traverse(n => { if (n.isMesh) n.userData.shared = 1 }); const box = skinBox(o); return TPL[key] = { o, box, size: box.getSize(new T.Vector3()) }
  }
  // A copy that shares shapes and colours but has its own skeleton, so each animal moves on its own.
  function walk2(a, b, f) { f(a, b); for (let i = 0; i < a.children.length; i++) walk2(a.children[i], b.children[i], f) }
  function copy(src) {
    const c = src.clone(true), map = new Map(); walk2(src, c, (a, b) => map.set(a, b));
    c.traverse(n => { if (!n.isSkinnedMesh) return; let s = null; for (const [a, b] of map) if (b === n) { s = a; break } n.bind(new T.Skeleton(s.skeleton.bones.map(b => map.get(b)), s.skeleton.boneInverses), s.bindMatrix) });
    c.animations = src.animations; return c
  }
  // A new animal inside group p, facing +x like the animals made in code, `len` long in p's own units.
  // Returns the animal's group, or null when its model is not loaded or this scene already has as many as it should.
  function put(p, k, len, o = {}) {
    if (!has(k) || (!CFG.on && !o.forwardZ)) return null; const sc0 = sceneOf(p); if (sc0 && !o.force) { const mine = LIVE.filter(g => g.userData.sc === sc0), fly = !!KIND[k].fly; // Birds and fish have their own limit, so big flocks on the ground never leave the sky empty.
      if (fly ? mine.filter(g => g.userData.fly).length >= CFG.birds : mine.filter(g => !g.userData.fly).length >= CFG.max || mine.filter(g => g.userData.kind === k).length >= CFG.each) return null }
    const K = KIND[k], tp = tpl(k, o.color); if (!tp) return null; const src = copy(tp.o), long = Math.max(tp.size.x, tp.size.z), sc = (len || K.len) / long;
    const g = new T.Group(); g.rotation.y = o.forwardZ ? 0 : Math.PI / 2; p.add(g); // The files face +z; the scene's animals face +x.
    const hd = new T.Group(); hd.scale.setScalar(sc); const ct = tp.box.getCenter(new T.Vector3()); hd.position.set(-ct.x * sc, -tp.box.min.y * sc, -ct.z * sc); // Centred where the code-made animal stood.
    hd.add(src); g.add(hd); // The size goes on a holder: the animations move the file's own root.
    const mx = new T.AnimationMixer(src), acts = {}; for (const [nm, clip] of Object.entries(K.clips)) { const c = (src.animations || []).find(a => a.name.includes(clip)); if (c) acts[nm] = mx.clipAction(c) }
    let cur = null, curN = ''; const play = (nm, fade = .35) => { const a = acts[nm]; if (!a || a === cur) return; a.reset().play(); if (cur) cur.crossFadeTo(a, fade, false); cur = a; curN = nm };
    g.userData = { kind: k, mixer: mx, play, acts, now: () => curN, len: len || K.len, fly: !!K.fly, auto: o.auto !== false, sc: sc0, v: 0, st: 0, nx: 3 + Math.random() * 6, wp: null, born: performance.now() };
    play(o.play || Object.keys(acts)[0], 0); mx.update(Math.random() * 3); LIVE.push(g); return g
  }
  // What the scene builders call: a model in place of the code-made animal, if models are switched on for scenes.
  const swap = (p, k, len, o) => CFG.swap ? put(p, k, len, o) : null;
  // A still plant or rock inside group p, standing on its origin, `h` tall in p's units (null if not loaded or this scene has enough).
  const PCOUNT = new WeakMap();
  function prop(p, k, h, o = {}) {
    if (!CFG.swap || !CFG.plants || !PROP[k]) return null; const sc0 = sceneOf(p), cap = o.cap != null ? o.cap : /tree|olive|pine/.test(k) ? CFG.trees : CFG.rocks, ck = o.cap != null ? k + '*' : k;
    if (sc0) { const c = PCOUNT.get(sc0) || {}; if ((c[ck] || 0) >= cap) return null; c[ck] = (c[ck] || 0) + 1; PCOUNT.set(sc0, c) }
    const P = PROP[k], i = o.v != null ? o.v % P.src.length : Math.floor(Math.random() * P.src.length); if (!has(k + i)) return null; const tp = tpl(k + i); if (!tp) return null;
    const c = tp.o.clone(true), sc = (h || P.h) / tp.size.y, g = new T.Group(); g.scale.setScalar(sc); const ct = tp.box.getCenter(new T.Vector3()); c.position.set(-ct.x, -tp.box.min.y, -ct.z); g.add(c); g.rotation.y = o.r != null ? o.r : Math.random() * 6.28; p.add(g); return g
  }
  // Plants and stones scattered over a piece of land: where(i) gives [x, z] or null, h(x, z) the ground height, s the size of the place.
  // Green land gets bushes, ferns, plants, flowers and stones; dry land stones of every size and a few tough plants.
  // Some stones lie in rows: the field walls of the hill country, made of the stones the farmers cleared.
  function dress(p, n, where, h, s = 1, dry = false) {
    if (!CFG.swap || !CFG.plants) return 0; let c = 0; n = Math.round(n * Math.max(0, CFG.dress) / 100); if (!n) return 0; // Plants and stones setting (%).
    const one = (k, x, z, hh, r) => { const g = prop(p, k, hh, { cap: 4000, r }); if (g) { g.position.set(x, h(x, z) - .01 * s, z); c++ } return g };
    const GREEN = ['bush', 'rock', 'fern', 'flowers', 'bushf', 'plant', 'rock', 'flowers'], DRY = ['rock', 'rock', 'rock', 'plant'];
    for (let i = 0; i < n; i++) { const q = where(i); if (!q) continue; const k = (dry ? DRY : GREEN)[i % (dry ? 4 : 8)], base = PROP[k].h * s;
      one(k, q[0], q[1], k === 'rock' ? base * (dry ? .6 + Math.random() * 2.2 : .5 + Math.random() * 1.2) : base * (.7 + Math.random() * .6)) }
    // Two short field walls of piled stones.
    if (!dry) for (let w = 0; w < 2; w++) { const q = where(n + w); if (!q) continue; const a = Math.random() * 3.14, len = 6 + Math.floor(Math.random() * 4);
      for (let j = 0; j < len; j++) { const x = q[0] + Math.cos(a) * j * .3 * s, z = q[1] + Math.sin(a) * j * .3 * s; one('rock', x, z, PROP.rock.h * s * (.9 + Math.random() * .5)); if (j % 2) { const t = one('rock', x + .05 * s, z, PROP.rock.h * s * .7); if (t) t.position.y += .12 * s } } }
    return c
  }
  // The older test page places animals by position.
  function spawn(p, k, x = 0, z = 0, r = 0, s = 1) { const w = new T.Group(); w.position.set(x, 0, z); w.rotation.y = r; p.add(w); const g = put(w, k, KIND[k] && KIND[k].len * s, { forwardZ: true }); if (!g) { p.remove(w); return null } w.userData = g.userData; return w }
  function sceneOf(o) { while (o && o.parent) o = o.parent; return o && o.isScene ? o : null }
  // Every frame: animations play, and an animal walks when the scene moves it and stands when it stops.
  const WP = new T.Vector3(), WS = new T.Vector3(); let last = 0;
  function tick(dt0) {
    const now = performance.now(), dt = dt0 != null ? dt0 : Math.min(.05, last ? (now - last) / 1000 : 0); if (dt0 == null) { if (now - last < 4) return; last = now } if (!dt) return;
    for (let i = LIVE.length - 1; i >= 0; i--) {
      const g = LIVE[i], u = g.userData, sc = sceneOf(g);
      if (!sc) { if (now - u.born > 3000) LIVE.splice(i, 1); continue } u.sc = sc; // Gone with its scene.
      if (!sc.userData.mdlHook) { sc.userData.mdlHook = 1; const prev = sc.onBeforeRender; sc.onBeforeRender = function (r, s, c) { sc.userData.drawn = performance.now(); sc.userData.cam = c; return prev.apply(this, arguments) } }
      if (now - (sc.userData.drawn || 0) > 500) continue; // Its scene is not on screen: no need to move its bones.
      if (u.auto && !u.fly) {
        g.getWorldPosition(WP); g.getWorldScale(WS); if (u.wp) { const sp = WP.distanceTo(u.wp) / dt / (u.len * WS.x); u.v += (sp - u.v) * Math.min(1, dt * 6) } u.wp = (u.wp || new T.Vector3()).copy(WP);
        const want = u.v > 1.7 && u.acts.run ? 'run' : u.v > .12 && u.acts.walk ? 'walk' : null;
        if (want) { if (u.now() !== want) u.play(want, .25); const a = u.acts[want]; a.timeScale = Math.max(.6, Math.min(1.6, u.v / (want === 'run' ? 2.4 : .7))) }
        else if ((u.nx -= dt) < 0 || u.now() === 'walk' || u.now() === 'run') { u.nx = 4 + Math.random() * 7; u.play(u.acts.eat && u.now() === 'idle' && Math.random() < .55 ? 'eat' : 'idle', .5) }
      }
      // Far from the camera the bones move four times less often: nobody sees the difference, phones feel it.
      const cm = sc.userData.cam; u.acc = (u.acc || 0) + dt; if (cm) { g.getWorldPosition(WP); if (WP.distanceTo(cm.position) > 14 && (u.fr = (u.fr || 0) + 1) % 4) continue }
      u.mixer.update(u.acc); u.acc = 0;
    }
  }
  function forget(p) { for (let i = LIVE.length - 1; i >= 0; i--) { let n = LIVE[i]; while (n && n !== p) n = n.parent; if (n === p) LIVE.splice(i, 1) } }
  return { load, get ready() { return start() }, config, has, put, swap, prop, dress, PROP, spawn, tick, forget, KIND, CFG, count: () => LIVE.length, size: (k, len) => { const tp = tpl(k); if (!tp) return null; const f = (len || KIND[k].len) / Math.max(tp.size.x, tp.size.z); return [tp.size.x * f, tp.size.y * f, tp.size.z * f].map(v => +v.toFixed(2)) },
    where: (k, sc) => LIVE.filter(g => (!k || g.userData.kind === k) && (!sc || g.userData.sc === sc)).map(g => { g.getWorldPosition(WP); return [+WP.x.toFixed(1), +WP.z.toFixed(1)] }) };
})();
window.MODELS = MODELS; // Scene files check window.MODELS, so they still work without this file.
