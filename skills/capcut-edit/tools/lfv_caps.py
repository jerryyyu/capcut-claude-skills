# lfv_caps.py "<draft>" plan.json [--apply] — LFV-style on-screen text, cloned from the Seoul LFV (1024) styles.
# plan.json: [[clip, kind, text, sub?], …] in footage order. clip = DJI file name (preferred: survives edits)
# or timeline index. kinds:
#   T  stop title  "Name" + area underneath (sub = area)     A  area-only card (text = area)
#   L  dish label at the bottom (y −0.62)                     D  day card "Day N" (sub = "Inje, Sokcho, …")
# Titles/area cards hold 2.0 s, labels 2.3 s, day cards 2.6 s, each cut short by the next one in its lane.
# Appends to existing lanes (creates them on a draft with no text yet); rows already present are skipped.
import sys, os, json, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draftlib import *
N, PLANF = sys.argv[1], sys.argv[2]; APPLY = '--apply' in sys.argv; S = 1_000_000
PLAN = json.load(open(PLANF))
DUR = {'T': 2.0, 'A': 2.0, 'L': 2.3, 'D': 2.6}

src, _ = load('1024'); stx = {m['id']: m for m in src['materials']['texts']}
SALL = {m['id']: (k, m) for k, v in src['materials'].items() if isinstance(v, list) for m in v if isinstance(m, dict) and 'id' in m}
def find(txt):
    for t in src['tracks']:
        if t['type'] != 'text': continue
        for s in t['segments']:
            try:
                if json.loads(stx[s['material_id']]['content'])['text'] == txt: return t, s
            except Exception: pass
    raise KeyError(txt)
TPL = {'T': find('LOL Park\n\n\n\nJongno'), 'A': find('\n\n\n\nSeongsu'), 'L': find('banana latte'),
       'D': find('Day 1'), 'Dsub': find('Seoul- Gangnam, Seongsu')}

X, _ = load(N)
V = {m['id']: m for m in X['materials']['videos']}
vid = next(t for t in X['tracks'] if t['type'] == 'video')['segments']
start = [s['target_timerange']['start'] for s in vid]
names = [os.path.basename(V[s['material_id']]['path']) for s in vid]
def idx_of(c):
    if isinstance(c, int): return c
    if c in names: return names.index(c)
    sys.exit(f'clip {c} not in {N}')

def mk(kind, text, a, b):
    t0, s0 = TPL[kind]; m = copy.deepcopy(stx[s0['material_id']]); m['id'] = U()
    c = json.loads(m['content']); c['text'] = text
    if kind in ('T', 'A'):
        n1 = u16(text.split('\n\n\n\n')[0] + '\n\n\n\n')
        c['styles'][0]['range'] = [0, n1]; c['styles'][1]['range'] = [n1, u16(text)]
    else:
        for st in c['styles']: st['range'] = [0, u16(text)]
    m['content'] = json.dumps(c, ensure_ascii=False, separators=(',', ':')); X['materials']['texts'].append(m)
    s = copy.deepcopy(s0); s['id'] = U(); s['material_id'] = m['id']; refs = []
    for r in s0.get('extra_material_refs', []):
        k, x = SALL[r]; x = copy.deepcopy(x); x['id'] = U(); X['materials'].setdefault(k, []).append(x); refs.append(x['id'])
    s['extra_material_refs'] = refs; s['target_timerange'] = {'start': a, 'duration': b - a}
    return s

xt = {m['id']: m for m in X['materials']['texts']}
def lane_of(t):
    s0 = t['segments'][0]
    try: txt = json.loads(xt[s0['material_id']]['content'])['text']
    except Exception: return None
    if xt[s0['material_id']].get('type') == 'subtitle': return None
    y = s0['clip']['transform']['y']
    if txt.startswith('Day '): return 'D'
    if '\n\n\n\n' in txt: return 'T'
    if abs(y + 0.2927) < 0.01: return 'Dsub'
    if abs(y + 0.62) < 0.02: return 'L'
    return None
have = {}
for t in X['tracks']:
    if t['type'] == 'text' and t['segments']:
        k = lane_of(t)
        if k: have.setdefault(k, t)
existing = {(json.loads(xt[s['material_id']]['content'])['text'], s['target_timerange']['start'])
            for t in have.values() for s in t['segments']}

rows = [(idx_of(r[0]), r[1], r[2], r[3] if len(r) > 3 else None) for r in PLAN]
lanes = {'T': [], 'L': [], 'D': [], 'Dsub': []}; skipped = 0
for i, (idx, kind, name, sub) in enumerate(rows):
    a = start[idx]
    same = lambda k: (k in 'TA') == (kind in 'TA') and (k == 'D') == (kind == 'D')
    nxt = [start[r[0]] for r in rows[i + 1:] if same(r[1])]
    b = min([a + int(DUR[kind] * S)] + nxt[:1])
    text = {'T': f'{name}\n\n\n\n{sub}', 'A': f'\n\n\n\n{name}'}.get(kind, name)
    if (text, a) in existing: skipped += 1; continue
    if kind == 'D': lanes['D'].append(mk('D', name, a, b)); lanes['Dsub'].append(mk('Dsub', sub, a, b))
    else: lanes['T' if kind in 'TA' else 'L'].append(mk(kind, text, a, b))
    print(f'{idx:4d} {int(a/S//60):3d}:{a/S%60:04.1f} {kind} {name!r}' + (f' / {sub}' if sub else ''))

ri = max([s.get('track_render_index', 0) for t in X['tracks'] for s in t['segments']] + [0])
for k, segs in lanes.items():
    if not segs: continue
    if k not in have:
        t = copy.deepcopy(TPL['T' if k == 'T' else k][0]); t['id'] = U(); t['segments'] = []; ri += 1
        X['tracks'].append(t); have[k] = t; r = ri
    else: r = have[k]['segments'][0].get('track_render_index', 0)
    for s in segs: s['track_render_index'] = r
    have[k]['segments'] = sorted(have[k]['segments'] + segs, key=lambda s: s['target_timerange']['start'])
assert refs_ok(X)
print(f'{N}: +{sum(map(len, lanes.values()))} text segments ({skipped} already there)')
if APPLY:
    if capcut_running(): sys.exit('CapCut running')
    backup(N); save(N, X, X['duration']); print('saved')
