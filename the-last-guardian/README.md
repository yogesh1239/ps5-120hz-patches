# The Last Guardian unlocked, at 1440p or 4K, on a PS5 Pro, firmware 14.00

Disc version CUSA03745 with update 1.03. Tested on 2026-12-24 with 119.88 Hz output and VRR 48-120.

| Setup | Result |
|-|-|
| 4K, normal graphics speed (1800 MHz) | 48 to 54 FPS in the user's test scene |
| 4K, boost to 2200 MHz | a little over 60 FPS in the same scene |
| 1440p, boost to 2200 MHz | works, about 13 minutes played; frame rate not written down |

Only the first part of the game was played. Later scenes are not tested.

## After every PS5 restart

In `PS5-Linux`, run `./boot-ps5.sh`, `./send-patch-manager.sh` and `./send-neoenabler.sh`, in this order. Then start the game with the disc in. It must show "5 Patches Applied".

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

## Sources

- illusionyy/PS-Game-Patch, 2026-07-12 (illusion, illusiony, DanielSvoboda): 60 FPS, 4K, Lua entries.
- shadps4-emu/ps4_cheats (thearturord): Skip Intro, not tested on the PS5.
- Ours: 120 Hz entry and the 1440p entry in this file. shadPS4 uses the same 1440p values.
