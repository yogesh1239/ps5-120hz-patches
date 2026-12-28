# Yakuza Kiwami 3 & Dark Ties: unlocked frame rate (PS5)

For PPSA30223, version 01.015.000. **Firmware 14.00 only: on another firmware the game can crash.** **Experimental. Confirmed on a PS5 on 2026-12-26: 119.88 Hz output.** **No colour filter** also confirmed the same day; the 9% entry has not been tried. No repackaging.

## Use

1. Turn on **120 Hz Output** in the PS5 video settings.
2. Run the NeoEnabler from `tools/neoenabler-14.00-ps5-120hz/build` (it gives the 120 Hz permission).
3. Put `PPSA30223.xml` in `/data/user/patches/xml_prospero/`, enable **Unlocked frame rate (120 Hz output)** and restart the game.
4. Optional, PS5 Pro only: enable one resolution entry, never two.

To undo: disable the entry and restart the game.

## Resolution

| | Drawn | Upscaler | Output |
|-|-|-|-|
| PS5 | 1920 x 1080 | FSR 3, 2.0x | 3840 x 2160 |
| PS5 Pro | 2260 x 1272 | PSSR, 1.7x | 3840 x 2160 |
| Pro, entries | 1536 x 864, 1920 x 1080, 2560 x 1440 | PSSR | 3840 x 2160 |

The entries also change the FSR 3 quality on a normal PS5, so leave them off there. Fixed sizes; no dynamic resolution was found. The choice is made at `0x14c798f`.

## Colour filter

**No colour filter** does what the PC mod FilterLESS 1.0 does, without its files: every scene file gets the mod's neutral colour settings. The second entry adds the 9% stronger colours of "FilterLESS And Enhanced Lighting" 1.1. Enable one, never both. Differences from the mods:

* It also covers 17 scene files (karaoke, mahjong and other minigames, test scenes) and 6 area files the mod leaves alone.
* Some cutscenes and heat actions keep their own colour filter, as with the mod: 136 of 232 such settings in `data/auth` and `data/hact_bis` are not neutral, and they do not go through this loader (`0x8a5850`).
* Not included, because they are separate files: the camera exposure changes in 3 scene files, and the enhanced version's new light, fog, cloud, glare and camera settings for Kamurocho and Okinawa, and its 21% (not 9%) stronger colours in one Okinawa scene.

## What it changes

| Address | Change |
|-|-|
| `0x1c773bf` | opening the display goes through the added code |
| `0x17f7626` | added code: asks for output mode 15 and remembers 120 or 60 at `0x3cc7ff0` (unused end of the last data page), then the results of `sceVideoOutIsOutputSupported` and `sceVideoOutConfigureOutput`. The game imports neither, so they are called at their distance from `sceVideoOutOpen` in the 14.00 library (+0x5ce0, +0x1480). It replaces the FSR 1 setup, which the PS5 version never uses |
| `0x18d49bd` | while the scene is hidden (transitions), the engine counts a fixed 1/120 s per frame in its 120 fps mode. It now counts the real time, up to 1/60 s |
| `0x14c6b2a` | the engine's frame rate mode: 3 (60 fps) becomes 1 (120 fps) |
| `0x8d658e`, `0x8d6627` | colour filter entries: the loader of a scene's colour settings fills in fixed values; they replace its unused part for file version 0 |

About 18 places in the game ask for 60 fps themselves. They stay at 60. The engine's own 120 fps mode also sets its physics step to 1/480 s (`0x1830e38`).

## Rebuild and test

`python build.py GAME_FOLDER/eboot.bin` (needs `keystone-engine`), then `python test_patch.py GAME_FOLDER/eboot.bin` (needs `unicorn` and `capstone`).

## Known limits

* If 120 Hz is refused, the output stays at 60 Hz.
* The engine's 90 fps mode would run too fast at 120 Hz. No code in the game was found that asks for it.
* The first version looked the two functions up with `sceKernelDlsym`. The remembered rate stayed 60 on the PS5; the likely reason is that games may not look up system functions this way.
