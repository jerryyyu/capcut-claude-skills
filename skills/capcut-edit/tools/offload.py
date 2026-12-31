"""Relink drafts to SSD copies and trash the local clips.
usage: offload.py plan.json   (plan = {"drafts": {"<draft>": [[local, ssd], ...]}})
Re-verifies each pair by size, refuses if any OTHER draft still uses a local file,
rewrites exact paths in every draft file, then moves the locals to the Trash (never rm)."""
import sys, os, json, glob, subprocess
sys.path.insert(0, os.path.dirname(__file__)); from draftlib import ROOT, capcut_running, dirs_of
plan = json.load(open(sys.argv[1]))['drafts']
if capcut_running(): sys.exit('CapCut running')
for n, pairs in plan.items():
    # The creator 2026-11-04: never offload a draft that has no recorded voiceover yet
    _D = json.load(open(f'{dirs_of(n)[-1]}/draft_info.json'))
    if not any(a.get('type') == 'record' for a in _D['materials'].get('audios', [])):
        sys.exit(f'{n}: no voiceover recorded yet - footage stays local')
    from vo_check import slow_vo
    if slow_vo(n) and '--allow-slow-vo' not in sys.argv:
        sys.exit(f'{n}: voiceover not sped up yet {slow_vo(n)} - footage stays local (--allow-slow-vo to override)')
    for p, c in pairs:
        assert os.path.exists(c) and os.path.getsize(p) == os.path.getsize(c), (p, c)
    for f in glob.glob(f'{ROOT}/{n}/**/*', recursive=True):
        if os.path.isfile(f) and f.endswith(('.json', '.tmp', '.bak')):
            s = open(f, encoding='utf-8', errors='surrogateescape').read(); o = s
            for p, c in pairs: s = s.replace(p, c)
            if s != o: open(f, 'w', encoding='utf-8', errors='surrogateescape').write(s)
    D = json.load(open(f'{dirs_of(n)[-1]}/draft_info.json'))
    miss = [m['path'] for m in D['materials'].get('videos', []) if not m['path'].startswith('##') and not os.path.exists(m['path'])]
    assert not miss, (n, 'missing after relink', miss[:3])
    print(n, 'relinked', len(pairs))
locs = [p for pairs in plan.values() for p, _ in pairs]
for d in os.listdir(ROOT):
    f = f'{ROOT}/{d}/draft_info.json'
    if d.startswith('.') or not os.path.exists(f): continue
    s = open(f, encoding='utf-8', errors='surrogateescape').read()
    hit = [p for p in locs if p in s]
    assert not hit, (d, 'still uses', hit[:2])
subprocess.run(['trash'] + locs, check=True)
print('trashed', len(locs), 'local clips')
