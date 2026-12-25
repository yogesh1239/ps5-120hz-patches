# Gravity Rush 2 on PS5 Pro 14.00

The US backup at `/mnt/games3/Games/Gravity Rush 2/CUSA03694` includes both base and update archives. This folder and its sibling `CUSA03694-patch` both report CUSA03694, APP_VER 01.11 and category gp (update). The executables have identical SHA-256 hashes. This is a merged folder, not a verified standalone install package. Four DLC folders are under `/mnt/games3/PS4 Roms/DLCS/CUSA03694`.

## 60 FPS on an installed copy of 1.11

1. Close the game. After a console restart use the existing PS5-Linux startup sequence, with Illusion Patch Manager before NeoEnabler.
2. In NeoEnabler (port 8765) turn off forced 120 Hz. In Patch Manager (port 23900) select Gravity Rush 2 and enable only Illusion's 60 FPS v4.0. Leave resolution entries off for the first run.
3. Launch and check the FPS counter, game speed and movie audio. If stable, close the game and try one resolution at a time. Start with 1440p, then try 1620p or 1800p. Native 4K requires 2160p system output. Disable the resolution entry if performance drops.
4. To revert, close the game and disable the enabled entries.

## Higher frame rates

[NeoEnabler's XML](../../tools/neoenabler-14.00/source/xml/GravityRush2_CUSA03694.xml) warns against 120 Hz with 60 FPS. [Illusion's older release notes](https://github.com/illusionyy/libhijacker-game-patch/releases) report unstable 120 FPS. The old launch shortcut is specific to that loader.

[Junmin Lee's GR2fork XML](https://github.com/junminlee2004/GR2fork_GoldHEN_Patch_Repository/blob/916cd7fac77567e45b857e850278856e55cd953a/patches/xml/GravityDaze2-Orbis.xml) uses fixed simulation steps and matching emulator Vblank settings. At 90 rendered FPS with the 120 preset, simulation advances at 75% speed. VRR cannot correct this. Both v5.0 60 and 120 share six patch start addresses each with Illusion v4.0. Never stack them. A variable-speed display needs game timing that follows elapsed time for a true unlock. No such GR2 entry was found in either XML.

[inventory.csv](inventory.csv) lists the five local console entries and 342 emulator repository entries, including credits and notes. These are source definitions. Only the selected entries below were staged for PS5 testing.

## Local PS5 build, 2026-12-25

The package was built from the merged US folder above. Only the staged copy of param.sfo changed from update (gp) to game (gd). The game package holds no add-ons or saves; see Add-ons below. The resulting 27,928,428,544-byte package passed all 47 PkgTool checks. The package has two PlayGo chunks and reports APP_VER 01.11. The build and validation logs are in `../../gr2-build/`.

The console accepted [CUSA03694.xml](CUSA03694.xml) in `/data/user/patches/xml_orbis/`. FTP readback matched the local bytes. Patch Manager displayed 23 entries and only the first profile below was enabled. The prior switch values for other titles were unchanged.

| Profile | Switch | Display | Status |
|---|---|---|---|
| Illusion 60 FPS v4 | 79242759 | 60 Hz | First launch baseline |
| Junmin Lee fixed 60 FPS v5 | e3a7a8c2 | 60 Hz | Experimental, off |
| Junmin Lee fixed 120 FPS v5 | 91444e8f | NeoRequires 120hz | Experimental, off |
| Variable FPS up to 120 | 3f6cf14f | NeoRequires 120hz | Experimental, off |

The additional switches cover four resolutions, skip intro, motion blur, SSAO, exposure, the standalone GNF guard and ten performance options. Use one crowd density option at most. The v5 profiles already include the GNF guard. All extra switches are off. The memory mode and other global settings were left alone.

### Testing on the console

1. Launch from the PS5 home screen with a regular user. Expect one applied patch. Check the opening movie, dialogue, gravity kick, free fall, stasis, and the busiest available street. Stop if there is a crash or a timing problem. Close the game before changing switches.
2. For a timing comparison, record a timed mission or challenge and compare 30 game seconds against a stopwatch without pausing. Check video audio and subtitle drift separately. A display showing 120 Hz alone cannot confirm game FPS.
3. For a subsequent high-rate test, disable the baseline before enabling Variable FPS up to 120. Keep stock resolution. Check VRR, video output and actual frame rate. Repeat the same timed segment. At 90 rendered FPS a fixed 120 step needs about 40 real seconds to advance 30 game seconds. The variable build aims for 30 real seconds.
4. To return to the baseline, close the game, disable the experimental profile and re-enable Illusion 60 FPS only. Keep forced 120 Hz off. Avoid the global online patch updater because it can change other custom files.

### Variable timing experiment

The original program calls sceKernelGetProcessTime at 0x84e024 and saves the elapsed microseconds at 0x1f585c8. The local adaptation replaces the fixed 0.25 multiplier at the v5 load site 0x50bdc1 with elapsed microseconds times 0.000030. The second site 0x861023 uses the measured interval in microseconds. The helper at 0x18ab5c0 uses relative references. It clamps intervals to 8,333–33,333 microseconds and uses 16,667 when the sample is zero. Long stalls therefore lose simulation time.

The v5 audio and GNF changes are retained. Frame-count thresholds, some animations and other constants remain tuned for 120. The two reads can see different frames. The emulator patch also repurposes existing executable ranges and uses scratch memory near the end of the game mapping. Checking the addresses cannot prove that these ranges are unused at runtime. No on-console performance or stability result is implied.

### Reproduction

Run from this directory with the GR2fork repository at commit 916cd7fac77567e45b857e850278856e55cd953a. The builder checks the two input SHA-256 hashes and requires GNU binutils.

```bash
eboot='/mnt/games3/Games/Gravity Rush 2/CUSA03694/eboot.bin'
python3 build.py "$eboot" /tmp/gr2-jun-25/patches/xml/GravityDaze2-Orbis.xml
python3 test_patch.py "$eboot"
cc -O2 test_timing.c timing.s -Wl,-z,noexecstack -o /tmp/test_gr2
/tmp/test_gr2
```

The native unit test runs only the new timing helper with simulated samples. Over 60,000 frames the accumulated difference from the input intervals was under 0.01 ms. The test does not run the game.

## Add-ons, 2026-12-25

Installed as four small packages without data, built from `/mnt/games3/PS4 Roms/DLCS/CUSA03694`. The packages are in `../../gr2-build/dlc/`.

| Add-on | Label | Status |
|---|---|---|
| Alternative Side: Raven's Choice | ACUSCROWXXXXXXXX | works in the game |
| Dark Angel | ACUSKIT17XXXXXXX | installed, not checked in the game |
| PSO2 Collaboration Pack | ACUSPSO2XXXXXXXX | installed, not checked in the game |
| NieR: Automata Costume Pack | ACUSX1NIERXXXXXX | installed, not checked in the game |

Save copy from before: `PS5 Backups/GR2-198c5f57-2026-12-25-before-dlc`.
