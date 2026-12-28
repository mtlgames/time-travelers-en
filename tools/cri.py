"""Reader for this disc's named CPKs. Utf and Entry from translate-retro-game/scripts/cpk.py
(MIT, copyright 2026 minhnhattonthat). Kept local so builds only need requirements.txt.
"""
import struct
from collections import namedtuple

Entry = namedtuple('Entry', 'dir name off size csize id')
SIZES = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 8, 7: 8, 8: 4, 9: 8, 0xA: 4, 0xB: 8}

class Utf:
    """@UTF table. rows[i][col] = value; pos[i][col] = absolute file offset of the row cell (for in-place patching)."""
    def __init__(self, b, base=0):
        assert b[base:base + 4] == b'@UTF', b[base:base + 4]
        self.base = base; t = base + 8
        size, rows_off, str_off, data_off, name_off, ncols, rowlen, nrows = struct.unpack_from('>IIIIIHHI', b, base + 4)
        self.t = t; self.rows_off = rows_off; self.rowlen = rowlen
        strs = b[t + str_off:t + data_off]
        self.s = lambda o: strs[o:strs.index(b'\0', o)].decode('utf-8', 'replace')
        p = base + 32; self.cols = []
        for _ in range(ncols):
            flag = b[p]; p += 1
            nm = self.s(struct.unpack_from('>I', b, p)[0]); p += 4
            ty, st = flag & 0xF, flag & 0xF0
            const = None
            if st == 0x30: const, p = self.val(b, p, ty, data_off)
            self.cols.append((nm, ty, st, const))
        self.rows, self.pos = [], []
        for r in range(nrows):
            q = t + rows_off + r * rowlen; row, pos = {}, {}
            for nm, ty, st, const in self.cols:
                if st == 0x30: row[nm] = const
                elif st == 0x50:
                    pos[nm] = q; row[nm], q = self.val(b, q, ty, data_off)
                else: row[nm] = None
            self.rows.append(row); self.pos.append(pos)
        self.types = {nm: ty for nm, ty, st, c in self.cols}

    def val(self, b, p, ty, data_off):
        if ty in (0, 1): return b[p], p + 1
        if ty in (2, 3): return struct.unpack_from('>H', b, p)[0], p + 2
        if ty in (4, 5): return struct.unpack_from('>I', b, p)[0], p + 4
        if ty in (6, 7): return struct.unpack_from('>Q', b, p)[0], p + 8
        if ty == 8: return struct.unpack_from('>f', b, p)[0], p + 4
        if ty == 0xA: return self.s(struct.unpack_from('>I', b, p)[0]), p + 4
        if ty == 0xB:
            o, n = struct.unpack_from('>II', b, p); return ('data', self.t + data_off + o, n), p + 8
        raise ValueError(ty)

    def set(self, buf, i, col, v):
        """Patch row i's cell in bytearray buf (only row-stored numeric columns)."""
        ty = self.types[col]; p = self.pos[i][col]
        buf[p:p + SIZES[ty]] = v.to_bytes(SIZES[ty], 'big')


def read_tables(f):
    f.seek(0)
    header = f.read(2048)
    if header[:4] != b'CPK ':
        raise ValueError('missing CPK header')
    info = Utf(header, 16).rows[0]
    f.seek(info['TocOffset'])
    table = bytearray(f.read(info['TocSize']))
    if table[:4] != b'TOC ' or info['TocOffset'] >= info['ContentOffset']:
        raise ValueError('expected a named TOC before the content')
    toc = Utf(table, 16)
    entries = [Entry(t['DirName'], t['FileName'], info['TocOffset'] + t['FileOffset'],
                     t['ExtractSize'], t['FileSize'], t.get('ID')) for t in toc.rows]
    if not entries or len(entries) != info['Files']:
        raise ValueError('incorrect CPK file count')
    return info, table, toc, entries


def open_cpk(path):
    with open(path, 'rb') as f:
        info, _, _, entries = read_tables(f)
    return info, entries


def filename(entry):
    return f"{entry.dir}/{entry.name}" if entry.dir else entry.name
