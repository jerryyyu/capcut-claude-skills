"""List clips slowed below a floor (default 0.8x) in shorts. Read-only, safe while CapCut is open.
  slow_check.py "<draft>" ["<draft>" ...] [--floor 0.8]
Per clip: timeline time, speed, file, seconds on the timeline, unused footage left in the file (s)."""
import sys, os, draftlib
def check(n, floor):
    D,_=draftlib.load(n); M={m['id']:m for m in D['materials']['videos']}; slow=[]; sp=[]; used=set()
    for t in D['tracks']:
        if t['type']!='video': continue
        for s in t['segments']:
            m=M.get(s['material_id'],{})
            if m.get('type')!='video' or not s.get('source_timerange'): continue
            S,T=s['source_timerange'],s['target_timerange']; v=S['duration']/max(1,T['duration'])
            used.add(m.get('path')); sp.append((v,T['duration']))
            if v<floor-0.005: slow.append((T['start']/1e6,v,os.path.basename(m['path']),T['duration']/1e6,(m.get('duration',0)-S['duration'])/1e6))
    tot=sum(d for _,d in sp) or 1
    print(f"\n{n}: {len(sp)} clips, {len(slow)} under {floor}x, {sum(x[3] for x in slow)*1e6/tot:.0%} of runtime")
    for a,v,f,d,left in slow: print(f"  {int(a//60)}:{a%60:04.1f}  {v:.2f}x  {f}  {d:.1f}s  spare {left:.1f}s")
    return slow
if __name__=='__main__':
    a=sys.argv[1:]; floor=0.8
    if '--floor' in a: i=a.index('--floor'); floor=float(a[i+1]); del a[i:i+2]
    for n in a: check(n,floor)
