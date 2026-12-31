#!/usr/bin/env python3
"""media_library.py "<draft>" --from DJI_a.MP4 --to DJI_b.MP4 [--dir ~/Documents/DJI/2026-12] [--drop-day 20261003 ...] [--apply]
Imports every clip in the file-name range into a draft's media panel, and drops leftover panel entries from the given
shoot days (only if the timeline doesn't use them). Never touches the timeline or any footage. CapCut must be closed."""
import argparse, copy, json, os, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draftlib import *
from mp4info import info
def photo_size(p):
    o = subprocess.run(['sips', '-g', 'pixelWidth', '-g', 'pixelHeight', '-g', 'orientation', p], capture_output=True, text=True).stdout
    g = {l.split(':')[0].strip(): l.split(':')[1].strip() for l in o.splitlines()[1:] if ':' in l}; w, h = int(g['pixelWidth']), int(g['pixelHeight'])
    return (h, w) if g.get('orientation') in ('5', '6', '7', '8') else (w, h)
a = argparse.ArgumentParser(); a.add_argument('draft'); a.add_argument('--from', dest='lo', required=True); a.add_argument('--to', dest='hi', required=True)
a.add_argument('--dir', default='~/Documents/DJI/2026-12'); a.add_argument('--drop-day', nargs='*', default=[]); a.add_argument('--drop-other', action='store_true', help='also drop unused entries that are not DJI clips'); a.add_argument('--apply', action='store_true'); a = a.parse_args()
R = f'{ROOT}/{a.draft}'; folder = os.path.expanduser(a.dir); mp, vp = f'{R}/draft_meta_info.json', f'{R}/draft_virtual_store.json'
M, V = json.load(open(mp)), json.load(open(vp)); D, _ = load(a.draft)
used = {os.path.basename(m.get('path') or '') for k in ('videos', 'audios') for m in D['materials'].get(k, [])}
pool = next(x for x in M['draft_materials'] if x['type'] == 0); links = next(x for x in V['draft_virtual_store'] if x['type'] == 1)
base = lambda x: os.path.basename(x['file_Path'])
drop = [x for x in pool['value'] if (any(base(x).startswith('DJI_' + d) for d in a.drop_day) or (a.drop_other and not base(x).startswith('DJI_'))) and base(x) not in used]
gone = {x['id'] for x in drop}; keep = [x for x in pool['value'] if x['id'] not in gone]; have = {base(x) for x in keep}
tmpl = next(x for x in pool['value'] if x['metetype'] == 'video')
files = [f for f in sorted(os.listdir(folder)) if a.lo <= f <= a.hi and f.upper().endswith(('.MP4', '.MOV', '.JPG', '.HEIC'))]
now = time.time(); new = []
for i, f in enumerate([f for f in files if f not in have]):
    still = f.upper().endswith(('.JPG', '.HEIC'))
    try: d, (w, h) = (5.0, photo_size(f'{folder}/{f}')) if still else info(f'{folder}/{f}')
    except Exception as e: print('unreadable, skipped:', f); files.remove(f); continue
    us = round(d * 1e6); x = copy.deepcopy(tmpl)
    x.update(id=U(), file_Path=f'{folder}/{f}', extra_info=f, duration=us, width=w, height=h, create_time=int(os.path.getmtime(f'{folder}/{f}')),
             import_time=int(now), import_time_ms=int(now * 1e6) + i, roughcut_time_range={'start': 0, 'duration': us}, metetype='photo' if still else 'video'); new.append(x)
pool['value'] = keep + new
links['value'] = [y for y in links['value'] if y['child_id'] not in gone] + [{'child_id': x['id'], 'parent_id': ''} for x in new]
P = pool['value']; assert set(files) <= {base(x) for x in P} and len({x['id'] for x in P}) == len(P)
print(f'{a.draft}: {len(files)} clips in range, {len(new)} added, {len(drop)} leftovers removed, panel now {len(P)}, missing files {sum(not os.path.exists(x["file_Path"]) for x in P if x["file_Path"].startswith("/"))}')
if a.apply:
    if capcut_running(): sys.exit('CapCut is running - refusing to write')
    b = f'{BACKUPS}/{a.draft}.library-{time.strftime("%m%d-%H%M%S")}'; os.makedirs(b); shutil.copy2(mp, b); shutil.copy2(vp, b)
    for p, o in ((mp, M), (vp, V)): open(p, 'w').write(json.dumps(o, ensure_ascii=False, separators=(',', ':')))
    print('saved')
