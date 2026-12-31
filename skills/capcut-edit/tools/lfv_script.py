"""Save an LFV's recorded voiceover as a readable local script.
python3 lfv_script.py "<draft>" "<title>" <out.md>   (read-only on the draft)
Transcribes the edited voice mix, one line per sentence with its time, and drops on-screen labels in as headings."""
import sys,json,subprocess,tempfile,os,re
import draftlib
n,title,out=sys.argv[1:4]
D,_=draftlib.load(n);H=os.path.dirname(os.path.abspath(__file__))
wav=tempfile.mktemp(suffix='.wav')
r=subprocess.run([sys.executable,os.path.expanduser('~/.claude/skills/audio-edit/tools/vo_report.py'),n,'--wav',wav],capture_output=True,text=True)
if not os.path.exists(wav): sys.exit('no mix: '+(r.stdout+r.stderr)[-400:])
tsv=subprocess.run([H+'/transcribe',wav],capture_output=True,text=True).stdout
W=[]
for l in tsv.splitlines():
    p=l.split('\t')
    if len(p)>2 and p[2].strip(): W.append((float(p[0]),float(p[1]),p[2].strip()))
S=[];c=[]
for i,w in enumerate(W):
    c.append(w);g=W[i+1][0]-w[1] if i+1<len(W) else 9
    if g>1.2 or (re.search(r'[.?!]$',w[2]) and (g>.25 or len(c)>12)): S.append((c[0][0],' '.join(x[2] for x in c)));c=[]
M={m['id']:m for m in D['materials']['texts']};L=[]
for t in D['tracks']:
    if t['type']!='text': continue
    for s in t['segments']:
        m=M.get(s['material_id'])
        if not m or m.get('type')=='subtitle': continue
        try: x=json.loads(m['content'])['text']
        except Exception: continue
        x=' '.join(x.split())
        if x and '🌟' not in x: L.append((s['target_timerange']['start']/1e6,x))
f=lambda t:'%d:%02d'%(t//60,t%60)
E=sorted([(t,0,x) for t,x in L]+[(t,1,x) for t,x in S]);o=[];pend=[]
for t,k,x in E:
    if k==0: pend.append(x)
    else:
        if pend: o.append('\n**'+' · '.join(dict.fromkeys(pend))+'**\n');pend=[]
        o.append(f(t)+' · '+x)
w=sum(len(x.split()) for _,x in S);d=D['duration']/1e6
os.makedirs(os.path.dirname(os.path.abspath(out)),exist_ok=True)
open(out,'w').write(f'# {title}\n\nDraft `{n}` · {f(d)} long · {w} words · {w/d:.2f} words/s. Recorded voiceover, transcribed on-device, so names can be misspelled. Bold = on-screen labels.\n'+'\n'.join(o)+'\n')
os.remove(wav);print(out,w,'words',len(L),'labels',f(d))
