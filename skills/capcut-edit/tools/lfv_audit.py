"""lfv_audit.py "<draft>" — read-only pre-export check of an LFV draft.
Video gaps / offline media / clip speeds, live audio, VO rule, music coverage + volume + banned track,
clicks vs song changes, LUT span, text list (for typos) + overlaps, things running past the end."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__)); from draftlib import load, ROOT
N = sys.argv[1]; X, _ = load(N); S = 1e6; END = X['duration']
M = {m['id']: m for c, L in X['materials'].items() if isinstance(L, list) for m in L if isinstance(m, dict) and 'id' in m}
A = {m['id']: m for m in X['materials'].get('audios', [])}
f = lambda us: f"{int(us//S//60)}:{us/S%60:04.1f}"
tr = lambda s: (s['target_timerange']['start'], s['target_timerange']['start'] + s['target_timerange']['duration'])
issues = []
def bad(msg): issues.append(msg); print('  !!', msg)
print(f'{N}: {f(END)}')
# video
print('VIDEO'); main = [t for t in X['tracks'] if t['type'] == 'video']
for i, t in enumerate(main):
    segs = sorted(t['segments'], key=lambda s: s['target_timerange']['start'])
    if i == 0:
        e = 0
        for s in segs:
            a, b = tr(s)
            if a - e > 40_000: bad(f'gap in main video {f(e)}–{f(a)}')
            e = max(e, b)
        if END - e > 40_000: bad(f'video ends {f(e)} before timeline end {f(END)}')
    for s in segs:
        m = M.get(s['material_id'], {})
        p = m.get('path', '')
        if p.startswith('##_draftpath') : p = os.path.join(ROOT, N, p.split('##/', 1)[-1])
        if p and not os.path.exists(p): bad(f'offline media {os.path.basename(p)} at {f(s["target_timerange"]["start"])}')
        if abs(s.get('speed', 1) - 1) > 0.01: print(f'  note: clip at {f(s["target_timerange"]["start"])} speed {s["speed"]:.2f}')
    live = [s for s in segs if s.get('volume', 0) > 0]
    print(f'  track {i}: {len(segs)} clips, {len(live)} with live audio' + (f' (vol {sorted({round(s["volume"],2) for s in live})})' if live else ''))
# audio
rec, mus, clk = [], [], []
for t in X['tracks']:
    if t['type'] != 'audio': continue
    for s in t['segments']:
        m = A.get(s['material_id'], {}); ty = m.get('type')
        (rec if ty == 'record' else mus if ty == 'music' else clk if 'click' in m.get('name', '').lower() else []).append(s)
        ap = m.get('path', '')
        if '##_draftpath_placeholder' in ap:   # CapCut writes the draft folder as a placeholder
            ap = os.path.expanduser(f'~/Movies/CapCut/User Data/Projects/com.lveditor.draft/{N}/') + ap.split('##/', 1)[1]
        if ap and not os.path.exists(ap): bad(f'offline audio {m.get("name")} at {f(s["target_timerange"]["start"])}')
        if tr(s)[1] > END + 40_000: bad(f'{ty} {m.get("name")} runs past end ({f(tr(s)[1])})')
print(f'VO: {len(rec)} clips')
rec.sort(key=lambda s: s['target_timerange']['start']); e = 0
for s in rec:
    a, b = tr(s); n = A[s['material_id']]['name']
    if abs(s.get('speed', 1) - 1.2) > 0.01: bad(f'VO {n} at {f(a)} speed {s.get("speed",1):.3f}')
    if abs(s.get('volume', 1) - 3.1623) > 0.02: bad(f'VO {n} at {f(a)} volume {s.get("volume",1):.2f}')
    if a < e - 1000: bad(f'VO overlap at {f(a)} ({(e-a)/S:.2f}s)')
    e = max(e, b)
print(f'MUSIC: {len(mus)} segments')
mus.sort(key=lambda s: s['target_timerange']['start']); e = 0
for s in mus:
    a, b = tr(s); m = A[s['material_id']]
    print(f'  {f(a)}–{f(b)}  {m["name"]}  vol {s.get("volume",1):.3f}')
    if a - e > 1_000_000: bad(f'no music {f(e)}–{f(a)}')
    if abs(s.get('volume', 1) - 0.3162) > 0.01: bad(f'music {m["name"]} volume {s.get("volume",1):.3f} (not -10 dB)')
    if m.get('music_id') in ('7449267683298265097', '7378289089068271635'): bad('banned (YouTube-claimed) track: ' + m.get('name', ''))
    e = max(e, b)
if END - e > 1_000_000: bad(f'no music {f(e)}–{f(END)}')
changes = sorted({tr(s)[0] for s in mus if tr(s)[0] > S})
cl = sorted(tr(s)[0] for s in clk)
print(f'CLICKS: {len(cl)} for {len(changes)} song changes')
for c in changes:
    if not any(abs(x - (c - 370_000)) < 200_000 for x in cl): bad(f'no click at song change {f(c)}')
for x in cl:
    if not any(abs(x - (c - 370_000)) < 200_000 for c in changes): bad(f'click at {f(x)} not at a song change')
# LUT
adj = [s for t in X['tracks'] if t['type'] == 'adjust' for s in t['segments']]
luts = [(s, M[r]) for s in adj for r in s.get('extra_material_refs', []) if M.get(r, {}).get('type') == 'lut']
if not luts: bad('no LUT')
for s, m in luts:
    a, b = tr(s); print(f'LUT {os.path.basename(m["path"].split(";")[0])} {m.get("value")} {f(a)}–{f(b)}')
    if a > 40_000 or END - b > 40_000: bad(f'LUT covers {f(a)}–{f(b)}, not the whole video')
    if abs(m.get('value', 0) - 0.5) > 0.01: bad(f'LUT strength {m.get("value")}')
# text
print('TEXT')
for t in X['tracks']:
    if t['type'] != 'text': continue
    segs = sorted(t['segments'], key=lambda s: s['target_timerange']['start']); e = 0
    for s in segs:
        a, b = tr(s); m = M.get(s['material_id'], {})
        try: txt = json.loads(m['content'])['text']
        except Exception: txt = '?'
        if m.get('type') == 'subtitle': continue
        print(f'  {f(a)} {(b-a)/S:4.1f}s  {txt!r}')
        if a < e - 1000: bad(f'text overlap on one track at {f(a)}')
        if b - a < 500_000: bad(f'text {txt!r} only {(b-a)/S:.2f}s')
        if b > END + 40_000: bad(f'text {txt!r} runs past end')
        if txt != txt.strip() or '  ' in txt.replace('\n', ' '): print(f'     note: extra spaces in {txt!r}')
        e = max(e, b)
print(f'\n{len(issues)} issue(s)')
