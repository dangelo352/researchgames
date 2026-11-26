import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import pefile
p = r"D:\SteamLibrary\steamapps\common\DB Xenoverse 2\bin\EOSSDK-Win64-Shipping.dll"
pe = pefile.PE(p)
names = []
for entry in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    names.append((entry.ordinal, entry.name.decode() if entry.name else None, entry.address))
print(f"# total exports: {len(names)}")
import re
for o, n, a in names:
    if n and re.search(r"AntiCheat|AC_|GetConnect|Initialize|Shutdown|Platform_Create|Platform_Release|ProductUserId|ByteArray|Tick|SetNetworkStatus", n):
        print(f"  ord={o} rva={a:#x} {n}")
print("--- all EOS_* count ---")
eos = [n for _,n,_ in names if n and n.startswith("EOS_")]
print(len(eos))
