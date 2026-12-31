"""Fit a short to its recorded voice: cut + level + denoise the voice, refit clips and labels.

  sfv_refit.py spec.json [--dump out.json] [--apply]

spec: draft, expect {clips:[numbers in order], vo:[recording numbers on the timeline], dur}, day (YYYYMMDD of footage, or a list),
 voice [[rec, src in, src out, gap before], ...]            recordings not on the timeline are read from audio_record/
 groups [{"to":[rec, src sec] | "end", "clips":[[num, src in, weight], ...]}, ...]   weights share the time up to "to"
 labels [[text prefix, from clip #, to clip # | "end"], ...]   clip # = position in the new clip list (0-based)
 tail   seconds after the last word (default .35)
 slow   lowest clip speed allowed when a group is short on footage (default 1 = never slow; keep >= .5)
Stops if the draft no longer matches "expect". Takes a snapshot before --apply."""
import sys, os, re, math, copy, json, wave, array, subprocess, statistics, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draftlib import *
from mp4info import info
J=json.load(open(sys.argv[1])); N=J['draft']; S=1e6; SR=16000; SP=J.get('speed',1.2); FOOT=os.path.expanduser(J.get('foot','~/Documents/DJI/2026-12'))
fr=lambda t: round(round(t*30)/30*S)
X,_=load(N); R=f'{ROOT}/{N}'
M={m['id']:(c,m) for c,l in X['materials'].items() if isinstance(l,list) for m in l if isinstance(m,dict) and 'id' in m}
num=lambda s: re.search(r'_(\d{4})_D',M[s['material_id']][1]['path']).group(1)
rec=lambda p: re.search(r'Voiceover(\d+)_',p).group(1)
vt=X['tracks'][0]; vo={}; at_=[]
for t in X['tracks']:
    if t['type']=='audio':
        for s in t['segments']: vo[rec(M[s['material_id']][1]['path'])]=(t,s); at_.append(rec(M[s['material_id']][1]['path']))
E=J['expect']; assert [num(s) for s in vt['segments']]==E['clips'] and sorted(at_)==sorted(E['vo']) and abs(X['duration']/S-E['dur'])<.2,'draft changed since I looked, stopping'
def clone_refs(refs):
    o=[]
    for r in refs:
        c,m=M[r]; m=copy.deepcopy(m); m['id']=U(); X['materials'][c].append(m); M[m['id']]=(c,m); o.append(m['id'])
    return o
tplv=vo[E['vo'][0]][1]
for k in {v[0] for v in J['voice']}-set(vo):
    f=[x for x in glob.glob(glob.escape(R)+f'/audio_record/Voiceover{k}_*.aac') if os.path.getmtime(x)>os.path.getmtime(R+'/draft_info.json')-7*86400]; assert len(f)==1,(k,f)
    m=copy.deepcopy(M[tplv['material_id']][1]); old=os.path.basename(m['path']); new=os.path.basename(f[0])
    w=subprocess.run(['afinfo',f[0]],capture_output=True,text=True).stdout
    m.update(id=U(),path=m['path'].replace(old,new),name=f'Voiceover{k}',duration=int(float(re.search(r'estimated duration: ([\d.]+)',w).group(1))*S))
    X['materials']['audios'].append(m); M[m['id']]=('audios',m); s=copy.deepcopy(tplv); s['material_id']=m['id']; vo[k]=(None,s)
pcm={}
def samp(p):
    p=re.sub(r'##_draftpath_placeholder_[^#]*##',lambda _:R,p)
    if p not in pcm:
        w=os.path.expanduser('~/.cache/vo-level/')+os.path.basename(p)+'.wav'; os.makedirs(os.path.dirname(w),exist_ok=True)
        if not os.path.exists(w): subprocess.run(['afconvert','-f','WAVE','-d',f'LEI16@{SR}','-c','1',p,w],check=True)
        a=array.array('h')
        with wave.open(w) as f: a.frombytes(f.readframes(f.getnframes()))
        pcm[p]=a
    return pcm[p]
def db(p,a,b):
    x=samp(p)[int(a*SR):int(b*SR)]; W=SR//20; en=[]
    for i in range(0,len(x)-W,W):
        e=sum(v*v for v in x[i:i+W])/W
        if e>0: en.append(10*math.log10(e/32768**2))
    act=[e for e in en if e>max(en)-25]; return 10*math.log10(sum(10**(e/10) for e in act)/len(act))
P=lambda k: M[vo[k][1]['material_id']][1]['path']
V=[]; t=0
for k,a,b,g in J['voice']:
    assert b<=len(samp(P(k)))/SR+.05,(k,b); t+=g; V.append((k,a,b,t)); t+=(b-a)/SP
VEND=t; lv=[db(P(k),a,b) for k,a,b,_ in V]; TGT=max(statistics.median(lv),-20)
DN=next(m for m in load('1018 (17)')[0]['materials']['realtime_denoises'] if m['is_denoise'])
segs=[]
for (k,a,b,at),l in zip(V,lv):
    o=vo[k][1]; s=copy.deepcopy(o); s['id']=U(); refs=clone_refs(o['extra_material_refs'])
    for r in refs:
        c,m=M[r]
        if c=='speeds': m['speed']=SP
        if c=='loudnesses': m['enable']=False
    d=copy.deepcopy(DN); d['id']=U(); X['materials'].setdefault('realtime_denoises',[]).append(d); refs.append(d['id'])
    s['extra_material_refs']=[r for r in refs if r==d['id'] or M[r][0]!='realtime_denoises']; s['speed']=SP
    s['source_timerange']={'start':round(a*S),'duration':round((b-a)*S)}; s['target_timerange']={'start':round(at*S),'duration':round((b-a)/SP*S)}
    g=min(10**((TGT-l)/20),10); s['volume']=s['last_nonzero_volume']=g; segs.append(s)
    print(f"voice {k:>3} {at:6.2f}-{at+(b-a)/SP:6.2f}  gain {20*math.log10(g):+.1f} dB")
for a,b in zip(segs,segs[1:]): assert a['target_timerange']['start']+a['target_timerange']['duration']<=b['target_timerange']['start']+2
main=vo[E['vo'][0]][0]; X['tracks']=[t for t in X['tracks'] if t['type']!='audio' or t is main]; main['segments']=segs
for s in segs: s['track_render_index']=segs[0].get('track_render_index',0)
def tl(k,x):
    for q,a,b,at in V:
        if q==k and a-.35<=x<=b+.05: return at+max(0,x-a)/SP
    raise SystemExit(f'no line at {k} {x}')
# picture
old={}
for s in vt['segments']: old.setdefault(num(s),s)
tpl=vt['segments'][0]; src={}
def seg(n):
    if n in old and n not in src: src[n]=old[n]; return old[n]
    s=copy.deepcopy(old.get(n) or tpl); s['id']=U(); s['extra_material_refs']=clone_refs(s['extra_material_refs'])
    if n not in old:
        f=[x for x in sorted(os.listdir(FOOT)) if x[4:12] in ([J['day']] if isinstance(J['day'],str) else J['day']) and x.endswith(f'_{n}_D.MP4')]; assert len(f)==1,(n,f)
        p=f'{FOOT}/{f[0]}'; L,(w,h)=info(p); assert (w,h)==(1080,1920),(n,w,h)
        m=copy.deepcopy(M[tpl['material_id']][1]); m.update(id=U(),path=p,material_name=f[0],duration=int(L*S),local_material_id=''); X['materials']['videos'].append(m); M[m['id']]=('videos',m); s['material_id']=m['id']; old[n]=s; src[n]=s
    return s
SLOW=J.get('slow',1); assert .5<=SLOW<=1; new=[]; starts=[]; t=0
for g in J['groups']:
    e=VEND+J.get('tail',.35) if g['to']=='end' else tl(*g['to']); need=e-t; cl=[]
    for n,a,w in g['clips']: s=seg(n); cl.append([s,a,w,(M[s['material_id']][1]['duration']/S-a-.02)/SLOW,n])
    cap=sum(c[3] for c in cl); assert cap>=need-1e-6,(g['clips'],'short by',round(need-cap,2))
    L=[None]*len(cl); left=need; free=list(range(len(cl)))
    while free:
        k=left/sum(cl[i][2] for i in free); over=[i for i in free if cl[i][2]*k>cl[i][3]]
        if not over:
            for i in free: L[i]=cl[i][2]*k
            break
        for i in over: L[i]=cl[i][3]; left-=L[i]; free.remove(i)
    for (s,a,w,c,n),d in zip(cl,L):
        us=fr(t+d)-fr(t); v=min(1.0,c*SLOW*S/us); s['speed']=v
        for q in s['extra_material_refs']:
            if M[q][0]=='speeds': M[q][1]['speed']=v
        s['source_timerange']={'start':round(a*S),'duration':int(us*v)}; s['target_timerange']={'start':fr(t),'duration':fr(t+d)-fr(t)}; s['volume']=0.0
        print(f'  {len(new):2} {n} {t:6.2f} +{d:.2f}'+(f' x{v:.2f}' if v<1 else '')); starts.append(fr(t)); new.append(s); t+=d
vt['segments']=new; end=fr(t); starts.append(end)
# labels
tx=[q for q in X['tracks'] if q['type']=='text']; T=lambda s: json.loads(M[s['material_id']][1]['content'])['text'].replace('\n',' ')
allt={T(s):(q,s) for q in tx for s in q['segments']}; used=set(); keep=[]
for pre,a,b in J['labels']:
    k=[x for x in allt if x.startswith(pre)]; assert len(k)==1,(pre,k); q,s=allt[k[0]]
    if k[0] in used:
        s=copy.deepcopy(s); s['id']=U(); s['extra_material_refs']=clone_refs(s['extra_material_refs']); s['material_id']=clone_refs([s['material_id']])[0]; q['segments'].append(s)
    used.add(k[0]); keep.append(id(s)); x,y=starts[a],end if b=='end' else starts[b]; s['target_timerange']={'start':x,'duration':y-x}; print('label',k[0],x/S,y/S)
print('labels not placed:',set(allt)-used); assert set(allt)==used or J.get('drop_labels')
for q in tx:
    q['segments']=sorted([s for s in q['segments'] if id(s) in keep],key=lambda s:s['target_timerange']['start'])
    for a,b in zip(q['segments'],q['segments'][1:]): assert a['target_timerange']['start']+a['target_timerange']['duration']<=b['target_timerange']['start'],'labels overlap'
X['tracks']=[q for q in X['tracks'] if q['type']!='text' or q['segments']]
adj=[q for q in X['tracks'] if q['type']=='adjust']; assert len(adj)==1 and len(adj[0]['segments'])==1
adj[0]['segments'][0]['target_timerange']={'start':0,'duration':end}
X['duration']=end; assert refs_ok(X); print('length',end/S,'level',round(TGT,1))
if '--dump' in sys.argv: json.dump(X,open(sys.argv[sys.argv.index('--dump')+1],'w'))
if '--apply' in sys.argv:
    if capcut_running(): sys.exit('CapCut running')
    snapshot(N); save(N,X,end); print('saved')
