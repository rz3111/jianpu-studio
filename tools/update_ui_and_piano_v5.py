# -*- coding: utf-8 -*-
"""
UI, Visualizer & Piano Timbre Upgrade v5:
1. Top row uses 12-col grid matching the main layout:
   - 3 mode buttons each take xl:col-span-3 (exact same width as left sidebar!)
   - Rightmost xl:col-span-3 (above right sidebar) holds a sleek animated AI Audio Engine Visualizer card.
   - Remove the cramped status pill from <header>.
2. Fix #noteEditorBar blank space on the right by using w-max + compact single-row layout and resetting left before measuring.
3. Add realistic Piano timbre synthesis (dynamic lowpass hammer filter + detuned multi-string harmonics + percussive envelope)
   with a compact timbre selector in playbackExportDock.
"""

import os
import sys

def update_v5(filepath):
    print(f"Updating {filepath}...")
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Enhance CSS for richer sound-bar visualizer animation
    old_css = """    /* 声音动效条 (Header Visualizer) */
    .sound-bar {
      width: 3px;
      height: 14px;
      background: linear-gradient(to top, #6366f1, #a855f7);
      border-radius: 3px;
      animation: soundWave 1.2s ease-in-out infinite alternate;
    }
    .sound-bar:nth-child(2) { animation-delay: 0.2s; height: 18px; }
    .sound-bar:nth-child(3) { animation-delay: 0.4s; height: 10px; }
    .sound-bar:nth-child(4) { animation-delay: 0.1s; height: 16px; }
    .sound-bar:nth-child(5) { animation-delay: 0.3s; height: 12px; }
    @keyframes soundWave {
      0% { transform: scaleY(0.4); opacity: 0.6; }
      100% { transform: scaleY(1.3); opacity: 1; }
    }"""

    new_css = """    /* 高级频谱律动分析动效 (Engine Visualizer) */
    .sound-bar {
      width: 3.5px;
      height: 18px;
      background: linear-gradient(to top, #4f46e5, #8b5cf6, #06b6d4);
      border-radius: 9999px;
      transform-origin: bottom;
      animation: soundWave 1.05s cubic-bezier(0.45, 0.05, 0.55, 0.95) infinite alternate;
      box-shadow: 0 0 8px rgba(99, 102, 241, 0.28);
    }
    .sound-bar:nth-child(1) { animation-delay: 0.00s; height: 12px; }
    .sound-bar:nth-child(2) { animation-delay: 0.15s; height: 22px; }
    .sound-bar:nth-child(3) { animation-delay: 0.32s; height: 15px; }
    .sound-bar:nth-child(4) { animation-delay: 0.08s; height: 26px; }
    .sound-bar:nth-child(5) { animation-delay: 0.44s; height: 18px; }
    .sound-bar:nth-child(6) { animation-delay: 0.22s; height: 24px; }
    .sound-bar:nth-child(7) { animation-delay: 0.38s; height: 14px; }
    .sound-bar:nth-child(8) { animation-delay: 0.12s; height: 20px; }
    .sound-bar:nth-child(9) { animation-delay: 0.28s; height: 11px; }
    @keyframes soundWave {
      0% { transform: scaleY(0.28); opacity: 0.55; }
      50% { transform: scaleY(0.85); opacity: 0.90; }
      100% { transform: scaleY(1.15); opacity: 1; }
    }"""

    if old_css not in content:
        print(f"Error: old_css not found in {filepath}")
        return False
    content = content.replace(old_css, new_css)

    # 2. Remove engineStatusIndicator pill from header
    old_header_pill = """        <div class="hidden sm:flex items-center space-x-2 bg-slate-100/80 backdrop-blur-md px-3 py-1.5 rounded-full border border-slate-200/60 text-xs text-slate-600">
          <div class="flex items-end space-x-1 h-3.5 px-0.5">
            <div class="sound-bar"></div>
            <div class="sound-bar"></div>
            <div class="sound-bar"></div>
            <div class="sound-bar"></div>
            <div class="sound-bar"></div>
          </div>
          <span class="font-medium text-slate-700 text-[11px] tracking-wide" id="engineStatusIndicator">AI 音律分析引擎已就绪</span>
        </div>"""

    if old_header_pill not in content:
        print(f"Error: old_header_pill not found in {filepath}")
        return False
    content = content.replace(old_header_pill, "")

    # 3. Replace top 3 buttons row with 12-col grid (3 + 3 + 3 + 3) where buttons match left column width and 4th slot holds the sleek visualizer card
    old_top_row = """    <!-- 顶部主功能模式切换栏 (三大核心主按钮：一眼可见、高对比度突出显示) -->
    <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-5 animate-fadeInUp">
      <button id="tabAudio" onclick="switchInputTab('audio')" class="group relative flex items-center justify-center sm:justify-start space-x-3.5 px-5 py-3.5 rounded-2xl bg-gradient-to-r from-indigo-600 to-violet-600 text-white shadow-lg shadow-indigo-500/25 border border-indigo-500/50 transition-all duration-300 cursor-pointer text-left">
        <div class="w-10 h-10 rounded-xl bg-white/20 flex items-center justify-center flex-shrink-0">
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zm12-3c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zM9 10l12-3"/></svg>
        </div>
        <div>
          <div class="text-sm sm:text-base font-bold tracking-tight">音频转简谱</div>
          <div class="text-[11px] opacity-85 font-medium">人声哼唱 / 录音 / 音频文件</div>
        </div>
      </button>

      <button id="tabImage" onclick="switchInputTab('image')" class="group relative flex items-center justify-center sm:justify-start space-x-3.5 px-5 py-3.5 rounded-2xl bg-white/90 hover:bg-white text-slate-700 hover:text-violet-700 shadow-sm hover:shadow-md border border-slate-200/80 transition-all duration-300 cursor-pointer text-left">
        <div class="w-10 h-10 rounded-xl bg-violet-50 text-violet-600 group-hover:bg-violet-100 flex items-center justify-center flex-shrink-0 transition">
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"/></svg>
        </div>
        <div>
          <div class="text-sm sm:text-base font-bold tracking-tight">五线谱识谱 (OMR)</div>
          <div class="text-[11px] opacity-75 font-medium">拍照 / 截图智能定位与修谱</div>
        </div>
      </button>

      <button id="tabXml" onclick="switchInputTab('xml')" class="group relative flex items-center justify-center sm:justify-start space-x-3.5 px-5 py-3.5 rounded-2xl bg-white/90 hover:bg-white text-slate-700 hover:text-emerald-700 shadow-sm hover:shadow-md border border-slate-200/80 transition-all duration-300 cursor-pointer text-left" title="导入 MuseScore / Dolce 导出的标准 MusicXML 电子乐谱">
        <div class="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-600 group-hover:bg-emerald-100 flex items-center justify-center flex-shrink-0 transition">
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
        </div>
        <div>
          <div class="text-sm sm:text-base font-bold tracking-tight">MusicXML 导入</div>
          <div class="text-[11px] opacity-75 font-medium">MuseScore / 悦谱无损转换</div>
        </div>
      </button>
    </div>"""

    new_top_row = """    <!-- 顶部主功能模式切换栏 + 右侧 AI 引擎律动面板 (与下方 12 列栅格严格对齐：3个主按钮各占3列，右侧分析动效占3列) -->
    <div class="grid grid-cols-1 sm:grid-cols-12 gap-4 xl:gap-6 mb-5 animate-fadeInUp items-stretch">
      <button id="tabAudio" onclick="switchInputTab('audio')" class="sm:col-span-4 xl:col-span-3 group relative flex items-center space-x-3 px-4 py-3 rounded-2xl bg-gradient-to-r from-indigo-600 to-violet-600 text-white shadow-lg shadow-indigo-500/25 border border-indigo-500/50 transition-all duration-300 cursor-pointer text-left">
        <div class="w-9 h-9 rounded-xl bg-white/20 flex items-center justify-center flex-shrink-0">
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zm12-3c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zM9 10l12-3"/></svg>
        </div>
        <div class="min-w-0">
          <div class="text-sm font-bold tracking-tight truncate">音频转简谱</div>
          <div class="text-[11px] opacity-85 font-medium truncate">哼唱 / 录音 / 音频文件</div>
        </div>
      </button>

      <button id="tabImage" onclick="switchInputTab('image')" class="sm:col-span-4 xl:col-span-3 group relative flex items-center space-x-3 px-4 py-3 rounded-2xl bg-white/90 hover:bg-white text-slate-700 hover:text-violet-700 shadow-sm hover:shadow-md border border-slate-200/80 transition-all duration-300 cursor-pointer text-left">
        <div class="w-9 h-9 rounded-xl bg-violet-50 text-violet-600 group-hover:bg-violet-100 flex items-center justify-center flex-shrink-0 transition">
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"/></svg>
        </div>
        <div class="min-w-0">
          <div class="text-sm font-bold tracking-tight truncate">五线谱识谱 (OMR)</div>
          <div class="text-[11px] opacity-75 font-medium truncate">拍照 / 截图定位与修谱</div>
        </div>
      </button>

      <button id="tabXml" onclick="switchInputTab('xml')" class="sm:col-span-4 xl:col-span-3 group relative flex items-center space-x-3 px-4 py-3 rounded-2xl bg-white/90 hover:bg-white text-slate-700 hover:text-emerald-700 shadow-sm hover:shadow-md border border-slate-200/80 transition-all duration-300 cursor-pointer text-left" title="导入 MuseScore / Dolce 导出的标准 MusicXML 电子乐谱">
        <div class="w-9 h-9 rounded-xl bg-emerald-50 text-emerald-600 group-hover:bg-emerald-100 flex items-center justify-center flex-shrink-0 transition">
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
        </div>
        <div class="min-w-0">
          <div class="text-sm font-bold tracking-tight truncate">MusicXML 导入</div>
          <div class="text-[11px] opacity-75 font-medium truncate">MuseScore / 悦谱无损转</div>
        </div>
      </button>

      <!-- 右侧：精致 AI 音律分析动态指示卡片 (位于右侧栏正上方，含高级频谱动效) -->
      <div class="sm:col-span-12 xl:col-span-3 art-glass rounded-2xl px-4 py-2.5 flex items-center justify-between border border-indigo-200/70 bg-gradient-to-r from-white/95 via-indigo-50/40 to-violet-50/50 shadow-sm overflow-hidden relative">
        <div class="flex items-center space-x-3 min-w-0">
          <div class="flex items-end space-x-1 h-7 px-1.5 py-1 rounded-xl bg-indigo-950/5 border border-indigo-200/50 flex-shrink-0">
            <div class="sound-bar"></div>
            <div class="sound-bar"></div>
            <div class="sound-bar"></div>
            <div class="sound-bar"></div>
            <div class="sound-bar"></div>
            <div class="sound-bar"></div>
            <div class="sound-bar"></div>
            <div class="sound-bar"></div>
            <div class="sound-bar"></div>
          </div>
          <div class="min-w-0">
            <div class="flex items-center space-x-1.5">
              <span class="w-2 h-2 rounded-full bg-emerald-500 animate-pulse flex-shrink-0"></span>
              <span class="text-[11px] font-bold uppercase tracking-wider text-indigo-600/90">AI AUDIO ENGINE</span>
            </div>
            <div id="engineStatusIndicator" class="text-xs font-semibold text-slate-700 truncate mt-0.5">AI 音律分析引擎已就绪</div>
          </div>
        </div>
      </div>
    </div>"""

    if old_top_row not in content:
        print(f"Error: old_top_row not found in {filepath}")
        return False
    content = content.replace(old_top_row, new_top_row)

    # 4. Update switchInputTab JS classes to keep sm:col-span-4 xl:col-span-3 sizing
    old_switch_classes = """      const baseInactive = 'group relative flex items-center justify-center sm:justify-start space-x-3.5 px-5 py-3.5 rounded-2xl bg-white/90 hover:bg-white text-slate-700 shadow-sm hover:shadow-md border border-slate-200/80 transition-all duration-300 cursor-pointer text-left';

      if (tabAudio) tabAudio.className = baseInactive + ' hover:text-indigo-700';
      if (tabImage) tabImage.className = baseInactive + ' hover:text-violet-700';
      if (tabXml) tabXml.className = baseInactive + ' hover:text-emerald-700';

      if (panelAudio) panelAudio.classList.add('hidden');
      if (panelImage) panelImage.classList.add('hidden');
      if (panelXml) panelXml.classList.add('hidden');

      if (tab === 'audio') {
        if (tabAudio) tabAudio.className = 'group relative flex items-center justify-center sm:justify-start space-x-3.5 px-5 py-3.5 rounded-2xl bg-gradient-to-r from-indigo-600 to-violet-600 text-white shadow-lg shadow-indigo-500/25 border border-indigo-500/50 transition-all duration-300 cursor-pointer text-left';"""

    new_switch_classes = """      const baseInactive = 'sm:col-span-4 xl:col-span-3 group relative flex items-center space-x-3 px-4 py-3 rounded-2xl bg-white/90 hover:bg-white text-slate-700 shadow-sm hover:shadow-md border border-slate-200/80 transition-all duration-300 cursor-pointer text-left';

      if (tabAudio) tabAudio.className = baseInactive + ' hover:text-indigo-700';
      if (tabImage) tabImage.className = baseInactive + ' hover:text-violet-700';
      if (tabXml) tabXml.className = baseInactive + ' hover:text-emerald-700';

      if (panelAudio) panelAudio.classList.add('hidden');
      if (panelImage) panelImage.classList.add('hidden');
      if (panelXml) panelXml.classList.add('hidden');

      if (tab === 'audio') {
        if (tabAudio) tabAudio.className = 'sm:col-span-4 xl:col-span-3 group relative flex items-center space-x-3 px-4 py-3 rounded-2xl bg-gradient-to-r from-indigo-600 to-violet-600 text-white shadow-lg shadow-indigo-500/25 border border-indigo-500/50 transition-all duration-300 cursor-pointer text-left';"""

    if old_switch_classes not in content:
        print(f"Error: old_switch_classes not found in {filepath}")
        return False
    content = content.replace(old_switch_classes, new_switch_classes)

    old_switch_img_xml = """      } else if (tab === 'image') {
        if (tabImage) tabImage.className = 'group relative flex items-center justify-center sm:justify-start space-x-3.5 px-5 py-3.5 rounded-2xl bg-gradient-to-r from-violet-600 to-fuchsia-600 text-white shadow-lg shadow-violet-500/25 border border-violet-500/50 transition-all duration-300 cursor-pointer text-left';"""
    new_switch_img_xml = """      } else if (tab === 'image') {
        if (tabImage) tabImage.className = 'sm:col-span-4 xl:col-span-3 group relative flex items-center space-x-3 px-4 py-3 rounded-2xl bg-gradient-to-r from-violet-600 to-fuchsia-600 text-white shadow-lg shadow-violet-500/25 border border-violet-500/50 transition-all duration-300 cursor-pointer text-left';"""
    content = content.replace(old_switch_img_xml, new_switch_img_xml)

    old_switch_xml = """      } else if (tab === 'xml') {
        if (tabXml) tabXml.className = 'group relative flex items-center justify-center sm:justify-start space-x-3.5 px-5 py-3.5 rounded-2xl bg-gradient-to-r from-emerald-600 to-teal-600 text-white shadow-lg shadow-emerald-500/25 border border-emerald-500/50 transition-all duration-300 cursor-pointer text-left';"""
    new_switch_xml = """      } else if (tab === 'xml') {
        if (tabXml) tabXml.className = 'sm:col-span-4 xl:col-span-3 group relative flex items-center space-x-3 px-4 py-3 rounded-2xl bg-gradient-to-r from-emerald-600 to-teal-600 text-white shadow-lg shadow-emerald-500/25 border border-emerald-500/50 transition-all duration-300 cursor-pointer text-left';"""
    content = content.replace(old_switch_xml, new_switch_xml)

    # 5. Fix #noteEditorBar blank area on the right (use w-max + flex-nowrap on desktop, reset left before measuring)
    old_editor_bar = '<div id="noteEditorBar" class="hidden absolute z-40 px-3 py-2 bg-white/98 backdrop-blur-xl border border-indigo-300 rounded-2xl flex flex-wrap items-center gap-1.5 shadow-xl shadow-indigo-500/20 max-w-full" style="top: 0; left: 0;">'
    new_editor_bar = '<div id="noteEditorBar" class="hidden absolute z-40 px-2.5 py-1.5 bg-white/98 backdrop-blur-xl border border-indigo-300 rounded-2xl inline-flex flex-nowrap items-center gap-1.5 shadow-xl shadow-indigo-500/20 w-max max-w-[calc(100%-8px)] overflow-x-auto" style="top: 0; left: 0;">'
    if old_editor_bar not in content:
        print(f"Error: old_editor_bar not found in {filepath}")
        return False
    content = content.replace(old_editor_bar, new_editor_bar)

    # Also make inner button container flex-nowrap so it stays one crisp tight bar
    old_editor_inner = '<div class="flex items-center gap-1 flex-wrap">'
    new_editor_inner = '<div class="flex items-center gap-1 flex-nowrap">'
    content = content.replace(old_editor_inner, new_editor_inner)

    old_pos_fn = """      bar.classList.remove('hidden');
      const tokenEl = document.querySelector(`.note-token-${idx}`);
      if (!tokenEl) return;

      const wrapRect = wrapper.getBoundingClientRect();
      const noteRect = tokenEl.getBoundingClientRect();
      const barWidth = bar.offsetWidth || 420;"""

    new_pos_fn = """      bar.style.left = '0px';
      bar.classList.remove('hidden');
      const tokenEl = document.querySelector(`.note-token-${idx}`);
      if (!tokenEl) return;

      const wrapRect = wrapper.getBoundingClientRect();
      const noteRect = tokenEl.getBoundingClientRect();
      const barWidth = bar.offsetWidth || 420;"""

    if old_pos_fn in content:
        content = content.replace(old_pos_fn, new_pos_fn)

    # 6. Add Piano Timbre selector to playbackExportDock & STATE.playbackTimbre + Piano synthesis
    old_stop_btn_end = """                <span>停止</span>
              </button>
            </div>"""

    new_stop_btn_end = """                <span>停止</span>
              </button>
              <select id="selectPlaybackTimbre" onchange="STATE.playbackTimbre=this.value" title="切换播放音色" class="px-2 py-2 text-xs font-semibold text-slate-700 bg-white hover:bg-slate-50 rounded-xl border border-slate-200/80 shadow-2xs cursor-pointer focus:outline-none">
                <option value="piano" selected>🎹 钢琴</option>
                <option value="synth">🎵 柔和</option>
              </select>
            </div>"""

    if old_stop_btn_end not in content:
        print(f"Error: old_stop_btn_end not found in {filepath}")
        return False
    content = content.replace(old_stop_btn_end, new_stop_btn_end)

    old_state_prop = "      analysisRunId: 0          // 用于取消已经过时的长音频分析任务"
    new_state_prop = "      analysisRunId: 0,         // 用于取消已经过时的长音频分析任务\n      playbackTimbre: 'piano'   // 播放音色: 'piano' | 'synth'"
    if old_state_prop in content:
        content = content.replace(old_state_prop, new_state_prop)

    old_play_synth = """    function playSynthTone(ctx, freq, startTime, duration) {
      if (!STATE.playbackMasterGain) return;

      const osc1 = ctx.createOscillator();
      const osc2 = ctx.createOscillator();
      const osc3 = ctx.createOscillator();
      const noteGain = ctx.createGain();

      osc1.type = 'triangle';
      osc2.type = 'sine';
      osc3.type = 'sine';
      osc1.frequency.setValueAtTime(freq, startTime);
      osc2.frequency.setValueAtTime(freq * 2, startTime);
      osc3.frequency.setValueAtTime(freq * 3, startTime);

      const subGain2 = ctx.createGain();
      subGain2.gain.value = 0.28;
      const subGain3 = ctx.createGain();
      subGain3.gain.value = 0.12;

      osc1.connect(noteGain);
      osc2.connect(subGain2);
      subGain2.connect(noteGain);
      osc3.connect(subGain3);
      subGain3.connect(noteGain);

      const attack = 0.015;
      const decay = duration * 0.75;
      noteGain.gain.setValueAtTime(0, startTime);
      noteGain.gain.linearRampToValueAtTime(0.42, startTime + attack);
      noteGain.gain.exponentialRampToValueAtTime(0.001, startTime + attack + decay);

      noteGain.connect(STATE.playbackMasterGain);

      osc1.start(startTime);
      osc2.start(startTime);
      osc3.start(startTime);
      osc1.stop(startTime + attack + decay);
      osc2.stop(startTime + attack + decay);
      osc3.stop(startTime + attack + decay);

      STATE.activeOscillators.push(osc1, osc2, osc3);
    }"""

    new_play_synth = """    function playSynthTone(ctx, freq, startTime, duration) {
      if (!STATE.playbackMasterGain) return;

      const timbre = STATE.playbackTimbre || 'piano';
      const noteGain = ctx.createGain();

      if (timbre === 'piano') {
        // 物理建模钢琴音色：击弦泛音瞬态 + 动态低通滤波器 + 微失谐多弦共振 + 自然指数衰减
        const osc1 = ctx.createOscillator();
        const osc2 = ctx.createOscillator();
        const osc3 = ctx.createOscillator();
        const osc4 = ctx.createOscillator();

        osc1.type = 'triangle';
        osc2.type = 'sawtooth';
        osc3.type = 'sine';
        osc4.type = 'sine';

        osc1.frequency.setValueAtTime(freq, startTime);
        osc2.frequency.setValueAtTime(freq, startTime);
        osc2.detune.setValueAtTime(1.8, startTime); // 模拟钢琴双弦轻微失谐共振
        osc3.frequency.setValueAtTime(freq * 2, startTime);
        osc4.frequency.setValueAtTime(freq * 3, startTime);

        const g1 = ctx.createGain(); g1.gain.value = 0.55;
        const g2 = ctx.createGain(); g2.gain.value = 0.16;
        const g3 = ctx.createGain(); g3.gain.value = 0.24;
        const g4 = ctx.createGain(); g4.gain.value = 0.09;

        // 动态琴槌击弦低通滤波器 (起音亮，随后高频泛音自然收拢)
        const filter = ctx.createBiquadFilter();
        filter.type = 'lowpass';
        const brightCutoff = Math.min(8500, freq * 8.5);
        const warmCutoff = Math.min(3200, freq * 2.4);
        filter.frequency.setValueAtTime(brightCutoff, startTime);
        filter.frequency.exponentialRampToValueAtTime(warmCutoff, startTime + Math.min(0.45, duration * 0.7));
        filter.Q.value = 1.1;

        osc1.connect(g1); g1.connect(filter);
        osc2.connect(g2); g2.connect(filter);
        osc3.connect(g3); g3.connect(filter);
        osc4.connect(g4); g4.connect(filter);
        filter.connect(noteGain);

        const attack = 0.006;
        const sustainLevel = 0.28;
        const decayTime = Math.max(0.28, duration * 0.95);
        noteGain.gain.setValueAtTime(0.0001, startTime);
        noteGain.gain.linearRampToValueAtTime(0.48, startTime + attack);
        noteGain.gain.exponentialRampToValueAtTime(sustainLevel, startTime + 0.08);
        noteGain.gain.exponentialRampToValueAtTime(0.001, startTime + attack + decayTime);

        noteGain.connect(STATE.playbackMasterGain);

        const stopAt = startTime + attack + decayTime + 0.02;
        [osc1, osc2, osc3, osc4].forEach(o => {
          o.start(startTime);
          o.stop(stopAt);
        });
        STATE.activeOscillators.push(osc1, osc2, osc3, osc4);
      } else {
        // 柔和电子合成音色
        const osc1 = ctx.createOscillator();
        const osc2 = ctx.createOscillator();
        const osc3 = ctx.createOscillator();

        osc1.type = 'triangle';
        osc2.type = 'sine';
        osc3.type = 'sine';
        osc1.frequency.setValueAtTime(freq, startTime);
        osc2.frequency.setValueAtTime(freq * 2, startTime);
        osc3.frequency.setValueAtTime(freq * 3, startTime);

        const subGain2 = ctx.createGain();
        subGain2.gain.value = 0.28;
        const subGain3 = ctx.createGain();
        subGain3.gain.value = 0.12;

        osc1.connect(noteGain);
        osc2.connect(subGain2);
        subGain2.connect(noteGain);
        osc3.connect(subGain3);
        subGain3.connect(noteGain);

        const attack = 0.015;
        const decay = duration * 0.75;
        noteGain.gain.setValueAtTime(0, startTime);
        noteGain.gain.linearRampToValueAtTime(0.42, startTime + attack);
        noteGain.gain.exponentialRampToValueAtTime(0.001, startTime + attack + decay);

        noteGain.connect(STATE.playbackMasterGain);

        osc1.start(startTime);
        osc2.start(startTime);
        osc3.start(startTime);
        osc1.stop(startTime + attack + decay);
        osc2.stop(startTime + attack + decay);
        osc3.stop(startTime + attack + decay);

        STATE.activeOscillators.push(osc1, osc2, osc3);
      }
    }"""

    if old_play_synth not in content:
        print(f"Error: old_play_synth not found in {filepath}")
        return False
    content = content.replace(old_play_synth, new_play_synth)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

    print(f"Successfully updated {filepath}!")
    return True


if __name__ == '__main__':
    targets = ['index.html', 'jianpu_studio.html']
    download_copy = '/Users/oneriver/Downloads/jianpu_studio.html'
    if os.path.exists(download_copy):
        targets.append(download_copy)

    ok = True
    for t in targets:
        if not update_v5(t):
            ok = False

    if ok:
        print("All targets successfully updated!")
        sys.exit(0)
    else:
        sys.exit(1)
