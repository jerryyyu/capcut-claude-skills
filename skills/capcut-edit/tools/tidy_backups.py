#!/usr/bin/env python3
"""tidy_backups.py [--apply] [--also "draft name" ...]
Move our safety copies (.X.backup-preedit / .X.snapshot-* / .X.library-*) out of the CapCut drafts folder, where CapCut
lists them as drafts, into ~/Movies/CapCut Backups. Moves only, deletes nothing. CapCut must be closed."""
import os, re, sys, json, shutil, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draftlib import ROOT, BACKUPS, capcut_running
apply='--apply' in sys.argv; also=sys.argv[sys.argv.index('--also')+1:] if '--also' in sys.argv else []
pat=re.compile(r'^\..+\.(backup-preedit|snapshot-\d{4}-\d{6}|library-\d{4}-\d{6})$')
mv=[d for d in sorted(os.listdir(ROOT)) if os.path.isdir(f'{ROOT}/{d}') and (pat.match(d) or d in also)]
print(len(mv),'to move'); [print(' ',d) for d in mv]
if apply:
    if capcut_running(): sys.exit('CapCut running')
    os.makedirs(BACKUPS,exist_ok=True); idx=f'{ROOT}/root_meta_info.json'
    shutil.copy2(idx,f"{BACKUPS}/root_meta_info-{time.strftime('%m%d-%H%M%S')}.json")
    for d in mv:
        dst=f'{BACKUPS}/{d.lstrip(".")}'
        if os.path.exists(dst): dst+=time.strftime('-moved-%m%d-%H%M%S')
        os.rename(f'{ROOT}/{d}',dst)
    m=json.load(open(idx)); s=set(mv); n=len(m['all_draft_store'])
    m['all_draft_store']=[x for x in m['all_draft_store'] if os.path.basename(x.get('draft_fold_path','').rstrip('/')) not in s]
    tmp=idx+'.tmp'; json.dump(m,open(tmp,'w'),ensure_ascii=False,separators=(',',':')); os.replace(tmp,idx)
    print('moved',len(mv),'| CapCut list',n,'->',len(m['all_draft_store']))
