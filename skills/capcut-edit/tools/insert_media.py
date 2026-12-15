# insert_media.py "<draft>" plan.json [--apply] — insert rendered MP4s (maps, rating cards…) into the main video track,
# rippling everything at/after each insert point later. plan.json:
#   [{"file": "/abs/clip.mp4", "before_text": "Day 2"}            insert where that text card starts
#    {"file": "...", "after_text": "Atomix\n\n\n\nNoMad", "section_end": true}   insert where that stop's section ends
#                                                                               (= start of the next stop title)
#    {"file": "...", "at": 15.0}]                                  or an explicit timeline second
#   optional "drop_text": true on a before_text item removes that text card (and a Day card's sub-line) —
#   used when the inserted map already shows "Day N".
# Inserts are processed from the end of the timeline backwards so earlier anchors don't move.
import sys, os, json, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draftlib import *
from mp4info import info
N, PF = sys.argv[1], sys.argv[2]; APPLY = '--apply' in sys.argv; S = 1_000_000
PLAN = json.load(open(PF))
X, _ = load(N); XT = {m['id']: m for m in X['materials']['texts']}
def txt(s):
    try: return json.loads(XT[s['material_id']]['content'])['text']
    except Exception: return None
texts = [(t, s, txt(s)) for t in X['tracks'] if t['type'] == 'text' for s in t['segments']]
titles = sorted(s['target_timerange']['start'] for _, s, x in texts if x and '\n\n\n\n' in x and not x.startswith('\n'))
def anchor(it):
    if 'at' in it: return int(it['at'] * S)
    key = it.get('before_text') or it.get('after_text')
    hit = [s for _, s, x in texts if x == key]
    if not hit: sys.exit(f'text not found: {key!r}')
    a = hit[0]['target_timerange']['start']
    if 'after_text' in it:
        nxt = [t for t in titles if t > a]
        a = nxt[0] if nxt else X['duration']
    return a
vt = next(t for t in X['tracks'] if t['type'] == 'video'); seg0 = vt['segments'][0]
byid = {m['id']: (c, m) for c, L in X['materials'].items() if isinstance(L, list) for m in L if isinstance(m, dict) and 'id' in m}
mat0 = byid[seg0['material_id']][1]
items = sorted(((anchor(it), k, it) for k, it in enumerate(PLAN)), key=lambda x: (-x[0], -x[1]))
for a, _, it in items:
    p = it['file']; d, (w, h) = info(p); us = int(d * S)
    # the insert point must be a clip boundary
    starts = [s['target_timerange']['start'] for s in vt['segments']]
    a = min(starts + [X['duration']], key=lambda b: abs(b - a))
    if it.get('drop_text'):
        for tr, s, x in list(texts):
            if s['target_timerange']['start'] == a and x and (x == it.get('before_text') or tr is not None and abs(s['clip']['transform']['y'] + 0.2927) < 0.01):
                tr['segments'].remove(s); texts.remove((tr, s, x))
    for tr in X['tracks']:
        for s in tr['segments']:
            if s['target_timerange']['start'] >= a: s['target_timerange']['start'] += us
    m = copy.deepcopy(mat0); m.update(id=U(), path=p, material_name=os.path.basename(p), duration=us, width=w, height=h, local_material_id='')
    X['materials']['videos'].append(m)
    s = copy.deepcopy(seg0); s['id'] = U(); s['material_id'] = m['id']; refs = []
    for r in seg0.get('extra_material_refs', []):
        c, x = byid[r]; x = copy.deepcopy(x); x['id'] = U(); X['materials'][c].append(x); refs.append(x['id'])
    s['extra_material_refs'] = refs; s['volume'] = 0.0; s['speed'] = 1.0
    s['clip'] = {**s.get('clip', {}), 'scale': {'x': 1.0, 'y': 1.0}, 'transform': {'x': 0.0, 'y': 0.0}}
    s['source_timerange'] = {'start': 0, 'duration': us}; s['target_timerange'] = {'start': a, 'duration': us}
    vt['segments'].append(s); vt['segments'].sort(key=lambda q: q['target_timerange']['start'])
    X['duration'] += us
    print(f'{a / S:8.1f}s  +{d:4.1f}s  {os.path.basename(p)}')
for tr in X['tracks']: tr['segments'] = [q for q in tr['segments'] if q['target_timerange']['duration'] > 0]
assert refs_ok(X)
print(f'{N}: now {X["duration"] / 6e7:.1f} min')
if APPLY:
    if capcut_running(): sys.exit('CapCut running')
    backup(N); save(N, X, X['duration']); print('saved')
