# miami-sim-patches

Change the button combo of the **First person** patch in
[VI-Patch](https://github.com/ZiZc3/VI-Patch) for **Grand Theft Auto VI** on a jailbroken PS5.

VI-Patch's First person patch switches between first and third person with **R3 + D-pad Right**.
This small script rewrites that combo in your own copy of VI-Patch's `PPSA38500.xml`, for example to
**L3 + X**, and changes nothing else in the file.

> This repo does **not** contain VI-Patch or any game file. Download `PPSA38500.xml` from
> [VI-Patch's releases](https://github.com/ZiZc3/VI-Patch/releases) yourself.

## Requirements

- Python 3 (comes with macOS and most Linux; on Windows install it from python.org). No extra packages.
- VI-Patch's `PPSA38500.xml` (tested with **VI-Patch v1.5**, game version **01.002.001**)
- [PS Patch System](https://github.com/illusionyy/ps-patch-system) on the PS5 to load the XML

## Usage

```sh
python3 set_combo.py PPSA38500.xml --show                    # print the current combo
python3 set_combo.py PPSA38500.xml L3+X                      # change it in place
python3 set_combo.py PPSA38500.xml R3+UP -o PPSA38500-new.xml  # write a new file instead
```

The patch is renamed to `First person (<combo>)` so you can see the combo in PS Patch System.
Then copy the file to `/data/user/patches/xml_prospero/PPSA38500.xml` on the PS5, turn on
**First person** in PS Patch System and restart the game.

### Button names

| Name | Button | Name | Button |
|---|---|---|---|
| `L1` `R1` | bumpers | `UP` `RIGHT` `DOWN` `LEFT` | D-pad |
| `L2` `R2` | triggers | `TOUCHPAD` | touchpad click |
| `L3` `R3` | stick clicks | `OPTIONS` | Options |
| `TRIANGLE` `CIRCLE` `CROSS` `SQUARE` | face buttons (`X` = Cross, `O` = Circle) | | |

Use two buttons (or more). Pick a combo the game doesn't already use: for example **L3 + R3** is Focus,
and VI-Patch's **No clothing** patch uses **D-pad Down + R3**.

## How it works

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

### Changing it by hand

In the `Value` of the line at `Address="0x093692e0"`, replace the mask's 4 bytes (little-endian) in all
five places. For example, for R3 + D-pad Right → L3 + X, replace `00240000` with `40020000` five times.

## Status

- The bit order is confirmed in game: **Triangle + Circle** (`0x30`) and VI-Patch's
  **R3 + D-pad Right** (`0x2400`) both work.
- Other combos use the same check with a different mask, but each new combo hasn't been tried in game.
  If one doesn't react, open an issue with the combo you used.
- Made for game version **01.002.001** only. A game update will move the code.
- Play offline while using game patches.

## Credits

- [ZiZc3/VI-Patch](https://github.com/ZiZc3/VI-Patch): the First person patch and the other patches
- [illusionyy/ps-patch-system](https://github.com/illusionyy/ps-patch-system): the patch loader

## License

The script and this guide are [MIT](LICENSE). VI-Patch and its XML belong to their authors.
