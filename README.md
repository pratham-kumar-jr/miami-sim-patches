# miami-sim-patches

Small patches and tools for **Grand Theft Auto VI** (game version **01.002.001**) on a jailbroken PS5, for use with
[PS Patch System](https://github.com/illusionyy/ps-patch-system) and [VI-Patch](https://github.com/ZiZc3/VI-Patch)'s XML.

| | What |
|---|---|
| [`set_combo.py`](#first-person-combo-set_combopy) | change the button combo of VI-Patch's **First person** patch |
| [`patches/time-buttons/`](#time-buttons-patch) | **Time buttons**: L3 + D-pad Right / Left moves the clock +2 h / −2 h |
| [`merge_xml.py`](#merge_xmlpy) | add patch files to your own `PPSA38500.xml`, with an overlap check |

> This repo does **not** contain VI-Patch, other people's patches or any game file. Download `PPSA38500.xml` from
> [VI-Patch's releases](https://github.com/ZiZc3/VI-Patch/releases) yourself.

## First person combo (`set_combo.py`)

VI-Patch's First person patch switches between first and third person with **R3 + D-pad Right**.
This small script rewrites that combo in your own copy of VI-Patch's `PPSA38500.xml`, for example to
**L3 + X**, and changes nothing else in the file.

### Requirements

- Python 3 (comes with macOS and most Linux; on Windows install it from python.org). No extra packages.
- VI-Patch's `PPSA38500.xml` (tested with **VI-Patch v1.5**, game version **01.002.001**)
- [PS Patch System](https://github.com/illusionyy/ps-patch-system) on the PS5 to load the XML

### Usage

```sh
python3 set_combo.py PPSA38500.xml --show                    # print the current combo
python3 set_combo.py PPSA38500.xml L3+X                      # change it in place
python3 set_combo.py PPSA38500.xml R3+UP -o PPSA38500-new.xml  # write a new file instead
```

The patch is renamed to `First person (<combo>)` so you can see the combo in PS Patch System.
Then copy the file to `/data/user/patches/xml_prospero/PPSA38500.xml` on the PS5, turn on
**First person** in PS Patch System and restart the game.

#### Button names

| Name | Button | Name | Button |
|---|---|---|---|
| `L1` `R1` | bumpers | `UP` `RIGHT` `DOWN` `LEFT` | D-pad |
| `L2` `R2` | triggers | `TOUCHPAD` | touchpad click |
| `L3` `R3` | stick clicks | `OPTIONS` | Options |
| `TRIANGLE` `CIRCLE` `CROSS` `SQUARE` | face buttons (`X` = Cross, `O` = Circle) | | |

Use two buttons (or more). Pick a combo the game doesn't already use: for example **L3 + R3** is Focus,
and VI-Patch's **No clothing** patch uses **D-pad Down + R3**.

### How it works

The game keeps the pressed buttons as bits in a 32-bit field (the RAGE engine order):

| Bit | Button | Bit | Button |
|---|---|---|---|
| `0x0001` | L2 | `0x0100` | Touchpad |
| `0x0002` | R2 | `0x0200` | L3 |
| `0x0004` | L1 | `0x0400` | R3 |
| `0x0008` | R1 | `0x0800` | Options |
| `0x0010` | Triangle | `0x1000` | D-pad Up |
| `0x0020` | Circle | `0x2000` | D-pad Right |
| `0x0040` | Cross (X) | `0x4000` | D-pad Down |
| `0x0080` | Square | `0x8000` | D-pad Left |

A combo is the sum of its bits: R3 + D-pad Right = `0x400 + 0x2000 = 0x2400`, L3 + X = `0x200 + 0x40 = 0x240`.

The First person patch's code (at `0x093692e0`) checks the combo like this:

```asm
mov  ecx, [this frame's buttons]
and  ecx, 0x2400      ; 81 e1 00 24 00 00
cmp  ecx, 0x2400      ; 81 f9 00 24 00 00   all combo buttons held now?
jne  skip
mov  ecx, [last frame's buttons]
and  ecx, 0x2400
cmp  ecx, 0x2400      ;                     ...but not last frame? (a new press)
je   skip
or   [last frame's buttons], 0x2400         ; 81 0d <disp32> 00 24 00 00
; switch the camera mode
```

The script finds these five instructions, checks they all use the same mask, and writes the new mask
into their 4-byte value. The instructions keep their length, so every jump stays valid. If it can't find
exactly that pattern, it stops and leaves the file alone.

#### Changing it by hand

In the `Value` of the line at `Address="0x093692e0"`, replace the mask's 4 bytes (little-endian) in all
five places. For example, for R3 + D-pad Right → L3 + X, replace `00240000` with `40020000` five times.

### Status

- The bit order is confirmed in game: **Triangle + Circle** (`0x30`) and VI-Patch's
  **R3 + D-pad Right** (`0x2400`) both work.
- Other combos use the same check with a different mask, but each new combo hasn't been tried in game.
  If one doesn't react, open an issue with the combo you used.
- Made for game version **01.002.001** only. A game update will move the code.
- Play offline while using game patches.

## Time buttons patch

[`patches/time-buttons/PPSA38500.xml`](patches/time-buttons/PPSA38500.xml) adds one entry:
**Time buttons (L3 + D-pad Right/Left)**.

- Hold **L3** and press **D-pad Right**: the clock goes **+2 hours**. **L3 + D-pad Left**: **−2 hours**.
- It counts from the last hour these buttons set (the first press counts from 12:00, so 14:00 or 10:00). Time
  keeps running afterwards.
- Tested on the console: works (game version 01.002.001).
- **v1.2** moved the code to `0x0936a270` so that [LPZ Framegen](https://github.com/Lilpez/LPZ-Framegen) can start
  (it needs `0x0936a600`–`0x0936c000` to itself). The code is the same; the new address is built from the same source.

Add it to your XML with [`merge_xml.py`](#merge_xmlpy):

```sh
python3 merge_xml.py PPSA38500.xml patches/time-buttons/PPSA38500.xml
```

How it is made: [`timebtn.s`](patches/time-buttons/timebtn.s) is the code (a cave at `0x0936a270`, in zero padding at
the end of the game's code, hooked from the
per-frame site `0x0191bf2c`, calling the game's own set-clock function at `0x0577afd0`, which VI-Patch's payload uses
for its Time of Day menu). `python3 patches/time-buttons/build.py` assembles it with clang and prints the two XML
lines; they match the XML in that folder byte for byte.

Don't use it with:
- **VI-Patch's payload** (`vi-patch.elf`): the payload hooks the same per-frame site `0x0191bf2c` for its Weather /
  Time of Day menu (which does the same job), its FOV code uses `0x0936a270`, and its Custom radio uses L3 + D-pad
  Right / Left for next / previous song. VI-Patch's XML in PS Patch System is fine.
- Another patch that uses `0x0936a270`–`0x0936a33d` or `0x0191bf2c`–`0x0191bf31`. `merge_xml.py` tells you.

Works with LPZ Framegen v1.3.1 from v1.2 of this patch (before that, LPZ refused to start:
[VI-Patch #115](https://github.com/ZiZc3/VI-Patch/issues/115)).

## `merge_xml.py`

Adds the entries of other PS Patch System XML files to your own `PPSA38500.xml`. Before adding an entry it checks that
the bytes it writes don't overlap any entry already in your file, since two patches writing the same bytes usually
crash the game. Entries whose name is already there are skipped. If anything is wrong, nothing is written.

```sh
python3 merge_xml.py PPSA38500.xml --list                              # entries and the bytes each one writes
python3 merge_xml.py PPSA38500.xml patches/time-buttons/PPSA38500.xml  # in place (old file kept as .bak)
python3 merge_xml.py PPSA38500.xml a.xml b.xml -o PPSA38500-new.xml     # several files, new output file
```

It works with other people's patch files too, for example EizoVoid's
[Mission AutoSaves with Cheats](https://github.com/Eizovoid/gta-vi-ps5-patches) (keeps autosaves working after you
enter a cheat): download its `PPSA38500.xml` for your game version and merge it the same way.

## Credits

- [ZiZc3/VI-Patch](https://github.com/ZiZc3/VI-Patch): the First person patch and the other patches, and the set-clock call
  used by the Time buttons
- [illusionyy/ps-patch-system](https://github.com/illusionyy/ps-patch-system): the patch loader

## License

The scripts, the Time buttons patch and this guide are [MIT](LICENSE). VI-Patch, its XML and other people's patches
belong to their authors.
