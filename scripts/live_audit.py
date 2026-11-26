"""READ-ONLY live audit: snapshot the loaded DBXV2.exe image of a running process via ReadProcessMemory
(OpenProcess with PROCESS_QUERY_INFORMATION | PROCESS_VM_READ only; no write/operation rights requested),
then run the same AOB/assert audit against live RVAs. Usage: python live_audit.py <pid> <table.CT> [id ...]"""
import sys, ctypes, ctypes.wintypes as W, json
sys.path.insert(0, r"C:\Users\DAngelo\Documents\ChatGPT\xenoverse\HyperQwen-DLC-Port\output\claude-coordination-20261125\opus-implementation")
from ctlib import *

k32 = ctypes.WinDLL("kernel32", use_last_error=True); psapi = ctypes.WinDLL("psapi", use_last_error=True)
PROCESS_QUERY_INFORMATION, PROCESS_VM_READ = 0x400, 0x10
k32.OpenProcess.restype = W.HANDLE
k32.ReadProcessMemory.argtypes = [W.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
class MODULEINFO(ctypes.Structure):
    _fields_ = [("base", ctypes.c_void_p), ("size", W.DWORD), ("entry", ctypes.c_void_p)]

def snapshot(pid):
    h = k32.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pid)
    if not h: raise OSError(ctypes.get_last_error())
    mods = (ctypes.c_void_p * 1024)(); need = W.DWORD()
    assert psapi.EnumProcessModulesEx(h, mods, ctypes.sizeof(mods), ctypes.byref(need), 3)
    base = None
    for m in mods[: need.value // 8]:
        name = ctypes.create_unicode_buffer(520)
        psapi.GetModuleFileNameExW(h, ctypes.c_void_p(m), name, 520)
        if name.value.lower().endswith("\\dbxv2.exe"):
            mi = MODULEINFO(); psapi.GetModuleInformation(h, ctypes.c_void_p(m), ctypes.byref(mi), ctypes.sizeof(mi))
            base, size, path = mi.base, mi.size, name.value; break
    assert base, "DBXV2.exe module not found"
    buf = bytearray(size); unread = 0
    page = 0x1000; chunk = (ctypes.c_char * page)(); got = ctypes.c_size_t()
    for off in range(0, size, page):
        if k32.ReadProcessMemory(h, ctypes.c_void_p(base + off), chunk, page, ctypes.byref(got)) and got.value == page:
            buf[off:off+page] = chunk.raw
        else:
            unread += 1
    k32.CloseHandle(h)
    return bytes(buf), base, size, path, unread

class LivePE:
    def __init__(self, img): self.d = img
    def rva2off(self, rva):
        if not 0 <= rva < len(self.d): raise ValueError(hex(rva))
        return rva
    def off2rva(self, off): return off
    def read_rva(self, rva, n): return self.d[rva:rva+n]

if __name__ == "__main__":
    pid = int(sys.argv[1]); table = Path(sys.argv[2]); ids = [int(x) for x in sys.argv[3:]] or None
    img, base, size, path, unread = snapshot(pid)
    import audit_table as AT
    AT.EXEB = img; AT.PEO = LivePE(img); AT._cache.clear()
    data = table.read_bytes()
    out = AT.audit(data, ids); tot, bad = AT.summarize(out)
    res = {"pid": pid, "module_path": path, "module_base": hex(base), "module_size": size,
           "unreadable_pages": unread, "table": table.name, "table_sha256": sha(data), "totals": tot,
           "bad": [list(map(str, b)) for b in bad], "access": "PROCESS_QUERY_INFORMATION|PROCESS_VM_READ (read-only)"}
    if ids: res["rows"] = {i: [list(map(str, r)) for r in out.get(i, [])] for i in ids}
    print(json.dumps(res, indent=1))
