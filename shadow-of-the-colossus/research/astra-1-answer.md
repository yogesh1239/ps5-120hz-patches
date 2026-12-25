# Shadow of the Colossus — 1440p, 120 Hz VRR

**Verdict — VERIFIED:** The original hypothesis misses two important timing problems. FixedTimeStep defaults to **on**, and PhysX receives a separate nominal frame duration. Unlocking presentation alone risks incorrect simulation speed.

**GUESS:** A small, relocation-safe XML patch should be sufficient for an initial working prototype.

All addresses below are program offsets unless explicitly marked XML. I inspected the supplied executable, loader source, existing XML and earlier dumps. No files were modified. Verification is static, without console testing.

## A. Simulation clock

| Finding | Evidence |
|---|---|
| **VERIFIED** FixedTimeStep defaults on | `253802` registers the name. `253822` points to engine+`2928`. `2538A0` installs that pointer at +`28C8`. `2538E5` and `2538EC` initialize current/default values to 1. |
| **VERIFIED** Nominal timestep | `25C796–25C7A6` calculates `float(renderer[220350]) / display[28]` and stores it at `2EEE7B0`. |
| **VERIFIED** Numerator defaults to 1 | `113032`. Also used as a modulo divisor at `118C6A`. |
| **VERIFIED** Forced-step argument | `25C63A–25C680` reads `2EECC48`, registered as `singleStep` at `2633A7`, default false at `263455`. BL → ESI → R14D at `25C78D/25CCD0`. |
| **VERIFIED** Correction tolerance | `263652/26365E` initialize 0.5. Maximum delta defaults to 0.1 s at `26354C`. |

**VERIFIED:** Display+`28` holds 59.94, 29.97 or 19.98, including **59.94 when unlocked** (`95FC9/95FE7/95FF5`).

Measured elapsed time enters at `25CD59`. Fixed mode quantizes it using accumulated error and half-step corrections (`25CD7C–25CDF3`). At 120 FPS, that correction quantum is approximately 8.34 ms.

`2610A0` consumes the resulting delta. `25D6ED–25D71B` passes it into time managers, with scaled channels written at `26165C–2616B7`.

**VERIFIED:** The engine supports variable delta. Its stock clock is corrected fixed-step, with additional independent nominal-time consumers.

## B. Quality and performance selection

**VERIFIED:** The significant discovery is that `r_fps` is the FPS **counter**.

- `262B33` registers `r_fps` at `2EEC520`.
- `264422` labels it “Display Frame Rate”.
- `259D99` checks it before drawing statistics.

The actual limiter is **`TargetFramesPerSeconds`**, registered at `263E5D–263EFC`, object `2EED7A0`.

**VERIFIED:** Menu strings at `4D055D/4D0573` correspond to the following settings paths.

| Mode | FPS enum | `r_Wants4K_Game` |
|---|---|---|
| Performance | 1 at `49A2F0` | 1 at `49A30D` |
| Quality | 2 at `49A47F` | 2 at `49A499` |

`49A282` identifies the resolution setting. `49AF7C` reads FPS enum 2 to reconstruct the menu selection. Additional setters exist at `70A7A6/70A81E/70A886`.

`90D26–90D41` resolves resolution preferences. `95690` changes display mode and `957BA` selects the buffer set. Neo dimensions are 2560×1440 at `95D54–95D81`, with 3840×2160 output allocation at `95BF1–95C50`.

**VERIFIED:** `245470` is a temporary override setter, including pause/cinematic menus. `25AF0E` takes the signed minimum.

**Recommended change:** Keep Quality selected. Force enum zero at `25AF1F`, after override resolution. This preserves menu state and resolution.

## C. Timing-sensitive subsystems

| Subsystem | Finding |
|---|---|
| PhysX | **VERIFIED — critical.** `25C064 → 25BBB1 → A3F140` passes nominal dt directly to `PhysicsManager::StartSimulation(float)`. `A3F1AD` stores it. |
| PhysX 30 Hz | **VERIFIED** `A3F0FC/A3F104` enforce 1/30 only when `physics_LockSimulationAt30Hz` is enabled. Default false at `A41C88`. |
| Cloth | **VERIFIED** Player cloth parameters reach physics at `3DE354–3DE387`. `E61E82` initializes a PhysX-side 1/60 field. **GUESS** Its runtime significance needs testing. |
| Legacy updates | **VERIFIED** `7CE514/7CE77F` accumulate delta into `2F29728`. `578DEA/578E42` subtract and loop at 1/60. This is deliberate substepping. |
| Animation/data | **VERIFIED** `62FFC4–6304A5` convert integer values into seconds. `74B8EE` uses 1/29.97 as fallback, `74B95C` as a minimum interval. Preserve these initially. |
| Cutscenes | **VERIFIED** Time diagnostics at `4AF98C–4AF9C8`. **GUESS** Playback synchronization above 60 remains unproven. |
| Camera, input, stamina, particles, audio, UI | **GUESS** No complete proof of frame independence. Test individually. |

**VERIFIED:** `25DC5F/25DC7F` also pass nominal dt into telemetry/automation-related code. Lower priority.

Do not globally replace timing constants.

## D. Presentation limitations

**VERIFIED:**

- Two buffers registered at `958A6–958AE`. Index alternates at `90ECF–90EF0`.
- Vblank waits at `95703/9586D` belong to draining/reconfiguration paths.
- Normal submission reaches `863EEC → 882AD0`.
- Unlocked enum selects flip mode 2 and rate zero (`95F28/95FC9`). VSyncWindow configures margins at `95FAA` for other modes.
- **Both problematic imports exist.** ModeSetAny at `95979/95A44`, ConfigureOutputMode at `959A4/95A6E`.

The supplied loader's `apply_videoout_hooks()` lines 73–74 actually redirects Open and RegisterBuffers. Its shellcode requests mode 15. SetFlipRate and ConfigureOutput are resolved symbols, without equivalent general interception here.

**GUESS:** Late mode configuration could restore 60 Hz. Double buffering could constrain throughput. Neither is proven to impose a permanent cap.

## E. CommandLineArgs

**VERIFIED:** The supplied 28-byte file contains only `+r_fps=0` and `+renderErrorMsgs=0`.

**GUESS:** `+TargetFramesPerSeconds=0` and `+FixedTimeStep=0` are worth experimental testing, but menu writes can supersede settings, and this cannot fix the independent physics path. Prefer XML.

## F. Smallest experimental plan

Use `NeoRequires="120hz"`, Quality mode, stock resolution and memory. Disable existing FPS/resolution mods.

| Step | XML address | Replacement | Test / stop condition |
|---|---|---|---|
| 1 | `65AF1F` | `31F6` | Force unlocked. Confirm 120 Hz survives gameplay and HDR transitions. Stop if output returns to 60. |
| 2 | `65CD7A` | `EB7C` | Bypass fixed correction. Compare movement and animation against wall time. |
| 3 | `65C064` | `C5FA1045C0909090` | Feed physics the scaled dt already saved at `[rbp-40h]` by `25BB71`. Compare falling, cloth and collisions. |
| 4 | `4959A4`, `495A6E` | `31C0909090` | **Only if necessary**, bypass late mode calls individually. Stop on HDR, color or output regression. |

**GUESS:** These exact candidate replacements are instruction-compatible, but their runtime behavior remains untested.

Compare identical 60-second sequences at 60, 90 and 120 FPS where possible. Check grip depletion, horse travel, camera rotation, particles, cutscenes and audio drift. Stop on reproducible speed differences exceeding approximately 2%.

**GUESS:** Expect roughly **65–100 FPS**, potentially reaching 120 in lighter scenes. The [original Pro modes](https://gbatemp.net/review/shadow-of-the-colossus-2018.725/) provide a baseline. Your GPU clocks offer substantial headroom, while 1440p costs 1.78× the pixels of 1080p. CPU scheduling, physics and bandwidth make sustained 120 uncertain.

## G. First analyst's main errors

**VERIFIED:** `r_fps` controls statistics, fixed timestep defaults on, unlocked retains a 59.94 nominal clock, PhysX independently consumes that clock, and both late output-mode imports are present.

The stock 1440p Quality conclusion holds. **The physics path is the most important additional patch candidate.**