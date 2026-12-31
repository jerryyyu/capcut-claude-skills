"""Queue draft edits while CapCut is open; apply them all the moment it quits.

  capcut_queue.py add --drafts "1102" "1102 (1)" --desc "subs + labels" -- python3 alt_subs.py "1102" --apply
  capcut_queue.py list
  capcut_queue.py run             # apply now if CapCut is closed (exit 2 if open)
  capcut_queue.py watch [--hours 8]  # wait for CapCut to quit, then run; exits when done

Each job: backs up its drafts once (~/Movies/CapCut Backups), re-checks CapCut right
before running, runs its command from this tools dir, and lands in queue/done/ with
its output. If CapCut reopens mid-batch, the remaining jobs stay pending.
Run `watch` with run_in_background so Claude is notified when the batch finishes."""
import sys, os, json, time, glob, subprocess, argparse, shutil
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from draftlib import capcut_running, backup
Q = os.path.join(os.path.dirname(T), 'queue'); P = f'{Q}/pending'; DN = f'{Q}/done'
os.makedirs(P, exist_ok=True); os.makedirs(DN, exist_ok=True)

def pending(): return sorted(glob.glob(f'{P}/*.json'))

def add(drafts, desc, cmd):
    f = f'{P}/{time.strftime("%Y%m%d-%H%M%S")}-{len(pending()):03d}.json'
    json.dump({'drafts': drafts, 'desc': desc, 'cmd': cmd, 'queued': time.ctime()}, open(f, 'w'), ensure_ascii=False, indent=1)
    print('queued', os.path.basename(f), '—', desc)

def run():
    if capcut_running(): print('CapCut is open — nothing applied'); return 2
    jobs = pending()
    if not jobs: print('queue empty'); return 0
    for f in jobs:
        if capcut_running(): print('CapCut reopened — stopping; rest stays queued'); return 2
        J = json.load(open(f))
        for d in filter(None, J['drafts']): backup(d)
        r = subprocess.run(J['cmd'], cwd=T, capture_output=True, text=True, env={**os.environ, 'PYTHONPATH': T})
        J.update(rc=r.returncode, out=(r.stdout + r.stderr)[-4000:], ran=time.ctime())
        json.dump(J, open(f'{DN}/{os.path.basename(f)}', 'w'), ensure_ascii=False, indent=1); os.remove(f)
        print(('OK  ' if r.returncode == 0 else 'FAIL') + f" {J['desc']} [{', '.join(J['drafts'])}]")
        if r.returncode: print('   ' + J['out'].strip().replace('\n', '\n   ')[-1500:])
    return 0

def watch(hours):
    end = time.time() + hours * 3600
    while time.time() < end:
        if not pending(): print('queue empty'); return 0
        if not capcut_running():
            time.sleep(3)                      # let CapCut finish its final save
            if not capcut_running(): return run()
        time.sleep(3)
    print('timed out; jobs still pending'); return 3

if __name__ == '__main__':
    a = argparse.ArgumentParser(); sp = a.add_subparsers(dest='c', required=True)
    x = sp.add_parser('add'); x.add_argument('--drafts', nargs='*', default=[]); x.add_argument('--desc', required=True)
    x.add_argument('cmd', nargs=argparse.REMAINDER)
    sp.add_parser('list'); sp.add_parser('run'); w = sp.add_parser('watch'); w.add_argument('--hours', type=float, default=8)
    o = a.parse_args()
    if o.c == 'add':
        cmd = o.cmd[1:] if o.cmd[:1] == ['--'] else o.cmd
        if not cmd: sys.exit('no command')
        add(o.drafts, o.desc, cmd)
    elif o.c == 'list':
        for f in pending(): J = json.load(open(f)); print(os.path.basename(f), '|', J['desc'], '|', ', '.join(J['drafts']))
        print(len(pending()), 'pending')
    elif o.c == 'run': sys.exit(run())
    else: sys.exit(watch(o.hours))
