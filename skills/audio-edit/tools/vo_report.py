#!/usr/bin/env python3
# vo_report.py "<draft>" [--from S] [--to S] [--wav out.wav]   gaps, levels and speed of every VO line + music check
# vo_report.py "<draft>" --raw <recording.aac>                 speech spans in one recording (where to cut)
# Read-only: never writes to the draft. --wav renders the trimmed VO in place on the timeline, for tools/transcribe.
import sys, os, math, wave, array, argparse, subprocess, statistics
sys.path.insert(0, os.path.expanduser('~/.claude/skills/capcut-edit/tools'))
from draftlib import *
ap = argparse.ArgumentParser(); ap.add_argument('draft'); ap.add_argument('--from', dest='lo', type=float, default=0)
ap.add_argument('--to', dest='hi', type=float, default=1e9); ap.add_argument('--wav'); ap.add_argument('--raw'); O = ap.parse_args()
S = 1_000_000; SR = 16000; W = SR // 20; CACHE = os.path.expanduser('~/.cache/vo-level'); os.makedirs(CACHE, exist_ok=True)
BANNED = ('7449267683298265097', '7378289089068271635'); BANNED_NAMES = ('Soul Instrumental Music', 'Instrumental Inspirational Piano Background')
TIGHT, LONG = .30, 1.5
X, _ = load(O.draft); A = {m['id']: m for m in X['materials']['audios']}; pcm = {}
def samples(f):
    if f not in pcm:
        w = f'{CACHE}/{f}.wav'
        if not os.path.exists(w):
            subprocess.run(['afconvert', '-f', 'WAVE', '-d', f'LEI16@{SR}', '-c', '1', f'{ROOT}/{O.draft}/audio_record/{f}', w], check=True)
        a = array.array('h')
        with wave.open(w) as h: a.frombytes(h.readframes(h.getnframes()))
        pcm[f] = a
    return pcm[f]
def env(x): return [10 * math.log10(max(sum(v * v for v in x[i:i + W]) / W / 32768 ** 2, 1e-10)) for i in range(0, len(x) - W, W)]
def level(x):
    e = env(x)
    if not e: return None
    act = [v for v in e if v > max(e) - 25]; return 10 * math.log10(sum(10 ** (v / 10) for v in act) / len(act))
if O.raw:
    e = env(samples(O.raw)); top = sorted(e)[int(len(e) * .95)]; on = [v > top - 28 for v in e]; spans = []; i = 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and any(on[j:j + 6]): j += 1     # joins pauses under 0.3 s
            if (j - i) * .05 >= .15: spans.append((i * .05, j * .05))
            i = j
        i += 1
    for k, (a, b) in enumerate(spans): print(f'{a:7.2f}-{b:7.2f}  speech {b-a:5.2f}s' + (f'   pause {spans[k+1][0]-b:.2f}s' if k + 1 < len(spans) else ''))
    sys.exit()
segs = [s for t in X['tracks'] if t['type'] == 'audio' for s in t['segments']]
nm = lambda s: os.path.basename(A[s['material_id']].get('path') or '')
st = lambda s: s['target_timerange']['start'] / S; en = lambda s: st(s) + s['target_timerange']['duration'] / S
rec = sorted((s for s in segs if A[s['material_id']].get('type') == 'record' and O.lo <= st(s) < O.hi), key=st)
if not rec: sys.exit('no recorded VO in that range')
rows = []
for s in rec:
    q = s['source_timerange']; a = samples(nm(s))[int(q['start'] / S * SR):int((q['start'] + q['duration']) / S * SR)]
    l = level(a); rows.append((s, a, None if l is None else l + 20 * math.log10(max(s.get('volume', 1), 1e-4))))
med = statistics.median([l for s, _, l in rows if l is not None and s['source_timerange']['duration'] > 2 * S] or [l for _, _, l in rows if l is not None])
flags = 0
for k, (s, _, l) in enumerate(rows):
    note = []
    g = st(rows[k + 1][0]) - en(s) if k + 1 < len(rows) else None
    if g is not None: note += ['OVERLAP'] if g < -.001 else ['tight'] if g < TIGHT - .005 else ['long'] if g > LONG else []
    if l is not None and s['source_timerange']['duration'] > 2 * S and abs(l - med) > 2: note.append(f'level {l-med:+.1f} dB')
    flags += bool(note)
    print(f"{st(s):8.2f}-{en(s):8.2f}  {s.get('speed') or 1:.2f}x  vol {s.get('volume', 1):5.2f}  gap {'' if g is None else f'{g:5.2f}'}  {', '.join(note)}")
print(f'\n{len(rows)} lines, {flags} flagged; speeds {sorted({round(s.get("speed") or 1, 2) for s in rec})}; median level {med:.1f} dB')
for s in sorted((s for s in segs if A[s['material_id']].get('type') == 'music' and st(s) < O.hi and en(s) > O.lo), key=st):
    m = A[s['material_id']]; n = m.get('name') or ''; b = str(m.get('music_id')) in BANNED or n in BANNED_NAMES
    print(f"music {st(s):8.2f}-{en(s):8.2f}  {20*math.log10(max(s.get('volume', 1), 1e-4)):6.1f} dB  {n}{'  ** BANNED **' if b else ''}")
if O.wav:
    out = array.array('f', [0]) * int((min(O.hi, en(rec[-1])) + .5) * SR)
    for s, a, _ in rows:
        o = int(st(s) * SR); v = s.get('volume', 1); sp = s.get('speed') or 1
        for i in range(min(int(len(a) / sp), len(out) - o)): out[o + i] += a[int(i * sp)] * v
    with wave.open(O.wav, 'wb') as h: h.setnchannels(1); h.setsampwidth(2); h.setframerate(SR); h.writeframes(array.array('h', [int(max(-32000, min(32000, v))) for v in out]).tobytes())
    print('wrote', O.wav)
