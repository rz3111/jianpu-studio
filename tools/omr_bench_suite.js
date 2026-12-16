#!/usr/bin/env node
// Runs every OMR benchmark case and prints a markdown table.
//   NODE_PATH=<dir with node-canvas> OMR_IMAGES=<image dir> node tools/omr_bench_suite.js [--html index.html] [--json out.json]
// OMR_IMAGES must contain bach*.png/jpg (user-supplied, copyrighted, not in repo) and vrv/ (made by
// tools/omr_synth_verovio.py). Missing images are skipped.
const fs = require('fs');
const path = require('path');
const { runOmr, score, scoreSequence } = require('./omr_bench.js');
const IMG = process.env.OMR_IMAGES || path.join(__dirname, '..', '..', 'omrbench');
const GT = path.join(__dirname, 'omr_groundtruth');
const args = process.argv.slice(2);
const get = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const html = get('--html', path.join(__dirname, '..', 'index.html'));
const only = get('--only', null);
const cases = [];
for (const v of ['bach.png', 'bach_half.png', 'bach_photo.jpg', 'bach_rot.png']) cases.push([v, 'bach_bwv1007_prelude_A.json']);
for (const f of fs.readdirSync(GT).filter(f => f.startsWith('synth_') || f.startsWith('real_')).sort()) {
  const name = f.replace(/^(synth|real)_/, '').replace('.json', '');
  const dir = f.startsWith('real_') ? 'real' : 'vrv';
  for (const suf of ['.png', '_half.png', '_photo.jpg']) cases.push([path.join(dir, name + suf), f]);
}
(async () => {
  const rows = [];
  for (const [img, gtf] of cases) {
    if (only && !img.includes(only)) continue;
    const ip = path.join(IMG, img);
    if (!fs.existsSync(ip)) continue;
    const gt = JSON.parse(fs.readFileSync(path.join(GT, gtf), 'utf8'));
    const { data, ms, state } = await runOmr(html, ip, {});
    if (gt.format === 'sequence') {
      const r = scoreSequence(state, gt).summary;
      rows.push({ img, noteF1: r.noteF1, pitchDur: r.pitchDurRecall, rests: r.gtRests ? `${r.restDurRecall}` : '-', timeSig: r.timeSigOk ? 'ok' : state.timeSig, key: r.keyOk ? 'ok' : r.key, measures: r.measures, repeats: r.repeats, ms });
    } else {
      const r = score(data, gt).summary;
      rows.push({ img, noteF1: r.pitchF1, pitchDur: r.pitchDurRecall, rests: '-', timeSig: '-', key: data.keySignature && data.keySignature.fifths === gt.keyFifths ? 'ok' : (data.keySignature || {}).fifths, measures: '-', repeats: '-', ms });
    }
    const x = rows[rows.length - 1];
    process.stderr.write(`${img}: F1 ${x.noteF1} pitch+dur ${x.pitchDur} rests ${x.rests} ts ${x.timeSig} key ${x.key} meas ${x.measures} rep ${x.repeats}\n`);
  }
  console.log('| image | note F1 | pitch+dur | rest recall (dur) | time sig | key | measures | repeats |');
  console.log('|---|---|---|---|---|---|---|---|');
  for (const r of rows) console.log(`| ${r.img} | ${r.noteF1} | ${r.pitchDur} | ${r.rests} | ${r.timeSig} | ${r.key} | ${r.measures} | ${r.repeats} |`);
  const out = get('--json', null);
  if (out) fs.writeFileSync(out, JSON.stringify(rows, null, 2));
})();
