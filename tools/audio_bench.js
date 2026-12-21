#!/usr/bin/env node
// Headless audio → jianpu benchmark for Jianpu Studio.
//
// Runs the app's real transcription entry point (runAudioTranscription and
// every helper it calls) extracted from index.html inside a node vm with a
// minimal DOM/AudioBuffer mock, exactly as the browser does after a file
// upload (key = AUTO, auto tempo on). Scores the notes it leaves in
// STATE.notes against ground truth.
//
// Usage:
//   node tools/audio_bench.js                         # all synthetic cases (tools/audio_synth.js)
//   node tools/audio_bench.js --case piano            # only cases whose name contains "piano"
//   node tools/audio_bench.js --meter                 # v8 meter / tempo-octave cases (3/4, 6/8, pickup, 64-BPM ballad)
//   node tools/audio_bench.js --songs                 # stereo band-song cases (vocal + accompaniment), --all = both suites
//   node tools/audio_bench.js --audio song.mp3 --ref song.ref.json [--mode instrument]
//   高精度模式 offline: --sep stem.wav (with --audio) or --sepdir dir (synthetic songs: dir/<case>.splvoc.wav);
//            stems come from tools/spleeter_stem.py (same Spleeter ONNX model + mask as the browser)
//   options: --html other.html  --json out.json  --quiet  --stereo (decode real audio as 2 channels, like the browser)
//            --mode auto|vocal|instrument   (synthetic cases: override each case's source mode)
//   Real-piano cases: set JIANPU_PIANO_SAMPLES to a folder of Salamander Grand Piano mp3s
//   (C/Ds/Fs/A per octave, e.g. curl https://tonejs.github.io/audio/salamander/A4.mp3); otherwise skipped.
//
// Real recordings are decoded with ffmpeg (44.1 kHz mono float). Reference JSON:
//   { "notes": [{ "on": sec, "off": sec, "midi": 60, "beats": 1 }...], "bpm": 92, "key": "G", "approx": true }
// (tools/audio_ref_melody.py makes an APPROXIMATE one with basic-pitch.)
// Copyrighted audio and anything derived from it must stay out of the repo.
//
// Metrics (mir_eval-style, one-to-one matching):
//   F1 / P / R    note onset within ±50 ms AND exact MIDI pitch
//   F1pc          onset ±50 ms AND same pitch class (octave ignored)
//   octErr        of onset-matched pairs, share that is the right pitch class in the wrong octave
//   melAcc        frame-level (10 ms) raw pitch accuracy: share of reference-voiced frames where
//                 the transcription sounds the exact same semitone
//   onsetF1       onset-only F1 (±50 ms)
//   tempo         estimated BPM (✓ = within 4 % of truth, or ×2 / ×½)
//   key           detected 1=X (✓ = same tonic as the reference key signature)
//   durAcc        of pitch+onset matched notes, share whose jianpu duration in beats is right
//                 (after scaling for a ×2/×½ tempo octave)
//   seqAcc        1 − edit distance of the (pitch, beats) note sequence / reference length – the
//                 closest single number to "how much of the printed jianpu is right"

'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { execFileSync } = require('child_process');

const KEY_PC = { C: 0, 'C#': 1, Db: 1, D: 2, Eb: 3, 'D#': 3, E: 4, F: 5, 'F#': 6, Gb: 6, G: 7, Ab: 8, 'G#': 8, A: 9, Bb: 10, 'A#': 10, B: 11 };

// ------------------------------------------------------------ code extraction
function sliceBalanced(src, startIdx) {
  // from startIdx (at a "function"/"const" keyword) to the matching closing brace
  let i = src.indexOf('{', startIdx), depth = 0;
  let inStr = null, inLineC = false, inBlockC = false, inRe = false;
  for (; i < src.length; i++) {
    const c = src[i], n = src[i + 1];
    if (inLineC) { if (c === '\n') inLineC = false; continue; }
    if (inBlockC) { if (c === '*' && n === '/') { inBlockC = false; i++; } continue; }
    if (inStr) { if (c === '\\') { i++; continue; } if (c === inStr) inStr = null; continue; }
    if (c === '/' && n === '/') { inLineC = true; i++; continue; }
    if (c === '/' && n === '*') { inBlockC = true; i++; continue; }
    if (c === '"' || c === "'" || c === '`') { inStr = c; continue; }
    if (c === '{') depth++;
    else if (c === '}') { depth--; if (depth === 0) { let e = i + 1; if (src[e] === ';') e++; return src.slice(startIdx, e); } }
  }
  throw new Error('unbalanced braces from ' + startIdx);
}
function grab(html, re) {
  const m = re.exec(html);
  if (!m) return null;
  return sliceBalanced(html, m.index);
}

function extractAudioSource(html) {
  // The audio engine lives between the YIN detector and the mono-preview helpers.
  const start = html.search(/\n\s*(\/\* AUDIO-ENGINE-BEGIN \*\/|function detectPitchYINCandidates)/);
  const end = html.indexOf('function stopExtractedMonoPreview');
  if (start < 0 || end < 0) throw new Error('Could not locate audio functions in HTML');
  const parts = [html.slice(start, end)];
  for (const name of ['KEY_BASE_MIDI', 'MAJOR_PROFILE', 'SEMITONE_TO_JIANPU']) {
    const arr = new RegExp('const\\s+' + name + '\\s*=\\s*\\[[^\\]]*\\];').exec(html);
    if (arr) { parts.push(arr[0].replace(/^const/, 'var')); continue; }
    const s = grab(html, new RegExp('const\\s+' + name + '\\s*=\\s*\\{'));
    if (s) parts.push(s.replace(/^const/, 'var'));
  }
  if (!/function detectBestKey/.test(parts[0])) parts.push(grab(html, /function detectBestKey\s*\(/));
  return parts.join('\n');
}

// ------------------------------------------------------------ runner
async function transcribe(html, samples, sampleRate, mode, sepVocals = null) {
  const src = extractAudioSource(html);
  const els = {};
  const el = (id) => (els[id] = els[id] || { id, value: '', textContent: '', innerHTML: '', classList: { add() {}, remove() {}, toggle() {} }, style: {} });
  el('selectAudioSourceMode').value = mode || 'vocal';
  el('selectKey').value = 'AUTO';
  el('selectOnsetSens').value = 'medium';
  el('selectScaleMode').value = 'major';
  el('selectTimeSig').value = '4/4';
  // 高精度模式 offline: a pre-separated Spleeter vocal stem (tools/spleeter_stem.py) replaces the
  // in-browser ONNX separation; everything after it is the app's own code
  if (sepVocals) el('chkAudioHiAcc').checked = true;
  const STATE = { bpm: 108, quantGrid: 0.5, scaleMode: 'major', key: 'C', timeSig: '4/4', analysisRunId: 0, notes: [] };
  // samples: Float32Array (mono) or [left, right] (stereo, as the browser's AudioBuffer delivers it)
  const chans = Array.isArray(samples) ? samples : [samples];
  STATE.currentAudioBuffer = {
    sampleRate, numberOfChannels: chans.length, length: chans[0].length, duration: chans[0].length / sampleRate,
    getChannelData: (c) => chans[c || 0],
  };
  const sandbox = {
    console, Math, Array, Float32Array, Float64Array, Int32Array, Uint8Array, Int16Array, Uint16Array, Number, Object, JSON, Set, Map, Infinity, NaN, isFinite, isNaN, parseInt, parseFloat, Promise, Date,
    setTimeout: (f) => setImmediate(f),
    STATE,
    document: { getElementById: (id) => el(id), querySelector: () => null, querySelectorAll: () => [] },
    window: {},
    showToast: () => {},
    onBpmInput: (v) => { STATE.bpm = parseInt(v, 10); },
    drawPitchContourCanvas: () => {}, updateHeaderLabels: () => {}, renderJianpuScore: () => {}, syncRawTextFromNotes: () => {},
    drawWaveform: () => {},
    beginForeignTabWorkspace: () => null, endForeignTabWorkspace: () => {},
  };
  vm.createContext(sandbox);
  sandbox.__SEP = sepVocals;
  vm.runInContext(src + '\n;if (globalThis.__SEP) runHiAccSeparation = async () => globalThis.__SEP;\nglobalThis.__run = () => runAudioTranscription(true);', sandbox);
  const t0 = Date.now();
  await sandbox.__run();
  const ms = Date.now() - t0;
  return { notes: STATE.notes || [], bpm: STATE.bpm, key: STATE.key, timeSig: STATE.timeSig, separated: !!(STATE.extractedMonoAudio && STATE.extractedMonoAudio.separated), ms, mode: STATE.extractedMonoAudio ? STATE.extractedMonoAudio.mode : null, dualMono: !!STATE.audioDualMono, hiAccSuggested: !!STATE.hiAccSuggested };
}

function loadStem(file) {
  // stereo stem → mono average at 44.1 kHz, the same shape aeSeparateVocalsSpleeter returns
  const [l, r] = decodeWithFfmpeg(file, 44100, true);
  return { samples: Float32Array.from(l, (v, i) => (v + r[i]) * 0.5), sampleRate: 44100 };
}

function decodeWithFfmpeg(file, sr = 44100, stereo = false) {
  // stereo=true returns [left, right] like AudioBuffer.getChannelData(0/1) (mono files are duplicated)
  const buf = execFileSync('ffmpeg', ['-v', 'error', '-i', file, '-ac', stereo ? '2' : '1', '-ar', String(sr), '-f', 'f32le', '-'], { maxBuffer: 1 << 30 });
  const all = new Float32Array(buf.buffer, buf.byteOffset, buf.length / 4);
  if (!stereo) return all.slice();
  const n = all.length >> 1, L = new Float32Array(n), R = new Float32Array(n);
  for (let i = 0; i < n; i++) { L[i] = all[2 * i]; R[i] = all[2 * i + 1]; }
  return [L, R];
}

// ------------------------------------------------------------ metrics
function matchNotes(est, ref, tol, pitchEq) {
  // greedy one-to-one by onset distance (sufficient for monophonic lines)
  const pairs = [];
  const cand = [];
  for (let i = 0; i < est.length; i++) for (let j = 0; j < ref.length; j++) {
    const d = Math.abs(est[i].on - ref[j].on);
    if (d <= tol && (!pitchEq || pitchEq(est[i].midi, ref[j].midi))) cand.push([d, i, j]);
  }
  cand.sort((a, b) => a[0] - b[0]);
  const ue = new Set(), ur = new Set();
  for (const [, i, j] of cand) { if (ue.has(i) || ur.has(j)) continue; ue.add(i); ur.add(j); pairs.push([i, j]); }
  return pairs;
}
const prf = (m, ne, nr) => { const p = ne ? m / ne : 0, r = nr ? m / nr : 0; return { p, r, f: p + r ? 2 * p * r / (p + r) : 0 }; };

function editDistance(a, b, eq) {
  const D = Array.from({ length: a.length + 1 }, (_, i) => { const r = new Int32Array(b.length + 1); r[0] = i; return r; });
  for (let j = 0; j <= b.length; j++) D[0][j] = j;
  for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++)
    D[i][j] = Math.min(D[i - 1][j] + 1, D[i][j - 1] + 1, D[i - 1][j - 1] + (eq(a[i - 1], b[j - 1]) ? 0 : 1));
  return D[a.length][b.length];
}

function score(out, ref) {
  const est = out.notes.filter((n) => !n.isRest && n.midi > 0).map((n) => ({ on: n.startTime, off: n.endTime, midi: n.midi, beats: n.duration }));
  const R = ref.notes;
  const tol = 0.05;
  const exact = matchNotes(est, R, tol, (a, b) => a === b);
  const pc = matchNotes(est, R, tol, (a, b) => ((a - b) % 12 + 12) % 12 === 0);
  const ons = matchNotes(est, R, tol, null);
  const octPairs = ons.filter(([i, j]) => est[i].midi !== R[j].midi && ((est[i].midi - R[j].midi) % 12 + 12) % 12 === 0).length;

  // frame-level melody accuracy
  const step = 0.01;
  const tEnd = Math.max(...R.map((n) => n.off), ...est.map((n) => n.off), 0);
  const frameOf = (notes) => {
    const a = new Int16Array(Math.ceil(tEnd / step) + 2);
    for (const n of notes) for (let k = Math.round(n.on / step); k < Math.round(n.off / step); k++) a[k] = n.midi;
    return a;
  };
  const fr = frameOf(R), fe = frameOf(est);
  let voiced = 0, hit = 0;
  for (let k = 0; k < fr.length; k++) if (fr[k] > 0) { voiced++; if (fe[k] === fr[k]) hit++; }

  // tempo & key & durations
  const bpmTrue = ref.bpm;
  let tempoOk = null, factor = 1;
  if (bpmTrue) {
    for (const f of [1, 2, 0.5]) if (Math.abs(out.bpm / (bpmTrue * f) - 1) <= 0.04) { tempoOk = true; factor = f; }
    if (tempoOk === null) tempoOk = false;
  }
  const meterOk = ref.timeSig ? out.timeSig === ref.timeSig : null;
  const keyOk = ref.key ? KEY_PC[out.key] === KEY_PC[ref.key] : null;
  let durAcc = null, seqAcc = null;
  if (R.length && R[0].beats != null) {
    const good = exact.filter(([i, j]) => Math.abs(est[i].beats - R[j].beats * factor) < 1e-6).length;
    durAcc = exact.length ? good / exact.length : 0;
    const ed = editDistance(est, R, (e, r) => e.midi === r.midi && Math.abs(e.beats - r.beats * factor) < 1e-6);
    seqAcc = Math.max(0, 1 - ed / R.length);
  }
  // bar placement (v8): of pitch+onset matched notes, share whose position inside the bar (from the jianpu's
  // own durations, i.e. where the printed barlines put it) equals the reference position. Needs ref.barOrigin
  // (time of a downbeat) and a steady tempo; a wrong meter counts as wrong.
  let barAcc = null;
  if (ref.barOrigin != null && ref.timeSig && bpmTrue && exact.length) {
    const cap = (ts) => { const [a, b] = ts.split('/').map(Number); return a * 4 / b; };
    const all = out.notes.filter((n) => n.isRest || n.midi > 0);
    const posOf = new Map(); let acc = 0, k = 0;
    for (const n of all) { if (!n.isRest) posOf.set(k++, acc); acc += n.duration; }
    const capE = cap(out.timeSig || '4/4'), capR = cap(ref.timeSig) * factor, spbR = 60 / bpmTrue;
    const md = (a, m) => ((a % m) + m) % m;
    let good = 0;
    for (const [i, j] of exact) {
      if (Math.abs(capE - capR) > 1e-6) continue;
      const pe = md(posOf.get(i), capE), pr = md((R[j].on - ref.barOrigin) / spbR * factor, capR);
      const d = Math.abs(pe - pr); if (Math.min(d, capE - d) < 0.13) good++;
    }
    barAcc = good / exact.length;
  }
  return {
    barAcc,
    nEst: est.length, nRef: R.length,
    ...Object.fromEntries(Object.entries(prf(exact.length, est.length, R.length)).map(([k, v]) => [k.toUpperCase(), v])),
    F1pc: prf(pc.length, est.length, R.length).f,
    octErr: ons.length ? octPairs / ons.length : 0,
    melAcc: voiced ? hit / voiced : 0,
    onsetF1: prf(ons.length, est.length, R.length).f,
    bpm: out.bpm, bpmTrue, tempoOk, timeSig: out.timeSig, timeSigTrue: ref.timeSig, meterOk, key: out.key, keyTrue: ref.key, keyOk, durAcc, seqAcc, ms: out.ms,
  };
}

// ------------------------------------------------------------ main
async function main() {
  const args = process.argv.slice(2);
  const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
  const htmlPath = opt('html', path.join(__dirname, '..', 'index.html'));
  const html = fs.readFileSync(htmlPath, 'utf8');
  const quiet = args.includes('--quiet');
  const cases = [];
  if (opt('audio')) {
    const ref = JSON.parse(fs.readFileSync(opt('ref'), 'utf8'));
    cases.push({ name: path.basename(opt('audio')).replace(/\.[^.]+$/, '') + (ref.approx ? ' (approx ref)' : ''), sampleRate: 44100, samples: decodeWithFfmpeg(opt('audio'), 44100, args.includes('--stereo')), mode: opt('mode', 'instrument'), ref, sep: opt('sep') ? loadStem(opt('sep')) : null });
  } else {
    const { buildCases, buildSongCases, buildMeterCases } = require('./audio_synth');
    const filt = opt('case', '');
    const suite = args.includes('--songs') ? buildSongCases() : args.includes('--meter') ? buildMeterCases() : args.includes('--all') ? [...buildCases(), ...buildSongCases(), ...buildMeterCases()] : buildCases();
    for (const c of suite) if (c.name.includes(filt)) {
      if (opt('sepdir')) { const f = path.join(opt('sepdir'), c.name + '.splvoc.wav'); if (!fs.existsSync(f)) { console.log(`(no stem ${f}, skipped)`); continue; } c.sep = loadStem(f); }
      cases.push(c);
    }
  }
  const rows = [];
  for (const c of cases) {
    const out = await transcribe(html, c.samples, c.sampleRate, opt('mode') && !opt('audio') ? opt('mode') : c.mode, c.sep);
    const s = score(out, c.ref);
    const secs = (Array.isArray(c.samples) ? c.samples[0] : c.samples).length / c.sampleRate;
    rows.push({ name: c.name, mode: c.mode, usedMode: out.mode, secs, ...s });
    if (!quiet) {
      const pct = (x) => (x == null ? '  – ' : (100 * x).toFixed(0).padStart(3) + '%');
      console.log(`${c.name.padEnd(26)} F1 ${pct(s.F)} (P ${pct(s.P)} R ${pct(s.R)})  F1pc ${pct(s.F1pc)}  oct ${pct(s.octErr)}  mel ${pct(s.melAcc)}  onsetF1 ${pct(s.onsetF1)}  ` +
        `bpm ${String(s.bpm).padStart(3)}${s.tempoOk == null ? '' : s.tempoOk ? '✓' : '✗'}(${s.bpmTrue})  key ${s.key}${s.keyOk == null ? '' : s.keyOk ? '✓' : '✗'}  dur ${pct(s.durAcc)}  seq ${pct(s.seqAcc)}  ` +
        `${s.barAcc == null ? '' : 'bar ' + pct(s.barAcc) + '  '}${s.meterOk == null ? '' : 'meter ' + s.timeSig + (s.meterOk ? '✓' : '✗(' + s.timeSigTrue + ')') + '  '}${s.nEst}/${s.nRef} notes  ${(s.ms / secs).toFixed(0)}ms/s  [${out.mode}]`);
    }
  }
  if (rows.length > 1 && !quiet) {
    const avg = (k) => rows.reduce((a, r) => a + (r[k] || 0), 0) / rows.length;
    console.log(`${'MEAN'.padEnd(26)} F1 ${(100 * avg('F')).toFixed(1)}%  F1pc ${(100 * avg('F1pc')).toFixed(1)}%  oct ${(100 * avg('octErr')).toFixed(1)}%  mel ${(100 * avg('melAcc')).toFixed(1)}%  onsetF1 ${(100 * avg('onsetF1')).toFixed(1)}%  ` +
      `tempo ${rows.filter((r) => r.tempoOk).length}/${rows.length}  exactTempo ${rows.filter((r) => r.bpmTrue && Math.abs(r.bpm / r.bpmTrue - 1) <= 0.04).length}/${rows.length}  meter ${rows.filter((r) => r.meterOk).length}/${rows.filter((r) => r.meterOk != null).length}  key ${rows.filter((r) => r.keyOk).length}/${rows.length}  dur ${(100 * avg('durAcc')).toFixed(1)}%  seq ${(100 * avg('seqAcc')).toFixed(1)}%` +
      (rows.some((r) => r.barAcc != null) ? `  bar ${(100 * rows.filter((r) => r.barAcc != null).reduce((a, r) => a + r.barAcc, 0) / rows.filter((r) => r.barAcc != null).length).toFixed(1)}%` : ''));
  }
  if (opt('json')) fs.writeFileSync(opt('json'), JSON.stringify(rows, null, 1));
  return rows;
}

if (require.main === module) main().catch((e) => { console.error(e); process.exit(1); });
module.exports = { transcribe, score, extractAudioSource, decodeWithFfmpeg, loadStem, _sliceBalanced: sliceBalanced };
