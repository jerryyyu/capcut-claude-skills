#!/usr/bin/env python3
"""precheck.py "<draft>" [--stage clips|voice|export]   the standard checklist, the parts a script can test.
Read-only, safe while CapCut is open. Long video or short is picked from the canvas shape.
  clips   after assembling: footage present, gaps, jolts, blur, slow clips
  voice   after the voiceover is placed: speed, denoise, level, gaps, music vs voice, banned songs
  export  everything (default)
OK = passed. LOOK = a person or Claude has to look at the listed times; a LOOK is not always a fault."""
import sys,os,re,subprocess,argparse,statistics as st
K=os.path.expanduser('~/.claude/skills');T=f'{K}/capcut-edit/tools';sys.path.insert(0,T)
from draftlib import load,ROOT
import music_level as ML
ap=argparse.ArgumentParser();ap.add_argument('draft');ap.add_argument('--stage',default='export',choices=['clips','voice','export']);o=ap.parse_args();N=o.draft
D,_=load(N);c=D['canvas_config'];LONG=c['width']>c['height'];clk=lambda t:f'{int(t//60)}:{t%60:04.1f}'
M={m['id']:m for v in D['materials'].values() if isinstance(v,list) for m in v if isinstance(m,dict) and 'id' in m}
span=lambda s:(s['target_timerange']['start']/1e6,(s['target_timerange']['start']+s['target_timerange']['duration'])/1e6)
real=lambda p:f'{ROOT}/{N}/'+p.split('/',1)[1] if p.startswith('##') else p
segs=lambda k:sorted((s for t in D['tracks'] if t['type']==k for s in t['segments']),key=span)
END=D['duration']/1e6;look=0
def show(name,hits,ok='',cap=12):
    global look;look+=bool(hits);print(f"{'LOOK' if hits else 'OK  '} {name}"+(f'  {ok}' if ok and not hits else f'  ({len(hits)})' if hits else ''))
    for h in hits[:cap]: print('       '+h)
    if len(hits)>cap: print(f'       ... {len(hits)-cap} more')
def run(*a):
    r=subprocess.run(['python3',*a],capture_output=True,text=True,cwd=T,env={**os.environ,'PYTHONPATH':T})
    return r.stdout if r.returncode==0 else None
def tool(name,a,pick):
    r=run(*a); show(name,[f'CHECK DID NOT RUN: {a[0].split("/")[-1]}'] if r is None else pick(r))
V=segs('video');A=segs('audio');path=lambda s:real(M[s['material_id']].get('path') or '')
anim=[s for s in V if '/assets/' in path(s)]
print(f"{N}: {'long video' if LONG else 'short'}, {clk(END)}, stage {o.stage}\n")
if o.stage!='voice':
    print('PICTURE')
    show('footage on this Mac',sorted({os.path.basename(path(s)) for s in V+A if not os.path.exists(path(s))}))
    main=max((t for t in D['tracks'] if t['type']=='video'),key=lambda t:len(t['segments']))['segments'];e=0;g=[]
    for s in sorted(main,key=span):
        a,b=span(s)
        if a-e>.04:g.append(f'{clk(e)} to {clk(a)} black')
        e=max(e,b)
    if END-e>.1:g.append(f'{clk(e)} to {clk(END)} black at the end')
    show('no black gaps',g)
    if LONG: show('horizontal clips only',[f"{clk(span(s)[0])} {os.path.basename(path(s))}" for s in V if (M[s['material_id']].get('height') or 0)>(M[s['material_id']].get('width') or 0)])
    f=.6 if LONG else .8
    sl=[(s['source_timerange']['duration']/s['target_timerange']['duration'],s) for s in V if s.get('source_timerange') and M[s['material_id']].get('type')=='video' and s not in anim]
    show(f'nothing slower than {f}x',[f'{clk(span(s)[0])}  {v:.2f}x  {os.path.basename(path(s))}' for v,s in sl if v<f-.005])
    js=os.path.expanduser(f'~/.cache/jolt-check/{N}/scan.json');fresh=os.path.exists(js) and os.path.getmtime(js)>os.path.getmtime(f'{ROOT}/{N}/draft_info.json')  # scan takes minutes, reuse if the draft hasn't changed
    tool('jolts at clip edges',[f'{K}/jolt-check/tools/jolt_scan.py',N]+['--reuse']*fresh,lambda r:[re.sub(r'\s+',' ',x.strip()) for x in r.split('Probably')[0].splitlines() if re.match(r'\s+\d+\s+\d+:',x)]+re.findall(r'^/.*jpg$',r,re.M))
    tool('sharpness',['blur_check.py',N,'--under','50'],lambda r:sorted((re.sub(r'\s+',' ',x.strip()).split(' (')[0]+(' SMEARED' if 'SMEARED' in x else '') for x in r.splitlines() if '% of typical' in x and 'SMEARED' not in x),key=lambda x:int(re.search(r'(\d+)%',x)[1])))
if o.stage!='clips':
    print('\nSOUND');sp=1.1 if LONG else 1.2
    rec=[s for s in A if M[s['material_id']].get('type')=='record' and s.get('volume',1)>0];mus=[s for s in A if M[s['material_id']].get('type')=='music' and s.get('volume',1)>0]
    show('voiceover recorded',[] if rec else ['no voice in this draft'])
    show(f'voice at {sp}x',[f"{clk(span(s)[0])}  {s.get('speed',1):.2f}x" for s in rec if abs(s.get('speed',1)-sp)>.025])
    def dn(s):
        m=M[s['material_id']];return '_clean' in os.path.basename(m.get('path') or '') or any(isinstance(x,dict) and (x.get('is_denoise') or x.get('denoise_mode') and 'path' in x) for x in [M.get(r,{}) for r in s.get('extra_material_refs',[])])
    show('voice denoised',[f"{clk(span(s)[0])}  {M[s['material_id']].get('name')}" for s in rec if not dn(s)])
    L=[]
    for s in rec:
        q=s['source_timerange'];x=ML.level(ML.pcm(path(s))[int(q['start']/1e6*ML.SR):int((q['start']+q['duration'])/1e6*ML.SR)])
        if x is not None and q['duration']>1e6:L.append((x+ML.db(s['volume']),span(s)[0]))
    if L:
        md=st.median(x for x,_ in L);show('voice level even',[f'{clk(t)}  {x-md:+.1f} dB' for x,t in L if abs(x-md)>2],f'all lines within 2 dB, median {md:.1f} dB')
    pg=[(span(a)[1],span(b)[0]) for a,b in zip(rec,rec[1:])]
    show('no voice lines on top of each other',[f'{clk(b)}  {a-b:.2f}s overlap' for a,b in pg if a-b>.05])
    lim=5 if LONG else 1.0;show(f'no silent stretch over {lim:g}s',[f'{clk(a)}  {b-a:.1f}s' for a,b in pg if b-a>lim])
    if mus:
        R=ML.margins(N,D);show('music 13+ dB under the voice',[f'{clk(a)}  {n}  only {av:.1f} dB under' for _,a,b,n,av,mn in R if av is not None and av<13])
        e=0;g=[]
        for s in mus:
            a,b=span(s)
            if a-e>.6:g.append(f'{clk(e)} to {clk(a)} no music')
            e=max(e,b)
        if END-e>1:g.append(f'{clk(e)} to the end no music')
        if e-END>.05:g.append(f'music runs {e-END:.1f}s past the end')
        show('music covers the video',g)
    bad=('soul instrumental music','instrumental inspirational piano background')
    show('no banned songs',[f"{clk(span(s)[0])}  {M[s['material_id']]['name']}" for s in mus if any(b in (M[s['material_id']].get('name') or '').lower() for b in bad) or str(M[s['material_id']].get('music_id')) in('7449267683298265097','7378289089068271635')])
    if LONG: show('Golden Hour only in the opening',[clk(span(s)[0]) for s in mus if 'golden hour' in (M[s['material_id']].get('name') or '').lower() and span(s)[0]>1])
    live=[s for s in V if s.get('volume',1)>.01 and s not in anim and M[s['material_id']].get('type')=='video']
    show('clip sound muted (or meant to be on)',[f"{clk(span(s)[0])}  {os.path.basename(path(s))}" for s in live])
if o.stage=='export':
    print('\nLOOK AND TEXT');adj=segs('adjust')
    show('color grade present',[] if adj else ['no grade'])
    show('grade not on maps or cards',[f'{clk(span(s)[0])}  {os.path.basename(path(s))}' for s in anim if not path(s).endswith('.png') and any(min(span(s)[1],span(a)[1])-max(span(s)[0],span(a)[0])>.05 for a in adj)])
    import json
    txt=[(span(s),json.loads(M[s['material_id']]['content'])['text'] if (M[s['material_id']].get('content') or '').startswith('{') else '') for s in segs('text') if s.get('visible',True)]
    show('text not past the end',[f'{clk(a)}  {x!r}' for (a,b),x in txt if b>END+.05])
    show('no empty or leftover text',[f'{clk(a)}  {x!r}' for (a,b),x in txt if not x.strip() or '[' in x or 'default text' in x.lower()])
print(f'\n{look} to look at')
