#!/usr/bin/env python3
"""Offline twin of the app's 高精度模式 vocal separation (aeSeparateVocalsSpleeter).

Same Spleeter 2-stem fp16 ONNX models (sherpa-onnx conversion, HF revision 93ba771) and the
same STFT (4096/1024, Hann, 1024 bins, 512-frame chunks) and soft ratio mask as the browser, so
tools/audio_bench.js --sep/--sepdir can score 高精度模式 headlessly without onnxruntime-web.

usage: python3 tools/spleeter_stem.py <in-audio> <out-stem.wav> [--models DIR]
  DIR holds vocals.fp16.onnx + accompaniment.fp16.onnx, downloaded once from
  https://huggingface.co/csukuangfj/sherpa-onnx-spleeter-2stems-fp16/tree/93ba771920ade509f8cbd6825b1a90856c797e08
needs: numpy, soundfile, onnxruntime, ffmpeg on PATH
"""
import subprocess, sys, os
import numpy as np, onnxruntime as ort, soundfile as sf

args = [a for a in sys.argv[1:]]
mdir = '.'
if '--models' in args:
    i = args.index('--models'); mdir = args[i + 1]; del args[i:i + 2]
inp, out = args[0], args[1]
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', inp, '-ac', '2', '-ar', '44100', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
x = np.frombuffer(raw, np.float32).reshape(-1, 2).T.copy()
N, H, F, CH = 4096, 1024, 1024, 512
win = (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(N) / N)).astype(np.float32)

def stft(s):
    s = np.pad(s, (N // 2, N // 2))
    nf = 1 + (len(s) - N) // H
    fr = np.lib.stride_tricks.sliding_window_view(s, N)[::H][:nf] * win
    return np.fft.rfft(fr, axis=1).astype(np.complex64)

S = [stft(x[0]), stft(x[1])]
T = S[0].shape[0]; pad = (-T) % CH
mag = np.pad(np.stack([np.abs(s[:, :F]) for s in S]).astype(np.float32), ((0, 0), (0, pad), (0, 0)))
chunks = mag.reshape(2, -1, CH, F)
so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count() or 2
sv = ort.InferenceSession(os.path.join(mdir, 'vocals.fp16.onnx'), so)
sa = ort.InferenceSession(os.path.join(mdir, 'accompaniment.fp16.onnx'), so)
run = lambda s: np.concatenate([s.run(None, {'x': np.ascontiguousarray(chunks[:, k:k + 1])})[0] for k in range(chunks.shape[1])], axis=1).reshape(2, -1, F)[:, :T]
V, A = run(sv), run(sa)
m = (V ** 2 + 5e-11) / (V ** 2 + A ** 2 + 1e-10)
# browser: average of the two masked channels → mono stem
Sm = 0.5 * (S[0][:, :F] * m[0] + S[1][:, :F] * m[1])
full = np.zeros((T, N // 2 + 1), np.complex64); full[:, :F] = Sm
fr = np.fft.irfft(full, n=N, axis=1) * win
y = np.zeros(H * (T - 1) + N); w = np.zeros_like(y)
for i in range(T): y[i * H:i * H + N] += fr[i]; w[i * H:i * H + N] += win ** 2
y = np.where(w > 1e-6, y / np.maximum(w, 1e-12), 0)[N // 2:N // 2 + x.shape[1]]
sf.write(out, y.astype(np.float32), 44100, subtype='FLOAT')
print('ok', out, T, 'frames')
