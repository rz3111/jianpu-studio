// Deterministic synthetic test material for the audio→jianpu benchmark.
// Every case is rendered from a note list we fully control, so the ground
// truth (onset/offset seconds, MIDI pitch, duration in beats, tempo, key) is exact.
//
//   const { buildCases } = require('./audio_synth');
//   for (const c of buildCases()) { c.samples /* Float32Array mono */, c.sampleRate, c.ref }
//
// Timbres: pure sine, sung voice (formants, vibrato, portamento, jitter),
// noisy humming (strong fundamental, scoops, breath noise), additive piano
// (inharmonic decaying partials + hammer noise), and piano melody over a
// left-hand accompaniment.

'use strict';

const SR = 44100;
const KEY_ROOT = { C: 60, G: 55, D: 62, A: 57, E: 64, F: 65, Bb: 58, Eb: 63 };
const MAJOR = [0, 2, 4, 5, 7, 9, 11];

// Mulberry32 PRNG so every run renders identical audio.
function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const midiHz = (m) => 440 * Math.pow(2, (m - 69) / 12);

// Jianpu-ish melody spec: tokens "degree:octave:beats" with degree 0 = rest.
// e.g. '5 5 6 5 1^ 7 -' style is too ambiguous, so we use explicit arrays.
function melodyFromDegrees(key, baseOct, items) {
  // items: [[degree(1..7 or 0=rest), octaveShift, beats, accidental(optional)]]
  const root = KEY_ROOT[key] + 12 * baseOct;
  return items.map(([deg, oct, beats, acc]) => ({
    midi: deg === 0 ? 0 : root + MAJOR[deg - 1] + 12 * (oct || 0) + (acc || 0),
    beats,
  }));
}

function layout(seq, bpm, lead, rubato = 0) {
  // rubato: ±fraction of slow sinusoidal tempo drift (period 16 beats), like a human performer
  const spb = 60 / bpm;
  let t = lead, beat = 0;
  const notes = [];
  for (const s of seq) {
    const local = spb * (1 + rubato * Math.sin(2 * Math.PI * (beat + s.beats / 2) / 16));
    const dur = s.beats * local;
    if (s.midi > 0) notes.push({ on: t, off: t + dur, midi: s.midi, beats: s.beats });
    t += dur; beat += s.beats;
  }
  return { notes, end: t };
}

// ---------------------------------------------------------------- timbres
function renderSine(buf, notes, opts = {}) {
  const amp = opts.amp || 0.35;
  for (const n of notes) {
    const f = midiHz(n.midi);
    const i0 = Math.round(n.on * SR), i1 = Math.round((n.off - (opts.gap || 0.03)) * SR);
    let ph = 0;
    for (let i = i0; i < i1 && i < buf.length; i++) {
      const t = (i - i0) / SR, tr = (i1 - i) / SR;
      const env = Math.min(1, t / 0.01) * Math.min(1, tr / 0.015);
      ph += 2 * Math.PI * f / SR;
      buf[i] += amp * env * Math.sin(ph);
    }
  }
}

// Sung voice: band-limited glottal source shaped by 3 formants, delayed
// vibrato, portamento from the previous note, jitter and shimmer.
function renderVoice(buf, notes, opts = {}) {
  const r = rng(opts.seed || 7);
  const formants = opts.formants || [[730, 90], [1090, 110], [2440, 160]]; // /a/
  const vibCents = opts.vibCents == null ? 45 : opts.vibCents;
  const vibHz = opts.vibHz || 5.6;
  const glide = opts.glide == null ? 0.07 : opts.glide;
  const amp = opts.amp || 0.3;
  const legato = opts.legato !== false;
  const fAmp = (h) => { let g = 0; for (const [fc, bw] of formants) g += 1 / (1 + Math.pow((h - fc) / bw, 2)); return g + 0.08; };
  let ph = 0;
  let prevMidi = null;
  for (let k = 0; k < notes.length; k++) {
    const n = notes[k];
    const next = notes[k + 1];
    const contiguous = next && Math.abs(next.on - n.off) < 1e-6 && legato;
    const sameNext = contiguous && next.midi === n.midi;
    const i0 = Math.round(n.on * SR);
    const i1 = Math.round((contiguous && !sameNext ? n.off : n.off - 0.06) * SR);
    const startMidi = prevMidi != null && Math.abs(notes[k - 1].off - n.on) < 1e-6 ? prevMidi : n.midi - (opts.scoop || 0);
    let jit = 0;
    for (let i = i0; i < i1 && i < buf.length; i++) {
      const t = (i - i0) / SR, tr = (i1 - i) / SR;
      const g = Math.min(1, t / glide);
      const gs = g * g * (3 - 2 * g);
      const m = startMidi + (n.midi - startMidi) * gs;
      if (i % 64 === 0) jit = jit * 0.9 + (r() - 0.5) * 0.04;
      const vib = (vibCents / 100) * Math.min(1, Math.max(0, (t - 0.18) / 0.25)) * Math.sin(2 * Math.PI * vibHz * t);
      const f = midiHz(m + (n.detune || 0) + vib + jit + (opts.drift ? opts.drift * Math.sin(2 * Math.PI * 0.3 * (i / SR)) : 0));
      ph += 2 * Math.PI * f / SR;
      const atk = Math.min(1, t / 0.04);
      const rel = contiguous && !sameNext ? 1 : Math.min(1, tr / 0.05);
      const env = atk * rel * (1 + 0.04 * Math.sin(2 * Math.PI * 3.1 * t));
      let s = 0;
      const H = Math.min(30, Math.floor(5000 / f));
      for (let h = 1; h <= H; h++) s += (fAmp(h * f) / h) * Math.sin(h * ph);
      buf[i] += amp * env * s * 0.5;
    }
    prevMidi = n.midi;
  }
}

// Humming: closed-mouth "mmm" (fundamental-heavy), scoops into notes,
// slow pitch drift, broadband noise plus breaths in the gaps.
function renderHum(buf, notes, opts = {}) {
  const r = rng(opts.seed || 11);
  const amp = opts.amp || 0.3;
  let ph = 0;
  for (let k = 0; k < notes.length; k++) {
    const n = notes[k];
    const i0 = Math.round(n.on * SR), i1 = Math.round((n.off - 0.05) * SR);
    for (let i = i0; i < i1 && i < buf.length; i++) {
      const t = (i - i0) / SR, tr = (i1 - i) / SR;
      const scoop = -0.6 * Math.max(0, 1 - t / 0.09);
      const drift = 0.18 * Math.sin(2 * Math.PI * 0.21 * (i / SR) + 1.3);
      const vib = 0.15 * Math.sin(2 * Math.PI * 5.0 * t) * Math.min(1, t / 0.3);
      const f = midiHz(n.midi + scoop + drift + vib);
      ph += 2 * Math.PI * f / SR;
      const env = Math.min(1, t / 0.05) * Math.min(1, tr / 0.06) * (0.85 + 0.15 * Math.sin(2 * Math.PI * 1.7 * t));
      let s = 0;
      for (let h = 1; h <= 8; h++) s += Math.sin(h * ph) / (h * h * (h === 2 ? 0.7 : 1));
      buf[i] += amp * env * s * 0.7;
    }
  }
  // noise floor (SNR set by opts.noise) + breaths between notes
  const noise = opts.noise == null ? 0.02 : opts.noise;
  let lp = 0;
  for (let i = 0; i < buf.length; i++) { lp = lp * 0.6 + (r() - 0.5) * 0.4; buf[i] += noise * (r() - 0.5) * 2 * 0.6 + noise * lp; }
  for (let k = 1; k < notes.length; k++) {
    const gap = notes[k].on - notes[k - 1].off;
    if (gap >= 0.15) {
      const b0 = Math.round((notes[k - 1].off + 0.02) * SR), b1 = Math.round((notes[k].on - 0.03) * SR);
      for (let i = b0; i < b1; i++) { const t = (i - b0) / (b1 - b0); buf[i] += 0.05 * Math.sin(Math.PI * t) * (r() - 0.5) * 2; }
    }
  }
}

// Additive piano: inharmonic partials (B), per-partial exponential decay,
// hammer noise click. Note rings until `off` (+ damper release).
function renderPiano(buf, notes, opts = {}) {
  const r = rng(opts.seed || 3);
  for (const n of notes) {
    const f0 = midiHz(n.midi);
    const vel = n.vel == null ? (opts.vel || 0.25) : n.vel;
    const B = 0.00025 * Math.pow(2, (n.midi - 60) / 24);
    const i0 = Math.round(n.on * SR);
    const ring = Math.min(n.off - n.on, opts.maxRing || 4) + 0.12;
    const i1 = Math.min(buf.length, i0 + Math.round(ring * SR));
    const relStart = (n.off - n.on);
    const partials = [];
    for (let h = 1; h <= 18; h++) {
      const fh = h * f0 * Math.sqrt(1 + B * h * h);
      if (fh > 8000) break;
      const a = (h === 1 ? 1 : 0.9 / Math.pow(h, 1.1)) * (1 + 0.3 * Math.sin(h * 1.7));
      const decay = (0.6 + 0.35 * h) * (f0 > 500 ? 1.6 : 1);
      partials.push([2 * Math.PI * fh / SR, a, decay, r() * 6.28]);
    }
    for (let i = i0; i < i1; i++) {
      const t = (i - i0) / SR;
      const rel = t > relStart ? Math.exp(-(t - relStart) / 0.04) : 1;
      let s = 0;
      for (const [w, a, d, p0] of partials) s += a * Math.exp(-d * t) * Math.sin(w * (i - i0) + p0);
      const click = t < 0.006 ? (r() - 0.5) * 0.5 * (1 - t / 0.006) : 0;
      buf[i] += vel * (Math.min(1, t / 0.003) * rel * s * 0.45 + click * 0.3);
    }
  }
}

// Real piano timbre from Salamander Grand Piano samples (CC-BY 3.0, via tonejs.github.io/audio/salamander).
// Only used when JIANPU_PIANO_SAMPLES points to a folder of <Note><Octave>.mp3 files (C, Ds, Fs, A per octave).
const SAMPLE_CACHE = {};
function loadSamples(dir) {
  if (SAMPLE_CACHE[dir]) return SAMPLE_CACHE[dir];
  const fs = require('fs');
  const { execFileSync } = require('child_process');
  const names = { C: 0, Ds: 3, Fs: 6, A: 9 };
  const out = [];
  for (const f of fs.readdirSync(dir)) {
    const m = /^(C|Ds|Fs|A)(\d)\.(mp3|wav|ogg)$/.exec(f);
    if (!m) continue;
    const midi = 12 * (Number(m[2]) + 1) + names[m[1]];
    const raw = execFileSync('ffmpeg', ['-v', 'error', '-i', `${dir}/${f}`, '-ac', '1', '-ar', String(SR), '-f', 'f32le', '-'], { maxBuffer: 1 << 28 });
    let x = new Float32Array(raw.buffer, raw.byteOffset, raw.length / 4);
    let pk = 0; for (const v of x) pk = Math.max(pk, Math.abs(v));
    let st = 0; while (st < x.length && Math.abs(x[st]) < pk * 0.02) st++;
    x = x.slice(Math.max(0, st - 20), Math.min(x.length, st + SR * 6));
    for (let i = 0; i < x.length; i++) x[i] /= pk;
    out.push({ midi, x });
  }
  out.sort((a, b) => a.midi - b.midi);
  return (SAMPLE_CACHE[dir] = out);
}
function renderSampledPiano(buf, notes, opts = {}) {
  const smp = loadSamples(opts.sampleDir);
  for (const n of notes) {
    let best = smp[0];
    for (const s of smp) if (Math.abs(s.midi - n.midi) < Math.abs(best.midi - n.midi)) best = s;
    const ratio = Math.pow(2, (n.midi - best.midi) / 12);
    const vel = n.vel == null ? (opts.vel || 0.5) : n.vel;
    const i0 = Math.round(n.on * SR);
    const sounding = (n.pedalOff || n.off) - n.on;
    const len = Math.min(best.x.length / ratio - 2, (sounding + 0.3) * SR);
    for (let k = 0; k < len && i0 + k < buf.length; k++) {
      const pos = k * ratio, j = Math.floor(pos), fr = pos - j;
      const v = best.x[j] * (1 - fr) + best.x[j + 1] * fr;
      const t = k / SR;
      const damp = t > sounding ? Math.exp(-(t - sounding) / 0.08) : 1;
      buf[i0 + k] += vel * v * damp;
    }
  }
}
// Sustain pedal: every note keeps ringing until the end of its bar (pedal change on each downbeat).
function applyPedal(notes, bpm, lead, beatsPerBar = 4) {
  const bar = 60 / bpm * beatsPerBar;
  for (const n of notes) n.pedalOff = Math.max(n.off, lead + Math.ceil((n.on - lead + 1e-6) / bar) * bar);
  return notes;
}
function addReverb(buf, mix, seed) {
  // simple Schroeder reverb: 4 combs + 2 allpasses
  const r = rng(seed);
  const combs = [1557, 1617, 1491, 1422].map((d) => ({ d: Math.round(d * SR / 25000), g: 0.78 + 0.02 * r(), b: null, i: 0 }));
  for (const c of combs) c.b = new Float32Array(c.d);
  const aps = [225, 556].map((d) => ({ d: Math.round(d * SR / 25000), b: null, i: 0 }));
  for (const a of aps) a.b = new Float32Array(a.d);
  for (let n = 0; n < buf.length; n++) {
    const x = buf[n];
    let y = 0;
    for (const c of combs) { const o = c.b[c.i]; c.b[c.i] = x + o * c.g; c.i = (c.i + 1) % c.d; y += o; }
    y *= 0.25;
    for (const a of aps) { const o = a.b[a.i]; const v = y + o * 0.5; a.b[a.i] = v; a.i = (a.i + 1) % a.d; y = o - 0.5 * v; }
    buf[n] = x + mix * y;
  }
}

function addNoise(buf, level, seed) {
  const r = rng(seed);
  for (let i = 0; i < buf.length; i++) buf[i] += level * (r() + r() + r() - 1.5);
}
function normalize(buf, peak = 0.8) {
  let m = 0; for (let i = 0; i < buf.length; i++) m = Math.max(m, Math.abs(buf[i]));
  if (m > 0) for (let i = 0; i < buf.length; i++) buf[i] *= peak / m;
}

// ---------------------------------------------------------------- melodies
// Twinkle-like phrase plus a few leaps, repeated notes, a dotted rhythm.
const MEL_A = [[1,0,1],[1,0,1],[5,0,1],[5,0,1],[6,0,1],[6,0,1],[5,0,2],
               [4,0,1],[4,0,1],[3,0,1],[3,0,1],[2,0,0.5],[2,0,0.5],[3,0,0.5],[2,0,0.5],[1,0,2],
               [0,0,1],[5,0,1.5],[6,0,0.5],[1,1,1],[7,0,1],[6,0,1],[5,0,1],[3,0,2]];
// Lyrical line with stepwise motion, larger leaps and eighth notes.
const MEL_B = [[3,0,1],[5,0,0.5],[6,0,0.5],[1,1,1.5],[6,0,0.5],[5,0,1],[3,0,1],[2,0,2],
               [0,0,1],[2,0,0.5],[3,0,0.5],[5,0,1],[6,0,1],[5,0,0.5],[3,0,0.5],[2,0,0.5],[1,0,0.5],[2,0,2],
               [3,0,1],[2,0,1],[1,0,1],[6,-1,1],[5,-1,2],[0,0,1],[1,0,3]];
// Piano melody with sixteenths and a chromatic passing tone.
const MEL_C = [[5,0,1],[3,1,1],[2,1,0.5],[1,1,0.5],[7,0,1],[1,1,0.5],[2,1,0.5],[3,1,1],[5,0,1],
               [6,0,0.5],[7,0,0.5],[1,1,1],[4,0,0.5,1],[5,0,0.5],[3,1,1.5],[2,1,0.5],[1,1,2],
               [1,1,0.25],[2,1,0.25],[3,1,0.25],[4,1,0.25],[5,1,1],[3,1,1],[1,1,2]];

function accompaniment(key, bpm, lead, totalBeats, style, seed, velScale = 1) {
  // I–V–vi–IV progression, one chord per bar (4 beats)
  const root = KEY_ROOT[key] - 12; // left hand an octave below middle range
  const prog = [[0, 4, 7], [7, 11, 14], [9, 12, 16], [5, 9, 12]];
  const spb = 60 / bpm;
  const notes = [];
  const r = rng(seed);
  for (let bar = 0; bar * 4 < totalBeats; bar++) {
    const ch = prog[bar % 4];
    const t0 = lead + bar * 4 * spb;
    if (style === 'arpeggio') {
      const pat = [ch[0] - 12, ch[1], ch[2], ch[1], ch[0], ch[1], ch[2], ch[1]];
      pat.forEach((iv, k) => notes.push({ on: t0 + k * 0.5 * spb, off: t0 + (k + 1) * 0.5 * spb + 0.3, midi: root + iv, vel: velScale * (0.10 + 0.02 * r()) }));
    } else { // block chords on beats 1 and 3 + bass
      for (const b of [0, 2]) {
        notes.push({ on: t0 + b * spb, off: t0 + (b + 2) * spb, midi: root + ch[0] - 12, vel: velScale * 0.12 });
        for (const iv of ch) notes.push({ on: t0 + b * spb + 0.005 * r(), off: t0 + (b + 2) * spb, midi: root + iv, vel: velScale * 0.08 });
      }
    }
  }
  return notes;
}

function makeCase(name, key, baseOct, items, bpm, render, opts = {}) {
  const lead = opts.lead == null ? 0.6 : opts.lead;
  const seq = melodyFromDegrees(key, baseOct, items);
  const { notes, end } = layout(seq, bpm, lead, opts.rubato || 0);
  if (opts.detune) { const r = rng(77); for (const n of notes) n.detune = opts.detune + (r() - 0.5) * 2 * (opts.detuneJitter || 0); }
  const buf = new Float32Array(Math.ceil((end + 1.2) * SR));
  const totalBeats = seq.reduce((s, x) => s + x.beats, 0);
  if (opts.pedal) applyPedal(notes, bpm, lead);
  render(buf, notes, opts);
  if (opts.accomp) {
    const acc = accompaniment(key, bpm, lead, totalBeats, opts.accomp, 99, opts.accVel || 1);
    if (opts.pedal) applyPedal(acc, bpm, lead);
    (opts.accRender || renderPiano)(buf, acc, { seed: 5, sampleDir: opts.sampleDir });
  }
  if (opts.reverb) addReverb(buf, opts.reverb, 9);
  if (opts.noise2) addNoise(buf, opts.noise2, 42);
  normalize(buf);
  // barOrigin: a downbeat (steady-tempo cases only), for the bar-placement metric
  const barOrigin = opts.rubato ? null : lead + (opts.pickup || 0) * 60 / bpm;
  return { name, sampleRate: SR, samples: buf, mode: opts.mode || 'vocal', ref: { notes, bpm, key, lead, barOrigin, timeSig: opts.timeSig || '4/4', approx: false } };
}

function buildCases() {
  const cases = [
    makeCase('sine_C_100', 'C', 0, MEL_A, 100, renderSine, { mode: 'vocal' }),
    makeCase('voice_vibrato_G_90', 'G', 0, MEL_B, 90, renderVoice, { mode: 'vocal', vibCents: 50 }),
    makeCase('voice_legato_F_120', 'F', 0, MEL_A, 120, renderVoice, { mode: 'vocal', glide: 0.09, vibCents: 35, formants: [[300, 70], [870, 90], [2240, 150]] }),
    makeCase('voice_female_Bb_84', 'Bb', 1, MEL_B, 84, renderVoice, { mode: 'vocal', vibCents: 60, formants: [[850, 120], [1220, 130], [2810, 200]] }),
    makeCase('hum_male_noisy_Bb_96', 'Bb', -1, MEL_A, 96, renderHum, { mode: 'vocal', noise: 0.035 }),
    makeCase('hum_noisy_E_108', 'E', 0, MEL_B, 108, renderHum, { mode: 'vocal', noise: 0.05, seed: 21 }),
    makeCase('piano_mono_A_110', 'A', 0, MEL_C, 110, renderPiano, { mode: 'instrument' }),
    makeCase('piano_arpeggio_D_76', 'D', 0, MEL_C, 76, renderPiano, { mode: 'instrument', accomp: 'arpeggio', vel: 0.3 }),
    makeCase('piano_chords_Eb_92', 'Eb', -1, MEL_B.map(([d, o, b]) => [d, o + 1, b]), 92, renderPiano, { mode: 'instrument', accomp: 'chords', vel: 0.3 }),
    // harder, more human cases
    makeCase('voice_rubato_A_80', 'A', 0, MEL_A, 80, renderVoice, { mode: 'vocal', rubato: 0.08, vibCents: 45 }),
    makeCase('voice_offkey_C_96', 'C', 0, MEL_B, 96, renderVoice, { mode: 'vocal', detune: 0.35, detuneJitter: 0.3, vibCents: 40 }),
    makeCase('hum_lowSNR_rubato_G_88', 'G', -1, MEL_B, 88, renderHum, { mode: 'vocal', noise: 0.09, rubato: 0.06, seed: 33 }),
    makeCase('piano_pedal_reverb_G_100', 'G', 0, MEL_A.map(([d, o, b]) => [d, o + 1, b]), 100, renderPiano, { mode: 'instrument', accomp: 'arpeggio', vel: 0.3, accVel: 1.8, pedal: true, reverb: 0.35 }),
  ];
  const dir = process.env.JIANPU_PIANO_SAMPLES;
  if (dir && require('fs').existsSync(dir)) {
    const sp = { mode: 'instrument', accRender: renderSampledPiano, sampleDir: dir };
    cases.push(
      makeCase('spiano_mono_C_120', 'C', 0, MEL_C, 120, renderSampledPiano, { ...sp, vel: 0.6 }),
      makeCase('spiano_pedal_arp_G_84', 'G', 0, MEL_B.map(([d, o, b]) => [d, o + 1, b]), 84, renderSampledPiano, { ...sp, vel: 0.7, accomp: 'arpeggio', accVel: 3.5, pedal: true }),
      makeCase('spiano_chords_F_100', 'F', 0, MEL_A.map(([d, o, b]) => [d, o + 1, b]), 100, renderSampledPiano, { ...sp, vel: 0.7, accomp: 'chords', accVel: 4.5, pedal: true, reverb: 0.25 }),
    );
  }
  return cases;
}


// ---------------------------------------------------------------- band songs (stereo)
// Pop-song-like stereo mixes for the 带伴奏歌曲 mode: a sung lead (centre) over panned piano
// chords voiced partly ABOVE the voice, a wide string pad, a centre bass line and a simple drum
// kit, with an instrumental intro and an interlude played by a lead instrument (no singing).
// Reference = the vocal notes only. All synthetic (no copyrighted material).
function renderStrings(buf, notes, opts = {}) {
  // detuned sawtooth pair with slow attack and vibrato (string pad / lead violin)
  const amp = opts.amp || 0.05, vib = opts.vibCents == null ? 12 : opts.vibCents;
  for (const n of notes) {
    const i0 = Math.round(n.on * SR), i1 = Math.min(buf.length, Math.round(n.off * SR));
    let p1 = 0, p2 = 0;
    for (let i = i0; i < i1; i++) {
      const t = (i - i0) / SR, tr = (i1 - i) / SR;
      const env = Math.min(1, t / (opts.attack || 0.25)) * Math.min(1, tr / 0.15);
      const f = midiHz(n.midi + (vib / 100) * Math.sin(2 * Math.PI * 5.2 * t));
      p1 += f / SR; p2 += f * 1.004 / SR;
      const saw = (p) => 2 * (p - Math.floor(p + 0.5));
      let s = 0;
      for (let h = 1; h <= Math.min(14, Math.floor(6000 / f)); h++) s += Math.sin(2 * Math.PI * h * p1) / h * (h === 1 ? 1 : 0.8);
      buf[i] += amp * env * (0.6 * s + 0.25 * saw(p2)) * (n.vel || 1);
    }
  }
}
function renderBass(buf, notes, opts = {}) {
  const amp = opts.amp || 0.22;
  for (const n of notes) {
    const f = midiHz(n.midi), i0 = Math.round(n.on * SR), i1 = Math.min(buf.length, Math.round((n.off - 0.02) * SR));
    for (let i = i0; i < i1; i++) {
      const t = (i - i0) / SR, tr = (i1 - i) / SR;
      const env = Math.min(1, t / 0.008) * Math.exp(-t * 1.2) * Math.min(1, tr / 0.03);
      const ph = 2 * Math.PI * f * t;
      buf[i] += amp * env * (Math.sin(ph) + 0.35 * Math.sin(2 * ph) + 0.12 * Math.sin(3 * ph));
    }
  }
}
function renderDrums(L, R, bpm, t0, t1, seed) {
  const r = rng(seed), spb = 60 / bpm;
  const hit = (t, fn, len, pan) => { const i0 = Math.round(t * SR); for (let k = 0; k < len * SR && i0 + k < L.length; k++) { const v = fn(k / SR); L[i0 + k] += v * Math.cos(pan * Math.PI / 2); R[i0 + k] += v * Math.sin(pan * Math.PI / 2); } };
  let hp = 0;
  for (let b = 0; t0 + b * spb < t1; b++) {
    const t = t0 + b * spb;
    if (b % 2 === 0) { let ph = 0; hit(t, (x) => { ph += 2 * Math.PI * (50 + 70 * Math.exp(-x * 30)) / SR; return 0.5 * Math.exp(-x * 9) * Math.sin(ph); }, 0.3, 0.5); }
    else hit(t, (x) => 0.22 * Math.exp(-x * 18) * ((r() - 0.5) * 1.2 + 0.5 * Math.sin(2 * Math.PI * 190 * x)), 0.25, 0.5);
    for (const h of [0, 0.5]) hit(t + h * spb, () => { const w = r() - 0.5; const v = w - hp; hp = w; return 0.05 * v; }, 0.05, 0.65);
  }
}
function panInto(L, R, mono, pan, gain = 1) { // pan 0 = left, 0.5 = centre, 1 = right
  const gl = Math.cos(pan * Math.PI / 2) * gain, gr = Math.sin(pan * Math.PI / 2) * gain;
  for (let i = 0; i < mono.length; i++) { L[i] += mono[i] * gl; R[i] += mono[i] * gr; }
}
function makeSongCase(name, key, vocalOct, verses, bpm, opts = {}) {
  const spb = 60 / bpm, introBars = opts.introBars == null ? 2 : opts.introBars, interBars = opts.interBars == null ? 2 : opts.interBars;
  // timeline: intro | verse 1 | interlude | verse 2 | outro bar
  const vocal = [];
  let t = 0.5 + introBars * 4 * spb;
  const sections = [];
  verses.forEach((items, vi) => {
    const seq = melodyFromDegrees(key, vocalOct, items);
    const beats = seq.reduce((s, x) => s + x.beats, 0), bars = Math.ceil(beats / 4);
    const { notes } = layout(seq, bpm, t, opts.rubato || 0);
    vocal.push(...notes);
    sections.push([t, t + bars * 4 * spb]);
    t += bars * 4 * spb + (vi + 1 < verses.length ? interBars * 4 * spb : 0);
  });
  const end = t + 4 * spb;
  const n = Math.ceil((end + 1.5) * SR);
  const L = new Float32Array(n), R = new Float32Array(n);
  const tmp = () => new Float32Array(n);
  // vocal (centre) with a little reverb
  const v = tmp(); renderVoice(v, vocal, { seed: 5, vibCents: opts.vibCents || 45, formants: opts.formants || [[850, 120], [1220, 130], [2810, 200]], amp: 0.3 });
  if (opts.reverb) addReverb(v, opts.reverb, 3);
  // harmony: I–V–vi–IV, one chord per bar, from 0.5 s to end
  const root = KEY_ROOT[key] - 12, prog = [[0, 4, 7], [7, 11, 14], [9, 12, 16], [5, 9, 12]];
  const pianoL = [], pianoR = [], pad = [], bass = [];
  for (let bar = 0; 0.5 + bar * 4 * spb < end - 0.1; bar++) {
    const ch = prog[bar % 4], b0 = 0.5 + bar * 4 * spb;
    for (const b of [0, 1, 2, 3]) {
      // piano: left hand mid register (left-ish), right hand ABOVE the voice range (right-ish)
      for (const iv of ch) pianoL.push({ on: b0 + b * spb, off: b0 + (b + 1) * spb, midi: root + 12 + iv, vel: 0.05 });
      for (const iv of ch) pianoR.push({ on: b0 + b * spb + 0.25 * spb, off: b0 + (b + 1) * spb, midi: root + 24 + iv + (opts.highPiano ? 12 : 0), vel: 0.035 * (opts.pianoGain || 1) });
    }
    for (const iv of ch) pad.push({ on: b0, off: b0 + 4 * spb, midi: root + 12 + iv + 12, vel: 1 });
    bass.push({ on: b0, off: b0 + 2 * spb, midi: root - 12 + ch[0] }, { on: b0 + 2 * spb, off: b0 + 4 * spb, midi: root - 12 + ch[0] + (bar % 2 ? 7 : 0) });
  }
  const pl = tmp(); renderPiano(pl, pianoL, { seed: 7, maxRing: 1.5 }); panInto(L, R, pl, 0.3);
  const pr = tmp(); renderPiano(pr, pianoR, { seed: 8, maxRing: 1.5 }); panInto(L, R, pr, 0.72);
  const sl = tmp(), sr2 = tmp();
  renderStrings(sl, pad.filter((_, i) => i % 3 !== 2), { amp: 0.018 * (opts.padGain || 1) }); renderStrings(sr2, pad.filter((_, i) => i % 3 !== 0), { amp: 0.018 * (opts.padGain || 1) });
  panInto(L, R, sl, 0.12); panInto(L, R, sr2, 0.88);
  const bs = tmp(); renderBass(bs, bass, {}); panInto(L, R, bs, 0.5);
  // instrumental lead in the intro and interlude (violin-like, slightly off centre): NOT part of the reference
  const lead = [];
  const leadItems = [[5, 1, 1], [3, 1, 1], [2, 1, 2], [1, 1, 1], [2, 1, 1], [3, 1, 2]];
  const addLead = (t0, bars) => { const seq = melodyFromDegrees(key, vocalOct, leadItems); let tt = t0; for (let rep = 0; rep < bars / 2; rep++) for (const s of seq) { lead.push({ on: tt, off: tt + s.beats * spb, midi: s.midi }); tt += s.beats * spb; } };
  if (introBars) addLead(0.5, introBars);
  if (interBars && sections.length > 1) addLead(sections[0][1], interBars);
  const ld = tmp(); renderStrings(ld, lead, { amp: 0.07 * (opts.leadGain || 1), attack: 0.06, vibCents: 25 }); panInto(L, R, ld, opts.leadPan == null ? 0.38 : opts.leadPan);
  if (opts.drums !== false) renderDrums(L, R, bpm, 0.5, end, 11);
  // mix the vocal in at a fixed vocal-to-accompaniment level while singing (real pop mixes measure about -3 dB)
  let ev = 0, ea = 0;
  for (const [a, b] of sections) for (let i = Math.round(a * SR); i < Math.min(n, Math.round(b * SR)); i++) { ev += v[i] * v[i]; ea += (L[i] * L[i] + R[i] * R[i]) / 2; }
  const vocalToAccDb = opts.vocalDb == null ? -3 : opts.vocalDb;
  panInto(L, R, v, 0.5, Math.SQRT2 * Math.sqrt(ea / (ev || 1e-12)) * Math.pow(10, vocalToAccDb / 20));
  if (opts.mono) { for (let i = 0; i < n; i++) { const m = (L[i] + R[i]) / 2; L[i] = m; R[i] = m; } }
  let m = 0; for (let i = 0; i < n; i++) m = Math.max(m, Math.abs(L[i]), Math.abs(R[i]));
  for (let i = 0; i < n; i++) { L[i] *= 0.85 / m; R[i] *= 0.85 / m; }
  return { name, sampleRate: SR, samples: opts.mono ? L : [L, R], mode: 'song_accompaniment', vocalToAccDb, ref: { notes: vocal, bpm, key, barOrigin: opts.rubato ? null : 0.5, timeSig: '4/4', approx: false } };
}
function buildSongCases() {
  return [
    makeSongCase('song_ballad_Bb_76', 'Bb', 0, [MEL_B, MEL_A], 76, { reverb: 0.2 }),
    makeSongCase('song_pop_D_104', 'D', 0, [MEL_A, MEL_B], 104, { highPiano: true, pianoGain: 1.5, formants: [[730, 90], [1090, 110], [2440, 160]] }),
    makeSongCase('song_male_E_92', 'E', -1, [MEL_B, MEL_B], 92, { formants: [[600, 80], [1040, 100], [2250, 150]], vibCents: 35, padGain: 1.5 }),
    makeSongCase('song_mono_F_88', 'F', 0, [MEL_A, MEL_B], 88, { mono: true, reverb: 0.15 }),
    makeSongCase('song_quietvox_E_96', 'E', 0, [MEL_B, MEL_A], 96, { vocalDb: -7, leadGain: 1.4, leadPan: 0.5 }),
  ];
}

// ---------------------------------------------------------------- meter / tempo-octave cases (v8)
// 3/4 and 6/8 pieces (waltz accompaniment, compound "row your boat"), a 3/4 tune with a pickup
// beat, and a slow 4/4 band ballad written in 8ths/16ths at 64 BPM (the classic ×2 tempo trap).
// ref.timeSig is the printed meter; ref.pickup = beats before the first downbeat.
const MEL_WALTZ = [[1,0,2],[3,0,1],[5,0,2],[3,0,1],[4,0,1],[3,0,1],[2,0,1],[1,0,3],
                   [5,0,2],[6,0,1],[5,0,2],[3,0,1],[2,0,1],[3,0,1],[4,0,1],[3,0,3],
                   [6,0,2],[5,0,1],[4,0,2],[2,0,1],[5,0,1],[4,0,1],[3,0,1],[2,0,3],
                   [1,0,1],[2,0,1],[3,0,1],[5,0,2],[1,1,1],[7,0,1],[6,0,1],[2,0,1],[1,0,3]];
// happy-birthday-like 3/4 line with a one-beat pickup (5 5 | 6 5 1' | 7 - 5 5 | ...)
const MEL_PICKUP = [[5,-1,0.75],[5,-1,0.25],[6,-1,1],[5,-1,1],[1,0,1],[7,-1,2],[5,-1,0.75],[5,-1,0.25],
                    [6,-1,1],[5,-1,1],[2,0,1],[1,0,2],[5,-1,0.75],[5,-1,0.25],[5,0,1],[3,0,1],[1,0,1],
                    [7,-1,1],[6,-1,2],[4,0,0.75],[4,0,0.25],[3,0,1],[1,0,1],[2,0,1],[1,0,2]];
// 6/8 in quarter-note beats (eighth = 0.5): row, row, row your boat
const MEL_68 = [[1,0,1.5],[1,0,1.5],[1,0,1],[2,0,0.5],[3,0,1.5],[3,0,1],[2,0,0.5],[3,0,1],[4,0,0.5],[5,0,3],
                [1,1,0.5],[1,1,0.5],[1,1,0.5],[5,0,0.5],[5,0,0.5],[5,0,0.5],[3,0,0.5],[3,0,0.5],[3,0,0.5],[1,0,0.5],[1,0,0.5],[1,0,0.5],
                [5,0,1],[4,0,0.5],[3,0,1],[2,0,0.5],[1,0,3]];
// slow ballad in 16ths/8ths (4/4, 64 BPM)
const MEL_SLOW = [[3,0,0.5],[5,0,0.25],[6,0,0.25],[1,1,0.75],[6,0,0.25],[5,0,0.5],[3,0,0.5],[2,0,1],
                  [3,0,0.25],[2,0,0.25],[1,0,0.5],[2,0,0.5],[3,0,0.5],[5,0,1.5],[0,0,0.5],
                  [6,0,0.5],[5,0,0.25],[6,0,0.25],[1,1,0.5],[2,1,0.5],[3,1,0.75],[2,1,0.25],[1,1,0.5],[6,0,0.5],
                  [5,0,0.5],[3,0,0.25],[5,0,0.25],[6,0,0.5],[1,1,0.5],[2,1,2]];

function meterAccomp(key, bpm, lead, totalBeats, meter, seed, velScale = 1) {
  // waltz (3/4): bass on 1, chord on 2 and 3. 6/8: bass on eighth 1 and 4, chord on the other eighths
  const root = KEY_ROOT[key] - 12, prog = [[0, 4, 7], [7, 11, 14], [9, 12, 16], [5, 9, 12]];
  const spb = 60 / bpm, notes = [], r = rng(seed);
  const barBeats = meter === '6/8' ? 3 : 3;
  const slots = meter === '6/8' ? [[0, 'b'], [0.5, 'c'], [1, 'c'], [1.5, 'b'], [2, 'c'], [2.5, 'c']] : [[0, 'b'], [1, 'c'], [2, 'c']];
  const len = meter === '6/8' ? 0.5 : 1;
  for (let bar = 0; bar * barBeats < totalBeats; bar++) {
    const ch = prog[bar % 4], t0 = lead + bar * barBeats * spb;
    for (const [b, kind] of slots) {
      if (kind === 'b') notes.push({ on: t0 + b * spb, off: t0 + (b + len * (meter === '6/8' ? 3 : 1)) * spb, midi: root + ch[0] - 12, vel: velScale * 0.13 });
      else for (const iv of ch) notes.push({ on: t0 + b * spb + 0.004 * r(), off: t0 + (b + len) * spb, midi: root + iv, vel: velScale * 0.05 });
    }
  }
  return notes;
}
function makeMeterCase(name, key, baseOct, items, bpm, render, timeSig, opts = {}) {
  const c = makeCase(name, key, baseOct, items, bpm, render, Object.assign({}, opts, { accomp: null, timeSig }));
  if (opts.meterAccomp) {
    const lead = opts.lead == null ? 0.6 : opts.lead;
    const pick = opts.pickup || 0, spb = 60 / bpm;
    const total = items.reduce((s, x) => s + x[2], 0);
    const acc = meterAccomp(key, bpm, lead + pick * spb, total - pick, timeSig, 99, opts.accVel || 1);
    const buf = new Float32Array(c.samples.length);
    renderPiano(buf, acc, { seed: 5 });
    let m = 0; for (let i = 0; i < buf.length; i++) { c.samples[i] += buf[i] * 0.8; m = Math.max(m, Math.abs(c.samples[i])); }
    for (let i = 0; i < buf.length; i++) c.samples[i] *= 0.8 / m;
  }
  c.ref.timeSig = timeSig; c.ref.pickup = opts.pickup || 0;
  return c;
}
function buildMeterCases() {
  return [
    makeMeterCase('m_waltz_piano_C_132', 'C', 0, MEL_WALTZ, 132, renderPiano, '3/4', { mode: 'instrument', vel: 0.3, meterAccomp: true }),
    makeMeterCase('m_waltz_voice_G_100', 'G', 0, MEL_WALTZ, 100, renderVoice, '3/4', { mode: 'vocal', vibCents: 40 }),
    makeMeterCase('m_pickup_voice_F_96', 'F', 0, MEL_PICKUP, 96, renderVoice, '3/4', { mode: 'vocal', vibCents: 40, pickup: 1 }),
    makeMeterCase('m_68_piano_D_120', 'D', 0, MEL_68, 120, renderPiano, '6/8', { mode: 'instrument', vel: 0.3, meterAccomp: true }),
    makeMeterCase('m_68_voice_A_108', 'A', 0, MEL_68.concat(MEL_68), 108, renderVoice, '6/8', { mode: 'vocal', vibCents: 40 }),
    Object.assign(makeSongCase('m_slow_ballad_A_64', 'A', 0, [MEL_SLOW, MEL_SLOW], 64, { reverb: 0.15 }), {}),
  ].map((c) => { if (c.ref.pickup == null) c.ref.pickup = 0; return c; });
}

function writeWav(path, samples, sr) {
  const fs = require('fs');
  const n = samples.length; const b = Buffer.alloc(44 + n * 2);
  b.write('RIFF', 0); b.writeUInt32LE(36 + n * 2, 4); b.write('WAVE', 8); b.write('fmt ', 12);
  b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(sr, 24);
  b.writeUInt32LE(sr * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++) b.writeInt16LE(Math.max(-32768, Math.min(32767, Math.round(samples[i] * 32767))), 44 + i * 2);
  fs.writeFileSync(path, b);
}

module.exports = { buildCases, buildSongCases, buildMeterCases, writeWav, SR, KEY_ROOT };

if (require.main === module) {
  // node tools/audio_synth.js <outdir>   → writes each case as WAV + ref JSON (for listening/debugging)
  const out = process.argv[2] || '.';
  const fs = require('fs');
  for (const c of [...buildCases(), ...buildSongCases()]) {
    if (Array.isArray(c.samples)) { writeWav(`${out}/${c.name}.L.wav`, c.samples[0], c.sampleRate); writeWav(`${out}/${c.name}.R.wav`, c.samples[1], c.sampleRate); fs.writeFileSync(`${out}/${c.name}.ref.json`, JSON.stringify(c.ref, null, 1)); console.log(c.name, 'stereo'); continue; }
    writeWav(`${out}/${c.name}.wav`, c.samples, c.sampleRate);
    fs.writeFileSync(`${out}/${c.name}.ref.json`, JSON.stringify(c.ref, null, 1));
    console.log(c.name, (c.samples.length / c.sampleRate).toFixed(1) + 's', c.ref.notes.length, 'notes');
  }
}
