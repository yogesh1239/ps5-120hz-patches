# Bloodborne at 1440p and 90 FPS on a PS5 Pro, firmware 14.00

Disc version CUSA03173 with update 1.09. Tested on 2026-12-24: 1440p, 90 FPS limit, 4K output at 119.88 Hz with VRR 48-120. A steady 90 FPS was not measured.

## After every PS5 restart

Open the autoloader app on the PS5 home screen and wait for the NeoEnabler message (`PS5-Linux/README.md`). Backup way from the PC: in `PS5-Linux`, run `./boot-ps5.sh`, `./send-patch-manager.sh` and `./send-neoenabler.sh`, in this order. Then start the game with the disc in.

**Without NeoEnabler, turn 1440p and 90 FPS off first.**

## Switches that were on in the working setup

- `90 FPS++ (120 Hz + VRR)`
- `1440p (PS4 Pro mode)`
- `Laurence Cutscene Hang Fix`
- `Disable Motion Blur (Perf Increase)`
- `Disable Chromatic Aberration`

PS5 screen settings: VRR Automatic with "Apply to Unsupported Games" on, 120 Hz Output Automatic.

For 60 FPS: turn `90 FPS++` off and `60 FPS++ with speed fixes` on.

## Native 4K (added 2026-12-25, runs on 14.00)

`Native 4K (PS4 Pro mode, requires 8 GiB enabled)` comes from NeoEnabler 0.8.0 (Kyo, gasb07). It had the same two fixed addresses as the 1440p entry; both are corrected here in the same way. The patch passes `test_patches.py`.

Tested once on a PS5 Pro, 14.00: the game started and ran for a little under 2 minutes, with the 3 GB extra memory, 120 Hz output and the 2200 MHz graphics boost. The frame rate and longer play are not tested.

1. Close the game.
2. Turn `1440p (PS4 Pro mode)` off and Native 4K on. Never use both.
3. Start with `60 FPS++ with speed fixes`. 4K has 2.25 times the pixels of 1440p, so expect a lower frame rate.
4. NeoEnabler must run with the 3 GB extra memory (normal build, not `--no-8gb`). The entry asks for the memory itself.

If the game freezes or crashes at the start, go back to 1440p.

## Put the setup back on the PS5

Close the game. Run this in this folder:

    B=ftp://<PS5-IP>:2121/data/user/patches
    curl -T CUSA03173.xml "$B/xml_orbis/CUSA03173.xml"
    curl -T ps5-settings/patch-manager-settings.xml "$B/!_settings.xml"
    curl -T ps5-settings/game-switches.xml "$B/xml_orbis/!_settings.xml"

The last line replaces the switches of all PS4 games.

## Rules

- Turn on only one frame-rate patch (30, 60 or 90).
- 1440p and Native 4K cannot be on together. Neither can be on with 720p, `Performance Patch` or `lower specific renders`.
- 60 FPS++ and 90 FPS++ already hold the sprint, enemy AI, grass and camera fixes. The three separate speed fixes are only for `60 FPS (With Deltatime)`.
- `Restore Change Appearance Feature` and `Timing Fix` cannot be on together.
- `Wind Phase Fix` was made for 60 FPS++. It is not tested at 90.
- `Larger Frame Heaps + More Render Commands` needs 2 MiB more graphics memory. The game may not start with it.
- Do not replace `CUSA03173.xml` with the original NeoEnabler or Illusion file. The original 1440p patch crashes on 14.00, because it uses two fixed addresses. "Update Patches" in the NeoEnabler page could do the same when the PS5 is online.

## Files

- `CUSA03173.xml`: the 28 patches, identical to the file on the PS5 on 2026-12-25. `Extra 3 GB memory` only asks NeoEnabler for the memory and changes no game bytes.
- `ps5-settings/`: the switches of the working setup.
- `test_patches.py <eboot.bin>`: checks the patch file against the game program.
- NeoEnabler source and notes: `tools/neoenabler-14.00`.
- The saves are under CUSA00207.
- The `PS5-Linux` scripts and the 14.00 build of NeoEnabler are not in this repository.

## Changes to the source patches

- Names and notes are clearer. The bytes are the same, with two exceptions.
- `Performance Patch`: one line (0x025629f0) is gone. It wrote the original value and could undo a part of 60 FPS++.
- `Larger Frame Heaps` and `More Render Commands` are one entry.

## Sources (newest version on 2026-12-24)

| Source | Last patch change | Used for |
|-|-|-|
| shadps4-emu/ps4_cheats (Kyo and others) | 2026-10-28 | 60 FPS++, speed and taste patches |
| Supermedo/bloodborne_pc (Jin-Gu, bbport) | 2026-11-12 | Laurence, NPC talk, heaps |
| Mrsuss60/bloodborne_pc_windows_port | 2026-11-01 | Wind Phase Fix |
| Illusion patch file (illusion, Lance McDonald) | not dated | 60 FPS (With Deltatime), 30 FPS, 720p, debug camera |
| yogesh1239/BB-Sprint-Fix-Patch | - | three separate speed fixes |
| gasb07/NeoEnabler | 0.8.0 | 1440p and Native 4K, corrected here for 14.00 |

The authors are named in each entry.

90 FPS++ is also by Kyo (shadps4-emu/ps4_cheats), with the bytes unchanged.
