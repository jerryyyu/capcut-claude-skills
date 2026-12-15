"""Flag voiceover clips that were never sped up (house style: record audio at 1.2x).
usage: vo_check.py "<draft>" ["<draft>" ...]   -> exit 1 if any VO clip is at ~1.0x
Speeds of 1.1-1.3 are treated as deliberate nudges; only ~1.0x is flagged."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__)); from draftlib import load

def slow_vo(name):
    D, _ = load(name)
    aud = {a['id']: a for a in D['materials'].get('audios', []) if a.get('type') == 'record'}
    return [(aud[s['material_id']].get('name', ''), s['target_timerange']['start'] / 1e6)
            for t in D['tracks'] if t['type'] == 'audio' for s in t['segments']
            if s['material_id'] in aud and s.get('speed', 1.0) < 1.05]

if __name__ == '__main__':
    bad = 0
    for n in sys.argv[1:]:
        for clip, at in slow_vo(n):
            print(f'{n}: {clip} at {at:.1f}s is still 1.0x'); bad = 1
    sys.exit(bad)
