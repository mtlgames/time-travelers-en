"""EBOOT code that makes the Text Log wrap English at spaces.

The log joins the rows of a line and lets the game break it again at 346 px. The game's own break (0x89A82FC, the pass that
places every character) only looks for overflow when it places a two-byte character, so English ran off the screen; and the
join (0x8914C54) drops the stored row break without a space ("shedas").

Two changes:
- the pass builds one flag word per character with 98 instructions. The same in 31 leaves room for a check at each space:
  if the next word does not fit, the space becomes a row break. It acts on text objects of 346x272 only, the size of the log;
- the join writes a space where it drops a row break, in code the end-mark patch of patches.py already jumps over.

No relocation touches the words written here (checked by tests/test_logwrap.py). words() gives {RAM address: (old, new)}."""
import struct

REG = {name: i for i, name in enumerate(
    "zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra".split())}
LOADS = {"lb": 0x20, "lh": 0x21, "lw": 0x23, "lbu": 0x24, "lhu": 0x25, "sb": 0x28, "sw": 0x2B, "lwc1": 0x31}
IMMEDIATE = {"addiu": 9, "slti": 10, "sltiu": 11, "andi": 12, "ori": 13}
THREE = {"addu": 0x21, "and": 0x24, "or": 0x25}
SHIFT = {"sll": 0, "srl": 2}

FLAGS = 0x89A9704
FLAGS_CODE = """
        lbu   a0, 0x1888(sp)
        lbu   a1, 0x18b4(sp)
        lbu   a2, 0x18b0(sp)
        lbu   a3, 0x18a0(sp)
        lbu   t0, 0x1898(sp)
        lbu   t1, 0x187c(sp)
        lbu   t2, 0x189c(sp)
        lbu   t3, 0x1890(sp)
        ins   a0, a1, 1
        ins   a0, a2, 2
        ins   a0, a3, 3
        ins   a0, t0, 4
        ins   a0, t1, 5
        ins   a0, t2, 6
        sltiu t3, t3, 1
        and   t3, t1, t3
        ins   a0, t3, 7
        sb    a0, 0(s7)
        lbu   a1, 1(s7)
        andi  a1, a1, 0xe0
        or    a1, a1, s1
        or    a1, a1, s0
        ori   a1, a1, 4             # one byte wide
        sb    a1, 1(s7)
        lw    a2, 0x1870(sp)
        lw    a1, 0x186c(sp)
        lb    a0, 0(a2)
        sw    s2, 0x186c(sp)
        sb    a0, 0(a1)
        b     0x89a9890
        sw    s3, 0x1870(sp)
wrap:                               # a0 the glyph of the character before s3, s6 the pen, ra 0x89a91ac
        lb    t0, -1(s3)
        ori   t1, zero, 0x20
        lw    t2, 0x9e8(s5)
        lui   t3, 0x110             # 346 x 272
        bne   t0, t1, back
        ori   t3, t3, 0x15a
        bne   t2, t3, back
        lui   t9, 0xffeb            # 0x886061c - ra: the glyph of a character, or 0
        addiu sp, sp, -0x20
        sw    s0, 0(sp)
        sw    s1, 4(sp)
        sw    s2, 8(sp)
        sw    a0, 12(sp)
        ori   t9, t9, 0x7470
        addu  s2, ra, t9
        or    s0, s3, zero
        lwc1  f13, 0(s6)
        trunc f13, f13
        mfc1  s1, f13
        lhu   t0, 2(a0)
        srl   t0, t0, 10
        addu  s1, s1, t0
        addu  s1, s1, a1            # s1: where the next word starts
next:
        lbu   a1, 0(s0)
        ori   t0, zero, 0x3c
        sltiu t1, a1, 0x21
        bne   t1, zero, done        # the word ends and it fits (t0 is not 0)
        addiu s0, s0, 1
        bne   a1, t0, char
        sltiu t1, a1, 0x81
tag:
        lbu   a1, 0(s0)
        ori   t0, zero, 0x3e
        bne   a1, t0, tag
        addiu s0, s0, 1
        b     next
        nop
char:
        bne   t1, zero, one
        lw    a0, 0x1900(sp)
        lbu   t1, 0(s0)
        addiu s0, s0, 1
        sll   a1, a1, 8
        or    a1, a1, t1
one:
        jalr  s2
        nop
        beq   v0, zero, next
        lb    t1, 0x4b4(s5)
        lhu   t0, 2(v0)
        addu  s1, s1, t1
        srl   t0, t0, 10
        addu  s1, s1, t0
        slti  t0, s1, 0x15b
        bne   t0, zero, next
        nop
done:
        lw    s0, 0(sp)
        lw    s1, 4(sp)
        lw    s2, 8(sp)
        lw    a0, 12(sp)
        bne   t0, zero, back
        addiu sp, sp, 0x20
        lw    a2, 0x186c(sp)        # a row break in place of the space
        lw    t2, 0x1894(sp)
        lw    v1, 0x18a4(sp)
        b     0x89a9220
        addiu v0, sp, 0x1804
back:
        b     0x89a96e0
        lh    a0, 2(a0)
"""
JOIN = 0x8916934
JOIN_CODE = """
        ori   t0, zero, 0x20
        sb    t0, 0(s1)
        addiu s1, s1, 1
        b     0x8914cb0
        addiu s0, s3, 2
"""


def assemble(source, address):
    rows, labels = [], {}
    for line in source.splitlines():
        line = line.split("#")[0].strip()
        if line.endswith(":"):
            labels[line[:-1]] = address + 4 * len(rows)
        elif line:
            name, _, rest = line.partition(" ")
            rows.append((name, [a.strip() for a in rest.split(",")] if rest else []))
    return labels, [encode(name, args, address + 4 * i, labels) for i, (name, args) in enumerate(rows)]


def encode(name, args, here, labels):
    def branch(target):
        to = labels[target] if target in labels else int(target, 16)
        step = (to - here - 4) >> 2
        if not -0x8000 <= step < 0x8000:
            raise ValueError(f"branch at {here:x} out of range")
        return step & 0xFFFF

    def register(text):
        return int(text[1:]) if text[0] == "f" and text[1:].isdigit() else REG[text]

    if name == "nop":
        return 0
    if name == "b":
        return 0x10000000 | branch(args[0])
    if name in ("beq", "bne"):
        return (4 if name == "beq" else 5) << 26 | REG[args[0]] << 21 | REG[args[1]] << 16 | branch(args[2])
    if name in LOADS:
        offset, base = args[1].rstrip(")").split("(")
        return LOADS[name] << 26 | REG[base] << 21 | register(args[0]) << 16 | int(offset, 0) & 0xFFFF
    if name in IMMEDIATE:
        return IMMEDIATE[name] << 26 | REG[args[1]] << 21 | REG[args[0]] << 16 | int(args[2], 0) & 0xFFFF
    if name == "lui":
        return 15 << 26 | REG[args[0]] << 16 | int(args[1], 0)
    if name in THREE:
        return REG[args[1]] << 21 | REG[args[2]] << 16 | REG[args[0]] << 11 | THREE[name]
    if name in SHIFT:
        return REG[args[1]] << 16 | REG[args[0]] << 11 | int(args[2]) << 6 | SHIFT[name]
    if name == "jalr":
        return REG[args[0]] << 21 | 31 << 11 | 9
    if name == "ins":                               # one bit: rt[pos] = rs[0]
        return 31 << 26 | REG[args[1]] << 21 | REG[args[0]] << 16 | int(args[2]) << 11 | int(args[2]) << 6 | 4
    if name == "trunc":
        return 0x46000000 | register(args[1]) << 11 | register(args[0]) << 6 | 13
    if name == "mfc1":
        return 0x44000000 | REG[args[0]] << 16 | register(args[1]) << 11
    raise ValueError(name)


def words(data, start=0xA0, base=0x8804000):
    """data: the original EBOOT.ELF, its first segment at file offset start and loaded at base."""
    labels, flags = assemble(FLAGS_CODE, FLAGS)
    if len(flags) > 98:
        raise ValueError(f"{len(flags)} instructions, room for 98")
    new = {FLAGS + 4 * i: w for i, w in enumerate(flags)}
    new.update({JOIN + 4 * i: w for i, w in enumerate(assemble(JOIN_CODE, JOIN)[1])})
    new[0x89A96DC] = encode("b", ["wrap"], 0x89A96DC, labels)       # was lh a0, 2(a0): done on the way back
    new[0x8914CA8] = encode("b", [f"{JOIN:x}"], 0x8914CA8, {})      # was addiu s0, s3, 2: done there
    return {a: (struct.unpack_from("<I", data, start + a - base)[0], w) for a, w in sorted(new.items())}
