# cdmx_transition_air.py [--apply] - the creator 2026-12-23: "in between transitions i want a bit more blank space".
# Rule taken from the creator's own Jenni's edit: about 1 s of no voice before a scene change and 0.7 s after it.
# Only adds what is missing, measured live, so hand edits stay and a second run does nothing. Lines inside a scene keep
# their spacing. Intro: clips get longer (spare footage first, slowed only if none is left) and everything later ripples.
# Later stops: only the first line under a new title is delayed (next line nudged if that leaves under 0.5 s).
import sys, os, json, shutil, time
sys.path.insert(0, os.path.expanduser('~/.claude/skills/capcut-edit/tools'))
from draftlib import *
APPLY = '--apply' in sys.argv; N = '1214 (2)'; S = 1_000_000; BEFORE, AFTER, KEEP = 1.0, .7, .5; TOL = 40_000
fr = lambda us: round(round(us * 30 / S) * S / 30)
X, _ = load(N); mats = X['materials']
M = {m['id']: (c, m) for c, L in mats.items() if isinstance(L, list) for m in L if isinstance(m, dict) and 'id' in m}
mat = lambda s: M[s['material_id']][1] if s.get('material_id') in M else {}
fn = lambda s: os.path.basename(mat(s).get('path') or ''); st = lambda s: s['target_timerange']['start']; en = lambda s: st(s) + s['target_timerange']['duration']
vt = next(t for t in X['tracks'] if t['type'] == 'video')
vo = lambda: sorted((s for t in X['tracks'] if t['type'] == 'audio' for s in t['segments'] if mat(s).get('type') == 'record'), key=st)
def clip(k):
    r = [s for s in vt['segments'] if st(s) >= 13.5 * S and k in fn(s) and st(s) < 110 * S]
    if len(r) != 1: sys.exit(f'clip {k}: found {len(r)}, the creator changed the intro, stop')
    return r[0]
def extend(k, d):
    if d <= 0: return
    c = clip(k); old = en(c); tr, sr = c['target_timerange'], c['source_timerange']; sp = c.get('speed') or 1.0
    new = tr['duration'] + d; avail = mat(c)['duration'] - sr['start'] - 5000
    if new * sp <= avail: sr['duration'] = int(new * sp)
    else:
        sp = avail / new; assert sp >= .5, (k, sp); sr['duration'] = avail; c['speed'] = sp
        for r in c['extra_material_refs']:
            if r in M and M[r][0] == 'speeds': M[r][1]['speed'] = sp
    for t in X['tracks']:
        for s in t['segments']:
            if s is c: continue
            if st(s) >= old - TOL: s['target_timerange']['start'] += d
            elif en(s) > old + TOL and not (t['type'] == 'audio' and mat(s).get('type') == 'record'):
                s['target_timerange']['duration'] += d
                if s.get('source_timerange'):
                    s['source_timerange']['duration'] += int(d * (s.get('speed') or 1))
                    if mat(s).get('type') == 'music': assert s['source_timerange']['start'] + s['source_timerange']['duration'] <= mat(s)['duration'], 'song too short'
    tr['duration'] = new; X['duration'] += d
    print(f'   {k} +{d/S:.2f}s -> {new/S:.2f}s at {sp:.2f}x')
def prev_end(x): return max(en(s) for s in vo() if st(s) < x)
def first(x): return next(s for s in vo() if st(s) >= x - TOL)
def before(k, via):      # quiet before clip k, by lengthening the clips in via
    d = fr(max(0, BEFORE * S - (st(clip(k)) - prev_end(st(clip(k)))))); d1 = fr(d / len(via))
    for i, v in enumerate(via): extend(v, d1 if i < len(via) - 1 else d - d1 * (len(via) - 1))
def after(x):
    l = first(x); d = fr(max(0, AFTER * S - (st(l) - x))); l['target_timerange']['start'] += d; return d
L0 = X['duration']; info = lambda lab, x: print(f'{lab:22} change at {x/S:8.2f}: {(x-prev_end(x))/S:5.2f}s before, {(st(first(x))-x)/S:5.2f}s after')
def show():
    for lab, k in (('Day 1 landing', '0806_D'), ('Hotel', '0826_D'), ('Day 1 map', 'Day 1.mp4'), ('Yamco', '0839_D'), ("Jenni's", '0861_D')): info(lab, st(clip(k)))
show(); print()
def fix_next(l):         # keep the following line at least KEEP away (or its own gap if that was smaller)
    a = vo(); i = a.index(l)
    if i + 1 < len(a) and st(a[i + 1]) - en(l) < KEEP * S: a[i + 1]['target_timerange']['start'] = fr(en(l) + KEEP * S)
x = st(clip('0806_D')); l = first(x); after(x); fix_next(l)
before('0826_D', ['0809_D']); extend('0826_D', after(st(clip('0826_D'))))
before('Day 1.mp4', ['0824_D']); after(st(clip('Day 1.mp4')))
before('0839_D', ['0832_D', '0833_D']); extend('0834_D', after(st(clip('0839_D'))))
print(); show(); print()
jen = st(clip('0861_D'))
for s in sorted((s for t in X['tracks'] if t['type'] == 'text' for s in t['segments'] if st(s) > jen + S and '\n\n\n\n' in json.loads(mat(s)['content'])['text']), key=st):
    l = first(st(s)); g = st(l) - st(s)
    if g < AFTER * S - TOL:
        a = vo(); i = a.index(l); n = a[i + 1]; n0 = st(n); after(st(s)); fix_next(l)
        assert st(a[i + 2]) - en(n) > .3 * S
        print(f"{json.loads(mat(s)['content'])['text'].split(chr(10))[0]:22} first line {g/S:.2f} -> {(st(l)-st(s))/S:.2f}s after the title; next gap {(st(n)-en(l))/S:.2f}s" + (f' (next line +{(st(n)-n0)/S:.2f}s)' if st(n) != n0 else ''))
a = vo(); assert all(st(q) >= en(p) - TOL for p, q in zip(a, a[1:])), 'VO overlap'
assert all(abs(en(p) - st(q)) < 100 for p, q in zip(vt['segments'], vt['segments'][1:])), 'video gap'
for t in X['tracks']:
    z = sorted(t['segments'], key=st); assert all(st(q) >= en(p) - TOL for p, q in zip(z, z[1:])), t['type']
assert refs_ok(X); print(f"length {L0/S:.2f} -> {X['duration']/S:.2f}s")
if APPLY:
    if capcut_running(): sys.exit('CapCut running')
    shutil.copytree(f'{ROOT}/{N}', f"{BACKUPS}/{N}.snapshot-{time.strftime('%m%d-%H%M%S')}", symlinks=True, ignore=shutil.ignore_patterns('assets'))
    save(N, X, X['duration']); print('saved')
