"""Add unused clips to a short that has no voice cut yet: everything after moves later, labels keep covering their dish.

  sfv_add.py spec.json [--dump out.json] [--apply]
spec: draft, day, expect {clips, dur}, add [[num, "after"|"before", anchor num], ...], max (1.5 s), foot
"after" joins the anchor's dish; "before" joins the dish of the next clip's left side (no label starts early)."""
import sys, os, re, copy, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draftlib import *
from mp4info import info
J=json.load(open(sys.argv[1])); N=J['draft']; S=1e6; FOOT=os.path.expanduser(J.get('foot','~/Documents/DJI/2026-12')); EPS=20000
X,_=load(N); M={m['id']:(c,m) for c,l in X['materials'].items() if isinstance(l,list) for m in l if isinstance(m,dict) and 'id' in m}
num=lambda s: re.search(r'_(\d{4})_D',M[s['material_id']][1]['path']).group(1)
vt=X['tracks'][0]; segs=vt['segments']; T=lambda s: s['target_timerange']
assert [num(s) for s in segs]==J['expect']['clips'] and abs(X['duration']/S-J['expect']['dur'])<.1,('draft changed, stopping',[num(s) for s in segs],X['duration']/S)
tpl=copy.deepcopy(segs[0]); adj=[t for t in X['tracks'] if t['type']=='adjust']; assert all(len(t['segments'])==1 for t in adj)
def add(n,how,anchor):
    f=[x for x in sorted(os.listdir(FOOT)) if x.startswith('DJI_'+J['day']) and x.endswith(f'_{n}_D.MP4')]; assert len(f)==1,(n,f)
    p=f'{FOOT}/{f[0]}'; L,wh=info(p); assert wh==(1080,1920),(n,wh)
    d=round(min(J.get('max',1.5),L-.15)*30)/30; a=min(.35,(L-d)/2); d=round(d*30)/30
    i=next(i for i,s in enumerate(segs) if num(s)==anchor); at=T(segs[i])['start']+(T(segs[i])['duration'] if how=='after' else 0); us=round(d*S)
    hit=(lambda x: x>=at-EPS) if how=='after' else (lambda x: x>at+EPS)
    s=copy.deepcopy(tpl); s['id']=U(); o=[]
    for r in s['extra_material_refs']:
        c,m=M[r]; m=copy.deepcopy(m); m['id']=U(); X['materials'][c].append(m); M[m['id']]=(c,m); o.append(m['id'])
        if c=='speeds': m['speed']=1.0
    m=copy.deepcopy(M[tpl['material_id']][1]); m.update(id=U(),path=p,material_name=f[0],duration=int(L*S),local_material_id=''); X['materials']['videos'].append(m); M[m['id']]=('videos',m)
    s.update(extra_material_refs=o,material_id=m['id'],speed=1.0,volume=0.0,source_timerange={'start':round(a*S),'duration':us},target_timerange={'start':at,'duration':us})
    for t in X['tracks']:
        if t is vt or t['type']=='adjust': continue
        for q in t['segments']:
            b=T(q)['start']; e=b+T(q)['duration']
            if t['type']=='audio':
                if b>=at-EPS: T(q)['start']+=us
            else:
                nb=b+(us if hit(b) else 0); ne=e+(us if hit(e) else 0); T(q).update(start=nb,duration=ne-nb)
    for q in segs:
        if T(q)['start']>=at-EPS: T(q)['start']+=us
    segs.insert(i+(how=='after'),s); print(f'{n} {how} {anchor} at {at/S:.2f} +{d:.2f}')
for x in J['add']: add(*x)
end=0
for s in segs: assert abs(T(s)['start']-end)<EPS,('gap',num(s)); end=T(s)['start']+T(s)['duration']
for t in X['tracks']:
    if t['type']=='text':
        t['segments'].sort(key=lambda s:T(s)['start'])
        for q in t['segments']: print('label',json.loads(M[q['material_id']][1]['content'])['text'].replace('\n',' '),round(T(q)['start']/S,2),round((T(q)['start']+T(q)['duration'])/S,2),[num(s) for s in segs if T(q)['start']-EPS<=T(s)['start']<T(q)['start']+T(q)['duration']-EPS])
for t in adj: T(t['segments'][0]).update(start=0,duration=end)
X['duration']=end; assert refs_ok(X); print('length',end/S,len(segs),'clips')
if '--dump' in sys.argv: json.dump(X,open(sys.argv[sys.argv.index('--dump')+1],'w'))
if '--apply' in sys.argv:
    if capcut_running(): sys.exit('CapCut running')
    snapshot(N); save(N,X,end); print('saved')
