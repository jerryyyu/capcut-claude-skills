"""Shared helpers for CapCut draft edits (see ../SKILL.md)."""
import json, os, shutil, subprocess, time, uuid

ROOT = os.path.expanduser('~/Movies/CapCut/User Data/Projects/com.lveditor.draft')

def capcut_running():
    return subprocess.run(['pgrep', '-x', 'CapCut'], capture_output=True).returncode == 0

def dirs_of(name):
    """[draft dir] + [main timeline dir] if the draft uses Timelines/."""
    R = f'{ROOT}/{name}'; out = [R]
    pj = f'{R}/Timelines/project.json'
    if os.path.exists(pj):
        out.append(f"{R}/Timelines/{json.load(open(pj))['main_timeline_id']}")
    return out

def load(name):
    """Return (draft dict, dirs). The authoritative copy is the timeline one."""
    ds = dirs_of(name)
    return json.load(open(f'{ds[-1]}/draft_info.json')), ds

def refs_ok(D):
    ids = {m['id'] for v in D['materials'].values() if isinstance(v, list)
           for m in v if isinstance(m, dict) and 'id' in m}
    return all(r in ids for t in D['tracks'] for s in t['segments']
               for r in [s['material_id']] + s.get('extra_material_refs', []))

def save(name, D, duration=None):
    """Write all 6 copies + touch draft_meta_info. Refuses if CapCut is open."""
    if capcut_running():
        raise SystemExit('CapCut is running — refusing to write ' + name)
    assert refs_ok(D), 'unresolved material refs in ' + name
    raw = json.dumps(D, ensure_ascii=False, separators=(',', ':'))
    for d in dirs_of(name):
        for f in ('draft_info.json', 'draft_info.json.bak', 'template-2.tmp'):
            if os.path.exists(f'{d}/{f}') or f == 'draft_info.json':
                open(f'{d}/{f}', 'w').write(raw)
    mp = f'{ROOT}/{name}/draft_meta_info.json'
    M = json.load(open(mp))
    if duration is not None: M['tm_duration'] = duration
    M['tm_draft_modified'] = int(time.time() * 1e6)
    open(mp, 'w').write(json.dumps(M, ensure_ascii=False, separators=(',', ':')))

# Never inside ROOT: CapCut lists every folder there, hidden ones too, as a draft (the creator, 2026-12-28).
BACKUPS = os.path.expanduser('~/Movies/CapCut Backups')

def snapshot(name):
    """Timestamped copy, for drafts the creator has edited by hand."""
    import time
    dst = f"{BACKUPS}/{name}.snapshot-{time.strftime('%m%d-%H%M%S')}"
    os.makedirs(BACKUPS, exist_ok=True)
    base, k = dst, 1
    while os.path.exists(dst): k += 1; dst = f'{base}-{k}'   # queued jobs can land in the same second
    shutil.copytree(f'{ROOT}/{name}', dst, symlinks=True)
    return dst

def backup(name):
    assert name, 'empty draft name'
    """Copy the draft to ~/Movies/CapCut Backups/<name>.backup-preedit once (keeps the oldest)."""
    dst = f'{BACKUPS}/{name}.backup-preedit'
    if not os.path.exists(dst):
        os.makedirs(BACKUPS, exist_ok=True)
        shutil.copytree(f'{ROOT}/{name}', dst, symlinks=True)
    return dst

U = lambda: str(uuid.uuid4()).upper()
u16 = lambda s: len(s.encode('utf-16-le')) // 2

# Title-stack spacing (SKILL.md "Title-stack spacing"): lines/size -> (above y, under y)
def stack_y(title, size):
    n = title.count('\n') + 1
    if n == 1: return (0.209, -0.218) if size < 40 else (0.226, -0.235)   # measured from one-line stacks moved by hand, 2026-12-24
    if n == 2: return (0.29, -0.32) if size < 40 else (0.30, -0.34)
    return 0.37, -0.37

def title_size(title):
    """Size follows the longest line: <=6 chars -> 45, else 35."""
    return 45 if max(len(l) for l in title.split('\n')) <= 6 else 35
