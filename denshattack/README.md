# Denshattack!: unlocked frame rate (PS5)

For PPSA29952, version 01.001.000. **Works on a PS5 Pro, firmware 14.00 (2026-12-26; the NeoEnabler log said "120 Hz and VRR allowed").** The frame rate was not measured. No repackaging.

## Use

1. Turn on **120 Hz Output** in the PS5 video settings.
2. On firmware 14.00, run a NeoEnabler version that also gives PS5 games the 120 Hz permission (the package has no 120 Hz mark: `attribute3` is 4194304, without 64).
3. Put `PPSA29952.xml` in `/data/user/patches/xml_prospero/` and enable the entry in Patch Manager.
4. Restart the game.

To undo: disable the entry and restart the game.

## What it changes

The game is made with Unreal Engine, which already supports 120 Hz on PS5. Here it is switched off. Three places, 9 bytes:

| Address | Change | Effect |
|-|-|-|
| `0x3e1a496` | `je` removed | asks the screen for 120 Hz although `bEnableHFR` is not set |
| `0xeacf` | `je` removed | uses 120 Hz although `rhi.EnableConsole120Fps` is 0 |
| `0x381d3cf` | `jbe` to `jmp` | never applies `t.MaxFPS` (60 in the PS5 settings file) |

If the screen refuses 120 Hz, the game stays at 60 (vsync).

The game's own settings code (`BP_Denshattack_GameUserSettings`) sends `rhi.SyncInterval 1`, one frame per screen refresh, and sets its frame limit through `t.MaxFPS`, which is ignored now. A search of the game content (only the uncompressed part can be searched) and the settings files found nothing that sets `rhi.EnableConsole120Fps`.

Resolution: the settings file asks for 3840 x 2160 with dynamic resolution from 80 to 100 %, aimed at 16.66 ms (60 fps). That aim is not changed, so the picture stays as sharp but the frame rate may stay below 120.

## Rebuild and test

`python build.py GAME_FOLDER/eboot.bin`, then `python test_patch.py GAME_FOLDER/eboot.bin` (needs `unicorn`).
