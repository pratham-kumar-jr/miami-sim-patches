#!/usr/bin/env python3
"""Change the button combo of VI-Patch's "First person" patch for GTA VI (PS5).

The patch's code compares a 32-bit button field against a mask in five
instructions:

    and ecx, MASK                 81 e1 <imm32>   (twice)
    cmp ecx, MASK                 81 f9 <imm32>   (twice)
    or  dword [rip+disp32], MASK  81 0d <disp32> <imm32>

This script finds those five instructions in the patch's code, checks that they
all use the same mask, and writes the new mask in their place. Nothing else in
the file changes. The instructions keep their length, so every jump stays valid.

Usage:
    python3 set_combo.py PPSA38500.xml L3+X
    python3 set_combo.py PPSA38500.xml L3+X -o PPSA38500-new.xml
    python3 set_combo.py PPSA38500.xml --show
"""

import argparse
import re
import sys

# The game's (RAGE engine) button bits. Triangle + Circle = 0x30 and
# R3 + D-pad Right = 0x2400 have been confirmed in game.
BUTTONS = {
    "L2": 0x0001, "R2": 0x0002, "L1": 0x0004, "R1": 0x0008,
    "TRIANGLE": 0x0010, "CIRCLE": 0x0020, "CROSS": 0x0040, "SQUARE": 0x0080,
    "TOUCHPAD": 0x0100, "L3": 0x0200, "R3": 0x0400, "OPTIONS": 0x0800,
    "UP": 0x1000, "RIGHT": 0x2000, "DOWN": 0x4000, "LEFT": 0x8000,
}
ALIASES = {
    "X": "CROSS", "O": "CIRCLE", "TRI": "TRIANGLE", "SQ": "SQUARE", "PAD": "TOUCHPAD",
    "START": "OPTIONS", "DPAD_UP": "UP", "DPAD_RIGHT": "RIGHT", "DPAD_DOWN": "DOWN",
    "DPAD_LEFT": "LEFT", "D-PAD UP": "UP", "D-PAD RIGHT": "RIGHT", "D-PAD DOWN": "DOWN",
    "D-PAD LEFT": "LEFT",
}
DISPLAY = {"CROSS": "X", "CIRCLE": "Circle", "TRIANGLE": "Triangle", "SQUARE": "Square",
           "TOUCHPAD": "Touchpad", "OPTIONS": "Options", "UP": "D-pad Up",
           "RIGHT": "D-pad Right", "DOWN": "D-pad Down", "LEFT": "D-pad Left"}

META_RE = re.compile(r'<Metadata\b[^>]*\bName="(First person[^"]*)"[^>]*>.*?</Metadata>', re.S | re.I)
VALUE_RE = re.compile(r'Value="([0-9a-fA-F]+)"')


def parse_combo(text):
    mask, count = 0, 0
    for part in re.split(r"\s*\+\s*", text.strip()):
        key = part.upper()
        key = ALIASES.get(key, key)
        if key not in BUTTONS:
            sys.exit(f"Unknown button '{part}'. Use: " + ", ".join(ORDER) + " (X and O also work)")
        if BUTTONS[key] & mask:
            sys.exit(f"Button '{part}' is listed twice.")
        mask |= BUTTONS[key]
        count += 1
    if count < 2:
        sys.exit("Use at least two buttons, or a normal press of that button would switch the view.")
    return mask, describe(mask)


ORDER = ["L1", "R1", "L2", "R2", "L3", "R3", "TRIANGLE", "CIRCLE", "CROSS", "SQUARE",
         "UP", "RIGHT", "DOWN", "LEFT", "TOUCHPAD", "OPTIONS"]


def describe(mask):
    return " + ".join(DISPLAY.get(n, n) for n in ORDER if mask & BUTTONS[n]) or "none"


def find_mask_sites(code):
    """Return (offsets of the imm32 fields, mask) for the five compare instructions."""
    sites = []
    for op in (b"\x81\xe1", b"\x81\xf9"):            # and ecx, imm32 / cmp ecx, imm32
        i = code.find(op)
        while i != -1:
            sites.append(i + 2)
            i = code.find(op, i + 1)
    i = code.find(b"\x81\x0d")                        # or dword [rip+disp32], imm32
    while i != -1:
        sites.append(i + 6)
        i = code.find(b"\x81\x0d", i + 1)
    if len(sites) != 5:
        return None, None
    masks = {int.from_bytes(code[s:s + 4], "little") for s in sites}
    if len(masks) != 1:
        return None, None
    return sites, masks.pop()


def main():
    ap = argparse.ArgumentParser(description="Change the button combo of VI-Patch's First person patch.")
    ap.add_argument("xml", help="VI-Patch's PPSA38500.xml")
    ap.add_argument("combo", nargs="?", help='new combo, e.g. "L3+X" or "R3+UP"')
    ap.add_argument("-o", "--output", help="write here instead of changing the file in place")
    ap.add_argument("--show", action="store_true", help="only print the current combo")
    args = ap.parse_args()

    with open(args.xml, encoding="utf-8", newline="") as f:
        text = f.read()

    metas = list(META_RE.finditer(text))
    if not metas:
        sys.exit('No patch named "First person..." found in this file.')

    found = []
    for m in metas:
        block = m.group(0)
        for v in VALUE_RE.finditer(block):
            code = bytes.fromhex(v.group(1))
            sites, mask = find_mask_sites(code)
            if sites:
                found.append((m, v, code, sites, mask))
    if not found:
        sys.exit("Found the First person patch, but not the button check this script knows. "
                 "Your VI-Patch version may be different; the file was not changed.")

    if args.show or not args.combo:
        for m, _, _, _, mask in found:
            print(f'{m.group(1)}: {describe(mask)} (mask 0x{mask:x})')
        return

    new_mask, label = parse_combo(args.combo)
    out = text
    # Edit from the end so earlier offsets stay valid.
    for m, v, code, sites, old_mask in sorted(found, key=lambda t: t[0].start() + t[1].start(), reverse=True):
        patched = bytearray(code)
        for s in sites:
            patched[s:s + 4] = new_mask.to_bytes(4, "little")
        new_hex = patched.hex()
        if v.group(1).isupper():
            new_hex = new_hex.upper()
        block = m.group(0)
        new_block = block[:v.start(1)] + new_hex + block[v.end(1):]
        new_block = new_block.replace(f'Name="{m.group(1)}"', f'Name="First person ({label})"', 1)
        new_block = re.sub(r'Note="[^"]*"',
                           f'Note="Press {label} to switch between first and third person on foot."',
                           new_block, count=1)
        out = out[:m.start()] + new_block + out[m.end():]
        print(f"{m.group(1)}: {describe(old_mask)} (0x{old_mask:x}) -> {label} (0x{new_mask:x})")

    with open(args.output or args.xml, "w", encoding="utf-8", newline="") as f:
        f.write(out)
    print(f"Wrote {args.output or args.xml}")


if __name__ == "__main__":
    main()
