#!/usr/bin/env python3
"""Adds the patches of one or more PS Patch System XML files to your own PPSA38500.xml.

    python3 merge_xml.py PPSA38500.xml patches/time-buttons/PPSA38500.xml
    python3 merge_xml.py PPSA38500.xml other.xml -o PPSA38500-new.xml
    python3 merge_xml.py PPSA38500.xml --list          # show the entries and the bytes each one writes

Before adding an entry it checks that the bytes it writes don't overlap any entry already in your file
(two patches writing the same bytes usually crash the game). An entry whose name is already there is
skipped. Nothing is written if anything goes wrong. In place, the old file is kept as <file>.bak.
"""
import argparse
import re
import shutil
import sys
import xml.etree.ElementTree as ET

FIXED = {"byte": 1, "bytes16": 2, "bytes32": 4, "bytes64": 8, "float32": 4, "float64": 8}


def size(t, v):
    t = (t or "").lower()
    if t == "bytes":
        return len(re.sub(r"\s|^0x", "", v)) // 2
    if t in FIXED:
        return FIXED[t]
    if t == "utf8":
        return len(v.encode()) + 1
    if t == "utf16":
        return len(v.encode("utf-16-le")) + 2
    return None


def entries(path):
    """[(name, [(start, end, type)], metadata_text)] in file order."""
    text = open(path, encoding="utf-8").read()
    root = ET.fromstring(text.encode("utf-8"))
    blocks = re.findall(r"[ \t]*<Metadata\b.*?</Metadata>", text, re.S)
    metas = root.findall("Metadata")
    if len(blocks) != len(metas):
        sys.exit(f"{path}: could not split it into Metadata blocks")
    out = []
    for m, b in zip(metas, blocks):
        rs = []
        for line in m.iter("Line"):
            n = size(line.get("Type"), line.get("Value") or "")
            if n is None:
                sys.exit(f"{path}: {m.get('Name')}: unknown line type {line.get('Type')!r}")
            a = int(line.get("Address"), 16)
            rs.append((a, a + n, line.get("Type")))
        out.append((m.get("Name"), rs, b))
    return text, out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", help="your PPSA38500.xml")
    ap.add_argument("patches", nargs="*", help="XML files whose entries to add")
    ap.add_argument("-o", "--out", help="write here instead of changing the target")
    ap.add_argument("--list", action="store_true", help="list the target's entries and exit")
    ap.add_argument("--force", action="store_true", help="add entries even if their bytes overlap")
    a = ap.parse_args()

    text, have = entries(a.target)
    if a.list or not a.patches:
        for name, rs, _ in have:
            print(name)
            for s, e, t in rs:
                print(f"    {s:#010x}-{e - 1:#010x}  {e - s:5d} B  {t}")
        return

    names = {n for n, _, _ in have}
    add = []
    for p in a.patches:
        _, new = entries(p)
        for name, rs, block in new:
            if name in names:
                print(f"skip   {name}  (already in {a.target})")
                continue
            clash = [(n, s2, e2) for n, rs2, _ in have + [(x[0], x[1], None) for x in add]
                     for s, e, _ in rs for s2, e2, _ in rs2 if s < e2 and s2 < e]
            if clash:
                for n, s2, e2 in clash:
                    print(f"OVERLAP {name}  with  {n}  ({s2:#010x}-{e2 - 1:#010x})")
                if not a.force:
                    sys.exit("nothing written (use --force to add it anyway)")
            print(f"add    {name}  ({sum(e - s for s, e, _ in rs)} bytes)")
            add.append((name, rs, block))
            names.add(name)

    if not add:
        print("nothing to add")
        return
    i = text.rindex("</Patch>")
    new_text = text[:i].rstrip() + "\n" + "\n".join(b.rstrip() for _, _, b in add) + "\n" + text[i:]
    ET.fromstring(new_text.encode("utf-8"))      # still valid XML?
    out = a.out or a.target
    if not a.out:
        shutil.copyfile(a.target, a.target + ".bak")
    with open(out, "w", encoding="utf-8") as f:
        f.write(new_text)
    print(f"wrote {out} ({len(have) + len(add)} entries)" + ("" if a.out else f", old file kept as {a.target}.bak"))


if __name__ == "__main__":
    main()
