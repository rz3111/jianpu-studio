#!/usr/bin/env python3
"""Render engraved test scores with Verovio and write OMR ground truth.

Each case below is a short ABC tune (traditional / public-domain melodies or
melodies written for this test). Verovio engraves it with a real music font
(Leipzig), so the images look like printed sheet music: real clefs, rests,
time-signature digits, tuplet numbers, repeat barlines, braces, chords.

The ground truth is read back from Verovio's own MEI export, so it always
matches exactly what was drawn.

    pip install verovio cairosvg
    python3 tools/omr_synth_verovio.py [outdir]   # default: ../omrbench/vrv

Writes <outdir>/<case>.png (+ _half.png / _photo.png degraded copies when
ImageMagick `convert` is available) and tools/omr_groundtruth/synth_<case>.json.
Images are NOT committed; re-run this script to recreate them.

Ground-truth format ("sequence" format, used by omr_bench.js):
  { "format": "sequence", "timeSignature": "3/4", "keyFifths": 2,
    "melody": [[midi, beats], ...],   # rests are [0, beats]; chords keep the top note
    "staves": {"1": [...], "2": [...]},   # every staff, same convention
    "measures": [{"beats": 3, "left": "rptstart", "right": "single"}, ...],
    "grandStaff": false }
Durations are in quarter-note beats; tuplet notes are scaled (8th triplet = 1/3).
"""
import json, os, subprocess, sys, shutil
import xml.etree.ElementTree as ET
from fractions import Fraction

import verovio
import cairosvg

HERE = os.path.dirname(os.path.abspath(__file__))
GT_DIR = os.path.join(HERE, 'omr_groundtruth')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..', 'omrbench', 'vrv')
MEI = '{http://www.music-encoding.org/ns/mei}'

CASES = {
    # Twinkle Twinkle Little Star (traditional) with every rest type: whole, half, quarter, 8th, 16th.
    'twinkle_rests': dict(width=1800, abc="""X:1
T:Twinkle (rests)
M:4/4
L:1/4
K:C
C C G G | A A G2 | F F E E | D D C2 | z4 | G G F F | E E D z | G/2 z/2 G F/2 z/2 F | E E/2 z/4 E/4 D2 |
C C G G | A A G2 | z2 F F | E E D D | C4 |]
"""),
    # Ode to Joy (Beethoven, public domain), F major, dotted quarter + eighth, 8th rests.
    'ode_joy_f': dict(width=1800, abc="""X:1
T:Ode to Joy
M:4/4
L:1/8
K:F
A2 A2 _B2 c2 | c2 _B2 A2 G2 | F2 F2 G2 A2 | A3 G G4 |
A2 A2 _B2 c2 | c2 _B2 A2 G2 | F2 F2 G2 A2 | G3 F F4 |
G2 G2 A2 F2 | G2 AB A2 F2 | G2 AB A2 G2 | F2 G2 C4 |
A2 A2 _B2 c2 | c2 _B2 A2 G2 | F2 F2 G2 A2 | G3 F F2 z2 |]
"""),
    # 3/4 waltz in D with eighth-note triplets, rests and repeat signs.
    'waltz_triplets_repeat': dict(width=1800, abc="""X:1
T:Waltz
M:3/4
L:1/8
K:D
|: d4 A2 | (3BAG F2 z2 | A4 F2 | E6 | (3FGA d2 c2 | B4 z2 | (3ABc d2 e2 | d4 z2 :|
|: f4 e2 | d2 (3cBA B2 | A4 G2 | F4 z2 | (3EFG A2 =c2 | B4 A2 | (3GFE D2 E2 | D6 :|
"""),
    # 6/8 jig in G with eighth rests and dotted quarters.
    'jig_68': dict(width=1800, abc="""X:1
T:Jig
M:6/8
L:1/8
K:G
D | G2 B d2 B | c2 A F2 D | G2 B d2 g | f2 d d2 z |
e2 c B2 G | A2 F D2 z | G B d c A F | G3 G2 z |]
"""),
    # Piano grand staff (brace-joined treble + bass), C major 4/4. Melody with occasional chords
    # (top note = melody), bass in half/quarter notes with chords and rests.
    'piano_grand': dict(width=1800, meter=(4, 4), key=0, staves=[
        ('G', """e5/4 d5/4 c5/4 d5/4 | e5/4 e5/4 e5/2 | d5/4 d5/4 d5/2 | e5/4 g5/4 g5/2 |
                 [c5,e5]/4 d5/4 c5/4 d5/4 | e5/4 e5/4 e5/4 c5/4 | d5/4 d5/4 e5/4 d5/4 | [e4,c5]/1 |
                 f5/4 f5/4 e5/4 e5/4 | d5/4 d5/4 c5/2 | g5/4 f5/4 e5/4 d5/4 | c5/4 r/4 c5/2 |
                 f5/8 g5/8 a5/4 g5/4 f5/4 | e5/4 d5/4 c5/2 | d5/8 e5/8 f5/4 e5/4 d5/4 | c5/1"""),
        ('F', """c3/4 [e3,g3]/4 g2/4 [f3,g3]/4 | c3/4 [e3,g3]/4 c3/2 | g2/4 [f3,g3]/4 g2/2 | c3/4 [e3,g3]/4 c3/2 |
                 c3/4 r/4 g2/4 r/4 | c3/4 [e3,g3]/4 c3/2 | g2/4 [f3,g3]/4 g2/2 | c3/1 |
                 f2/4 [a3,c4]/4 c3/4 [g3,c4]/4 | g2/4 [f3,b3]/4 c3/2 | e2/4 r/4 c3/4 [f3,g3]/4 | c3/4 r/4 c3/2 |
                 f2/4 r/4 c3/4 r/4 | g2/4 r/4 c3/2 | g2/4 r/4 g2/4 r/4 | c3/1"""),
    ]),
    # Grand staff in 3/4, G major (F#), 8th notes and 8th rests in the melody, waltz bass with chords.
    'piano_grand_waltz': dict(width=1800, meter=(3, 4), key=1, staves=[
        ('G', """b4/2 d5/4 | c5/4 b4/4 a4/4 | g4/2 b4/4 | a4/2. | b4/8 c5/8 d5/4 r/8 d5/8 | e5/2 d5/4 | c5/4 b4/4 a4/4 | g4/2. |
                 d5/4 g5/4 f5/4 | e5/2 d5/4 | c5/8 r/8 e5/4 d5/4 | b4/2. | a4/4 b4/4 c5/4 | b4/8 a4/8 g4/4 r/4 | f4/4 a4/4 d5/4 | g4/2. """),
        ('F', """g2/4 [b2,d3]/4 [b2,d3]/4 | d2/4 [f2,a2]/4 [f2,a2]/4 | g2/4 [b2,d3]/4 [b2,d3]/4 | d2/4 [f2,c3]/4 [f2,c3]/4 |
                 g2/4 [b2,d3]/4 r/4 | c2/4 [e2,g2]/4 r/4 | d2/4 [f2,a2]/4 r/4 | g2/2. |
                 b2/4 [d3,g3]/4 [d3,g3]/4 | c3/4 [e3,g3]/4 [e3,g3]/4 | a2/4 [c3,e3]/4 [c3,e3]/4 | g2/4 [b2,d3]/4 [b2,d3]/4 |
                 d2/4 [f2,a2]/4 r/4 | g2/4 [b2,d3]/4 r/4 | d2/4 [f2,c3]/4 r/4 | g2/2. """),
    ]),
}

STEP = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}
ACC = {'s': 1, 'f': -1, 'n': 0, 'ss': 2, 'x': 2, 'ff': -2}


def midi_of(n):
    acc = n.get('accid.ges') or n.get('accid')
    if acc is None:
        a = n.find(MEI + 'accid')
        if a is not None:
            acc = a.get('accid.ges') or a.get('accid')
    return (int(n.get('oct')) + 1) * 12 + STEP[n.get('pname')] + ACC.get(acc or 'n', 0)


def dur_of(el, scale):
    d = Fraction(4, int(el.get('dur')))
    dots = int(el.get('dots') or 0)
    d = d * (2 - Fraction(1, 2 ** dots))
    return d * scale


def walk(el, scale, out):
    for ch in el:
        tag = ch.tag.replace(MEI, '')
        if tag == 'note':
            if ch.get('grace'):
                continue
            out.append([midi_of(ch), dur_of(ch, scale)])
        elif tag == 'chord':
            ms = [midi_of(n) for n in ch.iter(MEI + 'note')]
            out.append([max(ms), dur_of(ch, scale)])
        elif tag == 'rest':
            out.append([0, dur_of(ch, scale)])
        elif tag == 'tuplet':
            walk(ch, scale * Fraction(int(ch.get('numbase')), int(ch.get('num'))), out)
        elif tag in ('beam', 'bTrem', 'fTrem'):
            walk(ch, scale, out)


def ground_truth(mei_text):
    root = ET.fromstring(mei_text)
    meter = None
    for ms in root.iter(MEI + 'meterSig'):
        meter = (int(ms.get('count')), int(ms.get('unit')))
        break
    if meter is None:
        for sd in list(root.iter(MEI + 'scoreDef')) + list(root.iter(MEI + 'staffDef')):
            if sd.get('meter.count'):
                meter = (int(sd.get('meter.count')), int(sd.get('meter.unit')))
                break
    key = 0
    sigs = [ks.get('sig') for ks in root.iter(MEI + 'keySig')] + [sd.get('keysig') for sd in root.iter(MEI + 'scoreDef')] + \
        [sd.get('keysig') for sd in root.iter(MEI + 'staffDef')]
    for sig in sigs:
        if sig:
            key = 0 if sig == '0' else int(sig[:-1]) * (1 if sig[-1] == 's' else -1)
            break
    cap = Fraction(meter[0] * 4, meter[1])
    staves, measures = {}, []
    for m in root.iter(MEI + 'measure'):
        beats = None
        for st in m.findall(MEI + 'staff'):
            n = st.get('n')
            layer = st.find(MEI + 'layer')
            seq = []
            if layer is not None:
                for mr in layer.iter(MEI + 'mRest'):
                    seq.append([0, cap])
                if not seq:
                    walk(layer, Fraction(1), seq)
            staves.setdefault(n, []).extend(seq)
            if n == '1':
                beats = sum((x[1] for x in seq), Fraction(0))
        measures.append({'beats': float(beats or 0), 'left': m.get('left') or '', 'right': m.get('right') or ''})
    conv = lambda seq: [[a, float(round(b, 6)) if b.denominator not in (3, 6, 12) else round(float(b), 6)] for a, b in seq]
    return {
        'format': 'sequence',
        'timeSignature': f'{meter[0]}/{meter[1]}',
        'keyFifths': key,
        'grandStaff': len(staves) > 1,
        'melody': conv(staves.get('1', [])),
        'staves': {k: conv(v) for k, v in staves.items()},
        'measures': measures,
    }


KEY_ORDER_S, KEY_ORDER_F = 'fcgdaeb', 'beadgcf'


def mini_to_mei(case):
    """Tiny notation -> MEI. Tokens: e5/4 (pitch+octave/duration, '.' = dotted), f#4/8, bb3/2,
    [c5,e5]/4 chord, r/4 rest, | barline. Beamed 8ths/16ths are grouped per beat by Verovio."""
    kf = case['key']
    keyacc = {}
    for i in range(abs(kf)):
        keyacc[(KEY_ORDER_S if kf > 0 else KEY_ORDER_F)[i]] = 's' if kf > 0 else 'f'
    sig = '0' if kf == 0 else f"{abs(kf)}{'s' if kf > 0 else 'f'}"
    cnt, unit = case['meter']
    staff_meas = []
    for clef, txt in case['staves']:
        staff_meas.append([m.split() for m in txt.replace('\n', ' ').split('|')])
    nmeas = len(staff_meas[0])
    uid = [0]
    def nid():
        uid[0] += 1
        return f'x{uid[0]}'
    def note_xml(p):
        pname = p[0]
        rest = p[1:]
        acc = ''
        if rest[:1] in ('#', 'b', 'n') and len(rest) > 1:
            acc, rest = rest[0], rest[1:]
        oct_ = rest
        attrs = f'pname="{pname}" oct="{oct_}"'
        if acc:
            attrs += ' accid="%s"' % {'#': 's', 'b': 'f', 'n': 'n'}[acc]
        elif pname in keyacc:
            attrs += f' accid.ges="{keyacc[pname]}"'
        return attrs
    def ev(tok):
        body, dur = tok.split('/')
        dots = ''
        if dur.endswith('.'):
            dur, dots = dur[:-1], ' dots="1"'
        if body == 'r':
            return f'<rest xml:id="{nid()}" dur="{dur}"{dots}/>'
        if body.startswith('['):
            ps = body[1:-1].split(',')
            inner = ''.join(f'<note xml:id="{nid()}" {note_xml(p)}/>' for p in ps)
            return f'<chord xml:id="{nid()}" dur="{dur}"{dots}>{inner}</chord>'
        return f'<note xml:id="{nid()}" dur="{dur}"{dots} {note_xml(body)}/>'
    measures = []
    for mi in range(nmeas):
        staves_xml = ''
        for si, meas in enumerate(staff_meas):
            evs = ''.join(ev(t) for t in meas[mi])
            staves_xml += f'<staff n="{si + 1}"><layer n="1">{evs}</layer></staff>'
        right = ' right="end"' if mi == nmeas - 1 else ''
        measures.append(f'<measure n="{mi + 1}"{right}>{staves_xml}</measure>')
    sdefs = ''
    for si, (clef, _) in enumerate(case['staves']):
        line = 2 if clef == 'G' else 4
        sdefs += f'<staffDef n="{si + 1}" lines="5" clef.shape="{clef}" clef.line="{line}"/>'
    grp = f'<staffGrp symbol="brace" bar.thru="true">{sdefs}</staffGrp>' if len(case['staves']) > 1 else f'<staffGrp>{sdefs}</staffGrp>'
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<mei xmlns="http://www.music-encoding.org/ns/mei" meiversion="5.0"><meiHead><fileDesc><titleStmt><title/></titleStmt><pubStmt/></fileDesc></meiHead>
<music><body><mdiv><score><scoreDef keysig="{sig}" meter.count="{cnt}" meter.unit="{unit}">{grp}</scoreDef>
<section>{''.join(measures)}</section></score></mdiv></body></music></mei>'''


def render(name, case):
    tk = verovio.toolkit()
    tk.setOptions({'pageWidth': 2100, 'pageHeight': 2970, 'scale': 40, 'adjustPageHeight': True,
                   'header': 'none', 'footer': 'none', 'breaks': 'auto', 'pageMarginLeft': 80, 'pageMarginRight': 80})
    data = case['abc'] if 'abc' in case else mini_to_mei(case)
    assert tk.loadData(data), name
    assert tk.getPageCount() == 1, f'{name}: more than one page'
    svg = tk.renderToSVG(1)
    png = os.path.join(OUT, name + '.png')
    cairosvg.svg2png(bytestring=svg.encode(), write_to=png, background_color='white', output_width=case['width'])
    gt = ground_truth(tk.getMEI())
    gt['description'] = f'Verovio-engraved synthetic score "{name}" (tools/omr_synth_verovio.py). Image is generated locally, not stored in the repo.'
    gt['image'] = f'omrbench/vrv/{name}.png (render with tools/omr_synth_verovio.py)'
    gt['source'] = data
    with open(os.path.join(GT_DIR, f'synth_{name}.json'), 'w') as f:
        json.dump(gt, f, indent=1)
    if shutil.which('convert'):
        # half resolution (phone screenshot / low-dpi scan)
        subprocess.run(['convert', png, '-resize', '50%', os.path.join(OUT, name + '_half.png')], check=True)
        # phone-photo simulation: slight rotation, blur, uneven lighting, noise, JPEG
        subprocess.run(['convert', png, '-resize', '70%', '-background', 'white', '-rotate', '1.3',
                        '(', '+clone', '-sparse-color', 'Barycentric', '0,0 gray(92%) %[fx:w],%[fx:h] gray(70%)', ')',
                        '-compose', 'multiply', '-composite', '-blur', '0x0.9', '-attenuate', '0.6', '+noise', 'Gaussian',
                        '-quality', '55', os.path.join(OUT, name + '_photo.jpg')], check=True)
    n_notes = sum(1 for x in gt['melody'] if x[0])
    n_rests = sum(1 for x in gt['melody'] if not x[0])
    print(f'{name}: {gt["timeSignature"]} key {gt["keyFifths"]} melody {n_notes} notes + {n_rests} rests, {len(gt["measures"])} measures -> {png}')


FONTS = ['Leipzig', 'Bravura', 'Leland', 'Gootville']


def render_sheets(outdir):
    """Training sheets for the time-signature digit and rest templates (tools/omr_build_templates.js)."""
    os.makedirs(os.path.join(outdir, 'digits'), exist_ok=True)
    os.makedirs(os.path.join(outdir, 'rests'), exist_ok=True)
    sigs = ['2/4', '3/4', '4/4', '5/4', '6/8', '7/8', '9/8', '12/8', '3/2', '8/8', '4/2']
    rest_bodies = {
        'a': 'c4 z4 c4 z4 | c2 z2 c2 z2 c2 z2 c2 z2 | c z c z c z c z c4 z4 | c4 z2 c2 z c3 z4 |',
        'b': 'z4 c4 z2 c2 z2 c2 | z c z2 c4 z4 c4 | c2 z c z4 c4 z4 | z4 z4 c4 z4 |',
    }
    for font in FONTS:
        for width in (1100, 800):
            for m in sigs:
                tk = verovio.toolkit()
                tk.setOptions({'pageWidth': 1400, 'scale': 40, 'adjustPageHeight': True, 'header': 'none', 'footer': 'none', 'font': font})
                tk.loadData(f"X:1\nT:x\nM:{m}\nL:1/8\nK:C\nc d e f | g a b c' |]\n")
                cairosvg.svg2png(bytestring=tk.renderToSVG(1).encode(), write_to=os.path.join(outdir, 'digits', f"d_{font}_{m.replace('/', '-')}_{width}.png"),
                                 background_color='white', output_width=width)
            for key, body in rest_bodies.items():
                tk = verovio.toolkit()
                tk.setOptions({'pageWidth': 2100, 'scale': 40, 'adjustPageHeight': True, 'header': 'none', 'footer': 'none', 'font': font, 'breaks': 'auto'})
                tk.loadData(f"X:1\nT:x\nM:4/4\nL:1/16\nK:C\n{body}]\n")
                base = os.path.join(outdir, 'rests', f'r_{font}_{key}_{width}')
                cairosvg.svg2png(bytestring=tk.renderToSVG(1).encode(), write_to=base + '.png', background_color='white', output_width=width * 3 // 2)
                root = ET.fromstring(tk.getMEI())
                seq = [{'4': 'q', '8': 'e', '16': 's', '32': 't'}.get(r.get('dur'), '') for r in root.iter(MEI + 'rest')]
                with open(base + '.json', 'w') as f:
                    json.dump(seq, f)
    # tuplet numbers (eighth / quarter / sixteenth triplets, stems up and down)
    os.makedirs(os.path.join(outdir, 'tuplets'), exist_ok=True)
    tup_bodies = {
        'a': '(3cde (3fga (3bc\'d\' (3e\'d\'c\' | (3BAG (3FED (3CDE (3FGA | (3c2d2e2 (3f2g2a2 |',
        'b': "(3c'ba (3gfe d2 z2 | (3c/d/e/ (3f/g/a/ c2 (3b2a2g2 | (3GAB (3cde f2 z2 |",
    }
    for font in FONTS:
        for width in (1100, 800):
            for key, body in tup_bodies.items():
                tk = verovio.toolkit()
                tk.setOptions({'pageWidth': 2100, 'scale': 40, 'adjustPageHeight': True, 'header': 'none', 'footer': 'none', 'font': font, 'breaks': 'auto'})
                tk.loadData(f"X:1\nT:x\nM:4/4\nL:1/8\nK:C\n{body}]\n")
                base = os.path.join(outdir, 'tuplets', f't_{font}_{key}_{width}')
                cairosvg.svg2png(bytestring=tk.renderToSVG(1).encode(), write_to=base + '.png', background_color='white', output_width=width * 3 // 2)
                root = ET.fromstring(tk.getMEI())
                with open(base + '.json', 'w') as f:
                    json.dump([t.get('num') for t in root.iter(MEI + 'tuplet')], f)
    print('sheets written to', outdir)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    if '--sheets' in sys.argv:
        render_sheets(OUT)
        sys.exit(0)
    only = sys.argv[2:] or list(CASES)
    for name in only:
        render(name, CASES[name])
