"""Static look at the running EBOOT (relocations applied): capstone over a dump of PSP user RAM.

    python -X utf8 tools/debug/mipsre.py RAM.bin str NAME.. | xref ADDR.. | dis ADDR [COUNT]

RAM.bin is warp.Game(...).ram() (base 0x08800000). xref finds lui+lo pairs, jal/j and data words."""
import struct
import sys
from pathlib import Path

import capstone

BASE = 0x08800000
CODE_END = 0x301000 // 4


def cstr(ram, a):
    o = a - BASE
    if not 0 <= o < len(ram):
        return None
    s = ram[o:o + 80].split(b"\0")[0]
    return s.decode("cp932", "replace") if len(s) >= 4 and all(c >= 32 for c in s) else None


def xrefs(words, target):
    out, hi = [], {}
    for i, w in enumerate(words[:CODE_END]):
        op, rs, rt, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
        if op == 15:
            hi[rt] = (imm << 16, i)
        elif op in (9, 13, 32, 33, 35, 36, 37, 40, 41, 43, 49, 57) and rs in hi and i - hi[rs][1] < 40:
            v = hi[rs][0] + (imm - 0x10000 if imm & 0x8000 and op != 13 else imm)
            if v & 0xFFFFFFFF == target:
                out.append(("ref", BASE + i * 4))
        if op in (2, 3) and ((w & 0x3FFFFFF) << 2 | 0x08000000) == target:
            out.append(("jal" if op == 3 else "j", BASE + i * 4))
    return out + [("word", BASE + i * 4) for i, w in enumerate(words[:0x100000]) if w == target]


def func_start(words, a):
    """Walk back to the stack-frame prologue (addiu sp, sp, -N)."""
    i = (a - BASE) // 4
    while i > 0 and not (words[i] >> 16 == 0x27BD and words[i] & 0x8000):
        i -= 1
    return BASE + i * 4


def dis(ram, words, a, n):
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_LITTLE_ENDIAN)
    hi = {}
    for k in range(n):
        o = a - BASE + k * 4
        ins = next(md.disasm(ram[o:o + 4], a + k * 4), None)
        w = words[o // 4]
        op, rs, rt, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
        note = ""
        if op == 15:
            hi[rt] = imm << 16
        elif op in (9, 13, 32, 33, 35, 36, 37, 40, 41, 43) and rs in hi:
            v = (hi[rs] + (imm - 0x10000 if imm & 0x8000 and op != 13 else imm)) & 0xFFFFFFFF
            s = cstr(ram, v)
            note = f"; {v:08x}" + (f" '{s}'" if s else "")
        text = f"{ins.mnemonic} {ins.op_str}" if ins else f".word {w:08x}"
        print(f"{a + k * 4:08x}  {text} {note}")


def main():
    path, cmd, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    ram = Path(path).read_bytes()
    words = struct.unpack(f"<{len(ram) // 4}I", ram)
    if cmd == "str":
        for name in args:
            o = ram.find(name.encode())
            while 0 <= o <= 0x400000:
                a = BASE + ram.rfind(b"\0", 0, o) + 1
                print(f"{name}: {a:08x} {cstr(ram, a)!r}", [(k, f"{x:08x}") for k, x in xrefs(words, a)][:8])
                o = ram.find(name.encode(), o + 1)
    elif cmd == "xref":
        for t in args:
            print(t, [(k, f"{x:08x}", f"in {func_start(words, x):08x}") for k, x in xrefs(words, int(t, 16))])
    elif cmd == "dis":
        dis(ram, words, int(args[0], 16), int(args[1]) if len(args) > 1 else 60)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
