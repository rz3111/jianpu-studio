# -*- coding: utf-8 -*-
"""
Accuracy Upgrade v3 (inspired by pYIN, Basic Pitch, SuperFlux, oemer, Audiveris):
1. Audio:
   - Low-pass smoothed waveform for YIN pitch detection (reduces sibilance/harmonic octave errors),
     while keeping pre-emphasized hfRms for spectral flux onset detection.
   - SuperFlux-style 4-frame local baseline for onset candidate detection & proper cooldown.
   - Post-AUTO-key-detection scale snapping calibration so AUTO key mode properly snaps notes.
2. OMR:
   - Dynamic header boundary detection (clef + keySig + timeSig) to eliminate false positives near clefs/time signatures.
   - Line-aware hollow notehead detection (excludes horizontal staff/ledger line thickness when checking core hollowness).
   - Bidirectional stem/beam duration detection (supports both stem-up and stem-down eighth/sixteenth notes).
   - Unit-size (d) splitting for glued two-note chords / dense pairs with stem support (never splitting long beams).
"""

import os
import sys

def upgrade_file(filepath):
    print(f"Upgrading {filepath}...")
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # =========================================================================
    # 1. Audio Upgrades in runAudioTranscription
    # =========================================================================
    old_audio_loop_start = """      // 1. 前置滤波预处理 (Pre-emphasis 预加重高通滤波，消除低频喷麦底噪与麦克风直流偏置)
      const filteredData = new Float32Array(maxSamples);
      filteredData[0] = channelData[0];
      for (let i = 1; i < maxSamples; i++) {
        filteredData[i] = channelData[i] - 0.95 * channelData[i - 1];
      }"""

    new_audio_loop_start = """      // 1. 双通道预处理 (借鉴 pYIN & SuperFlux)：
      // - filteredData (Pre-emphasis 高通): 专用于高频频谱通量 (Spectral Flux) 起音检测
      // - pitchData (简易低通平滑): 抑制 >2.5kHz 齿音与高频噪声，显著降低 YIN 八度跳变率
      const filteredData = new Float32Array(maxSamples);
      const pitchData = new Float32Array(maxSamples);
      filteredData[0] = channelData[0];
      pitchData[0] = channelData[0];
      for (let i = 1; i < maxSamples; i++) {
        filteredData[i] = channelData[i] - 0.95 * channelData[i - 1];
        const prev = channelData[i - 1];
        const curr = channelData[i];
        const next = i + 1 < maxSamples ? channelData[i + 1] : curr;
        pitchData[i] = 0.25 * prev + 0.50 * curr + 0.25 * next;
      }"""

    if old_audio_loop_start not in content:
        print(f"Error: old_audio_loop_start not found in {filepath}")
        return False
    content = content.replace(old_audio_loop_start, new_audio_loop_start)

    old_frame_extract = """        const slice = channelData.subarray(i, i + frameSize);
        const filtSlice = filteredData.subarray(i, i + frameSize);
        let sumSq = 0;
        let filtSumSq = 0;
        for (let j = 0; j < frameSize; j += 2) {
          sumSq += slice[j] * slice[j];
          filtSumSq += filtSlice[j] * filtSlice[j];
        }
        const rms = Math.sqrt((sumSq * 2) / frameSize);
        const hfRms = Math.sqrt((filtSumSq * 2) / frameSize);
        const time = i / sampleRate;

        // 提取每帧 3~5 个候选音高
        const candidates = rms >= silenceThreshold ? detectPitchYINCandidates(filtSlice, sampleRate, rms) : [];

        // 复合起音特征：能量骤升 + 频谱高频通量 (Spectral Flux)
        const energyDelta = Math.max(0, rms - prevRms);
        const hfDelta = Math.max(0, hfRms - prevHfRms);
        const isEnergyOnset = rms > silenceThreshold && rms > prevRms * onsetFactor && prevRms > 0.001;
        const isFluxOnset = hfRms > prevHfRms * (onsetFactor * 1.08) && rms > silenceThreshold * 1.2;
        
        // 起音冷却保护 (至少 80ms)
        const cooldownOk = (time - lastOnsetTime) >= 0.08;
        const candidateOnset = cooldownOk && (isEnergyOnset || isFluxOnset);

        rawFrames.push({
          time,
          rms,
          energy: rms,
          hfRms,
          energyDelta,
          hfDelta,
          candidateOnset,
          candidates
        });"""

    new_frame_extract = """        const slice = channelData.subarray(i, i + frameSize);
        const filtSlice = filteredData.subarray(i, i + frameSize);
        const pitchSlice = pitchData.subarray(i, i + frameSize);
        let sumSq = 0;
        let filtSumSq = 0;
        for (let j = 0; j < frameSize; j += 2) {
          sumSq += slice[j] * slice[j];
          filtSumSq += filtSlice[j] * filtSlice[j];
        }
        const rms = Math.sqrt((sumSq * 2) / frameSize);
        const hfRms = Math.sqrt((filtSumSq * 2) / frameSize);
        const time = i / sampleRate;

        // 使用低通平滑后的波形提取 3~5 个候选音高，减少谐波毛刺与八度误判
        const candidates = rms >= silenceThreshold ? detectPitchYINCandidates(pitchSlice, sampleRate, rms) : [];

        // SuperFlux 思想：对比前 4 帧局部均值基线，抗轻微抖动
        let localBaseRms = prevRms;
        let localBaseHf = prevHfRms;
        const histCount = Math.min(4, rawFrames.length);
        if (histCount > 0) {
          let sumR = 0, sumH = 0;
          for (let k = rawFrames.length - histCount; k < rawFrames.length; k++) {
            sumR += rawFrames[k].rms;
            sumH += rawFrames[k].hfRms;
          }
          localBaseRms = sumR / histCount;
          localBaseHf = sumH / histCount;
        }

        const energyDelta = Math.max(0, rms - localBaseRms);
        const hfDelta = Math.max(0, hfRms - localBaseHf);
        const isEnergyOnset = rms > silenceThreshold && rms > localBaseRms * onsetFactor && localBaseRms > 0.001;
        const isFluxOnset = hfRms > localBaseHf * (onsetFactor * 1.10) && rms > silenceThreshold * 1.15;
        const candidateOnset = isEnergyOnset || isFluxOnset;

        rawFrames.push({
          time,
          rms,
          energy: rms,
          hfRms,
          energyDelta,
          hfDelta,
          candidateOnset,
          candidates
        });"""

    if old_frame_extract not in content:
        print(f"Error: old_frame_extract not found in {filepath}")
        return False
    content = content.replace(old_frame_extract, new_frame_extract)

    # Fix onset cooldown check in step 5 + store rawMidi + AUTO key post-snapping
    old_onset_confirm = """        if (rf.candidateOnset) {
          // 连续 2~3 帧持续发声确认
          const hasSustain = (idx + 1 < rawFrames.length && rawFrames[idx + 1].rms >= silenceThreshold * 0.8) &&
                             (idx + 2 < rawFrames.length && rawFrames[idx + 2].rms >= silenceThreshold * 0.7);
          if (hasSustain) {
            isOnset = true;
            lastOnsetTime = rf.time;
            onsetTimes.push(rf.time);
          }
        }"""

    new_onset_confirm = """        if (rf.candidateOnset && (rf.time - lastOnsetTime) >= 0.085) {
          // 连续 2~3 帧持续发声确认 (过滤辅音、呼吸声与爆破音)
          const hasSustain = (idx + 1 < rawFrames.length && rawFrames[idx + 1].rms >= silenceThreshold * 0.8) &&
                             (idx + 2 < rawFrames.length && rawFrames[idx + 2].rms >= silenceThreshold * 0.7);
          if (hasSustain) {
            isOnset = true;
            lastOnsetTime = rf.time;
            onsetTimes.push(rf.time);
          }
        }"""

    if old_onset_confirm not in content:
        print(f"Error: old_onset_confirm not found in {filepath}")
        return False
    content = content.replace(old_onset_confirm, new_onset_confirm)

    old_quant_push = """          // 调式吸附
          const activeScaleMode = document.getElementById('selectKey')?.value === 'AUTO' ? 'chromatic' : STATE.scaleMode;
          const snappedMidi = snapPitchToScale(seg.rawMidi > 0 ? seg.rawMidi : seg.midi, STATE.key, activeScaleMode);

          quantizedNotes.push({
            midi: snappedMidi,
            duration: durationBeats,
            isRest: false,
            confidence: noteConfidence,
            startTime: seg.startTime,
            endTime: seg.endTime,
            pitchConfidence,
            onsetConfidence
          });"""

    new_quant_push = """          // 调式吸附 (保留 rawMidi 用于 AUTO 定调后的二次精确吸附)
          const rawM = seg.rawMidi > 0 ? seg.rawMidi : seg.midi;
          const activeScaleMode = document.getElementById('selectKey')?.value === 'AUTO' ? 'chromatic' : STATE.scaleMode;
          const snappedMidi = snapPitchToScale(rawM, STATE.key, activeScaleMode);

          quantizedNotes.push({
            midi: snappedMidi,
            rawMidi: rawM,
            duration: durationBeats,
            isRest: false,
            confidence: noteConfidence,
            startTime: seg.startTime,
            endTime: seg.endTime,
            pitchConfidence,
            onsetConfidence
          });"""

    if old_quant_push not in content:
        print(f"Error: old_quant_push not found in {filepath}")
        return False
    content = content.replace(old_quant_push, new_quant_push)

    old_auto_key = """      if (document.getElementById('selectKey')?.value === 'AUTO') {
        STATE.key = detectBestKey(STATE.notes);
      }"""

    new_auto_key = """      if (document.getElementById('selectKey')?.value === 'AUTO') {
        STATE.key = detectBestKey(STATE.notes);
        // AUTO 定调完成后，按用户选择的调式对音符执行二次校准吸附，消除跑调临时升降号
        if (STATE.scaleMode !== 'chromatic') {
          STATE.notes.forEach(n => {
            if (!n.isRest && n.midi > 0) {
              n.midi = snapPitchToScale(n.rawMidi || n.midi, STATE.key, STATE.scaleMode);
            }
          });
        }
      }"""

    if old_auto_key not in content:
        print(f"Error: old_auto_key not found in {filepath}")
        return False
    content = content.replace(old_auto_key, new_auto_key)

    # =========================================================================
    # 2. OMR Upgrades in processSheetImage
    # =========================================================================
    old_omr_loop = """      staffSystems.forEach((sys, sysIdx) => {
        const d = sys.d;
        const bottomLineY = sys.lines[4];
        const isTreble = sys.clef === 'treble';
        const bottomDiatonic = isTreble ? 2 : 4; // E4 (treble) vs G2 (bass)
        const baseOct = isTreble ? 4 : 2;

        const leftBound = Number.isFinite(sys.leftX) ? sys.leftX : Math.round(d * 3.4);
        const rightBound = Number.isFinite(sys.rightX) ? sys.rightX : w - Math.round(d * 0.5);

        const sysComps = rawComps.filter(c => {
          return c.cx >= leftBound && c.cx <= rightBound && c.cy >= sys.topY && c.cy <= sys.bottomY;
        });

        const sysNotes = [];
        for (const comp of sysComps) {
          // 符干垂直支撑检查
          let stemSupport = false;
          const sx = comp.cx;
          for (let sy = comp.cy - Math.round(d * 3.0); sy <= comp.cy + Math.round(d * 3.0); sy++) {
            if (sy >= 0 && sy < h && binary[sy * w + sx] === 1 && Math.abs(sy - comp.cy) > d * 0.6) {
              stemSupport = true;
              break;
            }
          }

          const scoreObj = computeNoteheadScore(comp, sys, d, stemSupport);
          if (!scoreObj.isNote || scoreObj.confidence < 0.40) {
            continue; // 彻底排除符杠、谱号、小节线与无效噪点！
          }

          const step = scoreObj.step;
          const totalDiatonic = bottomDiatonic + step;
          const octOffset = Math.floor(totalDiatonic / 7);
          const deg = ((totalDiatonic % 7) + 7) % 7;
          const midi = (baseOct + octOffset + 1) * 12 + diatonicSemitones[deg];

          // 第一层：判断实心/空心
          let coreDark = 0, coreTotal = 0;
          const crx = Math.max(2, Math.round(d * 0.25));
          const cry = Math.max(2, Math.round(d * 0.20));
          for (let dy = -cry; dy <= cry; dy++) {
            for (let dx = -crx; dx <= crx; dx++) {
              const px = comp.cx + dx, py = comp.cy + dy;
              if (px >= 0 && px < w && py >= 0 && py < h) {
                coreTotal++;
                if (binary[py * w + px] === 1) coreDark++;
              }
            }
          }
          const isHollow = (coreDark / Math.max(1, coreTotal)) < 0.45;

          // 第二层：符干与横梁时值检测
          let duration = isHollow ? (stemSupport ? 2 : 4) : 1;
          if (!isHollow && stemSupport) {
            let beamCount = 0;
            const topCheckY = comp.cy - Math.round(d * 3.0);
            if (topCheckY >= 0) {
              let darkH = 0;
              for (let bx = comp.cx - Math.round(d * 0.8); bx <= comp.cx + Math.round(d * 0.8); bx++) {
                if (bx >= 0 && bx < w && binary[topCheckY * w + bx]) darkH++;
              }
              if (darkH >= d * 1.0) beamCount = 1;
            }
            if (beamCount === 1) duration = 0.5; // 八分音符
          }

          // 第三层：附点检测
          let hasDot = false;
          let dotDark = 0;
          const dotX0 = comp.cx + Math.round(d * 0.8);
          const dotX1 = comp.cx + Math.round(d * 1.5);
          for (let dy = -Math.round(d * 0.25); dy <= Math.round(d * 0.25); dy++) {
            for (let dx = dotX0; dx <= dotX1; dx++) {
              const py = comp.cy + dy;
              if (dx >= 0 && dx < w && py >= 0 && py < h && binary[py * w + dx]) {
                dotDark++;
              }
            }
          }
          if (dotDark >= 2 && dotDark <= d * d * 0.35) {
            hasDot = true;
            duration *= 1.5;
          }

          sysNotes.push({
            id: globalNoteId++,
            x: comp.cx,
            y: comp.cy,
            midi,
            duration,
            isRest: false,
            step,
            sysIdx,
            clef: sys.clef,
            staffIndex: sysIdx,
            staffPosition: step,
            symbolType: 'notehead',
            confidence: scoreObj.confidence,
            scores: scoreObj.scores,
            hasDot,
            box: {
              x: Math.round(comp.cx - d * 0.6),
              y: Math.round(bottomLineY - step * (d / 2) - d * 0.55),
              w: Math.round(d * 1.2),
              h: Math.round(d * 1.1)
            }
          });
        }"""

    new_omr_loop = """      staffSystems.forEach((sys, sysIdx) => {
        const d = sys.d;
        const bottomLineY = sys.lines[4];
        const isTreble = sys.clef === 'treble';
        const bottomDiatonic = isTreble ? 2 : 4; // E4 (treble) vs G2 (bass)
        const baseOct = isTreble ? 4 : 2;

        // 动态谱头区 (Header) 边界：结合谱号、拍号和首个小节线自适应推算，避免谱号/拍号旁误检
        const baseLeft = Number.isFinite(sys.leftX) ? sys.leftX : Math.round(d * 3.4);
        const sysRegionComps = rawComps.filter(c => c.cy >= sys.topY && c.cy <= sys.bottomY);
        let dynamicHeaderEnd = baseLeft;
        const maxHeaderSearch = (sys.firstInk || 0) + d * 7.2;
        for (const hc of sysRegionComps) {
          if (hc.cx >= (sys.firstInk || 0) && hc.cx <= maxHeaderSearch) {
            const isClefOrTime = (hc.bh >= d * 1.65 && hc.bw >= d * 0.55);
            if (isClefOrTime && hc.cMaxX + d * 0.35 > dynamicHeaderEnd) {
              dynamicHeaderEnd = Math.min(maxHeaderSearch, Math.round(hc.cMaxX + d * 0.35));
            }
          }
        }
        sys.leftX = dynamicHeaderEnd;

        const leftBound = dynamicHeaderEnd;
        const rightBound = Number.isFinite(sys.rightX) ? sys.rightX : w - Math.round(d * 0.5);

        const sysComps = sysRegionComps.filter(c => {
          return c.cx >= leftBound && c.cx <= rightBound;
        });

        // 粘连双符头 / 二度音程和弦智能拆分 (借鉴 oemer Unit-Size Splitting)
        const expandedComps = [];
        for (const comp of sysComps) {
          // 检查是否有垂直符干支撑（只有连着符干的轻微粘连块才拆分，长符杠绝不拆）
          let hasStem = false;
          for (let dx = -Math.round(d * 0.7); dx <= Math.round(d * 0.7); dx += 2) {
            const sx = comp.cx + dx;
            if (sx < 0 || sx >= w) continue;
            for (let sy = comp.cy - Math.round(d * 2.8); sy <= comp.cy + Math.round(d * 2.8); sy++) {
              if (sy >= 0 && sy < h && binary[sy * w + sx] === 1 && Math.abs(sy - comp.cy) > d * 0.65) {
                hasStem = true;
                break;
              }
            }
            if (hasStem) break;
          }

          if (hasStem && comp.bw >= d * 1.65 && comp.bw <= d * 2.75 && comp.bh >= d * 0.60 && comp.bh <= d * 1.55) {
            // 水平粘连双符头
            const halfW = Math.round(comp.bw * 0.5);
            expandedComps.push({ ...comp, cx: Math.round(comp.cMinX + halfW * 0.5), bw: halfW, area: Math.round(comp.area * 0.5), aspect: halfW / Math.max(1, comp.bh) });
            expandedComps.push({ ...comp, cx: Math.round(comp.cMaxX - halfW * 0.5), bw: halfW, area: Math.round(comp.area * 0.5), aspect: halfW / Math.max(1, comp.bh) });
          } else if (hasStem && comp.bh >= d * 1.55 && comp.bh <= d * 2.50 && comp.bw >= d * 0.60 && comp.bw <= d * 1.55) {
            // 垂直二度音程双符头
            const halfH = Math.round(comp.bh * 0.5);
            expandedComps.push({ ...comp, cy: Math.round(comp.cMinY + halfH * 0.5), bh: halfH, area: Math.round(comp.area * 0.5), aspect: comp.bw / Math.max(1, halfH) });
            expandedComps.push({ ...comp, cy: Math.round(comp.cMaxY - halfH * 0.5), bh: halfH, area: Math.round(comp.area * 0.5), aspect: comp.bw / Math.max(1, halfH) });
          } else {
            expandedComps.push(comp);
          }
        }

        const sysNotes = [];
        for (const comp of expandedComps) {
          // 符干垂直支撑检查 (检查左右两侧边缘，因为符干贴在符头左/右边缘)
          let stemSupport = false;
          let stemDir = 0; // 1 = 向上, -1 = 向下
          for (const offset of [0, -Math.round(d * 0.45), Math.round(d * 0.45)]) {
            const sx = comp.cx + offset;
            if (sx < 0 || sx >= w) continue;
            let upRun = 0, downRun = 0;
            for (let sy = comp.cy - Math.round(d * 0.6); sy >= Math.max(0, comp.cy - Math.round(d * 3.2)); sy--) {
              if (binary[sy * w + sx] === 1) upRun++;
            }
            for (let sy = comp.cy + Math.round(d * 0.6); sy <= Math.min(h - 1, comp.cy + Math.round(d * 3.2)); sy++) {
              if (binary[sy * w + sx] === 1) downRun++;
            }
            if (upRun >= d * 1.2) { stemSupport = true; stemDir = 1; break; }
            if (downRun >= d * 1.2) { stemSupport = true; stemDir = -1; break; }
          }

          const scoreObj = computeNoteheadScore(comp, sys, d, stemSupport);
          if (!scoreObj.isNote || scoreObj.confidence < 0.40) {
            continue;
          }

          const step = scoreObj.step;
          const totalDiatonic = bottomDiatonic + step;
          const octOffset = Math.floor(totalDiatonic / 7);
          const deg = ((totalDiatonic % 7) + 7) % 7;
          const midi = (baseOct + octOffset + 1) * 12 + diatonicSemitones[deg];

          // 第一层：穿线感知实心/空心判定 (在线上的音符排除中心水平穿线像素，避免空心二分音符误判成实心)
          let coreDark = 0, coreTotal = 0;
          const crx = Math.max(2, Math.round(d * 0.25));
          const cry = Math.max(2, Math.round(d * 0.22));
          const isOnLine = (Math.abs(step) % 2 === 0);
          const skipCenterBand = isOnLine ? Math.max(1, Math.ceil(sys.t * 0.65)) : 0;

          for (let dy = -cry; dy <= cry; dy++) {
            if (isOnLine && Math.abs(dy) <= skipCenterBand) continue;
            for (let dx = -crx; dx <= crx; dx++) {
              const px = comp.cx + dx, py = comp.cy + dy;
              if (px >= 0 && px < w && py >= 0 && py < h) {
                coreTotal++;
                if (binary[py * w + px] === 1) coreDark++;
              }
            }
          }
          const isHollow = (coreDark / Math.max(1, coreTotal)) < 0.45;

          // 第二层：双向符干与单/双符杠时值检测 (支持向上与向下符干，区分四分/八分/十六分)
          let duration = isHollow ? (stemSupport ? 2 : 4) : 1;
          if (!isHollow && stemSupport) {
            let beamCount = 0;
            const dirSign = stemDir !== 0 ? -stemDir : -1; // stemDir=1 向上则 y 减小
            const checkRadii = [2.6, 3.3];
            for (const rad of checkRadii) {
              const checkY = comp.cy + Math.round(dirSign * d * rad);
              if (checkY >= 0 && checkY < h) {
                let darkH = 0;
                for (let bx = comp.cx - Math.round(d * 0.75); bx <= comp.cx + Math.round(d * 0.75); bx++) {
                  if (bx >= 0 && bx < w && binary[checkY * w + bx]) darkH++;
                }
                if (darkH >= d * 0.95) beamCount++;
              }
            }
            if (beamCount >= 2) duration = 0.25;
            else if (beamCount === 1) duration = 0.5;
          }

          // 第三层：附点检测
          let hasDot = false;
          let dotDark = 0;
          const dotX0 = comp.cx + Math.round(d * 0.8);
          const dotX1 = comp.cx + Math.round(d * 1.5);
          for (let dy = -Math.round(d * 0.25); dy <= Math.round(d * 0.25); dy++) {
            for (let dx = dotX0; dx <= dotX1; dx++) {
              const py = comp.cy + dy;
              if (dx >= 0 && dx < w && py >= 0 && py < h && binary[py * w + dx]) {
                dotDark++;
              }
            }
          }
          if (dotDark >= 2 && dotDark <= d * d * 0.35) {
            hasDot = true;
            duration *= 1.5;
          }

          sysNotes.push({
            id: globalNoteId++,
            x: comp.cx,
            y: comp.cy,
            midi,
            duration,
            isRest: false,
            step,
            sysIdx,
            clef: sys.clef,
            staffIndex: sysIdx,
            staffPosition: step,
            symbolType: 'notehead',
            confidence: scoreObj.confidence,
            scores: scoreObj.scores,
            hasDot,
            box: {
              x: Math.round(comp.cx - d * 0.6),
              y: Math.round(bottomLineY - step * (d / 2) - d * 0.55),
              w: Math.round(d * 1.2),
              h: Math.round(d * 1.1)
            }
          });
        }"""

    if old_omr_loop not in content:
        print(f"Error: old_omr_loop not found in {filepath}")
        return False
    content = content.replace(old_omr_loop, new_omr_loop)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

    print(f"Successfully upgraded {filepath}!")
    return True


if __name__ == '__main__':
    targets = ['index.html', 'jianpu_studio.html']
    download_copy = '/Users/oneriver/Downloads/jianpu_studio.html'
    if os.path.exists(download_copy):
        targets.append(download_copy)

    ok = True
    for t in targets:
        if not upgrade_file(t):
            ok = False

    if ok:
        print("All files upgraded successfully!")
        sys.exit(0)
    else:
        sys.exit(1)
