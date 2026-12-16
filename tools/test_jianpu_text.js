#!/usr/bin/env node
// Jianpu text round-trip: generateJianpuTextString() ⇄ parseJianpuTokensFromText() from index.html,
// incl. repeat barlines (|: :| :|:) and triplets "(3 … )".   node tools/test_jianpu_text.js [file.html]
const fs = require('fs'), vm = require('vm'), path = require('path'), assert = require('assert');
const h = fs.readFileSync(process.argv[2] || path.join(__dirname, '..', 'index.html'), 'utf8');
const grab = (name) => { const i = h.indexOf('function ' + name); let d = 0; for (let k = h.indexOf('{', i); ; k++) { if (h[k] === '{') d++; else if (h[k] === '}' && !--d) return h.slice(i, k + 1); } };
const sb = { STATE: { key: 'C', timeSig: '3/4', notes: [] }, KEY_BASE_MIDI: { C: 60 }, console };
vm.createContext(sb);
const st = h.indexOf('const SEMITONE_TO_JIANPU = ');
vm.runInContext(h.slice(st, h.indexOf('];', st) + 2).replace('const ', 'var '), sb);
vm.runInContext(['midiToJianpuInfo', 'generateJianpuTextString', 'parseJianpuTokensFromText'].map(grab).join('\n'), sb);
const parse = (t) => vm.runInContext('parseJianpuTokensFromText', sb)(t).parsed;
const N = (m, d, o = {}) => Object.assign({ midi: m, duration: d, isRest: m === 0 }, o);
const t = 1 / 3;
sb.STATE.notes = [N(60, 1, { repeatStart: true }), N(62, 1), N(64, 1, { barAfter: true }),
  N(65, t, { tuplet: 3 }), N(64, t, { tuplet: 3 }), N(62, t, { tuplet: 3 }), N(60, 1), N(0, 1, { barAfter: true }),
  N(67, 2 / 3, { tuplet: 3 }), N(65, 2 / 3, { tuplet: 3 }), N(64, 2 / 3, { tuplet: 3, barAfter: true, repeatEnd: true }),
  N(60, 3, { barAfter: true, repeatStart: true }), N(62, 1.5), N(64, 0.5), N(65, 1, { barAfter: true, repeatEnd: true })];
const txt = vm.runInContext('generateJianpuTextString()', sb);
assert.strictEqual(txt, '|: 1 2 3 | (3 4_ 3_ 2_ ) 1 0 | (3 5 4 3 ) :|: 1-- | 2. 3_ 4 :|');
const key = n => JSON.stringify([n.midi, +n.duration.toFixed(4), !!n.barAfter, !!n.repeatStart, !!n.repeatEnd, n.tuplet || null]);
assert.strictEqual(JSON.stringify(parse(txt).map(key)), JSON.stringify(sb.STATE.notes.map(key)));
// plain text keeps its old meaning
assert.strictEqual(parse("1 2 3 | 5 - - | 1_ 2_ 3 4 |").map(n => n.duration).join(), "1,1,1,3,0.5,0.5,1,1");
assert.strictEqual(parse('|: 1 (3 2_ 3_ 4_) 5 :|').filter(n => n.tuplet).length, 3);
console.log('✓ jianpu text round-trip (repeats + triplets): PASSED');
