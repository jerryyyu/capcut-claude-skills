# cdmx_intro_vo.py [--apply] [--mix out.wav] — the creator 2026-12-23: five raw recordings dumped before Jenni's in 1214 (2):
# "edit it like what i normally do, trim etc., try to make it all in one track".
# Cuts dead air and earlier takes, 1.1x, denoise + level matched to his other lines, all on the existing VO track.
# Placed relative to clips found by file name, so timeline edits are respected. Snapshot first.
import sys, os, re, json, copy, math, wave, array, shutil, time, statistics, subprocess
sys.path.insert(0, os.path.expanduser('~/.claude/skills/capcut-edit/tools'))
from draftlib import *
APPLY = '--apply' in sys.argv; N = '1214 (2)'; S = 1_000_000; SP = 1.1; SR = 16000
R = f'{ROOT}/{N}'; CACHE = os.path.expanduser('~/.cache/vo-level'); os.makedirs(CACHE, exist_ok=True)
V1, V2, V4, V7, V8 = ('Voiceover1_1798058460679.aac', 'Voiceover2_1798058496733.aac', 'Voiceover4_1798058569979.aac',
                      'Voiceover7_1798058667643.aac', 'Voiceover8_1798058713644.aac')
# recording, speech start, speech end (s in the recording), anchor clip, offset from that clip's start (s)
CUTS = [
 (V1,  1.11, 14.12, None,     0.30, 'line 1'),
 (V2,  2.33,  9.35, '0806_D', 0.20, 'line 2'),
 (V2,  9.74, 14.23, '0806_D', 6.80, 'line 3'),
 (V2, 15.77, 21.74, '0809_D', 0.55, 'line 4'),
 (V2, 22.66, 27.45, '0826_D', -0.80, 'line 5'),
 (V2, 27.98, 32.20, '0831_D', 0.45, 'line 6'),
 (V4,  2.35,  5.53, '0812_D', 2.00, 'line 7'),
 (V4,  5.96, 12.42, '0814_D', 0.67, 'line 8'),
 (V4, 13.24, 19.00, '0815_D', 3.80, 'line 9'),
 (V4, 19.54, 21.82, '0819_D', 1.55, 'line 10'),
 (V4, 22.26, 26.39, '0819_D', 3.85, 'line 11'),
 (V7,  0.98,  5.16, '0824_D', 0.55, 'line 12'),
 (V7,  6.16, 16.04, 'Day 1',  1.40, 'line 13'),
 (V7, 17.05, 21.23, '0839_D', -0.55, 'line 14'),
 (V7, 21.66, 27.49, '0834_D', 2.70, 'line 15'),
 (V8,  0.61,  3.19, '0837_D', 1.20, 'line 16'),
]
PRE, POST = 0.06, 0.12
X, _ = load(N); mats = X['materials']
M = {m['id']: (c, m) for c, L in mats.items() if isinstance(L, list) for m in L if isinstance(m, dict) and 'id' in m}
mat = lambda s: M[s['material_id']][1]
fn = lambda s: os.path.basename(mat(s).get('path') or '')
fr = lambda sec: round(round(sec * 30) * S / 30)
vt = next(t for t in X['tracks'] if t['type'] == 'video')
def anchor(k):
    if k is None: return 0
    return next(s['target_timerange']['start'] for s in vt['segments'] if s['target_timerange']['start'] >= 14.9 * S and k in fn(s)) / S
rec = [(t, s) for t in X['tracks'] if t['type'] == 'audio' for s in t['segments'] if mat(s).get('type') == 'record']
RAW = {V1, V2, V4, V7, V8}
raw = [(t, s) for t, s in rec if fn(s) in RAW]; rest = [(t, s) for t, s in rec if fn(s) not in RAW]
if {fn(s) for _, s in raw} != RAW: sys.exit('a raw intro recording is gone from the timeline - the creator changed it, stop')
if len(raw) != 5 or any(abs((s.get('speed') or 1) - 1) > .001 for _, s in raw): sys.exit('raw clips already edited by the creator, stop')
end = max(s['target_timerange']['start'] + s['target_timerange']['duration'] for _, s in raw)
first = min(s['target_timerange']['start'] for _, s in rest)
main = max((t for t, _ in rest), key=lambda t: len(t['segments']))
pcm = {}
def samples(f):
    if f not in pcm:
        w = f'{CACHE}/{f}.wav'
        if not os.path.exists(w): subprocess.run(['afconvert', '-f', 'WAVE', '-d', f'LEI16@{SR}', '-c', '1', f'{R}/audio_record/{f}', w], check=True)
        a = array.array('h')
        with wave.open(w) as h: a.frombytes(h.readframes(h.getnframes()))
        pcm[f] = a
    return pcm[f]
def db(f, a, b):
    x = samples(f)[int(a * SR):int(b * SR)]; W = SR // 20
    en = [10 * math.log10(e) for e in (sum(v * v for v in x[i:i + W]) / W / 32768 ** 2 for i in range(0, len(x) - W, W)) if e > 0]
    act = [e for e in en if e > max(en) - 25]; return 10 * math.log10(sum(10 ** (e / 10) for e in act) / len(act))
lv = []
for _, s in rest:
    q = s['source_timerange']
    if q['duration'] > 2 * S: lv.append(db(fn(s), q['start'] / S, (q['start'] + q['duration']) / S) + 20 * math.log10(s['volume']))
target = statistics.median(lv)
tpl = next(s for _, s in sorted(rest, key=lambda x: x[1]['target_timerange']['start'])
           if any(M[r][0] == 'realtime_denoises' and M[r][1].get('is_denoise') for r in s['extra_material_refs'] if r in M))
rawmat = {fn(s): mat(s) for _, s in raw}; new = []
for f, a, b, k, off, txt in CUTS:
    a, b = max(0, a - PRE), min(rawmat[f]['duration'] / S, b + POST)
    s = copy.deepcopy(tpl); s['id'] = U()
    m = copy.deepcopy(rawmat[f]); m['id'] = U(); mats['audios'].append(m); s['material_id'] = m['id']
    refs = []
    for r in s['extra_material_refs']:
        c, x = M[r]; x = copy.deepcopy(x); x['id'] = U(); mats[c].append(x); refs.append(x['id'])
        if c == 'speeds': x['speed'] = SP
        if c == 'loudnesses': x['enable'] = False
    s['extra_material_refs'] = refs; s['speed'] = SP
    st = fr(anchor(k) + off); du = fr((b - a) / SP)
    s['source_timerange'] = {'start': int(a * S), 'duration': int(min(du * SP, rawmat[f]['duration'] - a * S))}
    s['target_timerange'] = {'start': st, 'duration': du}
    s['volume'] = round(10 ** ((target - db(f, a, b)) / 20), 3); s['last_nonzero_volume'] = s['volume']
    new.append(s); print(f"{st/S:6.2f}-{(st+du)/S:6.2f}  {f[:10]} {a:5.2f}+{b-a:5.2f}s vol {s['volume']:.2f}  {txt}")
for p, q in zip(new, new[1:]):
    g = (q['target_timerange']['start'] - p['target_timerange']['start'] - p['target_timerange']['duration']) / S
    assert g >= 0, ('overlap', p['target_timerange'], q['target_timerange'])
assert new[-1]['target_timerange']['start'] + new[-1]['target_timerange']['duration'] <= first, 'runs into next VO'
for t, s in raw: t['segments'].remove(s)
gone = {id(t) for t, _ in raw}; X['tracks'] = [t for t in X['tracks'] if not (id(t) in gone and not t['segments'])]
main['segments'] = sorted(main['segments'] + new, key=lambda s: s['target_timerange']['start'])
for s in new:
    for key in ('render_index', 'track_render_index'):
        if key in tpl: s[key] = tpl[key]
sg = main['segments']
assert all(p['target_timerange']['start'] + p['target_timerange']['duration'] <= q['target_timerange']['start'] + 2 for p, q in zip(sg, sg[1:]))
assert refs_ok(X); print(f'target {target:.1f} dB; VO tracks now', sum(any(mat2.get("type") == "record" for mat2 in [next(m for m in mats["audios"] if m["id"] == s["material_id"]) for s in t["segments"]]) for t in X['tracks'] if t['type'] == 'audio'))
if '--mix' in sys.argv:
    out = array.array('h')
    for s, c in zip(new, CUTS):
        q = s['source_timerange']; out.extend(samples(c[0])[int(q['start'] / S * SR):int((q['start'] + q['duration']) / S * SR)]); out.extend([0] * 4800)
    with wave.open(sys.argv[sys.argv.index('--mix') + 1], 'wb') as h: h.setnchannels(1); h.setsampwidth(2); h.setframerate(SR); h.writeframes(out.tobytes())
if APPLY:
    if capcut_running(): sys.exit('CapCut running')
    shutil.copytree(R, f"{BACKUPS}/{N}.snapshot-{time.strftime('%m%d-%H%M%S')}", symlinks=True, ignore=shutil.ignore_patterns('assets'))
    save(N, X, X['duration']); print('saved')
