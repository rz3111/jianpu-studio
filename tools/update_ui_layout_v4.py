# -*- coding: utf-8 -*-
"""
UI & Interaction Layout Upgrade v4:
1. Extract the 3 mode buttons (音频转谱 / 五线谱识谱 / MusicXML) out of the left card
   to the top of <main> as prominent primary action buttons.
2. Hide "双谱对照" button in the center dock when in Audio or MusicXML mode.
3. Move the center operation bars (playbackExportDock & omrBottomDock) from bottom to top of the center column.
4. Move noteEditorBar into the Jianpu score wrapper and dynamically position it directly below the clicked note.
"""

import os
import sys

def update_layout(filepath):
    print(f"Updating layout in {filepath}...")
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Extract the 3 tabs from inside left card to top of <main>
    old_main_start = """  <!-- 主工作区 -->
  <main class="flex-1 max-w-[1720px] w-full mx-auto px-4 sm:px-6 lg:px-8 py-5 sm:py-6">
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-5 xl:gap-6">"""

    new_main_start = """  <!-- 主工作区 -->
  <main class="flex-1 max-w-[1720px] w-full mx-auto px-4 sm:px-6 lg:px-8 py-5 sm:py-6">
    <!-- 顶部主功能模式切换栏 (三大核心主按钮：一眼可见、高对比度突出显示) -->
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
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-12 gap-5 xl:gap-6">"""

    if old_main_start not in content:
        print(f"Error: old_main_start not found in {filepath}")
        return False
    content = content.replace(old_main_start, new_main_start)

    old_left_tabs = """          <!-- 模式切换 Tabs (艺术流体切换 - 音频 / 图像OMR / MusicXML) -->
          <div class="grid grid-cols-3 bg-slate-100/90 p-1 rounded-xl mb-4 border border-slate-200/50 gap-1">
            <button id="tabAudio" onclick="switchInputTab('audio')" class="py-2 px-1 text-[11px] sm:text-xs font-semibold rounded-lg bg-white text-indigo-600 shadow-sm transition-all duration-300 flex items-center justify-center space-x-1 cursor-pointer">
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zm12-3c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zM9 10l12-3"/></svg>
              <span>音频转谱</span>
            </button>
            <button id="tabImage" onclick="switchInputTab('image')" class="py-2 px-1 text-[11px] sm:text-xs font-semibold rounded-lg text-slate-600 hover:text-slate-900 transition-all duration-300 flex items-center justify-center space-x-1 cursor-pointer">
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"/></svg>
              <span>五线谱识谱</span>
            </button>
            <button id="tabXml" onclick="switchInputTab('xml')" class="py-2 px-1 text-[11px] sm:text-xs font-semibold rounded-lg text-slate-600 hover:text-slate-900 transition-all duration-300 flex items-center justify-center space-x-1 cursor-pointer" title="导入 MuseScore / Dolce 导出的标准 MusicXML 电子乐谱">
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
              <span>MusicXML</span>
            </button>
          </div>"""

    if old_left_tabs not in content:
        print(f"Error: old_left_tabs not found in {filepath}")
        return False
    content = content.replace(old_left_tabs, "")

    # 2. Move playbackExportDock & omrBottomDock to the TOP of center column,
    #    hide btnDockDualScore by default, and move noteEditorBar inside jianpuScoreWrapper
    p_center_switcher_end = content.find("        <!-- 视图 A：五线谱原图定位与交互修谱大图工作台")
    p_bottom_dock_start = content.find("        <!-- ========================================================== -->\n        <!-- 中间底部固定悬浮控制台")
    p_right_col_start = content.find("      <!-- ======================================================== -->\n      <!-- 右侧：“乐理参数", p_bottom_dock_start)

    if p_center_switcher_end == -1 or p_bottom_dock_start == -1 or p_right_col_start == -1:
        print(f"Error: Could not find center dock markers in {filepath}: {p_center_switcher_end}, {p_bottom_dock_start}, {p_right_col_start}")
        return False

    # Extract bottom dock section and remove it from bottom (preserving the closing </div> of center column)
    content = content[:p_bottom_dock_start] + "      </div>\n\n\n" + content[p_right_col_start:]

    # Build top operation docks HTML (playbackExportDock + omrBottomDock)
    top_docks_html = """        <!-- ========================================================== -->
        <!-- 中间顶部操作控制台 (播放、停止、导出与五线谱修谱，置于上方一目了然) -->
        <!-- ========================================================== -->
        <div class="sticky top-20 z-30 w-full flex flex-col space-y-2 pointer-events-auto">
          <!-- 1. 播放、停止与导出控制栏 -->
          <div id="playbackExportDock" class="art-glass rounded-2xl px-3 sm:px-4 py-2 sm:py-2.5 flex items-center justify-between gap-2 shadow-md shadow-slate-900/5 border border-slate-200/90 bg-white/95 backdrop-blur-xl w-full flex-nowrap">
            <!-- 播放/暂停 与 停止 控制 -->
            <div class="flex items-center space-x-1.5 sm:space-x-2 flex-shrink-0">
              <button id="btnPlayToggle" onclick="togglePlayback()" class="play-glow-btn inline-flex items-center px-3.5 sm:px-4 py-2 text-white text-xs sm:text-sm font-semibold rounded-xl cursor-pointer whitespace-nowrap shadow-sm transition-all duration-200">
                <svg id="playIcon" class="w-4 h-4 mr-1.5" fill="currentColor" viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg>
                <span id="playBtnText">播放</span>
              </button>
              <button id="btnStop" onclick="stopPlayback()" class="inline-flex items-center px-3 py-2 text-slate-700 hover:text-slate-900 bg-slate-100 hover:bg-slate-200/90 rounded-xl transition border border-slate-200/80 cursor-pointer shadow-2xs whitespace-nowrap text-xs sm:text-sm font-semibold" title="彻底停止播放并复位至开头">
                <svg class="w-3.5 h-3.5 mr-1 text-slate-600" fill="currentColor" viewBox="0 0 24 24"><path d="M6 6h12v12H6z"/></svg>
                <span>停止</span>
              </button>
            </div>

            <div class="h-6 w-px bg-slate-200 hidden sm:block flex-shrink-0 mx-0.5"></div>

            <!-- 导出功能按钮矩阵 (音频模式下隐藏双谱对照按钮) -->
            <div class="flex items-center gap-1.5 sm:gap-2 flex-nowrap overflow-x-auto py-0.5">
              <button id="btnDockDualScore" onclick="openDualScoreModal()" class="hidden inline-flex items-center px-2.5 sm:px-3 py-2 text-xs font-bold text-indigo-700 bg-indigo-50/90 hover:bg-indigo-100/90 rounded-xl transition border border-indigo-200/80 shadow-2xs cursor-pointer whitespace-nowrap flex-shrink-0" title="打开简谱与五线谱对照查看与同步播放二级页面">
                <svg class="w-3.5 h-3.5 mr-1 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2z"/></svg>
                <span>双谱对照</span>
              </button>
              <button onclick="exportJianpuPng()" class="inline-flex items-center px-2.5 sm:px-3 py-2 text-xs font-semibold text-slate-700 bg-white hover:bg-slate-50 rounded-xl transition border border-slate-200/80 shadow-2xs cursor-pointer whitespace-nowrap flex-shrink-0" title="导出高清出版级简谱图片">
                <svg class="w-3.5 h-3.5 mr-1 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"/></svg>
                <span>图片</span>
              </button>
              <button onclick="exportJianpuSvg()" class="inline-flex items-center px-2.5 sm:px-3 py-2 text-xs font-semibold text-slate-700 bg-white hover:bg-slate-50 rounded-xl transition border border-slate-200/80 shadow-2xs cursor-pointer whitespace-nowrap flex-shrink-0" title="导出矢量 SVG 乐谱 (矢量无损缩放 / 出版印刷排版)">
                <svg class="w-3.5 h-3.5 mr-1 text-cyan-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4"/></svg>
                <span>矢量 SVG</span>
              </button>
              <button onclick="exportMidiFile()" class="inline-flex items-center px-2.5 sm:px-3 py-2 text-xs font-semibold text-slate-700 bg-white hover:bg-slate-50 rounded-xl transition border border-slate-200/80 shadow-2xs cursor-pointer whitespace-nowrap flex-shrink-0" title="下载标准 MIDI 乐谱文件">
                <svg class="w-3.5 h-3.5 mr-1 text-violet-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2z"/></svg>
                <span>MIDI</span>
              </button>
              <button onclick="exportMusicXml()" class="inline-flex items-center px-2.5 sm:px-3 py-2 text-xs font-semibold text-slate-700 bg-white hover:bg-slate-50 rounded-xl transition border border-slate-200/80 shadow-2xs cursor-pointer whitespace-nowrap flex-shrink-0" title="导出行业标准 MusicXML (可直接导入 MuseScore / Dolce悦谱 / Finale / Sibelius)">
                <svg class="w-3.5 h-3.5 mr-1 text-amber-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
                <span>MusicXML</span>
              </button>
              <button onclick="copyJianpuText()" class="inline-flex items-center px-2.5 sm:px-3 py-2 text-xs font-semibold text-slate-700 bg-white hover:bg-slate-50 rounded-xl transition border border-slate-200/80 shadow-2xs cursor-pointer whitespace-nowrap flex-shrink-0" title="复制纯文本简谱符号代码">
                <svg class="w-3.5 h-3.5 mr-1 text-emerald-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 5H6a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2v-1M8 5a2 2 0 002 2h2a2 2 0 002-2M8 5a2 2 0 012-2h2a2 2 0 012 2"/></svg>
                <span>复制代码</span>
              </button>
            </div>
          </div>

          <!-- 2. 五线谱交互修谱操作栏 (处于五线谱修谱时在上方展示) -->
          <div id="omrBottomDock" class="hidden px-3.5 sm:px-4 py-2.5 bg-white/95 backdrop-blur-xl border border-slate-200/90 rounded-2xl flex flex-col space-y-2 shadow-md shadow-slate-900/5 w-full animate-fadeInUp">
            <div class="flex items-center justify-between gap-2 w-full flex-wrap sm:flex-nowrap">
              <div class="flex items-center space-x-1.5 flex-shrink-0">
                <span class="text-xs text-slate-400 whitespace-nowrap">选中:</span>
                <span id="omrSelectedNoteBadge" class="font-mono-score font-bold px-2.5 py-1 rounded-xl bg-indigo-50 text-indigo-700 text-xs border border-indigo-200 whitespace-nowrap">未选择</span>
              </div>
              <div class="flex items-center gap-1.5 flex-wrap flex-shrink-0">
                <button onclick="omrAdjustPitch(1)" title="升半音 (+半音)" class="px-2.5 py-1.5 bg-slate-100 hover:bg-slate-200 text-amber-700 text-xs font-mono font-bold rounded-xl border border-slate-200/80 cursor-pointer shadow-2xs transition whitespace-nowrap">♯ +半音</button>
                <button onclick="omrAdjustPitch(-1)" title="降半音 (-半音)" class="px-2.5 py-1.5 bg-slate-100 hover:bg-slate-200 text-amber-700 text-xs font-mono font-bold rounded-xl border border-slate-200/80 cursor-pointer shadow-2xs transition whitespace-nowrap">♭ -半音</button>
                <button onclick="omrAdjustDiatonic(1)" title="向上移动一个音级 (如 1->2)" class="px-2.5 py-1.5 bg-slate-100 hover:bg-slate-200 text-indigo-700 text-xs font-semibold rounded-xl border border-slate-200/80 cursor-pointer shadow-2xs transition whitespace-nowrap">↑ 高一度</button>
                <button onclick="omrAdjustDiatonic(-1)" title="向下移动一个音级 (如 2->1)" class="px-2.5 py-1.5 bg-slate-100 hover:bg-slate-200 text-indigo-700 text-xs font-semibold rounded-xl border border-slate-200/80 cursor-pointer shadow-2xs transition whitespace-nowrap">↓ 低一度</button>
                <button onclick="omrCycleDuration()" title="切换时值 (全/二分/四分/八分)" class="px-2.5 py-1.5 bg-slate-100 hover:bg-slate-200 text-emerald-700 text-xs font-semibold rounded-xl border border-slate-200/80 cursor-pointer shadow-2xs transition whitespace-nowrap">♩ 切换时值</button>
                <button onclick="omrDeleteSelectedNote()" title="删除当前音符" class="px-2.5 py-1.5 bg-rose-50 hover:bg-rose-100 text-rose-600 text-xs font-semibold rounded-xl border border-rose-200 cursor-pointer shadow-2xs transition whitespace-nowrap">🗑️ 删除此音</button>
                <button id="omrDeleteBatchBtn" onclick="omrDeleteSelectedNotes()" title="批量删除框选的音符" class="hidden px-2.5 py-1.5 bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold rounded-xl border border-rose-600 cursor-pointer shadow-2xs transition whitespace-nowrap">🗑️ 删除所选 (<span id="omrSelectedCount">0</span>)</button>
              </div>
            </div>
            <div class="w-full pt-1.5 border-t border-slate-100/90 flex items-center justify-center">
              <button onclick="confirmOmrAndSwitchToJianpu()" class="w-full sm:w-auto px-10 py-2 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-700 hover:to-teal-700 text-white text-xs sm:text-sm font-bold rounded-xl shadow-sm hover:shadow transition flex items-center justify-center space-x-2 cursor-pointer whitespace-nowrap">
                <span>✨ 确认谱面，生成出版级简谱 →</span>
              </button>
            </div>
          </div>
        </div>

"""

    # Insert top_docks_html before 视图 A
    marker_view_a = "        <!-- ======================================================== -->\n        <!-- 视图 A：五线谱原图定位与交互修谱大图工作台"
    if marker_view_a not in content:
        print(f"Error: marker_view_a not found in {filepath}")
        return False
    content = content.replace(marker_view_a, top_docks_html + marker_view_a)

    # Remove extra bottom padding on workspaces & update hint text
    content = content.replace('pb-24 sm:pb-28', 'pb-6 sm:pb-8')
    content = content.replace('核对无误后在底部悬浮栏确认生成简谱', '核对无误后在上方操作栏确认生成简谱')

    # 3. Wrap jianpuSvgContainer with relative wrapper containing floating noteEditorBar
    old_svg_container = """          <!-- SVG 简谱排版容器 (支持自适应与高保真矢量绘制) -->
          <div id="jianpuSvgContainer" class="w-full overflow-x-auto min-h-[300px] flex flex-col items-center justify-center">
            <!-- 动态生成的现代简谱 SVG 将呈现于此 -->
          </div>"""

    new_svg_container = """          <!-- SVG 简谱排版容器 (支持自适应与高保真矢量绘制 + 对应音符正下方浮动编辑栏) -->
          <div id="jianpuScoreWrapper" class="relative w-full">
            <div id="jianpuSvgContainer" class="w-full overflow-x-auto min-h-[300px] flex flex-col items-center justify-center">
              <!-- 动态生成的现代简谱 SVG 将呈现于此 -->
            </div>

            <!-- 点击单个音符后，精准弹出在对应音符正下方的微型编辑栏 -->
            <div id="noteEditorBar" class="hidden absolute z-40 px-3 py-2 bg-white/98 backdrop-blur-xl border border-indigo-300 rounded-2xl flex flex-wrap items-center gap-1.5 shadow-xl shadow-indigo-500/20 max-w-full" style="top: 0; left: 0;">
              <div class="flex items-center space-x-1.5 text-xs font-bold text-indigo-950 flex-shrink-0 pr-1 border-r border-slate-200">
                <span class="w-2 h-2 rounded-full bg-indigo-600"></span>
                <span>#<span id="editNoteIndex" class="font-mono text-indigo-600 font-bold">1</span></span>
                <button onclick="playFromSelectedNote()" class="inline-flex items-center px-2 py-1 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-700 hover:to-teal-700 text-white text-[11px] font-bold rounded-lg shadow-xs transition cursor-pointer whitespace-nowrap" title="从当前选中的音符开始往后播放">
                  <svg class="w-3 h-3 mr-0.5 fill-current" viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg>
                  <span>从此音播放</span>
                </button>
              </div>
              <div class="flex items-center gap-1 flex-wrap">
                <button onclick="adjustSelectedNote('pitch', 1)" class="px-2 py-1 bg-indigo-50/90 hover:bg-indigo-100 text-indigo-700 text-[11px] font-bold rounded-lg border border-indigo-200 cursor-pointer transition whitespace-nowrap">音高+1</button>
                <button onclick="adjustSelectedNote('pitch', -1)" class="px-2 py-1 bg-indigo-50/90 hover:bg-indigo-100 text-indigo-700 text-[11px] font-bold rounded-lg border border-indigo-200 cursor-pointer transition whitespace-nowrap">音高-1</button>
                <button onclick="adjustSelectedNote('octave', 1)" class="px-2 py-1 bg-indigo-50/90 hover:bg-indigo-100 text-indigo-700 text-[11px] font-bold rounded-lg border border-indigo-200 cursor-pointer transition whitespace-nowrap">高八度</button>
                <button onclick="adjustSelectedNote('octave', -1)" class="px-2 py-1 bg-indigo-50/90 hover:bg-indigo-100 text-indigo-700 text-[11px] font-bold rounded-lg border border-indigo-200 cursor-pointer transition whitespace-nowrap">低八度</button>
                <button onclick="adjustSelectedNote('duration', 0.5)" class="px-2 py-1 bg-indigo-50/90 hover:bg-indigo-100 text-indigo-700 text-[11px] font-bold rounded-lg border border-indigo-200 cursor-pointer transition whitespace-nowrap">+半拍</button>
                <button onclick="adjustSelectedNote('duration', -0.5)" class="px-2 py-1 bg-indigo-50/90 hover:bg-indigo-100 text-indigo-700 text-[11px] font-bold rounded-lg border border-indigo-200 cursor-pointer transition whitespace-nowrap">-半拍</button>
                <button onclick="deleteSelectedNote()" class="px-2 py-1 bg-rose-50 hover:bg-rose-100 text-rose-600 text-[11px] font-bold rounded-lg border border-rose-200 cursor-pointer transition whitespace-nowrap">删除</button>
                <button onclick="closeNoteEditor()" class="w-5 h-5 rounded-full bg-slate-100 hover:bg-slate-200 text-slate-500 hover:text-slate-800 text-xs flex items-center justify-center cursor-pointer transition" title="取消选中">&times;</button>
              </div>
            </div>
          </div>"""

    if old_svg_container not in content:
        print(f"Error: old_svg_container not found in {filepath}")
        return False
    content = content.replace(old_svg_container, new_svg_container)

    # 4. Update switchInputTab(tab) to style the 3 prominent top buttons and toggle btnDockDualScore
    old_switch_tab = """    function switchInputTab(tab) {
      const tabAudio = document.getElementById('tabAudio');
      const tabImage = document.getElementById('tabImage');
      const tabXml = document.getElementById('tabXml');
      const panelAudio = document.getElementById('panelAudio');
      const panelImage = document.getElementById('panelImage');
      const panelXml = document.getElementById('panelXml');
      const centerSwitcher = document.getElementById('centerViewSwitcher');

      const inactiveClass = 'py-2 px-1 text-[11px] sm:text-xs font-semibold rounded-lg text-slate-600 hover:text-slate-900 transition-all duration-300 flex items-center justify-center space-x-1 cursor-pointer';

      tabAudio.className = inactiveClass;
      tabImage.className = inactiveClass;
      if (tabXml) tabXml.className = inactiveClass;
      panelAudio.classList.add('hidden');
      panelImage.classList.add('hidden');
      if (panelXml) panelXml.classList.add('hidden');

      if (tab === 'audio') {
        tabAudio.className = 'py-2 px-1 text-[11px] sm:text-xs font-semibold rounded-lg bg-white text-indigo-600 shadow-sm transition-all duration-300 flex items-center justify-center space-x-1 cursor-pointer';
        panelAudio.classList.remove('hidden');
        if (centerSwitcher) centerSwitcher.classList.add('hidden');
        switchCenterView('jianpu');
      } else if (tab === 'image') {
        tabImage.className = 'py-2 px-1 text-[11px] sm:text-xs font-semibold rounded-lg bg-white text-violet-600 shadow-sm transition-all duration-300 flex items-center justify-center space-x-1 cursor-pointer';
        panelImage.classList.remove('hidden');
        // 当左栏处于五线谱识谱时，中间上面才出现切换按钮
        if (centerSwitcher) {
          centerSwitcher.classList.remove('hidden');
          centerSwitcher.classList.add('flex');
        }
        if (STATE.omrData && STATE.omrData.img) {
          switchCenterView('omr');
        }
      } else if (tab === 'xml') {
        if (tabXml) tabXml.className = 'py-2 px-1 text-[11px] sm:text-xs font-semibold rounded-lg bg-white text-emerald-600 shadow-sm transition-all duration-300 flex items-center justify-center space-x-1 cursor-pointer';
        if (panelXml) panelXml.classList.remove('hidden');
        if (centerSwitcher) centerSwitcher.classList.add('hidden');
        switchCenterView('jianpu');
      }
    }"""

    new_switch_tab = """    function switchInputTab(tab) {
      const tabAudio = document.getElementById('tabAudio');
      const tabImage = document.getElementById('tabImage');
      const tabXml = document.getElementById('tabXml');
      const panelAudio = document.getElementById('panelAudio');
      const panelImage = document.getElementById('panelImage');
      const panelXml = document.getElementById('panelXml');
      const centerSwitcher = document.getElementById('centerViewSwitcher');
      const dockDualBtn = document.getElementById('btnDockDualScore');

      const baseInactive = 'group relative flex items-center justify-center sm:justify-start space-x-3.5 px-5 py-3.5 rounded-2xl bg-white/90 hover:bg-white text-slate-700 shadow-sm hover:shadow-md border border-slate-200/80 transition-all duration-300 cursor-pointer text-left';

      if (tabAudio) tabAudio.className = baseInactive + ' hover:text-indigo-700';
      if (tabImage) tabImage.className = baseInactive + ' hover:text-violet-700';
      if (tabXml) tabXml.className = baseInactive + ' hover:text-emerald-700';

      if (panelAudio) panelAudio.classList.add('hidden');
      if (panelImage) panelImage.classList.add('hidden');
      if (panelXml) panelXml.classList.add('hidden');

      if (tab === 'audio') {
        if (tabAudio) tabAudio.className = 'group relative flex items-center justify-center sm:justify-start space-x-3.5 px-5 py-3.5 rounded-2xl bg-gradient-to-r from-indigo-600 to-violet-600 text-white shadow-lg shadow-indigo-500/25 border border-indigo-500/50 transition-all duration-300 cursor-pointer text-left';
        if (panelAudio) panelAudio.classList.remove('hidden');
        if (centerSwitcher) centerSwitcher.classList.add('hidden');
        if (dockDualBtn) dockDualBtn.classList.add('hidden');
        switchCenterView('jianpu');
      } else if (tab === 'image') {
        if (tabImage) tabImage.className = 'group relative flex items-center justify-center sm:justify-start space-x-3.5 px-5 py-3.5 rounded-2xl bg-gradient-to-r from-violet-600 to-fuchsia-600 text-white shadow-lg shadow-violet-500/25 border border-violet-500/50 transition-all duration-300 cursor-pointer text-left';
        if (panelImage) panelImage.classList.remove('hidden');
        if (centerSwitcher) {
          centerSwitcher.classList.remove('hidden');
          centerSwitcher.classList.add('flex');
        }
        if (dockDualBtn) dockDualBtn.classList.remove('hidden');
        if (STATE.omrData && STATE.omrData.img) {
          switchCenterView('omr');
        }
      } else if (tab === 'xml') {
        if (tabXml) tabXml.className = 'group relative flex items-center justify-center sm:justify-start space-x-3.5 px-5 py-3.5 rounded-2xl bg-gradient-to-r from-emerald-600 to-teal-600 text-white shadow-lg shadow-emerald-500/25 border border-emerald-500/50 transition-all duration-300 cursor-pointer text-left';
        if (panelXml) panelXml.classList.remove('hidden');
        if (centerSwitcher) centerSwitcher.classList.add('hidden');
        if (dockDualBtn) dockDualBtn.classList.add('hidden');
        switchCenterView('jianpu');
      }
    }"""

    if old_switch_tab not in content:
        print(f"Error: old_switch_tab not found in {filepath}")
        return False
    content = content.replace(old_switch_tab, new_switch_tab)

    # 5. Update selectNoteForEdit and add positionNoteEditorBar
    old_select_note = """    function selectNoteForEdit(idx) {
      STATE.selectedNoteIdx = idx;
      STATE.selectedNoteIndex = idx;
      const bar = document.getElementById('noteEditorBar');
      if (bar) bar.classList.remove('hidden');
      const idxEl = document.getElementById('editNoteIndex');
      if (idxEl) idxEl.textContent = idx + 1;
      renderJianpuScore();
    }"""

    new_select_note = """    function positionNoteEditorBar(idx) {
      const bar = document.getElementById('noteEditorBar');
      const wrapper = document.getElementById('jianpuScoreWrapper');
      if (!bar || !wrapper || idx < 0) return;

      bar.classList.remove('hidden');
      const tokenEl = document.querySelector(`.note-token-${idx}`);
      if (!tokenEl) return;

      const wrapRect = wrapper.getBoundingClientRect();
      const noteRect = tokenEl.getBoundingClientRect();
      const barWidth = bar.offsetWidth || 420;

      // 定位在对应音符正下方 8px 处，并防止左右边界溢出
      const topPos = Math.max(0, noteRect.bottom - wrapRect.top + 8);
      let leftPos = (noteRect.left + noteRect.width / 2) - wrapRect.left - barWidth / 2;
      leftPos = Math.max(0, Math.min(Math.max(0, wrapRect.width - barWidth), leftPos));

      bar.style.top = `${Math.round(topPos)}px`;
      bar.style.left = `${Math.round(leftPos)}px`;
    }

    function selectNoteForEdit(idx) {
      STATE.selectedNoteIdx = idx;
      STATE.selectedNoteIndex = idx;
      const idxEl = document.getElementById('editNoteIndex');
      if (idxEl) idxEl.textContent = idx + 1;
      renderJianpuScore();
      requestAnimationFrame(() => positionNoteEditorBar(idx));
    }"""

    if old_select_note not in content:
        print(f"Error: old_select_note not found in {filepath}")
        return False
    content = content.replace(old_select_note, new_select_note)

    # Also update adjustSelectedNote to reposition noteEditorBar after re-render
    old_adjust_end = """      renderJianpuScore();
      syncRawTextFromNotes();
    }

    function deleteSelectedNote()"""

    new_adjust_end = """      renderJianpuScore();
      requestAnimationFrame(() => positionNoteEditorBar(idx));
      syncRawTextFromNotes();
    }

    function deleteSelectedNote()"""

    if old_adjust_end in content:
        content = content.replace(old_adjust_end, new_adjust_end)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

    print(f"Successfully updated layout in {filepath}!")
    return True


if __name__ == '__main__':
    targets = ['index.html', 'jianpu_studio.html']
    download_copy = '/Users/oneriver/Downloads/jianpu_studio.html'
    if os.path.exists(download_copy):
        targets.append(download_copy)

    ok = True
    for t in targets:
        if not update_layout(t):
            ok = False

    if ok:
        print("All targets successfully updated!")
        sys.exit(0)
    else:
        sys.exit(1)
