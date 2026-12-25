# The Last Guardian unlocked, at 1440p or 4K, on a PS5 Pro, firmware 14.00

Disc version CUSA03745 with update 1.03. Tested on 2026-12-24 with 119.88 Hz output and VRR 48-120.

| Setup | Result |
|-|-|
| 4K, normal graphics speed (1800 MHz) | 48 to 54 FPS in the user's test scene |
| 4K, boost to 2200 MHz | a little over 60 FPS in the same scene |
| 1440p, boost to 2200 MHz | works, about 13 minutes played; frame rate not written down |

Since 2026-12-25 installed from the two packages in `PS5 Backups/The Last Guardian` with `tools/install_pkgs.py` (no disc). First live check with `Smooth clock and physics (test)`: 119.8 FPS, game and physics time equal, 99.9 % of real time (quiet scene or menu, 12 seconds).

Only the first part of the game was played. Later scenes are not tested.

## After every PS5 restart

Open the autoloader app on the PS5 home screen and wait for the NeoEnabler message (`PS5-Linux/README.md`). Backup way from the PC: in `PS5-Linux`, run `./boot-ps5.sh`, `./send-patch-manager.sh` and `./send-neoenabler.sh`, in this order. Then start the game with the disc in. It must show "5 Patches Applied".

Without NeoEnabler there is no 120 Hz and no boost.

## Switches that were on

- `FPS Unlock up to 120 (120 Hz + VRR)`
- `Resolution Patch: Native 2560x1440`
- `Lua Main Code`
- `Lua: Collapsing Bridge Freeze Fix`
- `Lua: Level Select + QA Menu`

Change them at http://<PS5-IP>:23900 while the game is closed.

## Rules

- Turn on only one resolution: 2560x1440 or 3840x2160.
- Turn on only one frame-rate entry: `60 FPS Unlock` or `FPS Unlock up to 120`.
- The two other Lua entries need `Lua Main Code`.
- Keep HDR off in the game while `FPS Unlock up to 120` is on. The colours would be wrong.
- If a scene freezes, close the game, turn the frame-rate entry off, and play that scene at 30. PC versions report a block at 60 FPS in the tower near the end.
- Level select: hold L1 while you start or continue a game. L1 + L3 opens and closes the test menu.
- The patches fit only version 1.03. Do not replace `CUSA03745.xml` with the original file. The 120 Hz and 1440p entries are ours.

## Graphics boost

NeoEnabler asks for 2200 MHz at the start of every PS4 game, also Bloodborne (not tested there). To turn it off: http://<PS5-IP>:8765, tab GPU clock, Disable, then Save Settings. Saved on the PS5 in `/data/neo-settings`.

## Put the setup back on the PS5

Close the game. Run this in this folder:

    B=ftp://<PS5-IP>:2121/data
    curl -T CUSA03745.xml "$B/user/patches/xml_orbis/CUSA03745.xml"
    curl -T ps5-settings/patch-manager-settings.xml "$B/user/patches/!_settings.xml"
    curl -T ps5-settings/game-switches.xml "$B/user/patches/xml_orbis/!_settings.xml"
    curl -T ps5-settings/neo-settings "$B/neo-settings"

The third line replaces the switches of all PS4 games. The file holds the switches of Bloodborne and of this game. Send NeoEnabler after the last line, because it reads that file when it starts.

## Technical notes

- The game supports PS4 Pro mode itself (ATTRIBUTE 0x20800002). NeoEnabler only adds 120 Hz and VRR.
- `0x0105151a`: sceVideoOutSetFlipRate 1 becomes 0. This is the 30 FPS limit.
- `0x010518d6` and `0x01055e89`: the calls to sceVideoOutConfigureOutputMode_ are gone. The first one put the output back from 119.88 to 59.94 Hz about 2 seconds after the start.
- `0x01aec3e8`: render size, output size (width and height, 16 bits each), then checkerboard on/off. Original: 1680x1890, 3360x1890, on.
- `test_patch.py <unlocked eboot.bin>` checks the 120 Hz entry against the game program.
- The `PS5-Linux` scripts and the 14.00 build of NeoEnabler are not in this repository.

## Game clock and physics above 30 (review of 2026-12-25, PC tests only)

- Clock `0xd16480` (program offset): smooths the picture time, rounds it down to 1/360 s, and pays the error back later (`+0x1a4`). Average speed is right up to 115 FPS. Above that it is 0.1 to 3.5 % slow, and a drop from 118 to 90 runs at 121 % for 2 seconds. Single pictures are uneven between 30, 60, 90 and 120.
- Physics `0xf84b70`: N = time x 360, split in two steps with N/2 solver passes each. It follows real time.
- `Clock fix above 115 (one byte)`: rounds to the nearest step. Fixes only the speed above 115.
- `Smooth clock and physics (test)`: no rounding, at least 4 solver passes (Gemini's version). Passes last 2.09 to 2.89 ms. Keeps slow motion moving; the original clock stands still there at high FPS. At speed 0.15 the scene is shorter than on the PS4, which really ran at 0.083.
- `Fix:` entries: one per known problem, see `research/known-problems-above-30.md`. `Fix: bats, flying helmet, particles` needs the smooth clock. `Fix: button hold time` makes a game object 0x180 bytes larger: test loading and checkpoints.
- `Slow down at the last pillar and with L1 + L3 (test)`: 30 FPS for that scene, replaces the QA menu. Its name must not hold "FPS", else NeoEnabler treats it as a frame rate entry.
- Build and test: `research/mk4.py`, `fix4.py` (bytes), `run4.c`, `safe.c`, `slow.c` (run the game's code). They need `text.bin` and the files of the scratch folder.
- Open: tower roof fans (30 FPS + checkpoint reload helps on PC), cause at the last pillar, feathers, camera, scripts. Nothing of this was tested on the PS5.

## Sources

- illusionyy/PS-Game-Patch, 2026-07-12 (illusion, illusiony, DanielSvoboda): 60 FPS, 4K, Lua entries.
- shadps4-emu/ps4_cheats (thearturord): Skip Intro, not tested on the PS5.
- Ours: 120 Hz entry and the 1440p entry in this file. shadPS4 uses the same 1440p values.
