"""Verify the built disc has no debug hooks or marker switches compiled in (release.py debug_off gate)."""
import io
from pathlib import Path
import sys
import tempfile

import cri
import disc
import edited_disc
import pgd
from unpack import unlayla

ROOT = Path(__file__).resolve().parents[1]
ISO = ROOT / "build/time_travelers_en.iso"


def member(cpk_bytes, target):
    for e in cri.read_tables(io.BytesIO(cpk_bytes))[3]:
        if cri.filename(e) == target:
            raw = cpk_bytes[e.off:e.off + e.csize]
            return unlayla(raw) if e.csize < e.size else raw
    raise KeyError(target)


def main(iso=ISO):
    iso = Path(iso)
    with iso.open("rb") as f:
        files = {e.name: e for e in disc.listing(f)}
        f.seek(files[edited_disc.BOOT].offset)
        eboot = f.read(files[edited_disc.BOOT].size)
        f.seek(files[edited_disc.DNS].offset)
        dns = f.read(files[edited_disc.DNS].size)

    bad = []
    if eboot[:4] == b"\x7fELF":
        bad.append("EBOOT.BIN is a plain ELF, not signed ~PSP")
    else:
        import pyeboot
        with tempfile.TemporaryDirectory() as tmp:
            signed, plain = Path(tmp) / "EBOOT.BIN", Path(tmp) / "EBOOT.ELF"
            signed.write_bytes(eboot)
            pyeboot.decrypt(str(signed), str(plain))
            elf = plain.read_bytes()
        if b"A01A_0000\x00" not in elf:
            bad.append("EBOOT missing A01A_0000 start event string")

    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp) / "in.dns", Path(tmp) / "out.cpk"
        src.write_bytes(dns)
        pgd.decrypt(src, out)
        mem = out.read_bytes()

    ttp = member(mem, "psp/cpk/separate/TTP.cpk")
    zan_base = member(ttp, "psp/script/lua/phone/zan_base.lua")
    zan_flowb = member(ttp, "psp/script/lua/phone/zan_flowb.lua")
    zan_flows = member(ttp, "psp/script/lua/phone/zan_flows.lua")
    timestop = member(mem, "psp/script/lua/menu/menu_timestoplist.lua")

    for needle in (b"this.dbgMail=1;", b"this.dbgDiary=1;", b"this.dbgTips=1;"):
        if needle in zan_base:
            bad.append(f"zan_base.lua has debug flag {needle.decode()}")
    if b"if(_TTP_DEBUG_SELECT~=false)then" not in zan_flowb:
        bad.append("zan_flowb.lua missing _TTP_DEBUG_SELECT guard")
    if b"this.isDebug=1;" in zan_flows:
        bad.append("zan_flows.lua has this.isDebug=1")
    if b"count = flag:GetCountVal(str);" not in timestop:
        bad.append("menu_timestoplist.lua missing flag:GetCountVal check")

    if bad:
        sys.exit("\n".join(f"debug_off FAIL: {b}" for b in bad))
    print(f"debug_off ok: {iso.name}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ISO)
