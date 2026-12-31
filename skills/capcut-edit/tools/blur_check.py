"""Find out-of-focus clips in a draft. No AI: pure edge-detail math (blur.swift). Read-only, safe while CapCut is open.

  blur_check.py "<draft>" ... [--under 70] [--all]

Five frames per clip as used on the timeline. "center" = middle of the frame, where the food is; "frame" = everything.
Flags clips whose center is under 70% of that video's typical (median) sharpness, so dim rooms aren't all flagged.
Calibrated on a clip the creator called blurry: 60%, next softest clip 75%. A flag means "look at it": smooth food
(broth, ice cream, tofu) and motion score low too. Use --all to see every clip ranked."""
import sys, os, subprocess, statistics as st
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draftlib import load
H = os.path.dirname(os.path.abspath(__file__))

# sharp when shrunk but soft at full size. Two known bad clips scored 0.63 and 0.44; sharp clips 0.87-0.98
SMEAR = lambda x: x[4] > 14 and x[5] / x[4] < .7

def scan(name):
    os.makedirs(f'{H}/bin', exist_ok=True)
    if not os.path.exists(f'{H}/bin/blur') or os.path.getmtime(f'{H}/bin/blur') < os.path.getmtime(f'{H}/blur.swift'): subprocess.run(['swiftc', '-O', f'{H}/blur.swift', '-o', f'{H}/bin/blur'], check=True)
    D, _ = load(name); M = {m['id']: m for m in D['materials']['videos']}; C = []; q = []
    for t in D['tracks']:
        if t['type'] != 'video': continue
        for s in t['segments']:
            m = M.get(s['material_id']); p = m and m.get('path', '')
            if not p or not p.lower().endswith(('.mp4', '.mov')) or '/assets/' in p: continue
            if not os.path.exists(p): print(f'  missing footage, not checked: {os.path.basename(p)}'); continue
            a, d = s['source_timerange']['start'] / 1e6, s['source_timerange']['duration'] / 1e6
            C.append((s['target_timerange']['start'] / 1e6, s['target_timerange']['duration'] / 1e6, os.path.basename(p)))
            q += [f'{p}\t{a + d * k:.3f}' for k in (.1, .3, .5, .7, .9)]
    r = [tuple(map(float, l.split())) for l in subprocess.run([f'{H}/bin/blur'], input='\n'.join(q) + '\n', capture_output=True, text=True, check=True).stdout.split('\n') if l]
    assert len(r) == len(q)
    out = []
    for i, (t, d, f) in enumerate(C):
        g = [x for x in r[i * 5:i * 5 + 5] if x[0] >= 0]
        if g: out.append((t, d, f, st.median(x[0] for x in g), st.median(x[1] for x in g), st.median(x[2] for x in g)))
    return out

if __name__ == '__main__':
    a = sys.argv[1:]; full = '--all' in a; U = 70.0
    if '--under' in a: i = a.index('--under'); U = float(a[i + 1]); del a[i:i + 2]
    for n in [x for x in a if x != '--all']:
        R = scan(n)
        if not R: print(f'{n}: no footage found'); continue
        md = st.median(x[3] for x in R); fd = st.median(x[5] for x in R)
        B = [x for x in R if 100 * x[3] / md < U or SMEAR(x)]; print(f'{n}: {len(B)} of {len(R)} clips look soft')
        for t, d, f, c, w, n in sorted(R if full else B, key=lambda x: x[3]):
            print(f'  {int(t // 60)}:{t % 60:04.1f}  {d:.1f}s  {f[-13:]}  {100 * c / md:.0f}% of typical  (center {c:.1f}, whole frame {w:.1f}, full size {n:.1f}){"  SMEARED at full size" if SMEAR((t, d, f, c, w, n)) else ""}')
