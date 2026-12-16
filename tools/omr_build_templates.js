#!/usr/bin/env node
// Builds the OMR shape templates embedded in index.html / jianpu_studio.html:
//   OMR_DIGIT_TEMPLATES  (time-signature digits)   OMR_REST_TEMPLATES (quarter / 8th / 16th / 32nd rests)
// 1) render training sheets (Verovio, 4 music fonts):
//      pip install verovio cairosvg && python3 tools/omr_synth_verovio.py <dir> --sheets
// 2) NODE_PATH=<node-canvas> node tools/omr_build_templates.js <dir> [--write]
// Each sheet is run through the real OMR pipeline; the feature vector of every digit / rest candidate it
// looks at is captured, labelled from the file name (digits) or the MEI export (rests), and averaged per
// (font, label). Re-run after changing omrDigitFeatures / omrRestoredMask / the rest candidate filter.
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { createCanvas, loadImage } = require('canvas');
const dir = process.argv[2];
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const base = html.slice(html.indexOf('function bradleyAdaptiveBinarize'), html.indexOf('function switchCenterView'));

async function capture(src, file) {
  const taps = [];
  const sb = {
    console, Math, Uint8Array, Int32Array, Float32Array, Float64Array, Uint8ClampedArray, Array, Number, Object, JSON, Set, Map, Infinity, NaN, isFinite, parseInt,
    STATE: { key: 'C', timeSig: '4/4' }, KEY_BASE_MIDI: { C: 60 },
    document: { createElement: () => createCanvas(1, 1), getElementById: () => null, querySelector: () => null, querySelectorAll: () => [] },
    showToast() {}, switchCenterView() {}, renderOmrCanvas() {}, updateOmrToolbarBadge() {}, updateHeaderLabels() {}, renderJianpuScore() {}, syncRawTextFromNotes() {},
    __tap: (t) => taps.push(t),
  };
  vm.createContext(sb);
  vm.runInContext(src + ';globalThis.__run=i=>processSheetImage(i);', sb);
  sb.__run(await loadImage(file));
  return taps;
}

function average(acc, fmtExtra) {
  const out = [];
  const keys = Object.keys(acc).sort((a, b) => a.split(':')[1].localeCompare(b.split(':')[1]) || a.localeCompare(b));
  for (const k of keys) {
    const list = acc[k], n = list.length;
    const grid = list[0].grid.map((_, i) => list.reduce((a, f) => a + f.grid[i], 0) / n);
    const aspect = list.reduce((a, f) => a + f.aspect, 0) / n;
    out.push(`'${k.split(':')[1]}:${grid.map(v => Math.round(v * 15).toString(16)).join('')}:${aspect.toFixed(2)}:${fmtExtra(list)}'`);
  }
  return out;
}

(async () => {
  const blocks = {};
  // ---- digits ----
  {
    const src = base.replace('const md = omrMatchDigit(feat);', 'const md = (globalThis.__tap(feat), { digit: "0", dist: 0 });');
    const acc = {};
    const ddir = path.join(dir, 'digits');
    for (const f of fs.readdirSync(ddir).filter(f => /^d_.*\.png$/.test(f)).sort()) {
      const [, font, sig] = f.replace('.png', '').split('_');
      const labels = sig.replace('-', '').split('');
      const feats = (await capture(src, path.join(ddir, f))).slice(0, labels.length);
      if (feats.length !== labels.length) { console.error(`skip ${f}: captured ${feats.length}, expected ${labels.length}`); continue; }
      feats.forEach((ft, i) => { (acc[font + ':' + labels[i]] = acc[font + ':' + labels[i]] || []).push(ft); });
    }
    const out = average(acc, (list) => Math.round(list.reduce((a, f) => a + f.holes, 0) / list.length));
    blocks.digit = `    const OMR_DIGIT_TEMPLATES = [\n${out.map(l => '      ' + l).join(',\n')}\n    ];`;
  }
  // ---- rests ----
  {
    const src = base.replace('const mr = omrMatchRest(feat);', 'const mr = (globalThis.__tap({ ...feat, x: c.x0, staff: sIdx }), null);');
    const acc = {};
    const rdir = path.join(dir, 'rests');
    for (const f of fs.readdirSync(rdir).filter(f => /^r_.*\.png$/.test(f)).sort()) {
      const font = f.split('_')[1];
      const labels = JSON.parse(fs.readFileSync(path.join(rdir, f.replace('.png', '.json')), 'utf8')).filter(Boolean);
      const taps = (await capture(src, path.join(rdir, f))).sort((a, b) => a.staff - b.staff || a.x - b.x);
      if (taps.length !== labels.length) { console.error(`skip ${f}: captured ${taps.length} rest candidates, expected ${labels.length}`); continue; }
      taps.forEach((ft, i) => { (acc[font + ':' + labels[i]] = acc[font + ':' + labels[i]] || []).push(ft); });
    }
    const out = average(acc, (list) => (list.reduce((a, f) => a + f.hs, 0) / list.length).toFixed(2));
    blocks.rest = `    const OMR_REST_TEMPLATES = [\n${out.map(l => '      ' + l).join(',\n')}\n    ];`;
  }
  // ---- tuplet numbers ----
  {
    const src = base.replace('const md = omrMatchTuplet(tfeat);', 'const md = (globalThis.__tap({ ...tfeat, x: c.x0, staff: sIdx }), null);');
    const acc = {};
    const tdir = path.join(dir, 'tuplets');
    for (const f of fs.readdirSync(tdir).filter(f => /^t_.*\.png$/.test(f)).sort()) {
      const font = f.split('_')[1];
      const labels = JSON.parse(fs.readFileSync(path.join(tdir, f.replace('.png', '.json')), 'utf8'));
      const taps = await capture(src, path.join(tdir, f));
      if (taps.length !== labels.length) { console.error(`skip ${f}: captured ${taps.length} tuplet candidates, expected ${labels.length}`); continue; }
      taps.forEach((ft, i) => { (acc[font + ':' + labels[i]] = acc[font + ':' + labels[i]] || []).push(ft); });
    }
    const out = average(acc, (list) => Math.round(list.reduce((a, f) => a + f.holes, 0) / list.length));
    blocks.tuplet = `    const OMR_TUPLET_TEMPLATES = [\n${out.map(l => '      ' + l).join(',\n')}\n    ];`;
  }
  console.log(blocks.digit + '\n' + blocks.rest + '\n' + blocks.tuplet);
  if (process.argv.includes('--write')) {
    for (const file of ['index.html', 'jianpu_studio.html']) {
      const p = path.join(__dirname, '..', file);
      let h = fs.readFileSync(p, 'utf8');
      for (const [tag, block] of [['digit', blocks.digit], ['rest', blocks.rest], ['tuplet', blocks.tuplet]]) {
        // markers: "// <omr-TAG-templates>" ... "// </omr-TAG-templates>" (any indentation, LF or CRLF)
        const re = new RegExp(`(\\/\\/ <omr-${tag}-templates>\\r?\\n)[\\s\\S]*?(\\r?\\n[ \\t]*\\/\\/ <\\/omr-${tag}-templates>)`);
        if (!re.test(h)) { console.error(`ERROR: ${file} has no <omr-${tag}-templates> markers; not written`); process.exitCode = 1; continue; }
        h = h.replace(re, (m, a, b) => a + block + b);
      }
      fs.writeFileSync(p, h);
      console.error(`templates written to ${file}`);
    }
  }
})();
