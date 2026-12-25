# Verdict — GO for A+B testing

Your counter-proposal is better than my original timing patch. I withdraw the recommendation to feed PhysX `[rbp-40h]`.

## 1. Shared measured timestep

**VERIFIED — ordering.** The main loop executes:

| Offset | Operation |
|---|---|
| `25C7A6` | Store nominal timestep into `2EEE7B0` |
| `25C7AE` | Call clock `25CCC0` |
| `25CD7C` | Proposed replacement block |
| `25C7B9` | Call game-loop processing `25CE80` |
| `25C913` | Call `25D8B0`, containing both `25DC5F/25DC7F` reads |

The physics path is `535899 → B11280 → 25BB30 → 25C064 → 25BBB1`. `534690` is a virtual function registered at `15C8D50`.

**GUESS:** Physics normally executes after clock publication. I cannot establish a complete synchronization guarantee across threads. A previous frame's outstanding worker could theoretically observe nominal dt during `25C7A6–25CD7C`.

**VERIFIED — XMM1.** `26495A/264966` registers `2EEE658` as **“Main loop: Desired frame time”**. `2EEE690` is actual frame time. `25CE3C–25CE57` accumulates XMM1 into the former.

Keep XMM1 nominal. This preserves profiling semantics and single-step behavior at `25CDF8`. Use another temporary register for capped physics dt. Preserve XMM0 and XMM6.

**VERIFIED — other globals.**

- `25BEE9` stores `[rbp-40h]` into `2EEE7A8`.
- `25BF18/25BF40 → 1C88D0` copies the `7A8/7AC` pair into GameManager+`2055D8` and profiling counters `2EE6EB0/2EE6EE8`.
- `25D65D/25D665` read them for the `DropFrame: Think/Render` diagnostic.
- No additional direct `2EEE658` references beyond registration and accumulation were found.

**VERIFIED:** No external direct branch into `25CD7C–25CDF7` was found scanning relative targets. The block is 124 bytes.

**One amendment:** Change `25CD7A` from `74 7C` to `90 90` so B remains active if FixedTimeStep is subsequently disabled. Otherwise the original branch bypasses publication of measured physics dt.

## 2. Scaled versus unscaled physics

**VERIFIED:** I agree. Stock explicitly selects nominal dt or zero at `25BB95–25BBB1`. My previous proposal introduced an unnecessary change to time scaling.

Your unscaled, capped replacement better preserves existing behavior.

Strictly, stock Quality uses 1/29.97 (33.367 ms). Your 1/30 cap differs by 0.1%, immaterial here.

## 3. Smoothing

**GUESS:** Start unsmoothed. Frame-start deltas preserve elapsed time despite presentation jitter. Smoothing introduces lag and complicates synchronization.

The 1/240 floor is reasonable defensively, although repeated unusually short frames could accumulate excess simulation time.

## 4. FPS estimate

**GUESS:** I accept **65–85 FPS typical**, with excursions toward 120. Your pixel-throughput estimate gives 81–87 FPS across the supplied GPU clocks. Stock caps conceal available headroom, so this remains approximate.

## 5. Buffer waits

**VERIFIED:** Found the exact wait.

- `958C0–95907` creates **RenderFlip**, using callback `960A0` through pointer `15FE968`.
- `960E0` loads display+`70`.
- `960F2 → F8FF50` calls `sceKernelWaitEqueue` with no timeout.
- `90F35–90F74` separately spins on the selected buffer's completion value.
- `90F90–90FB7` waits on another synchronization lock.

**GUESS:** Backpressure is real. With functioning VRR, these waits need not quantize presentation to 120/60/40. Confirm using actual frame intervals.

## 6. Cutscenes

**VERIFIED:** `74B95C` clamps a mathematical denominator. `74B950–74B97C` computes coefficients using differences, division and multiplication by −3. Caller `75502F` stores the result at +`244` alongside a companion coefficient at +`240`.

**GUESS:** Interpolation coefficients. No evidence of a playback limiter. Leave untouched.

## 7. Final plan

**GO.**

- A — `25AF1F = 31F6`.
- B — your measured-dt block, preserving nominal XMM1, plus the branch amendment above.
- `NeoRequires="120hz"`, stock Quality.
- C — only upon confirmed output regression.

Test A+B together.

**Biggest remaining risk:** Physics and gameplay diverging during hitches because physics receives at most 33.33 ms while gameplay can advance 100 ms. Test repeated streaming stalls, climbing, moving colossi and cloth before declaring correct speed.