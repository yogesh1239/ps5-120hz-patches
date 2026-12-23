# Scarlet Nexus — 120 fps (PS5)

**Tested as an installed PS5 package.** Frame rates were not measured.

Scarlet Nexus normally uses 60 Hz for frame timing. This patch asks the display for 120 Hz and changes the timing only when the switch succeeds.

## Requirements

- Your own dump of **PPSA02174 v01.008.000**. The script checks the entire `eboot.bin` and `sce_sys/param.json`. A different dump of the same version may fail these checks.
- A jailbroken PS5 that can already run your dump.
- A 120 Hz screen with **Settings > Screen and Video > Video Output > 120 Hz Output** enabled on the console.
- Python 3 with `keystone-engine`. Tested with Python 3.13.
- About 55 GB of free space for a game copy and the finished package. Allow extra space for temporary files.

## Tested

The installed package worked on PS5. The console model and firmware were not recorded for this test. The 60 Hz fallback was tested in an emulator.

## Use

1. Run these commands from this folder. Use a new output folder outside your game folder. The original files are only read.

   ```
   python -m pip install keystone-engine
   python patch.py "<game folder>" patched
   ```

2. Copy the game folder. Replace `eboot.bin` and `sce_sys/param.json` in the **copy** with the files from `patched`.
3. Build a package from the copy. The tested package used [PS5 Dump Forge](https://github.com/quer3q/ps5-dump-forge) 0.7.1. Substitute the downloaded command-line program's filename for `ps5-dump-forge-cli`.

   ```
   ps5-dump-forge-cli convert "<copy of game folder>" --to pkg --kraken fast --full-verify -o scarlet-nexus-120fps.pkg
   ```

4. Back up your saves before installing the package. To revert, reinstall the original game.

## What to expect

- A 120 Hz signal lets the game present up to 120 frames per second. Actual frame rates depend on the scene and any other limits the game applies.
- A 60 fps timing request becomes 120 fps when the display switch succeeds. A 30 fps request stays at 30.
- Resolution and anti-aliasing settings stay unchanged.

## What changes

Addresses are offsets into the code segment of `eboot.bin`.

| Address | Change |
|-|-|
| `0x1601425` | Check display support and request 120 Hz after opening the main video output |
| `0x1EE3A30` | Share the existing frame rate calculation and use the freed space for the display request and timing helpers |
| `0x188D44D`, `0x188D4A1` | Use the selected refresh rate when reporting the target frame rate |
| `0x1EE39BD`, `0x1EE3AD8`, `0x1EE3B1F`, `0x1EE3B51`, `0x1EE3BAF` | Use the selected refresh rate to check frame rates and calculate how many refreshes each frame lasts |
| Executable headers and import tables | Add the three video functions and reserve space for their addresses and the display mode flag |
| `param.json` | Change `attribute3` from 16 to 80 to declare high frame rate support |

See [patch.py](patch.py) for the exact changes.

## Test

[The test](test_patch.py) checks the executable tables and runs the changed code in an emulator with simulated display responses. The last argument checks the files created in step 1.

```
python -m pip install unicorn
python test_patch.py "<game folder>" patched
```
