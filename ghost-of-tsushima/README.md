# Ghost of Tsushima Director's Cut: unlocked frame rate (PS5)

For PPSA02225, version 02.024.000. **Experimental. Ran on a PS5 Pro, firmware 14.00, on 2026-12-25: 120 Hz on the TV and 90+ fps seen, not measured with a tool.** The first load was slow, with a black screen for a while. Game speed in all scenes and long play not checked. No repackaging.

## Use

1. Turn on **120 Hz Output** in the PS5 video settings.
2. On firmware 14.00, run a NeoEnabler version that also gives PS5 games the 120 Hz permission.
3. Put `PPSA02225.xml` in `/data/user/patches/xml_prospero/` and enable the entry in Patch Manager.
4. Restart the game. Choose the frame rate mode in its graphics settings.
5. Check the TV signal and the frame rate separately. 120 Hz on the TV does not mean 120 fps.

To undo: disable the entry and restart the game.

If the TV stays at 60 Hz, the game has no 120 Hz permission: `attribute3` in its `param.json` is 4, without the 120 Hz flag (64). In the test a NeoEnabler version for 14.00 that also covers PS5 games gave it that permission.

## What it changes

One byte at `0x7370b8`: output mode 1 becomes 15 in the call to `sceVideoOutConfigureOutput`. The game ignores the result of that call.

- No separate 60 fps limit was found in the main display path. The flip rate is 0 in 60 fps mode (`0x737cf4`), and the end-of-frame wait stops when fewer than two pictures are queued (`0x73bb34`).
- Game time is measured (`0x8c7cd7`), so the main game speed should stay correct. Not every subsystem was checked.
- Scenes held to 30 fps use flip rate 1 and may run at up to 60.
- Clouds advance once per frame (`0x53ad11`) and may move or refresh too fast above 60 fps.

## How the game picks its resolution

Code at `0x737b00` and `0x737670`. The sizes are fixed. No dynamic resolution was found.

| Mode | Drawn per frame | Rebuilt to | Output |
|-|-|-|-|
| Resolution | 1920 x 2160 | 3840 x 2160 | 3840 x 2160 |
| Frame rate (`0x368b3b8` = 1) | 1600 x 1800 | 3200 x 1800 | 3840 x 2160 |
| 4K switch off | 1920 x 1080 | none | 1920 x 1080 |

The half width points to checkerboard rendering. That is an inference, not a measurement.

When the graphics chip is overloaded, the game saves work without changing these sizes: it skips cloud and other updates (level 0 to 3 at `0x37a2108`) and lowers a factor of 1, 0.5 or 0.25 (`0xbb67c0`) whose visible effect is unknown.

## Rebuild the XML

`python build.py GAME_FOLDER/eboot.bin` (needs `capstone`). It checks that the signature is unique and that exactly one byte changes.
