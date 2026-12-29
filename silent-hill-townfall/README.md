# Silent Hill: Townfall: up to 120 fps (PS5)

PPSA33286, version 02.003.000. No repackaging. Started on the PS5 Pro (14.00) with both entries on, 2026-12-29: 69 seconds, no crash, looked fine. **Frame rate and resolution with this file not measured.** Also tested on the PC with the game's own functions (`build_xml.py`).

1. Put `PPSA33286.xml` in `/data/user/patches/xml_prospero/` on the PS5.
2. Switch on both entries in Patch Manager, select Performance mode in the game and restart the game.

| Entry | Change |
|-|-|
| Unlocked frame rate (120 Hz output) | `0xf06f`: report the highest rate of the screen although `rhi.EnableConsole120Fps` is off. `0x4710787`: Performance mode asks for 120 instead of 60 |
| Lower automatic resolution | `0x2f70b70`, 74 bytes: a time budget below 20 ms becomes 2/3 (16.6 -> 11.1 ms), else it stays |

- The game's config already has `bEnableHFR` on, and the check of the screen passes. `param.json` already allows 120 Hz.
- Quality mode asks for 30 fps. The game refuses this at 120 Hz (more than 3 refreshes per picture), so with the first entry that mode has no limit.
- If the game shows a "VsyncFramerate" option, it may offer 120, 60 and 40 with the first entry. 60 there limits the game to 60 again.

Original game, 2026-12-29, PS5 Pro, 14.00, one scene: 59.9 fps, 2560x1440 (the 90 % limit) for 25 s, target 16.6 ms, margin 3.5 %. Range 1280x720 to 2560x1440, upscaled to 2844x1600 and then to 4K.

Not known: other limits, movies, game logic that counts pictures, long play.

Build and test: `python3 -I build_xml.py mem.bin`, with `mem.bin`, the main program read from the running game's memory (the tool is not in this repository).
