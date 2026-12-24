# Granblue Fantasy: Relink: 120 fps (PS5)

**Works on a console (2026-12-24, firmware 14.00, installed package):** the user reports about 90 fps. Graphics mode, scene and long-play stability were not recorded.

The game engine already has a 120 fps limit, but the PS5 version only selects 30 or 60. This patch asks the display for 120 Hz and selects the 120 fps limit when the display accepts.

## Requirements

- Your own dump of **PPSA06955 v02.000.006**. The script checks the entire `eboot.bin` and `sce_sys/param.json`.
- A jailbroken PS5 that can already run your dump.
- A 120 Hz screen with **Settings > Screen and Video > Video Output > 120 Hz Output** enabled on the console.
- Python 3 with `keystone-engine` and `capstone`.

## Use

```
python -m pip install keystone-engine capstone unicorn
python -B patch.py "<game folder>" patched
python -B test_patch.py "<game folder>" patched
ps5-dump-forge-cli edit "<your game>.pkg" --add patched/eboot.bin:eboot.bin --add patched/sce_sys/param.json:sce_sys/param.json --rebuild -o granblue-relink-120fps.pkg --kraken fast
```

Keep the `-o` part. Back up your saves before installing. To revert, reinstall the original game.

## What to expect

- The 30 fps quality mode stays at 30. Both 60 fps modes get a limit of 120.
- The game computes its speed as frame time x 60, limited to 0.25-3, so 120 fps gives 0.5. Code that ignores this value could still run too fast; only a console test can show that.
- Resolution settings are unchanged. Heavy scenes can run below 120 fps.
- Without a 120 Hz screen the limits stay at 30 and 60 (checked in the emulator).

## What changes

Addresses are offsets into the code segment of `eboot.bin`.

| Address | Change |
|-|-|
| `0x3A5B05` | After opening the video output, check display support and request 120 Hz |
| `0x35973B` | Pick the third entry (1/120) of the game's own limit table at `0x5E3D938` when 120 Hz is on |
| `0x27FE960` | The screen object's destructor becomes a plain return; its space holds the new code |
| Import tables | Add three video functions; one lookup bucket makes room for them |
| `param.json` | Change `attribute3` from 4194324 to 4194388 (adds 64, high frame rate support) |

The PC mod [GBFRelinkFix](https://codeberg.org/Lyall/GBFRelinkFix) showed that the engine has a frame limiter and a game speed value. No code from it is used.

## Optional: lower PSSR base size (`PPSA06955.xml`)

**Not tested on a console yet.** For Illusion Patch Manager. It changes only the PSSR mode (normally 2560x1440 to 3840x2160) to draw at 1920x1080 or 1600x900. Enable one, then restart the game. `pssr_xml.py` makes and tests the file.

- `0x69C211` is changed so that the PSSR mode (2) takes the function's fallback sizes, and the fallback sizes are set to the new base and 3840x2160.
- The engine accepts 1x to 3x scaling per axis (`0x4086E3D`), so 1280x720 is the lowest possible base.
- PSSR is created for the output size only (`0x4086EC0`), reads the input size from the texture (`0x4087DF0`), and uses 32 fixed jitter samples (`0x6123D30`).
- Dynamic resolution (`0x35DA4A`) is off in the PSSR mode, so the base size stays fixed.
- Unknown: whether texture detail (mip bias) follows the base size.
