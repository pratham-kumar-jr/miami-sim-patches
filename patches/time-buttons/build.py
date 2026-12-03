#!/usr/bin/env python3
"""Assembles timebtn.s with clang, takes its .text out, checks no relocations are left, and prints the two
XML lines of the Time buttons patch (the code cave and the 6-byte hook that jumps to it).

    python3 build.py              # prints the lines; compare with PPSA38500.xml in this folder
"""
import os
import struct
import subprocess
import sys
import tempfile

here = os.path.dirname(os.path.abspath(__file__))
ORG = 0x0936A270    # code cave: zero padding at the end of the game's code, below LPZ Framegen's area (v1.2)
HOOK = 0x0191BF2C   # per-frame site, patched to `jmp ORG; nop`

src = os.path.join(here, sys.argv[1] if len(sys.argv) > 1 else "timebtn.s")
obj = os.path.join(tempfile.mkdtemp(), "timebtn.o")
subprocess.run(["clang", "--target=x86_64-unknown-linux-gnu", "-c", src, "-o", obj], check=True)
d = open(obj, "rb").read()
shoff, = struct.unpack_from("<Q", d, 0x28)
shentsize, shnum, shstrndx = struct.unpack_from("<HHH", d, 0x3A)
secs = [struct.unpack_from("<IIQQQQIIQQ", d, shoff + i * shentsize) for i in range(shnum)]
strtab = secs[shstrndx]
name = lambda s: d[strtab[4] + s[0]:d.index(b"\0", strtab[4] + s[0])].decode()
text = None
for s in secs:
    if name(s) == ".text":
        text = d[s[4]:s[4] + s[5]]
    if name(s).startswith(".rela") and s[5]:
        sys.exit(f"unresolved relocations in {name(s)}")
hook = b"\xe9" + struct.pack("<i", ORG - (HOOK + 5)) + b"\x90"
print(f'      <Line Type="bytes" Address="{ORG:#010x}" Value="{text.hex()}" />')
print(f'      <Line Type="bytes" Address="{HOOK:#010x}" Value="{hook.hex()}" />')
