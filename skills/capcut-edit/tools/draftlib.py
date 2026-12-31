"""Types and helpers shared by every CapCut draft tool (see ../SKILL.md)."""

from __future__ import annotations

import copy
import functools
import glob
import importlib
import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from collections.abc import Iterator
from typing import Any, NamedTuple, TypedDict

from mp4info import info

# One-off scripts outside this repo do `from draftlib import *` and use these names, modules included.
__all__ = [
    "BACKUPS", "ROOT", "U", "backup", "capcut_running", "dirs_of", "json", "load", "os", "refs_ok", "save", "shutil",
    "snapshot", "stack_y", "subprocess", "time", "title_size", "u16", "uuid",
]  # fmt: skip

ROOT = os.path.expanduser("~/Movies/CapCut/User Data/Projects/com.lveditor.draft")
# Never inside ROOT: CapCut lists every folder there, hidden ones too, as a draft (the creator, 2026-12-28).
BACKUPS = os.path.expanduser("~/Movies/CapCut Backups")
PLANS = os.path.expanduser("~/.claude/skills/capcut-edit/queue/plans")
S = 1_000_000  # CapCut stores times in microseconds
SMALL = 13  # house size for every caption except the title
STARS = {
    1: "🌟\nRecommend",
    2: "🌟🌟\nHighly Recommend",
    3: "🌟🌟🌟\nStrongly Recommend",
    4: "🌟🌟🌟🌟\nStrongly Recommend",
}
BANNED_MUSIC = ("7449267683298265097", "7378289089068271635")  # claimed on YouTube


# The draft format is undocumented. These list the keys the tools use; read the ones CapCut may omit with .get().
class Range(TypedDict):
    start: int
    duration: int


class Point(TypedDict):
    x: float
    y: float


class Clip(TypedDict):
    scale: Point
    transform: Point


class Segment(TypedDict):
    id: str
    material_id: str
    extra_material_refs: list[str]
    target_timerange: Range
    source_timerange: Range
    clip: Clip
    speed: float
    volume: float
    track_render_index: int


class Track(TypedDict):
    id: str
    type: str
    segments: list[Segment]
    flag: int
    attribute: int
    name: str
    is_default_name: bool


class Words(TypedDict):
    text: list[str]
    start_time: list[int]
    end_time: list[int]


class Material(TypedDict):
    id: str
    type: str
    name: str
    path: str
    duration: int
    material_name: str
    local_material_id: str
    width: int
    height: int
    content: str
    font_size: float
    words: Words
    value: float
    music_id: str
    speed: float
    curve_speed: object


class Draft(TypedDict):
    duration: int
    tracks: list[Track]
    materials: dict[str, list[Material]]


class Entry(NamedTuple):
    category: str
    material: Material


Index = dict[str, Entry]


def capcut_running() -> bool:
    return subprocess.run(["pgrep", "-x", "CapCut"], capture_output=True, check=False).returncode == 0


def require_closed() -> None:
    """CapCut rewrites drafts from memory, so an edit made while it is open is lost."""
    if capcut_running():
        sys.exit("CapCut is running — refusing to write")


# ---- files


def dirs_of(name: str) -> list[str]:
    """[draft dir] + [main timeline dir] if the draft uses Timelines/."""
    root = f"{ROOT}/{name}"
    project = f"{root}/Timelines/project.json"
    if not os.path.exists(project):
        return [root]
    return [root, f"{root}/Timelines/{read_json(project)['main_timeline_id']}"]


def read_json(path: str) -> Any:  # noqa: ANN401 - the caller names the type
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path: str, value: object) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(compact(value))


def compact(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def load(name: str) -> tuple[Draft, list[str]]:
    """Return (draft, dirs). The authoritative copy is the timeline one."""
    dirs = dirs_of(name)
    return read_json(f"{dirs[-1]}/draft_info.json"), dirs


def save(name: str, draft: Draft, duration: int | None = None) -> None:
    """Write all 6 copies + touch draft_meta_info. Refuses if CapCut is open."""
    require_closed()
    assert refs_ok(draft), "unresolved material refs in " + name
    for d in dirs_of(name):
        for f in ("draft_info.json", "draft_info.json.bak", "template-2.tmp"):
            if f == "draft_info.json" or os.path.exists(f"{d}/{f}"):
                write_json(f"{d}/{f}", draft)
    meta_path = f"{ROOT}/{name}/draft_meta_info.json"
    meta = read_json(meta_path)
    if duration is not None:
        meta["tm_duration"] = duration
    meta["tm_draft_modified"] = int(time.time() * 1e6)
    write_json(meta_path, meta)


def backup(name: str) -> str:
    """Copy the draft to ~/Movies/CapCut Backups/<name>.backup-preedit once (keeps the oldest)."""
    assert name, "empty draft name"
    dst = f"{BACKUPS}/{name}.backup-preedit"
    if not os.path.exists(dst):
        shutil.copytree(f"{ROOT}/{name}", dst, symlinks=True)
    return dst


def snapshot(name: str) -> str:
    """Timestamped copy, for drafts the creator has edited by hand."""
    base = f"{BACKUPS}/{name}.snapshot-{time.strftime('%m%d-%H%M%S')}"
    dst, copies = base, 1
    while os.path.exists(dst):  # queued jobs can land in the same second
        copies += 1
        dst = f"{base}-{copies}"
    shutil.copytree(f"{ROOT}/{name}", dst, symlinks=True)
    return dst


def commit(name: str, draft: Draft) -> None:
    require_closed()
    backup(name)
    save(name, draft, draft["duration"])
    print("saved")


def duplicate(donor: str, name: str) -> None:
    """Copy a draft under a new name, with the owner's tractor_recut.py (not in this repo)."""
    require_closed()
    sys.path.insert(0, PLANS)
    importlib.import_module("tractor_recut").duplicate(donor, name)


def replace_paths(name: str, pairs: list[tuple[str, str]]) -> None:
    """Swap (old, new) text in every JSON, .tmp and .bak file of a draft."""
    for path in glob.glob(f"{glob.escape(f'{ROOT}/{name}')}/**/*", recursive=True):
        if not path.endswith((".json", ".tmp", ".bak")) or not os.path.isfile(path):
            continue
        before = read_raw(path)
        after = functools.reduce(lambda text, pair: text.replace(*pair), pairs, before)
        if after != before:
            with open(path, "w", encoding="utf-8", errors="surrogateescape") as f:
                f.write(after)


def read_raw(path: str) -> str:
    with open(path, encoding="utf-8", errors="surrogateescape") as f:
        return f.read()


# ---- reading a draft


def index(draft: Draft) -> Index:
    """Every material by id."""
    lists = ((k, v) for k, v in draft["materials"].items() if isinstance(v, list))  # pyright: ignore[reportUnnecessaryIsInstance] - CapCut also keeps settings here
    return {m["id"]: Entry(k, m) for k, v in lists for m in v if "id" in m}


def refs_ok(draft: Draft) -> bool:
    ids = index(draft).keys()
    return all(
        r in ids for t in draft["tracks"] for s in t["segments"] for r in [s["material_id"], *refs_of(s)]
    )  # fmt: skip


def refs_of(seg: Segment) -> list[str]:
    return seg.get("extra_material_refs", [])


def tracks(draft: Draft, kind: str) -> Iterator[Track]:
    return (t for t in draft["tracks"] if t["type"] == kind)


def segments(draft: Draft, kind: str) -> list[Segment]:
    return [s for t in tracks(draft, kind) for s in t["segments"]]


def start(seg: Segment) -> int:
    return seg["target_timerange"]["start"]


def end(seg: Segment) -> int:
    return start(seg) + seg["target_timerange"]["duration"]


def text_of(idx: Index, seg: Segment) -> str | None:
    """The caption's text; None for a text segment that isn't a plain caption."""
    try:
        return json.loads(idx[seg["material_id"]].material["content"])["text"]
    except (KeyError, TypeError, ValueError):
        return None


def is_subtitle(idx: Index, seg: Segment) -> bool:
    entry = idx.get(seg["material_id"])
    return entry is not None and entry.material.get("type") == "subtitle"


def is_dish_label(idx: Index, seg: Segment) -> bool:
    return not is_subtitle(idx, seg) and near(seg["clip"]["transform"]["y"], -0.697)


def near(a: float, b: float, tolerance: float = 0.01) -> bool:
    return abs(a - b) < tolerance


# ---- editing a draft


def new_id() -> str:
    return str(uuid.uuid4()).upper()


U = new_id


def clone(seg: Segment, source: Index, draft: Draft) -> tuple[Segment, Material]:
    """Copy a segment with its own copies of every material it uses into draft."""

    def copy_material(old: str) -> Material:
        category, material = source[old]
        material = copy.deepcopy(material)
        material["id"] = new_id()
        draft["materials"].setdefault(category, []).append(material)
        return material

    seg = copy.deepcopy(seg)
    seg["id"] = new_id()
    material = copy_material(seg["material_id"])
    seg["material_id"] = material["id"]
    seg["extra_material_refs"] = [copy_material(r)["id"] for r in refs_of(seg)]
    return seg, material


def place(seg: Segment, at: int, until: int) -> None:
    seg["target_timerange"] = {"start": at, "duration": until - at}


def add_segment(track: Track, seg: Segment) -> None:
    track["segments"].append(seg)
    track["segments"].sort(key=start)


def set_text(material: Material, text: str) -> None:
    content = json.loads(material["content"])
    content["text"] = text
    for style in content["styles"]:
        style["range"] = [0, u16(text)]
    material["content"] = compact(content)


def set_size(material: Material, size: int) -> None:
    content = json.loads(material["content"])
    for style in content["styles"]:
        style["size"] = size
    material["font_size"] = float(size)
    material["content"] = compact(content)


class Footage(NamedTuple):
    path: str
    duration: int
    width: int
    height: int


def probe(path: str) -> Footage:
    seconds, (width, height) = info(path)
    return Footage(path, int(seconds * S), width, height)


def add_footage(draft: Draft, idx: Index, template: Segment, footage: Footage, at: int) -> Segment:
    """A full-length clip of a video file, set up like template. The caller puts it on a track."""
    seg, material = clone(template, idx, draft)
    material["path"], material["duration"], material["width"], material["height"] = footage
    material["material_name"] = os.path.basename(footage.path)
    material["local_material_id"] = ""
    seg["source_timerange"] = {"start": 0, "duration": footage.duration}
    seg["target_timerange"] = {"start": at, "duration": footage.duration}
    return seg


# ---- captions


def u16(text: str) -> int:
    """Length in UTF-16 units, which CapCut's style ranges count."""
    return len(text.encode("utf-16-le")) // 2


def stack_y(title: str, size: int) -> tuple[float, float]:
    """(above y, under y) for a title. SKILL.md "Title-stack spacing"."""
    lines = title.count("\n") + 1
    if lines == 1:  # measured from one-line stacks moved by hand, 2026-12-24
        return (0.209, -0.218) if size < 40 else (0.226, -0.235)
    if lines == 2:
        return (0.29, -0.32) if size < 40 else (0.30, -0.34)
    return 0.37, -0.37


def title_size(title: str) -> int:
    """Size follows the longest line: <=6 chars -> 45, else 35."""
    return 45 if max(len(line) for line in title.split("\n")) <= 6 else 35


def dji_folder(first: str) -> str:
    """Where footage named DJI_YYYYMMDD… is kept."""
    return os.path.expanduser(f"~/Documents/DJI/{first[4:8]}-{first[8:10]}")
