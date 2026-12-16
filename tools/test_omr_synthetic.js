#!/usr/bin/env node
// Synthetic OMR regression tests: draws small scores with node-canvas (staff, clef,
// key signature, noteheads, stems, beams, accidentals, dots, ledger lines) and checks
// that the real processSheetImage() from index.html reads them back.
//   npm i canvas   (outside the repo is fine; set NODE_PATH)
//   node tools/test_omr_synthetic.js
const assert = require('assert');
const path = require('path');
const fs = require('fs');
const { runOmrOnCanvas } = (() => {
  const vm = require('vm');
  let canvasLib;
  try { canvasLib = require('canvas'); } catch (e) { console.log('SKIP: node-canvas not installed (npm i canvas)'); process.exit(0); }
  const html = fs.readFileSync(process.env.OMR_HTML || path.join(__dirname, '..', 'index.html'), 'utf8');
  const src = html.slice(html.indexOf('function bradleyAdaptiveBinarize'), html.indexOf('function switchCenterView'));
  function runOmrOnCanvas(canvas, clefMode = 'auto') {
    const sandbox = {
      console, Math, Uint8Array, Int32Array, Float32Array, Float64Array, Uint8ClampedArray, Array, Number, Object, JSON, Set, Map, Infinity, NaN, isFinite,
      STATE: { key: 'C' }, lastLoadedSheetImg: null,
      KEY_BASE_MIDI: { C: 60, G: 55, D: 62, A: 57, E: 64, F: 65, Bb: 58, Eb: 63 },
      document: {
        createElement: (t) => (t === 'canvas' ? canvasLib.createCanvas(1, 1) : {}),
        getElementById: () => null,
        querySelector: (sel) => (sel.includes('clefType') ? { value: clefMode } : null),
        querySelectorAll: () => [],
      },
      showToast: () => {}, switchInputTab: () => {}, switchCenterView: () => {}, renderOmrCanvas: () => {}, updateOmrToolbarBadge: () => {},
      updateHeaderLabels: () => {}, renderJianpuScore: () => {}, syncRawTextFromNotes: () => {},
    };
    vm.createContext(sandbox);
    vm.runInContext(src + '\n;globalThis.__run = (img) => processSheetImage(img);', sandbox);
    sandbox.__run(canvas);
    return sandbox.STATE;
  }
  return { runOmrOnCanvas, createCanvas: canvasLib.createCanvas };
})();
const { createCanvas } = require('canvas');

// ---------- tiny engraver ----------
const LETTER_SEMI = [0, 2, 4, 5, 7, 9, 11];
function drawScore(spec) {
  const d = spec.d || 14;
  const W = spec.width || 900, H = spec.height || 230;
  const c = createCanvas(W, H);
  const g = c.getContext('2d');
  g.fillStyle = '#fff'; g.fillRect(0, 0, W, H);
  g.fillStyle = '#000'; g.strokeStyle = '#000';
  const top = spec.top || 80, x0 = 30, x1 = W - 20;
  const bottom = top + 4 * d;
  g.lineWidth = Math.max(1, d * 0.1);
  for (let i = 0; i < 5; i++) { g.beginPath(); g.moveTo(x0, top + i * d); g.lineTo(x1, top + i * d); g.stroke(); }
  // clef
  let x = x0 + d * 0.6;
  if (spec.clef === 'bass') {
    g.lineWidth = d * 0.32;
    g.beginPath(); g.arc(x + d * 0.9, top + d * 1.0, d * 0.75, Math.PI * 1.05, Math.PI * 2.35); g.stroke();
    g.beginPath(); g.arc(x + d * 0.3, top + d * 0.95, d * 0.28, 0, Math.PI * 2); g.fill();
    g.beginPath(); g.moveTo(x + d * 1.6, top + d * 1.3); g.quadraticCurveTo(x + d * 1.3, top + d * 2.6, x + d * 0.1, top + d * 3.1); g.stroke();
    g.beginPath(); g.arc(x + d * 2.15, top + d * 0.5, d * 0.14, 0, Math.PI * 2); g.fill();
    g.beginPath(); g.arc(x + d * 2.15, top + d * 1.5, d * 0.14, 0, Math.PI * 2); g.fill();
    x += d * 2.8;
  } else {
    g.lineWidth = d * 0.22;
    g.beginPath(); g.moveTo(x + d * 0.9, top - d * 1.6); g.bezierCurveTo(x + d * 2.0, top - d * 0.6, x - d * 0.2, top + d * 1.4, x + d * 0.4, top + d * 2.8);
    g.bezierCurveTo(x + d * 0.8, top + d * 3.9, x + d * 2.0, top + d * 3.2, x + d * 1.6, top + d * 2.4); g.stroke();
    g.beginPath(); g.moveTo(x + d * 0.9, top - d * 1.6); g.lineTo(x + d * 1.0, bottom + d * 1.4); g.stroke();
    g.beginPath(); g.arc(x + d * 0.7, bottom + d * 1.4, d * 0.3, 0, Math.PI * 2); g.fill();
    x += d * 2.6;
  }
  const clefBottomDia = spec.clef === 'bass' ? 4 + 2 * 7 : 2 + 4 * 7; // G2 / E4 as absolute diatonic (C0 = 0)
  const yOfStep = (step) => bottom - step * d / 2;
  const drawSharp = (cx, cy) => {
    g.lineWidth = Math.max(1, d * 0.1);
    g.beginPath(); g.moveTo(cx - d * 0.18, cy - d * 1.25); g.lineTo(cx - d * 0.18, cy + d * 1.35); g.stroke();
    g.beginPath(); g.moveTo(cx + d * 0.18, cy - d * 1.35); g.lineTo(cx + d * 0.18, cy + d * 1.25); g.stroke();
    g.lineWidth = d * 0.34; // engraved sharps have thick slanted bars (~1/3 staff space)
    g.beginPath(); g.moveTo(cx - d * 0.42, cy - d * 0.3); g.lineTo(cx + d * 0.42, cy - d * 0.5); g.stroke();
    g.beginPath(); g.moveTo(cx - d * 0.42, cy + d * 0.5); g.lineTo(cx + d * 0.42, cy + d * 0.3); g.stroke();
  };
  const drawFlat = (cx, cy) => {
    g.lineWidth = Math.max(1, d * 0.11);
    g.beginPath(); g.moveTo(cx - d * 0.25, cy - d * 1.7); g.lineTo(cx - d * 0.25, cy + d * 0.5); g.stroke();
    g.lineWidth = d * 0.16;
    g.beginPath(); g.moveTo(cx - d * 0.25, cy + d * 0.45); g.bezierCurveTo(cx + d * 0.7, cy - d * 0.1, cx + d * 0.5, cy - d * 0.7, cx - d * 0.25, cy - d * 0.2); g.stroke();
  };
  const drawNatural = (cx, cy) => {
    g.lineWidth = Math.max(1, d * 0.1);
    g.beginPath(); g.moveTo(cx - d * 0.2, cy - d * 1.3); g.lineTo(cx - d * 0.2, cy + d * 0.5); g.stroke();
    g.beginPath(); g.moveTo(cx + d * 0.2, cy - d * 0.5); g.lineTo(cx + d * 0.2, cy + d * 1.3); g.stroke();
    g.lineWidth = d * 0.32;
    g.beginPath(); g.moveTo(cx - d * 0.2, cy - d * 0.35); g.lineTo(cx + d * 0.2, cy - d * 0.5); g.stroke();
    g.beginPath(); g.moveTo(cx - d * 0.2, cy + d * 0.5); g.lineTo(cx + d * 0.2, cy + d * 0.35); g.stroke();
  };
  // key signature
  const sharpSteps = spec.clef === 'bass' ? [6, 3, 7, 4, 1, 5, 2] : [8, 5, 9, 6, 3, 7, 4];
  const flatSteps = spec.clef === 'bass' ? [2, 5, 1, 4, 0, 3, -1] : [4, 7, 3, 6, 2, 5, 1];
  const kf = spec.keyFifths || 0;
  for (let i = 0; i < Math.abs(kf); i++) {
    if (kf > 0) drawSharp(x + d * 0.5, yOfStep(sharpSteps[i]));
    else drawFlat(x + d * 0.5, yOfStep(flatSteps[i]));
    x += d * 1.05;
  }
  x += d * 1.2;
  const expected = [];
  const keyAlter = (letter) => {
    const so = [3, 0, 4, 1, 5, 2, 6], fo = [6, 2, 5, 1, 4, 0, 3];
    if (kf > 0) return so.slice(0, kf).includes(letter) ? 1 : 0;
    if (kf < 0) return fo.slice(0, -kf).includes(letter) ? -1 : 0;
    return 0;
  };
  let measureAlter = {};
  // groups: each item is either a single note or a beamed group
  for (const item of spec.items) {
    if (item.bar) {
      x += d * 0.6; g.lineWidth = Math.max(1, d * 0.12);
      g.beginPath(); g.moveTo(x, top); g.lineTo(x, bottom); g.stroke();
      x += d * 1.4; measureAlter = {}; continue;
    }
    const notes = item.group || [item];
    const heads = [];
    for (const n of notes) {
      if (n.acc) {
        const ay = yOfStep(n.step);
        if (n.acc === 'sharp') drawSharp(x + d * 0.3, ay); else if (n.acc === 'flat') drawFlat(x + d * 0.3, ay); else drawNatural(x + d * 0.3, ay);
        x += d * 1.1;
      }
      const hx = x + d * 0.65, hy = yOfStep(n.step);
      // ledger lines
      g.lineWidth = Math.max(1, d * 0.1);
      for (let ls = -2; ls >= n.step; ls -= 2) { g.beginPath(); g.moveTo(hx - d * 0.95, yOfStep(ls)); g.lineTo(hx + d * 0.95, yOfStep(ls)); g.stroke(); }
      for (let ls = 10; ls <= n.step; ls += 2) { g.beginPath(); g.moveTo(hx - d * 0.95, yOfStep(ls)); g.lineTo(hx + d * 0.95, yOfStep(ls)); g.stroke(); }
      g.save(); g.translate(hx, hy); g.rotate(-0.35); g.beginPath(); g.ellipse(0, 0, d * 0.62, d * 0.44, 0, 0, Math.PI * 2);
      if (n.dur >= 2) { g.lineWidth = d * 0.17; g.stroke(); } else g.fill();
      g.restore();
      if (n.dot) { g.beginPath(); g.arc(hx + d * 1.15, (n.step % 2 === 0) ? hy - d * 0.5 : hy, d * 0.17, 0, Math.PI * 2); g.fill(); }
      heads.push({ hx, hy, n });
      // expected pitch
      const dia = clefBottomDia + n.step;
      const letter = ((dia % 7) + 7) % 7, oct = Math.floor(dia / 7);
      let alter = keyAlter(letter);
      if (n.acc) { alter = n.acc === 'sharp' ? 1 : (n.acc === 'flat' ? -1 : 0); measureAlter[n.step] = alter; }
      else if (measureAlter[n.step] !== undefined) alter = measureAlter[n.step];
      expected.push({ midi: (oct + 1) * 12 + LETTER_SEMI[letter] + alter, dur: n.dur * (n.dot ? 1.5 : 1) });
      x += d * (item.group ? 2.2 : 3.2);
    }
    // stems & beams
    const up = notes.reduce((a, n) => a + n.step, 0) / notes.length < 4;
    g.lineWidth = Math.max(1, d * 0.11);
    if (notes[0].dur === 4) continue;
    const stemX = heads.map(hh => up ? hh.hx + d * 0.55 : hh.hx - d * 0.55);
    if (item.group) {
      const ext = up ? Math.min(...heads.map(hh => hh.hy)) - d * 3.3 : Math.max(...heads.map(hh => hh.hy)) + d * 3.3;
      heads.forEach((hh, i) => { g.beginPath(); g.moveTo(stemX[i], hh.hy); g.lineTo(stemX[i], ext); g.stroke(); });
      const nb = notes[0].dur === 0.5 ? 1 : (notes[0].dur === 0.25 ? 2 : 3);
      for (let b = 0; b < nb; b++) {
        const yy = up ? ext + b * d * 0.75 : ext - b * d * 0.75 - d * 0.5;
        g.fillRect(stemX[0] - 0.5, yy, stemX[stemX.length - 1] - stemX[0] + 1, d * 0.5);
      }
    } else {
      const hh = heads[0];
      const end = up ? hh.hy - d * 3.4 : hh.hy + d * 3.4;
      g.beginPath(); g.moveTo(stemX[0], hh.hy); g.lineTo(stemX[0], end); g.stroke();
      if (notes[0].dur === 0.5) {
        g.lineWidth = d * 0.25; g.beginPath(); g.moveTo(stemX[0], end); g.quadraticCurveTo(stemX[0] + d * 0.9, up ? end + d * 1.2 : end - d * 1.2, stemX[0] + d * 0.7, up ? end + d * 2.2 : end - d * 2.2); g.stroke();
      }
    }
  }
  return { canvas: c, expected };
}

const REPORT = !!process.env.OMR_SYNTH_REPORT; // report mode: score every case instead of stopping at the first failure
const report = [];
function check(name, spec, clefMode = 'auto', expectKey = null) {
  const { canvas, expected } = drawScore(spec);
  if (REPORT) {
    const st = runOmrOnCanvas(canvas, clefMode);
    const got = st.omrData.notes.map(n => ({ midi: n.midi, dur: n.duration }));
    const { align } = require('./omr_bench.js');
    const pa = align(got, expected, (a, b) => a.midi === b.midi);
    let ph = 0, both = 0;
    for (const [i, j] of pa.pairs) if (got[i].midi === expected[j].midi) { ph++; if (Math.abs(got[i].dur - expected[j].dur) < 1e-6) both++; }
    report.push({ name, expected: expected.length, detected: got.length, pitchCorrect: ph, pitchAndDurCorrect: both, key: st.omrData.keySignature ? st.omrData.keySignature.fifths : null, expectKey });
    console.log(`  ${name}: ${ph}/${expected.length} pitch, ${both}/${expected.length} pitch+dur, detected ${got.length}, key ${report[report.length - 1].key} (exp ${expectKey})`);
    return;
  }
  if (process.env.OMR_SYNTH_DUMP) fs.writeFileSync(path.join(process.env.OMR_SYNTH_DUMP, name + '.png'), canvas.toBuffer('image/png'));
  const st = runOmrOnCanvas(canvas, clefMode);
  const got = st.omrData.notes.map(n => ({ midi: n.midi, dur: n.duration }));
  const fmt = (a) => a.map(e => e.midi + '/' + e.dur).join(' ');
  if (expectKey !== null) assert.strictEqual(st.omrData.keySignature.fifths, expectKey, `${name}: key fifths ${st.omrData.keySignature.fifths} != ${expectKey}`);
  assert.strictEqual(got.length, expected.length, `${name}: note count ${got.length} != ${expected.length}\n got ${fmt(got)}\n exp ${fmt(expected)}`);
  got.forEach((e, i) => {
    assert.strictEqual(e.midi, expected[i].midi, `${name}: note ${i} pitch ${e.midi} != ${expected[i].midi}\n got ${fmt(got)}\n exp ${fmt(expected)}`);
    assert.ok(Math.abs(e.dur - expected[i].dur) < 1e-6, `${name}: note ${i} duration ${e.dur} != ${expected[i].dur}\n got ${fmt(got)}\n exp ${fmt(expected)}`);
  });
  console.log(`  ✔ ${name} (${got.length} notes${expectKey !== null ? ', key ' + expectKey : ''})`);
}

console.log('=== Synthetic OMR regression ===');
const q = (step, extra = {}) => ({ step, dur: 1, ...extra });
// 1) C major scale, treble, quarter notes + half note (like the built-in demo)
check('treble-scale-quarters', { clef: 'treble', items: [q(-2), q(-1), q(0), q(1), { bar: 1 }, q(2), q(3), q(4), { step: 5, dur: 2 }] }, 'auto', 0);
// 2) Bass clef, 3 sharps, beamed 16ths like the Bach prelude
const g16 = (steps) => ({ group: steps.map(s => ({ step: s, dur: 0.25 })) });
check('bass-3sharps-16ths', { clef: 'bass', keyFifths: 3, width: 1100, items: [g16([1, 5, 10, 9]), g16([10, 5, 10, 5]), { bar: 1 }, g16([1, 6, 11, 10]), g16([11, 6, 11, 6])] }, 'auto', 3);
// 3) Treble, 2 flats, eighth beams, accidentals carried within the measure, dotted quarter, whole note
const g8 = (steps, acc = {}) => ({ group: steps.map((s, i) => ({ step: s, dur: 0.5, ...(acc[i] ? { acc: acc[i] } : {}) })) });
check('treble-2flats-eighths-accidentals', { clef: 'treble', keyFifths: -2, width: 1100, items: [g8([2, 3, 4, 5]), q(6, { dot: true }), { step: 4, dur: 0.5 }, { bar: 1 }, g8([3, 3, 7, 7], { 0: 'natural', 2: 'sharp' }), q(3), q(7), { bar: 1 }, { step: 0, dur: 4 }] }, 'auto', -2);
// 4) Ledger lines above and below the staff, treble
check('treble-ledger-lines', { clef: 'treble', height: 280, top: 110, items: [q(-4), q(-3), q(-2), q(10), q(11), q(12)] }, 'auto', 0);
// 5) Same 16th passage at low resolution (staff space 9px → auto-upscaled) and high resolution (24px)
check('bass-3sharps-16ths-lowres', { clef: 'bass', keyFifths: 3, d: 9, width: 720, height: 160, top: 55, items: [g16([1, 5, 10, 9]), g16([10, 5, 10, 5]), { bar: 1 }, g16([1, 6, 11, 10]), g16([11, 6, 11, 6])] }, 'auto', 3);
check('treble-2flats-hires', { clef: 'treble', keyFifths: -2, d: 24, width: 1900, height: 400, top: 140, items: [g8([2, 3, 4, 5]), q(6, { dot: true }), { step: 4, dur: 0.5 }, { bar: 1 }, g8([3, 3, 7, 7], { 0: 'natural', 2: 'sharp' }), q(3), q(7)] }, 'auto', -2);
if (REPORT) {
  const tot = report.reduce((a, r) => ({ e: a.e + r.expected, p: a.p + r.pitchCorrect, b: a.b + r.pitchAndDurCorrect, k: a.k + (r.key === r.expectKey ? 1 : 0) }), { e: 0, p: 0, b: 0, k: 0 });
  console.log(`TOTAL pitch ${tot.p}/${tot.e} (${(100 * tot.p / tot.e).toFixed(1)}%), pitch+dur ${tot.b}/${tot.e} (${(100 * tot.b / tot.e).toFixed(1)}%), key ${tot.k}/${report.length}`);
} else console.log('All synthetic OMR tests passed.');
