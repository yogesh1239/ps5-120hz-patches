# The Order: 1886 at 1440p or 4K, 16:9, up to 60 FPS with VRR, on a PS5 Pro, firmware 14.00

US version CUSA00785 with update 1.02. **See "State 2026-12-25" below.**

Turn on only one entry (plus `Disable motion blur`):

| Entry | Switch number | Use |
|-|-|-|
| 1440p 16:9 (PS4 Pro mode, 60fps) | `a044c671` | normal play, VRR |
| 1440p 16:9 (PS4 Pro mode) | `aa3a16f8` | Chapters 6 and 9 |
| Native 4K (PS4 Pro mode, 60fps) | `d753e8d4` | black bars, not run |
| Native 4K (PS4 Pro mode) | `6378fc73` | Chapters 6 and 9 |
| 60 FPS Unlock | `dd73cb08` | frame rate only |

- The author of the 60 FPS unlock reports that the game gets stuck in quick button scenes in Chapters 6 and 9. The 4K 60 entry holds the same change (`0x8507c4`).
- Switches apply only when the game starts.
- The package is one file with game and update 1.02 together, see `tools/ps4-pkg-builder/README.md`.

Sources: illusion (60 FPS Unlock), gasb07 (4K, NeoEnabler).

## Why 4K crashes on 14.00

Our kstuff (no-TF) does not turn off random memory placement (`aslr_fix`, see FORK_STATUS.md of kstuff-ng). The 4K entries were made on a console where it is off. `60 FPS Unlock` and `Disable motion blur` hold no fixed address.

- Crash 2026-12-24 19:37 UTC: write to `0x1b0fe78`, from `0x19b9ed4` (program loaded at `0x190f0000`, not `0x400000`).
- Done in `CUSA00785.xml` (by `fix_fixed_addresses.py`): program addresses in `0x19b9ed0`, `0x19ba1f1`, `0x19bb969` are now relative. Only checked on the PC.
- Done by `build_4k.py`: the two memory requests (`0x698d45`, `0x698f3d`) now pass a preferred address: pool `0x344e00000`, next area directly behind it. All fixed numbers of the mod moved by the same `0x100000000`, also the one inside the small shader (`s8/s9`).
- 16:9 entries: height 1600 -> 2160, picture block +0xef00000, pool `0x59e00000`. The scaled limits of the work area (`0x3f00000`, `0x48c0000`, `0x5500000`) and the picture address (pool + `0x2f3d0000`, measured) are calculated.
- If the game ignores the preferred address, it crashes or shows wrong pictures: read `0x1ab2538`, it must be `0x344e00000`.

## State 2026-12-25

`CUSA00785.xml` is on the PS5 (same as `CUSA00785-on-ps5.xml`). On: `1440p 16:9 (PS4 Pro mode, 60fps)` (`a044c671`) and `Disable motion blur` (`9902e44c`). For Chapters 6 and 9: `1440p 16:9 (PS4 Pro mode)` (`aa3a16f8`).

`Native 4K 16:9 (PS4 Pro mode, 60fps)` (`3f6b0c2c`) runs without a crash, but clearly below 60 FPS (user). Picture not confirmed. 1440p uses its memory layout; `picture_size.c` runs the game's own size calculation on the PC and gives the author's 4K numbers.

The 16:9 60fps entries have `NeoRequires="pro,8gib,120hz"`: 120 Hz output and VRR. The game measures its own frame time and has its own limit near 60 FPS (`0xc35b9c`: interval x 16666 us minus 2 ms), so it does not run up to 120. First start with 120 Hz crashed after 2 seconds (20:12 UTC): the 4K author's helper at `0x19bbf00` called `sceVideoOutRegisterBuffers` with the stack off by 8 bytes, and Patch Manager's 120 Hz hook there needs 16-byte alignment. Fixed in `build_4k.py`. **1440p 16:9 with VRR works (user, 2026-12-25).** FPS not measured yet.

History:
Build order: original -> `fix_fixed_addresses.py` -> small entries -> `build_4k.py`. Check: `test_patch.py <eboot.bin>`.

## Timing above 30 FPS (checked 2026-12-25 on the PC only)

- Clock `0x90eab0` (program offset) measures real time: 100 % at 30 to 60. One physics step per picture, uses real time, needs no fix. Holding a button counts time.
- Button-mash scenes: a press counts time x 30, so half at 60. `Button-mash fix for high FPS (test)` (`448ae683`): `0xb106db` 4d -> 3d, from the DivinusX PC port. Better than 76 -> eb at `0xb106e7`.
- Not solved for sure: Chapter 6 burning shelf (a PC player failed with this fix at 60, passed at 30). Prologue lift: camera and models go wrong at 60, 30 helps.
- Not checked: camera, AI, aim, character movement, scene scripts.

## Package

The update uses the folder name `PS4`, the game `ps4`. Two separate folders made the game quit at the start. `make_gp4.py` now joins them.

## 16:9 full screen (1080p works, 900p not tested)

- `16:9 full screen, 1080p` (`c3a80927`): aspect ratio by illusion plus our 1.35 times larger picture memory. On.
- `16:9 full screen, 900p` (`abfa329d`): illusion's two entries in one. The way back if 1080p shows picture errors.

## Real memory layout (read from the running game, 60 FPS Unlock, base mode)

Areas `0x211600000`, `0x212e00000`, pool `0x245800000`, next `0x26e600000`: directly after each other, 0xa00000 higher than on the 4K author's console.
