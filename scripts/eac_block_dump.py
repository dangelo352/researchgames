import sys, struct, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"C:\Users\DAngelo\Documents\ChatGPT\xenoverse\HyperQwen-DLC-Port\output\claude-coordination-20261125\opus-implementation")
import live_audit
pid = int(sys.argv[1])
img, base, size, path, unread = live_audit.snapshot(pid)

# The delay import name table: each entry is a 16-byte DELAYIMPORT_DESCRIPTOR?
# Actually the names here are NUL-terminated ASCII in the image.
# Find all NUL-terminated ascii strings in 0x146a000..0x146a500
lo, hi = 0x146a000, 0x146a500
strings = []
i = lo
while i < hi:
    if 0x20 <= img[i] <= 0x7e:
        j = i
        while j < hi and 0x20 <= img[j] <= 0x7e:
            j += 1
        if j - i >= 3:
            strings.append((i, img[i:j].decode("ascii")))
        i = j
    else:
        i += 1
for off, s in strings:
    print(f"  @0x{off:x}: {s!r}")
print(f"total: {len(strings)}")
