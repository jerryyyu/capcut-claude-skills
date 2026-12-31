#!/usr/bin/env python3
"""Music vs voice: how far each song sits under the voiceover, and optionally set it.

  music_level.py "<draft>"                      report only (safe while CapCut is open)
  music_level.py "<draft>" --set 15 [--apply]   set each song's volume so it sits 15 dB under the voice

Measures the loudness of the stretches that actually play together, one number per song use. Only `volume` on
music segments changes. About 11 dB under was still too loud on a finished vlog, so 15 is the target.
"""
import sys,os,math,wave,array,subprocess,shutil,argparse
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from draftlib import load,save,snapshot,ROOT
SR=16000;C=os.path.expanduser('~/.cache/vo-level')
def conv(p,w):
    # CapCut's cached songs are often .m4a data named .mp3, which afconvert refuses by name
    for ext in('','m4a','mp3','aac','wav'):
        q=p
        if ext: q=f'{C}/tmp_in.{ext}'; shutil.copyfile(p,q)
        if subprocess.run(['afconvert','-f','WAVE','-d',f'LEI16@{SR}','-c','1',q,w],capture_output=True).returncode==0: return
    raise SystemExit('cannot read '+p)
_c={};NOVOICE={}
def pcm(p):
    if p not in _c:
        os.makedirs(C,exist_ok=True); w=f'{C}/{os.path.basename(p)}.wav'
        if not os.path.exists(w): conv(p,w)
        h=wave.open(w);a=array.array('h');a.frombytes(h.readframes(h.getnframes()));_c[p]=a
    return _c[p]
def level(x):
    W=SR//20;e=[10*math.log10(max(sum(v*v for v in x[i:i+W])/W/32768**2,1e-10)) for i in range(0,len(x)-W,W)]
    if not e: return None
    a=[v for v in e if v>max(e)-25];return 10*math.log10(sum(10**(v/10) for v in a)/len(a))
db=lambda v:20*math.log10(max(v,1e-5))
clk=lambda t:f'{int(t//60)}:{t%60:04.1f}'
def margins(name,D):
    A={m['id']:m for m in D['materials']['audios']}
    sg=[s for t in D['tracks'] if t['type']=='audio' for s in t['segments']]
    T=lambda s:(s['target_timerange']['start']/1e6,(s['target_timerange']['start']+s['target_timerange']['duration'])/1e6)
    kind=lambda s:A[s['material_id']].get('type')
    def path(m):
        p=m['path'];return f"{ROOT}/{name}/"+p.split('/',1)[1] if p.startswith('##') else p
    def cut(s,a,b):
        q=s['source_timerange']['start']/1e6;t=T(s)[0];sp=s.get('speed') or 1
        return pcm(path(A[s['material_id']]))[int((q+(a-t)*sp)*SR):int((q+(b-t)*sp)*SR)]
    rec=[s for s in sg if kind(s)=='record' and s.get('volume',1)>0]; out=[]
    lv=sorted(x+db(r['volume']) for r in rec if T(r)[1]-T(r)[0]>1.5 for x in [level(cut(r,*T(r)))] if x is not None)
    for m in sorted((s for s in sg if kind(s)=='music' and s.get('volume',1)>0),key=T):
        a,b=T(m);v=[]
        for r in rec:
            p,q=max(a,T(r)[0]),min(b,T(r)[1])
            if q-p<1.5: continue
            x,y=level(cut(r,p,q)),level(cut(m,p,q))
            if x is not None and y is not None: v.append(x+db(r['volume'])-y-db(m['volume']))
        NOVOICE.pop(id(m),None)
        if not v and lv:   # nothing recorded here yet: compare with the draft's median voice level
            y=level(cut(m,a,b))
            if y is not None: NOVOICE[id(m)]=lv[len(lv)//2]-y-db(m['volume'])
        out.append((m,a,b,A[m['material_id']]['name'],sum(v)/len(v) if v else None,min(v) if v else None))
    return out
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('draft');ap.add_argument('--set',type=float);ap.add_argument('--apply',action='store_true');o=ap.parse_args()
    D,_=load(o.draft);R=margins(o.draft,D);low=0
    for m,a,b,n,av,mn in R:
        line=f"{clk(a):>7}-{clk(b):<7} {n[:26]:26} {db(m['volume']):6.1f} dB  under voice by "+(f'{av:4.1f} (closest {mn:4.1f})' if av is not None else f"{NOVOICE.get(id(m),0):4.1f} (no voice here yet, vs median line)")
        if o.set:
            g=db(m['volume'])+(av if av is not None else NOVOICE.get(id(m),o.set))-o.set
            line+=f'  -> {g:6.1f} dB'; m['volume']=10**(g/20); m['last_nonzero_volume']=m['volume']
        elif av is not None and av<13: line+='  LOUD'; low+=1
        print(line)
    if o.set and o.apply: print('snapshot',snapshot(o.draft)); save(o.draft,D,D['duration']); print('saved')
    elif not o.set: print(f'{low} of {len(R)} songs less than 13 dB under the voice')
