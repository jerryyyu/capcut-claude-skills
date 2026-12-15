"""Rewrite media path prefixes in every JSON/tmp/bak of a draft.
usage: relink.py "<draft>" --from PREFIX --to PREFIX [--apply]
Remember: CapCut is sandboxed — a folder it has never opened needs one in-app Relink."""
import sys, os, glob, argparse, json
sys.path.insert(0, os.path.dirname(__file__)); from draftlib import ROOT, capcut_running, load
a = argparse.ArgumentParser(); a.add_argument('draft'); a.add_argument('--from', dest='src', required=True)
a.add_argument('--to', dest='dst', required=True); a.add_argument('--apply', action='store_true'); o = a.parse_args()
D, _ = load(o.draft)
hit = [m['path'] for m in D['materials'].get('videos', []) if m['path'].startswith(o.src)]
new = [p.replace(o.src, o.dst, 1) for p in hit]
print(f'{len(hit)} clips; {sum(os.path.exists(p) for p in new)} exist at destination')
if o.apply:
    if capcut_running(): sys.exit('CapCut running')
    for f in glob.glob(f'{ROOT}/{o.draft}/**/*', recursive=True):
        if os.path.isfile(f) and f.endswith(('.json', '.tmp', '.bak')):
            s = open(f, encoding='utf-8', errors='surrogateescape').read()
            if o.src in s: open(f, 'w', encoding='utf-8', errors='surrogateescape').write(s.replace(o.src, o.dst))
    print('relinked')
