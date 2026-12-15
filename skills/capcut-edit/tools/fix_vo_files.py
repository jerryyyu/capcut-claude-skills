# fix_vo_files.py "<draft>" [--apply] — copy recorded-VO files a draft references (draft-relative
# ##_draftpath_placeholder_…##/audio_record/…) in from whichever other draft actually holds them.
# Matches on file name + material duration; renames on a name clash and repoints the material.
import sys, os, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draftlib import *
N = sys.argv[1]; APPLY = '--apply' in sys.argv
D, _ = load(N); dst = f'{ROOT}/{N}'
src = {}
for d in os.listdir(ROOT):
    if d.startswith('.') or d == N or not os.path.isdir(f'{ROOT}/{d}/audio_record'): continue
    try: S, _ = load(d)
    except Exception: continue
    for m in S['materials'].get('audios', []):
        if m.get('type') == 'record' and 'audio_record/' in m.get('path', ''):
            f = m['path'].split('audio_record/')[1]
            if os.path.exists(f'{ROOT}/{d}/audio_record/{f}'): src.setdefault((f, m.get('duration')), []).append(d)
fixed = missing = 0; copied = set()
for m in D['materials'].get('audios', []):
    p = m.get('path', '')
    if m.get('type') != 'record' or 'audio_record/' not in p: continue
    f = p.split('audio_record/')[1]
    if os.path.exists(f'{dst}/audio_record/{f}') and f not in copied: continue
    cands = src.get((f, m.get('duration')), [])
    if not cands: print('NOT FOUND', f); missing += 1; continue
    s = cands[0]; name = f
    if name in copied or os.path.exists(f'{dst}/audio_record/{name}'): name = f'{s.replace(" ", "_").replace("(", "").replace(")", "")}_{f}'
    copied.add(name)
    print(f'{f} <- {s}' + (f' as {name}' if name != f else ''))
    if APPLY:
        os.makedirs(f'{dst}/audio_record', exist_ok=True)
        shutil.copy2(f'{ROOT}/{s}/audio_record/{f}', f'{dst}/audio_record/{name}')
        m['path'] = p.split('audio_record/')[0] + 'audio_record/' + name
    fixed += 1
print(f'{N}: {fixed} files to copy, {missing} not found')
if APPLY and fixed:
    if capcut_running(): sys.exit('CapCut running')
    save(N, D, D['duration']); print('saved')
