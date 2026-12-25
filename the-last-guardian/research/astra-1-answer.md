# The Last Guardian 1.03 — high-FPS review

**The most important finding is that `clock.py` misses an existing time-error accumulator.** Your quantization analysis is correct in isolation, but the predicted sustained slowdown at 48–110 FPS is largely incorrect.

I also found the Havok stepping code. It materially changes which patches I would consider safe.

All addresses below are program offsets unless explicitly marked XML. No files were modified.

## A. Frame clock

### PROVEN

`0xd16380` and `0xd16480` are separate functions. The latter receives its timing inputs from `0xdd48f7`.

Your smoothing and quantization formula matches `0xd16588–0xd16670`. However, immediately afterwards, `0xd16678–0xd166fd` implements feedback.

Simplified pseudocode, assuming normal gameplay speed and no pause:

```python
adjusted = dt * clamp(1 + 2*error, 0.8, 1.25)
adjusted = min(adjusted, 0.05)

filtered = smooth(snap30(adjusted))
output = floor(filtered*360 + 0.1)/360

if output > 0 and dt < 1:
    error = clamp(error + dt - output, -1, 1)
```

- `0xd164ae–0xd16509` reads `+1a4` and applies correction.
- `0xd166ca–0xd166ce` subtracts output and adds scaled elapsed time.
- `0xd166f7` stores the accumulated error.
- `0xd1694f` initializes it to zero.

Correction is enabled when `+1b8 > 0.5`. The default speed multipliers are 1.0 (`0xd168dc–0xd168f0`).

This is an indirect remainder mechanism. It also compensates for smoothing and snapping errors.

### Corrected simulation

I reran the model with feedback, including a float32 check.

| FPS | Your model | With feedback |
|---:|---:|---:|
| 48 | 93.3% | 100.00% |
| 55 | 91.7% | 100.00% |
| 75 | 83.3% | 100.00% |
| 95 | 79.2% | 100.00% |
| 115 | 95.8% | 100.00% |
| 116 | 96.7% | 96.67% |
| 117 | 97.5% | 97.50% |
| 119.88 | 99.9% | 99.90% |
| 120 | 100% | 100.00% |
| Variable 48–60 | 89.7% | 100.00% |
| Variable 70–110 | 97.0% | 100.00% |

These are simulations, not console measurements.

**There is a genuine upper-rate problem.** Above approximately 115.385 FPS, even maximum positive correction cannot reach the four-tick threshold:

`360 × 1.25 / FPS < 3.9`

The clock becomes stuck at three ticks, the error accumulates toward one second, and returning to lower FPS can produce catch-up acceleration.

### Is `+b0` normally active?

**Strong static evidence.** `0xdd3ccb–0xdd3d69` finds `"havok"`, resolves `"CreatePhysics"`, stores its result at `+b0` and checks for failure. Numerous gameplay paths dereference it without null checks.

`0x207c89` installs the engine singleton at `0x59a1b40`.

The script bindings explicitly distinguish three clocks:

| Field | Script name | Read address |
|---|---|---|
| `+19c` | `dt` | `0xd531e1` |
| `+194` | `edt` | `0xd5322c` |
| `+198` | `hdt` | `0xd53277` |

`+19c` is indeed a major gameplay clock.

## B. Havok stepping

### PROVEN

The decisive function is **`0xf84b70`**.

Dispatch chain:

- `0xd10b50` obtains the physics object.
- `0xdb90ee` reads physics `+39c`.
- `0xdb912e` calls virtual slot `+60`.
- The Havok factory at `0xf8f1a0` installs vtable `0x16f3410`, whose `+60` entry is `0xf84b70`.

The stepping calculation is:

```python
N = floor(physics_dt*360 + 0.1)
A = roundf(N*0.5)
B = N-A
```

`0xf84c46–0xf84cad` computes the counts. I verified the imported function at `0x14bf4b8` against the `roundf` NID.

Two successive physics advances follow:

| | First | Second |
|---|---|---|
| Solver configuration | `f84cf7` | `f84dfa` |
| Advance | `f84d22` | `f84e25` |
| Completion | `f84d3c` | `f84e3f` |

Each advance receives duration `count/360`. `0x61be0–0x61c73` stores the count, reciprocal, duration and duration/count.

| FPS | Total ticks | Solver counts |
|---:|---:|---:|
| 30 | 12 | 6 + 6 |
| 40 | 9 | 5 + 4 |
| 60 | 6 | 3 + 3 |
| 90 | 4 | 2 + 2 |
| 120 | 3 | 2 + 1 |

**This explains 360.** The solver subdivision duration remains approximately 1/360 second, while the two outer advances vary.

No additional fractional accumulator or explicit maximum appears in this stepping block. At normal speed the upstream 50 ms clamp corresponds to 18 ticks.

### UNKNOWN

`0xcd9916` and `0xcd998d` register Hard and Off as bits 30 and 31. `0xcd9a00` associates flags2 with offset `+34`.

I could not establish runtime tests or defaults for these bits. The identified Havok function performs its split unconditionally after its positive-time gate. I would leave both flags alone.

## C. Other systems

| System | PROVEN | Remaining uncertainty |
|---|---|---|
| Trico physics | `ab2508`, `ab3c9b`, `ab6d61` read dt. `ab425c` multiplies a value by 30. | Motor response and damping invariance unproven. |
| Ragdoll motors | `df065f` registers `MotorPropertiesFrameRateScale`. | Registration alone proves no actual correction. |
| Controller | `2470ab → 76ecb0`, dt read at `76ee5f`. | Per-update impulses and collision behavior. |
| Camera | `67c350–67c364` selects `+194` or previous `+19c` (`+1a0`). | Interpolation and damping may differ across clocks. |
| Animation | `d0e720`, `24e31d` consume dt. | Event boundaries and root motion. |
| Particles | `d0dcf0`, `9e867c`, `9ec02a` consume or scale dt. | Emission and integration invariance. |
| Lua | `d12688`, `d126bb` push gameplay and engine dt. | Scripts counting updates instead of seconds. |
| AI | `296297`, `247b95` read dt. | Decision frequency and frame counters. |
| Cloth/feathers | No conclusive subsystem-specific timestep trace. | Unresolved. |

A particularly interesting additional site is `0x60a25b–0x60a2e6`, which computes floored 30 Hz indices before and after adding dt. This demonstrates explicit 30 Hz event-time handling.

**GUESS:** The greatest remaining problems are likely per-update behavior, motor tuning and event ordering. None of the above establishes a specific high-FPS defect by itself.

## D. Smallest clock patch

### Recommended experimental patch — one changed byte

Change the quantizer bias from 0.1 to 0.5 by redirecting its RIP-relative operand to an existing float.

| | Value |
|---|---|
| Program offset | `0xd16656` |
| XML address | `0x1116656` |
| Original | `BA` |
| Replacement | `8E` |
| Length | 1 byte |

```text
Original     C5 FA 58 05 BA B1 7D 00
Replacement  C5 FA 58 05 8E B1 7D 00
```

Verified both instructions are eight bytes. The replacement resolves to `0x14f17e8`, containing `00 00 00 3F` (0.5).

This implements `floor(filtered*360+0.5)`, preserves integer ticks, retains existing feedback and eliminates the identified upper-rate saturation in the model.

Leave Havok's separate 0.1 bias unchanged. Its input is already quantized.

### Alternatives

| Approach | Assessment |
|---|---|
| Unquantized dt | **Reject.** At `d1664a`, `C5 FA → EB 1C` correctly jumps to `d16668`, but Havok independently requantizes. Gameplay and physics can diverge. |
| Explicit carry | Existing feedback already compensates. Physics `+3ac` is zero-initialized at `db0c28`, but ownership is insufficiently established. No safe carry injection verified. |
| Finer quantum | **Reject.** Breaks agreement with Havok's 360-based conversion. |
| Cap/divisors | Conservative fallback. A 60 cap still permits variable rates below 60. A true divisor lock sacrifices VRR flexibility. |

## E. Limiter and tower

`0xd1693c` initializes maximum dt to 0.05. Keep it. Sustained rates below 20 FPS cannot maintain real-time simulation through this path.

`0x2091e7` confirms the Lua maximum-FPS setter. The limiter task callback `0x25c510` records timing and manages task dependencies. I have not established an active independent gameplay cap from that setter.

**Tower issue:** No proven cause. Script ordering, animation events and physics-trigger thresholds are plausible. Preserve a 30 FPS fallback.

## F. Console test order

1. Establish stock 30 FPS reference recordings and repeatable checkpoints.
2. Test the existing unlock without clock changes at 4K. Compare elapsed animation and traversal times over 60 seconds.
3. Test 1440p, particularly sustained 116–120 FPS followed by a demanding scene. Watch for catch-up acceleration.
4. Repeat with only the one-byte bias patch.
5. Test climbing, grabbing, throwing, Trico jumping, hanging, collisions, feathers, camera rotation and particles.
6. Test pause/resume, slow motion, cutscenes, checkpoint reloads and the tower sequence.

**Stop conditions:** reproducible timing drift above 1%, acceleration after FPS transitions, oscillation, unstable ragdolls, missed triggers, animation desynchronization or progression failure.

## Verdict

**NO-GO for removing quantization. GO for controlled testing of the one-byte bias patch.**

The existing clock is significantly better than your model suggests. The biggest risk is changing the relationship between gameplay time and Havok's integer solver counts. Preserve that relationship, and avoid broad constant replacements.