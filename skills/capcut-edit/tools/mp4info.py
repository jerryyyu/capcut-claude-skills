# mp4info.py — info(path) -> (duration_s, (width, height)) for MP4/MOV, display orientation applied.
# Pure Python: walks moov boxes (mvhd for duration, video tkhd for size + rotation matrix).
import struct, sys

def _boxes(f, start, end):
    pos = start
    while pos + 8 <= end:
        f.seek(pos); hdr = f.read(8)
        if len(hdr) < 8: return
        size, typ = struct.unpack('>I4s', hdr); hl = 8
        if size == 1: size = struct.unpack('>Q', f.read(8))[0]; hl = 16
        elif size == 0: size = end - pos
        if size < hl: return
        yield typ.decode('latin1'), pos + hl, pos + size
        pos += size

def info(path):
    with open(path, 'rb') as f:
        f.seek(0, 2); end = f.tell()
        moov = next(((s, e) for t, s, e in _boxes(f, 0, end) if t == 'moov'), None)
        if not moov: raise ValueError('no moov')
        dur = None; wh = None
        for t, s, e in _boxes(f, *moov):
            if t == 'mvhd':
                f.seek(s); v = f.read(1)[0]; f.read(3)
                if v == 1: f.read(16); ts, d = struct.unpack('>IQ', f.read(12))
                else: f.read(8); ts, d = struct.unpack('>II', f.read(8))
                dur = d / ts
            elif t == 'trak' and wh is None:
                tk = None; is_vid = False
                for t2, s2, e2 in _boxes(f, s, e):
                    if t2 == 'tkhd': tk = (s2, e2)
                    if t2 == 'mdia':
                        for t3, s3, e3 in _boxes(f, s2, e2):
                            if t3 == 'hdlr': f.seek(s3 + 8); is_vid = f.read(4) == b'vide'
                if is_vid and tk:
                    f.seek(tk[1] - 44); m = struct.unpack('>9i', f.read(36)); w, h = struct.unpack('>II', f.read(8))
                    w, h = w >> 16, h >> 16
                    if m[0] == 0 and m[4] == 0: w, h = h, w   # 90/270° rotation
                    wh = (w, h)
        return dur, wh

if __name__ == '__main__':
    for p in sys.argv[1:]: print(p, *info(p))
