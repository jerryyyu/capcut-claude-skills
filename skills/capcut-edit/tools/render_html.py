"""render_html.py "<file.html>" "<query, e.g. day=1>" <seconds> <out.mp4> [--fps 30] [--jobs 6]
                [--size 1080,1920] [--minkb N]
Renders an animated HTML page that supports ?t=<ms> (one still frame per URL) to MP4: headless Chrome screenshots
every frame in parallel, then frames2mp4 (AVFoundation) encodes them. Used for the route / restaurant maps."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

ENCODER = f"{os.path.dirname(os.path.abspath(__file__))}/frames2mp4"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def shoot(url: str, png: str, chrome: list[str], min_bytes: int, *, patient: bool) -> bool:
    """Take one frame, giving the page longer to draw on each try."""
    timeout, budget = (150, 4000) if patient else (40, 1500)
    for attempt in range(1, 7):
        command = [CHROME, *chrome, f"--virtual-time-budget={budget * attempt}", f"--screenshot={png}", url]
        try:
            subprocess.run(command, capture_output=True, timeout=timeout, check=False)
        except subprocess.TimeoutExpired:  # Chrome sometimes hangs: retry the frame
            continue
        if os.path.exists(png) and os.path.getsize(png) > min_bytes:
            return True
    return False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("query")
    ap.add_argument("seconds", type=float)
    ap.add_argument("out")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--minkb", type=int, default=0, help="retake smaller frames: blank, taken before the page drew")
    ap.add_argument("--size", default="1920,1080", help="w,h: 1080,1920 for vertical")
    o = ap.parse_args()
    if not os.path.exists(ENCODER):
        subprocess.run(["swiftc", "-O", f"{ENCODER}.swift", "-o", ENCODER], check=True)
    page = f"file://{urllib.parse.quote(os.path.abspath(o.html))}?{o.query}"
    work = tempfile.mkdtemp(prefix="render_")
    frames = f"{work}/frames"
    os.mkdir(frames)

    chrome = ["--headless=new", "--hide-scrollbars", "--disable-gpu", f"--window-size={o.size}"]

    def render(i: int, *, patient: bool = False) -> bool:
        profile = f"--user-data-dir={work}/profile{i % o.jobs}"
        url = f"{page}&t={int(i * 1000 / o.fps)}"
        return shoot(url, f"{frames}/{i:05d}.png", [*chrome, profile], o.minkb * 1024, patient=patient)

    with ThreadPoolExecutor(o.jobs) as pool:
        done = list(pool.map(render, range(int(o.seconds * o.fps) + 1)))
    failed = [i for i, ok in enumerate(done) if not ok]
    if failed:  # busy Mac: retake the missed frames one at a time, with patience
        print("retaking", len(failed), "frames", flush=True)
        failed = [i for i in failed if not render(i, patient=True)]
    if failed:
        shutil.rmtree(work, ignore_errors=True)
        sys.exit(f"FAILED frames {failed}")
    subprocess.run([ENCODER, frames, o.out, str(o.fps)], check=True)
    shutil.rmtree(work, ignore_errors=True)  # Chrome can still hold a profile open


if __name__ == "__main__":
    main()
