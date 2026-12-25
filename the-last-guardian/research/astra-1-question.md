You are reviewing a high frame rate mod of The Last Guardian (PS4, CUSA03745, version 1.03, own unlocked game program) that runs on a PS5 Pro in PS4 Pro mode with 119.88 Hz output and VRR 48-120 Hz. Typical speed: 48-60+ FPS at 4K, unknown but higher at 2560x1440. Goal: correct physics, animation, camera, cloth, particles, AI and scripts at every variable frame rate up to 120, with the fewest changed bytes. The user is not a programmer; I (Claude) write the patch. This is a review and design task. Be critical, disagree with me where the code disagrees. Do not modify any file.

FILES (read-only): directory /tmp/claude-1000/s/358867749858/scratchpad/tlg2
- img.py: disassembler helper. `from img import *`: rd(addr,n), dis(addr,n) (capstone, resolves RIP targets), refs(addr) (RIP-relative users, slow: about 1 s each), find(bytes). nid2.py adds callers(addr) (direct callers). Run: cd to the directory, then PYTHONDONTWRITEBYTECODE=1 /tmp/claude-1000/s/358867749858/scratchpad/venv/bin/python -c "from img import *; dis(0xd16480,0x230)"
- a10.txt: code that loads 1/30, 1/60, 1/20, 1/10, 30, 60 constants. imports.txt: timer/video/wait imports with callers. a1.txt/a2.txt: timing strings and references. clock.py: my model of the clock.
Addresses are program offsets. XML patch address = offset + 0x400000. The program is position independent for patches (RIP-relative code).

CURRENT MOD: 0xc5151a: sceVideoOutSetFlipRate(1) -> 0 (the 30 FPS limit). 0xc518d6 and 0xc55e89: late sceVideoOutConfigureOutputMode_ calls removed (they reset 120 Hz to 60). Nothing about clocks or physics is changed.

WHAT I FOUND
1. Frame clock, function containing 0xd16380-0xd166fd (engine object rdi). It clamps and scales dt (fields +188 max, +18c, +190, +194, +198, +19c, +1b0, +1b4, +1b8), then for [rdi+b0]!=0: raw dt from [59a1b40]+19c; values in 0.0316667..0.035 snap to 1/30; second order smoothing with constants 0.833333, 0.734694, 0.0244898 (state +3a0, +3a4, fallback +3a8); then dt = floor(dt*360 + 0.1)/360 stored in [rax+39c] and [rdi+19c]. The lost remainder does not seem to be carried over (the unquantized +3a0 is kept, but only as filter state).
   My model of the formula gives the game speed for steady frame rates:
    30 FPS: game speed  100.0 %
    40 FPS: game speed  100.0 %
    45 FPS: game speed  100.0 %
    48 FPS: game speed   93.3 %
    50 FPS: game speed   97.2 %
    55 FPS: game speed   91.7 %
 59.94 FPS: game speed   99.9 %
    65 FPS: game speed   90.3 %
    70 FPS: game speed   97.2 %
    75 FPS: game speed   83.3 %
    80 FPS: game speed   88.9 %
    85 FPS: game speed   94.4 %
    90 FPS: game speed  100.0 %
    95 FPS: game speed   79.2 %
   100 FPS: game speed   83.3 %
   105 FPS: game speed   87.5 %
   110 FPS: game speed   91.7 %
   115 FPS: game speed   95.8 %
119.88 FPS: game speed   99.9 %
48-60 changing: 89.7 %
70-110 changing: 97.0 %
   So 30/60/120 are exact, but between them, exactly where VRR works, the game would run up to about 25 % too slow.
2. Debug flag names: Force30FPS, ClampTo20FPS, DisableVSync, LuaTickBehindPhysics, NewPhysicsStepping_Hard (bit 0x1e of flags2), NewPhysicsStepping_Off (bit 0x1f), FullWorldSimulation, DisableRigidBodySleep. I have not found the code that tests the NewPhysicsStepping bits.
3. Lua functions SetMaxFps(fps) (0x2091a0, stores 1/fps in [[5832568]+180]), TricoGame_SetGameSpeed, Task:FramerateLimitter (0x242510, 0x25fbf4).
4. MotorPropertiesFrameRateScale (0xdf0662) in the ragdoll/Havok behaviour code.
5. 95 code places load 1/30 and 65 load 1/60 (a10.txt); most are not reviewed.

QUESTIONS
A. Is my reading of the frame clock right? Is [rdi+b0] normally set in game? What consumes [59a1b40]+19c, and is it the gameplay dt, or is there another path? Is the remainder carried anywhere?
B. How does the Havok step work: fixed substeps (1/360, 1/60, 1/30?), variable step, number of substeps, accumulator, maximum? Where is it, which clock drives it? What do NewPhysicsStepping_Hard/_Off do and which mode is active by default? Why 1/360?
C. What is frame-rate dependent above 30 FPS: Trico ragdoll motors, cloth/feathers, character controller, camera, animation, particles, Lua ticks, AI? Give addresses and say for each: proven by code, or guess.
D. The smallest safe patch for the clock. Compare: (1) dt unquantized, (2) carry the remainder so that 1/360 multiples sum up to real time, (3) finer quantum, (4) cap to 60 or lock to divisors. Give exact original and replacement bytes and check their length, including where a carried remainder could be stored. Consider that 1/360 multiples may be required by the physics substep count.
E. Is the frame limiter/max dt relevant (very slow frames, 1/20 clamp)? Known issue: a scene in the tower near the end reportedly blocks at 60 FPS on other platforms. Any code reason?
F. A test order for the console with stop conditions.
Separate PROVEN (with addresses) from GUESS. End with a verdict: GO / NO-GO for the clock patch, and the biggest risk. Keep the answer under 1500 words.
