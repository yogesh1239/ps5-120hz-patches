# Silent Hill f: 120 fps (PS5)

**Tested on a PS5 Pro, firmware 14.00.**

Silent Hill f already contains Unreal Engine's 120 Hz support, switched off. This patch switches it on. It adds no code and changes 18 bytes of the game program, plus one setting.

## Requirements

- Your own dump of **PPSA21159 v01.003.000**, with a fake-signed `eboot.bin` (the usual form for a jailbroken console). The script rejects an `eboot.bin` whose code differs from that version's, including an already patched one.
- A jailbroken PS5 on system software 12.20 or newer. Made for the **PS5 Pro**.
- A screen with 120 Hz, and **Settings > Screen and Video > Video Output > 120 Hz Output** on.
- Python 3.6 or newer.
- About 110 GB of free disk space for the copy of the game and the package.

## Tested

PS5 Pro on firmware 14.00, installed as a package: works. Frame rates were not measured. The base PS5 has not been tried.

## Use

1. In this folder, make the patched files. Your dump is only read, and `patched` must not exist yet.

   ```
   python patch.py "<game folder>" patched
   ```

2. Copy your game folder, and put `patched/eboot.bin` and `patched/sce_sys/param.json` over the files in the **copy**.
3. Build a package from the copy and install it. The tested package was made with [PS5 Dump Forge](https://github.com/quer3q/ps5-dump-forge) 0.7.1. Download its command-line program; the file name includes the version and system, so type it in place of `ps5-dump-forge-cli`:

   ```
   ps5-dump-forge-cli convert "<copy of game folder>" --to pkg -o silent-hill-f-120fps.pkg
   ```

   Installing it needs kstuff, fpkg-enable and ppr-patch.

No extra 120 Hz payload is needed: the game asks for 120 Hz itself.

To go back, install the game without the patch.

## Lower automatic resolution (optional, no repackaging)

`PPSA21159.xml`, version 0.1. Started on the PS5 Pro (14.00) with the switch on, 2026-12-29: about 50 seconds, no crash, looked fine. Frame rate with this file not measured, long play not checked. Also tested on the PC with the game's own function (`build_xml.py`). For the installed 120 fps version.

The game draws at 40 to 100 % of 2560x1440 and aims at 16.7 ms per picture with a 10 % margin, about 67 fps. With this entry it aims at 11.1 ms, about 100 fps. The picture gets softer in heavy scenes.

1. Put `PPSA21159.xml` in `/data/user/patches/xml_prospero/` on the PS5.
2. Switch on **Lower automatic resolution** in Patch Manager and restart the game.

Measured on 2026-12-29 (PS5 Pro, 14.00, 30 s each) by changing the setting in the running game: 72.5 fps before, 100.6 fps after. The scenes may differ.

- The game writes `r.DynamicRes.FrameTimeBudget` itself: 16.7 in normal play, 41.7 in some scenes (probably cutscenes). So a change of the setting is lost; the patch changes the value where it is used (`0x28ddd90`, 74 bytes): below 20 ms it becomes 2/3, else it stays.
- `r.DynamicRes.OverBudgetGPUHeadRoomPercentage` (0 in this game) no longer has an effect.
- Build and test: `python3 -I build_xml.py mem.bin`, with `mem.bin`, the main program read from the running game's memory (the tool is not in this repository).

## What to expect

- **The patch leaves resolution settings alone.** The game's own dynamic resolution still decides the picture, and heavy scenes can run well below 120 fps. VRR helps if your screen has it.
- Without a 120 Hz screen the game should stay at 60 (checked in the emulator, not on a console).
- Cutscenes that set their own frame limit may run at 30 or 60 fps.
- A TV reporting 120 Hz does not mean the game renders 120 frames per second.
- On a base PS5, expect the 30 fps quality mode to become unlocked too (from reading the code, not tried).

## What changes

Addresses are offsets into the code segment of `eboot.bin`.

| Address | Change |
|-|-|
| `0x490AB64` | Run the game's own "can the screen do 120 Hz" switch even though `bEnableHFR` is not set in its config |
| `0x115AF` | Report 120 as the highest frame rate once the screen passed that check |
| `0x42E85BB` | Ask for 120 fps where the graphics profile asks for 60 |
| `0x297782C` | Ignore the frame-rate limit in saved user settings |
| `param.json` | Add value 64 to the flags in `attribute3`, which marks the game as 120 Hz capable |

The exact bytes are in [`patch.py`](patch.py).

## Test

`test_patch.py` runs the changed parts of the game's own code in a CPU emulator, with stand-ins for the screen and settings. The emulator skips vector instructions, so the saved-limit change is only checked by decoding it.

```
pip install unicorn capstone
python test_patch.py "<game folder>"
```
