# -*- coding: utf-8 -*-
"""
Accuracy Upgrade v4:
1. Audio:
   - Vocal/melody range prior in Viterbi (MIDI 48..81) to suppress bass accompaniment / extreme harmonic outliers.
   - Transition glide / brief blip merging (< 85ms) between voiced notes to eliminate over-segmentation.
   - Standard musical duration snapping on top of beat-grid timing (prevents odd beat values while keeping zero drift).
2. OMR:
   - Line-removal channel (`lineless`) specifically to recall hollow half/whole notes that morphological erosion erases!
   - Ledger-line / stem verification for notes far outside the staff (eliminates title text, tempo numbers, measure numbers).
   - Strict isolated dot verification (excludes stem columns) to prevent false dotted durations.
"""

import os
import sys

def upgrade_v4(filepath):
    print(f"Upgrading {filepath}...")
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # =========================================================================
    # 1. Audio: Vocal range prior in Viterbi
    # =========================================================================
    old_emission = """          } else {
            const cand = cands[s - 1];
            emissionCost = (1 - cand.clarity) * 1.8 + cand.cmndf * 1.2;
            if (isSilent) emissionCost += 3.5;
          }"""

    new_emission = """          } else {
            const cand = cands[s - 1];
            // 人声/主旋律黄金音域先验 (C3=48 ~ A5=81)，温和抑制伴奏低音贝斯或高频泛音抢占基频
            let rangePenalty = 0;
            if (cand.midi < 48) rangePenalty = Math.min(1.2, (48 - cand.midi) * 0.10);
            else if (cand.midi > 81) rangePenalty = Math.min(1.2, (cand.midi - 81) * 0.10);

            emissionCost = (1 - cand.clarity) * 1.8 + cand.cmndf * 1.2 + rangePenalty;
            if (isSilent) emissionCost += 3.5;
          }"""

    if old_emission not in content:
        print(f"Error: old_emission not found in {filepath}")
        return False
    content = content.replace(old_emission, new_emission)

    # =========================================================================
    # 2. Audio: Merge brief transition glides (< 85ms) & snap to standard musical beats
    # =========================================================================
    old_seg_end = """      if (curSeg) segments.push(curSeg);

      // 量化到绝对节拍网格，消除累积时值漂移
      const quantizedNotes = [];
      let lastEndTick = 0;

      for (const seg of segments) {
        const dur = seg.endTime - seg.startTime;
        if (dur < 0.06) continue;

        const startTick = Math.round(seg.startTime / gridStepSec);
        const endTick = Math.max(startTick + 1, Math.round(seg.endTime / gridStepSec));
        const durationBeats = (endTick - startTick) * STATE.quantGrid;"""

    new_seg_end = """      if (curSeg) segments.push(curSeg);

      // 7.1 合并夹在稳定音符之间的极短咬字滑音/过渡碎音 (< 85ms)
      const mergedSegments = [];
      for (let idx = 0; idx < segments.length; idx++) {
        const seg = segments[idx];
        const dur = seg.endTime - seg.startTime;
        const prev = mergedSegments[mergedSegments.length - 1];
        const next = idx + 1 < segments.length ? segments[idx + 1] : null;

        if (seg.midi > 0 && dur < 0.085 && prev && prev.midi > 0 && next && next.midi > 0) {
          // 归并到音高更接近或持续更长的一侧，避免切出碎片音符
          const distPrev = Math.abs(seg.midi - prev.midi);
          const distNext = Math.abs(seg.midi - next.midi);
          if (distPrev <= distNext) {
            prev.endTime = seg.endTime;
            prev.clarities.push(...seg.clarities);
          } else {
            next.startTime = seg.startTime;
            next.clarities = [...seg.clarities, ...next.clarities];
          }
          continue;
        }
        mergedSegments.push(seg);
      }

      // 量化到绝对节拍网格，并吸附到乐理标准时值，消除累积时值漂移与怪异拍数
      const quantizedNotes = [];
      let lastEndTick = 0;
      const standardBeats = [0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0];

      for (const seg of mergedSegments) {
        const dur = seg.endTime - seg.startTime;
        if (dur < 0.065) continue;

        const startTick = Math.round(seg.startTime / gridStepSec);
        const endTick = Math.max(startTick + 1, Math.round(seg.endTime / gridStepSec));
        const rawDurationBeats = (endTick - startTick) * STATE.quantGrid;

        let durationBeats = rawDurationBeats;
        let minBeatDiff = Infinity;
        for (const sb of standardBeats) {
          if (sb < STATE.quantGrid) continue;
          const diff = Math.abs(rawDurationBeats - sb);
          if (diff < minBeatDiff) {
            minBeatDiff = diff;
            durationBeats = sb;
          }
        }"""

    if old_seg_end not in content:
        print(f"Error: old_seg_end not found in {filepath}")
        return False
    content = content.replace(old_seg_end, new_seg_end)

    # =========================================================================
    # 3. OMR: Hollow notehead recall channel (lineless) + outside-staff noise filter + strict dot check
    # =========================================================================
    old_omr_comp_end = """            if (area >= globalD * globalD * 0.12 && area <= globalD * globalD * 8.0) {
              rawComps.push({ cx, cy, cMinX, cMaxX, cMinY, cMaxY, bw, bh, area, aspect });
            }
          }
        }
      }"""

    new_omr_comp_end = """            if (area >= globalD * globalD * 0.12 && area <= globalD * globalD * 8.0) {
              rawComps.push({ cx, cy, cMinX, cMaxX, cMinY, cMaxY, bw, bh, area, aspect, isHollowCandidate: false });
            }
          }
        }
      }

      // 额外通道：自适应水平谱线剥离，专门召回被形态学腐蚀擦除的空心二分/全音符！
      const lineless = new Uint8Array(binary);
      for (const sys of staffSystems) {
        const halfThick = Math.max(1, Math.ceil(sys.t * 0.85));
        for (const ly of sys.lines) {
          for (let x = 0; x < w; x++) {
            const topOutY = ly - halfThick - 1;
            const botOutY = ly + halfThick + 1;
            const hasAbove = topOutY >= 0 && binary[topOutY * w + x] === 1;
            const hasBelow = botOutY < h && binary[botOutY * w + x] === 1;
            if (!hasAbove && !hasBelow) {
              for (let yy = Math.max(0, ly - halfThick); yy <= Math.min(h - 1, ly + halfThick); yy++) {
                lineless[yy * w + x] = 0;
              }
            }
          }
        }
      }

      // 在去谱线图上剥离细垂直符干，扫描中空椭圆符头
      const visitedHollow = new Uint8Array(w * h);
      for (const sys of staffSystems) {
        const d = sys.d;
        const hxStart = Math.max(0, (sys.firstInk || 0) + Math.round(d * 3.0));
        const hxEnd = Math.min(w - 1, (sys.lastInk || w - 1));
        for (let y = sys.topY; y <= sys.bottomY; y++) {
          for (let x = hxStart; x <= hxEnd; x++) {
            const idx = y * w + x;
            if (lineless[idx] === 1 && !visitedHollow[idx] && opened[idx] === 0) {
              let q = [[x, y]], area = 0, sumX = 0, sumY = 0;
              let cMinX = x, cMaxX = x, cMinY = y, cMaxY = y;
              visitedHollow[idx] = 1;

              while (q.length > 0 && area < d * d * 4.5) {
                const [qx, qy] = q.pop();
                area++;
                sumX += qx;
                sumY += qy;
                if (qx < cMinX) cMinX = qx;
                if (qx > cMaxX) cMaxX = qx;
                if (qy < cMinY) cMinY = qy;
                if (qy > cMaxY) cMaxY = qy;

                for (const [dx, dy] of [[1,0],[-1,0],[0,1],[0,-1]]) {
                  const nx = qx + dx, ny = qy + dy;
                  if (nx >= hxStart && nx <= hxEnd && ny >= sys.topY && ny <= sys.bottomY) {
                    const nIdx = ny * w + nx;
                    if (lineless[nIdx] === 1 && !visitedHollow[nIdx]) {
                      visitedHollow[nIdx] = 1;
                      q.push([nx, ny]);
                    }
                  }
                }
              }

              const bw = cMaxX - cMinX + 1;
              const bh = cMaxY - cMinY + 1;
              const aspect = bw / Math.max(1, bh);
              const cx = Math.round(sumX / area);
              const cy = Math.round(sumY / area);

              // 检查是否为空心椭圆符头 (尺寸吻合符头，且最内芯为显著白空洞)
              if (bw >= d * 0.72 && bw <= d * 1.75 && bh >= d * 0.62 && bh <= d * 1.55 && aspect >= 0.72 && aspect <= 1.80) {
                let innerWhite = 0, innerTotal = 0;
                const irx = Math.max(1, Math.round(d * 0.18));
                const iry = Math.max(1, Math.round(d * 0.16));
                for (let dy = -iry; dy <= iry; dy++) {
                  for (let dx = -irx; dx <= irx; dx++) {
                    const px = cx + dx, py = cy + dy;
                    if (px >= 0 && px < w && py >= 0 && py < h) {
                      innerTotal++;
                      if (lineless[py * w + px] === 0) innerWhite++;
                    }
                  }
                }
                const hollowRatio = innerWhite / Math.max(1, innerTotal);
                if (hollowRatio >= 0.55) {
                  // 避免与已检出的实心符头重复
                  const dup = rawComps.some(rc => Math.hypot(rc.cx - cx, rc.cy - cy) < d * 0.65);
                  if (!dup) {
                    rawComps.push({
                      cx, cy, cMinX, cMaxX, cMinY, cMaxY, bw, bh,
                      area: Math.round(bw * bh * 0.72), // 归一化为实心面积供几何评分
                      aspect,
                      isHollowCandidate: true
                    });
                  }
                }
              }
            }
          }
        }
      }"""

    if old_omr_comp_end not in content:
        print(f"Error: old_omr_comp_end not found in {filepath}")
        return False
    content = content.replace(old_omr_comp_end, new_omr_comp_end)

    # Filter extreme out-of-staff text/tempo numbers (step < -3 or step > 11 without stemSupport)
    old_score_check = """          const scoreObj = computeNoteheadScore(comp, sys, d, stemSupport);
          if (!scoreObj.isNote || scoreObj.confidence < 0.40) {
            continue;
          }

          const step = scoreObj.step;"""

    new_score_check = """          const scoreObj = computeNoteheadScore(comp, sys, d, stemSupport);
          if (!scoreObj.isNote || scoreObj.confidence < 0.40) {
            continue;
          }

          const step = scoreObj.step;
          // 远离五线谱本体 (超出上下加二线范围) 的孤立块若没有符干支撑，几乎必为标题/速度/小节号噪点
          if ((step < -3 || step > 11) && !stemSupport && !comp.isHollowCandidate) {
            continue;
          }"""

    if old_score_check not in content:
        print(f"Error: old_score_check not found in {filepath}")
        return False
    content = content.replace(old_score_check, new_score_check)

    # Combine comp.isHollowCandidate with isHollow check and tighten dot detection
    old_is_hollow = "const isHollow = coreTotal > 0 ? ((coreDark / coreTotal) < 0.48) : false;"
    new_is_hollow = "const isHollow = comp.isHollowCandidate || (coreTotal > 0 ? ((coreDark / coreTotal) < 0.48) : false);"
    if old_is_hollow not in content:
        print(f"Error: old_is_hollow not found in {filepath}")
        return False
    content = content.replace(old_is_hollow, new_is_hollow)

    old_dot_check = """          const dotX0 = comp.cx + Math.round(d * 0.85);
          const dotX1 = comp.cx + Math.round(d * 1.35);"""
    new_dot_check = """          const dotX0 = comp.cx + Math.round(d * 0.95);
          const dotX1 = comp.cx + Math.round(d * 1.40);"""
    content = content.replace(old_dot_check, new_dot_check)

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
        if not upgrade_v4(t):
            ok = False

    if ok:
        print("All targets successfully upgraded!")
        sys.exit(0)
    else:
        sys.exit(1)
