# Demon's Souls: unlocked frame rate (PS5)

For PPSA01341, version 01.007.000. **Firmware 14.00 only: on another firmware the game can crash.** **Experimental. On a PS5 on 2026-12-29: 119.88 Hz output with VRR, 102.7 fps on average over 30 s (98 to 109, longest frame 14 ms). One place in the game; speed, movies and long play not checked yet.** No repackaging.

## Use

1. Turn on **120 Hz Output** and VRR in the PS5 video settings.
2. Run the NeoEnabler for 14.00 (it gives the 120 Hz permission).
3. Put `PPSA01341.xml` in `/data/user/patches/xml_prospero/`, enable **Unlocked frame rate (120 Hz output)** and restart the game.
4. Choose **Performance** in the game: up to 120. **Cinematic** goes up to 60.

## Kraken Mount: turn the PlayGo stub off

Installed game, Kraken Mount 0.6.4: with Kraken's PlayGo stub the game stops about 20 s after the start, at `0x87fb70` (its own check of `scePlayGoGetLocus` fails). Seen twice on 2026-12-29. It ran without the stub (started before Kraken was up). Turn the stub off for this game: clear **PlayGo stub** in the game's details, or `POST /api/playgo/PPSA01341` with the text `off`. Done on 2026-12-29.

To undo the patch: disable the entry and restart the game.

## What it changes

The game has no frame limiter. It shows one frame per screen refresh, so the 60 Hz output is the limit. Addresses are the ones in the decrypted `eboot.bin` (place in the file = address + `0x4000`).

| Address | Change |
|-|-|
| `0x90ae8c` | opening the display goes through the added code, which asks for output mode 15 (120 Hz). Same method as Yakuza Kiwami 3 and Nioh 3: calls at a distance from `sceVideoOutOpen`, correct only on 14.00 |
| `0xbdc9b9` | added code, 143 bytes, in the text of `physicsDebugPrintTimingStats`. That option is off and nothing else leads there |
| `0xb28251` | the engine never counted a frame for less than 1/59.94 s, so 90 fps ran 1.5 times too fast. The minimum is now 1/250 s |
| `0xb2819b` | the engine's `FixedTimeStep` option rounded frame times to whole 1/59.94 s steps. Off |
| `0xb28276`, `0xb28125` | physics and a few timers take one fixed step per frame. The step is now the real frame time, never longer than before (1/59.94 s, or 1/29.97 s in cinematic mode) |
| `0xe6f1f1` | the simulation of hanging chains (engine name `MultiChain`) read 1/59.94 s from the display; it gets the same step |
| `0x982486` | movies showed one picture per refresh, or per two. They now follow the movie player's own clock |

The [KytyPS5](https://github.com/DevList1454/KytyPS5) project runs this game above 60 with `gameMinDeltaTime=0.004` and measured the right walking speed. This patch does the same and also covers physics and movies.

## Known limits

* Below 60 fps physics runs slower than the game, as in the original.
* The motion blur setting still assumes 60 Hz, so blur is shorter at a higher frame rate.
* KytyPS5 lists crashes in the scene code that other timing brings out. Not seen or excluded on a PS5.
* Hanging chains lose a fixed share of their swing per frame (`0xe6fe50`), so they may calm down a little faster at a higher frame rate. Not measured.
* Patch Manager puts its own hooks on the display functions, `sceVideoOutSetFlipRate` too. So the limit of 60 in cinematic mode is what the game asks for, not a measured result. The game speed is right either way.
* If 120 Hz is refused, the output stays at 60 Hz and the game speed stays right.

## Second review, 2026-12-29

The `eboot.bin` of the running game is the same file as the copy used here (SHA-256 `2cd9b9b4...`).

* All readers of the display's refresh rate: the time step, the chains, the motion blur and a debug text. No others found (49 references checked).
* The nine callers of the physics step getter `0xbde1d0` (characters among them; not all identified) all get the new step.
* 44 uses of the shared 1/30 s and 1/60 s constants, listed and partly read: the ones read scale with the frame time (`x^(dt * 30)`), turn 30 fps frame counts into seconds, or are single events. None found that needs 60 fps. Effects that count frames without such a number cannot be found this way.
* Patch Manager's log gives the same address for `sceVideoOutConfigureOutput` as this patch uses.

## Rebuild and test

`python build.py eboot.bin` (needs `keystone-engine`), then `python test_patch.py eboot.bin` (needs `unicorn` and `capstone`).
