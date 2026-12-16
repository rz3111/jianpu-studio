#!/usr/bin/env python3
"""Best-effort APPROXIMATE reference melody for a real recording.

Runs Spotify basic-pitch (ONNX model) to get polyphonic notes, then keeps the
top voice ("skyline"): onsets within 40 ms form a chord, the chord's highest
note is a melody note unless a higher melody note is still sounding. Tempo is
estimated with librosa's beat tracker and the key with Krumhansl profiles.

This is NOT ground truth – it is only meant for relative before/after
comparison on recordings you cannot annotate by hand. Do not commit the output
for copyrighted recordings.

  pip install basic-pitch --no-deps onnxruntime pretty_midi mir_eval resampy scikit-learn librosa
  python3 tools/audio_ref_melody.py song.mp3 out.ref.json
"""
import json, os, sys
import numpy as np


def skyline(notes, chord_win=0.04, min_amp=0.3, min_melody_midi=60):
    notes = sorted([n for n in notes if n[3] >= min_amp], key=lambda n: (n[0], -n[2]))
    mel = []
    i = 0
    while i < len(notes):
        t0 = notes[i][0]
        chord = [n for n in notes[i:] if n[0] - t0 <= chord_win]
        i += len(chord)
        # drop likely overtone detections: a weaker note 12/19/24 semitones
        # above a stronger chord member is treated as a harmonic, not a voice
        def is_overtone(n):
            return any(o is not n and (n[2] - o[2]) in (12, 19, 24) and n[3] < 0.6 * o[3] for o in chord)
        cands = [n for n in chord if not is_overtone(n)] or chord
        top = max(cands, key=lambda n: n[2])
        if top[2] < min_melody_midi:
            continue  # bass/accompaniment-only onset
        if mel:
            prev = mel[-1]
            if prev['off'] > top[0] + 0.05 and prev['midi'] > top[2]:
                continue  # higher melody note still sounding -> inner voice
            if prev['off'] > top[0]:
                prev['off'] = top[0]
        mel.append({'on': top[0], 'off': top[1], 'midi': int(top[2])})
    return [m for m in mel if m['off'] - m['on'] >= 0.06]


def main():
    src, out = sys.argv[1], sys.argv[2]
    from basic_pitch.inference import predict
    from basic_pitch import ICASSP_2022_MODEL_PATH
    model = os.path.join(os.path.dirname(ICASSP_2022_MODEL_PATH), 'nmp.onnx')
    _, _, notes = predict(src, model)
    notes = [(float(s), float(e), int(m), float(a)) for s, e, m, a, *_ in notes]
    import librosa
    y, sr = librosa.load(src, sr=22050, mono=True)
    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    tempo = float(np.atleast_1d(tempo)[0])
    chroma = np.zeros(12)
    for s, e, m, a in notes:
        chroma[m % 12] += (e - s) * a
    prof = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    names = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
    # key signature = major scale that leaves the least note-time outside it
    major = [0, 2, 4, 5, 7, 9, 11]
    outside = [sum(chroma[(k + i) % 12] for i in range(12) if i not in major) for k in range(12)]
    best = sorted(range(12), key=lambda k: (round(outside[k], 3), -np.corrcoef(np.roll(prof, k), chroma)[0, 1]))
    key = names[best[0]]
    mel = skyline(notes)
    json.dump({'approx': True, 'method': 'basic-pitch(onnx) skyline top voice + librosa beat_track',
               'bpm': round(tempo, 1), 'key': key, 'notes': mel, 'poly_notes': len(notes)}, open(out, 'w'), indent=1)
    print(f'{len(notes)} poly notes -> {len(mel)} melody notes, tempo~{tempo:.1f}, key {key}')


if __name__ == '__main__':
    main()
