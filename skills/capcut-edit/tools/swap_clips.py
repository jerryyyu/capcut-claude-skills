"""Replace the clips in part of a short with a new clip list (un-slow it, drop a blurry clip, add unused clips).
Picture and label edges only: voice, captions and total length stay the same.

  swap_clips.py plan.json [--dump out.json] [--apply]
plan = {"draft": "1018 (17)", "windows": [{"from": 9.27, "to": 16.47, "was": "0573 0577",
         "clips": [["0572", src_in, starts_at, zoom?], ...]}], "labels": [["text", old_start, new_start|null, new_end|null]]}
Stops if the clips in a window aren't what "was" says, or a clip would run slower than 0.8x."""
import sys,os,re,copy,json,glob
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from draftlib import *
from mp4info import info
J=json.load(open(sys.argv[1])); N=J['draft']; S=1e6; fr=lambda t: round(round(t*30)/30*S)
X,_=load(N); M={m['id']:(c,m) for c,l in X['materials'].items() if isinstance(l,list) for m in l if isinstance(m,dict) and 'id' in m}
path=lambda s:M[s['material_id']][1]['path']; num=lambda s:(re.search(r'_(\d{4})_D',path(s)) or [0,'----'])[1]
st=lambda s:s['target_timerange']['start']; en=lambda s:st(s)+s['target_timerange']['duration']
vt=next(t for t in X['tracks'] if t['type']=='video'); L0=en(vt['segments'][-1])
dirs={os.path.dirname(path(s))+'/'+os.path.basename(path(s))[:12] for s in vt['segments'] if num(s)!='----'}
def clone(refs):
    o=[]
    for r in refs:
        c,m=M[r]; m=copy.deepcopy(m); m['id']=U(); X['materials'][c].append(m); M[m['id']]=(c,m); o.append(m['id'])
    return o
for w in J['windows']:
    segs=vt['segments']; old=[s for s in segs if st(s)>=w['from']*S-40000 and en(s)<=w['to']*S+40000]
    assert [num(s) for s in old]==w['was'].split(),('draft changed',w['was'],[num(s) for s in old])
    A,E=st(old[0]),en(old[-1]); assert abs(A-w['from']*S)<4e4 and abs(E-w['to']*S)<4e4
    have={num(s):s for s in old}; tpl=copy.deepcopy(old[0]); seen=set(); new=[]; C=w['clips']
    for i,c in enumerate(C):
        n,a,at=c[:3]; t0=A if i==0 else fr(at); t1=E if i+1==len(C) else fr(C[i+1][2]); us=t1-t0
        if n in have and n not in seen: s=have[n]
        else:
            s=copy.deepcopy(tpl); s['id']=U(); s['extra_material_refs']=clone(s['extra_material_refs'])
            f=next((path(x) for x in segs+old if num(x)==n),None) or next(iter(sum((glob.glob(f'{d}*_{n}_D.MP4') for d in dirs),[])),None); assert f,n
            D,wh=info(f); assert tuple(wh)==(1080,1920),(n,wh)
            m=copy.deepcopy(M[tpl['material_id']][1]); m.update(id=U(),path=f,material_name=os.path.basename(f),duration=int(D*S),local_material_id='')
            X['materials']['videos'].append(m); M[m['id']]=('videos',m); s['material_id']=m['id']
        seen.add(n); D=info(path(s))[0]; v=min(1.0,(D-.03-a)*S/us); assert v>=.79,(n,round(v,2))
        sp=[M[q][1] for q in s['extra_material_refs'] if M[q][0]=='speeds']; assert len(sp)==1
        sp[0]['speed']=s['speed']=v; s['volume']=0.0
        if len(c)>3: s['clip']['scale']={'x':c[3],'y':c[3]}
        s['source_timerange']={'start':round(a*S),'duration':int(us*v)}; s['target_timerange']={'start':t0,'duration':us}; new.append(s)
        print(f'{t0/S:6.2f}-{t1/S:6.2f} {n} x{v:.2f}')
    i=next(k for k,s in enumerate(segs) if s is old[0]); segs[i:i+len(old)]=new
v=vt['segments']; assert all(abs(en(a)-st(b))<=2 for a,b in zip(v,v[1:])) and en(v[-1])==L0
for txt,o,a,b in J.get('labels',[]):
    h=[s for t in X['tracks'] if t['type']=='text' for s in t['segments'] if json.loads(M[s['material_id']][1]['content'])['text'].strip()==txt and abs(st(s)/S-o)<.05]; assert len(h)==1,(txt,len(h))
    p=fr(a) if a else st(h[0]); q=fr(b) if b else en(h[0]); h[0]['target_timerange']={'start':p,'duration':q-p}; print('label',repr(txt),p/S,q/S)
for t in X['tracks']:
    if t['type']=='text':
        g=sorted(t['segments'],key=st); assert all(en(a)<=st(b)+2 for a,b in zip(g,g[1:])),'labels overlap'
assert refs_ok(X)
if '--dump' in sys.argv: json.dump(X,open(sys.argv[sys.argv.index('--dump')+1],'w'))
if '--apply' in sys.argv:
    if capcut_running(): sys.exit('CapCut running')
    snapshot(N); save(N,X,X['duration']); print('saved',N)
