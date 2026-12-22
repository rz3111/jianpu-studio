# 简谱工坊 · Jianpu Studio

> 现代艺术智能转谱工坊 · 浏览器开箱即用的“哼唱转简谱 + 五线谱图片光学识谱 (OMR) + 简谱排版试听一体化引擎”

[![Online Demo](https://img.shields.io/badge/Online%20Demo-Live%20Preview-brightgreen.svg)](https://rz3111.github.io/jianpu-studio/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Pure Frontend](https://img.shields.io/badge/Stack-Pure%20HTML%2FJS%2FCSS-emerald.svg)](index.html)
[![Web Audio API](https://img.shields.io/badge/Web%20Audio-Powered-indigo.svg)](index.html)
[![Version](https://img.shields.io/badge/version-v3.0-violet.svg)](CHANGELOG.md)

**简谱工坊 (Jianpu Studio)** 是一款专为中国音乐爱好者、民乐演奏者、流行弹唱歌手与音乐教师打造的现代开源音乐转谱工作站。无需安装复杂环境、无需后端服务器，一个 HTML 单文件在浏览器中即可运行。

### 🆕 v3.0：全新界面 + 识别准确率大升级（2026-12-21）

- **全新界面**：Apple 液态玻璃风格、简化布局、AI 引擎运行动效。
- **五线谱识别**：扫描谱旋律 F1 72 → 90，支持 C / ¢ 拍号，临时记号、调号、拍号识别更准。
- **音频转谱**：自动识别拍号（3/4、6/8、弱起）与速度，新增 ½× / 2× 速度按钮，定调更准。

### v2.2：带伴奏歌曲人声识别 + 高精度模式（2026-12-16）

- **带伴奏歌曲**：立体声中置提取 + 人声旋律跟踪，自动识别区分清唱 / 带伴奏歌曲 / 钢琴。
- **🧠 高精度模式（可选）**：浏览器内 AI 人声分离（Spleeter），真实歌曲人声旋律 F1 再提升；单声道 / 现场录音会提示开启。
- **五线谱**：谱线上的二分音符不再丢失；谱号默认「自动」。

| 测试 | 旧版 | v2.1 | v2.2 |
|---|---|---|---|
| 五线谱：真实印刷钢琴谱（41 小节，二分音符多），旋律音高 F1 | – | 96.2% | **99.3%** |
| 音频：16 个标准答案用例，音符 F1 | 52% | 96.5% | **96.5%** |
| 音频：5 首合成带伴奏歌曲，音符 F1（标准 / 高精度模式） | – | 9.4% | **57.1% / 81.5%** |
| 音频：真实带伴奏流行歌曲人声旋律 F1（标准 / 高精度，近似参考） | 14% | 22% | **40% / 55%** |
| 音频：真实现场录音（双单声道）人声旋律 F1（标准 / 高精度，近似参考） | – | – | 24% / **38.5%** |

### v2.1：识别准确率大升级（2026-12-16）

| 测试 | 旧版 | v2.1 |
|---|---|---|
| 五线谱：巴赫大提琴组曲第一前奏曲，音高 F1 | 4.9% | **100%** |
| 五线谱：同上，模拟手机拍照 | 1.7% | **96.4%** |
| 五线谱：休止符 / 拍号 / 三连音 / 大谱表 6 首测试曲（清晰图，音高+时值） | 31–95% | **97–100%** |
| 音频：16 个标准答案用例，音符 F1 | 52% | **96%** |
| 音频：八度错误率 | 12% | **0%** |
| 音频：真实钢琴独奏主旋律 F1（近似参考） | 0% | **71%**（v2.2：75%） |
| 音频：真实带伴奏流行歌曲人声旋律 F1（近似参考） | 14% | 22%（v2.2：**40%**） |

完整说明见 [CHANGELOG](CHANGELOG.md)。

---

## ✨ 核心特性

- 🎙️ **音频 / 哼唱转简谱 (Audio to Jianpu)**
  - 支持麦克风实时清唱录音或上传 MP3 / WAV / M4A / FLAC 音频。
  - **前置预加重滤波与自适应底噪门限 (借鉴 Spotify Basic Pitch 噪声能量控制)**：自动滤除麦克风直流偏置、低频喷麦爆音与环境底噪，避免微弱杂音产生虚假碎音符。
  - 动态全景音频波形（Waveform）与音高水流谱（Pitch Contour / Piano-Roll）。
  - **音频引擎 v7**：音源自动三分类（清唱/哼唱、带伴奏歌曲、钢琴等多声部）。**带伴奏歌曲**用立体声中置提取 + 人声频段谐波显著性 + 人声活动检测（前奏/间奏不出音）+ Viterbi 人声主旋律跟踪。单声部用 **pYIN 概率阈值 + HMM/Viterbi**（首谷底选择，根治低八度误判，滑音/颤音迟滞分段）；多声部用 **STFT 谱峰迭代多基频估计 (Klapuri 谐波加权 + 谱平滑扣除)** → 逐音高音符跟踪 → **动态规划主旋律 (高声部) 提取**。速度由自相关 + 相位相干估计，按起音间隔 (IOI) 量化为简谱时值，调号按“临时记号最少 + 调性轮廓”判定。
  - **🧠 高精度模式（可选，默认关闭）**：带伴奏歌曲先在浏览器内用 AI 人声分离模型（Spleeter 2stems ONNX + onnxruntime-web，首次从 CDN 下载约 54MB 并缓存）分离人声再识别；真实歌曲音符 F1 40% → 55%。单声道 / 左右声道相同的录音（如现场录音）会在识别后提示开启（不会自动开启）。
  - **标准乐理分级量化 (Adaptive Quantization)**：智能匹配四分音符、八分音符、十六分音符、附点音符与整洁休止符合并，旋律更规整地道。
  - **智能调式吸附（Scale Snapping）**：自动将歌唱微弱偏音吸附到自然大调或中国五声音阶，消除跑调带来的杂音。
  - **智能 BPM 速度测算**：根据起音间隔自动估算合理曲速。

- 🎼 **五线谱图片光学识谱 (Sheet Music OMR to Jianpu)**
  - 支持上传五线谱照片、扫描件、截图或 PDF 乐谱（PNG / JPG / WEBP / BMP / GIF / AVIF / TIFF / PDF），也可直接 Ctrl+V 粘贴截图。
  - 多页 PDF 可逐页切换识别，或一键合并全部页面识别（最多 10 页）；PDF 与 TIFF 解码组件按需加载。
  - **手机拍照自动倾斜矫正 (Deskewing 借鉴 Audiveris)**：基于剪切投影方差极大值法，自动探测乐谱旋转角度（-6° ~ +6°）并在 Canvas 中精准无损扶正，彻底解决拍照倾斜导致谱线识别失败的痛点。
  - 直接读取谱号符号（高音 𝄞 / 低音 𝄢 / 中音，谱号模式默认「自动」），**自动识别调号**并设好 1=X，临时记号在小节内延续。
  - 识别**休止符**（全/二分/四分/八分/十六分，含附点）、**拍号**（含 C 与 ₵）、小节线、**三连音**与 **|: :| 反复记号**。
  - 支持**钢琴大谱表**：自动配对上下两行，取高音行作为旋律；和弦取最高音。
  - 采用 **Otsu 动态大津二值化 + 谱线直方图提取 + 垂直去线 + 椭圆符头形态学识别**。
  - 提供可视化的 OMR 识别标注叠加层，支持放大查看、拖动改音、框选补音。

- 🎨 **出版级现代简谱排版与编辑器**
  - 超感现代毛玻璃与纸张质感乐谱排版。
  - 完整呈现简谱记谱语法：调号（1=C 等）、拍号（4/4、3/4、2/4、6/8）、音符、高低音点、减时线（八分/十六分音符）、延音线、休止符与小节线。
  - 支持填入歌词，与简谱音符一一对齐。
  - 支持单音选中高亮与实时微调修改。
  - 文本谱支持反复记号 `|:` `:|` 与三连音 `(3 4_ 3_ 2_ )`。
  - 音频、五线谱、MusicXML、AI 创作四种模式**各自保留独立谱面**，切换互不覆盖。

- 🔊 **Web Audio 实时试听合成**
  - 内置柔和音色合成器，支持连音、休止符精确播放。
  - 播放过程光标平滑跟随高亮正在发声的音符。
  - 支持实时速度调节（BPM）与播放/暂停控制。

- 💾 **多格式导出与互通**
  - 导出高清乐谱图片（PNG / SVG）。
  - 导出通用数字格式（MIDI / MusicXML / 文本谱），可直接导入 MuseScore、Dolce、Finale 等专业编曲软件。

---

## 🚀 快速上手

本项目为纯前端单页面应用（Single-page HTML App），零外部环境依赖。

### 方式一：直接浏览器打开
直接在浏览器中双击打开 `index.html`（或 `jianpu_studio.html`）即可直接体验全部功能。

### 方式二：本地静态服务器
```bash
# 进入项目目录
cd jianpu-studio

# 使用 Python 启动静态文件服务器
python3 -m http.server 8080

# 打开浏览器访问 http://localhost:8080
```

---

## 🛠️ 技术架构

```
jianpu-studio/
├── index.html            # 主工程文件（包含 UI、音高识别引擎、OMR 识别器、简谱排版与 Web Audio 合成器）
├── jianpu_studio.html    # 独立备份分发文件
├── README.md             # 项目说明文档
├── CHANGELOG.md          # 更新日志
├── tools/                # 精度基准与回归测试
└── LICENSE               # MIT 开源协议
```

### 核心算法与技术栈
- **UI & 动效**：Tailwind CSS + 现代艺术渐变流体光晕设计
- **音频分析 (v7)**：pYIN + Viterbi (单声部) / 中置提取 + 谐波显著性 + Viterbi (带伴奏歌曲) / STFT 多基频 + 旋律动态规划 (多声部) + 频谱通量起音 + 自相关速度估计，全部纯前端 JS
- **图像识别 (OMR v6)**：按线距自适应缩放 → Otsu 二值化 (光照不均时 Bradley) → 倾斜校正 → 长水平游程谱线检测 (缺线插值) → 垂直游程去谱线 → 腐蚀提取实心符头 / 椭圆内腔提取空心符头 → 符干 + 加线验证 (过滤文字、力度、连线) → 谱号 (高/低/中音) 与调号 (♯/♭ 个数，多行表决) → 临时记号 (♯ ♭ ♮，小节内延续) → 按符杠厚度计数时值 (八分/十六分/三十二分)、附点 → 休止符模板匹配 → 拍号数字识别与小节时值校验 → 大谱表配对 → 三连音与反复记号
- **声音合成**：Web Audio API `OscillatorNode` + `GainNode` 包络合成

### OMR 精度基准 (开发者)
```bash
npm i canvas                                   # 仅基准测试需要，可装在仓库外并设置 NODE_PATH
node tools/test_omr_synthetic.js               # 合成乐谱回归测试 (谱号/调号/符杠/临时记号/加线/高低分辨率)
node tools/omr_bench.js <乐谱图片> tools/omr_groundtruth/bach_bwv1007_prelude_A.json --verbose
```
`tools/omr_groundtruth/` 只保存手工标注的音高/时值答案，乐谱图片本身有版权，不放进仓库。
`node tools/omr_bench_suite.js` 可一次跑完全部用例（需先用 `tools/omr_synth_verovio.py` 生成测试图）。

### 音频转谱精度基准 (开发者)
```bash
node tools/test_audio_engine.js                # 合成音频回归测试 (正弦/人声颤音滑音/嘈杂哼唱/钢琴+伴奏)
node tools/audio_bench.js [--mode auto]        # 逐例输出音符 F1、八度错误率、旋律准确率、速度/调性、时值与整谱准确率
node tools/audio_bench.js --songs [--mode auto] # 5 首合成立体声带伴奏歌曲 (人声 + 钢琴/弦乐/贝斯/鼓，含前奏间奏)
JIANPU_PIANO_SAMPLES=<Salamander 钢琴采样目录> node tools/audio_bench.js   # 追加真实钢琴音色用例
node tools/audio_bench.js --audio song.mp3 --ref song.ref.json --mode auto --stereo   # 真实录音 (--stereo 与浏览器一样保留左右声道) (参考答案可由 tools/audio_ref_melody.py 近似生成)
```
真实录音与由其生成的参考旋律可能涉及版权，不放进仓库。

---

## ⚠️ 已知局限

- 带伴奏的流行歌曲（v7）：已能跟住人声，但真实歌曲音符 F1 约 40%，仍会被居中的独奏乐器、和声或大鼓干扰；单声道录音没有中置提取，效果更差。打开「高精度模式」（浏览器内 AI 人声分离）可提升到约 55%（单声道 / 现场录音会提示开启）；用专业分离工具（如 Demucs）分离后以清唱模式导入约 61%。
- 钢琴复调中较弱的旋律音仍有约三成会漏掉；旋律需在最高声部。
- 手机拍照的乐谱仍可能漏掉部分休止符和反复记号。
- 简谱显示区暂不绘制三连音和反复记号，播放时不重复段落。

---

## 📦 第三方模型与许可（仅高精度模式按需加载）

| 组件 | 来源 | 许可 |
|---|---|---|
| Spleeter 2stems 人声/伴奏模型 | [deezer/spleeter](https://github.com/deezer/spleeter)（© Deezer），ONNX 转换：[sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx)（Hugging Face `csukuangfj/sherpa-onnx-spleeter-2stems-fp16`） | Spleeter 代码与模型 MIT / sherpa-onnx 转换 Apache-2.0 |
| onnxruntime-web 1.31.1 | [microsoft/onnxruntime](https://github.com/microsoft/onnxruntime)，jsDelivr | MIT |

模型不包含在仓库中，打开高精度模式时才从 CDN 下载。

---

## 🤝 致谢与开源生态

本项目在算法设计和功能规划上参考并致敬了以下优秀的开源项目：
- [Audiveris](https://github.com/Audiveris/audiveris) - 经典光学音乐识别 (OMR) 系统
- [oemer](https://github.com/BreezeWhite/oemer) - 基于深度学习的端到端 OMR
- [basic-pitch](https://github.com/spotify/basic-pitch) - Spotify 轻量级音频转谱引擎
- [pitchfinder](https://github.com/peterkhayes/pitchfinder) - Web 音高检测算法合集
- [dolce (悦谱)](https://github.com/lodebar2026/dolce) - 优秀的开源简谱排版与本地 OMR 工具
- [jianpu-ly](https://github.com/ssb22/jianpu-ly) - GNU LilyPond 简谱排版生成器

---

## 📄 开源许可

本项目采用 [MIT License](LICENSE) 授权开源，欢迎自由使用、学习与二次开发。
