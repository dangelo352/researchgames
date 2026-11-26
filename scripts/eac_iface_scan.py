import sys, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"C:\Users\DAngelo\Documents\ChatGPT\xenoverse\HyperQwen-DLC-Port\output\claude-coordination-20261125\opus-implementation")
import live_audit
pid = int(sys.argv[1])
img, base, size, path, unread = live_audit.snapshot(pid)
print(f"# live base={base:#x} size={size:#x} unread={unread}", file=sys.stderr)

patterns = {
    "EasyAntiCheat": re.compile(rb"EasyAntiCheat[\x00-\x7e]{0,80}"),
    "EAC_": re.compile(rb"EAC_[\x20-\x7e]{2,60}"),
    "anticheat_ci": re.compile(rb"anti[_]?cheat", re.IGNORECASE),
    "pipe": re.compile(rb"\\\\\.pipe[\x20-\x7e]{0,80}"),
    "eac_driver": re.compile(rb"EAC[-_]?DRIVER[\x00-\x7e]{0,60}", re.IGNORECASE),
    "easyanti": re.compile(rb"easyanti[\x00-\x7e]{0,80}", re.IGNORECASE),
}
# Also utf16 variants
def scan(buf, pat, label):
    hits = {}
    for m in pat.finditer(buf):
        s = m.group()
        # truncate at first null
        n = s.find(b"\x00")
        if n >= 0: s = s[:n]
        key = s.decode("utf-8","replace")
        hits.setdefault(key, []).append(m.start())
    return hits

print("=== ASCII/UTF8 matches ===")
found_any = False
for label, pat in patterns.items():
    hits = scan(img, pat, label)
    for s, offs in sorted(hits.items()):
        print(f"  [{label}] @ {[hex(o) for o in offs[:6]]}: {s[:120]!r}")
        found_any = True
print()
print("=== UTF-16LE matches ===")
u = img.decode("utf-16-le", errors="ignore")
ufound = False
for label, pat in patterns.items():
    # apply to utf16 by encoding pattern ascii form and matching on utf16 text
    for m in re.finditer(r"[\x20-\x7e]{4,120}", u):
        t = m.group()
        if label == "EasyAntiCheat" and "EasyAntiCheat" in t:
            print(f"  [utf16 EasyAntiCheat] off~{m.start()*2:#x}: {t[:120]!r}"); ufound=True
        elif label == "EAC_" and re.search(r"EAC_", t):
            print(f"  [utf16 EAC_] off~{m.start()*2:#x}: {t[:120]!r}"); ufound=True
        elif label == "pipe" and r"\pipe" in t.replace("\x5c\x00","\\"):
            pass
if not ufound: print("  (none)")
