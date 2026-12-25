// Walk with Jesus: sounds. Everything is made here with Web Audio (no sound files to download): wind, sea, birds,
// a town's murmur, a campfire, crickets at night, animal calls when touched, and soft harp music in the short films.
// TOB Life Settings decides whether sounds and music are on and how loud; the member can mute on the screen.
'use strict';
const SOUND = (() => {
  let ac = null, master = null, amb = null, sfx = null, mus = null, noiseBuf = null, on = true, musicOn = true, vol = .7, muted = false, ducked = false, started = false;
  const L = {}, want = { wind: 0, sea: 0, birds: 0, town: 0, fire: 0, night: 0, water: 0 };
  try { muted = localStorage.getItem('wwj_mute') === '1' } catch (_) { }
  const now = () => ac.currentTime, R = Math.random;

  function ctx() {
    if (ac) return ac; const C = window.AudioContext || window.webkitAudioContext; if (!C) return null;
    ac = new C(); master = ac.createGain(); master.gain.value = 0; master.connect(ac.destination);
    // A gentle squeeze so many sounds at once never clip.
    const comp = ac.createDynamicsCompressor(); comp.threshold.value = -18; comp.ratio.value = 3; comp.connect(master);
    amb = ac.createGain(); sfx = ac.createGain(); mus = ac.createGain(); amb.connect(comp); sfx.connect(comp); mus.connect(comp); mus.gain.value = 0;
    const n = ac.sampleRate * 3; noiseBuf = ac.createBuffer(1, n, ac.sampleRate); const d = noiseBuf.getChannelData(0); let b0 = 0, b1 = 0, b2 = 0;
    for (let i = 0; i < n; i++) { const w = R() * 2 - 1; b0 = .99765 * b0 + w * .099046; b1 = .963 * b1 + w * .2965164; b2 = .57 * b2 + w * 1.0526913; d[i] = (b0 + b1 + b2 + w * .1848) * .2 } // pink-ish noise
    build(); return ac;
  }
  const noise = () => { const s = ac.createBufferSource(); s.buffer = noiseBuf; s.loop = true; s.loopStart = R() * 2; s.start(0, R() * 2); return s };
  const filt = (type, f, q = 1) => { const x = ac.createBiquadFilter(); x.type = type; x.frequency.value = f; x.Q.value = q; return x };
  const gain = v => { const g = ac.createGain(); g.gain.value = v; return g };
  const lfo = (rate, depth, target, off = 0) => { const o = ac.createOscillator(), g = gain(depth); o.frequency.value = rate; o.connect(g); g.connect(target); o.start(0, off); return o };

  // The steady layers, each with its own level that follows where the camera is.
  function build() {
    // Wind: low rushing noise that swells and falls.
    { const n = noise(), f = filt('lowpass', 420, .6), g = gain(0), sw = gain(.5); n.connect(f); f.connect(sw); sw.connect(g); g.connect(amb); lfo(.07, .35, sw.gain); lfo(.11, 180, f.frequency); L.wind = g }
    // Sea: slow waves breaking on the shore.
    { const n = noise(), f = filt('lowpass', 700, .5), g = gain(0), sw = gain(.45); n.connect(f); f.connect(sw); sw.connect(g); g.connect(amb); lfo(.09, .42, sw.gain); lfo(.09, 320, f.frequency, .3); L.sea = g }
    // Running water: a brighter, quicker ripple for rivers and lakes.
    { const n = noise(), f = filt('bandpass', 1800, .8), g = gain(0), sw = gain(.5); n.connect(f); f.connect(sw); sw.connect(g); g.connect(amb); lfo(3.1, .25, sw.gain); lfo(.4, 500, f.frequency); L.water = g }
    // A town: many voices far off (bands of noise that come and go like talk), with a dull clatter now and then.
    { const g = gain(0); g.connect(amb); for (const [fq, rt] of [[320, 2.3], [520, 3.1], [780, 2.7], [1150, 3.7]]) { const n = noise(), f = filt('bandpass', fq, 4), a = gain(.4); n.connect(f); f.connect(a); a.connect(g); lfo(rt, .28, a.gain, R()); lfo(rt * .37, .12, a.gain) } L.town = g }
    // Fire: a soft roar under the crackles.
    { const n = noise(), f = filt('lowpass', 900, .7), g = gain(0); n.connect(f); f.connect(g); g.connect(amb); L.fire = g }
    for (const k of ['birds', 'night']) { L[k] = gain(0); L[k].connect(amb) }
    setInterval(spots, 120);
  }
  const lv = { wind: 0, sea: 0, birds: 0, town: 0, fire: 0, night: 0, water: 0 }, base = { wind: .22, sea: .32, water: .1, town: .5, fire: .28, birds: 1, night: 1 };
  let nextBird = 0, nextCrk = 0, nextCrack = 0, nextClk = 0;
  // Little sounds that come now and then: birdsong, crickets, crackles, a far-off clatter in town.
  function spots() {
    if (!ac || ac.state !== 'running') return; const t = now();
    for (const k in lv) { lv[k] += (want[k] - lv[k]) * .12; if (L[k] && k !== 'birds' && k !== 'night') L[k].gain.setTargetAtTime(lv[k] * base[k], t, .25) }
    L.birds.gain.setTargetAtTime(lv.birds * .5, t, .3); L.night.gain.setTargetAtTime(lv.night * .35, t, .3);
    if (lv.birds > .05 && t > nextBird) { nextBird = t + .6 + R() * (4 / (.3 + lv.birds)); bird(L.birds) }
    if (lv.night > .05 && t > nextCrk) { nextCrk = t + .25 + R() * .9; cricket() }
    if (lv.fire > .05 && t > nextCrack) { nextCrack = t + .05 + R() * .5; crack(L.fire, .5 + R()) }
    if (lv.town > .1 && t > nextClk) { nextClk = t + 1.5 + R() * 4; clink() }
  }
  function env(g, t, a, peak, d) { g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(peak, t + a); g.gain.exponentialRampToValueAtTime(.0001, t + a + d) }
  function bird(out) { // a short phrase of two to five chirps sliding in pitch
    const t0 = now(), base = 2400 + R() * 2200, n = 2 + (R() * 4 | 0), kind = R();
    for (let i = 0; i < n; i++) { const t = t0 + i * (.09 + R() * .08), o = ac.createOscillator(), g = gain(0); o.type = 'sine'; const f = base * (1 + (R() - .5) * .25); o.frequency.setValueAtTime(f * (kind > .5 ? .8 : 1.15), t); o.frequency.exponentialRampToValueAtTime(f * (kind > .5 ? 1.25 : .75), t + .07); o.connect(g); g.connect(out); env(g, t, .008, .25, .09); o.start(t); o.stop(t + .14) }
  }
  function cricket() { const t = now(), o = ac.createOscillator(), g = gain(0), a = ac.createOscillator(), ag = gain(.5); o.frequency.value = 4300 + R() * 600; a.frequency.value = 28; a.connect(ag); ag.connect(g.gain); o.connect(g); g.connect(L.night); env(g, t, .01, .12, .18); o.start(t); a.start(t); o.stop(t + .25); a.stop(t + .25) }
  function crack(out, k) { const t = now(), s = ac.createBufferSource(), f = filt('highpass', 1500 + R() * 2500), g = gain(0); s.buffer = noiseBuf; s.connect(f); f.connect(g); g.connect(out); env(g, t, .001, .9 * k, .02 + R() * .04); s.start(t, R() * 2); s.stop(t + .08) }
  function clink() { const t = now(), o = ac.createOscillator(), g = gain(0), f = 600 + R() * 900; o.type = 'triangle'; o.frequency.value = f; o.connect(g); g.connect(L.town); env(g, t, .002, .05, .25); o.start(t); o.stop(t + .3) }

  // Sounds when something is touched.
  function tone(type, f0, f1, dur, peak, opts = {}) {
    const t = now() + (opts.at || 0), o = ac.createOscillator(), g = gain(0), fl = filt(opts.ft || 'lowpass', opts.ff || 2400, opts.fq || .8); o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t + dur * .8);
    if (opts.vib) { const v = ac.createOscillator(), vg = gain(f0 * opts.vib); v.frequency.value = opts.vr || 7; v.connect(vg); vg.connect(o.frequency); v.start(t); v.stop(t + dur + .05) }
    o.connect(fl); fl.connect(g); g.connect(sfx); env(g, t, opts.a || .02, peak, dur); o.start(t); o.stop(t + dur + .1);
  }
  function burst(f, q, dur, peak, at = 0) { const t = now() + at, s = ac.createBufferSource(), fl = filt('bandpass', f, q), g = gain(0); s.buffer = noiseBuf; s.connect(fl); fl.connect(g); g.connect(sfx); env(g, t, .005, peak, dur); s.start(t, R() * 2); s.stop(t + dur + .05) }
  const TAPS = {
    sheep: () => { tone('sawtooth', 420, 380, .55, .18, { vib: .06, vr: 9, ff: 1300, fq: 3 }); },
    lamb: () => tone('sawtooth', 620, 560, .45, .15, { vib: .07, vr: 10, ff: 1700, fq: 3 }),
    goat: () => tone('sawtooth', 380, 330, .5, .17, { vib: .09, vr: 11, ff: 1200, fq: 3 }),
    donkey: () => { for (let i = 0; i < 3; i++) { tone('sawtooth', 700, 320, .35, .16, { at: i * .7, ff: 1500, fq: 2 }); tone('sawtooth', 220, 380, .3, .14, { at: i * .7 + .36, ff: 900, fq: 2 }) } },
    dog: () => { tone('square', 320, 200, .12, .12, { ff: 1100 }); burst(900, 1.5, .1, .25); tone('square', 340, 210, .12, .12, { at: .22, ff: 1100 }); burst(900, 1.5, .1, .25, .22) },
    hen: () => { for (let i = 0; i < 4; i++) tone('triangle', 900, 700, .08, .14, { at: i * .13, ff: 2500, fq: 2 }) },
    chicks: () => { for (let i = 0; i < 5; i++) tone('sine', 3200, 3800, .06, .12, { at: i * .1 + R() * .04 }) },
    camel: () => tone('sawtooth', 160, 110, .9, .16, { vib: .05, vr: 5, ff: 700, fq: 2 }),
    horse: () => { tone('sawtooth', 900, 500, .8, .12, { vib: .08, vr: 14, ff: 1800, fq: 2 }); for (let i = 0; i < 4; i++) burst(500, 3, .05, .3, .9 + i * .14) },
    ox: () => tone('sawtooth', 120, 95, 1.1, .2, { vib: .02, vr: 4, ff: 500, fq: 2 }),
    cow: () => tone('sawtooth', 130, 100, 1.1, .2, { vib: .02, vr: 4, ff: 520, fq: 2 }),
    cat: () => tone('sawtooth', 700, 450, .5, .1, { ff: 1600, fq: 4 }),
    doves: () => { for (let i = 0; i < 3; i++) tone('sine', 520, 430, .28, .14, { at: i * .4 }) },
    bird: () => bird(sfx), birds: () => bird(sfx), flock: () => { for (let i = 0; i < 3; i++) setTimeout(() => bird(sfx), i * 180) },
    fire: () => { for (let i = 0; i < 8; i++) setTimeout(() => crack(sfx, 1.2), i * 60 + R() * 60) }, camp: () => TAPS.fire(),
    well: () => { burst(700, 1.2, .35, .35); tone('sine', 900, 300, .25, .08, { at: .05 }) }, water: () => burst(1200, .8, .5, .3), wash: () => burst(1000, .9, .4, .3), splash: () => burst(1000, .9, .4, .35),
    nets: () => burst(1400, 1, .3, .2), boat: () => burst(600, 1, .5, .2), ferry: () => burst(600, 1, .5, .2), fish: () => burst(1600, 2, .15, .25),
    smith: () => { for (let i = 0; i < 3; i++) { tone('triangle', 1800, 1700, .3, .12, { at: i * .35 }); tone('triangle', 2650, 2600, .25, .06, { at: i * .35 }) } },
    carpenter: () => { for (let i = 0; i < 3; i++) burst(700, 2, .06, .35, i * .3) }, build: () => { for (let i = 0; i < 3; i++) burst(500, 2, .07, .35, i * .35) },
    market: () => { tone('triangle', 1300, 1250, .3, .06); burst(600, 1, .25, .1, .1) }, stall: () => TAPS.market(), seller: () => TAPS.market(),
    beacon: () => tone('sine', 220, 218, 1.6, .12), harbour: () => tone('sine', 196, 194, 1.4, .1),
    star: () => { for (let i = 0; i < 4; i++) tone('sine', [1568, 1976, 2349, 3136][i], [1568, 1976, 2349, 3136][i], .9, .06, { at: i * .12 }) }, angel: () => TAPS.star(), light: () => TAPS.star(),
  };
  Object.assign(TAPS, {
    duck: () => { for (let i = 0; i < 2; i++) tone('sawtooth', 520, 430, .14, .12, { at: i * .2, ff: 1400, fq: 5 }) },
    deer: () => { burst(2500, .7, .25, .12); tone('sine', 1100, 900, .2, .06, { at: .1 }) }, gazelle: () => TAPS.deer(), goat2: () => TAPS.goat(),
    butterfly: () => { for (let i = 0; i < 3; i++) tone('sine', 2600 + i * 400, 2800 + i * 400, .12, .04, { at: i * .07 }) },
    tree: () => burst(3000, .5, .6, .14), house: () => { for (let i = 0; i < 2; i++) { tone('triangle', 180, 120, .08, .25, { at: i * .22, ff: 600 }); burst(400, 2, .05, .2, i * .22) } },
    ball: () => { for (let i = 0; i < 3; i++) tone('sine', 240 - i * 30, 90, .1, .25 - i * .06, { at: i * (.28 - i * .07) }) },
    dolphin: () => { burst(1100, .9, .4, .3); for (let i = 0; i < 4; i++) tone('sine', 3200, 4200, .05, .05, { at: .3 + i * .06 }) },
    plough: () => TAPS.ox(), thresh: () => TAPS.ox(), cart: () => { TAPS.ox(); for (let i = 0; i < 4; i++) burst(300, 2, .06, .2, .2 + i * .25) },
    shepherds: () => TAPS.sheep(), harvest: () => { for (let i = 0; i < 3; i++) burst(3500, 1, .12, .2, i * .35) },
    vineyard: () => burst(900, .8, .5, .25), press: () => { for (let i = 0; i < 3; i++) burst(800, .9, .2, .3, i * .3) },
    potter: () => tone('sawtooth', 90, 95, 1.2, .05, { ff: 300, vib: .05, vr: 6 }), baker: () => TAPS.fire(),
    island: () => burst(700, .5, 1.2, .2), watchers: () => TAPS.star(), prayer: () => tone('sine', 293.66, 293.66, 1.4, .06),
    ship: () => { tone('sawtooth', 110, 108, 1.4, .14, { ff: 420, fq: 2, a: .15 }); tone('sawtooth', 165, 163, 1.4, .08, { ff: 500, fq: 2, a: .15 }) }, welcome: () => TAPS.star(),
    boatyard: () => TAPS.carpenter(), picnic: () => TAPS.hen(), shaduf: () => burst(800, 1, .4, .3), strangers: null, neighbours: null,
  });
  const soft = () => tone('sine', 660, 640, .18, .05); // a soft tick for people and things without their own sound

  // Music for the films: a slow harp over a quiet drone, notes from one gentle scale, never the same twice.
  let musT = null, musStep = 0, drone = null;
  const SCALE = [146.83, 164.81, 174.61, 196, 220, 233.08, 261.63, 293.66, 329.63, 349.23, 392, 440]; // D dorian-ish, with a flat sixth for warmth
  function pluck(f, t, peak) { for (const [m, k] of [[1, 1], [2, .35], [3, .12]]) { const o = ac.createOscillator(), g = gain(0); o.type = 'sine'; o.frequency.value = f * m; o.connect(g); g.connect(mus); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(peak * k, t + .006); g.gain.exponentialRampToValueAtTime(.0001, t + 2.6 / m); o.start(t); o.stop(t + 2.8) } }
  function musicTick() { if (!ac || ac.state !== 'running') return; const t = now() + .05, bar = musStep % 16; let i = [0, 4, 7, 9][(musStep >> 2) % 4] + [0, 2, 4, 2][bar % 4] + (R() < .2 ? 1 : 0); i = Math.min(SCALE.length - 1, i); if (R() > .15) pluck(SCALE[i], t, .09); if (bar % 8 === 0) pluck(SCALE[[0, 3, 4, 2][(musStep >> 3) % 4]] / 2, t, .1); musStep++ }
  function music(play) {
    if (!ctx()) return; const t = now(), go = play && musicOn && on && !muted;
    mus.gain.cancelScheduledValues(t); mus.gain.setTargetAtTime(go ? (ducked ? .25 : 1) : 0, t, go ? .8 : .5);
    if (go && !musT) { musStep = 0; musT = setInterval(musicTick, 560); if (!drone) { drone = [73.42, 110].map(f => { const o = ac.createOscillator(), g = gain(.035), fl = filt('lowpass', 400); o.type = 'triangle'; o.frequency.value = f; o.connect(fl); fl.connect(g); g.connect(mus); o.start(); return o }) } }
    if (!go && musT) { clearInterval(musT); musT = null; const d = drone; drone = null; if (d) setTimeout(() => d.forEach(o => { try { o.stop() } catch (_) { } }), 1500) }
  }

  function apply() { if (!ac) return; const t = now(), v = on && !muted && started ? vol : 0; master.gain.cancelScheduledValues(t); master.gain.setTargetAtTime(v, t, .4); amb.gain.setTargetAtTime(ducked ? .35 : 1, t, .3); sfx.gain.setTargetAtTime(1, t, .1) }
  // Phones only allow sound after a touch: the first touch starts it.
  const wake = () => { if (!on || !ctx()) return; if (ac.state !== 'running') ac.resume().catch(() => { }); started = true; apply() };
  window.addEventListener('pointerdown', wake, true);
  document.addEventListener('visibilitychange', () => { if (!ac) return; if (document.hidden) ac.suspend().catch(() => { }); else if (started && on && !muted) ac.resume().catch(() => { }) });
  let duckT = 0;
  return {
    // From TOB Life Settings (home.settings): sound on/off, music on/off, volume 0-100.
    config(s) { s = s || {}; on = s.sound_on == null ? true : !!s.sound_on; musicOn = s.music_on == null ? true : !!s.music_on; vol = Math.max(0, Math.min(1, (s.sound_volume == null ? 70 : +s.sound_volume) / 100)) * .9; apply(); if (!on || !musicOn) music(false) },
    enabled: () => on,
    muted: () => muted,
    setMuted(m) { muted = !!m; try { localStorage.setItem('wwj_mute', muted ? '1' : '0') } catch (_) { } if (!muted) wake(); apply(); if (muted) music(false) },
    // Where the camera is: 0..1 for each layer.
    mix(m) { for (const k in want) want[k] = Math.max(0, Math.min(1, m[k] || 0)) },
    tap(kind, say) { if (!on || muted || !ac || ac.state !== 'running') return; try { (TAPS[say] || TAPS[kind] || soft)() } catch (_) { } },
    music,
    // While a verse is read aloud everything steps back.
    duck(sec) { if (!ac) return; ducked = true; apply(); if (musT) mus.gain.setTargetAtTime(.25, now(), .3); clearTimeout(duckT); duckT = setTimeout(() => { ducked = false; apply(); if (musT) mus.gain.setTargetAtTime(1, now(), .8) }, Math.max(1500, (sec || 6) * 1000)) },
    unduck() { clearTimeout(duckT); if (!ac) return; ducked = false; apply(); if (musT) mus.gain.setTargetAtTime(1, now(), .8) },
  };
})();
