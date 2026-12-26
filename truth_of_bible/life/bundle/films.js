// Walk with Jesus: the films. Each moment of a level is a short film, described in Frappe as JSON:
//   {kit, time, cast:[[role,x,z,face,pose,y]], props:[[kind,x,z,y,s,r]], acts:[{do,on,to,by,at}], cam:[[p],[t]], cam2:[[p],[t]], tags:[[nameKey,on,when]]}
// A tap on each act makes it happen. Special kits (magi_star, magi_gate, herod_hall, magi_bow, magi_gifts) are the
// hand-made wise-men films. Every film gives the same object: {g, sky, s0, s1, dur, acts, tags, upd, st}.
'use strict';
const FILMS = (() => {
  const L = LIFE3D, { MT, MC, G, lumpy, fbm, n3, merge, M, add, ball, box, V, limb, lathe, sprite, rnd, ez, seg, person, baby, camel, donkey, sheep, palm, tree, stable, star, gold, wood, faceTo } = L;
  const FL2 = V(0, 0);
  const beardM = {}; const bm = c => beardM[c] || (beardM[c] = MT(new T.Color(c).getHex(), 'hair', [2, 2], { roughness: .9 }));
  // Who is who: robe colour, what they wear, size.
  const ROLES = {
    mary: [0xe6d6c4, { veil: 0x2f62b5 }, .86], joseph: [0x4f6b5a, { beard: '#3a251b', turban: 0xd9c39a, staff: 1, mantle: 0x7a5a3e, tassels: 1 }, .98],
    angel: [0xfdf8ee, { wings: 1, halo: 1 }, 1.06], zechariah: [0xece4d4, { mitre: 0xf6f0e2, beard: '#e9e2d6', sash: 0x2f62b5 }, .98],
    priest: [0xece4d4, { mitre: 0xf6f0e2, beard: '#3a251b', sash: 0x9c2233 }, .96], elizabeth: [0x8a5a3c, { veil: 0xc9a27a, age: 'elder' }, .88],
    shepherd: [0xcdbb98, { turban: 0xe8dcc2, beard: '#2a1c17', staff: 1, dress: 'work', belt: 0x7a5a3e }, .94], shepherd2: [0x8d6a4a, { turban: 0xb9a88a, beard: '#4a3021', staff: 1, dress: 'work' }, .92],
    boy: [0xd8ccb0, { age: 'child', hair: 'curly', belt: 0x9a3b2e }, .74], jesus12: [0xe8dccb, { sash: 0x9c2233, age: 'young' }, .74], child: [0xf3e9d8, { age: 'child', hair: 'curly' }, .56], youngjohn: [0x8a6a3a, { beard: '#4a3021', age: 'young' }, .9],
    simeon: [0xd8d0c0, { beard: '#f2ede4', turban: 0xece4d4, mantle: 0x6b5a44, tassels: 1 }, .95], anna: [0x5a4a6a, { head: 'shawl', veil: 0x34507a, age: 'elder', staff: 1 }, .84],
    herod: [0xe8e0d0, { head: 'diadem', hair: 'curly', mantle: 0x5a2a5e, trim: 0xd8b45a, beard: '#2a1c17', beardS: 'short' }, .98], teacher: [0xe6dcc6, { turban: 0xf2ece0, band: 0x2f62b5, beard: '#d8d2c4', tefillin: 1, mantle: 0xf0e8d6, tassels: 'long' }, .96],
    scribe: [0x3e5f8a, { turban: 0xe8e2d4, beard: '#2a1c17', tefillin: 1, scroll: 1, mantle: 0xe6dcc6, tassels: 'long' }, .95], soldier: [0x9a2a22, { helmet: 1, spear: 1, shield: 1 }, .98],
    luke: [0x5a6a8a, { beard: '#6a4a32' }, .96], elder: [0xcdbb98, { beard: '#e9e2d6', turban: 0xd8c8a8, staff: 1, mantle: 0x6b5a44, tassels: 1 }, .95],
    man: [0xd9ccae, { turban: 0xc9b48a, beard: '#3a251b', mantle: 0x34507a, tassels: 1 }, .95], man2: [0xcdbb98, { turban: 0xe8dcc2, beard: '#2a1c17', mantle: 0x7a5a3e, tassels: 1 }, .93],
    woman: [0x9a5a4a, { veil: 0xd8b48a }, .86], woman2: [0x6a7a52, { veil: 0xc8b89a }, .85], messenger: [0x8a7a5a, { turban: 0xd9913a }, .9],
    abraham: [0x7a5a3a, { beard: '#f2ede4', turban: 0xe8dcc2, staff: 1, mantle: 0xcdbb98 }, .97], david: [0x2f4f8a, { crown: 1, beard: '#6a4a32', cape: 0x9c2233 }, .98],
    adam: [0xc9a27a, { beard: '#4a3021' }, .96], eve: [0xb98a6a, { veil: 0x8a5a3c }, .88], john: [0x8a6a3a, { beard: '#2a1c17' }, .97],
    // Era II. Jesus as a man: a plain white robe with a red sash, brown hair and beard. The tempter is a figure in dark robes.
    jesus: [0xf4efe4, { sash: 0x9c2233, beard: '#4a3021' }, .98],
    // People of the later eras.
    judas: [0x4a3a2a, { turban: 0x6a5a3a, beard: '#1e140f', sash: 0x8a6a2a }, .95], thomas: [0x5a7a5a, { turban: 0xd8ccb0, beard: '#3a251b' }, .95],
    pilate: [0xf2ece0, { cape: 0x8a1f2a, sash: 0xc8a040 }, 1], caiaphas: [0xf4f0e6, { dress: 'highpriest', head: 'priest', beard: '#d8d0c0', sash: 0x7a2a6a }, 1],
    martha: [0x8a5a3a, { veil: 0xe2d4b8 }, .92], marym: [0x7a3a4a, { veil: 0xd8c8b0 }, .92], lazarus: [0xe8e0d0, { beard: '#3a251b' }, .95],
    zacchaeus: [0x6a4a8a, { turban: 0xd9c39a, beard: '#2a1c17', cape: 0x8a6a2a }, .78], centurion: [0x8a2a22, { helmet: 1, crest: 'across', cape: 0x5a1a14 }, 1],
    cleopas: [0x6a6a4a, { turban: 0xd8ccb0, beard: '#5a3a24' }, .95], widow: [0x3a3a44, { head: 'shawl', veil: 0x2a2a30 }, .9], youngman: [0x9a3b2e, { age: 'young', hair: 'curly', mantle: 0xd8ccb0, tassels: 1 }, .94],
    girl: [0xb58a3c, { age: 'child', hair: 'long', belt: 0x34507a }, .76], blind: [0x8a7a62, { turban: 0xa8987e, beard: '#4a3a2a' }, .94], rich: [0x6a2a5a, { turban: 0xe8c860, cape: 0xc8a040 }, .96], tempter: [0x2a2430, { cape: 0x1a1420, turban: 0x1a1420 }, .98],
    peter: [0xd9ccae, { turban: 0xd8c8a8, beard: '#5a3a24', mantle: 0x34507a, tassels: 1 }, .96], andrew: [0xcdbb98, { turban: 0xe8dcc2, beard: '#3a251b', mantle: 0x6b6a3e, tassels: 1 }, .94], philip: [0x4f6b8a, { beard: '#2a1c17' }, .94],
    nathanael: [0x8a5a3a, { turban: 0xd9c39a, beard: '#2a1c17' }, .94], nicodemus: [0x3e4f7a, { turban: 0xe8e2d4, beard: '#d8d2c4', cape: 0x6a2a4a, tefillin: 1 }, .96],
    samaritan: [0x8a4a5a, { veil: 0xe0c89a }, .86], nobleman: [0x5a3a6a, { cape: 0x8a6a2a, turban: 0xe8dcc2, beard: '#2a1c17' }, .97], servant: [0x9a8a6a, { turban: 0xc8b890 }, .9],
    // Era III. James and John (sons of Zebedee), their father, Matthew at the tax table, Pharisees, the sick and the healed.
    james: [0x6a4a3a, { turban: 0xc8b890, beard: '#2a1c17', mantle: 0xcdbb98, tassels: 1 }, .95], johnz: [0x9a3b2e, { beard: '#5a3a24', age: 'young', mantle: 0xd8ccb0, tassels: 1 }, .92], zebedee: [0x7a6a52, { turban: 0xe8dcc2, beard: '#d8d2c4' }, .95],
    matthew: [0x6a3a5a, { turban: 0xd9c39a, beard: '#3a251b', cape: 0x8a6a2a }, .94], pharisee: [0xe6dcc6, { turban: 0xf2ece0, band: 0x1e2f4a, beard: '#2a1c17', tefillin: 1, mantle: 0xf0e8d6, tassels: 'long' }, .96],
    pharisee2: [0x4a3a5a, { turban: 0xe8e2d4, band: 0x2f2a4a, beard: '#d8d2c4', tefillin: 1, mantle: 0xe6dcc6, tassels: 'long' }, .95], leper: [0x9a917c, { veil: 0x8a826e }, .9], sick: [0xd8ccb4, { beard: '#4a3021' }, .92],
    mil: [0x7a5a6a, { head: 'shawl', veil: 0xb8a890, age: 'elder' }, .84], demon: [0x4a3e34, { beard: '#2a1c17' }, .93], fisher: [0xcdbf9e, { turban: 0xb8a47a, beard: '#3a251b', dress: 'work', net: 1 }, .93],
    wise1: [0x9c2233, { cape: 0xb5303f, crown: 1, beard: '#e9e2d6' }, 1], wise2: [0x4a2f86, { cape: 0x5d3da3, turban: 0xf0e2c4, wrap: 1, beard: '#2a1c17' }, 1], wise3: [0x116a5e, { cape: 0x168374, turban: 0xd9913a, wrap: 1, beard: '#4a3021' }, 1],
  };
  // Tags shown without being listed: roles that are always the same person.
  const AUTO = { james: 'james', johnz: 'john_z', matthew: 'matthew', jesus: 'jesus', peter: 'peter', andrew: 'andrew', philip: 'philip', nathanael: 'nathanael', nicodemus: 'nicodemus', samaritan: 'samaritan_woman', nobleman: 'nobleman', tempter: 'the_tempter', mary: 'mary', joseph: 'joseph', zechariah: 'zechariah', elizabeth: 'elizabeth', herod: 'herod', simeon: 'simeon', anna: 'anna', jesus12: 'jesus', luke: 'luke', david: 'david', abraham: 'abraham', adam: 'adam', john: 'john', judas: 'judas', thomas: 'thomas', pilate: 'pilate', caiaphas: 'caiaphas', martha: 'martha', marym: 'mary_magdalene', lazarus: 'lazarus', zacchaeus: 'zacchaeus', cleopas: 'cleopas' };
  const opts = o => { const r = { ...o }; if (typeof r.beard === 'string') r.beard = bm(r.beard); return r };

  // Places. Each returns {sky:'night'|..., fog}. `time` changes the sky outside.
  const fogs = { night: [0x2a3466, 16, 50], dusk: [0x8a6a72, 18, 55], day: [0xdfe8f0, 22, 70], indoor: [0x140d0a, 10, 26], heaven: [0xf2dcae, 20, 60], storm: [0x4a525c, 12, 42], sorrow: [0xa9adb2, 16, 52], darkness: [0x2a1410, 12, 40], dawn: [0xe8c0a8, 20, 64], festival: [0xdfe8f0, 22, 70] };
  // Ground: flat where people stand, rising into rough land further out, with grass tufts or dry scrub.
  const H = (x, z, r = 18) => { const d = Math.hypot(x, z), k = Math.min(1, Math.max(0, (d - 6.5) / (r - 6.5))); return k * k * 2.4 * fbm(x * .12 + 3, 0, z * .12, 4) + (d > 3.5 ? .05 * (n3(x * 1.3, 0, z * 1.3) - .5) : 0) };
  const isGreen = c => { const k = new T.Color(c); return k.g > k.r * .92 };
  function ground(p, c = 0xc99a6b, r = 18) {
    const geo = G('terrain' + r, () => { const g = new T.PlaneGeometry(r * 2.6, r * 2.6, 84, 84); g.rotateX(-Math.PI / 2); const q = g.attributes.position; for (let i = 0; i < q.count; i++) q.setY(i, H(q.getX(i), q.getZ(i), r)); g.computeVertexNormals(); return g });
    const gr = isGreen(c); add(p, geo, MT(c, gr ? 'grass' : 'sand', [r * .7, r * .7], { roughness: 1 }), 0, 0, 0).castShadow = false; tufts(p, gr, r)
  }
  function tufts(p, green, r = 18) {
    const geo = G('tuft', () => { const b = []; for (let i = 0; i < 9; i++) { const c = new T.ConeGeometry(.014, .2 + (i % 3) * .06, 3, 1); c.translate(0, .1, 0); c.rotateZ((i % 2 ? 1 : -1) * (.15 + (i % 3) * .1)); c.rotateY(i * .7); b.push(c) } return merge(b) });
    const n = green ? 420 : 90, im = new T.InstancedMesh(geo, MC('tuft' + green, () => MT(green ? 0x5f7d38 : 0xa08c58, 'leaf', [1, 1], { roughness: 1 })), n), q = new T.Object3D();
    for (let i = 0; i < n; i++) { const a = rnd() * 6.283, d = 1.6 + Math.pow(rnd(), .7) * 13, x = Math.cos(a) * d, z = Math.sin(a) * d; q.position.set(x, H(x, z, r) - .02, z); q.rotation.set(0, rnd() * 6, 0); q.scale.setScalar(.6 + rnd() * (green ? 1 : .6)); q.updateMatrix(); im.setMatrixAt(i, q.matrix) }
    im.receiveShadow = true; im.castShadow = false; p.add(im)
  }
  const HILL = i => G('hill' + i, () => lumpy(new T.SphereGeometry(1, 40, 24), .34, 1.3, i * 5.1));
  function hills(p, c, n = 7, d = 14) { const m = MT(c, isGreen(c) ? 'grass' : 'sand', [5, 3], { roughness: 1 }); for (let i = 0; i < n; i++) { const a = -1.2 + i * (2.4 / (n - 1)), r = d + rnd() * 6; const h = add(p, HILL(i % 3), m, Math.sin(a) * r, -1.4, -Math.cos(a) * r, [4 + rnd() * 4, 2.6 + rnd() * 2.4, 3.2]); h.rotation.y = rnd() * 6; h.castShadow = false } }
  const ROCK = i => G('rock' + i, () => lumpy(new T.DodecahedronGeometry(1, 1), .28, 1.8, i * 3.7));
  function stones(p, n, x0, x1, z0, z1, c = 0x9b7a5e) { const m = MT(c, 'plaster', [1, 1], { roughness: .95 }); for (let i = 0; i < n; i++) { const k = .6 + rnd() * .9, x = x0 + rnd() * (x1 - x0), z = z0 + rnd() * (z1 - z0), rk = window.MODELS && MODELS.prop(p, 'rock', .22 * k); if (rk) { rk.position.set(x, H(x, z), z); continue } const o = add(p, ROCK(i % 4), m, x, H(x, z) + .02, z, [.15 * k, .09 * k, .12 * k]); o.rotation.set(rnd(), rnd() * 6, rnd()) } }
  const room = (p, wall, floor, win) => {
    add(p, box, MT(floor, 'stone', [6, 5], { roughness: .9 }), 0, -.05, 0, [9, .1, 7]).castShadow = false; const wm = MT(wall, 'plaster', [4, 2]); add(p, box, wm, 0, 2, -3, [9, 4.2, .2]); for (const q of [-1, 1]) add(p, box, wm, q * 4.5, 2, 0, [.2, 4.2, 6]);
    for (let i = 0; i < 7; i++) add(p, box, wood, -3.9 + i * 1.3, 4.05, -.5, [.16, .16, 5.2]);
    add(p, box, MT(new T.Color(wall).multiplyScalar(.7).getHex(), 'plaster', [6, 1]), 0, .12, -2.88, [9, .24, .05]);
    if (win) { add(p, box, new T.MeshBasicMaterial({ color: win, fog: false }), 1.6, 2.4, -2.88, [1.1, .9, .05]); for (let i = 0; i < 3; i++) add(p, box, wood, 1.33 + i * .27, 2.4, -2.85, [.04, .9, .04]); add(p, box, wood, 1.6, 1.92, -2.82, [1.3, .06, .14]); sprite(p, 1.6, 2.5, -2.8, 1.4, 1.4, .7, 0xffe2a6); const sh = sprite(p, 1.1, 1.3, -1.4, 1.6, 3.6, win === 0xcfe3f5 ? .22 : .08, 0xffe9c0); sh.material.rotation = .5 }
  };
  // A house of the land: plastered walls, a flat roof with a low wall round it, beam ends, a framed door, a small window, outside stairs and a water jar.
  const JAR = () => G('jar', () => new T.LatheGeometry([[0, 0], [.12, 0], [.18, .15], [.14, .32], [.07, .38], [.09, .44], [0, .44]].map(([a, b]) => new T.Vector2(a, b)), 20));
  const house = (p, x, z, r = 0, c = 0xd9b48a, s = 1, lit = true) => {
    const g = new T.Group(); g.position.set(x, 0, z); g.rotation.y = r; g.scale.setScalar(s); p.add(g); const w = MT(c, 'plaster', [2, 2]), w2 = MT(new T.Color(c).multiplyScalar(.84).getHex(), 'plaster', [2, 1]), wd = MT(0x5a3a24, 'wood', [1, 2]), bm2 = MT(0x6b4a30, 'wood', [1, 1]);
    add(g, box, w, 0, .9, 0, [2, 1.8, 1.6]); add(g, box, w2, 0, 1.85, 0, [2.12, .1, 1.72]);
    for (const [px, pz, sx, sz] of [[0, .82, 2.12, .08], [0, -.82, 2.12, .08], [1.02, 0, .08, 1.6], [-1.02, 0, .08, 1.6]]) add(g, box, w, px, 1.98, pz, [sx, .18, sz]);
    for (let i = 0; i < 5; i++) { const b = add(g, G('beam', () => new T.CylinderGeometry(.045, .05, .26, 8)), bm2, -.8 + i * .4, 1.7, .84); b.rotation.x = 1.57 }
    add(g, box, wd, -.4, .5, .81, [.42, 1, .04]); add(g, box, w2, -.4, 1.06, .83, [.62, .1, .08]); for (const q of [-.64, -.16]) add(g, box, w2, q, .5, .83, [.06, 1, .07]); add(g, ball, M(0xb08a3a, { metalness: .7, roughness: .3 }), -.27, .52, .84, [.025, .025, .02]);
    add(g, box, lit ? new T.MeshBasicMaterial({ color: 0xffc76a, fog: false }) : M(0x2a1e16), .5, 1.1, .81, [.3, .3, .04]).castShadow = false; add(g, box, w2, .5, .93, .84, [.42, .04, .08]); for (const q of [-1, 1]) add(g, box, wd, .5 + q * .07, 1.1, .835, [.025, .3, .025]);
    if (lit) sprite(g, .5, 1.1, .9, .7, .7, .35, 0xffb35c);
    for (let i = 0; i < 4; i++) add(g, box, w2, 1.2, .2 + i * .4, -.5 + i * .3, [.4, .4, .4]);
    add(g, JAR(), MC('jar', () => MT(0xa8643c, 'plaster', [1, 1], { roughness: .8 })), -.92, 0, .98);
    return g
  };
  const KITS = {
    room(p, o) { room(p, o.wall || 0xb48a63, o.floor || 0x7a5a3c, o.time === 'day' ? 0xcfe3f5 : 0x1d2a5a); lamp(p, -2.6, -2.5, 1.9); return { sky: false, bg: 0x140d0a, fog: 'indoor', light: 'indoor' } },
    study(p, o) { const r = KITS.room(p, { ...o, wall: 0x9a7656, floor: 0x6f5038 }); prop(p, ['table', -.1, -.6]); for (let i = 0; i < 4; i++) { const s = add(p, new T.CylinderGeometry(.06, .06, .5, 12), M(0xefe2c0), 2.4 + (i % 2) * .2, .32 + Math.floor(i / 2) * .14, -2.4 + i * .05); s.rotation.z = Math.PI / 2 } add(p, box, wood, 2.5, .2, -2.4, [1, .4, .6]); return r },
    temple(p, o) {
      const gd = M(0xffc24a, { metalness: .6, roughness: .35 }); add(p, box, MT(0xb9a27a, 'stone', [7, 6], { roughness: .85 }), 0, -.05, 0, [10, .1, 8]).castShadow = false;
      add(p, box, M(0xd6b25a, { metalness: .4, roughness: .5 }), 0, 2.2, -3.2, [9, 4.6, .2]); for (const q of [-1, 1]) add(p, box, M(0xd6b25a, { metalness: .4, roughness: .5 }), q * 4.6, 2.2, 0, [.2, 4.6, 6.6]);
      add(p, box, M(0x3a2a6a), 0, 2.1, -3.05, [3.4, 4.2, .05]); add(p, box, M(0x9c2233), 0, 2.1, -3.0, [1.1, 4.2, .05]); add(p, box, gd, 0, 4.3, -3, [3.6, .15, .1]);
      for (const q of [-1, 1]) { add(p, new T.CylinderGeometry(.24, .26, 4.4, 20), gd, q * 2.4, 2.2, -2.6) } prop(p, ['lamp', -2.6, -1.6]); add(p, box, gd, 2.6, .5, -1.6, [.9, 1, .5]); for (let i = 0; i < 6; i++) add(p, box, M(0xf2e2c0), 2.35 + (i % 3) * .25, 1.06, -1.6 + Math.floor(i / 3) * .2 - .1, [.2, .08, .16]);
      return { sky: false, bg: 0x120c0a, fog: 'indoor', light: 'indoor' }
    },
    court(p, o) {
      ground(p, 0xd8c49a); const wh = MT(0xf2ead8, 'plaster', [1, 3], { roughness: .7 }), st = MT(0xd8c49a, 'stone', [8, 2]); add(p, box, st, 0, .15, -4, [12, .3, 3]); add(p, box, st, 0, .45, -4.6, [12, .3, 2]);
      for (let i = 0; i < 9; i++) { add(p, new T.CylinderGeometry(.22, .24, 3.6, 16), wh, -5.2 + i * 1.3, 2.4, -4.8); } add(p, box, M(0xe8dcc0), 0, 4.3, -4.8, [12, .3, .8]); add(p, box, M(0xe3c25e, { metalness: .5, roughness: .4 }), 0, 4.5, -4.8, [12, .08, .9]);
      add(p, box, MT(0xf2ead8, 'stone', [3, 4]), 0, 5.4, -9, [5, 6, 4]); add(p, box, M(0xe3c25e, { metalness: .6, roughness: .35 }), 0, 8.45, -9, [5.2, .12, 4.2]); return { sky: o.time || 'day', light: o.time || 'day' }
    },
    stable(p, o) { ground(p); const c = stable(p, 0, 0, o.z || -1.55, 1, { mary: o.mary !== false, joseph: o.joseph !== false, child: o.child !== false, sheep: 1 }); p.userData.stable = c; starOver(p, (o.z || -1.55) - 2.5); stones(p, 14, -6, 6, 1.5, 4.5); return { sky: 'night', light: 'night' } },
    field(p, o) { ground(p, 0x7a7a4a); hills(p, 0x5a6a42); for (let i = 0; i < 9; i++) sheep(p, -3.5 + rnd() * 7, -2.5 + rnd() * 3, rnd() * 6, .9); stones(p, 10, -6, 6, -4, 4); return { sky: o.time || 'night', light: o.time || 'night' } },
    desert(p, o) { ground(p, 0xc99a6b); add(p, ball, M(0xc49464, { roughness: 1 }), -3, -1.6, -5, [6, 2.2, 3]).castShadow = false; add(p, ball, M(0xb98a5e, { roughness: 1 }), 4, -1.8, -7, [7, 2.6, 3]).castShadow = false; palm(p, 3.6, 0, -3.6, .8, -1); stones(p, 12, -6, 6, -3, 4); return { sky: o.time || 'night', light: o.time || 'night' } },
    egypt(p, o) { const r = KITS.desert(p, o); for (const [x, z, s] of [[-5, -12, 3], [-1.5, -15, 2.2], [-7.5, -16, 1.8]]) { const m = add(p, new T.ConeGeometry(1, 1.1, 4), M(0xd8b06c, { flatShading: true }), x, .55 * s, z, [s, s, s]); m.rotation.y = .785 } palm(p, -2.8, 0, -2.6, .7, 1); return r },
    street(p, o) { ground(p, 0xb98f6a); for (const q of [-1, 1]) for (let i = 0; i < 3; i++) house(p, q * 3.6, -1 - i * 2.6, q > 0 ? -Math.PI / 2 : Math.PI / 2, [0xd9b48a, 0xc79e78, 0xe2d1b0][i], 1, o.time !== 'day'); return { sky: o.time || 'night', light: o.time || 'night' } },
    hill(p, o) { ground(p, 0x8aa25a); hills(p, 0x6f8a4a); for (const [x, z, s] of [[-3.4, -2.6, 1], [3.8, -3.4, 1.2], [-5, 1, .9], [5, .4, .8]]) tree(p, x, z, s); house(p, 2.6, -5, -.3, 0xe2d1b0, 1, false); return { sky: o.time || 'day', light: o.time || 'day' } },
    village(p, o) { ground(p, 0x9aac62); hills(p, 0x6f8a4a); house(p, -3, -3.6, .3, 0xeadcc0, 1, o.time !== 'day'); house(p, 2.8, -4, -.4, 0xe2d1b0, 1, o.time !== 'day'); house(p, .3, -6.5, 0, 0xd9c6a2, 1.1, o.time !== 'day'); tree(p, -5, -1, 1); tree(p, 5.2, -1.5, .9); return { sky: o.time || 'day', light: o.time || 'day' } },
    road(p, o) { ground(p, o.time === 'day' ? 0xd2b07a : 0xc99a6b); const rd = add(p, new T.PlaneGeometry(2.4, 40), M(0xe2c690, { roughness: 1 }), 0, .01, -10); rd.rotation.x = -Math.PI / 2; rd.castShadow = false; hills(p, o.time === 'day' ? 0xb08a5a : 0x8d7486); palm(p, -3.4, 0, -4, .9, 1); palm(p, 3.8, 0, -7, 1, -1); stones(p, 14, -6, 6, -6, 4); return { sky: o.time || 'day', light: o.time || 'day' } },
    garden(p, o) { ground(p, 0x6f9f52); for (let i = 0; i < 10; i++) { const a = rnd() * 6.3, r = 3 + rnd() * 5; tree(p, Math.cos(a) * r, -Math.abs(Math.sin(a) * r) - 1, .8 + rnd() * .6, [0x4f8a3e, 0x5a9a48, 0x3f7a3a][i % 3]) } const rv = add(p, new T.PlaneGeometry(14, 1.2), M(0x2f7fb0, { roughness: .06, metalness: .35, envMapIntensity: 1.6 }), 0, .02, -4.5); rv.rotation.x = -Math.PI / 2; rv.castShadow = false; return { sky: o.time || 'heaven', light: 'heaven' } },
    sky(p, o) { const n = 160, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) a.set([-12 + rnd() * 24, rnd() * 10, -14 + rnd() * 10], i * 3); const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(a, 3)); p.add(new T.Points(g, new T.PointsMaterial({ map: L.soft, size: .35, color: 0xffe7b0, transparent: true, opacity: .8, depthWrite: false, blending: T.AdditiveBlending }))); return { sky: 'heaven', light: 'heaven', noGround: true } },
    river(p, o) { ground(p, 0xb8a26a); const rv = add(p, new T.PlaneGeometry(16, 3), M(0x2f7fb0, { roughness: .06, metalness: .35, envMapIntensity: 1.6 }), 0, .02, -2.6); rv.rotation.x = -Math.PI / 2; rv.castShadow = false; for (let i = 0; i < 14; i++) add(p, new T.ConeGeometry(.05, .8 + rnd() * .5, 5), M(0x6f8a4a), -6 + rnd() * 12, .4, -1.1 - rnd() * .3); hills(p, 0xa08a6a); return { sky: o.time || 'day', light: o.time || 'day' } },
    // Era III places. The lake: a sandy shore, the Sea of Galilee to the far hills, drying nets and moored boats.
    lake(p, o) {
      const sand = add(p, new T.PlaneGeometry(60, 24, 40, 12), MT(0xd2bc8a, 'sand', [20, 8], { roughness: 1 }), 0, 0, 10); sand.rotation.x = -Math.PI / 2; sand.castShadow = false; { const q = sand.geometry.attributes.position; for (let i = 0; i < q.count; i++) { const y = q.getY(i); q.setZ(i, .04 * Math.sin(q.getX(i) * 1.7) * Math.max(0, (y + 9) / 18)) } sand.geometry.computeVertexNormals() }
      const wet = add(p, new T.PlaneGeometry(60, 1.6), M(0x9c8a62, { roughness: .4 }), 0, .012, -1.6); wet.rotation.x = -Math.PI / 2; wet.castShadow = false;
      const wm = M(o.time === 'night' ? 0x1e3a5a : 0x3f88b0, { roughness: .08, metalness: .3, envMapIntensity: 1.5, transparent: true, opacity: .94 }), w = add(p, new T.PlaneGeometry(90, 60, 60, 30), wm, 0, .02, -32); w.rotation.x = -Math.PI / 2; w.castShadow = false; w.receiveShadow = true; WATER.push(w);
      for (let i = 0; i < 18; i++) { const x = -9 + rnd() * 18, z = -2.2 - rnd() * 9, f = sprite(p, x, .05, z, .9 + rnd() * 1.4, .08, .5, 0xffffff); f.material.opacity = .25; WAVES.push({ s: f, o: rnd() * 9, x }) }
      hills(p, isGreen(o.far || 0x6f8a4a) ? 0x6f8a4a : 0x8a7a5a, 8, 30); stones(p, 12, -7, 7, -1.2, 3, 0x8a7a66);
      for (const q of [-1, 1]) { for (const dx of [0, 1.6]) add(p, new T.CylinderGeometry(.04, .05, 1.6, 6), wood, q * 5.2 + dx, .8, .6); const n = add(p, new T.PlaneGeometry(1.6, 1.1), NETM(), q * 5.2 + .8, 1, .6); n.castShadow = false }
      if (o.boats !== false) for (const [x, z, r] of [[-4.6, -3.6, .3], [5, -4.4, -.5]]) prop(p, ['boat', x, z, 0, .9, r]);
      return { sky: o.time || 'day', light: o.time || 'day' }
    },
    // A synagogue: stone walls, benches round the sides, a raised reading place, the cupboard of scrolls and lamps.
    synagogue(p, o) {
      room(p, 0xc9b08a, 0x8a7a62, o.time === 'night' ? 0x1d2a5a : 0xcfe3f5); const st = MT(0xd8c49a, 'stone', [3, 1]);
      for (const q of [-1, 1]) for (let i = 0; i < 3; i++) add(p, box, st, q * 3.9, .25 + i * .0, -1.8 + i * 1.5, [.7, .5, 1.3]);
      add(p, box, st, 0, .2, -2.3, [2.4, .4, 1.1]); add(p, box, wood, 0, .9, -2.15, [.8, .1, .5]).rotation.x = -.3; add(p, box, wood, 0, .6, -2.15, [.12, .6, .12]);
      add(p, box, MT(0x6b4a30, 'wood', [1, 1]), 0, 1.9, -2.84, [1.4, 1.8, .1]); for (let i = 0; i < 3; i++) add(p, new T.CylinderGeometry(.07, .07, .55, 10), M(0xefe2c0), -.4 + i * .4, 1.75, -2.74).rotation.z = 1.57;
      add(p, box, M(0x9c2233), 0, 2.95, -2.82, [1.6, .16, .06]); prop(p, ['lampoil', -1.6, -2.3, .45]); prop(p, ['lampoil', 1.6, -2.3, .45]);
      if (o.time !== 'night') { const sh = sprite(p, 1.4, 2.2, -1.2, 1.8, 4.4, .16, 0xfff2cc); sh.material.rotation = .35 }
      return { sky: false, bg: 0x140d0a, fog: 'indoor', light: 'indoor' }
    },
    // A house full of people with the roof broken open: daylight pours in where the mat comes down.
    roofroom(p, o) {
      room(p, 0xb48a63, 0x7a5a3c, 0xcfe3f5); const hole = add(p, box, new T.MeshBasicMaterial({ color: 0xdfeefc, fog: false }), 0, 4.13, -.2, [1.4, .02, 1.1]); hole.castShadow = false;
      sprite(p, 0, 2.4, -.2, 2.2, 4.4, .22, 0xfff4d8); const l = new T.SpotLight(0xfff1d6, 30, 9, .5, .6, 1.4); l.position.set(0, 5, -.2); l.target.position.set(0, 0, -.2); p.add(l, l.target);
      for (let i = 0; i < 9; i++) add(p, ROCK(i % 4), MT(0x9a7a5a, 'plaster', [1, 1]), -.6 + rnd() * 1.2, .04, -.8 + rnd() * 1.2, [.06, .04, .05]);
      return { sky: false, bg: 0x140d0a, fog: 'indoor', light: 'indoor' }
    },
    // The pool of Bethesda: five porches of columns round green water; the sick lie on mats in the shade.
    pool(p, o) {
      add(p, box, MT(0xd8c49a, 'stone', [10, 8], { roughness: .9 }), 0, -.05, 0, [18, .1, 14]).castShadow = false; const wh = MT(0xf2ead8, 'plaster', [1, 3], { roughness: .7 });
      for (const q of [-1, 1]) for (let i = 0; i < 6; i++) add(p, new T.CylinderGeometry(.2, .22, 3.2, 14), wh, q * 3.8, 1.6, 1.2 - i * 1.3);
      for (const q of [-1, 1]) { add(p, box, M(0xe8dcc0), q * 3.8, 3.3, -2, [.9, .25, 8.2]); add(p, box, MT(0xa8743c, 'wood', [4, 1]), q * 4.6, 3.6, -2, [2.2, .1, 8.2]) }
      prop(p, ['pool', 0, -2.4]); for (const [x, z, r] of [[-3, .6, .2], [3.1, -.6, -.1], [-3.2, -3.4, 0]]) prop(p, ['bed', x, z, 0, .8, 1.57 + r]);
      return { sky: o.time || 'day', light: o.time || 'day' }
    },
    // The mountain: a grassy slope above the lake. Jesus sits on a rock; the crowd sits on the grass below, all facing him.
    mount(p, o) {
      ground(p, 0x8aa25a); hills(p, 0x6f8a4a, 7, 18); const lk = add(p, new T.PlaneGeometry(80, 30), M(0x4f98c0, { roughness: .1, metalness: .3, envMapIntensity: 1.3 }), 0, -1.2, 26); lk.rotation.x = -Math.PI / 2; lk.castShadow = false;
      const rk = add(p, ROCK(1), MT(0x9a8a72, 'plaster', [1, 1]), 0, .12, -1.9, [.55, .32, .45]); rk.castShadow = true;
      if (o.crowd !== false) { const rs = ['man', 'woman', 'man2', 'woman2', 'elder', 'boy', 'man', 'woman']; for (let i = 0; i < 16; i++) { const row = Math.floor(i / 6), a = -.9 + (i % 6) * .36 + row * .15, r = 3.2 + row * 1.1, x = Math.sin(a) * r, z = -1.9 + Math.cos(a) * r; if (Math.abs(x) < 1.1 && z < 1.4) continue; const role = rs[i % rs.length], rr = ROLES[role], f = person(p, x, -.3 * rr[2], z, rr[2] * .95, rr[0], opts(rr[1])); f.rotation.y = faceTo(-x, -1.9 - z); f.userData.pose = 'sit' } }
      for (const [x, z] of [[-5, -4], [5.4, -3], [-6.5, 2], [6.8, 1.5]]) tree(p, x, z, .9 + rnd() * .3, 0x8a9a5e);
      return { sky: o.time || 'day', light: o.time || 'day' }
    },
    // A path through ripe wheat, gold to the knees.
    wheat(p, o) { ground(p, 0xa89a5a); hills(p, 0x8a8a4a); prop(p, ['wheat', 0, 0]); tree(p, -5.5, -4, 1.1, 0x5a8a3e); tree(p, 6, -5, 1); return { sky: o.time || 'day', light: o.time || 'day' } },
    hall(p, o) { room(p, 0x7d6248, 0x8a7a66); const gd = M(0xffc24a, { metalness: .6, roughness: .35 }); add(p, box, M(0x5a2a5e), 0, 2.4, -2.88, [3.4, 3.4, .05]); for (const q of [-1, 1]) { add(p, new T.CylinderGeometry(.25, .28, 3.8, 24), MT(0xe8dcc6, 'plaster', [1, 3], { roughness: .6 }), q * 2.6, 1.9, -1.8); add(p, box, gd, q * 2.6, 3.85, -1.8, [.7, .15, .7]); torch(p, q * 3.6, 2.4, -2.7) } add(p, box, M(0x6b2a2a), 0, .9, -2.45, [1.4, 1.8, .25]); add(p, box, gd, 0, .35, -1.9, [1.4, .7, 1]); return { sky: false, bg: 0x120c0a, fog: 'indoor', light: 'indoor' } },
  };
  // Small things to place and act on.
  const BIRDS = [], flames = [], WATER = [], WAVES = [], FLOATS = [], SWAY = [], DUST = [];
  let netTex = null; const NETM = () => MC('netm', () => { if (!netTex) { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'); x.strokeStyle = '#d8ccb0'; x.lineWidth = 2; for (let i = 0; i <= 128; i += 12) { x.beginPath(); x.moveTo(i, 0); x.lineTo(i, 128); x.stroke(); x.beginPath(); x.moveTo(0, i); x.lineTo(128, i); x.stroke() } netTex = new T.CanvasTexture(c); netTex.wrapS = netTex.wrapT = T.RepeatWrapping; netTex.repeat.set(3, 2) } return new T.MeshStandardMaterial({ map: netTex, transparent: true, alphaTest: .3, side: T.DoubleSide, roughness: 1 }) });
  // Dust in the light: a few slow motes drifting in each film, so the air feels real.
  function dust(g, warm) { const n = 90, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) a.set([-3 + rnd() * 6, .2 + rnd() * 3, -2.6 + rnd() * 4.6], i * 3); const geo = new T.BufferGeometry(); geo.setAttribute('position', new T.BufferAttribute(a, 3)); const pt = new T.Points(geo, new T.PointsMaterial({ color: warm ? 0xfff0c8 : 0xe8eef8, size: .028, transparent: true, opacity: .55, depthWrite: false })); g.add(pt); DUST.push(pt) }
  function torch(p, x, y, z) { add(p, new T.CylinderGeometry(.05, .07, .5, 8), wood, x, y - .3, z); const s = sprite(p, x, y, z, .9, 1.2, .9, 0xffb35c), l = new T.PointLight(0xffa04a, 6, 7, 1.6); l.position.set(x, y + .1, z + .25); p.add(l); flames.push({ s, l, o: rnd() * 9, b: 6, w: .9, h: 1.2 }) }
  function lamp(p, x, z, y = 1.1) { const g = new T.Group(); g.position.set(x, 0, z); p.add(g); add(g, new T.CylinderGeometry(.04, .12, y, 10), M(0x6f4c36), 0, y / 2, 0); add(g, ball, M(0xb07a4a), 0, y + .05, 0, [.12, .06, .08]); const s = sprite(g, 0, y + .2, 0, .5, .7, .9, 0xffb35c), l = new T.PointLight(0xffa04a, 5, 6, 1.6); l.position.set(0, y + .3, .2); g.add(l); flames.push({ s, l, o: rnd() * 9, b: 5, w: .5, h: .7 }); return g }
  function starOver(p, z) { const s = new T.Group(); s.position.set(.3, 6.6, z); p.add(s); sprite(s, 0, 0, 0, 6, 6, .55, 0xffdca0); sprite(s, 0, 0, .1, .5, 9, 1); sprite(s, 0, 0, .1, 6, .45, 1); sprite(s, 0, 0, .1, 2, 2, 1); sprite(p, .2, 5, z + 1.1, 2, 4.5, .18, 0xffdf9f); return s }
  function scrollTex(lines = 9, map) {
    const c = document.createElement('canvas'); c.width = 512; c.height = 300; const x = c.getContext('2d'); x.fillStyle = '#ead9b2'; x.fillRect(0, 0, 512, 300); x.strokeStyle = '#b89a6a'; x.lineWidth = 4; x.strokeRect(12, 12, 488, 276);
    if (map) { x.strokeStyle = '#8a6a40'; x.setLineDash([12, 12]); x.lineWidth = 6; x.beginPath(); x.moveTo(140, 180); x.quadraticCurveTo(255, 120, 375, 195); x.stroke(); x.setLineDash([]); x.fillStyle = '#7a5a3a'; const town = (cx, cy, n, d) => { for (let i = 0; i < n; i++) x.fillRect(cx - 44 + i * 22, cy - 18 - (i % 2) * 10, 18, 18 + (i % 2) * 10); if (d) { x.beginPath(); x.arc(cx, cy - 32, 17, Math.PI, 0); x.fill() } }; town(140, 205, 4, 1); town(380, 215, 3, 0); x.fillStyle = '#d99a1e'; x.beginPath(); for (let i = 0; i < 10; i++) { const a = i * Math.PI / 5 - Math.PI / 2, r = i % 2 ? 15 : 36; x.lineTo(375 + Math.cos(a) * r, 95 + Math.sin(a) * r) } x.fill() }
    else { x.fillStyle = '#7a5a3a88'; for (let i = 0; i < lines; i++) for (let k = 0; k < 2; k++) x.fillRect(40 + k * 232, 40 + i * 25, 180 - ((i * 37 + k * 11) % 60), 8) }
    const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; return t
  }
  // A prop: [kind, x, z, y, s, rotation]. Returns the object; its userData says how acts move it.
  function prop(p, d) {
    const [k, x = 0, z = 0, y = 0, s = 1, r = 0] = d, g = new T.Group(); g.position.set(x, y, z); g.scale.setScalar(s); g.rotation.y = r; p.add(g); const u = g.userData;
    const gd = M(0xffc24a, { metalness: .65, roughness: .32 });
    if (k === 'altar') { add(g, box, gd, 0, .45, 0, [.6, .9, .6]); for (const a of [-1, 1]) for (const b of [-1, 1]) add(g, new T.ConeGeometry(.05, .14, 8), gd, a * .26, .96, b * .26); add(g, box, M(0x3a2a20), 0, .92, 0, [.45, .04, .45]); u.top = .95; u.smoke = [] }
    else if (k === 'lamp') { add(g, new T.CylinderGeometry(.05, .2, 1.4, 12), gd, 0, .7, 0); for (let i = -3; i <= 3; i++) { const h = 1.4 + (3 - Math.abs(i)) * .02; if (i) add(g, limb([V(0, .9, 0), V(0, h, i * .12)], .025, .025), gd); add(g, new T.CylinderGeometry(.05, .03, .08, 8), gd, 0, h, i * .12); const f = sprite(g, 0, h + .1, i * .12, .25, .35, .9, 0xffb35c); flames.push({ s: f, l: null, o: rnd() * 9, b: 0, w: .25, h: .35 }) } const l = new T.PointLight(0xffb060, 6, 7, 1.6); l.position.set(.3, 1.6, 0); g.add(l); u.top = 1.6 }
    else if (k === 'table') { add(g, box, wood, 0, .8, 0, [1.4, .08, .8]); for (const a of [-1, 1]) for (const b of [-1, 1]) add(g, box, wood, a * .6, .4, b * .32, [.08, .8, .08]); u.top = .86 }
    else if (k === 'scroll' || k === 'map') { const pm = add(g, new T.PlaneGeometry(1.1, .64), M(0xffffff, { map: scrollTex(9, k === 'map'), roughness: .9 }), 0, .03, 0); pm.rotation.x = -Math.PI / 2 + .35; pm.castShadow = false; const rl = add(g, new T.CylinderGeometry(.05, .05, .7, 14), M(0xd8c39a), 0, .05, 0), rr = add(g, new T.CylinderGeometry(.05, .05, .7, 14), M(0xd8c39a), 0, .05, 0); rl.rotation.x = rr.rotation.x = Math.PI / 2 + .35; u.open = 0; u.pm = pm; u.rl = rl; u.rr = rr; u.shine = sprite(g, 0, .2, 0, .8, .8, 0, 0xffd98a); u.top = .2; setScroll(u, 0) }
    else if (k === 'tablet') { const b = add(g, box, M(0x8a6a44), 0, .02, 0, [.5, .04, .36]); add(g, box, M(0xd8c39a), 0, .045, 0, [.42, .01, .28]); u.b = b; u.shine = sprite(g, 0, .2, 0, .9, .9, 0, 0xffe7b0); u.top = .1 }
    else if (k === 'book') { for (const q of [-1, 1]) { const pg = add(g, box, M(0xf3e8d0), q * .2, .04, 0, [.38, .03, .5]); pg.rotation.z = -q * .12 } u.shine = sprite(g, 0, .3, 0, 1.2, 1.2, 0, 0xffe7b0); u.top = .2 }
    else if (k === 'manger') { for (const q of [-1, 1]) { const a = add(g, box, M(0x6f4c36), 0, .36, q * .17, [.86, .26, .05]); a.rotation.x = q * .42; for (const e of [-1, 1]) { const l = add(g, box, M(0x553828), e * .34, .2, 0, [.06, .52, .05]); l.rotation.x = q * .6 } } for (let i = 0; i < 24; i++) add(g, box, M(0xcf9f58, { roughness: 1 }), -.38 + rnd() * .76, .45 + rnd() * .06, -.17 + rnd() * .34, [.26, .016, .016]).rotation.set(0, rnd() * 3, 0); u.top = .5; u.hold = V(0, .45, 0) }
    else if (k === 'bed') { add(g, box, M(0x8a6a4a), 0, .08, 0, [1.9, .16, .8]); add(g, box, M(0xe8dcc8), 0, .18, 0, [1.8, .06, .7]); add(g, ball, M(0xf3e9d8), -.75, .26, 0, [.2, .08, .25]); u.top = .3 }
    else if (k === 'chest') { add(g, box, gd, 0, .15, 0, [.42, .3, .32]); u.lid = add(g, box, gd, 0, .33, 0, [.46, .08, .36]); u.shine = sprite(g, 0, .4, 0, .9, .9, 0, 0xfff0b0); u.top = .4 }
    else if (k === 'jar') { add(g, lathe([[0, 0], [.12, 0], [.18, .15], [.14, .32], [.07, .38], [.09, .44], [0, .44]]), M(0xb0704a), 0, 0, 0); u.top = .45 }
    else if (k === 'fire') { for (let i = 0; i < 4; i++) add(g, new T.CylinderGeometry(.05, .05, .6, 8), M(0x5a3a24), 0, .05, 0).rotation.set(1.57, i * .8, 0); u.fl = sprite(g, 0, .35, 0, .8, 1.1, .9, 0xffa040); u.l = new T.PointLight(0xff9a40, 8, 7, 1.6); u.l.position.set(0, .6, 0); g.add(u.l); flames.push({ s: u.fl, l: u.l, o: rnd() * 9, b: 8, w: .8, h: 1.1 }); u.top = .5 }
    else if (k === 'lampoil') { add(g, ball, M(0xb07a4a), 0, .05, 0, [.12, .06, .08]); u.fl = sprite(g, .08, .16, 0, .35, .5, .9, 0xffb35c); u.l = new T.PointLight(0xffa04a, 4, 5, 1.6); u.l.position.set(0, .3, .1); g.add(u.l); flames.push({ s: u.fl, l: u.l, o: rnd() * 9, b: 4, w: .35, h: .5 }); u.top = .2 }
    else if (k === 'house') { house(g, 0, 0, 0, 0xe2d1b0, 1, true); u.top = 2 }
    else if (k === 'door' || k === 'gate') { const s2 = MT(0xd9bf94, 'stone', [2, 3]), dw = MT(0x5a3a24, 'wood', [2, 2]); for (const q of [-1, 1]) add(g, box, s2, q * 1.9, 1.6, 0, [1.2, 3.2, .6]); add(g, box, s2, 0, 3.0, 0, [2.6, .5, .6]); u.inner = add(g, box, new T.MeshBasicMaterial({ color: 0xffb35c, transparent: true, opacity: 0, fog: false }), 0, 1.4, -.25, [2.6, 2.8, .05]); u.dl = new T.Group(); u.dr = new T.Group(); u.dl.position.set(-1.3, 0, .1); u.dr.position.set(1.3, 0, .1); g.add(u.dl, u.dr); add(u.dl, box, dw, .65, 1.4, 0, [1.3, 2.8, .08]); add(u.dr, box, dw, -.65, 1.4, 0, [1.3, 2.8, .08]); u.l = new T.PointLight(0xffa04a, 0, 9, 1.5); u.l.position.set(0, 1.6, -.6); g.add(u.l); u.top = 1.6 }
    else if (k === 'curtain') { u.c = add(g, box, M(0x3a2a6a), 0, 2, 0, [3, 4, .05]); u.top = 2 }
    else if (k === 'column') add(g, new T.CylinderGeometry(.22, .24, 3.6, 24), MT(0xf2ead8, 'plaster', [1, 3], { roughness: .6 }), 0, 1.8, 0);
    else if (k === 'throne') { add(g, box, M(0x6b2a2a), 0, .9, -.3, [1.2, 1.8, .2]); add(g, box, gd, 0, .35, 0, [1.2, .7, .8]); u.top = 1 }
    else if (k === 'well') { add(g, new T.CylinderGeometry(.6, .65, .7, 18, 1, true), M(0xa8987e, { side: T.DoubleSide }), 0, .35, 0); add(g, new T.CircleGeometry(.58, 18), M(0x2a3a5a), 0, .5, 0).rotation.x = -Math.PI / 2; u.top = .7 }
    else if (k === 'light') { u.glow = sprite(g, 0, 2, 0, 3, 6, .6, 0xfff0c0); u.core = sprite(g, 0, 2, 0, 1, 4, .9, 0xffffff); u.l = new T.PointLight(0xfff0d0, 8, 12, 1.4); u.l.position.set(0, 2, .5); g.add(u.l); u.top = 2.2; u.dim = d[6] === 'dim' }
    else if (k === 'star') { const s = star(g, 0, 0, 0, .5); u.star = s; u.top = 0 }
    else if (k === 'sheep') sheep(g, 0, 0, 0, 1);
    // For the last week and the cross.
    else if (k === 'cross') { const w = MT(0x6a4a30, 'wood', [1, 3]); add(g, box, w, 0, 1.6, 0, [.18, 3.2, .16]); add(g, box, w, 0, 2.4, 0, [1.5, .16, .15]); u.top = 3.2 }
    else if (k === 'tomb') { const r = MT(0x9a8e78, 'stone', [2, 2]); add(g, lumpy(new T.SphereGeometry(1.6, 18, 12, 0, Math.PI * 2, 0, Math.PI / 2), .12, 1.2), r, 0, 0, -.4, [1.3, 1.1, 1]); add(g, new T.CircleGeometry(.55, 20), M(0x140e0a), 0, .55, .78); u.top = 1.6 }
    else if (k === 'rollstone') { const st = add(g, new T.CylinderGeometry(.62, .62, .2, 24), MT(0xa8987e, 'stone', [1, 1]), 0, .62, 0); st.rotation.x = Math.PI / 2; u.top = 1.2 }
    else if (k === 'cup') { add(g, lathe([[0, 0], [.07, 0], [.03, .04], [.025, .14], [.09, .2], [.1, .3], [0, .3]]), gd, 0, 0, 0); u.top = .3 }
    else if (k === 'basin') { add(g, lathe([[0, 0], [.18, 0], [.3, .12], [.32, .14], [0, .14]]), M(0xb0704a), 0, 0, 0); add(g, new T.CircleGeometry(.27, 18), M(0x6a9ac0), 0, .12, 0).rotation.x = -Math.PI / 2; u.top = .15 }
    else if (k === 'torch') { add(g, new T.CylinderGeometry(.03, .04, 1.4, 8), M(0x5a3a24), 0, .7, 0); u.fl = sprite(g, 0, 1.5, 0, .35, .55, .9, 0xffa040); u.l = new T.PointLight(0xff9a40, 5, 6, 1.6); u.l.position.set(0, 1.5, 0); g.add(u.l); flames.push({ s: u.fl, l: u.l, o: rnd() * 9, b: 5, w: .35, h: .55 }); u.top = 1.6 }
    else if (k === 'sword') { add(g, box, M(0xd0d4da, { metalness: .8, roughness: .3 }), 0, .45, 0, [.04, .7, .015]); add(g, box, M(0x5a3a24), 0, .08, 0, [.16, .03, .04]); u.top = .8 }
    else if (k === 'crown') { for (let i = 0; i < 10; i++) { const a = i / 10 * 6.283; add(g, new T.ConeGeometry(.015, .1, 4), M(0x5a4a2a), Math.cos(a) * .14, .05, Math.sin(a) * .14).rotation.z = Math.cos(a) * .5 } add(g, new T.TorusGeometry(.14, .02, 6, 18), M(0x6a5a32), 0, .03, 0).rotation.x = Math.PI / 2; u.top = .1 }
    else if (k === 'pig') { add(g, ball, M(0xe8a8a0), 0, .25, 0, [.36, .2, .2]); add(g, ball, M(0xe8a8a0), .32, .28, 0, [.12, .1, .1]); for (const a of [-1, 1]) for (const b of [-1, 1]) add(g, box, M(0xd89890), a * .18, .08, b * .1, [.05, .16, .05]); u.top = .45 }
    else if (k === 'rooster') { add(g, ball, M(0xb5703a), 0, .2, 0, [.14, .14, .1]); add(g, ball, M(0xb5703a), .1, .34, 0, [.07, .08, .06]); add(g, box, M(0xd02a2a), .1, .43, 0, [.06, .05, .02]); add(g, new T.ConeGeometry(.08, .2, 6), M(0x2a4a3a), -.14, .28, 0).rotation.z = 1.9; u.top = .45 }
    else if (k === 'whip') add(g, limb([V(0, .1, 0), V(.3, .3, .1), V(.6, .1, 0)], .012, .008), M(0x4a3020));
    else if (k === 'cloak') { const c = add(g, box, M([0x8a3a3a, 0x3a5a8a, 0x7a6a3a][Math.floor(rnd() * 3)]), 0, .01, 0, [.9, .02, .6]); c.castShadow = false; u.top = .03 }
    else if (k === 'fig') { tree(g, 0, 0, .9, 0x6a8a3e); u.top = 2 }
    else if (k === 'fish') { for (let i = 0; i < 3; i++) { add(g, ball, M(0x9ab0c0, { metalness: .4 }), i * .14 - .14, .04, (i % 2) * .06, [.08, .025, .03]) } u.top = .08 }
    else if (k === 'pearl') { add(g, ball, M(0xf6f2ea, { metalness: .3, roughness: .2 }), 0, .06, 0, [.06, .06, .06]); u.shine = sprite(g, 0, .2, 0, .6, .6, 0, 0xffffff); u.top = .12 }
    else if (k === 'tree') tree(g, 0, 0, 1);
    else if (k === 'olive') tree(g, 0, 0, .8, 0x8a9a5e);
    else if (k === 'palm') palm(g, 0, 0, 0, .8, 1);
    else if (k === 'stone') add(g, lumpy(new T.DodecahedronGeometry(.3, 1), .25, 4), MT(0xa8987e, 'plaster', [1, 1]), 0, .2, 0);
    else if (k === 'doves') { for (const q of [-1, 1]) { add(g, ball, M(0xf6f2ea), q * .12, .9, 0, [.09, .06, .06]); add(g, ball, M(0xf6f2ea), q * .12 + .07, .95, 0, [.04, .04, .04]) } add(g, box, M(0xb09060), 0, .82, 0, [.4, .06, .22]); u.top = 1 }
    else if (k === 'harp') { add(g, limb([V(0, 0), V(.1, .5), V(0, .9)], .03, .03), gd); add(g, limb([V(0, .9), V(.4, .7), V(.35, .1)], .025, .025), gd); u.top = .9 }
    else if (k === 'earth') { u.e = add(g, new T.IcosahedronGeometry(1, 3), M(0x3f7ac0, { flatShading: true, roughness: .6 }), 0, 0, 0); for (let i = 0; i < 9; i++) { const a = rnd() * 6.3, b = rnd() * 3; add(u.e, ball, M(0x5a9a48, { flatShading: true }), Math.cos(a) * Math.sin(b) * .9, Math.cos(b) * .9, Math.sin(a) * Math.sin(b) * .9, [.35, .25, .3]) } u.top = 1.2 }
    else if (k === 'angels') { u.host = []; for (let i = 0; i < 18; i++) { const a = person(g, -7 + rnd() * 14, 3 + rnd() * 4, -5 - rnd() * 6, .5 + rnd() * .3, 0xfdf8ee, { wings: 1 }); a.rotation.y = -Math.PI / 2; a.visible = false; const h = sprite(g, a.position.x, a.position.y + .7, a.position.z, 1.6, 1.6, 0, 0xfff0c0); u.host.push([a, h, rnd()]) } u.top = 5 }
    else if (k === 'donkey') { const dk = donkey(g, 0, 0, 1, d[6] === 'mary'); u.walker = dk; u.top = 1.6 }
    else if (k === 'camel') { const c = camel(g, 0, 0, .8, 0xd6a873, { robe: 0x9c2233, c1: 0x7c1728, c2: 0xd98a2b, cape: 0xb5303f, crown: 1, beard: bm('#e9e2d6') }, -1, 0); u.walker = c; u.top = 2.6 }
    else if (k === 'boat') {
      // A Galilee fishing boat: a wooden hull, ribs, seats and two oars; it rocks on the water.
      const hm = MT(0x6b4a30, 'wood', [3, 1], { roughness: .8 }), hull = add(g, G('hull', () => { const q = new T.CylinderGeometry(.55, .55, 2.8, 18, 1, true, Math.PI / 2, Math.PI); q.rotateZ(Math.PI / 2); q.scale(1, .62, 1); return q }), hm, 0, .36, 0); hull.material.side = T.DoubleSide;
      for (const q of [-1, 1]) add(g, box, MT(0x4a3220, 'wood', [3, 1]), 0, .36, q * .54, [2.9, .07, .06]); for (let i = 0; i < 3; i++) add(g, box, wood, -.8 + i * .8, .26, 0, [.14, .05, 1.02]);
      for (const q of [-1, 1]) { const oar = add(g, box, wood, .2, .38, q * .9, [.05, .05, 1.3]); oar.rotation.x = q * .25; oar.rotation.y = .5 * q }
      add(g, new T.CylinderGeometry(.03, .035, 2.6, 8), wood, .5, 1.5, 0); u.top = .9; u.y0 = y; FLOATS.push(g);
    }
    else if (k === 'net') {
      // A cast net in the water; 'haul' fills it with fish and lifts it.
      u.n = add(g, new T.PlaneGeometry(1.8, 1.2, 8, 6), NETM(), 0, .1, 0); u.n.rotation.x = -Math.PI / 2 + .2; u.n.castShadow = false; u.fish = new T.Group(); g.add(u.fish);
      const fm = M(0xc8d0d8, { metalness: .6, roughness: .3 }); for (let i = 0; i < 40; i++) { const f = add(u.fish, ball, fm, -.7 + rnd() * 1.4, .05 + rnd() * .25, -.45 + rnd() * .9, [.09, .035, .03]); f.rotation.y = rnd() * 6 } u.fish.scale.setScalar(.01); u.top = .5;
    }
    else if (k === 'mat') {
      // A sick man's mat on four ropes, let down through the roof.
      add(g, box, MT(0xb89a6a, 'cloth', [2, 1]), 0, 0, 0, [1.6, .06, .6]); u.ropes = [-1, 1].flatMap(a => [-1, 1].map(b => add(g, new T.CylinderGeometry(.012, .012, 1, 5), M(0xc8b088), a * .72, .5, b * .26)));
      u.y0 = y; u.top = .3;
    }
    else if (k === 'taxtable') { add(g, box, wood, 0, .7, 0, [1.3, .08, .7]); for (const a of [-1, 1]) add(g, box, wood, a * .55, .35, 0, [.08, .7, .6]); const cm = M(0xd8b04a, { metalness: .8, roughness: .3 }); for (let i = 0; i < 6; i++) add(g, new T.CylinderGeometry(.06, .06, .03 + (i % 3) * .04, 12), cm, -.4 + i * .14, .76 + (i % 3) * .02, -.1 + (i % 2) * .15); add(g, box, M(0x5a3a24), .35, .78, .05, [.3, .06, .2]); u.shine = sprite(g, 0, 1, 0, 1.2, 1.2, 0, 0xffe7b0); u.top = .9 }
    else if (k === 'pool') {
      // Steps down into green water; 'stir' sends rings across it.
      const st = MT(0xcbb894, 'stone', [3, 2]); for (let i = 0; i < 3; i++) add(g, box, st, 0, -.05 - i * .12, 0, [5.2 - i * .4, .12, 3.2 - i * .4]);
      u.wm = M(0x2f7a72, { roughness: .06, metalness: .3, envMapIntensity: 1.4 }); const w = add(g, new T.PlaneGeometry(4.2, 2.2), u.wm, 0, -.3, 0); w.rotation.x = -Math.PI / 2; w.castShadow = false;
      u.rings = [0, 1, 2].map(() => { const r = add(g, new T.RingGeometry(.3, .36, 32), new T.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, depthWrite: false }), 0, -.28, 0); r.rotation.x = -Math.PI / 2; return r }); u.top = .2;
    }
    else if (k === 'wheat') {
      // Hundreds of wheat stalks either side of a path; they sway in the wind.
      const geo = G('wheat', () => { const b = []; for (let i = 0; i < 5; i++) { const c = new T.CylinderGeometry(.006, .009, .8, 3); c.translate(0, .4, 0); const h = new T.SphereGeometry(.03, 5, 4); h.scale(.7, 2.2, .7); h.translate(0, .84, 0); for (const q of [c, h]) { q.rotateZ((i - 2) * .06); q.translate((i - 2) * .05, 0, (i % 2) * .05); b.push(q) } } return merge(b) });
      const n = 700, im = new T.InstancedMesh(geo, MC('wheatm', () => MT(0xd8b45a, 'leaf', [1, 1], { roughness: .9 })), n), q = new T.Object3D(); let k2 = 0;
      for (let i = 0; i < n * 3 && k2 < n; i++) { const x = -7 + rnd() * 14, z = -7 + rnd() * 10; if (Math.abs(x) < .9 && z > -6) continue; q.position.set(x, 0, z); q.rotation.set(0, rnd() * 6, 0); q.scale.setScalar(.8 + rnd() * .5); q.updateMatrix(); im.setMatrixAt(k2++, q.matrix) }
      im.count = k2; im.castShadow = false; im.receiveShadow = true; g.add(im); u.sway = im; SWAY.push(g); u.top = 1;
    }
    else if (k === 'salt') { add(g, lathe([[0, 0], [.2, 0], [.26, .12], [.24, .16], [0, .16]]), M(0x8a5a3a), 0, 0, 0); add(g, ball, M(0xf6f6f2, { roughness: .9 }), 0, .15, 0, [.21, .07, .21]); u.shine = sprite(g, 0, .35, 0, .9, .9, 0, 0xffffff); u.top = .3 }
    else if (k === 'lampstand') { add(g, new T.CylinderGeometry(.04, .14, 1.1, 10), wood, 0, .55, 0); add(g, box, wood, 0, 1.12, 0, [.3, .04, .3]); add(g, ball, M(0xb07a4a), 0, 1.18, 0, [.12, .06, .08]); u.fl = sprite(g, .08, 1.3, 0, .35, .5, .9, 0xffb35c); u.l = new T.PointLight(0xffa04a, 5, 6, 1.6); u.l.position.set(0, 1.4, .1); g.add(u.l); flames.push({ s: u.fl, l: u.l, o: rnd() * 9, b: 5, w: .35, h: .5 }); u.top = 1.4 }
    else if (k === 'city') { for (let i = 0; i < 7; i++) house(g, -2.4 + i * .8 + rnd() * .3, -(i % 3) * .7, rnd() - .5, [0xeadcc0, 0xe2d1b0, 0xd9c6a2][i % 3], .6 + rnd() * .2, true); add(g, HILL(2), MT(0x8a9a5a, 'grass', [3, 2]), 0, -1.2, -.5, [4.2, 1.4, 2.6]); u.top = 1.6 }
    else if (k === 'birds') { u.birds = []; const bm3 = M(0x3a3a44, { side: T.DoubleSide }); for (let i = 0; i < 6; i++) { const b2 = new T.Group(); for (const q of [-1, 1]) { const w2 = add(b2, new T.PlaneGeometry(.22, .07), bm3, q * .1, 0, 0); w2.castShadow = false; w2.userData.q = q } g.add(b2); b2.scale.setScalar(.55); u.birds.push([b2, rnd() * 6, 2 + rnd() * 1.6, 3.2 + rnd() * 1.2]) } BIRDS.push(g); u.top = 2.6 }
    else if (k === 'lilies') { const st2 = M(0x4a7a3a), pt = [0xf6f0f8, 0xe8c8e8, 0xf8e8a8]; u.fl = []; for (let i = 0; i < 26; i++) { const x = -1.2 + rnd() * 2.4, z = -.8 + rnd() * 1.6, f = new T.Group(); f.position.set(x, 0, z); g.add(f); add(f, new T.CylinderGeometry(.008, .01, .35, 4), st2, 0, .17, 0); for (let j = 0; j < 5; j++) { const pe = add(f, ball, M(pt[i % 3]), Math.cos(j * 1.26) * .04, .37, Math.sin(j * 1.26) * .04, [.04, .02, .03]); pe.rotation.y = j * 1.26 } } u.top = .5 }
    else if (k === 'rockhouse' || k === 'sandhouse') { const rock = k === 'rockhouse'; add(g, rock ? ROCK(2) : HILL(1), rock ? MT(0x8a7a66, 'plaster', [1, 1]) : MT(0xd8c08a, 'sand', [2, 2]), 0, rock ? .1 : -.25, 0, rock ? [1.6, .5, 1.3] : [1.8, .4, 1.4]); u.h2 = house(g, 0, 0, 0, rock ? 0xe2d1b0 : 0xd9c6a2, .7, false); u.h2.position.y = rock ? .45 : .12; u.top = 2 }
    else if (k === 'fruittree') { tree(g, 0, 0, 1, d[6] === 'bad' ? 0x6a6a3a : 0x4f8a3e); const fm2 = M(d[6] === 'bad' ? 0x6a4a2a : 0xc8322a, { roughness: .5 }); for (let i = 0; i < 14; i++) { const a = rnd() * 6.3, r = .5 + rnd() * .5; add(g, ball, fm2, Math.cos(a) * r, 1.6 + rnd() * .8, Math.sin(a) * r, [.07, .07, .07]) } u.top = 2.6 }
    else if (k === 'bread') { add(g, new T.CylinderGeometry(.3, .24, .18, 16, 1, true), MT(0x9a7a4a, 'wood', [2, 1], { side: T.DoubleSide }), 0, .09, 0); for (let i = 0; i < 5; i++) add(g, ball, M(0xc8904a, { roughness: .8 }), -.15 + (i % 3) * .15, .2, -.08 + Math.floor(i / 3) * .16, [.1, .06, .07]); u.shine = sprite(g, 0, .4, 0, .9, .9, 0, 0xffe7b0); u.top = .3 }
    else if (k === 'coins') { const cm = M(0xd8b04a, { metalness: .8, roughness: .3 }); for (let i = 0; i < 7; i++) add(g, new T.CylinderGeometry(.05, .05, .02, 12), cm, -.15 + rnd() * .3, .01 + i * .02, -.1 + rnd() * .2); u.shine = sprite(g, 0, .3, 0, .8, .8, 0, 0xffe7b0); u.top = .2 }
    u.kind = k; u.s = s; u.base = { p: g.position.clone(), s, r: g.rotation.y }; return g
  }
  function setScroll(u, o) { const sx = .06 + .94 * o; u.pm.scale.x = sx; u.rl.position.x = -.55 * sx; u.rr.position.x = .55 * sx; u.shine.material.opacity = .8 * o }

  // Build one film from its JSON. names: the cast and props, so acts and tags can point at them.
  function build(VS, d, i) {
    if (SPECIAL[d.kit]) return SPECIAL[d.kit](VS, d);
    const v = mk(VS, d), g = v.g; L.reseed(101 + i * 7); const info = (KITS[d.kit] || KITS.room)(g, d) || {};
    // Real plants and stones round the edge of outdoor places, never where the people stand (nature kit, CC0).
    const DRESS = { field: 0, hill: 0, village: 0, road: 0, garden: 0, mount: 0, wheat: 0, desert: 1, egypt: 1, stable: 0, river: 0 }, wet = d.kit === 'river' ? z => z > -4.5 && z < -.7 : () => false;
    if (d.kit in DRESS && window.MODELS) MODELS.dress(g, 26, () => { for (let k = 0; k < 12; k++) { const x = (Math.random() - .5) * 17, z = -10 + Math.random() * 12.5; if ((Math.abs(x) < 4.2 && z > -4.5) || wet(z)) continue; return [x, z] } return null }, H, 1, DRESS[d.kit] === 1);
    if (d.time !== 'night') dust(g, info.light === 'indoor' || d.time === 'dusk');
    v.sky = info.sky; v.bg = info.bg; v.fogKind = info.fog || (info.sky || 'night'); v.light = info.light || info.sky || 'night';
    const C = (d.cast || []).map(c => cast(g, c, d)); const P = (d.props || []).map(p => prop(g, p));
    const ref = r => { if (Array.isArray(r)) return { o: null, at: V(...r) }; const k = String(r || ''), n = +k.slice(1); return { o: (k[0] === 'p' ? P : C)[n] || null, at: null } };
    const topOf = o => { const u = o.userData, s = o.scale.x; return o.position.clone().add(V(0, (u.top != null ? u.top : (u.h || 1.55)) * s, 0)) };
    for (const o of C) { const u = o.userData; u.home = o.position.clone(); u.home.r = o.rotation.y }
    v.acts = []; v.run = [];
    (d.acts || []).forEach((a, k) => {
      const t = ref(a.on), o = t.o, to = a.to != null ? ref(a.to) : null;
      const at = a.at ? V(...a.at) : o ? topOf(o).add(V(0, a.do === 'appear' || a.do === 'descend' ? -.4 : .1, 0)) : t.at || V(0, 1.5, 0);
      if (a.do === 'appear' && o) { o.visible = false; o.userData.pre = sprite(g, at.x, at.y, at.z, 1.6, 1.6, .6, 0xfff0c0) }
      if (a.do === 'descend' && o) { o.userData.sky = o.position.clone().add(V(0, 7, 0)); o.position.copy(o.userData.sky); o.visible = false }
      if (a.do === 'grow' && o) { o.userData.s0 = a.from != null ? a.from : .01; o.scale.setScalar(o.userData.base ? o.userData.base.s * o.userData.s0 : o.userData.s * o.userData.s0) }
      if (a.do === 'host' && o) o.visible = true;
      if (a.do === 'lower' && o && o.userData.ropes) { o.position.y = 4.1; o.userData.ropes.forEach(r => { r.scale.y = .01 }) }
      if (a.do === 'light' && o && o.userData.kind === 'light') { o.userData.glow.material.opacity = .08; o.userData.core.material.opacity = .1; o.userData.l.intensity = .5 }
      const wl = (a.with || []).map(r => ref(r).o).filter(Boolean); v.acts.push(at); v.run.push(actor(g, a, o, to && (to.o || to.at), C, wl));
    });
    v.ak = (d.acts || []).map(a => String(a.on || '')[0] || 'x');
    v.dur = d.dur || 2.2;
    const tg = [...(d.tags || [])]; C.forEach((o, n) => { const a = AUTO[o.userData.role]; if (a && !tg.some(x => x[1] === 'c' + n)) tg.push([a, 'c' + n, -1]) });
    v.tags = tg.map(([key, r, w]) => { const t = ref(r); return [key, () => (t.o ? FL2.copy(topOf(t.o)).add(V(0, .55 * t.o.scale.x, 0)) : FL2.copy(t.at)), w == null ? -1 : w] });
    const def = defCam(C); v.s0 = cam(d.cam) || def[0]; v.s1 = cam(d.cam2) || def[1];
    v.upd = (vt, pr) => { v.run.forEach((f, k) => f(pr(k), vt, v.st.t[k] != null)) };
    return v
  }
  const cam = c => c && c.length === 2 ? { p: V(...c[0]), t: V(...c[1]) } : null;
  function defCam(C) { const b = new T.Box3(); C.forEach(o => b.expandByPoint(o.position)); if (b.isEmpty()) b.set(V(-1, 0, -1), V(1, 0, 1)); const c = b.getCenter(V(0, 0)), w = Math.max(2.4, b.max.x - b.min.x + 1.6); return [{ p: V(c.x, 2.4, c.z + 2.2 + w * 1.25), t: V(c.x, 1.1, c.z - .3) }, { p: V(c.x + .2, 1.8, c.z + 1.6 + w * .8), t: V(c.x, .95, c.z - .2) }] }
  function mk(VS, d) { const g = new T.Group(); g.visible = false; VS.add(g); return { g, sky: 'night', bg: null, s0: null, s1: null, dur: 2.2, acts: [], tags: [], st: { t: [] }, upd: () => { }, d } }
  function cast(g, c, d) {
    const [role, x = 0, z = 0, f = 'cam', pose = 'stand', y = 0] = c; let o;
    if (role === 'baby') { o = baby(g, x, y, z, 1.4); o.userData.h = .3 }
    else if (role === 'donkey' || role === 'donkey_mary' || role === 'donkey_mary_child') { const dk = donkey(g, x, z, 1, role !== 'donkey', role === 'donkey_mary_child'); o = dk.g; o.userData.walker = dk; o.userData.h = 1.7 }
    else if (role === 'sheep') { o = sheep(g, x, z, 0, 1); o.userData.h = .6 }
    else if (/^camel[123]$/.test(role)) { const i = +role[5] - 1, R = [[0xd6a873, 'wise1', 0x7c1728, 0xd98a2b], [0xc79361, 'wise2', 0x34246b, 0x3f9aa3], [0xe0ba8b, 'wise3', 0x0d4c52, 0xc9562f]][i], rr = ROLES[R[1]], cm = camel(g, x, z, .8, R[0], { robe: rr[0], ...opts(rr[1]), c1: R[2], c2: R[3] }, i, 0); o = cm.g; o.userData.walker = cm; o.userData.h = 2.9 }
    else { const r = ROLES[role] || ROLES.man; o = person(g, x, y, z, r[2], r[0], opts(r[1])); o.userData.h = 1.55 }
    o.userData.role = role; o.userData.s = o.scale.x;
    if (pose === 'sit') { o.position.y = y - .32 * o.scale.x; o.userData.pose = 'sit' } else if (pose === 'kneel') { o.position.y = y - .3 * o.scale.x; o.rotation.z = -.35; o.userData.pose = 'kneel' } else if (pose === 'lie') { o.rotation.order = 'YXZ'; o.rotation.x = Math.PI / 2; o.position.y = y + .25; o.userData.pose = 'lie'; o.userData.h = .3 } else if (pose === 'hide') o.visible = false;
    o.rotation.y = facing(f, o, d);
    if (pose !== 'hide' && pose !== 'lie' && !(ROLES[role] && ROLES[role][1].wings) && Math.abs(y) < .05) L.blob(g, o, role === 'baby' ? .5 : o.userData.walker ? (/camel/.test(role) ? 2.2 : 1.5) : role === 'sheep' ? .8 : .95 * o.scale.x);
    return o
  }
  function facing(f, o, d) {
    if (typeof f === 'number') return f; if (f === 'l') return Math.PI; if (f === 'r') return 0; if (f === 'away') return Math.PI / 2;
    if (typeof f === 'string' && /^[cp]\d+$/.test(f)) { const list = f[0] === 'c' ? d.cast : d.props, t = list && list[+f.slice(1)]; if (t) return faceTo(t[1] - o.position.x, t[2] - o.position.z) }
    if (Array.isArray(f)) return faceTo(f[0] - o.position.x, f[1] - o.position.z);
    return -Math.PI / 2
  }
  // What one act does to its target over p (0 → 1). `done` stays true afterwards.
  function actor(g, a, o, to, C, wl = []) {
    const W0 = wl.map(w => w.position.clone());
    const u = o ? o.userData : {}, kind = a.do, h0 = o ? o.position.clone() : null, r0 = o ? o.rotation.y : 0, z0 = o ? o.rotation.z : 0;
    const walkLegs = (w, amt, f) => { if (!w) return; w.b.position.y = .035 * amt * Math.sin(f * 2); for (const Lg of w.legs) { const q = f + Lg.ph1; Lg.hip.rotation.z = .3 * amt * Math.sin(q); Lg.kn.rotation.z = -.62 * amt * Math.max(0, Math.cos(q)) } };
    let fx = null;
    if (['glow', 'praise', 'leap', 'speak', 'appear', 'light', 'heal'].includes(kind)) { const at = o ? o.position.clone().add(V(0, (u.top != null ? u.top : 1.2) * o.scale.x, 0)) : V(...(a.at || [0, 1, 0])); fx = sprite(g, at.x, at.y, at.z, 2.2, 2.2, 0, kind === 'speak' ? 0xffe7b0 : 0xfff0c0) }
    let HM = null; if (kind === 'heal' && o) { HM = []; o.traverse(n => { if (n.isMesh && n.material && n.material.color) { n.material = n.material.clone(); HM.push([n.material, n.material.color.clone()]) } }) }
    const spk = kind === 'heal' ? [0, 1, 2, 3, 4, 5, 6, 7].map(() => sprite(g, h0.x, h0.y + .4, h0.z, .18, .18, 0, 0xfff2c0)) : null; const WHITE = new T.Color(0xf6efe2);
    const rings = kind === 'speak' ? [0, 1, 2].map(() => sprite(g, fx.position.x, fx.position.y + .25, fx.position.z, .5, .5, 0, 0xffe7b0)) : null;
    const smoke = kind === 'smoke' ? [0, 1, 2, 3, 4].map(() => sprite(g, h0.x, h0.y + 1, h0.z, .35, .35, 0, 0xd8d0e8)) : null;
    const tv = to && !(to instanceof T.Vector3) ? to : null, tp = to instanceof T.Vector3 ? to : null;
    return (p, vt, done) => {
      if (!o && !fx) return; const e = ez(p);
      switch (kind) {
        case 'appear': if (done) { o.visible = true; const q = ez(seg(p, 0, .6)); o.scale.setScalar(u.s * (.2 + .8 * q)); o.position.y = h0.y + .4 * (1 - q); if (u.pre) u.pre.material.opacity = .6 * (1 - q); fx.material.opacity = .9 * Math.sin(Math.PI * Math.min(1, p * 1.2)) + (p >= 1 ? .25 + .08 * Math.sin(vt * 2) : 0) } else { o.visible = false; fx.material.opacity = 0; if (u.pre) u.pre.material.opacity = .35 + .25 * Math.sin(vt * 3) } break;
        case 'descend': o.visible = done; o.position.lerpVectors(u.sky, h0, done ? e : 0); break;
        case 'kneel': o.position.y = h0.y - .3 * u.s * e; o.rotation.z = z0 - .45 * e; break;
        case 'bow': o.rotation.z = z0 - .38 * e; break;
        case 'rise': o.position.y = h0.y + (a.by != null ? a.by : .38) * ez(seg(p, 0, .7)); if (a.shake) o.rotation.x = .05 * seg(p, .4, 1) * Math.sin(vt * 16); break;
        case 'stand': o.position.y = h0.y + (u.pose === 'sit' ? .32 : .3) * u.s * e; o.rotation.z = z0 * (1 - e); break;
        case 'sit': o.position.y = h0.y - .32 * u.s * e; break;
        case 'wake': if (u.pose === 'lie') { o.rotation.x = Math.PI / 2 * (1 - e); o.position.y = h0.y - .25 * e } break;
        case 'turn': o.rotation.y = r0 + (a.by != null ? a.by : Math.PI) * e; break;
        case 'walk': { const by = a.by || [0, -2], w = seg(p, 0, 1); o.position.x = h0.x + by[0] * ez(w); o.position.z = h0.z + by[1] * ez(w); wl.forEach((x, i) => { x.position.x = W0[i].x + by[0] * ez(w); x.position.z = W0[i].z + by[1] * ez(w) }); const amt = Math.sin(Math.PI * w); if (u.walker) walkLegs(u.walker, amt, vt * 2.4); else o.position.y = h0.y + .04 * amt * Math.abs(Math.sin(vt * 6)); if (by[0] || by[1]) o.rotation.y = p > 0 && p < 1 ? faceTo(by[0], by[1]) : (p >= 1 && a.face != null ? a.face : (p > 0 ? faceTo(by[0], by[1]) : r0)); break }
        case 'meet': if (tv) { const d = V(tv.position.x - h0.x, 0, tv.position.z - h0.z), l = d.length(), m = Math.max(0, l - .62) * e; d.setLength(m); o.position.x = h0.x + d.x; o.position.z = h0.z + d.z; o.rotation.y = faceTo(tv.position.x - o.position.x, tv.position.z - o.position.z) } break;
        case 'lift': if (tv || tp) { const T0 = tp ? tp.clone() : (tv.userData.hold ? tv.localToWorld(tv.userData.hold.clone()) : tv.position.clone().add(V(Math.cos(tv.rotation.y) * .45 * tv.scale.x, .98 * tv.scale.x, -Math.sin(tv.rotation.y) * .45 * tv.scale.x))); g.worldToLocal(T0); o.position.lerpVectors(h0, T0, e); o.position.y += .35 * Math.sin(Math.PI * e) } break;
        case 'grow': o.scale.setScalar(u.s * (u.s0 + (1 - u.s0) * e)); break;
        case 'fly': o.position.y = h0.y + 6 * ez(seg(p, .2, 1)); o.visible = p < .98; break;
        case 'glow': fx.material.opacity = .85 * e * (.8 + .2 * Math.sin(vt * 3)); fx.scale.setScalar(1.4 + 1.4 * e); if (u.l) u.l.intensity = (u.kind === 'fire' ? 8 : 6) * (1 + 1.5 * e); if (u.shine) u.shine.material.opacity = .8 * e; break;
        case 'light': if (u.kind === 'light') { u.glow.material.opacity = .08 + .62 * e; u.core.material.opacity = .1 + .85 * e; u.l.intensity = .5 + 9 * e; u.glow.scale.set(3 + 2 * e, 6 + 3 * e, 1) } else if (fx) fx.material.opacity = .8 * e; break;
        case 'praise': o.position.y = h0.y + .12 * Math.sin(Math.PI * seg(p, 0, .5)); fx.material.opacity = .7 * e * (.8 + .2 * Math.sin(vt * 2.4)); fx.scale.setScalar(1.6 + .8 * e); break;
        case 'leap': fx.material.opacity = .75 * e * (.8 + .2 * Math.sin(vt * 3)); o.position.y = h0.y + .06 * Math.abs(Math.sin(p * Math.PI * 3)); break;
        case 'speak': rings.forEach((s, i) => { const q = (vt * .7 + i / 3) % 1; s.scale.setScalar(.4 + q * 1.8); s.material.opacity = done ? .55 * (1 - q) : 0 }); fx.material.opacity = .35 * e; break;
        case 'open': if (u.pm) setScroll(u, ez(seg(p, 0, .6))); else if (u.lid) { u.lid.position.y = .33 + .14 * e; u.lid.rotation.x = -.8 * e; u.shine.material.opacity = .8 * e * (.7 + .3 * Math.sin(vt * 7)) } else if (u.dl) { const q = ez(seg(p, 0, .5)); u.dl.rotation.y = 1.5 * q; u.dr.rotation.y = -1.5 * q; u.inner.material.opacity = q; u.l.intensity = 14 * q } else if (u.c) u.c.position.y = 2 + 3.6 * e; break;
        case 'write': if (u.b) { o.position.y = u.base.p.y + .5 * ez(seg(p, 0, .5)); o.rotation.x = -.9 * ez(seg(p, 0, .5)); u.shine.material.opacity = .9 * e } break;
        case 'smoke': smoke.forEach((s, i) => { const q = (vt * .35 + i / 5) % 1; s.position.set(h0.x + .12 * Math.sin(vt + i * 2), h0.y + (u.top || 1) + q * 1.4, h0.z); s.material.opacity = done ? .34 * (1 - q) * Math.min(1, p * 2) : 0; s.scale.setScalar(.3 + q * .7) }); break;
        case 'host': if (u.host) u.host.forEach(([an, hl, k], i) => { const q = seg(p, k * .6, k * .6 + .4); an.visible = done && q > 0; an.scale.setScalar(.6 * q + .01); hl.material.opacity = .6 * q * (.8 + .2 * Math.sin(vt * 2 + i)) }); break;
        case 'heal': { fx.material.opacity = .9 * Math.sin(Math.PI * Math.min(1, p * 1.2)) * (done ? 1 : 0); fx.scale.setScalar(1.2 + 2.6 * e); if (HM && done) HM.forEach(([m, c0]) => m.color.copy(c0).lerp(WHITE, .45 * e)); if (u.pose === 'lie') { o.rotation.x = Math.PI / 2 * (1 - e); o.position.y = h0.y - .25 * e } else if (u.pose === 'kneel' || u.pose === 'sit') { o.position.y = h0.y + .3 * u.s * e; o.rotation.z = z0 * (1 - e) }
          spk.forEach((s, i) => { const q = (vt * .5 + i / 8) % 1, a2 = i * .785 + vt * .6; s.position.set(h0.x + Math.cos(a2) * .45, h0.y + .2 + q * 1.9 * u.s, h0.z + Math.sin(a2) * .45); s.material.opacity = done ? .9 * (1 - q) * Math.min(1, p * 3) : 0 }); break }
        case 'touch': if (tv) { const d = V(tv.position.x - h0.x, 0, tv.position.z - h0.z), l = d.length(), m = Math.max(0, l - .7) * e; d.setLength(m); o.position.x = h0.x + d.x; o.position.z = h0.z + d.z; o.rotation.y = faceTo(tv.position.x - o.position.x, tv.position.z - o.position.z); o.rotation.z = z0 - .22 * Math.sin(Math.PI * Math.min(1, p * 1.4)) } break;
        case 'fall': if (u.h2) { u.h2.rotation.z = -.9 * ez(seg(p, .2, 1)); u.h2.position.y = .12 - .5 * ez(seg(p, .2, 1)); u.h2.position.x = .5 * ez(seg(p, .2, 1)) } break;
        case 'stand_firm': if (u.h2) { u.h2.position.x = .02 * Math.sin(vt * 20) * (1 - e) } break;
        case 'row': { const by = a.by || [0, -2], q = ez(p); o.position.x = h0.x + by[0] * q; o.position.z = h0.z + by[1] * q; wl.forEach((w, i) => { w.position.x = W0[i].x + by[0] * q; w.position.z = W0[i].z + by[1] * q }); break }
        case 'haul': if (u.fish) { const q = ez(seg(p, 0, .7)); u.fish.scale.setScalar(.01 + .99 * q); g.position.y; o.position.y = h0.y + .45 * ez(seg(p, .5, 1)); u.n.rotation.x = -Math.PI / 2 + .2 + .5 * q; if (fx) fx.material.opacity = 0 } break;
        case 'lower': if (u.ropes) { const top = 4.1, q = ez(p), y = top - (top - h0.y) * q; o.position.y = y; u.ropes.forEach(r => { const L2 = Math.max(.01, top - y); r.scale.y = L2; r.position.y = L2 / 2 }) } break;
        case 'stir': if (u.rings) { u.rings.forEach((r, i) => { const q = (vt * .45 + i / 3) % 1; r.scale.setScalar(.6 + q * 5); r.material.opacity = done ? .5 * (1 - q) * Math.min(1, p * 2) : 0 }); u.wm.color.setHex(0x2f7a72).lerp(new T.Color(0x6fc4c0), .5 * e) } break;
        case 'star': if (u.star) { u.star.scale.setScalar(.5 * (.3 + .7 * e) * (1 + .06 * Math.sin(vt * 3))); u.star.userData.halo.material.opacity = .2 + .45 * e } break;
      }
    }
  }

  // ---- The wise men (Matthew 2:1–12): the five hand-made films of the design. ----
  const robes = [ROLES.wise1, ROLES.wise2, ROLES.wise3].map(r => ({ robe: r[0], ...opts(r[1]) }));
  const face = (o, a) => { o.rotation.y = a; if (o.position.y < .3 && o.parent && !o.userData.blob) o.userData.blob = L.blob(o.parent, o, .95 * o.scale.x); return o };
  const SPECIAL = {
    magi_star(VS, d) {
      const v = mk(VS, d), g = v.g; L.reseed(201); v.sky = 'night'; v.s0 = { p: V(.4, 1.6, 7.5), t: V(.3, 1.4, -2) }; v.s1 = { p: V(.2, 1.1, 5.5), t: V(1.4, 4.6, -10) }; v.dur = 2.2; ground(g); add(g, ball, M(0xc49464, { roughness: 1 }), 0, -1.6, -.4, [5, 1.9, 3]).castShadow = false;
      const men = robes.map((o, i) => face(person(g, -1.2 + i * 1.2, .15 + (i === 1 ? .12 : 0), -.3 - (i === 1 ? .3 : 0), 1, o.robe, o), Math.PI / 2 + (i - 1) * .25));
      const s = new T.Group(); s.position.set(2, 6.2, -14); g.add(s); const halo = sprite(s, 0, 0, 0, 9, 9, .6, 0xffdca0); sprite(s, 0, 0, .1, .6, 11, 1); sprite(s, 0, 0, .1, 7, .5, 1); sprite(s, 0, 0, .1, 2.4, 2.4, 1); const beam = sprite(g, 1.1, 3, -7, 2.2, 10, 0, 0xffdf9f);
      stones(g, 6, -4, 4, 1, 4);
      v.acts = [V(2, 6.2, -14)]; v.tags = [['the_star', () => FL2.set(2, 7.7, -14), 0], ['wise_men', () => FL2.set(0, 2.5, -.4), -1]];
      v.upd = (vt, pr) => { const p = ez(pr(0)); s.scale.setScalar((.3 + .7 * p) * (1 + .06 * Math.sin(vt * 3))); halo.material.opacity = .2 + .45 * p; beam.material.opacity = .22 * p; men.forEach((m, i) => { m.rotation.z = .28 * ez(seg(pr(0), .25 + i * .12, .75 + i * .12)) }) }; return v
    },
    magi_gate(VS, d) {
      const v = mk(VS, d), g = v.g; L.reseed(202); v.sky = 'night'; v.s0 = { p: V(3.2, 2.3, 8.5), t: V(.2, 1.8, -1.5) }; v.s1 = { p: V(1.4, 1.9, 3.4), t: V(0, 1.6, -4) }; v.dur = 3.6; ground(g, 0xb98f6a); const s2 = MT(0xd9bf94, 'stone', [2, 3]), dw = MT(0x5a3a24, 'wood', [2, 2]);
      for (const q of [-1, 1]) { add(g, box, s2, q * 2.3, 2.1, -4, [1.5, 4.2, 1.5]); add(g, box, s2, q * 6, 1.4, -4.3, [7, 2.8, 1]) } add(g, box, s2, 0, 3.7, -4, [3.2, 1, 1.3]);
      const inner = add(g, box, new T.MeshBasicMaterial({ color: 0xffb35c, transparent: true, opacity: 0, fog: false }), 0, 1.4, -3.5, [2.6, 2.8, .05]); inner.castShadow = false;
      const dl = new T.Group(), dr = new T.Group(); dl.position.set(-1.3, 0, -3.25); dr.position.set(1.3, 0, -3.25); g.add(dl, dr); add(dl, box, dw, .65, 1.4, 0, [1.3, 2.8, .08]); add(dr, box, dw, -.65, 1.4, 0, [1.3, 2.8, .08]);
      const glow = new T.PointLight(0xffa04a, 0, 9, 1.5); glow.position.set(0, 1.6, -3.9); g.add(glow); torch(g, -1.45, 2.6, -3.1); torch(g, 1.45, 2.6, -3.1);
      const cams = [[-1, -.2, 0], [1.3, 1, 1]].map(([x, z, i]) => { const c = camel(g, 0, 0, .8, i ? 0xc79361 : 0xd6a873, { ...robes[i], c1: i ? 0x34246b : 0x7c1728, c2: i ? 0x3f9aa3 : 0xd98a2b }, i, 0); c.g.position.set(x, 0, z); c.g.rotation.y = Math.PI / 2; c.z0 = z; return c });
      const guard = face(person(g, 2.7, 0, -2.6, .95, 0x6d5a44, { turban: 0x8a7b62, beard: bm('#2a1c17') }), -Math.PI / 2 - .5);
      v.acts = [V(0, 1.5, -3.2)]; v.tags = [['jerusalem', () => FL2.set(0, 4.6, -4), -1], ['wise_men', () => FL2.copy(cams[0].g.position).setY(3.1), -1]];
      v.upd = (vt, pr) => { const p = pr(0), dd = ez(seg(p, 0, .35)), wk = seg(p, .3, 1); dl.rotation.y = 1.5 * dd; dr.rotation.y = -1.5 * dd; glow.intensity = 14 * dd; inner.material.opacity = dd; guard.position.x = 2.7 + .8 * dd; guard.rotation.y = -Math.PI / 2 - .5 - .6 * dd; cams.forEach((c, i) => { c.g.position.z = c.z0 - 2.2 * ez(wk); const a = Math.sin(Math.PI * wk), f = vt * 2.4 + i * 1.7; c.b.position.y = .035 * a * Math.sin(f * 2); for (const Lg of c.legs) { const q = f + Lg.ph1; Lg.hip.rotation.z = .3 * a * Math.sin(q); Lg.kn.rotation.z = -.62 * a * Math.max(0, Math.cos(q)) } }) }; return v
    },
    herod_hall(VS, d) {
      const v = mk(VS, d), g = v.g; L.reseed(203); v.sky = false; v.bg = 0x120c0a; v.fogKind = 'indoor'; v.light = 'indoor'; v.s0 = { p: V(.6, 2.2, 7.2), t: V(0, 1.3, -1.2) }; v.s1 = { p: V(-.4, 1.9, 2.6), t: V(-.2, .9, -.4) }; v.dur = 3;
      room(g, 0x7d6248, 0x8a7a66); const gd = M(0xffc24a, { metalness: .6, roughness: .35 }); add(g, box, M(0x5a2a5e), 0, 2.4, -2.88, [3.4, 3.4, .05]);
      for (const q of [-1, 1]) { add(g, new T.CylinderGeometry(.25, .28, 3.8, 20), M(0xe8dcc6), q * 2.6, 1.9, -1.8); add(g, box, gd, q * 2.6, 3.85, -1.8, [.7, .15, .7]); torch(g, q * 3.6, 2.4, -2.7) }
      add(g, box, M(0x6b2a2a), 0, .9, -2.45, [1.4, 1.8, .25]); add(g, box, gd, 0, .35, -1.9, [1.4, .7, 1]); add(g, box, M(0x9c2233), 0, .72, -1.9, [1.2, .06, .8]);
      const hd = face(person(g, 0, .4, -1.95, .95, 0xe8e0d0, { head: 'diadem', hair: 'curly', mantle: 0x5a2a5e, trim: 0xd8b45a, beard: bm('#2a1c17'), beardS: 'short' }), -Math.PI / 2);
      face(person(g, -1.5, 0, .3, .95, 0xe8e2d4, { turban: 0x2f62b5, beard: bm('#d8d2c4') }), .5); face(person(g, 1.4, 0, .4, .95, 0x3e5f8a, { turban: 0xe8e2d4, beard: bm('#2a1c17') }), 2.6);
      add(g, box, M(0x6f4c36), -.2, .42, -.1, [1.4, .84, .8]); const sc = prop(g, ['map', -.2, -.1, .83]); const u = sc.userData;
      v.acts = [V(-.2, .95, -.1)]; v.tags = [['herod', () => FL2.set(0, hd.position.y + 2, -1.95), -1], ['chief_priests', () => FL2.set(-1.5, 2, .3), -1], ['scribes', () => FL2.set(1.4, 2, .4), -1], ['ref:Micah 5:2', () => FL2.set(-.2, 1.25, -.1), 0]];
      v.upd = (vt, pr) => { const p = pr(0), o = ez(seg(p, 0, .55)), q = seg(p, .45, 1); setScroll(u, o); u.shine.material.opacity = .8 * o * (.75 + .25 * Math.sin(vt * 4)); hd.position.y = .4 + .38 * ez(q); hd.rotation.x = .05 * q * Math.sin(vt * 16) }; return v
    },
    magi_bow(VS, d) {
      const v = mk(VS, d), g = v.g; L.reseed(204); v.sky = 'night'; v.s0 = { p: V(.5, 2.9, 8.6), t: V(.3, 1.9, -1.5) }; v.s1 = { p: V(.35, 1.95, 4.9), t: V(.15, .35, -.8) }; v.dur = 1.4; ground(g); stable(g, 0, 0, -1.55, 1, { joseph: false, sheep: 1 }); starOver(g, -4.05); stones(g, 14, -6, 6, 1.5, 4.5);
      const mg = robes.map((o, i) => face(person(g, .45 + i * .6, 0, -.95 + i * .55, 1, o.robe, o), Math.PI - .3 - i * .12)); const halo = sprite(g, -.33, .95, -1, 2, 2, 0, 0xffe7b0);
      v.acts = mg.map(m => V(m.position.x, 1.55, m.position.z)); v.tags = [['mary', () => FL2.set(-1.21, 2.1, -.9), -1], ['the_child', () => FL2.set(-.33, 1.35, -1), -1], ['wise_men', () => FL2.set(1.05, 2, -.4), 'all']];
      v.upd = (vt, pr, dp) => { mg.forEach((m, i) => { const q = ez(pr(i)); m.position.y = -.3 * q; m.rotation.z = -.5 * q }); halo.material.opacity = .6 * ez(dp) * (.85 + .15 * Math.sin(vt * 2)) }; return v
    },
    magi_gifts(VS, d) {
      const v = mk(VS, d), g = v.g; L.reseed(205); v.sky = 'night'; v.s0 = { p: V(.3, 2.9, 8.6), t: V(0, 1.9, -1.2) }; v.s1 = { p: V(0, 1.15, 2.5), t: V(-.3, .75, -.9) }; v.dur = 1.4; ground(g); stable(g, 0, 0, -1.2, 1, { joseph: false, sheep: 1 }); starOver(g, -3.7); stones(g, 14, -6, 6, 1.5, 4.5);
      const gd3 = M(0xffc24a, { metalness: .7, roughness: .28 }); add(g, box, M(0x7c1728), 0, .03, 0, [2.6, .04, 1.7]).castShadow = false; add(g, box, gd3, 0, .02, 0, [2.75, .03, 1.85]).castShadow = false;
      const ch = prop(g, ['chest', -.75, .05, .02]).userData; for (let i = 0; i < 3; i++) add(g, ball, M(0xb0182a, { metalness: .3, roughness: .2 }), -.88 + i * .13, .2, .22, [.03, .03, .02]);
      add(g, lathe([[0, 0], [.1, 0], [.14, .13], [.08, .24], [.1, .29], [.04, .4], [0, .47]]), gd3, 0, .04, -.15); const smoke = []; for (let i = 0; i < 5; i++) smoke.push(sprite(g, 0, .5, -.15, .35, .35, 0, 0xd8d0e8));
      const fl = add(g, lathe([[0, 0], [.09, 0], [.15, .12], [.13, .26], [.06, .32], [.08, .38], [0, .4]]), M(0x7fc4c9, { metalness: .3, roughness: .25 }), .72, .04, .1); const fg = sprite(g, .72, .3, .12, .8, .8, 0, 0xbff3f0);
      const halo = sprite(g, -.33, .95, -.66, 1.8, 1.8, 0, 0xffe7b0); const l = new T.PointLight(0xffc27a, 10, 6, 1.6); l.position.set(.4, 1.3, 1.2); g.add(l);
      v.acts = [V(-.75, .4, .05), V(0, .55, -.15), V(.72, .45, .1)]; v.tags = [['gold', () => FL2.set(-.75, .75, .05), 0], ['frankincense', () => FL2.set(0, 1, -.15), 1], ['myrrh', () => FL2.set(.72, .85, .1), 2], ['mary', () => FL2.set(-1.21, 2.1, -.55), 'all'], ['the_child', () => FL2.set(-.33, 1.35, -.66), 'all']];
      v.upd = (vt, pr, dp) => { const a = ez(pr(0)), b = pr(1), c = pr(2); ch.lid.position.y = .33 + .14 * a; ch.lid.rotation.x = -.8 * a; ch.shine.material.opacity = .8 * a * (.7 + .3 * Math.sin(vt * 7)); smoke.forEach((s, i) => { const q = (vt * .35 + i / 5) % 1; s.position.set(.12 * Math.sin(vt + i * 2), .5 + q * 1.3, -.15); s.material.opacity = b > 0 ? .32 * (1 - q) * Math.min(1, b * 2) : 0; s.scale.setScalar(.3 + q * .6) }); fl.position.y = .04 + .1 * Math.sin(Math.PI * c); fl.rotation.y = c * 6.283; fg.material.opacity = .7 * ez(c) * (.7 + .3 * Math.sin(vt * 5)); halo.material.opacity = .55 * ez(dp) }; return v
    },
  };
  // Every film world gets its own sky and light, so only the one shown lights the scene.
  function dress(v) {
    const g = v.g; const kind = v.sky || null;
    if (kind) L.sky(g, kind, 60, L.looks.stars(kind)); const lightKind = v.light || (kind || 'indoor'), LL = L.lights(g, lightKind === 'heaven' ? 'heaven' : lightKind); if (kind) L.weather(g, kind, LL);
    const f = fogs[v.fogKind || (kind || 'indoor')] || fogs.night; v.fog = new T.Fog(f[0], f[1], f[2]); v.envKind = lightKind === 'night' && !kind ? 'indoor' : (v.fogKind === 'indoor' ? 'indoor' : lightKind); v.bgc = v.bg != null ? new T.Color(v.bg) : null
  }
  function flicker(vt) {
    for (const b of FLOATS) { const u = b.userData; b.position.y = (u.y0 || 0) + .035 * Math.sin(vt * 1.3 + b.position.x); b.rotation.z = .035 * Math.sin(vt * 1.1 + b.position.z); b.rotation.x = .02 * Math.sin(vt * .9) }
    for (const w of WAVES) { w.s.position.x = w.x + .4 * Math.sin(vt * .3 + w.o); w.s.material.opacity = .12 + .14 * Math.sin(vt * .8 + w.o) }
    for (const g of SWAY) { const im = g.userData.sway; if (im) { im.rotation.z = .025 * Math.sin(vt * 1.2); im.rotation.x = .02 * Math.sin(vt * .9 + 1) } }
    for (const g of BIRDS) for (const [b2, o, r, y] of g.userData.birds) { const a = vt * .5 + o; b2.position.set(Math.cos(a) * r, y + .15 * Math.sin(vt + o), Math.sin(a) * r); b2.rotation.y = -a; b2.children.forEach(w2 => { w2.rotation.z = w2.userData.q * .5 * Math.sin(vt * 9 + o) }) }
    for (const pt of DUST) { pt.rotation.y = vt * .02; pt.position.y = .08 * Math.sin(vt * .3) }
    for (const f of flames) { const u = 1 + .12 * Math.sin(vt * 11 + f.o) + .06 * Math.sin(vt * 27 + f.o); f.s.scale.set(f.w * u, f.h * u, 1); if (f.l && f.b) f.l.intensity = f.b * u } }
  function clearFlames() { flames.length = 0; WATER.length = 0; BIRDS.length = 0; WAVES.length = 0; FLOATS.length = 0; SWAY.length = 0; DUST.length = 0 }
  // One figure from a film's cast, for the road: the person a light is named after stands beside it.
  const figure = (g, role, x, y, z, rot) => cast(g, [role, x, z, rot, 'stand', y], { cast: [] });
  return { build, dress, flicker, clearFlames, prop, house, torch, starOver, figure, castIn: cast, openProp: u => { if (u.pm) setScroll(u, 1); if (u.lid) { u.lid.position.y = .47; u.lid.rotation.x = -.8 } }, ROLES, AUTO, FL2 }
})();
