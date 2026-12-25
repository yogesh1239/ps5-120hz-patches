# Task: research and plan, read-only. Shadow of the Colossus (2018, PS4, CUSA08809 v1.01, Bluepoint engine) on a PS5 Pro, firmware 14.00.
Goal: native 1440p at a variable frame rate up to 120 with VRR (48-120 Hz), with correct speed for everything (physics, cloth, animation, camera, cutscenes, audio, particles, UI).
Console facts: PS4 game in PS4 Pro (Neo) mode gets a 36 CU GPU at up to 2200-2350 MHz, CPU 2844-3200 MHz. Runtime XML byte patches are applied at start (addresses in the XML = program offset + 0x400000; the program is relocated, so patches must be RIP-relative). Patch attribute NeoRequires="120hz" makes the loader hook sceVideoOutOpen/RegisterBuffers/SetFlipRate/ConfigureOutput and enables 120 Hz + VRR; "pro" forces Neo mode for games that lack it. This game has native Neo support. Loader source: ../pps/patch-server/server_120hz_patch.cpp. Known pitfall there: a game calling sceVideoOutConfigureOutputMode_ later set the output back to 60 Hz.
Files: /mnt/games3/PS4 Roms/CUSA08809/eboot.bin (decrypted), CommandLineArgs.txt next to it (contains `+r_fps=0`, `+VSyncWindow=10%`, `+RetailBuild=1`...). Existing mods: /run/media/yogesh/Games/PS5-Workspace/tools/neoenabler-14.00/source/xml/ShadowOfTheColossus_CUSA08809.xml. Disassembly helper: img.py in this folder (from img import *; dis(addr, n); refs(addr)); run with ../venv/bin/python. imp.json = import slots. Earlier dumps: a1-a5 outputs a3.txt a4.txt a5.txt. Notes on frame rate mods of other games: /run/media/yogesh/Games/PS5-Workspace/PS5-GENERAL-LEARNINGS.md

## Findings of the first analyst (Claude), addresses are program offsets. Check them, do not trust them.
1. 0x95d54-0x95d81: display setup already picks 2560x1440 (0xa00 x 0x5a0) when sceKernelIsNeoMode is true, else 1920x1080. The 1620p/1800p/4K mods only change these two numbers plus a memory size at 0x9b760. So native 1440p is stock in Pro "4K" quality mode.
2. 0x95ef0(display, fpsEnum, vsyncWindow): enum 0 Unlocked and 1 FPS_60 -> flip rate 0, 2 FPS_30 -> 1, 3 FPS_20 -> 2. The existing "60 FPS" mod turns the import stub of sceVideoOutSetFlipRate (0xf90090) into `xor eax,eax; ret`. Caller 0x25af2a: enum = setting r_fps (0x2eed7a0) or, if an override is active (0x245440), min-like choice of the two.
3. 0x25ccd0-0x25ce7e: frame clock. dt = now - previous (double seconds), clamped by gameMaxDeltaTime (0.1 s). If a FixedTimeStep flag ([engine+0x28c8]) is set, dt is replaced by a fixed step (0x2eee7b0) plus tolerance correction. If r14b is set, dt = fixed step.
4. Constants 1/60, 1/30, 1/29.97 are used in many places (a5.txt).
5. Strings UI_OPTION_PS4_PRO_MODE_1080P_60FPS / 4K_30FPS at 0x4d0576: the menu switch.
Hypothesis: the engine simulates with measured dt, so quality mode (1440p) + r_fps Unlocked + 120hz output + no SetFlipRate could work with very few patches; remaining risk = code with fixed 1/60 or 1/30, per-frame logic, and FixedTimeStep defaulting to on.

## Answer these, with addresses and evidence; mark each claim VERIFIED or GUESS
A. Is the simulation really variable? Trace the default of FixedTimeStep, the source and default value of 0x2eee7b0, and who passes r14b.
B. How does the performance/quality switch pick the render resolution and the fps (menu -> setting -> 0x245470 override)? What exact change gives 1440p with unlocked fps?
C. Which 1/30, 1/60, 1/29.97 users matter at 60-120 FPS (PhysX step, cloth, animation, cutscene, camera, input, grip/stamina)? Which are defaults or authoring data?
D. Anything that limits to 60: vblank waits, flip queue, VSyncWindow, buffer count, sceVideoOutConfigureOutputMode_/ModeSetAny_.
E. Is the CommandLineArgs.txt route (repacking the game) better than byte patches?
F. The smallest plan, step by step with a test after each step and a stop condition. Realistic FPS expectation at 1440p on this console, with reasoning.
G. Where is the first analyst wrong?
Do not modify files outside /tmp. Keep the answer under 1200 words.
