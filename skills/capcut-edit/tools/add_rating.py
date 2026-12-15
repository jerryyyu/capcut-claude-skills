"""add_rating.py "<draft>" <stars>  — rating on the last clip (size 13, y 0.169); the last
food label (y -0.697) is cut to end where the rating starts. Clones that label's styling."""
import sys, json, copy, uuid
from draftlib import *
STARS = {1: '🌟\nRecommend', 2: '🌟🌟\nHighly Recommend', 3: '🌟🌟🌟\nStrongly Recommend', 4: '🌟🌟🌟🌟\nStrongly Recommend'}
N, RATE = sys.argv[1], STARS[int(sys.argv[2])]
D, _ = load(N)
m = {x['id']: x for x in D['materials']['texts']}
txt = lambda s: json.loads(m[s['material_id']]['content'])['text']
segs = [(t, s) for t in D['tracks'] if t['type'] == 'text' for s in t['segments'] if m[s['material_id']].get('type') != 'subtitle']
if any('Recommend' in txt(s) for _, s in segs): sys.exit('already rated')
v = next(t for t in D['tracks'] if t['type'] == 'video')
last = v['segments'][-1]['target_timerange']; R0 = last['start']; END = R0 + last['duration']
food = [s for _, s in segs if abs(s['clip']['transform']['y'] + 0.697) < 0.01]
src = max(food, key=lambda s: s['target_timerange']['start'])
src['target_timerange']['duration'] = min(src['target_timerange']['duration'], R0 - src['target_timerange']['start'])
new = lambda: str(uuid.uuid4()).upper()
mt = copy.deepcopy(m[src['material_id']]); mt['id'] = new()
c = json.loads(mt['content']); c['text'] = RATE
for st in c['styles']: st['range'] = [0, len(RATE.encode('utf-16-le')) // 2]; st['size'] = 13
mt['content'] = json.dumps(c, ensure_ascii=False, separators=(',', ':')); mt['font_size'] = 13.0
D['materials']['texts'].append(mt)
seg = copy.deepcopy(src); seg['id'] = new(); seg['material_id'] = mt['id']; refs = []
for r in seg['extra_material_refs']:
    for L in D['materials'].values():
        if isinstance(L, list):
            hit = next((x for x in L if isinstance(x, dict) and x.get('id') == r), None)
            if hit: h = copy.deepcopy(hit); h['id'] = new(); L.append(h); refs.append(h['id']); break
seg['extra_material_refs'] = refs
seg['target_timerange'] = {'start': R0, 'duration': END - R0}; seg['clip']['transform']['y'] = 0.169
free = lambda t: all(s['target_timerange']['start'] + s['target_timerange']['duration'] <= R0 or s['target_timerange']['start'] >= END for s in t['segments'])
tr = next(t for t in D['tracks'] if t['type'] == 'text' and t['segments'] and m[t['segments'][0]['material_id']].get('type') != 'subtitle' and free(t))
seg['track_render_index'] = tr['segments'][0].get('track_render_index', seg.get('track_render_index'))
tr['segments'].append(seg); tr['segments'].sort(key=lambda s: s['target_timerange']['start'])
save(N, D); print(f'{N}: rating {R0/1e6:.2f}-{END/1e6:.2f}s; {txt(src)!r} ends {R0/1e6:.2f}s')
