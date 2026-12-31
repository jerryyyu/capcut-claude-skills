# cdmx_intro_spacing.py [--apply] - the creator 2026-12-23: intro lines in 1214 (2) are too tight between sentences; slow clips
# if needed, shorten clips where the break is long (before Yamco, at Yamco).
# Re-times only the clips and VO between the sizzle and Jenni's. The new layout is exactly as long as the old one, so
# nothing from Jenni's on moves (music, clicks, titles included). Stops if the creator changed this stretch. Snapshot first.
import sys, os, json, copy, shutil, time
sys.path.insert(0, os.path.expanduser('~/.claude/skills/capcut-edit/tools'))
from draftlib import *
APPLY = '--apply' in sys.argv; N = '1214 (2)'; S = 1_000_000
fr = lambda sec: round(round(sec * 30) * S / 30)
# clip -> new length (s); None = takes whatever is left before Jenni's
CLIPS = [('0806_D', 4.4), ('0807_D', 4.25), ('0808_D', 3.9), ('0809_D', 2.6), ('0810_D', 3.9),
         ('0826_D', 5.1), ('0831_D', 4.9), ('0812_D', 7.0), ('0814_D', 3.2), ('0815_D', 2.9), ('0821_D', 3.5),
         ('0819_D', 2.7), ('0818_D', 4.7), ('0824_D', 4.8), ('Day 1', None), ('0832_D', 2.15), ('0833_D', 2.15),
         ('0839_D', 2.47), ('0834_D', 2.3), ('0835_D', 2.0), ('0836_D', 1.9), ('0837_D', 2.6), ('0838_D', 'rest')]
# VO in order: (recording, source start seen, gap before it (s) or ('clip', offset))
VO = [('Voiceover2_1798058496733', 2.27, ('0806_D', .30)), ('Voiceover2_1798058496733', 9.68, .80),
      ('Voiceover2_1798058496733', 15.71, ('0809_D', .20)), ('Voiceover2_1798058496733', 22.60, ('0826_D', .20)),
      ('Voiceover2_1798058496733', 27.92, .75), ('Voiceover4_1798058569979', 2.29, .30), ('Voiceover4_1798058569979', 5.90, .75),
      ('Voiceover4_1798058569979', 13.18, ('0815_D', .25)), ('Voiceover4_1798058569979', 19.48, ('0819_D', .20)),
      ('Voiceover4_1798058569979', 22.20, .30), ('Voiceover7_1798058667643', .92, ('0824_D', .20)),
      ('Voiceover7_1798058667643', 6.10, ('Day 1', .55)), ('Voiceover7_1798058667643', 16.99, ('0839_D', .25)),
      ('Voiceover7_1798058667643', 21.60, .70), ('Voiceover8_1798058713644', .55, .70)]
X, _ = load(N); mats = X['materials']
M = {m['id']: (c, m) for c, L in mats.items() if isinstance(L, list) for m in L if isinstance(m, dict) and 'id' in m}
fn = lambda s: os.path.basename(M[s['material_id']][1].get('path') or '')
T = lambda s: s['target_timerange']; end = lambda s: T(s)['start'] + T(s)['duration']
def setspeed(s, v):
    s['speed'] = v
    for r in s['extra_material_refs']:
        if r in M and M[r][0] == 'speeds': M[r][1]['speed'] = v
vt = next(t for t in X['tracks'] if t['type'] == 'video')
i0 = next(i for i, s in enumerate(vt['segments']) if T(s)['start'] >= 14.9 * S and '0806_D' in fn(s))
run = vt['segments'][i0:i0 + len(CLIPS)]; nxt = vt['segments'][i0 + len(CLIPS)]
if not all(k in fn(s) for (k, _), s in zip(CLIPS, run)): sys.exit('clips in the intro changed order - the creator edited it, stop')
if '0861_D' not in fn(nxt): sys.exit("clip after the intro isn't Jenni's opener, stop")
old = {id(s): dict(T(s)) for s in run}; A0, B0 = T(run[0])['start'], T(nxt)['start']
texts = [s for t in X['tracks'] if t['type'] == 'text' for s in t['segments'] if A0 <= T(s)['start'] < B0]
own = {id(x): next((c, T(x)['start'] - old[id(c)]['start']) for c in run if old[id(c)]['start'] <= T(x)['start'] < old[id(c)]['start'] + old[id(c)]['duration']) for x in texts}
cur = A0; at = {}
for (k, d), s in zip(CLIPS, run):
    at[k] = cur; m = M[s['material_id']][1]
    d = B0 - cur if d == 'rest' else (T(s)['duration'] if d is None else fr(d))
    avail = m['duration'] - s['source_timerange']['start'] - 5000
    if k == 'Day 1': pass
    elif d <= avail: setspeed(s, 1.0); s['source_timerange']['duration'] = d
    else:
        v = avail / d; assert v >= .5, (k, v); setspeed(s, v); s['source_timerange']['duration'] = avail
    s['target_timerange'] = {'start': cur, 'duration': d}
    print(f"{cur/S:6.2f} {k:7} {old[id(s)]['duration']/S:.2f} -> {d/S:.2f}s  {s['speed']:.2f}x"); cur += d
assert cur == B0
for x in texts:
    c, off = own[id(x)]; T(x)['start'] = T(c)['start'] + off
    print(f"text {T(x)['start']/S:.2f}+{T(x)['duration']/S:.2f}")
main = max((t for t in X['tracks'] if t['type'] == 'audio' and any(M[s['material_id']][1].get('type') == 'record' for s in t['segments'])), key=lambda t: len(t['segments']))
find = lambda f, a: next((s for s in main['segments'] if f in fn(s) and abs(s['source_timerange']['start'] / S - a) < .1 and T(s)['start'] < B0), None)
new = []
for f, a, w in VO:
    s = find(f, a)
    if s is None: sys.exit(f'line {f} @{a} changed, stop')
    T(s)['start'] = at[w[0]] + fr(w[1]) if isinstance(w, tuple) else end(new[-1]) + fr(w); new.append(s)
# opening line over the sizzle: split at the sentence end (silence 7.94-8.34) and open it up
s1 = find('Voiceover1_1798058460679', 1.05); assert s1 and s1['source_timerange']['duration'] > 12 * S, 'opening line changed'
s2 = copy.deepcopy(s1); s2['id'] = U(); m = copy.deepcopy(M[s1['material_id']][1]); m['id'] = U(); mats['audios'].append(m); s2['material_id'] = m['id']
refs = []
for r in s1['extra_material_refs']:
    c, x = M[r]; x = copy.deepcopy(x); x['id'] = U(); mats[c].append(x); refs.append(x['id'])
s2['extra_material_refs'] = refs
q = s1['source_timerange']; stop = q['start'] + q['duration']; sp = s1['speed']
d1 = fr((8.06 - q['start'] / S) / sp); d2 = fr((stop / S - 8.26) / sp)
s1['source_timerange'] = {'start': q['start'], 'duration': int(d1 * sp)}; T(s1)['duration'] = d1
s2['source_timerange'] = {'start': int(8.26 * S), 'duration': min(int(d2 * sp), stop - int(8.26 * S))}
s2['target_timerange'] = {'start': end(s1) + fr(.7), 'duration': d2}
main['segments'].append(s2); main['segments'].sort(key=lambda s: T(s)['start'])
sg = [s for s in main['segments'] if T(s)['start'] <= B0 + S]
for p, n in zip(sg, sg[1:]):
    g = (T(n)['start'] - end(p)) / S; print(f"VO {T(p)['start']/S:6.2f}-{end(p)/S:6.2f}  gap {g:.2f}"); assert g > .15, 'too tight'
assert refs_ok(X); print('length', X['duration'] / S)
if APPLY:
    if capcut_running(): sys.exit('CapCut running')
    shutil.copytree(f'{ROOT}/{N}', f"{BACKUPS}/{N}.snapshot-{time.strftime('%m%d-%H%M%S')}", symlinks=True, ignore=shutil.ignore_patterns('assets'))
    save(N, X, X['duration']); print('saved')
