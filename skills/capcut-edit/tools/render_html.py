"""render_html.py "<file.html>" "<query, e.g. day=1>" <seconds> <out.mp4> [--fps 30] [--jobs 6]
Renders an animated HTML page that supports ?t=<ms> (one still frame per URL) to MP4: headless Chrome screenshots
every frame in parallel, then frames2mp4 (AVFoundation) encodes them. Used for the route / restaurant maps."""

import argparse
import os
import shutil
import subprocess
import tempfile
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

ENCODER = f"{os.path.dirname(os.path.abspath(__file__))}/frames2mp4"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def shoot(url: str, png: str, profile: str) -> None:
    command = [
        CHROME, "--headless=new", "--hide-scrollbars", "--disable-gpu", "--window-size=1920,1080",
        f"--user-data-dir={profile}", "--virtual-time-budget=1500", f"--screenshot={png}", url,
    ]  # fmt: skip
    for _ in range(3):
        try:
            subprocess.run(command, capture_output=True, timeout=40, check=False)
        except subprocess.TimeoutExpired:  # Chrome sometimes hangs: retry the frame
            continue
        if os.path.exists(png) and os.path.getsize(png) > 0:
            return
    print("FAILED frame", os.path.basename(png))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("query")
    ap.add_argument("seconds", type=float)
    ap.add_argument("out")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--jobs", type=int, default=6)
    o = ap.parse_args()
    if not os.path.exists(ENCODER):
        subprocess.run(["swiftc", "-O", f"{ENCODER}.swift", "-o", ENCODER], check=True)
    page = f"file://{urllib.parse.quote(os.path.abspath(o.html))}?{o.query}"
    work = tempfile.mkdtemp(prefix="render_")
    frames = f"{work}/frames"
    os.mkdir(frames)

    def render(i: int) -> None:
        shoot(f"{page}&t={int(i * 1000 / o.fps)}", f"{frames}/{i:05d}.png", f"{work}/profile{i % o.jobs}")

    with ThreadPoolExecutor(o.jobs) as pool:
        list(pool.map(render, range(int(o.seconds * o.fps) + 1)))
    subprocess.run([ENCODER, frames, o.out, str(o.fps)], check=True)
    shutil.rmtree(work, ignore_errors=True)  # Chrome can still hold a profile open


if __name__ == "__main__":
    main()
