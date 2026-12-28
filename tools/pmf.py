"""PMF movies: change frames of the picture and put them back in the same packs, so the file keeps its size and place.

A movie is a 0x800-byte PSMF header and MPEG-PS packs of 2048 bytes: H.264 Main@2.1 at 29.97 fps in groups of pictures
(GOP, 59 frames here) that open with an I frame and a 0xBF index packet, and ATRAC3plus audio (0xBD). Only groups with a
changed frame are encoded again; every other pack, all clocks and all audio stay byte for byte.
(Container code first proven in our weiss-schwarz-portable-second-turn-en and seitokai-no-ichizon-lv-2-portable repos.)"""
import re
import struct
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np

HDR, PACK, FPS = 0x800, 2048, "30000/1001"
PTS_FRAMES = (16, 32, 48)
X264 = ("profile=main:level=2.1:ref=1:bframes=0:keyint=600:min-keyint=600:scenecut=0:aud=1:nal-hrd=vbr:pic-struct=1"
        ":no-8x8dct=1:weightp=0:colorprim=smpte170m:transfer=smpte170m:colormatrix=smpte170m:threads=1")


# ---- container

def pts_of(b):
    return ((b[0] >> 1) & 7) << 30 | b[1] << 22 | (b[2] >> 1) << 15 | b[3] << 7 | b[4] >> 1


def ts(prefix, v):
    """5-byte PES timestamp with the 4-bit prefix (3 = PTS of a PTS+DTS pair, 1 = its DTS)."""
    return bytes([prefix << 4 | ((v >> 30) & 7) << 1 | 1, (v >> 22) & 0xFF, ((v >> 15) & 0x7F) << 1 | 1,
                  (v >> 7) & 0xFF, (v & 0x7F) << 1 | 1])


def packs(pmf):
    """[(pack, [(stream id, offset, length with its 6-byte start, offset of the payload)])]."""
    out = []
    for at in range(HDR, len(pmf), PACK):
        pk = pmf[at:at + PACK]
        if pk[:4] != b"\0\0\1\xba":
            raise ValueError(f"no pack at {at:X}")
        o, items = 14 + (pk[13] & 7), []
        while o < PACK:
            n = struct.unpack_from(">H", pk, o + 4)[0]
            items.append((pk[o + 3], o, 6 + n, o + 9 + pk[o + 8] if pk[o + 3] in (0xE0, 0xBD) else o + 6))
            o += 6 + n
        out.append((pk, items))
    return out


def video(pk):
    return b"".join(p[pay:o + n] for p, items in pk for sid, o, n, pay in items if sid == 0xE0)


def access_units(es):
    """The stream split at its access unit delimiters."""
    at = [m.start() for m in re.finditer(b"\0\0\0\1\x09", es)]
    return [es[a:b] for a, b in zip(at, at[1:] + [len(es)])]


def gops(pk):
    """[(first pack, end, frames)] of the groups of pictures."""
    at = [p for p, (_, items) in enumerate(pk) if any(s == 0xBF for s, *_ in items)]
    out = []
    for a, b in zip(at, at[1:] + [len(pk)]):
        pay = next(pay for s, _, _, pay in pk[a][1] if s == 0xBF)
        out.append((a, b, struct.unpack_from(">H", pk[a][0], pay + 16)[0]))
    return out


def pad(n, raw):
    """A padding packet of n bytes that ends a pack; its body keeps the original's bytes."""
    return b"\0\0\1\xbe" + struct.pack(">H", n - 6) + raw[PACK - n + 6:]


def refill(old, units):
    """The packs of a GOP with other access units, or None when they do not fit. Audio packs keep their bytes."""
    es, ends = b"".join(units), np.cumsum([len(u) for u in units])
    pos, last, new, carried = 0, 0, [], []
    for p, (raw, items) in enumerate(old):
        sids = [s for s, *_ in items]
        if 0xBD in sids:
            new.append(raw)
            carried.append(0)
            continue
        head, pre = raw[:14 + (raw[13] & 7)], b""
        if p == 0:                              # system header, index, first frame with its time
            o, pay = next((o, pay) for s, o, _, pay in items if s == 0xE0)
            pre, pes, first = raw[len(head):o], bytearray(raw[o:pay]), pts_of(raw[o + 9:o + 14])
        else:
            pes = bytearray(b"\0\0\1\xe0\0\0\x81\0\0")
            full = PACK - len(head) - len(pes)
            starts = [j for j in range(1, len(ends)) if pos <= ends[j - 1] < pos + full]
            goal = next((t for t in PTS_FRAMES if t > last), None)
            k = starts[0] if starts and goal is not None and starts[0] >= goal else None
            if k is not None and ends[k - 1] < pos + full - 10:
                pes = bytearray(b"\0\0\1\xe0\0\0\x81\xc0\x0a") + ts(3, first + 3003 * k) + ts(1, first + 3003 * (k - 1))
                last = k
            elif k is not None:                 # it would start where the time goes: push it into the next pack
                n = int(pos + full - ends[k - 1])
                pes = bytearray(b"\0\0\1\xe0\0\0\x81\0") + bytes([n]) + b"\xff" * n
        room = PACK - len(head) - len(pre) - len(pes)
        take = min(room, len(es) - pos)
        if take <= 0 and p:
            new.append(head + pad(PACK - len(head), raw))
            carried.append(0)
            continue
        if 0 < room - take < 6:                 # too small for a padding packet
            pes[8] += room - take
            pes += b"\xff" * (room - take)
        struct.pack_into(">H", pes, 4, len(pes) - 6 + take)
        packet = head + pre + bytes(pes) + es[pos:pos + take]
        new.append(packet + (pad(PACK - len(packet), raw) if len(packet) < PACK else b""))
        pos += take
        carried.append(take)
    if pos < len(es):
        return None
    done = np.cumsum(carried)
    index = b"\1\xe0" + struct.pack(">4H", *(int(np.searchsorted(done, ends[k])) if k < len(ends) else 0 for k in range(4)))
    index += b"\0" * 4 + struct.pack(">HH", 2 + 4 * len(units), len(units))
    index += b"".join(struct.pack(">HH", 0x80, len(u)) for u in units)
    o = new[0].index(b"\0\0\1\xbf")
    if struct.unpack_from(">H", new[0], o + 4)[0] != len(index):
        raise ValueError("index of another length")
    new[0] = new[0][:o + 6] + index + new[0][o + 6 + len(index):]
    return b"".join(new)


# ---- pictures (I420 planes, so an unchanged pixel goes back as it came)

def size(pmf):
    """(width, height) from the PSMF header."""
    return pmf[0x8E] * 16, pmf[0x8F] * 16


def decode(pmf, packets=None):
    """Frames x (height * 3 / 2) x width, I420. PACKETS limits it to one GOP's packs."""
    w, h = size(pmf)
    r = subprocess.run(["ffmpeg", "-v", "error", "-threads", "1", "-f", "mpeg", "-i", "-", "-an", "-fps_mode", "passthrough",
                        "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
                       input=pmf[HDR:] if packets is None else packets, capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, h * 3 // 2, w)


def rgb(frame):
    return cv2.cvtColor(frame, cv2.COLOR_YUV2RGB_I420)


def put(frame, picture, changed):
    """The I420 frame with the pixels of PICTURE (RGB) where CHANGED."""
    h, w = changed.shape
    new = cv2.cvtColor(picture, cv2.COLOR_RGB2YUV_I420)
    out = frame.copy()
    out[:h][changed] = new[:h][changed]
    half = changed.reshape(h // 2, 2, w // 2, 2).any((1, 3))
    q = h // 2 * (w // 2)
    both = np.concatenate([half.ravel(), half.ravel()])
    planes, fresh = out[h:].reshape(-1), new[h:].reshape(-1)
    planes[:2 * q][both] = fresh[:2 * q][both]
    return out


def drop_version(unit):
    """An access unit without x264's version string (SEI type 5)."""
    at = [m.start() - (m.start() > 0 and unit[m.start() - 1] == 0) for m in re.finditer(b"\0\0\1", unit)]
    parts = [unit[a:b] for a, b in zip(at, at[1:] + [len(unit)])]
    return b"".join(p for p in parts if not (p.lstrip(b"\0")[1] & 31 == 6 and p.lstrip(b"\0")[2] == 5))


def encode(frames, crf):
    """Access units of the frames as one GOP."""
    w, h = frames.shape[2], frames.shape[1] * 2 // 3
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "v.264"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{w}x{h}", "-r", FPS,
                        "-i", "-", "-c:v", "libx264", "-preset", "slower", "-crf", str(crf), "-maxrate", "3000k",
                        "-bufsize", "3000k", "-x264-params", X264, "-f", "h264", str(out)],
                       input=np.ascontiguousarray(frames).tobytes(), check=True)
        units = [drop_version(u) for u in access_units(out.read_bytes())]
    if len(units) != len(frames):
        raise ValueError(f"{len(units)} access units for {len(frames)} frames")
    return units


def fit(old, frames):
    """(packs of the GOP with FRAMES at the best quality that fits, crf)."""
    lo, hi, best = 10, 45, None
    while lo <= hi:                             # smaller crf = better picture = more bytes
        crf = (lo + hi) // 2
        data = refill(old, encode(frames, crf))
        if data:
            best, hi = (data, crf), crf - 1
        else:
            lo = crf + 1
    if best is None:
        raise ValueError("a GOP does not fit its packs")
    return best


def problems(old, new):
    """What differs from the original's layout, and whether every frame still decodes."""
    a, b, bad = packs(old), packs(new), []
    if len(old) != len(new) or old[:HDR] != new[:HDR] or gops(a) != gops(b):
        bad.append("size, header or GOPs differ")
    if any(x[:14] != y[:14] or (any(s == 0xBD for s, *_ in i) and x != y) for (x, i), (y, _) in zip(a, b)):
        bad.append("a clock or an audio pack changed")
    if len(access_units(video(b))) != sum(n for *_, n in gops(b)):
        bad.append("frames are missing")
    return bad
