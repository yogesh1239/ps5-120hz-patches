# Debate 1 (read-only, static analysis). Ghost of Tsushima Director's Cut, native PS5, PPSA02225 v02.024
Goal: "unlocked" frame rate, up to 120 fps on 120 Hz output (VRR display available), using ONLY runtime Illusion XML byte patches applied to the installed game at launch. No repackaging, no param.json edits (its attribute3 is 4; HFR bit 64 is absent). Console: PS5 Pro fw 14.00. The game also has to run at the correct speed.
Your role: harsh opponent. Try to REFUTE each claim from the binary. Mark each VERIFIED / WRONG / UNPROVEN with addresses. Then list what I missed. Do not edit files; do not use the network; do not contact the console.

Files (cwd): source/eboot.bin; helpers game.py, xt.py, video.py. Use `python -B -c "from xt import *; dis(start,end); print(xt(data_addr)); print(hx(calls(fn))); ctx(addr,20,20)"`. Addresses are module offsets (code segment base 0). xt(addr) = rip-relative users. Prior-art notes in ../patches/*/README.md and ../PS5-GENERAL-LEARNINGS.md.

Claims
1. Main loop fn 0x8c7a80 measures real time by rdtsc; frame dt (0x371d578, scaled 0x371d5a0) is clamped only to max 1/15 s, no fixed step. So global speed is right at 120 fps.
2. 0x32d80f0 = 4K/resolution flag, 0x32d80f1 = 60 fps flag (byte; both cleared at 0x58d55d). fn 0xb95a10 returns 1 when something forces 30 fps. SetFlipRate (0x737d14) gets 0 or 1 accordingly.
3. sceVideoOutConfigureOutput at 0x7370c7 gets rsi=1 (60 Hz). Changing the immediate at 0x7370b7 (be 01 00 00 00) to 0x0f requests 119.88 Hz, as used in the other patches. Its return value is ignored.
4. End-of-frame wait 0x73bab1-0x73bbb7: spins until rdtsc >= frame start + 1/60 s (1/30 if 30 fps) OR sceVideoOutIsFlipPending < 2. So at 120 Hz it is not itself a 60 fps cap. Question: should 0x3c at 0x73bae4 become 0x78, or is leaving it safer?
5. fn 0xbb67c0 around 0xbb6bc3 is the dynamic resolution controller: GPU ticks * 0.0006 = share of a 1/60 s frame, compared to a budget of 1.0 (60 fps) or 2.0 (30 fps). A 120 fps target would need 0.5.
6. Per-frame rather than per-second code exists near 0x537c88 (116/60, 58/30), 0x53ac94 (1/116, 1/58), 0xd8de2f, 0xdd05e7. I need to know which are visible or harmful at 120 fps.
Also hunt: every other cap, sleep, vblank wait, flip-queue dependency, or simulation/animation/physics/cloth/camera code that assumes 60 fps (1/60 at 0x131e06c, 1/120 at 0x131d31c, 1/30 at 0x131d34c, etc.).
Answer in at most 900 words, evidence first, ranked by importance.
