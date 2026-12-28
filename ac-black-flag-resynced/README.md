# Assassin's Creed Black Flag Resynced (PS5 Pro): unlocked Performance mode

For PPSA28183, version 01.006.038. **Works on a PS5 Pro, firmware 14.00 (tried 2026-12-29).** The frame rate with the patch was not measured, and the two resolution entries have no separate test report. The changed code passes `test_patch.py` on the PC. No repackaging.

Before the patch, measured on the PS5 (2026-12-29, Performance): 59.9 pictures per second, uneven by 0.2 ms.

| Entry | What it does |
|-|-|
| Unlocked frame rate (120 Hz output) | Performance gets 120 Hz output, one refresh per picture, limiter at 120 |
| Lower automatic resolution (aims at 90 fps) | optional; the automatic resolution aims at 1000/90 ms of graphics time instead of 1000/60 |
| Lowest automatic resolution (aims at 120 fps) | optional; the same for 1000/120 ms |

Use the first entry alone, or with one resolution entry. The resolution entries also change Balanced and Fidelity: use them in Performance only.

## Where the lock is

Picture modes on a PS5 Pro (`[[0xc052248]+0x34]`): 5008 Performance Unlocked (name table; use in the menu not checked), 5009 Performance, 5010 Balanced, 5011 Quality. Base PS5: 5001 to 5007.

| Place | Original |
|-|-|
| `0x1782260` | output 60 Hz; 120 Hz only for 5003 and 5010. Refreshes per picture = output / target fps. Runs for each picture |
| `0x112fee0` | limiter on the processor: waits until 1/(target * 1.05) s after the last picture |
| `0x16d579d`, `0x16d5877` | automatic resolution (1/9 to 4/9 of the 4K pixels): graphics time = 1000 / target |

Target fps: `[[0xc08f068]+0x10]+0x24`; limiter: `[0xcbdfa38]+0x98`. Both were 60 in the running game. The values come from the game's data files, so the patch changes the code that uses them.

- A target below 60 (30 fps scenes) keeps its rate: 120 / 30 = 4 refreshes per picture.
- No use of the target as the game's time step was found; the other uses are time budgets and statistics. Check the game speed on the PS5 anyway.
- The PC mod ACShadowsFix reports cloth at a fixed 60 steps per second. Not changed here.
- `0x1782260` no longer asks for 5003 (Balanced on a base PS5). Pro only.

Build: `python build.py eboot.bin`, then `python test_patch.py eboot.bin`. The decrypted program is in `../../game-builds/acbf-build/`; do not put it in this repository.
