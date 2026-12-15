# lfv_append.py "<draft>" --from <first DJI file> --to <last DJI file> [--folder DIR] [--new --donor 1208] [--apply]
# Append raw HORIZONTAL footage (full length, capture order) to an LFV draft, skipping clips already in it.
#   --from/--to   inclusive DJI file names (e.g. DJI_20261008194720_0547_D.MP4 … DJI_20261010045242_0958_D.MP4)
#   --folder      default: ~/Documents/DJI/<YYYY-MM of --from>
#   --new         create the draft first by duplicating --donor (a horizontal LFV draft) and emptying it
# Clips keep live audio (vlogs mix VO with live beats); mute later per the copyright audit.
import sys, os, json, copy, glob, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draftlib import *
from mp4info import info
ap = argparse.ArgumentParser(); ap.add_argument('draft'); ap.add_argument('--from', dest='a', required=True)
ap.add_argument('--to', dest='b', required=True); ap.add_argument('--folder'); ap.add_argument('--new', action='store_true')
ap.add_argument('--donor', default='1208'); ap.add_argument('--apply', action='store_true'); A = ap.parse_args()
folder = A.folder or os.path.expanduser(f'~/Documents/DJI/{A.a[4:8]}-{A.a[8:10]}')
if A.new:
    if os.path.exists(f'{ROOT}/{A.draft}'): sys.exit(f'{A.draft} already exists')
    sys.path.insert(0, os.path.expanduser('~/.claude/skills/capcut-edit/queue/plans'))
    if A.apply:
        if capcut_running(): sys.exit('CapCut running')
        import tractor_recut as T1; T1.duplicate(A.donor, A.draft); D, _ = load(A.draft)
    else: D, _ = load(A.donor)
    keep = [t for t in D['tracks'] if t['type'] == 'video'][:1]
    keep[0]['segments'] = keep[0]['segments'][:1]; D['tracks'] = keep; first_is_donor = True
else:
    D, _ = load(A.draft); first_is_donor = False
v = next(t for t in D['tracks'] if t['type'] == 'video')
have = {os.path.basename(m['path']) for m in D['materials']['videos']} if not first_is_donor else set()
paths = sorted(glob.glob(f'{folder}/DJI_*_D.MP4'))
add = []
for p in paths:
    n = os.path.basename(p)
    if not (A.a <= n <= A.b) or n in have: continue
    d, (w, h) = info(p)
    if w > h: add.append((p, d, w, h))
if not add: sys.exit('nothing to add')
seg0 = v['segments'][-1]; mat0 = next(m for m in D['materials']['videos'] if m['id'] == seg0['material_id'])
byid = {m['id']: (c, m) for c, L in D['materials'].items() if isinstance(L, list) for m in L if isinstance(m, dict) and 'id' in m}
if first_is_donor: v['segments'] = []
t = max([s['target_timerange']['start'] + s['target_timerange']['duration'] for s in v['segments']] + [0]); t0 = t
for p, d, w, h in add:
    us = int(d * 1e6)
    m = copy.deepcopy(mat0); m.update(id=U(), path=p, material_name=os.path.basename(p), duration=us, width=w, height=h, local_material_id='')
    D['materials']['videos'].append(m)
    s = copy.deepcopy(seg0); s['id'] = U(); s['material_id'] = m['id']; refs = []
    for r in seg0.get('extra_material_refs', []):
        c, x = byid[r]; x = copy.deepcopy(x); x['id'] = U(); D['materials'][c].append(x); refs.append(x['id'])
    s['extra_material_refs'] = refs; s['volume'] = 1.0
    s['source_timerange'] = {'start': 0, 'duration': us}; s['target_timerange'] = {'start': t, 'duration': us}
    t += us; v['segments'].append(s)
D['duration'] = t
used = {s['material_id'] for tr in D['tracks'] for s in tr['segments']}
D['materials']['videos'] = [m for m in D['materials']['videos'] if m['id'] in used]
assert refs_ok(D)
print(f'{A.draft}: +{len(add)} horizontal clips ({os.path.basename(add[0][0])} … {os.path.basename(add[-1][0])}), '
      f'{len(v["segments"])} clips, {t0/6e7:.1f} → {t/6e7:.1f} min')
if A.apply:
    if capcut_running(): sys.exit('CapCut running')
    if not A.new: backup(A.draft)
    save(A.draft, D, t); print('saved')
