# Oblivion Remastered (PS5, PPSA21203 v01.512.105): stutter fixes, optional 120 Hz

**Only partly tested on a console (see the last section).** Tested on the PC only: the new code in an emulator, and every changed byte.
Based on OblivionRemasteredPerformanceFix by LTSharpe (MIT). Its measured gains are for the PC, not for the PS5.

- `out/60/`: stutter fixes. `out/120/`: the same, plus 120 Hz. Use one of them, never a mix.
- Copy the contents over the game folder on the PS5, or into `/data/homebrew/backports/PPSA21203/`.
- To undo: delete `pakchunk99-ps5_P.pak` and put the original `eboot.bin` (and `param.json`) back.
- Make again: `python3 patch.py <game folder> <new folder> [120]`. Check: `python3 test_patch.py <game folder>`.
- Test `out/60` first. Then test `out/120`.

Look for: does it start; many area crossings on a horse; fast travel and loading saves again and again; ragdolls near 120 fps.

## Technical

Settings (`build.py`, pak that replaces PS5Engine.ini and PS5DeviceProfiles.ini):

| Setting | Game | Now |
|---|---|---|
| r.GPUScene.ParallelUpdate | 0 | 1 |
| p.MaxPayloadSize | 100000 | 10000000 |
| p.Chaos.AccelerationStructureTimeSlicingMaxQueueSizeBeforeForce | 1000 | 100000 |
| p.IterationsPerTimeSlice | 4000 | 40000 |
| s.LevelStreamingComponentsRegistrationGranularity | 10 | 1 |
| s.AdaptiveAddToWorld.AddToWorldTimeSliceMax | 4 | 2 |
| s.AsyncLoadingTimeLimit | 5 | 3 |
| TaskGraph.TaskPriorities.NavTriggerAsyncQueries | bnn | nnn |
| MaxSubstepDeltaTime / MaxSubsteps | 0.02 / 6 | 0.03 / 4 |
| gc.LowMemory.TimeBetweenPurgingPendingKillObjects | 1 | 10 (below 800 MB free) |
| 120 only: t.MaxFPS / TargetFrameTimeThreshold / DynamicRes.FrameTimeBudget | 60 / 16.667 / 16.667 | 120 / 8.333 / 11.111 |

The streaming settings are fixed; the PC mod puts the game's values back during loading screens, so loading can be longer here.

Program (`patch.py`, addresses there): CellBufferPacedEvict (10 more area slots, unload one per frame; new code in the free
end of the code segment, which grows to 0x6458000), BoneUploadStores, NavmeshBuildNoBusyWait. 120 only: bEnableHFR and
rhi.EnableConsole120Fps checks, saved frame limit, param.json attribute3 | 64.

Not ported: fixes that need large compiled hooks (Lumen, water, cloth, NPC pacing, menus, saves, parallel physics) and
Windows, DirectX, driver and frame generation fixes. If it crashes from low memory, set the gc value to 3.

## Console results and new parts (24 December 2026)

- The PS5 accepts the longer code segment. The version before the four fixes below reached the open world.
- Start crash in a plain folder on `/data`: the game asks for `Data/Menus/strings.xml`, but the file is `data/menus/strings.xml`
  and `/data` is case-sensitive. The file name function now writes small letters for `/app0/` names.
- "Mandatory game update is required" in a folder: the PlayGo stand-in reports one small chunk. The install state is now always "complete".
- Pink edges around trees near Kvatch also appear without the stutter and 120 Hz fixes (comparison screenshot).
- New, NOT yet run on the console: InstanceClearReserve, BusyWaitFlagCheck, StreamInHeavySkipMs (fixed 17 ms),
  StreamOutEndPlaySlice (4 objects per step).
- StreamInHeavySkipMs keeps 8 bytes at 0x84B3E48, behind the last variable but in its memory page. If the game crashes when it
  adds an area (fault address = program start + 0x84B3E48), move them.
- BusyWaitFlagCheck: a freeze is possible in theory if every thread waits and a forbidden task hides the one they wait for.
  If the game freezes during travel, take out the four jumps first.
- FTP server: send the command `SELF` once per connection, or program files are read and compared wrongly.

## Own code file: obfix.prx

- Two extra parts inside `eboot.bin` do NOT work: the PS5 refuses to start the program (log: "no exec 11000 ms after sandbox seen").
- `extra/obfix.c` is now built into its own file, `obfix.prx` (`extra/module.py`), in the shape of Kraken Mount's PlayGo stand-in
  (`extra/template.sprx`). It must lie next to `eboot.bin`. The first frame loads it with the game's own loader.
- If the file is missing or refused, the game runs without StreamInHeavySkipMs and without the recorder.
- It holds StreamInHeavySkipMs and a frame recorder that writes `/data/oblivion-frames.bin`. Not yet run on the console.
