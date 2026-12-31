"""Standard SFV pass: trim each clip to 1.5 s, mute, Bennetts800 grade, title stack,
dish labels, rating. Small text = 13; title size + stack spacing from draftlib rules.

usage: sfv_pass.py jobs.json [--apply]
jobs.json = [{"draft": "1102 (5)", "title": "Huong\\nXuan", "above": "Vietnamese",
              "under": "Jackson Heights NYC", "labels": [[4, "iced coffee"], [8, "spring rolls"]],
              "stars": 2}]          # labels = [clip index, text]; stars null/0 = no rating
Optional per job: "tsize" (override 35/45), "clip": seconds (default 1.5), "durs": per-clip seconds (overrides clip),
"starts": per-clip in-points in seconds (default 0),
"keep": true = leave clip cuts exactly as they are (only mute, grade and add text).
Labels start at the dish's FIRST appearance and run until the next label (or the rating)."""
import sys, os, json, copy
sys.path.insert(0, os.path.dirname(__file__))
from draftlib import load, save, backup, U, u16, stack_y, title_size

SM = 13
STARS = {1: '🌟\nRecommend', 2: '🌟🌟\nHighly Recommend', 3: '🌟🌟🌟\nStrongly Recommend', 4: '🌟🌟🌟🌟\nStrongly Recommend'}
G, _ = load('0730')            # grade donor (adjust track + LUT)
S, _ = load('1001 (2)')        # caption style donor (RailroadGCC presets)
smat = {m['id']: m for m in S['materials']['texts']}
sanim = {a['id']: a for a in S['materials']['material_animations']}
tmpl = {}
for tr in S['tracks']:
    if tr['type'] != 'text': continue
    for s in tr['segments']:
        tx = json.loads(smat[s['material_id']]['content'])['text']
        for key, want in [('title', 'Forsythia'), ('label', 'agnolotti'), ('above', 'Pasta'),
                          ('under', 'Lower East Side NYC'), ('rating', STARS[2])]:
            if tx == want: tmpl[key] = s
assert len(tmpl) == 5, 'caption donor 1001 (2) changed'

def run(J, apply):
    N = J['draft']; D, _ = load(N); CLIP = int(J.get('clip', 1.5) * 1e6)
    if any(t['type'] in ('text', 'adjust') for t in D['tracks']):
        print(N, ': already has text/adjust — skipped'); return
    vm = {v['id']: v for v in D['materials']['videos']}
    vt = [x for x in D['tracks'] if x['type'] == 'video'][0]; t = 0
    for i, s in enumerate(vt['segments']):
        d = min(int(J['durs'][i] * 1e6) if 'durs' in J else CLIP, vm[s['material_id']].get('duration') or CLIP)
        if J.get('keep'): s['volume'] = 0.0; t = s['target_timerange']['start'] + s['target_timerange']['duration']; continue
        a = int((J['starts'][i] if 'starts' in J else 0) * 1e6)     # optional in-point per clip (seconds)
        d = min(d, (vm[s['material_id']].get('duration') or d) - a)
        s['source_timerange'] = {'start': a, 'duration': d}
        s['target_timerange'] = {'start': t, 'duration': d}; s['volume'] = 0.0; t += d
    TOTAL = t; D['duration'] = t; starts = [s['target_timerange']['start'] for s in vt['segments']]
    adj = copy.deepcopy([x for x in G['tracks'] if x['type'] == 'adjust'][0]); sg = adj['segments'][0]
    ids = {sg['material_id'], *sg['extra_material_refs']}
    for cat, lst in G['materials'].items():
        if isinstance(lst, list):
            for m in lst:
                if isinstance(m, dict) and m.get('id') in ids:
                    D['materials'].setdefault(cat, []).append(copy.deepcopy(m))
    sg['target_timerange'] = {'start': 0, 'duration': TOTAL}; D['tracks'].append(adj)

    def cap(key, text, start, dur, size, y):
        s0 = tmpl[key]; m = copy.deepcopy(smat[s0['material_id']]); m['id'] = U()
        c = json.loads(m['content']); c['text'] = text
        for st in c['styles']: st['range'] = [0, u16(text)]; st['size'] = size
        m['font_size'] = float(size); m['content'] = json.dumps(c, ensure_ascii=False, separators=(',', ':'))
        s = copy.deepcopy(s0); s['id'] = U(); s['material_id'] = m['id']; refs = []
        for r in s0['extra_material_refs']:
            a = copy.deepcopy(sanim[r]); a['id'] = U(); D['materials']['material_animations'].append(a); refs.append(a['id'])
        s['extra_material_refs'] = refs; s['target_timerange'] = {'start': int(start), 'duration': int(dur)}
        s['clip']['transform']['y'] = y; D['materials']['texts'].append(m); return s

    title = J['title']; tsize = J.get('tsize') or title_size(title); ay, uy = stack_y(title, tsize)
    L = sorted(J['labels']); rating = STARS.get(J.get('stars') or 0)
    rate_at = starts[-1] if rating else TOTAL; first = starts[1] if len(starts) > 1 else TOTAL
    main = [cap('title', title, 0, first, tsize, 0.0)]
    for k, (i, txt) in enumerate(L):
        end = starts[L[k + 1][0]] if k + 1 < len(L) else rate_at
        main.append(cap('label', txt, starts[i], end - starts[i], SM, -0.697))
    tracks = [main]
    if rating: tracks.append([cap('rating', rating, rate_at, TOTAL - rate_at, SM, 0.169)])
    if J.get('above'): tracks.append([cap('above', J['above'], 0, first, SM, ay)])
    if J.get('under'): tracks.append([cap('under', J['under'], 0, first, SM, uy)])
    base = max([s.get('track_render_index', 0) for tr in D['tracks'] for s in tr['segments']] + [0])
    for k, segs in enumerate(tracks):
        for s in segs: s['track_render_index'] = base + 1 + k
        D['tracks'].append({'id': U(), 'type': 'text', 'flag': 0, 'attribute': 0, 'name': '',
                            'is_default_name': True, 'segments': segs})
    print(f"{N}: {len(starts)} clips {TOTAL/1e6:.1f}s | title {title!r} {tsize} stack {ay}/{uy} | " +
          ' | '.join(f"{starts[i]/1e6:.1f} {x!r}" for i, x in L) + (f" | rating {rate_at/1e6:.1f}" if rating else ''))
    if apply:
        backup(N); save(N, D, duration=TOTAL); print('   written')

if __name__ == '__main__':
    for J in json.load(open(sys.argv[1])): run(J, '--apply' in sys.argv)
