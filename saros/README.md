# Saros: unlocked frame rate (PS5)

PPSA07631 (EU, EP9000), version 01.005.002. No repackaging. **Works on the PS5 (2026-12-29, PS5 Pro, 14.00):** output `2160P_11988`, VRR 48 to 120. Long play not tested.

Before the patch, measured 2026-12-29: 59.9 pictures per second, output 60 Hz, although the game has the 120 Hz permission.

Saros uses Unreal Engine 5. Its own setting `rhi.EnableConsole120Fps` is off. Nothing else limits it: `t.MaxFPS` 0, no fixed frame rate, sync interval 1 (all read from the running game).

| Entry | Change |
|-|-|
| Unlocked frame rate (120 Hz output), switch `bd662c0d` | `0x10a9de2`: use the highest rate of the screen although the setting is off (2 bytes) |
| Lower automatic resolution (aims at 90 instead of 60), switch `62cab27c` | `0x4732fbf`: target 11.1 ms per picture instead of 16.67 ms. The game's own range stays: 45 to 75 % before upscaling |

Use both. With the first entry alone the automatic resolution still aims at 60 fps.

Measured in one place, 30 s each, 120 Hz output:

| Resolution target | Maximum | Pictures per second |
|-|-|-|
| 16.67 ms (original) | 75 % | 61 |
| 12 ms | 75 % | 85.3 |
| **11.1 ms (second entry)** | 75 % | **92.5** |
| 8 ms | 75 % | 95.8 |
| 16.67 ms | 50 % | 89.8 |
| 8 ms | 50 % | 98.4 |

Below about 11 ms there is little to gain: the resolution is then near its minimum. The second entry was measured by changing the running game; version 0.1 of it changed a setting whose value is 0 and did nothing.

Not known: game logic that counts pictures, movies, long play.

**Never read this game's `eboot.bin` over FTP: the PS5 crashed on both tries.** Read the main program from the running game's memory with `mdbg_copyout` instead (worked once, 155.7 MB in 5.6 s; the tool is not in this repository). Then `python build.py mem.bin` makes and tests the file.
