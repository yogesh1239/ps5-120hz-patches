**Verdict: XML-only 120 fps is plausible, but unproven.** I found no unconditional 60 fps limiter in the main presentation path. I did find additional timing dependencies, and the proposed dynamic-resolution change rests on an incorrect interpretation.

## Claims, ranked by importance

### 1. Output configuration — Claim 3 — UNPROVEN

- `0x7370b7` contains exactly `BE 01 00 00 00`.
- `0x7370c7` calls `0x1128e70`, imported as `w0hLuNarQxY`.
- `0x7370cc–0x7370e0` discards the return value.
- This is the only direct call to that output-setting import.

The argument and ignored result are **VERIFIED**. The binary alone cannot establish that `0x0F` means 119.88 Hz or that firmware accepts it without the HFR metadata bit.

The Elden Ring README explicitly acknowledges this uncertainty. The other native PS5 examples examined changed metadata. The successful PS4 examples do not settle the native PS5 question.

**This is the biggest blocker.** An accepted XML patch does not establish an accepted display mode.

### 2. Game speed — Claim 1 — WRONG as stated

`0x8c7b88` reads `rdtsc`. `0x8c7cd7–0x8c7cff` calculates elapsed ticks divided by timer frequency.

However, `0x8c7cf5–0x8c7d16` selects between two maximum timesteps using `0x31e4699`.

| Address | Maximum |
|-|-|
| `0x132cef0` | 1/15 s |
| `0x132cef4` | 1/30 s |

Negative elapsed time becomes zero.

`0x8c7d58` stores real dt. `0x8c7d60–68` multiplies it by `0x371d5a8` and stores scaled dt.

**Important finding:** `0x8c7d70–0x8c7dc2` also converts elapsed time into 1/1440-second units, retaining fractional error. Exactly 120 fps fits this clock cleanly at 12 units per frame.

The central clock supports 120 fps. Correct speed across every subsystem remains unproven.

### 3. Flip-rate selection — Claim 2 — VERIFIED, incomplete

`0x58d55d` clears both bytes.

`0x737d21–0x737d52` selects 1080, 1800 or 2160 height. `0x32d80f0` enables higher resolution, without guaranteeing 4K.

**Missed override:** `0x737cd6–0x737cfb` selects rate 1 whenever any of these holds:

- `0x32d80f1` is zero.
- `0x368b3a8` is positive.
- `0xb95a10` returns true.

`0x8b853f–0x8b8555` increments/decrements that override counter.

`0x737cfe–0x737d14` caches the requested rate and calls SetFlipRate only on changes.

At 120 Hz, rate 1 could mean 60 fps instead of 30. The binary cannot establish firmware behaviour.

### 4. End-frame wait — Claim 4 — VERIFIED

`0x73bae4–0x73baf5` calculates the deadline using 60 or 30.

`0x73bb0c` exits when the deadline has passed. `0x73bb34–0x73bb3c` exits when pending flips are below two. `0x73bb48–0x73bb7e` polls in approximately 50-microsecond intervals.

**Leave `0x3C` unchanged initially.** It limits waiting when the queue is congested. Changing it shortens that protection and cannot independently unlock output.

### 5. Dynamic resolution — Claim 5 — WRONG

`0xbb6c46–0xbb6c7a` processes **two** timestamp differences with opposite signs.

`0xbb6c7a` multiplies the selected budget by **1000**. `0xbb6c89–0xbb6cd8` additionally applies thresholds from `0x13fca70`, including 100 and 20.

`0xbb680c–0xbb6856` selects and smooths factors from `0x13fca88` of **1, 0.5, 0.25**.

This proves adaptive workload control. It does not prove framebuffer resolution control. The `0.0006` result is not directly a normalized frame fraction.

**Do not change this yet.**

### 6. Frame-dependent behaviour — Claim 6 — PARTLY VERIFIED

| Address | Finding | Risk |
|-|-|-|
| `0x537c88–0x537d30` | 116/60 and 58/30 produce identical values | Low |
| `0x53ad11–0x53ad2d` | Conditional accumulation of 1/116 or 1/58 | High |
| `0x53bf37–0x53bf57` | Minimum progress derived from index × 1/116 | Medium |
| `0xd8de2f–0xd8de99` | Selects a different processing path | Unknown |
| `0xdd0625–0xdd0665` | GPU timing against 1000/2000 thresholds | Performance |

The accumulator could advance twice as fast at 120 fps. Its visible purpose remains unproven.

## What else you missed

1. **Another adaptive controller.** `0x8cfd95–0x8cfe61` averages eight GPU samples against 1000, adjusts `0x37a2108` between 0–3, and directly affects `0x53a797–0x53a7e7` frame skipping and `0x53acf0` progress multipliers.

2. **Additional synchronization.** `0x8d4b4a–0x8d4bd8` waits for a completion counter without a visible deadline. `0xbb7bb0` checks the same dependency.

3. **Flip queue draining.** `0x738010–0x738030` sleeps until pending work clears during buffer reconfiguration. Both AGC flip submissions, `0x73a022` and `0x73aebe`, use mode 1.

4. **Real 60 Hz assumptions.** `0x637556–0x63756a` floors scaled dt at 1/60 locally. `0x787dcb` tests elapsed time against 1/60. `0x542cd1` and `0x33aef8` use strict 1/120 thresholds.

No direct WaitVblank import found. Animation, physics, cloth and camera correctness remain unproven.

**Recommendation:** First isolate the output-mode change. Preserve the existing clock, wait and adaptive controllers. Establish actual 120 Hz output before changing anything else.

Read-only analysis completed. No files changed, network used or console contacted.