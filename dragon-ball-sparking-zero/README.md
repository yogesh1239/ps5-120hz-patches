# DRAGON BALL: Sparking! ZERO: unlocked frame rate (PS5)

For PPSA15210, version 03.000.005. **Experimental, offline only.** On PC, players report that a changed frame rate breaks online play. No repackaging.

State: the 120 Hz part ran on a PS5 Pro, firmware 14.00, on 2026-12-29 (older version of this patch): 119.88 Hz with VRR, 80 to 85 fps, very even, in the last 15 s of a 30 s measurement. The corrections of version 0.2 (below) and the second entry passed the tests on the PC and are **not yet checked on the PS5**.

## Use

1. Turn on **120 Hz Output** and VRR in the PS5 video settings.
2. The Patch Manager build from pull request 57 gives the 120 Hz permission on 14.00. Its setting **Patch VideoOut for 120hz** can stay off.
3. Put `PPSA15210.xml` in `/data/user/patches/xml_prospero/`, enable **Unlocked frame rate (120 Hz output)** and restart the game.
4. Optional: **Lower automatic resolution (aims at 120 instead of 60)**.

To undo: disable the entries and restart the game.

## What it changes

Unreal Engine 5 with a fixed frame rate of 60 (`bUseFixedFrameRate`). The addresses are the ones in the decrypted `eboot.bin` (place in the file = address + `0x4000`).

| Address | Change |
|-|-|
| `0x255e170`, `0x255e2af`, `0x25830ff`, `0x2cbae3f` | asks for 120 Hz although `bEnableHFR` is off, and uses the answer |
| ten places from `0x20b0e89` | ignores the fixed frame rate; the game then uses the real frame time |
| `0x4cadb5d`, `0x4cad786` | new in 0.2: keeps the real frame time (at most 1/30 s) as a float at `0x8818d6c`, an unused gap. The added code is in the fixed frame rate path, which nothing uses any more |
| `0x1d5ded7`, `0x1e876b9` | new: in slow motion, two screen clocks took 1/60 s per picture |
| `0x1b74726`, `0x1b74744` | new: a blend of the character, 1/60 per picture |
| `0x1f4e4fc`, `0x1f4e540`, `0x1f4e557`, `0x1f4e581` | new: battle gauges, 1/60 or 0.05 per picture |
| `0x199f6dc` | new: a wait of 0.1 s in the battle setup |

Second entry: the automatic resolution aims at 16.6 ms per picture (60 fps), so at 85 fps it stays at full size: 75 % of 4K, then upscaled. `0x467317a` makes it 8.9 ms, `0x46730f3` makes the smallest size 50 % instead of 25 %. This helps only while the graphics chip is the limit. Not known yet.

## Known limits

* Game logic in the packaged scripts (Blueprints) and counters that count pictures cannot be found this way.
* `0x1b8934c` compares with 1/60 s too, but it is the age of a projectile in real time. Left alone.
* Movies: not checked.

## Rebuild and test

`python build.py eboot.bin`, then `python test_patch.py eboot.bin` (x86-64 Linux; runs the changed code on the PC's processor).
