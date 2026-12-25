# Gravity Rush Remastered at 1440p or 4K, up to 120 FPS, on a PS5 Pro, firmware 14.00

US version CUSA01130, 1.00. Tested on 2026-12-24 with VRR 48-120 and the graphics boost at 2200 MHz.

| Setup | Result |
|-|-|
| Normal resolution, old `120 fps` entry | 120 FPS, 29 minutes without a crash |
| 4K, old `120 fps` entry | 60 to 65 FPS |
| 1440p, `FPS Unlock up to 120` entry | 66 to 120 FPS |

## After every PS5 restart

Open the autoloader app on the PS5 home screen and wait for the NeoEnabler message (`PS5-Linux/README.md`). Backup way from the PC: in `PS5-Linux`, run `./boot-ps5.sh`, `./send-patch-manager.sh` and `./send-neoenabler.sh`, in this order. Then start the game. At 1080p it must show "1 Patch Applied", with a resolution entry "2 Patches Applied".

## Switches that are on

- `FPS Unlock up to 120, subtitles follow the frame rate (120 Hz + VRR)`

1080p is the default since 2026-12-25: it holds 120 FPS. For a sharper picture at 66 to 120 FPS, turn on `1440p (PS4 Pro mode)` too.

Change them at http://<PS5-IP>:23900 while the game is closed.

## Rules

- Turn on only one resolution: 1440p or 4K.
- Turn on only one frame-rate entry: `FPS Unlock up to 120` or `120 fps`.
- Do not play as a guest. The PS5 deletes the saves of a guest at logout.
- The entries were tested only with CUSA01130. The file also lists CUSA01113, 01112, 02318 and 02443.
- Do not replace `CUSA01130.xml` with the original file. The `FPS Unlock` entry is ours.

## Not tested

- Subtitle timing over a long story scene, and text boxes, with the `FPS Unlock` entry.
- `Skip intro`.

## Technical notes

- The game measures its frame time (average of 32 frames, 1 to 50 ms) and writes it to `0x19e8434` (seconds) and `0x19e843c` (ticks, 75000 per second). Its timers use these values.
- The old `120 fps` entry replaces them with fixed numbers. The timer at `0x57fdd1` runs every frame but subtracts 1/60 s, so it is twice too fast at 120 FPS. That fits the author's note "subtitles out of sync".
- `FPS Unlock up to 120` keeps only the gravity kick camera fix (`0x494308`, `0x4968f0`). Junmin Lee's newest PC file does the same.
- Both resolution entries need PS4 Pro mode. NeoEnabler turns it on (`NeoRequires="pro"`).
- `test_patch.py <unlocked eboot.bin>` checks every entry against the game program.
- `ps5-settings/game-switches.xml` holds the switches of all PS4 games, not only this one.

## Sources

- NeoEnabler 0.8.0: 4K and 1440p by Criminal; `120 fps` and `Skip intro` by Junmin Lee.
- junminlee2004/GR2fork_GoldHEN_Patch_Repository, 2026-10-30: gravity kick fix for any frame rate.
- Ours: the `FPS Unlock up to 120` entry.

## Frame rate tests, 2026-12-25

Measured with the game's own frame time (`0x19e8434`), GPU 2200 MHz.

| Setup | FPS |
|-|-|
| 1080p, PS4 mode | 119.9, steady, one place |
| 1440p, Pro mode | 101 in the starting video, 66 to 120 elsewhere |
| 1440p, Pro mode, GPU at 1800 MHz | about 85 in the starting video |

- The GPU is the main limit at 1440p. The mod's command list step costs only 0.4 ms per frame.
- 1080p with forced Pro mode, and 1440p without Pro mode: blank screen, game keeps running. Do not try again without more changes.
- The 1440p and 4K entries turn off the depth shortcut (HTILE, `0x86e292`). Turning it on again in Pro mode gives picture errors and no higher FPS (about 85, scene not compared).
