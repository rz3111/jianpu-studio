# -*- coding: utf-8 -*-
"""
UI & OMR Interaction Upgrade v6:
1. Top 3 main buttons made into a sleek 3-pill segmented capsule group whose total width equals the left column (lg:col-span-4 xl:col-span-3).
2. Remove rounded rectangle container around AI Audio Engine visualizer; enhance the 14-bar fluid spectrum wave animation.
3. Move #omrBottomDock back to sticky bottom of center column (with pb-24 sm:pb-28 on centerOmrWorkspace).
4. Fix OMR canvas top clipping by changing `flex items-center justify-center` to `flex flex-col items-center justify-start` on the scrollable container.
5. Change OMR single-note addition from single-click to double-click (`dblclick`) to prevent accidental touches.
6. Remove dual-score button from playbackExportDock and make "双谱对照视听" in #centerViewSwitcher prominent.
"""

import os
import sys

def update_v6(filepath):
    print(f"Updating {filepath}...")
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Enhance fluid visualizer CSS
    old_css = """    /* 高级频谱律动分析动效 (Engine Visualizer) */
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

    new_css = """    /* 高级流光频谱律动分析动效 (Transparent Engine Visualizer) */
    .sound-bar {
      width: 3.5px;
      height: 22px;
      background: linear-gradient(to top, #4f46e5 0%, #8b5cf6 52%, #06b6d4 100%);
      border-radius: 9999px;
      transform-origin: center;
      animation: soundWave 1.15s cubic-bezier(0.4, 0, 0.2, 1) infinite alternate;
      box-shadow: 0 2px 10px rgba(99, 102, 241, 0.30);
    }
    .sound-bar:nth-child(1)  { animation-delay: 0.00s; height: 10px; }
    .sound-bar:nth-child(2)  { animation-delay: 0.14s; height: 18px; }
    .sound-bar:nth-child(3)  { animation-delay: 0.28s; height: 26px; }
    .sound-bar:nth-child(4)  { animation-delay: 0.06s; height: 16px; }
    .sound-bar:nth-child(5)  { animation-delay: 0.36s; height: 30px; }
    .sound-bar:nth-child(6)  { animation-delay: 0.18s; height: 22px; }
    .sound-bar:nth-child(7)  { animation-delay: 0.45s; height: 28px; }
    .sound-bar:nth-child(8)  { animation-delay: 0.10s; height: 18px; }
    .sound-bar:nth-child(9)  { animation-delay: 0.30s; height: 26px; }
    .sound-bar:nth-child(10) { animation-delay: 0.20s; height: 14px; }
    .sound-bar:nth-child(11) { animation-delay: 0.40s; height: 22px; }
    .sound-bar:nth-child(12) { animation-delay: 0.08s; height: 12px; }
    @keyframes soundWave {
      0% { transform: scaleY(0.28); opacity: 0.45; }
      50% { transform: scaleY(0.85); opacity: 0.90; }
      100% { transform: scaleY(1.12); opacity: 1; }
    }"""

    if old_css not in content:
        print(f"Error: old_css not found in {filepath}")
        return False
    content = content.replace(old_css, new_css)

    # 2. Replace top row: 3-pill capsule group (width = left column) + transparent right visualizer
    p_top1 = content.find("    <!-- 顶部主功能模式切换栏 + 右侧 AI 引擎律动面板")
    p_top2 = content.find("    <div class=\"grid grid-cols-1 lg:grid-cols-12 gap-5 xl:gap-6\">")
    if p_top1 == -1 or p_top2 == -1:
        print(f"Error: top row bounds not found in {filepath}")
        return False

    new_top_row = """    <!-- 顶部主功能胶囊切换栏 (总宽度与左侧栏完全一致) + 右侧通透 AI 律动动效 -->
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-5 xl:gap-6 mb-4 items-center animate-fadeInUp">
      <!-- 左侧：三联胶囊主按钮组 (严格对齐左侧栏宽度) -->
      <div class="col-span-12 lg:col-span-4 xl:col-span-3">
        <div class="grid grid-cols-3 bg-white/95 backdrop-blur-md p-1.5 rounded-full border border-slate-200/90 shadow-md shadow-indigo-500/10 gap-1">
          <button id="tabAudio" onclick="switchInputTab('audio')" class="py-2 px-2 text-xs font-bold rounded-full bg-gradient-to-r from-indigo-600 to-violet-600 text-white shadow-sm transition-all duration-300 flex items-center justify-center space-x-1 cursor-pointer whitespace-nowrap">
            <svg class="w-3.5 h-3.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zm12-3c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zM9 10l12-3"/></svg>
            <span>音频转谱</span>
          </button>
          <button id="tabImage" onclick="switchInputTab('image')" class="py-2 px-2 text-xs font-semibold rounded-full text-slate-600 hover:text-violet-700 hover:bg-violet-50/70 transition-all duration-300 flex items-center justify-center space-x-1 cursor-pointer whitespace-nowrap">
            <svg class="w-3.5 h-3.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"/></svg>
            <span>五线谱识谱</span>
          </button>
          <button id="tabXml" onclick="switchInputTab('xml')" class="py-2 px-2 text-xs font-semibold rounded-full text-slate-600 hover:text-emerald-700 hover:bg-emerald-50/70 transition-all duration-300 flex items-center justify-center space-x-1 cursor-pointer whitespace-nowrap" title="导入 MuseScore / Dolce 导出的标准 MusicXML 电子乐谱">
            <svg class="w-3.5 h-3.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
            <span>MusicXML</span>
          </button>
        </div>
      </div>

      <!-- 中间占位留白 -->
      <div class="hidden xl:block xl:col-span-6"></div>

      <!-- 右侧：无外框通透 AI 音律分析动态效果 (直接悬浮于右侧栏上方，无圆角矩形边框) -->
      <div class="col-span-12 lg:col-span-8 xl:col-span-3 flex items-center justify-between lg:justify-end space-x-3.5 px-1">
        <div class="flex items-center space-x-1.5 h-8">
          <div class="sound-bar"></div>
          <div class="sound-bar"></div>
          <div class="sound-bar"></div>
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
        <div class="text-left min-w-0">
          <div class="flex items-center space-x-1.5">
            <span class="w-2 h-2 rounded-full bg-emerald-500 animate-pulse flex-shrink-0"></span>
            <span class="text-[10px] font-bold uppercase tracking-widest text-indigo-600/90">AI AUDIO ENGINE</span>
          </div>
          <div id="engineStatusIndicator" class="text-xs font-semibold text-slate-700 truncate">AI 音律分析引擎已就绪</div>
        </div>
      </div>
    </div>

"""
    content = content[:p_top1] + new_top_row + content[p_top2:]

    # 3. Update switchInputTab JS to use rounded-full capsule classes and remove dockDualBtn references
    old_switch_start = "    function switchInputTab(tab) {"
    old_switch_end = "    function onBpmInput(val) {"
    p_sw1 = content.find(old_switch_start)
    p_sw2 = content.find(old_switch_end)
    if p_sw1 == -1 or p_sw2 == -1:
        print(f"Error: switchInputTab bounds not found in {filepath}")
        return False

    new_switch_fn = """    function switchInputTab(tab) {
      const tabAudio = document.getElementById('tabAudio');
      const tabImage = document.getElementById('tabImage');
      const tabXml = document.getElementById('tabXml');
      const panelAudio = document.getElementById('panelAudio');
      const panelImage = document.getElementById('panelImage');
      const panelXml = document.getElementById('panelXml');
      const centerSwitcher = document.getElementById('centerViewSwitcher');

      const baseInactive = 'py-2 px-2 text-xs font-semibold rounded-full text-slate-600 transition-all duration-300 flex items-center justify-center space-x-1 cursor-pointer whitespace-nowrap';

      if (tabAudio) tabAudio.className = baseInactive + ' hover:text-indigo-700 hover:bg-indigo-50/70';
      if (tabImage) tabImage.className = baseInactive + ' hover:text-violet-700 hover:bg-violet-50/70';
      if (tabXml) tabXml.className = baseInactive + ' hover:text-emerald-700 hover:bg-emerald-50/70';

      if (panelAudio) panelAudio.classList.add('hidden');
      if (panelImage) panelImage.classList.add('hidden');
      if (panelXml) panelXml.classList.add('hidden');

      if (tab === 'audio') {
        if (tabAudio) tabAudio.className = 'py-2 px-2 text-xs font-bold rounded-full bg-gradient-to-r from-indigo-600 to-violet-600 text-white shadow-sm transition-all duration-300 flex items-center justify-center space-x-1 cursor-pointer whitespace-nowrap';
        if (panelAudio) panelAudio.classList.remove('hidden');
        if (centerSwitcher) centerSwitcher.classList.add('hidden');
        switchCenterView('jianpu');
      } else if (tab === 'image') {
        if (tabImage) tabImage.className = 'py-2 px-2 text-xs font-bold rounded-full bg-gradient-to-r from-violet-600 to-fuchsia-600 text-white shadow-sm transition-all duration-300 flex items-center justify-center space-x-1 cursor-pointer whitespace-nowrap';
        if (panelImage) panelImage.classList.remove('hidden');
        if (centerSwitcher) {
          centerSwitcher.classList.remove('hidden');
          centerSwitcher.classList.add('flex');
        }
        if (STATE.omrData && STATE.omrData.img) {
          switchCenterView('omr');
        }
      } else if (tab === 'xml') {
        if (tabXml) tabXml.className = 'py-2 px-2 text-xs font-bold rounded-full bg-gradient-to-r from-emerald-600 to-teal-600 text-white shadow-sm transition-all duration-300 flex items-center justify-center space-x-1 cursor-pointer whitespace-nowrap';
        if (panelXml) panelXml.classList.remove('hidden');
        if (centerSwitcher) centerSwitcher.classList.add('hidden');
        switchCenterView('jianpu');
      }
    }

"""
    content = content[:p_sw1] + new_switch_fn + content[p_sw2:]

    # 4. Make "双谱对照视听" prominent in centerViewSwitcher, remove btnDockDualScore from playbackExportDock,
    #    and move #omrBottomDock to sticky bottom of center column
    old_dual_btn = """          <!-- 右侧：双谱对照视听纯文字按钮 (无图标、纯文字轻量按钮) -->
          <div class="flex items-center pr-2">
            <button onclick="openDualScoreModal()" class="text-xs font-semibold text-slate-600 hover:text-indigo-600 px-3 py-1.5 rounded-xl hover:bg-slate-100 transition cursor-pointer" title="打开简谱与五线谱对照查看、双谱同步视听与播放二级页面">
              双谱对照视听
            </button>
          </div>"""

    new_dual_btn = """          <!-- 右侧：醒目双谱对照视听主按钮 -->
          <div class="flex items-center pr-1">
            <button onclick="openDualScoreModal()" class="inline-flex items-center space-x-1.5 px-4 py-1.5 rounded-full text-xs font-bold bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-700 hover:to-violet-700 text-white shadow-md shadow-indigo-500/25 hover:shadow-indigo-500/40 transition cursor-pointer" title="打开简谱与五线谱对照查看、双谱同步视听与播放二级页面">
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2z"/></svg>
              <span>双谱对照视听</span>
            </button>
          </div>"""

    if old_dual_btn not in content:
        print(f"Error: old_dual_btn not found in {filepath}")
        return False
    content = content.replace(old_dual_btn, new_dual_btn)

    # Remove btnDockDualScore from playbackExportDock
    old_dock_dual = """              <button id="btnDockDualScore" onclick="openDualScoreModal()" class="hidden inline-flex items-center px-2 py-1.5 text-xs font-bold text-indigo-700 bg-indigo-50/90 hover:bg-indigo-100/90 rounded-xl transition border border-indigo-200/80 shadow-2xs cursor-pointer whitespace-nowrap flex-shrink-0" title="打开简谱与五线谱对照查看与同步播放二级页面">
                <svg class="w-3.5 h-3.5 mr-1 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2z"/></svg>
                <span>双谱对照</span>
              </button>\n"""
    if old_dock_dual not in content:
        print(f"Error: old_dock_dual not found in {filepath}")
        return False
    content = content.replace(old_dock_dual, "")

    # Extract #omrBottomDock from top docks and place at sticky bottom of center column
    omr_dock_start_marker = "          <!-- 2. 五线谱交互修谱操作栏 (处于五线谱修谱时在上方展示) -->"
    omr_dock_end_marker = "        <!-- ======================================================== -->\n        <!-- 视图 A：五线谱原图定位与交互修谱大图工作台"
    p_omr1 = content.find(omr_dock_start_marker)
    p_omr2 = content.find(omr_dock_end_marker)
    if p_omr1 == -1 or p_omr2 == -1:
        print(f"Error: omrBottomDock markers not found in {filepath}")
        return False

    omr_dock_block = content[p_omr1:p_omr2].rstrip()
    # Strip trailing </div> of top sticky wrapper and keep it on top wrapper
    # Top wrapper ends with `        </div>` right before p_omr2
    content = content[:p_omr1] + "        </div>\n\n" + content[p_omr2:]

    # Clean up omr_dock_block (it currently has trailing `        </div>` from top wrapper)
    if omr_dock_block.endswith("        </div>"):
        omr_dock_block = omr_dock_block[:-len("        </div>")].rstrip()
    omr_dock_block = omr_dock_block.replace("处于五线谱修谱时在上方展示", "处于五线谱修谱时固定悬浮在中间底部")

    # Insert omr_dock_block inside sticky bottom wrapper before right column
    p_right = content.find("      <!-- ======================================================== -->\n      <!-- 右侧：“乐理参数")
    if p_right == -1:
        print(f"Error: right column marker not found in {filepath}")
        return False

    # Note: right before p_right is the closing `      </div>` of center column
    p_center_close = content.rfind("      </div>", 0, p_right)
    bottom_omr_wrapper = f"""        <!-- 五线谱交互修谱底部固定悬浮栏 -->
        <div class="sticky bottom-4 z-40 w-full pointer-events-auto">
{omr_dock_block}
        </div>\n\n"""
    content = content[:p_center_close] + bottom_omr_wrapper + content[p_center_close:]

    # Restore pb-24 sm:pb-28 on centerOmrWorkspace so bottom dock doesn't cover last line, and update hint text
    content = content.replace(
        '<div id="centerOmrWorkspace" class="hidden art-glass rounded-2xl p-5 sm:p-7 flex-1 flex flex-col space-y-4 animate-fadeInUp pb-6 sm:pb-8">',
        '<div id="centerOmrWorkspace" class="hidden art-glass rounded-2xl p-5 sm:p-7 flex-1 flex flex-col space-y-4 animate-fadeInUp pb-28 sm:pb-32">'
    )
    content = content.replace("核对无误后在上方操作栏确认生成简谱", "核对无误后在底部悬浮栏确认生成简谱")

    # 5. Fix OMR canvas top clipping (remove flex items-center justify-center on overflow-auto)
    old_canvas_wrap = '<div class="w-full min-h-[400px] max-h-[680px] overflow-auto bg-slate-900/5 rounded-2xl border border-slate-200/90 p-4 flex items-center justify-center shadow-inner relative group select-none">'
    new_canvas_wrap = '<div class="w-full min-h-[400px] max-h-[720px] overflow-auto bg-slate-900/5 rounded-2xl border border-slate-200/90 p-4 flex flex-col items-center justify-start shadow-inner relative group select-none">'
    if old_canvas_wrap not in content:
        print(f"Error: old_canvas_wrap not found in {filepath}")
        return False
    content = content.replace(old_canvas_wrap, new_canvas_wrap)

    # 6. Change OMR single click add note -> double click (`dblclick`), update guide text
    content = content.replace("点击空白区域直接补音", "双击空白区域补加单音")

    old_mouseup_add = """          if (dragDist < 8) {
            // 位移小于 8px：判定为单次点击，在五线谱上补加单音
            addSingleNoteAt(sb.startX, sb.startY);
          } else if (boxW >= 8 && boxH >= 8) {"""

    new_mouseup_add = """          if (dragDist < 8) {
            // 单击空白处不再自动添加音符（防止误触），仅清除选中状态；双击空白处才补加单音
            STATE.omrData.selectedNoteIndex = null;
            STATE.omrData.selectedNoteIndices = [];
            updateOmrToolbarBadge();
          } else if (boxW >= 8 && boxH >= 8) {"""

    if old_mouseup_add not in content:
        print(f"Error: old_mouseup_add not found in {filepath}")
        return False
    content = content.replace(old_mouseup_add, new_mouseup_add)

    # Add dblclick listener right after mouseup listener
    old_after_mouseup = """          renderOmrCanvas();
        }
      });"""

    new_after_mouseup = """          renderOmrCanvas();
        }
      });

      // 双击空白区域精准补加单音 (避免单击误触)
      canvas.addEventListener('dblclick', (e) => {
        if (!STATE.omrData || !STATE.omrData.notes) return;
        const coords = getCanvasCoords(e);
        const hitIdx = STATE.omrData.notes.findIndex(n => {
          const b = n.box;
          return coords.x >= b.x - 4 && coords.x <= b.x + b.w + 4 && coords.y >= b.y - 4 && coords.y <= b.y + b.h + 4;
        });
        if (hitIdx === -1) {
          addSingleNoteAt(coords.x, coords.y);
          renderOmrCanvas();
        }
      });"""

    if old_after_mouseup not in content:
        print(f"Error: old_after_mouseup not found in {filepath}")
        return False
    content = content.replace(old_after_mouseup, new_after_mouseup, 1)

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
        if not update_v6(t):
            ok = False

    if ok:
        print("All targets successfully updated!")
        sys.exit(0)
    else:
        sys.exit(1)
