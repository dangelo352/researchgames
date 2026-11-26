import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"C:\Users\DAngelo\Documents\ChatGPT\xenoverse\HyperQwen-DLC-Port\tools\pylibs")
import capstone, pefile, struct

p = r"D:\SteamLibrary\steamapps\common\DB Xenoverse 2\bin\EOSSDK-Win64-Shipping.dll"
d = open(p, "rb").read()
pe = pefile.PE(p)
base = pe.OPTIONAL_HEADER.ImageBase
# map rva->file offset
def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + s.Misc_VirtualSize:
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None
# export name -> rva
exp = {}
for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if e.name: exp[e.name.decode()] = e.address

targets = [
 "EOS_Platform_GetAntiCheatClientInterface",
 "EOS_AntiCheatClient_BeginSession",
 "EOS_AntiCheatClient_EndSession",
 "EOS_AntiCheatClient_RegisterPeer",
 "EOS_AntiCheatClient_UnregisterPeer",
 "EOS_AntiCheatClient_ReceiveMessageFromPeer",
 "EOS_AntiCheatClient_AddNotifyMessageToPeer",
 "EOS_AntiCheatClient_AddNotifyPeerAuthStatusChanged",
 "EOS_AntiCheatClient_AddNotifyClientIntegrityViolated",
]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = True

def dump(name, nbytes=400):
    rva = exp.get(name)
    if rva is None:
        print(f"!! {name} not found"); return
    off = rva2off(rva)
    code = d[off:off+nbytes]
    print(f"=== {name} @rva={rva:#x} ===")
    for i in md.disasm(code, base + rva):
        print(f"  {i.address:#x}  {i.mnemonic:8s} {i.op_str}")
        if i.mnemonic == "ret" and i.address > base + rva + 10:
            break

for t in targets:
    dump(t)
    print()
