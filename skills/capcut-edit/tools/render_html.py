# render_html.py "<file.html>" "<query, e.g. day=1>" <seconds> <out.mp4> [--fps 30] [--jobs 6]
# Renders an animated HTML page that supports ?t=<ms> (one still frame per URL) to MP4: headless Chrome screenshots
# every frame in parallel, then frames2mp4 (AVFoundation) encodes them. Used for the route / restaurant maps.
import sys, os, subprocess, tempfile, shutil, argparse, urllib.parse
from concurrent.futures import ThreadPoolExecutor
ap = argparse.ArgumentParser(); ap.add_argument('html'); ap.add_argument('query'); ap.add_argument('seconds', type=float)
ap.add_argument('out'); ap.add_argument('--fps', type=int, default=30); ap.add_argument('--jobs', type=int, default=6); ap.add_argument('--minkb', type=int, default=0, help='retake frames smaller than this: blank screenshots taken before the page drew'); ap.add_argument('--size', default='1920,1080', help='w,h: 1080,1920 for vertical'); A = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__))
F2M = f'{HERE}/frames2mp4'
if not os.path.exists(F2M):
    subprocess.run(['swiftc', '-O', f'{HERE}/frames2mp4.swift', '-o', F2M], check=True)
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
url = 'file://' + urllib.parse.quote(os.path.abspath(A.html))
n = int(A.seconds * A.fps) + 1
tmp = tempfile.mkdtemp(prefix='render_')
def shot(i, wait=40, budget=1500):
    t = int(i * 1000 / A.fps); out = f'{tmp}/{i:05d}.png'
    for k in range(6):
        try: subprocess.run([CHROME, '--headless=new', '--hide-scrollbars', '--disable-gpu', f'--window-size={A.size}',
                        f'--user-data-dir={tmp}/prof{i % A.jobs}', f'--virtual-time-budget={budget * (k + 1)}',
                        f'--screenshot={out}', f'{url}?{A.query}&t={t}'], capture_output=True, timeout=wait)
        except subprocess.TimeoutExpired: continue      # Chrome sometimes hangs: retry the frame
        if os.path.exists(out) and os.path.getsize(out) > A.minkb * 1024: return True
    return False
with ThreadPoolExecutor(A.jobs) as ex: ok = list(ex.map(shot, range(n)))
bad = [i for i in range(n) if not ok[i]]                # busy Mac: retake the missed frames one at a time, with patience
if bad: print('retaking', len(bad), 'frames', flush=True)
bad = [i for i in bad if not shot(i, 150, 4000)]
if bad: shutil.rmtree(tmp, ignore_errors=True); sys.exit(f'FAILED frames {bad}')
for d in os.listdir(tmp):
    if d.startswith('prof'): shutil.rmtree(f'{tmp}/{d}', ignore_errors=True)
subprocess.run([F2M, tmp, A.out, str(A.fps)], check=True)
shutil.rmtree(tmp, ignore_errors=True)
