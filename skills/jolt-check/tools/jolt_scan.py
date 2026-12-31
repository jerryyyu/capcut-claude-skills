#!/usr/bin/env python3
"""jolt_scan.py "<draft>" [--out DIR] [--reuse] [--all] [--min PX] [--rows N]     (read-only, macOS)

Finds camera jolts in the first/last 0.7 s of every clip as it is used on the timeline, and draws each hit as a strip of
frames so a person can check it. Motion = global image shift in px (1920 wide) added up per 0.1 s.
Steady clips measure 0-12. A hit is an edge >= --min (default 40) that is also > 3x the clip's own middle + 10, so steady
pans don't count. Hits of 500+ are nearly always a car or person crossing the frame, so they are listed apart and
only drawn with --all.
Writes DIR/scan.json and DIR/jolts-1.jpg ... (N rows each). --reuse redraws from an earlier scan.json without rescanning."""
import sys, os, json, argparse, subprocess, statistics
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../capcut-edit/tools'))
from draftlib import load, ROOT
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('draft'); ap.add_argument('--out'); ap.add_argument('--reuse', action='store_true'); ap.add_argument('--all', action='store_true')
ap.add_argument('--min', type=float, default=40); ap.add_argument('--rows', type=int, default=10); O = ap.parse_args()
OUT = O.out or os.path.expanduser('~/.cache/jolt-check/' + O.draft.replace(' ', '').replace('(', '_').replace(')', '')); os.makedirs(OUT, exist_ok=True)
EDGE, FALSE_ALARM = .7, 500

def tool(name):
    src, out = f'{HERE}/{name}.swift', f'{HERE}/bin/{name}'
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(src):
        os.makedirs(f'{HERE}/bin', exist_ok=True); subprocess.run(['swiftc', '-O', src, '-o', out], check=True, stderr=subprocess.DEVNULL)
    return out

def motion(p, a, b):
    q = {}
    for l in subprocess.run([SHAKE, p, f'{a:.3f}', f'{b:.3f}'], capture_output=True, text=True).stdout.splitlines():
        v = l.split()
        if len(v) == 3:
            t, x, y = map(float, v); c = q.setdefault(int((t - a) * 10), [0, 0]); c[0] += x; c[1] += y
    return [(q[i][0] ** 2 + q[i][1] ** 2) ** .5 for i in sorted(q)]

def check(s):
    p = V[s['material_id']]['path']; r = s['source_timerange']; a = r['start'] / 1e6; b = a + r['duration'] / 1e6
    if p.startswith('##_draftpath_placeholder_'): p = f'{ROOT}/{O.draft}' + p.split('##', 2)[2]
    if V[s['material_id']].get('type') != 'video' or f'/{O.draft}/assets/' in p or b - a < .2: return   # photos, rendered cards
    R = dict(at=s['target_timerange']['start'] / 1e6, dur=s['target_timerange']['duration'] / 1e6, id=s['id'], path=p, src=[a, b], speed=s.get('speed') or 1)
    if b - a < .8:   # sizzle cuts: too short for a steady middle, so judge the whole clip
        w = motion(p, a, b); return dict(R, head=max(w), mid=0, tail=0) if w else dict(R, bad=1)
    mid = (a + b) / 2; e = min(EDGE, (b - a) / 3)
    h, m, t = motion(p, a, a + e), motion(p, mid - .3, mid + .3), motion(p, b - e, b)
    if not (h and m and t): return dict(R, bad=1)
    return dict(R, head=max(h), mid=statistics.median(m), tail=max(t))

if O.reuse: R = json.load(open(f'{OUT}/scan.json'))
else:
    SHAKE = tool('shake'); X, _ = load(O.draft); V = {m['id']: m for m in X['materials']['videos']}
    with ThreadPoolExecutor(6) as ex: R = [r for r in ex.map(check, [s for t in X['tracks'] if t['type'] == 'video' for s in t['segments']]) if r]
    json.dump(R, open(f'{OUT}/scan.json', 'w'))
ok = [r for r in R if 'bad' not in r]; H = []
for r in ok:
    for side in ('head', 'tail'):
        if r[side] >= O.min and r[side] > 3 * r['mid'] + 10:
            H.append(dict(r, side=side, px=r[side], when=r['at'] if side == 'head' else r['at'] + r['dur']))
H.sort(key=lambda h: -h['px'])
line = lambda h: f"{int(h['when'] // 60)}:{h['when'] % 60:04.1f}  {os.path.basename(h['path'])}  {'START' if h['side'] == 'head' else 'END'}  {h['px']:.0f} px (middle {h['mid']:.0f})"
likely, traffic = [h for h in H if h['px'] < FALSE_ALARM], [h for h in H if h['px'] >= FALSE_ALARM]
print(f"{O.draft}: {len(ok)} clips checked, {len(R) - len(ok)} unreadable, {len(likely)} to look at, {len(traffic)} probably something crossing the frame")
show = likely + (traffic if O.all else [])
for n, h in enumerate(show, 1): print(f'{n:3d}  {line(h)}')
if traffic and not O.all: print('Probably false alarms (--all draws them):'); [print('     ', line(h)) for h in traffic]
for old in os.listdir(OUT):
    if old.startswith('jolts-') and old.endswith('.jpg'): os.remove(f'{OUT}/{old}')
for k in range(0, len(show), O.rows):
    rows = []
    for n, h in enumerate(show[k:k + O.rows], k + 1):
        a, b = h['src']; T = [a + .02, a + .15, a + .3, a + .45, a + .7] if h['side'] == 'head' else [b - .7, b - .45, b - .3, b - .15, b - .04]
        rows.append(dict(label=f'{n}.  {line(h)}', path=h['path'], times=T))
    json.dump(rows, open(f'{OUT}/rows.json', 'w')); f = f'{OUT}/jolts-{k // O.rows + 1}.jpg'
    subprocess.run([tool('strips'), f'{OUT}/rows.json', f], check=True); print(f)
