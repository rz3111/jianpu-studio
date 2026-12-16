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
  return { name, sampleRate: SR, samples: buf, mode: opts.mode || 'vocal', ref: { notes, bpm, key, lead, approx: false } };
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

function writeWav(path, samples, sr) {
  const fs = require('fs');
  const n = samples.length; const b = Buffer.alloc(44 + n * 2);
  b.write('RIFF', 0); b.writeUInt32LE(36 + n * 2, 4); b.write('WAVE', 8); b.write('fmt ', 12);
  b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(sr, 24);
  b.writeUInt32LE(sr * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++) b.writeInt16LE(Math.max(-32768, Math.min(32767, Math.round(samples[i] * 32767))), 44 + i * 2);
  fs.writeFileSync(path, b);
}

module.exports = { buildCases, writeWav, SR, KEY_ROOT };

if (require.main === module) {
  // node tools/audio_synth.js <outdir>   → writes each case as WAV + ref JSON (for listening/debugging)
  const out = process.argv[2] || '.';
  const fs = require('fs');
  for (const c of buildCases()) {
    writeWav(`${out}/${c.name}.wav`, c.samples, c.sampleRate);
    fs.writeFileSync(`${out}/${c.name}.ref.json`, JSON.stringify(c.ref, null, 1));
    console.log(c.name, (c.samples.length / c.sampleRate).toFixed(1) + 's', c.ref.notes.length, 'notes');
  }
}
