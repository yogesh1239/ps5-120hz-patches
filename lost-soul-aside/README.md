# Lost Soul Aside: 120 fps (PS5)

**Tested on a PS5 Pro, firmware 14.00.**

Lost Soul Aside already contains Unreal Engine's 120 Hz support, switched off. This patch switches it on. It adds no code and changes 9 bytes of the game program, plus one setting.

## Requirements

- Your own dump of **PPSA26358 v01.102.000**, with a fake-signed `eboot.bin` (the usual form for a jailbroken console). The script rejects an `eboot.bin` whose code differs from that version's, including an already patched one.
- A jailbroken PS5 that can already run your dump. Made for the **PS5 Pro**.
- A screen with 120 Hz, and **Settings > Screen and Video > Video Output > 120 Hz Output** on.
- Python 3.6 or newer.
- About 180 GB of free disk space to rebuild a package. The finished package is about 73 GB.

## Tested

PS5 Pro on firmware 14.00, installed as a package: works. Frame rates were not measured. The base PS5 has not been tried.

## Use

1. In this folder, make the patched files. `<game folder>` needs `eboot.bin` and `sce_sys/param.json` from your dump. It is only read, and `patched` must not exist yet. If you only have a package, unpack it first with Dump Forge (see step 2): `ps5-dump-forge-cli convert "<your game>.pkg" --to folder -o PPSA26358`. That takes about 165 GB more.

   ```
   python patch.py "<game folder>" patched
   ```

2. Put both files into a new package. The tested package was made with [PS5 Dump Forge](https://github.com/quer3q/ps5-dump-forge) 0.7.1. Download its command-line program; the file name includes the version and system, so type it in place of `ps5-dump-forge-cli`.

   If your game is a package (the way it was tested). Keep the `-o` part: without it, your original package is replaced.

   ```
   ps5-dump-forge-cli edit "<your game>.pkg" --add patched/eboot.bin:eboot.bin --add patched/sce_sys/param.json:sce_sys/param.json --rebuild -o lost-soul-aside-120fps.pkg --kraken fast
   ```

   If your game is a folder, put the two files over the ones in a **copy** of it, then:

   ```
   ps5-dump-forge-cli convert "<copy of game folder>" --to pkg -o lost-soul-aside-120fps.pkg
   ```

3. Back up your saves, then install the package. This needs kstuff, fpkg-enable and ppr-patch.

No extra 120 Hz payload is needed: the game asks for 120 Hz itself.

To go back, install the game without the patch.

## What to expect

- Use the game's **performance mode**. The patch leaves resolution settings alone, and heavy scenes can run below 120 fps. VRR helps if your screen has it.
- Quality mode changes too: its limit goes from 30 to 60 fps, so it may feel less even (from the emulator, not tried on a console).
- Without a 120 Hz screen the game should stay at its normal limits (checked in the emulator, not on a console).
- A TV reporting 120 Hz does not mean the game renders 120 frames per second.

## What changes

Addresses are offsets into the code segment of `eboot.bin`.

| Address | Change |
|-|-|
| `0x1340476` | Run the game's own "can the screen do 120 Hz" switch even though `bEnableHFR` is not set in its config |
| `0x1340529` | Do not require the console's Performance Mode game preset for 120 Hz |
| `0xDEF0EB` | Ignore the frame-rate limit in saved user settings |
| `param.json` | Add value 64 to the flags in `attribute3`, which marks the game as 120 Hz capable |

The exact bytes are in [`patch.py`](patch.py).

## Test

`test_patch.py` runs the changed parts of the game's own code in a CPU emulator, with stand-ins for the screen and settings.

```
pip install unicorn capstone
python test_patch.py "<game folder>"
```
