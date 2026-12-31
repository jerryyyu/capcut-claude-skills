# vo_speed.py "<draft>" [--to 1.1] [--outro-song "<donor draft>" "<song name>"] [--apply]
# The creator 2026-12-21: 1.2x VO is too fast for LFVs -> 1.1x. Slows every recorded VO line and stretches the timeline under
# each line by the same ratio (nothing is stretched between lines), so words stay on the same picture, pauses keep their
# length and lines can't overlap. Lines already at or below the target speed are left alone.
# Picture (the creator 2026-12-22: "extend clips rather than just spamming 0.9 and slow down"): each clip keeps its own speed and
# gets longer from spare footage (tail, then head). A clip with none left borrows from its neighbours: cuts may drift up to
# DRIFT frames from the ideal spot (labels on that cut move along). Slowing is the last resort. Chosen by a small DP.
# Text, photos, adjust layers and songs follow the same time map; clicks keep their lead on the song change.
# --outro-song: if the LAST song runs out of music, switch to that song (cloned from donor) at the latest rendered
# closing card (Rating/Outro) the old song can still reach.
import sys, os, copy, bisect, shutil, time, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draftlib import *
ap = argparse.ArgumentParser(); ap.add_argument('draft'); ap.add_argument('--to', type=float, default=1.1)
ap.add_argument('--outro-song', nargs=2); ap.add_argument('--drift', type=int, default=18); ap.add_argument('--from-snapshot', help='rebuild the draft from this untouched snapshot folder')
ap.add_argument('--expect', help='with --from-snapshot: JSON the live draft must still match, else stop (the creator edited it)')
ap.add_argument('--refit', help='draft already at target speed but fitted by the old slow-first version: give that run\'s queue/done JSON; only re-fits the picture (keeps hand edits)')
ap.add_argument('--was', type=float, default=1.2); ap.add_argument('--apply', action='store_true'); O = ap.parse_args()
N = O.draft; S = 1_000_000
if O.apply and capcut_running(): sys.exit('CapCut running')
fr = lambda us: round(round(us * 30 / S) * S / 30)
def index(X): return {m['id']: (k, m) for k, L in X['materials'].items() if isinstance(L, list) for m in L if isinstance(m, dict) and 'id' in m}
if O.from_snapshot:
    import json
    def sig(D):
        M = {m['id']: m for L in D['materials'].values() if isinstance(L, list) for m in L if isinstance(m, dict) and 'id' in m}
        return [[(s['target_timerange'][k] / 2e4) for k in ('start', 'duration')] + [s.get('volume', 1) * 10, M.get(s['material_id'], {}).get('content') or os.path.basename(M.get(s['material_id'], {}).get('path') or '')] for t in D['tracks'] for s in t['segments']]
    a, b = sig(json.load(open(O.expect))), sig(load(N)[0])
    if len(a) != len(b) or any(x[3] != y[3] or max(abs(p - q) for p, q in zip(x[:3], y[:3])) > 1 for x, y in zip(a, b)): sys.exit(f'{N} was edited since; not rebuilding')
    print('live draft unedited, rebuilding from snapshot')
X, _ = load(O.from_snapshot or N); I = index(X); mat = lambda s: I.get(s['material_id'], (None, {}))[1]
T = lambda s: s['target_timerange']; end = lambda s: T(s)['start'] + T(s)['duration']
aud = [s for t in X['tracks'] if t['type'] == 'audio' for s in t['segments']]
allrec = sorted((s for s in aud if mat(s).get('type') == 'record'), key=lambda s: T(s)['start'])
rec = sorted((s for s in allrec if (s.get('speed') or 1) > O.to + .005), key=lambda s: T(s)['start'])
music = sorted((s for s in aud if mat(s).get('type') == 'music'), key=lambda s: T(s)['start'])
if O.refit: rec = allrec
if not rec: sys.exit('VO already at target speed')
def setspeed(s, v):
    s['speed'] = v
    for r in s.get('extra_material_refs', []):
        if I.get(r, ('',))[0] == 'speeds': I[r][1]['speed'] = v; I[r][1]['curve_speed'] = None
# time map from VO line boundaries
xs, ys, prev = [0], [0], 0; oldgaps = []
for s in rec:
    a, b = T(s)['start'], end(s); assert a >= prev - 40_000, f'VO already overlaps at {a/S:.2f}'
    a = max(a, prev); oldgaps.append(a - prev); prev = b
    if a > xs[-1]: ys.append(ys[-1] + a - xs[-1]); xs.append(a)
    nd = T(s)['duration'] if O.refit else fr(s['source_timerange']['duration'] / O.to); xs.append(b); ys.append(ys[-1] + nd); s['_n'] = (ys[-2], nd)
def f(x):
    i = max(0, min(bisect.bisect_right(xs, x) - 1, len(xs) - 1))
    if i == len(xs) - 1: return ys[-1] + x - xs[-1]
    return ys[i] + (x - xs[i]) * (ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i])
F = lambda x: fr(f(x)); old = X['duration']; lows = []; vt = next(t for t in X['tracks'] if t['type'] == 'video'); O0 = {}
if O.refit:      # recover each main clip's speed from before the slow-first run: undo the time map over its slot
    import json, re
    log = {m[0]: float(m[1]) for m in re.findall(r"'(\S+\.\w+) ([\d.]+)->", json.load(open(O.refit))['out'])}; undone = 0
    nx, ox = [0], [0]
    for s in rec:
        a, b = T(s)['start'], end(s)
        if a > nx[-1]: ox.append(ox[-1] + a - nx[-1]); nx.append(a)
        nx.append(b); ox.append(ox[-1] + s['source_timerange']['duration'] / O.was)
    def g0(x):
        i = max(0, bisect.bisect_right(nx, x) - 1)
        return ox[-1] + x - nx[-1] if i >= len(nx) - 1 else ox[i] + (x - nx[i]) * (ox[i + 1] - ox[i]) / (nx[i + 1] - nx[i])
    for s in vt['segments']:
        m = mat(s); sr = s['source_timerange']; sp = s.get('speed') or 1; base = os.path.basename(m['path']); n = T(s)['duration']
        if m.get('type') == 'photo': continue
        o = g0(end(s)) - g0(T(s)['start']); r = sp * n / o; tail = m['duration'] - sr['start'] - sr['duration']; orig = sp
        if sp < .997 and n - o > 1000:
            if abs(r - 1) < .016: orig = 1.0
            elif base[-10:] in log and sp < .855: orig = log[base[-10:]]
            elif sp >= .855 and tail < (n - o) * r: orig = round(r, 2)
        undone += orig != sp; O0[id(s)] = (orig, sr['duration'] / orig, base)
        if orig != sp: setspeed(s, orig)
    print(f'{undone} slowed clips put back to their own speed before re-fitting')
songs = [(T(s)['start'], F(T(s)['start'])) for s in music]
ends = []
for t in ([] if O.refit else X['tracks']):
    for s in t['segments']:
        m = mat(s); a, b = T(s)['start'], end(s); k = m.get('type')
        if '_n' in s:
            st, nd = s.pop('_n'); T(s).update(start=fr(st), duration=nd); setspeed(s, O.to); continue
        if t['type'] == 'audio' and k != 'music':              # clicks / sfx: same lead on the nearest song change
            c = min(songs, key=lambda q: abs(q[0] - a), default=None)
            T(s)['start'] = c[1] + a - c[0] if c and abs(c[0] - a) < S else F(a); continue
        na, nb = F(a), F(b); nd = nb - na; T(s).update(start=na, duration=nd)
        if t['type'] == 'audio':
            sr = s['source_timerange']; sr['duration'] = round(nd * (s.get('speed') or 1)); s['_over'] = sr['start'] + sr['duration'] - m['duration']
        elif t['type'] == 'video':
            sr = s['source_timerange']; sp = s.get('speed') or 1; base = os.path.basename(m['path'])
            if not base.startswith(('DJI', 'IMG')) and t['segments'][0]['target_timerange']['start'] == 0: ends.append(na)
            if k == 'photo': sr['duration'] = nd; continue
            if t is vt: O0[id(s)] = (sp, b - a, base); continue
            if nd > b - a + 1: setspeed(s, sr['duration'] / nd)      # overlay video
        elif s.get('source_timerange'): s['source_timerange']['duration'] = nd
X['duration'] = F(old)
for s in music:
    for t in [z for z in X['tracks'] if s in z['segments']]:
        ov = s.pop('_over', 0)
        if ov <= 0: continue
        print(f"song {mat(s)['name']} at {T(s)['start']/S:.1f}s is {ov/S:.1f}s too short for its section")
        room = T(s)['start'] + mat(s)['duration'] - s['source_timerange']['start']      # last card/outro the song can reach
        outro = max((e for e in ends if T(s)['start'] + 30*S < e <= room), default=None)
        nx = next((q for q in music if q is not s and abs(T(q)['start'] - end(s)) < S), None)
        ck = nx and any(mat(c).get('type') == 'sound' and abs(T(c)['start'] - T(nx)['start']) < S for z in X['tracks'] if z['type'] == 'audio' for c in z['segments'])
        if nx and not ck and mat(nx)['duration'] - nx['source_timerange']['start'] - nx['source_timerange']['duration'] >= ov:
            c = fr(end(s) - ov - 17_000); g = end(s) - c; T(s)['duration'] -= g; s['source_timerange']['duration'] -= g
            T(nx)['start'] -= g; T(nx)['duration'] += g; nx['source_timerange']['duration'] += g; nx['_over'] = nx.get('_over', -S) if nx.get('_over', -S) < 0 else nx['_over'] + g
            print(f"  -> next song ({mat(nx)['name']}) starts {g/S:.1f}s earlier, at {T(nx)['start']/S:.1f}s"); continue
        if s is not music[-1] or not O.outro_song or outro is None: sys.exit('needs a decision')
        e = end(s); nd = outro - T(s)['start']; T(s)['duration'] = nd; s['source_timerange']['duration'] = nd
        assert s['source_timerange']['start'] + nd <= mat(s)['duration']
        D, _ = load(O.outro_song[0]); DI = index(D)
        q0 = next(q for z in D['tracks'] if z['type'] == 'audio' for q in z['segments'] if DI[q['material_id']][1].get('name') == O.outro_song[1])
        def clone(q, J):
            q = copy.deepcopy(q); q['id'] = U()
            def mk(r): k, m = J[r]; m = copy.deepcopy(m); m['id'] = U(); X['materials'].setdefault(k, []).append(m); I[m['id']] = (k, m); return m['id']
            q['material_id'] = mk(q['material_id']); q['extra_material_refs'] = [mk(r) for r in q.get('extra_material_refs', [])]; return q
        q = clone(q0, DI); nd = e - outro; assert nd <= mat(q)['duration'], 'outro song too short'
        q['source_timerange'] = {'start': 0, 'duration': nd}; q['target_timerange'] = {'start': outro, 'duration': nd}; q['volume'] = 0.31622776
        if not os.path.exists(mat(q)['path']): print('  !! song file path:', mat(q)['path'])
        q['track_render_index'] = s.get('track_render_index', 0); t['segments'].append(q)
        ck = next(((z, c) for z in X['tracks'] if z['type'] == 'audio' for c in z['segments'] if 'click' in mat(c).get('name', '').lower()), None)
        if ck: c = clone(ck[1], I); T(c)['start'] = outro - 300_000; ck[0]['segments'].append(c)
        print(f"  -> {O.outro_song[1]} from the closing card at {outro/S:.1f}s for {nd/S:.1f}s, with a click")
# --- picture fit -------------------------------------------------------------------------------------------------
Q = vt['segments']; FR = S / 30; cuts = [round(T(s)['start'] / FR) for s in Q] + [round(end(Q[-1]) / FR)]
walls = {round(T(s)['start'] / FR) for s in music}
def cap(s):
    sp, od, base = O0.get(id(s), (1, 0, 'photo'))
    if mat(s).get('type') == 'photo': return 10**6
    avail = mat(s)['duration'] - (34_000 if base.startswith(('DJI', 'IMG')) else 0) - (0 if base.startswith(('DJI', 'IMG')) else s['source_timerange']['start'])
    return max(int(avail / sp / FR + 1e-6), round(od / FR))
C = [cap(s) for s in Q]; W = [round(O0.get(id(s), (1, T(s)['duration'], ''))[1] / FR) for s in Q]; D0 = range(-O.drift, O.drift + 1)
best = {0: (0, [0])}
for i, s in enumerate(Q):
    L0 = cuts[i + 1] - cuts[i]; w = i + 1 == len(Q) or cuts[i + 1] in walls or abs(L0 - W[i]) < 1 and L0 > 90; nb = {}
    for d in ([0] if w else D0):
        for e, (c, path) in best.items():
            L = L0 + d - e
            if L < max(3, .6 * L0): continue
            over = L / C[i] - 1; k = c + d * d * .002 + ((1 + 10 * over + 600 * max(0, over - .09) ** 2) * (2 if O0.get(id(s), (1,))[0] < .95 else 1) if over > 1e-9 else 0) + max(0, L - L0) * .002
            if d not in nb or k < nb[d][0]: nb[d] = (k, path + [d])
    best = nb
drift = min(best.values(), key=lambda v: v[0])[1]; new = [c + d for c, d in zip(cuts, drift)]
kept = ext = slow = 0; mv = {}
for i, s in enumerate(Q):
    a = round(new[i] * FR); nd = round(new[i + 1] * FR) - a
    mv[cuts[i]] = a; T(s).update(start=a, duration=nd)
    if id(s) not in O0 or mat(s).get('type') == 'photo': s['source_timerange']['duration'] = nd; continue
    sp, od, base = O0[id(s)]; sr = s['source_timerange']; need = round(nd * sp); lim = mat(s)['duration']
    if abs(nd - od) <= 40_000 and need > lim: kept += 1      # same length as before (sub-frame rounding)
    elif need <= sr['duration'] + 40_000 and sr['start'] + need <= lim: sr['duration'] = need; kept += 1
    elif need <= lim: sr['start'] = min(sr['start'], lim - need); sr['duration'] = need; ext += 1
    else:
        sr.update(start=0, duration=lim); v = lim / nd; setspeed(s, v); slow += 1; lows.append(f'{base[-10:]} {sp:.2f}->{v:.2f}')
mv[cuts[-1]] = round(new[-1] * FR); ck = sorted(mv)
def snap(x):
    j = round(x / FR); k = min(ck, key=lambda c: abs(c - j)); return mv[k] if abs(k - j) <= 2 else x
for t in X['tracks']:
    if t is vt or t['type'] == 'audio': continue
    pe = 0
    for s in sorted(t['segments'], key=lambda s: T(s)['start']):
        a, b = snap(T(s)['start']), snap(end(s)); a = max(a, pe); pe = b = max(b, a + 300_000); T(s).update(start=a, duration=b - a)
        if s.get('source_timerange'): s['source_timerange']['duration'] = b - a
bad = 0
for t in X['tracks']:
    t['segments'].sort(key=lambda s: T(s)['start'])
    for p, q in zip(t['segments'], t['segments'][1:]):
        g = T(q)['start'] - end(p)
        if g < -1000: bad += 1; print('OVERLAP', t['type'], end(p)/S, g/S)
vg = sum(abs(T(q)['start'] - end(p)) > 1000 for p, q in zip(vt['segments'], vt['segments'][1:]))
for s in rec: s.pop('_n', None)
r = sorted(rec, key=lambda s: T(s)['start']); ng = [T(r[0])['start']] + [T(q)['start'] - end(p) for p, q in zip(r, r[1:])]
print(f"{N}: {len(rec)} VO lines -> {O.to}x; {old/6e7:.2f} -> {X['duration']/6e7:.2f} min (+{(X['duration']-old)/S:.0f}s)")
print(f"clips: {kept} unchanged, {ext} extended with spare footage, {slow} slowed {lows}")
print(f"cuts moved off the ideal spot: {sum(d != 0 for d in drift)}, biggest {max(map(abs, drift))/30:.2f}s")
print(f"pause change max {max(abs(x-y) for x, y in zip(oldgaps, ng))/S:.3f}s, smallest pause {min(ng[1:])/S:.2f}s; overlaps {bad}, main-track gaps {vg}, refs {refs_ok(X)}")
print('tight songs:', [(mat(s)['name'], round((mat(s)['duration'] - s['source_timerange']['start'] - s['source_timerange']['duration'])/S, 1)) for s in music])
assert not bad and not vg and refs_ok(X)
if O.apply:
    shutil.copytree(f'{ROOT}/{N}', f"{BACKUPS}/{N}.snapshot-{time.strftime('%m%d-%H%M%S')}", symlinks=True, ignore=shutil.ignore_patterns('assets'))
    save(N, X, X['duration']); print('saved')
