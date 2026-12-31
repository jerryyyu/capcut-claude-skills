# lfv_to_sfv.py job.json [--apply] — build a NEW vertical SFV draft from a stop in a recorded LFV:
# the LFV's own recorded VO lines for that stop + the vertical clips shot there, then the standard SFV pass
# (trim to per-clip durations, mute, grade, title stack, labels, optional rating) and copy the VO .aac files in.
#
# job.json:
# { "lfv": "1024",                       LFV draft holding the recorded VO (1.2x)
#   "donor": "1018 (5)",                 any vertical SFV draft to duplicate (canvas/settings)
#   "draft": "1214",                     NEW draft name (must not exist)
#   "pieces": [[327.0, 347.17]],         LFV timeline seconds of the VO to use, in order (gaps are closed up)
#   "clips": ["DJI_20261003112936_0087_D.MP4", …],   vertical clips in the order they should play
#   "folder": "~/Documents/DJI/2026-10", optional; default from the first clip's date
#   "durs": [2.0, …],                    seconds per clip; should sum to the VO length (script warns if not)
#   "starts": [0.4, …],                  optional in-point per clip (default 0)
#   "title": "Ugly\nBakery", "above": "Cream Bread", "under": "Mangwon Seoul",
#   "labels": [[6, "peach cream bread"]], "stars": null }
import sys, os, json, copy, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.expanduser('~/.claude/skills/capcut-edit/queue/plans'))
from draftlib import *
from mp4info import info
J = json.load(open(sys.argv[1])); APPLY = '--apply' in sys.argv; S = 1_000_000
HERE = os.path.dirname(os.path.abspath(__file__))
DST, SRC = J['draft'], J['donor']
if os.path.exists(f'{ROOT}/{DST}'): sys.exit(f'{DST} already exists — pick a new name')
c0 = J['clips'][0]
folder = os.path.expanduser(J.get('folder') or f'~/Documents/DJI/{c0[4:8]}-{c0[8:10]}')
paths = [f'{folder}/{c}' for c in J['clips']]
for p in paths: assert os.path.exists(p), p
import tractor_recut as T1
if APPLY:
    if capcut_running(): sys.exit('CapCut running')
    T1.duplicate(SRC, DST); X, _ = load(DST)
else: X, _ = load(SRC)
vt = next(t for t in X['tracks'] if t['type'] == 'video'); seg0 = vt['segments'][0]
XB = {m['id']: (c, m) for c, L in X['materials'].items() if isinstance(L, list) for m in L if isinstance(m, dict) and 'id' in m}
mat0 = XB[seg0['material_id']][1]; segs = []; t = 0
for p in paths:
    d, (w, h) = info(p); us = int(d * S)
    if w > h: print('WARNING horizontal clip in an SFV:', os.path.basename(p))
    m = copy.deepcopy(mat0); m.update(id=U(), path=p, material_name=os.path.basename(p), duration=us, width=w, height=h, local_material_id='')
    X['materials']['videos'].append(m)
    s = copy.deepcopy(seg0); s['id'] = U(); s['material_id'] = m['id']; refs = []
    for r in seg0.get('extra_material_refs', []):
        c, x = XB[r]; x = copy.deepcopy(x); x['id'] = U(); X['materials'][c].append(x); refs.append(x['id'])
    s['extra_material_refs'] = refs; s['source_timerange'] = {'start': 0, 'duration': us}; s['target_timerange'] = {'start': t, 'duration': us}
    t += us; segs.append(s)
vt['segments'] = segs; X['tracks'] = [vt]
# VO pieces from the LFV
G, _ = load(J['lfv']); GB = {m['id']: (c, m) for c, L in G['materials'].items() if isinstance(L, list) for m in L if isinstance(m, dict) and 'id' in m}
A = {m['id']: m for m in G['materials']['audios']}; ntr = None; T0 = 0
for a_s, b_s in J['pieces']:
    hit = [(tr, s) for tr in G['tracks'] if tr['type'] == 'audio' for s in tr['segments']
           if A[s['material_id']].get('type') == 'record' and s['target_timerange']['start'] < b_s * S
           and s['target_timerange']['start'] + s['target_timerange']['duration'] > a_s * S]
    if not hit: sys.exit(f'no recorded VO between {a_s} and {b_s}s in {J["lfv"]}')
    for at, vs in sorted(hit, key=lambda h: h[1]['target_timerange']['start']):
        sp = vs.get('speed', 1.0); a0 = vs['target_timerange']['start']
        a = max(int(a_s * S), a0); b = min(int(b_s * S), a0 + vs['target_timerange']['duration'])
        if ntr is None: ntr = copy.deepcopy(at); ntr['id'] = U(); ntr['segments'] = []
        s2 = copy.deepcopy(vs); s2['id'] = U()
        c, m = GB[vs['material_id']]; m = copy.deepcopy(m); m['id'] = U(); X['materials'].setdefault(c, []).append(m); s2['material_id'] = m['id']
        refs = []
        for r in vs.get('extra_material_refs', []):
            c, x = GB[r]; x = copy.deepcopy(x); x['id'] = U(); X['materials'].setdefault(c, []).append(x); refs.append(x['id'])
        s2['extra_material_refs'] = refs
        s2['source_timerange'] = {'start': vs['source_timerange']['start'] + int((a - a0) * sp), 'duration': int((b - a) * sp)}
        s2['target_timerange'] = {'start': T0, 'duration': b - a}; T0 += b - a
        ntr['segments'].append(s2)
if ntr: X["tracks"].append(ntr)   # no pieces = clips-only draft (VO recorded later)
X["duration"] = t
assert refs_ok(X)
tot = sum(J['durs'])
print(f'{DST}: {len(segs)} clips, VO {T0 / S:.1f}s, durs sum {tot:.1f}s' + ('' if abs(tot - T0 / S) < 0.4 else '  ← adjust durs to match the VO'))
if APPLY:
    save(DST, X, t); print('built')
    job = {k: J[k] for k in ('title', 'under', 'labels', 'stars', 'durs', 'starts') if k in J}; job['draft'] = DST
    if J.get('above'): job['above'] = J['above']
    jf = f'{HERE}/../queue/plans/jobs_{DST.replace(" ", "_")}.json'; json.dump([job], open(jf, 'w'), ensure_ascii=False)
    subprocess.run([sys.executable, f'{HERE}/sfv_pass.py', jf, '--apply'], check=True)
    subprocess.run([sys.executable, f'{HERE}/fix_vo_files.py', DST, '--apply'], check=True)
