#!/usr/bin/env python3
"""grade.py "<draft>" [--apply] [--strength 0.5] [--donor 1024]
House grade (Bennetts800_Daylight LUT) on the FOOTAGE ONLY. Rendered animations (route maps, day cards, rating cards,
closings: anything in the draft's assets/) stay ungraded: the adjust track gets one segment per run of footage.
Dry-run by default. Needs CapCut closed to apply; takes a snapshot first. Stops if the draft already has a grade."""
import sys, os, copy, shutil, time, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draftlib import *
p = argparse.ArgumentParser(); p.add_argument('draft'); p.add_argument('--apply', action='store_true')
p.add_argument('--strength', type=float, default=.5); p.add_argument('--donor', default='1024'); a = p.parse_args()
D, _ = load(a.donor); X, _ = load(a.draft); M = D['materials']
if any(t['type'] == 'adjust' and t['segments'] for t in X['tracks']): sys.exit('already graded')
V = {m['id']: m for m in X['materials']['videos']}
span = lambda s: (s['target_timerange']['start'], s['target_timerange']['start'] + s['target_timerange']['duration'])
vid = [(span(s), V[s['material_id']]['path']) for t in X['tracks'] if t['type'] == 'video' for s in t['segments']]
anim = sorted((r, os.path.basename(q)) for r, q in vid if '/assets/' in q); end = max(r[1] for r, _ in vid)
runs = []; at = 0
for (s, e), _ in anim:
    if s > at: runs.append((at, s))
    at = max(at, e)
if at < end: runs.append((at, end))
def clone(i):
    for k, v in M.items():
        if isinstance(v, list):
            for m in v:
                if isinstance(m, dict) and m.get('id') == i:
                    c = copy.deepcopy(m); c['id'] = U(); X['materials'].setdefault(k, []).append(c)
                    if c.get('type') == 'lut':
                        c['value'] = a.strength; assert os.path.exists(c['path'].split(';')[0]), 'LUT file missing'
                    return c['id']
    sys.exit('donor material missing: ' + i)
t = copy.deepcopy(next(t for t in D['tracks'] if t['type'] == 'adjust')); base = t['segments'][0]; t['id'] = U(); t['segments'] = []
for s, e in runs:
    n = copy.deepcopy(base); n['id'] = U(); n['material_id'] = clone(base['material_id'])
    n['extra_material_refs'] = [clone(r) for r in base['extra_material_refs']]
    n['target_timerange'] = {'start': s, 'duration': e - s}; t['segments'].append(n)
i = next((i for i, w in enumerate(X['tracks']) if w['type'] == 'audio'), len(X['tracks'])); X['tracks'].insert(i, t)
for n, w in enumerate(X['tracks']):
    if n >= i:
        for q in w['segments']: q['track_render_index'] = n
assert refs_ok(X)
f = lambda x: f'{int(x/6e7)}:{x/1e6%60:04.1f}'
print(f'{a.draft}: grade {len(runs)} stretches at {a.strength}, {sum(e-s for s,e in runs)/1e6:.1f} of {end/1e6:.1f}s')
for (s, e), q in anim: print(f'  skipped {f(s)}-{f(e)} {q}')
if a.apply:
    if capcut_running(): sys.exit('CapCut running')
    shutil.copytree(f'{ROOT}/{a.draft}', f"{BACKUPS}/{a.draft}.snapshot-{time.strftime('%m%d-%H%M%S')}", symlinks=True, ignore=shutil.ignore_patterns('assets'))
    save(a.draft, X, X['duration']); print('saved')
