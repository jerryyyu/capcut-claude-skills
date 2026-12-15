#!/bin/bash
# Contact sheet of every clip in a draft, labelled by clip index (default) or timeline second (--time).
# usage: sheet.sh "<draft name>" [out.jpg] [cols] [--time] [--from SECONDS]
set -e
T="$(cd "$(dirname "$0")" && pwd)"; mkdir -p "$T/bin"
[ -x "$T/bin/sheet" ] && [ "$T/bin/sheet" -nt "$T/sheet.swift" ] || swiftc -O "$T/sheet.swift" -o "$T/bin/sheet"
NAME="$1"; OUT="${2:-$HOME/.cache/capcut-sheets/$(echo "$NAME" | tr -d ' ()').jpg}"; COLS="${3:-10}"
TIME=0; FROM=0; for a in "$@"; do [ "$a" = "--time" ] && TIME=1; done
for ((i=1;i<=$#;i++)); do [ "${!i}" = "--from" ] && { j=$((i+1)); FROM="${!j}"; }; done
W="$(mktemp -d)"; mkdir -p "$(dirname "$OUT")"
python3 - "$NAME" "$TIME" "$FROM" > "$W/list.txt" <<'PY'
import sys; sys.path.insert(0, __import__('os').path.expanduser('~/.claude/skills/capcut-edit/tools'))
from draftlib import load
D,_=load(sys.argv[1]); t=sys.argv[2]=='1'; fr=float(sys.argv[3])
m={v['id']:v['path'] for v in D['materials']['videos']}
v=[x for x in D['tracks'] if x['type']=='video'][0]
for i,s in enumerate(v['segments']):
    st=s['target_timerange']['start']/1e6
    if st>=fr and s['material_id'] in m: print((f'{st:06.1f}' if t else f'{i:03d}'), m[s['material_id']])
PY
while read k p || [ -n "$k" ]; do qlmanage -t -s 260 -o "$W" "$p" >/dev/null 2>&1; mv "$W/$(basename "$p").png" "$W/$k.png" 2>/dev/null || true; done < "$W/list.txt"
"$T/bin/sheet" "$W" "$OUT" "$COLS"; echo "$OUT"
