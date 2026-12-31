"""info(path) -> (duration_s, (width, height)) for MP4/MOV, display orientation applied.
Walks the moov boxes: mvhd for duration, the video track's tkhd for size + rotation matrix."""

import struct
import sys
from collections.abc import Iterator
from typing import BinaryIO


def boxes(f: BinaryIO, start: int, end: int, *path: str) -> Iterator[tuple[int, int]]:
    """(start, end) of the contents of every box at path, e.g. "trak", "tkhd"."""
    while start + 8 <= end:
        f.seek(start)
        size, name = struct.unpack(">I4s", f.read(8))
        header = 8
        if size == 1:
            size, header = struct.unpack(">Q", f.read(8))[0], 16
        elif size == 0:
            size = end - start
        if size < header:
            return
        if name == path[0].encode():
            if path[1:]:
                yield from boxes(f, start + header, start + size, *path[1:])
            else:
                yield start + header, start + size
        start += size


def info(path: str) -> tuple[float, tuple[int, int]]:
    with open(path, "rb") as f:
        moov = next(boxes(f, 0, f.seek(0, 2), "moov"), None)
        if moov is None:
            raise ValueError("no moov")
        f.seek(next(boxes(f, *moov, "mvhd"))[0])
        skip, layout = (19, ">IQ") if f.read(1) == b"\x01" else (11, ">II")
        f.seek(skip, 1)
        scale, ticks = struct.unpack(layout, f.read(struct.calcsize(layout)))
        for trak in boxes(f, *moov, "trak"):
            handler = next(boxes(f, *trak, "mdia", "hdlr"))[0]
            f.seek(handler + 8)
            if f.read(4) == b"vide":
                f.seek(next(boxes(f, *trak, "tkhd"))[1] - 44)
                *matrix, width, height = struct.unpack(">9i2I", f.read(44))
                sideways = matrix[0] == 0 and matrix[4] == 0
                size = (height >> 16, width >> 16) if sideways else (width >> 16, height >> 16)
                return ticks / scale, size
    raise ValueError("no video track")


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        print(arg, *info(arg))
