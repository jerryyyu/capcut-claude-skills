"""drop_maps.py "<draft>" stop2 stop9 … [--apply] — remove map clips (assets/<name>.mp4) that stay inside one
neighborhood and close the gap: later segments move up, music/grade spanning the map shrinks, its click goes."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draftlib import *
a=[x for x in sys.argv[1:] if x!='--apply']; N,names=a[0],a[1:]; APPLY='--apply' in sys.argv
D,_=load(N); B={m['id']:m for l in D['materials'].values() if isinstance(l,list) for m in l if isinstance(m,dict) and 'id' in m}
V=next(t for t in D['tracks'] if t['type']=='video'); old=D['duration']; gone=0
for n in names:
    h=[s for s in V['segments'] if B[s['material_id']]['path'].endswith(f'/assets/{n}.mp4')]
    assert len(h)==1,(n,len(h))
    r=h[0]['target_timerange']; x,d=r['start'],r['duration']; y=x+d; V['segments'].remove(h[0]); gone+=d; note=[]
    for t in D['tracks']:
        keep=[]
        for s in t['segments']:
            q=s['target_timerange']; p,e=q['start'],q['start']+q['duration']; m=B.get(s['material_id'],{})
            if t['type']=='audio' and 'click' in m.get('name','').lower() and x-700000<p<y: note.append('click'); continue
            if p>=y: q['start']-=d
            elif e>x:
                cut=min(e,y)-max(p,x)
                note.append((t['type'],m.get('name') or (json.loads(m['content'])['text'] if t['type']=='text' else ''),round((p-x)/1e6,2),round((e-y)/1e6,2)))
                if t['type']=='text' or m.get('type')=='record': sys.exit(('overlaps map',note[-1]))
                q['duration']-=cut
                if 'source_timerange' in s and s['source_timerange']: s['source_timerange']['duration']=int(q['duration']*s.get('speed',1))
                if p>x: q['start']=x
            keep.append(s)
        t['segments']=keep
    print(n,round(x/1e6,1),note)
D['duration']=old-gone
end=max(s['target_timerange']['start']+s['target_timerange']['duration'] for s in V['segments'])
assert abs(end-D['duration'])<40000,(end,D['duration']); assert refs_ok(D)
p=0
for s in V['segments']: assert abs(s['target_timerange']['start']-p)<40000; p=s['target_timerange']['start']+s['target_timerange']['duration']
print(N,round(old/1e6,1),'->',round(D['duration']/1e6,1))
if APPLY: save(N,D,D['duration']); print('applied')
