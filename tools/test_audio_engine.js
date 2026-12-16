#!/usr/bin/env node
// Regression guard for the audio → jianpu engine (index.html).
// Renders the deterministic synthetic cases from tools/audio_synth.js (no external
// samples needed), runs the real runAudioTranscription() headlessly and checks
// floors that the v6/v7 engine clears with margin. Run: node tools/test_audio_engine.js
'use strict';
const fs = require('fs');
const path = require('path');
const { transcribe, score } = require('./audio_bench');
const { buildCases, buildSongCases } = require('./audio_synth');

(async () => {
  delete process.env.JIANPU_PIANO_SAMPLES; // keep the test self-contained
  const html = fs.readFileSync(process.env.AUDIO_HTML || path.join(__dirname, '..', 'index.html'), 'utf8');
  let failed = 0;
  const rows = [];
  for (const mode of [null, 'auto']) {
    for (const c of buildCases()) {
      const out = await transcribe(html, c.samples, c.sampleRate, mode || c.mode);
      const s = score(out, c.ref);
      rows.push(s);
      // auto must never send a clean voice or a piano to the band-song path
      const routeOk = mode !== 'auto' || out.mode !== 'song_accompaniment';
      const ok = s.F >= 0.85 && s.octErr <= 0.05 && s.tempoOk && s.seqAcc >= 0.7 && routeOk;
      if (!ok) failed++;
      console.log(`${ok ? '✔' : '✘'} [${mode || c.mode}${mode === 'auto' ? '→' + out.mode : ''}] ${c.name}: F1 ${(100 * s.F).toFixed(0)}%  oct ${(100 * s.octErr).toFixed(0)}%  tempo ${s.bpm}/${s.bpmTrue}  seq ${(100 * s.seqAcc).toFixed(0)}%`);
    }
  }
  // v7: stereo band songs (sung lead + panned piano/strings + bass + drums, instrumental intro/interlude):
  // auto must route them to 带伴奏歌曲, and the vocal melody must clear a floor
  for (const c of buildSongCases().slice(0, 2)) {
    const out = await transcribe(html, c.samples, c.sampleRate, 'auto');
    const s = score(out, c.ref);
    const ok = out.mode === 'song_accompaniment' && s.F >= 0.6 && s.octErr <= 0.1;
    if (!ok) failed++;
    console.log(`${ok ? '✔' : '✘'} [auto→${out.mode}] ${c.name}: F1 ${(100 * s.F).toFixed(0)}%  oct ${(100 * s.octErr).toFixed(0)}%  mel ${(100 * s.melAcc).toFixed(0)}%`);
  }
  // v2.2: a dual-mono band song (L = R, e.g. a live recording) must raise the 高精度模式 suggestion;
  // a real stereo mix must not. The suggestion never switches the mode on by itself.
  {
    const c = buildSongCases()[0];
    const st = await transcribe(html, c.samples, c.sampleRate, 'auto');
    const mix = Array.isArray(c.samples) ? Float32Array.from(c.samples[0], (v, i) => (v + c.samples[1][i]) * 0.5) : c.samples;
    const dm = await transcribe(html, [mix, mix], c.sampleRate, 'song_accompaniment');
    const mo = await transcribe(html, mix, c.sampleRate, 'song_accompaniment');
    const ok = !st.dualMono && !st.hiAccSuggested && dm.dualMono && dm.hiAccSuggested && mo.dualMono && mo.hiAccSuggested;
    if (!ok) failed++;
    console.log(`${ok ? '✔' : '✘'} dual-mono hint: stereo ${st.hiAccSuggested}, dual-mono ${dm.hiAccSuggested}, mono ${mo.hiAccSuggested}`);
  }
  const meanF = rows.reduce((a, r) => a + r.F, 0) / rows.length;
  console.log(`mean F1 ${(100 * meanF).toFixed(1)}%`);
  if (meanF < 0.93) { console.log('✘ mean F1 below 93%'); failed++; }
  if (failed) { console.log(`${failed} audio engine check(s) failed`); process.exit(1); }
  console.log('All audio engine checks passed.');
})().catch((e) => { console.error(e); process.exit(1); });
