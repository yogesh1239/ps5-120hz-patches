# Elden Ring · PS5 · PPSA04609 · 01.018.001

## Dynamic 1260p to 1620p with stock 60 FPS timing

Deployed on 2026-12-25. The XML readback matched and Illusion showed dynamic scaling and the 120 Hz request enabled. Fixed 1440p and the 120 FPS override were off. Isolated tests passed on the installed executable. Gameplay testing is pending.

Enable **Dynamic 1260p to 1620p** and disable **Fixed 1440p render target** and **Raise 60 FPS target to 120**. The resolution switches overlap and must never run together. The separate 120 Hz output request can stay enabled. Fully restart after changing settings.

On a 3840 × 2160 canvas the new patch sets the lower scale to 7/12 and the upper scale to 3/4. It forces the normal adaptive path in place of the disabled and special-case branches. It keeps the game's thresholds, adjustment steps and frame timer. Test frame rate mode with ray tracing off. Actual resolution and pacing remain unmeasured.

## Previous console configuration · 2026-12-25

Kraken reported the installed game ready on PS5 Pro firmware 14.00. Illusion last showed the three original switches enabled, including **Request 120 Hz output**. The XML defaults are off for a fresh install.

## Installed add-ons · 2026-12-25

The installed cache initially reported `dlc_ini=false`. Restored the five records from this backup in `/data/homebrew/backports/PPSA04609/dlc_emu.ini`. Shadow of the Erdtree uses the packaged `addcont0` folder (45,881,291,789 bytes). The other four records have no separate data folders.

Kraken refreshed automatically. Its cache reported `dlc_ini=true` with the title-specific backport and all three DLC libraries present. No reinstall was needed. Check for Shadow of the Erdtree on the title screen before loading a save that requires it. In-game detection remains unconfirmed.

## Test with Illusion first

For an existing install, use the switches and relaunch from the PS5 home screen. No rebuild or transfer is needed to change them. For a fresh test with the original game, try the XML with stock metadata first. Preserve any existing title XML and settings.

Use Prioritize Frame Rate with ray tracing off. Enable 120 Hz Output in PS5 settings. Test offline. Check the TV signal information separately from the game FPS counter.

The runtime patch is [PPSA04609.xml](PPSA04609.xml). Its console location is `/data/user/patches/xml_prospero/PPSA04609.xml`. Check the patch notification after launch.

* **Fixed 1440p render target** sets the frame scale to two thirds and skips dynamic adjustments. This targets 2560 × 1440 on the 3840 × 2160 canvas. Internal alignment, reconstruction and secondary buffers have not been measured.
* **Raise 60 FPS target to 120** redirects the shared timer for presets 2 and 5 to the existing 1/120 second constant. Other presets and VSync remain unchanged. Actual throughput, game speed, cutscenes and frame pacing require hardware testing.
* **Request 120 Hz output** is enabled on the current console. On a fresh install, try this switch if the TV reports 60 Hz. It changes the preferred refresh rate and asks for 120 Hz during output initialization. The existing output error handler can select 60 Hz. The FPS timer remains independent.

If gameplay speeds up or stutters, close the game and disable the FPS switch. Disable all three and restart to revert runtime changes. The original backup retains the stock output metadata.

## Package history and limitations

The installed package used the stock executable and changed `sce_sys/param.json` field `attribute3` from 4096 to 4160. The runtime output request was enabled later. This combination cannot establish whether the metadata edit was necessary. Disabling XML leaves the package metadata in place.

An earlier extraction reported three asset mismatches. The rebuild used a byte-matched copy of the original package directly. Full rebuild verification stopped at about 7%. The rebuilt file list omitted 31 entries under `playgo-languages/`. Other listed paths and sizes matched. Language selection remains untested. The temporary builds and local installer were removed after installation.

## Regenerating the patch

Skip this step when using the supplied XML. To reproduce the files from an extracted original, use Python 3 and install Unicorn for the tests. The generator also writes a separate candidate `param.json`. Generating it does not modify the game.

```
python3 prepare.py GAME_FOLDER NEW_DIRECTORY
python3 test.py GAME_FOLDER NEW_DIRECTORY
```

The checks cover source hashes during generation, unique signatures, the timer operand, the metadata difference and isolated x86-64 execution of the scale and output branches with simulated display responses.
