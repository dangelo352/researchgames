import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import pefile

p = r"D:\SteamLibrary\steamapps\common\DB Xenoverse 2\bin\EOSSDK-Win64-Shipping.dll"
d = open(p, "rb").read()
pe = pefile.PE(p)
base = pe.OPTIONAL_HEADER.ImageBase

# code ranges (text)
text = None
for s in pe.sections:
    if s.Name.rstrip(b"\x00") == b".text":
        text = (s.VirtualAddress, s.VirtualAddress + s.Misc_VirtualSize)
print(f"text range: {text[0]:#x}..{text[1]:#x}")

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + s.Misc_VirtualSize:
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

# scan all 8-aligned positions in data-ish sections for runs of 17 qwords pointing into .text
cands = []
secs = [s for s in pe.sections if s.Name.rstrip(b"\x00") in (b".rdata", b".data", b".pdata", b"_RDATA", b".rsrc")]
for s in secs:
    lo = s.VirtualAddress
    hi = lo + s.Misc_VirtualSize
    off = s.PointerToRawData
    buf = d[off:off+s.SizeOfRawData]
    tlo, thi = text
    for i in range(0, len(buf) - 17*8, 8):
        rva = lo + i
        ok = True
        for k in range(17):
            v = struct.unpack_from("<Q", buf, i + 8*k)[0]
            vrva = v - base
            if not (tlo <= vrva < thi) or (vrva & 3):
                ok = False
                break
        if ok:
            cands.append((rva, [struct.unpack_from("<Q", buf, i+8*k)[0] - base for k in range(17)]))
print(f"vtable candidates: {len(cands)}")
for rva, entries in cands[:10]:
    print(f"  vtable @rva={rva:#x}: {[hex(e) for e in entries]}")
