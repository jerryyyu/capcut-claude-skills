# la_vo_level.py [--apply] — LA 1215 voiceover consistency (the creator 2026-12-18, "each one still has different volume
# after normalizing"). CapCut's normalize measures a whole recording once, so trimmed/split pieces drift, and 8 clips had
# no normalize and/or no denoise. This pass:
#   1. measures speech loudness of the part of each VO clip actually used (50 ms frames within 25 dB of the loudest),
#   2. turns CapCut's loudness normalize OFF and sets each clip's volume so every clip lands on the same level
#      (target = the current median, so the overall VO level doesn't move),
#   3. turns realtime denoise ON for every VO clip (cloned from the clips that already have it).
import sys, os, re, math, copy, json, wave, array, subprocess, statistics
sys.path.insert(0, os.path.expanduser('~/.claude/skills/capcut-edit/tools'))
from draftlib import *
APPLY = '--apply' in sys.argv; N = '1215'; S = 1e6; SR = 16000
CACHE = os.path.expanduser('~/.cache/vo-level'); os.makedirs(CACHE, exist_ok=True)
X, _ = load(N)
R = os.path.expanduser(f'~/Movies/CapCut/User Data/Projects/com.lveditor.draft/{N}')
M = {m['id']: (c, m) for c, L in X['materials'].items() if isinstance(L, list) for m in L if isinstance(m, dict) and 'id' in m}
pcm = {}
def samples(p):
    if p not in pcm:
        w = f"{CACHE}/{os.path.basename(p)}.wav"
        if not os.path.exists(w): subprocess.run(['afconvert', '-f', 'WAVE', '-d', f'LEI16@{SR}', '-c', '1', p, w], check=True)
        a = array.array('h')
        with wave.open(w) as f: a.frombytes(f.readframes(f.getnframes()))
        pcm[p] = a
    return pcm[p]
def speech_db(s, m):
    p = re.sub(r'##_draftpath_placeholder_[^#]*##', R, m['path'])
    a = samples(p); st = int(s['source_timerange']['start'] / S * SR); x = a[st:st + int(s['source_timerange']['duration'] / S * SR)]
    W = SR // 20; en = []
    for i in range(0, len(x) - W, W):
        e = sum(v * v for v in x[i:i + W]) / W
        if e > 0: en.append(10 * math.log10(e / 32768 ** 2))
    if not en: return None
    top = max(en); act = [e for e in en if e > top - 25]
    return 10 * math.log10(sum(10 ** (e / 10) for e in act) / len(act))
vo = [s for t in X['tracks'] if t['type'] == 'audio' for s in t['segments'] if M[s['material_id']][1]['type'] == 'record']
dn_tpl = next(M[r][1] for s in vo for r in s.get('extra_material_refs', []) if M[r][0] == 'realtime_denoises' and M[r][1].get('is_denoise'))
cur, meas = {}, {}
# pieces under 2 s (split-off words/breaths) are too short to measure fairly: they take the gain of the longer pieces
# cut from the same recording (or of the whole recording if there are none)
def path(s): return M[s['material_id']][1]['path']
for s in vo:
    refs = {M[r][0]: M[r][1] for r in s.get('extra_material_refs', [])}
    ln = refs.get('loudnesses', {})
    g = (ln.get('target_loudness', -23) - ln['loudness_param']['avg_loudness']) if ln.get('enable') and ln.get('loudness_param') else 0
    d = speech_db(s, M[s['material_id']][1]); meas[s['id']] = d
    if d is not None: cur[s['id']] = d + g + 20 * math.log10(s.get('volume', 1))
target = statistics.median(cur.values())
print(f'{len(vo)} VO clips; spread before: {min(cur.values()) - target:+.1f} .. {max(cur.values()) - target:+.1f} dB (sd {statistics.pstdev(cur.values()):.1f})')
vols, dn_added = [], 0
for s in vo:
    for r in s.get('extra_material_refs', []):
        c, m = M[r]
        if c == 'loudnesses': m['enable'] = False
        if c == 'realtime_denoises' and not m.get('is_denoise'):
            for k in ('is_denoise', 'denoise_mode', 'denoise_rate', 'path', 'sami_name', 'sami_version'): m[k] = dn_tpl.get(k)
            dn_added += 1
    if not any(M[r][0] == 'realtime_denoises' for r in s.get('extra_material_refs', [])):
        x = copy.deepcopy(dn_tpl); x['id'] = U(); X['materials'].setdefault('realtime_denoises', []).append(x)
        s.setdefault('extra_material_refs', []).append(x['id']); dn_added += 1
    if meas[s['id']] is None: continue
    if s['source_timerange']['duration'] < 2 * S:
        sib = [x for x in vo if path(x) == path(s) and x['source_timerange']['duration'] >= 2 * S and meas[x['id']] is not None]
        if sib: meas[s['id']] = statistics.median(meas[x['id']] for x in sib)
        else:
            full = {'source_timerange': {'start': 0, 'duration': M[s['material_id']][1]['duration']}}
            meas[s['id']] = speech_db(full, M[s['material_id']][1])
    v = 10 ** ((target - meas[s['id']]) / 20); v = min(v, 10 ** (20 / 20))   # CapCut caps clip volume at +20 dB
    s['volume'] = v; s['last_nonzero_volume'] = v; vols.append(20 * math.log10(v))
    if abs(20 * math.log10(v) - target + meas[s['id']]) > 0.1: print(f"!! clip at {s['target_timerange']['start'] / S:.1f}s hit the +20 dB cap")
print(f'normalize off on all; denoise turned on for {dn_added}; clip gains now {min(vols):+.1f} .. {max(vols):+.1f} dB (was +10 dB + normalize)')
assert refs_ok(X)
if APPLY:
    if capcut_running(): sys.exit('CapCut running')
    backup(N); save(N, X, X['duration']); print('saved')
