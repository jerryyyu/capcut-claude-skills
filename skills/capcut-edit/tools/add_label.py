"""add_label.py "<draft>" <clip index> "<text>"  — split a food label (y -0.697) at a clip.
The food label covering that clip's start is cut to end there; a clone with the new text runs
from the clip start to where the old label ended. Use for a dish the creator adds after the pass."""
import sys, json, copy, uuid
from draftlib import *
N, IDX, TEXT = sys.argv[1], int(sys.argv[2]), sys.argv[3]
if capcut_running(): sys.exit('CapCut running')
D, _ = load(N)
m = {x['id']: x for x in D['materials']['texts']}
v = next(t for t in D['tracks'] if t['type'] == 'video')
T0 = v['segments'][IDX]['target_timerange']['start']
tr, src = next((t, s) for t in D['tracks'] if t['type'] == 'text' for s in t['segments']
               if m[s['material_id']].get('type') != 'subtitle' and abs(s['clip']['transform']['y'] + 0.697) < 0.01
               and s['target_timerange']['start'] < T0 < s['target_timerange']['start'] + s['target_timerange']['duration'])
end = src['target_timerange']['start'] + src['target_timerange']['duration']
src['target_timerange']['duration'] = T0 - src['target_timerange']['start']
new = lambda: str(uuid.uuid4()).upper()
mt = copy.deepcopy(m[src['material_id']]); mt['id'] = new()
c = json.loads(mt['content']); c['text'] = TEXT
for st in c['styles']: st['range'] = [0, len(TEXT.encode('utf-16-le')) // 2]
mt['content'] = json.dumps(c, ensure_ascii=False, separators=(',', ':'))
D['materials']['texts'].append(mt)
seg = copy.deepcopy(src); seg['id'] = new(); seg['material_id'] = mt['id']; refs = []
for r in seg['extra_material_refs']:
    for L in D['materials'].values():
        if isinstance(L, list):
            hit = next((x for x in L if isinstance(x, dict) and x.get('id') == r), None)
            if hit: h = copy.deepcopy(hit); h['id'] = new(); L.append(h); refs.append(h['id']); break
seg['extra_material_refs'] = refs
seg['target_timerange'] = {'start': T0, 'duration': end - T0}
tr['segments'].append(seg); tr['segments'].sort(key=lambda s: s['target_timerange']['start'])
save(N, D); print(f'{N}: {TEXT!r} {T0/1e6:.2f}-{end/1e6:.2f}s')
