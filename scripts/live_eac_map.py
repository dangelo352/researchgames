"""READ-ONLY: snapshot a running DBXV2.exe module; find all ff15/ff25 (call/jmp [rip+disp])
whose target is one of the real EOS-EAC IAT slots (0xf5a008..0xf5a0e8); disassemble the
enclosing function from LIVE bytes with capstone. Usage: python live_eac_map.py <pid>"""
import sys, struct, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"C:\Users\DAngelo\Documents\ChatGPT\xenoverse\HyperQwen-DLC-Port\output\claude-coordination-20261125\opus-implementation")
sys.path.insert(1, r"C:\Users\DAngelo\Documents\ChatGPT\xenoverse\HyperQwen-DLC-Port\tools\pylibs")
import live_audit
import ctypes, ctypes.wintypes as W
import capstone

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)

IB = 0x140000000
TEXT = (0x1000, 0xf585ec)

# IAT slot RVAs -> function names (from live pointer scan, exact export match)
SLOTS = {
    0xf5a008: "EOS_Connect_Logout",
    0xf5a020: "EOS_Connect_Login",
    0xf5a030: "EOS_AntiCheatClient_UnregisterPeer",
    0xf5a038: "EOS_Platform_GetAntiCheatClientInterface",
    0xf5a040: "EOS_AntiCheatClient_ReceiveMessageFromPeer",
    0xf5a048: "EOS_AntiCheatClient_RegisterPeer",
    0xf5a050: "EOS_AntiCheatClient_EndSession",
    0xf5a058: "EOS_AntiCheatClient_BeginSession",
    0xf5a060: "EOS_AntiCheatClient_RemoveNotifyClientIntegrityViolated",
    0xf5a068: "EOS_AntiCheatClient_AddNotifyClientIntegrityViolated",
    0xf5a070: "EOS_AntiCheatClient_RemoveNotifyPeerAuthStatusChanged",
    0xf5a078: "EOS_AntiCheatClient_AddNotifyPeerAuthStatusChanged",
    0xf5a080: "EOS_AntiCheatClient_RemoveNotifyPeerActionRequired",
    0xf5a088: "EOS_AntiCheatClient_AddNotifyPeerActionRequired",
    0xf5a090: "EOS_AntiCheatClient_RemoveNotifyMessageToPeer",
    0xf5a098: "EOS_AntiCheatClient_AddNotifyMessageToPeer",
    0xf5a0a0: "EOS_??63e3a0",
    0xf5a0a8: "EOS_Platform_GetConnectInterface",
    0xf5a0b0: "EOS_Platform_Tick",
    0xf5a0d8: "EOS_Connect_RemoveNotifyAuthExpiration",
    0xf5a0e0: "EOS_Connect_AddNotifyAuthExpiration",
    0xf5a0e8: "EOS_Connect_CreateUser",
}

def pdata_fns(img):
    # .pdata at rva 0x18bc000, size 0xbbee4; 12-byte RUNTIME_FUNCTION
    o = 0x18bc000; n = 0xbbee4 // 12
    fns = []
    for i in range(n):
        b, e, u = struct.unpack_from("<III", img, o + i*12)
        if b == 0: continue
        fns.append((b, e))
    fns.sort()
    return fns

def fn_of(fns, rva):
    import bisect
    begins = [b for b, _ in fns]
    i = bisect.bisect_right(begins, rva) - 1
    if i < 0: return None
    b, e = fns[i]
    if b <= rva < e: return (b, e)
    return None

def cstr(img, rva, mx=48):
    if not (0 <= rva < len(img)): return ""
    z = img.find(b"\0", rva, rva+mx)
    s = img[rva:z if z >= 0 else rva+mx]
    return s.decode("utf-8", "replace") if all(32 <= c < 127 for c in s) and len(s) >= 3 else ""

def ann(ins, img, base):
    a = ""
    for op in ins.operands:
        if op.type == capstone.x86.X86_OP_MEM and op.mem.base == capstone.x86.X86_REG_RIP:
            tgt = ins.address + ins.size + op.mem.disp
            rva = tgt - base
            a = " ; ->%s" % hex(rva)
            st = cstr(img, rva)
            if st: a += ' "%s"' % st
    return a

def main():
    pid = int(sys.argv[1])
    img, base, size, path, unread = live_audit.snapshot(pid)
    print(f"# live base={base:#x} size={size:#x}", file=sys.stderr)
    fns = pdata_fns(img)
    print(f"# pdata fns: {len(fns)}", file=sys.stderr)
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True
    text = img[TEXT[0]:TEXT[0] + TEXT[1]]
    hits = []
    for off in range(len(text) - 6):
        if text[off] == 0xFF and text[off+1] in (0x15, 0x25):
            disp = struct.unpack_from("<i", text, off+2)[0]
            rva = TEXT[0] + off
            tgt = rva + 6 + disp
            slot = tgt - IB
            if slot in SLOTS:
                hits.append((rva, slot, "call" if text[off+1] == 0x15 else "jmp"))
    # dedupe by (func, slot)
    seen = set()
    uniq = []
    for rva, slot, kind in sorted(hits):
        f = fn_of(fns, rva)
        key = (f[0] if f else rva, slot)
        if key in seen: continue
        seen.add(key)
        uniq.append((rva, slot, kind, f))
    print(f"# unique (function,slot) call sites: {len(uniq)}", file=sys.stderr)
    out = []
    for rva, slot, kind, f in uniq:
        out.append({"rva": hex(rva), "kind": kind, "target": SLOTS[slot],
                    "func": [hex(f[0]), hex(f[1])] if f else None})
    print(json.dumps(out, indent=1))

    # disassemble the live functions containing the most important sites
    want = {0xf5a058, 0xf5a068, 0xf5a078, 0xf5a088, 0xf5a038, 0xf5a048, 0xf5a050}
    done = set()
    for rva, slot, kind, f in uniq:
        if slot not in want or (f and f[0] in done): continue
        if not f: continue
        done.add(f[0])
        b, e = f
        print(f"\n{'='*95}\n### LIVE FUNC {b:#x}..{e:#x} (len {e-b:#x}) — site {rva:#x} -> {SLOTS[slot]}")
        code = img[b:e]
        for ins in md.disasm(code, base + b):
            print(' %x %-16s %-28s%s' % (ins.address - base, ins.bytes.hex(), ins.mnemonic + " " + ins.op_str, ann(ins, img, base)))

if __name__ == "__main__":
    main()
