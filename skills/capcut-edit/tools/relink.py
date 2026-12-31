"""Rewrite media path prefixes in every JSON/tmp/bak of a draft.
usage: relink.py "<draft>" --from PREFIX --to PREFIX [--apply]
Remember: CapCut is sandboxed — a folder it has never opened needs one in-app Relink."""

import argparse
import os

from draftlib import load, replace_paths, require_closed


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("draft")
    ap.add_argument("--from", dest="src", required=True)
    ap.add_argument("--to", dest="dst", required=True)
    ap.add_argument("--apply", action="store_true")
    o = ap.parse_args()
    paths = [m["path"] for m in load(o.draft)[0]["materials"].get("videos", []) if m["path"].startswith(o.src)]
    found = sum(os.path.exists(p.replace(o.src, o.dst, 1)) for p in paths)
    print(f"{len(paths)} clips; {found} exist at destination")
    if o.apply:
        require_closed()
        replace_paths(o.draft, [(o.src, o.dst)])
        print("relinked")


if __name__ == "__main__":
    main()
