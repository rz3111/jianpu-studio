#!/usr/bin/env node
// Headless OMR benchmark for Jianpu Studio.
// Runs the real in-browser processSheetImage() pipeline from index.html inside
// node (node-canvas provides the Canvas API) and scores it against a hand-made
// ground truth JSON.
//
// Usage:
//   npm i canvas            (once, anywhere on NODE_PATH)
//   node tools/omr_bench.js <image.png|jpg> <groundtruth.json> [--html index.html] [--json out.json] [--clef auto|bass|treble]
//
// Ground truth format (tools/omr_groundtruth/*.json):
//   { "systems": [ { "notes": [[midi, durationInBeats], ...] }, ... ],
//     "expectedSystems": 9, "expectedNotesPerSystem": 32 }
// Systems listed in "systems" are scored note-by-note (edit-distance alignment);
// all detected systems are also checked against expected counts.
// Copyrighted test images are NOT stored in the repo – pass a local path.

const fs = require('fs');
const path = require('path');
const vm = require('vm');

function loadCanvas() {
  try { return require('canvas'); } catch (e) {
    console.error('This benchmark needs node-canvas: run `npm i canvas` (outside the repo is fine, then set NODE_PATH).');
    process.exit(2);
  }
}

function extractOmrSource(html) {
  const start = html.indexOf('function bradleyAdaptiveBinarize');
  const end = html.indexOf('function switchCenterView');
  if (start < 0 || end < 0) throw new Error('Could not locate OMR functions in HTML');
  return html.slice(start, end);
}

async function runOmr(htmlPath, imgPath, opts = {}) {
  const { createCanvas, loadImage } = loadCanvas();
  const html = fs.readFileSync(htmlPath, 'utf8');
  const src = extractOmrSource(html);
  const img = await loadImage(fs.readFileSync(imgPath));
  const clefMode = opts.clef || 'auto';
  const sandbox = {
    console, Math, Uint8Array, Int32Array, Float32Array, Float64Array, Uint8ClampedArray, Array, Number, Object, JSON, Set, Map, Infinity, NaN, isFinite,
    STATE: { key: 'C' },
    KEY_BASE_MIDI: { C: 60, G: 55, D: 62, A: 57, E: 64, F: 65, Bb: 58, Eb: 63 },
    lastLoadedSheetImg: null,
    document: {
      createElement: (tag) => { if (tag === 'canvas') return createCanvas(1, 1); return {}; },
      getElementById: () => null,
      querySelector: (sel) => (sel.includes('clefType') ? { value: clefMode } : null),
      querySelectorAll: () => [],
    },
    showToast: () => {}, switchCenterView: () => {}, renderOmrCanvas: () => {}, updateOmrToolbarBadge: () => {},
    updateHeaderLabels: () => {}, renderJianpuScore: () => {}, syncRawTextFromNotes: () => {},
  };
  vm.createContext(sandbox);
  vm.runInContext(src + '\n;globalThis.__run = (img) => processSheetImage(img);', sandbox);
  const t0 = Date.now();
  sandbox.__run(img);
  const ms = Date.now() - t0;
  const data = sandbox.STATE.omrData;
  return { data, ms };
}

// Levenshtein alignment on note tokens; returns list of matched pairs.
function align(pred, gt, eq) {
  const n = pred.length, m = gt.length;
  const D = Array.from({ length: n + 1 }, () => new Int32Array(m + 1));
  for (let i = 0; i <= n; i++) D[i][0] = i;
  for (let j = 0; j <= m; j++) D[0][j] = j;
  for (let i = 1; i <= n; i++) for (let j = 1; j <= m; j++) {
    D[i][j] = Math.min(D[i - 1][j] + 1, D[i][j - 1] + 1, D[i - 1][j - 1] + (eq(pred[i - 1], gt[j - 1]) ? 0 : 1));
  }
  const pairs = []; let i = n, j = m;
  while (i > 0 && j > 0) {
    if (D[i][j] === D[i - 1][j - 1] + (eq(pred[i - 1], gt[j - 1]) ? 0 : 1)) { pairs.push([i - 1, j - 1]); i--; j--; }
    else if (D[i][j] === D[i - 1][j] + 1) i--;
    else j--;
  }
  return { dist: D[n][m], pairs: pairs.reverse() };
}

const NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
const nm = (m) => NAMES[((m % 12) + 12) % 12] + (Math.floor(m / 12) - 1);

function score(data, gt) {
  const systems = (data.systems || []);
  const notesBySys = systems.map((_, i) => data.notes.filter(n => n.sysIdx === i).sort((a, b) => a.x - b.x));
  const res = { keySignature: data.keySignature || null, systemsDetected: systems.length, totalNotes: data.notes.length, perSystem: [] };
  let gtTotal = 0, predTotal = 0, pitchHit = 0, durHit = 0, bothHit = 0, detHit = 0, pcHit = 0;
  (gt.systems || []).forEach((gs, si) => {
    const pred = (notesBySys[si] || []).map(n => [n.midi, n.duration]);
    const g = gs.notes;
    // detection alignment ignores pitch (any note matches any note) -> recall/precision of noteheads
    const det = align(pred, g, () => true);
    const detMatched = Math.min(pred.length, g.length);
    // pitch alignment
    const pa = align(pred, g, (a, b) => a[0] === b[0]);
    let ph = 0, dh = 0, bh = 0, pch = 0;
    for (const [i, j] of pa.pairs) {
      if (pred[i][0] === g[j][0]) { ph++; if (Math.abs(pred[i][1] - g[j][1]) < 1e-6) bh++; }
      if (((pred[i][0] - g[j][0]) % 12 + 12) % 12 === 0) pch++;
      if (Math.abs(pred[i][1] - g[j][1]) < 1e-6) dh++;
    }
    gtTotal += g.length; predTotal += pred.length; pitchHit += ph; durHit += dh; bothHit += bh; detHit += detMatched; pcHit += pch;
    res.perSystem.push({ system: si, gt: g.length, pred: pred.length, pitchCorrect: ph, pitchAndDurCorrect: bh, editDistance: pa.dist,
      predNames: pred.map(p => nm(p[0]) + (Math.abs(p[1] - 0.25) > 1e-6 && g.every(q => q[1] === 0.25) ? '/' + p[1] : (g.some(q => q[1] !== 0.25) ? '/' + p[1] : ''))).join(' '), gtNames: g.map(p => nm(p[0])).join(' ') });
  });
  const P = (x, y) => (y ? +(100 * x / y).toFixed(1) : 0);
  res.summary = {
    scoredSystems: (gt.systems || []).length,
    gtNotes: gtTotal, predNotes: predTotal,
    noteRecall: P(detHit, gtTotal), notePrecision: P(detHit, predTotal),
    pitchRecall: P(pitchHit, gtTotal), pitchPrecision: P(pitchHit, predTotal),
    pitchF1: (pitchHit ? +(200 * pitchHit / (gtTotal + predTotal)).toFixed(1) : 0),
    pitchDurRecall: P(bothHit, gtTotal),
    durationAccOnAligned: P(durHit, Math.max(1, Math.min(gtTotal, predTotal))),
  };
  if (gt.expectedSystems) {
    const exp = gt.expectedNotesPerSystem || 0;
    const counts = notesBySys.map(a => a.length);
    res.page = {
      expectedSystems: gt.expectedSystems, detectedSystems: systems.length,
      expectedNotes: gt.expectedSystems * exp, detectedNotes: data.notes.length,
      perSystemCounts: counts,
      systemsWithExactCount: counts.filter(c => c === exp).length,
      clefs: systems.map(s => s.clef).join(','),
      keySignature: data.keySignature || null,
    };
  }
  return res;
}

async function main() {
  const args = process.argv.slice(2);
  if (args.length < 2) { console.error('usage: omr_bench.js <image> <groundtruth.json> [--html file] [--json out] [--clef mode] [--verbose]'); process.exit(1); }
  const get = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
  const htmlPath = get('--html', path.join(__dirname, '..', 'index.html'));
  const gt = JSON.parse(fs.readFileSync(args[1], 'utf8'));
  const { data, ms } = await runOmr(htmlPath, args[0], { clef: get('--clef', 'auto') });
  const res = score(data, gt);
  res.runtimeMs = ms;
  res.html = path.basename(htmlPath);
  if (args.includes('--verbose')) {
    for (const s of res.perSystem) console.log(`sys${s.system} gt=${s.gt} pred=${s.pred} pitchOK=${s.pitchCorrect} ed=${s.editDistance}\n  pred: ${s.predNames}\n  gt:   ${s.gtNames}`);
  }
  console.log(JSON.stringify({ summary: res.summary, page: res.page, runtimeMs: ms }, null, 2));
  const out = get('--json', null);
  if (out) fs.writeFileSync(out, JSON.stringify(res, null, 2));
}

if (require.main === module) main().catch(e => { console.error(e); process.exit(1); });
module.exports = { runOmr, score, align };
