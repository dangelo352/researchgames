import sys, struct, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"C:\Users\DAngelo\Documents\ChatGPT\xenoverse\HyperQwen-DLC-Port\output\claude-coordination-20261125\opus-implementation")
import live_audit
pid = int(sys.argv[1])
img, base, size, path, unread = live_audit.snapshot(pid)
print(f"# live base={base:#x} size={size:#x}", file=sys.stderr)
# search ascii and utf-16le for key phrases
needles = [
    b"started without EAC",
    b"Multiplayer matches will not be possible",
    b"without EAC",
]
def find_ascii(buf, needle):
    out=[]
    i=0
    while True:
        i = buf.find(needle, i)
        if i<0: break
        out.append(i)
        i+=1
    return out
def find_utf16(buf, needle):
    n = needle.decode().encode("utf-16-le")
    out=[]
    i=0
    while True:
        i = buf.find(n, i)
        if i<0: break
        out.append(i)
        i+=1
    return out
hits=[]
for nd in needles:
    for off in find_ascii(img, nd):
        hits.append(("ascii", off, nd.decode()))
    for off in find_utf16(img, nd):
        hits.append(("utf16", off, nd.decode()))
# dedupe by (kind,off)
seen=set(); uniq=[]
for k,off,nd in hits:
    key=(k,off)
    if key in seen: continue
    seen.add(key); uniq.append((k,off,nd))
print(f"# string hits: {len(uniq)}")
for k,off,nd in sorted(uniq, key=lambda x:x[1]):
    print(f"  [{k}] off=0x{off:x} : {nd}")
# For each unique hit, find the start of the full string (walk back to a null/low byte) and get a wider context
# then find 8-byte xrefs (absolute pointers) to the string start in .text/.data
def string_start(off):
    # walk back until we hit 0x00 or a non-printable
    s=off
    while s>0:
        b = img[s-1]
        if b==0x00 or b<0x20 or b>0x7e:
            break
        s-=1
    return s
for k,off,nd in sorted(uniq, key=lambda x:x[1]):
    st = string_start(off) if k=="ascii" else off
    # read the full string for context
    if k=="ascii":
        end=st
        while end<len(img) and img[end]>=0x20 and img[end]<=0x7e:
            end+=1
        ctx = img[st:end].decode("utf-8","replace")
    else:
        # utf16: read pairs
        ctxb = bytearray()
        e=off
        while e+1<len(img) and (img[e+1]==0):
            ctxb += bytes([img[e],img[e+1]])
            e+=2
        ctx = ctxb.decode("utf-16-le","replace")
    print(f"\n  FULL [{k}] start=0x{st:x}: {ctx[:200]!r}")
    # xrefs: 8-byte pointers equal to base+st
    target = base + st
    refs=[]
    for p in range(0, len(img)-8, 8):
        if struct.unpack_from("<Q", img, p)[0] == target:
            refs.append(p)
    print(f"    -> {len(refs)} absolute xrefs at (rva): {[hex(x) for x in refs[:20]]}")
