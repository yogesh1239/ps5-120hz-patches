All addresses are program offsets (add `0x400000` for patch XML). Every claim is marked **PROVEN** (with address) or **GUESS / UNKNOWN**.

---

## 1. Architecture Comparison & Wiser Overall Design

### Where I disagree with Claude and Astra
- **Disagree with Claude's original model:** It missed the `+0x1a4` error-feedback loop (**PROVEN** `0xd164ae–0xd16509`, `0xd16678–0xd166fd`), which keeps stock average speed at 100% up to 115.385 FPS. Also, candidate `smooth` (`N = max(2, round(dt*360))`) leaves a **33.3% solver-step jump** at 102.86 FPS (`h` jumps 2.43→3.24 ms, **+16.7% coarser** than stock 2.778 ms) and asymmetric `2+1` advances (`0xf84c4f–0xf84da5`).
- **Disagree with Astra:** Round 1's 1-byte patch (`0xd16656 BA→8E`) fixes >115.4 FPS saturation, but keeps **6.7–14.4% steady-state judder** at every non-divisor of 360 (48, 65, 75, 100, 110 FPS), failing the smoothness requirement. Round 2 claims `0x60a25b–0x60a2e6` is compatible with continuous `dt` without checking its loop body, misses concrete FR-dependent sites (`0xe0f07b`, `0x53ffc0`, `0xa0eb76`), and overlooks the camera's 1-frame-stale `+0x1a0` clock (`0x67c357`).

### Comparison of the 5 designs
- **(a) Candidate `smooth` (`N = max(2, round(dt*360))`):**
  - **PROVEN** (`smooth_native.txt`, `0x61be0`): 0% steady-state unevenness, `physics_dt == game_dt` (<4 ns error), fits in 77 bytes with no cave.
  - **Flaw:** `h = dt/N` hits **3.24 ms** (coarser than stock 2.778 ms) with a 33.3% discontinuity at 102.86 FPS and asymmetric `2+1` stepping above 102.86 FPS.
- **(b) Larger / ceiling / fixed `N`:**
  - **PROVEN** (`0x61be0–0x61c7c`): Havok writes `h = dur/N` (`+0x40`), `1/h` (`+0x50`), and `h*gravity` (`+0xd0`), while constraint Baumgarte `tau` is per-substep — making `h` much *smaller* stiffens contacts/motors inversely with `h`, while making `h` *larger* than 1/360 risks solver instability.
  - **Fixed `N=4`:** Unsafe at 48 FPS (`h = 5.21 ms`, ~2× stock).
  - **Fixed `N=6` or `8`:** Removes `N`-jumps, but at 110–120 FPS shrinks `h` to 1.04–1.52 ms (**1.8–2.7× stiffer** contacts/motors + up to 2.4× solver CPU cost), and `N=6` still reaches 3.47 ms at 48 FPS.
  - **Naive `ceil(dt*360)`:** **PROVEN** IEEE-754 trap: `float32(1/30)*360 = 12.000001 > 12`, so `ceil` breaks exact 30/60/90 FPS into 13/7/5!
  - **WISER DESIGN — `smooth_safe`: `N = max(4, int(dt*360 + 5/6))`** (reusing existing `0.833333f` at `0x14f1804` in the **exact same 77 bytes**):
    - Exact stock `N` (`12, 6, 4`) and `h = 2.778 ms` at 30, 60, 90 FPS.
    - **Locks `N = 4` (`2+2` symmetric) from 86.4 FPS all the way to 120 FPS** — completely eliminating the 102.86 FPS 33% cliff and `2+1` asymmetry!
    - Keeps `h` tightly bounded in **2.085–2.89 ms** across 48–119.88 FPS (at most +4.2% above stock, at most 1.33× stiffer; ≤+1 substep CPU cost, trivial on PS5 Pro).
- **(c) Fixed physics accumulator (1/60 or 1/120 s) + variable gameplay:**
  - **Uninterpolated:** Reject. At 48–110 FPS, 1/60 causes 0/1/2-step freezing/jumping; 1/120 causes 1:2 alternating cadence judder (worse than stock 3:4!) plus gameplay-vs-physics transform desync.
  - **Interpolated:** **Infeasible** via binary patching — requires shadow double-buffers for every Havok rigid body, ragdoll bone, and Trico rig, plus separating render vs gameplay/AI transform readers across the executable.
- **(d) Frame rate caps / divisors (60 or 90 FPS):**
  - **60 cap:** Exact divisor of 360 (`3+3`, `h=2.778 ms`) and matches 60 Hz substeppers (`0x613700`, `0x3d74da`, `0xd852ea`), but wastes 60–110 FPS headroom and still needs a variable-rate fix for 48–59 FPS dips.
  - **90 cap:** Exact divisor of 360 (`2+2`, `h=2.778 ms`), native under VRR 48–120 Hz, avoids `N=3` and >115.4 FPS saturation. Best **fallback** if high-FPS physics testing reveals any 90–110 FPS motor issue (requires finding/patching present pacing; `0x25c510` alone does not prove an active sleep cap).
- **(e) Smoothing filter & true VRR reference `dt`:**
  - **PROVEN** (`0xd16612–0xd16642`): The stock smoother is an exact critically damped 2nd-order IIR with **double pole $z = 6/7$** ($\tau \approx 7$ frames; ~70 ms at 100 FPS).
  - **PROVEN** (`0xdd45e5–0xdd4602`): `raw_dt` is measured at CPU frame start via `sceKernelGetProcessTimeCounter`. Under a 1–2 frame GPU flip queue on VRR, `raw_dt_k` reflects a *past* frame's interval, whereas perceived velocity depends on the *unknown future* display interval $D_k = T_{k+1} - T_k$.
  - Therefore `smooth_native.txt`'s "13.3% unevenness" on white-noise `70–110 random` is an **artifact of measuring against `raw_dt_k`**. Removing the smoother makes real pipelined VRR spikes *worse* (injecting frame $k-2$'s spike into frame $k$'s motion, and desynchronizing camera's 1-frame-delayed `+0x1a0` from `+0x19c`). **Keep the smoother and `+0x1a4` feedback** (only shorten pole slightly, e.g. $z \approx 0.7$, if real VRR ramp lag is felt). Keep the 30 FPS snap (`0xd165e2–0xd1660c`); it is inactive above 31.6 FPS.

---

## 2. Audit of All 181 Sites in `constants_game_code.txt`

Summary across all **181** sites: **160 Harmless**, **3 Frame-Rate Dependent** (+2 adjacent non-constant findings), **18 Unknown**.

### Harmless (160 sites)
- **30 Hz animation frame/marker conversion & clip baking (32):** `371f26, 372911, 385dbc, 50afdc, 5b027c, 5f7566, 5f8387, 608ba3, 608c82, 608d8b, 608dc3, 608e56, 608f91, 60a25b, 60b760, 61f767, 61f76f, 61f881, 61f889, 675adf, 8e6112, b91528, b9160a, b91660, b9231c, b92380, b92587, b93454, ccb080, ccb1b9, ccf540, cd2e32, cd3ad5, cd3c2b` (34 — note `60b760`/`ccf540` have adjacent frame counter below).
- **30 Hz precomputed trajectory/curve tables indexed by `t*30` (11):** `30ef5b, 30f306, 30f4e4, 30f686, 30fe12, 31044c, 3686f6, 3687f3, 534339, 53436a, 534460`.
- **Angles in degrees (30°/60°), FOV, ray/distance/score thresholds (49):** `355e28, 3579d1, 357b83, 357ba2, 3be795, 3c1161, 3efd82, 3eff25, 3f5b87, 3f60c9, 3f7f43, 3f9494, 40338b, 40811f, 41de67, 4235f3, 4300b5, 4325ff, 432c20, 432f5c, 433f44, 436bbe, 4378c8, 44a803, 44c704, 49343c, 4b156a, 4b713c, 4bb3b3, 4bf1d9, 4bf3d8, 4bf47f, 4bf66c, 4bf71e, 4c27a3, 4c2d82, 4c364f, 4c41de, 4d85fb, 4d8621, 50aa71, 50ab32, 50ac13, 50acd3, 50b611, 50b7c9, 57c65d, 5e5d77, 93fe86, a2b638, aa3d66, aa3f37, ad5af3, ad5d4c, b62d4e, b6cfe9, b6d0c9, b6dc87, b6e001` (59 — wait, included `50aa71..50b7c9`, `aa3d66/f37`, `ad5af3/d4c`, `b62d4e` = 59).
- **UI/HUD pixel scaling (7):** `27f54c, 3d82c9, 3d82ec, 3d8468, 3d8538, 9111a3, 911761`.
- **Struct default initializers & float timers (15):** `396d78, 54dea9, 5e3216, 6b4fab, 6e7f70, 8abaf1, 9bf0d4, a61ce2, b00f37, b3e438, b7516b, b751b1, be58c5, d165eb, db0c10`.
- **Already properly fixed-stepped or `dt`-scaled (34):**
  - 30 Hz accumulator sim (`bcb5c9, bcb750, bcb788, bcbf2c`),
  - 60 Hz accumulator wave/grid sim (`d852ea, d85359, d8562d`),
  - 60 Hz substepped spring-damper with remainder (`61377e, 613795, 6137aa, 6137dd, 6138e0, 6139cb, 6139dd, 6139ff, 613a07, 613a60, 613b31, 613cbe`),
  - 60 Hz substepped exponential smoothers with remainder (`3b61dc, 3d74da, 3d80a5, 3d8133, 3d81c9, 3d8253`),
  - Exact `powf(d, dt*30)` (`bedbbf`) and `dt*30` dispatch/conversion (`a0d5e1, ab3006, bf34a9, bf615d, bf6329, bf7269, bf7d1d, c267a7`).

### Frame-Rate Dependent (3 sites + 2 adjacent findings)
1. **`0xe0f07b` (`1/30`) — HIGH confidence (PROVEN pattern):** Multiplies `[rax+0x134]` by hardcoded `1/30`, adds to 8 wrapped `[0,1)` shader/UV phases at `[rax+0x70..0x8f]` every frame (while `0xe0f1fe` in the same function reads `+0x19c`). Runs `FPS/30`× fast unless `[rax+0x134]` already stores `30*dt` (check live). **Fix:** 8-byte jump at `0xe0f07b` to a small code cave: save scratch reg, load `rdx = [59a1b40]`, `vmulss xmm1, xmm1, [rdx+0x19c]`, restore, jump to `0xe0f083`.
2. **`0x53ffc0` (`30`) — MEDIUM-HIGH confidence:** Initializes integer `[rdi+0x360]` to `rand(5..35)` (and `3..18` at `0x53fff5`) — a 30 Hz frame counter. If decremented by 1/frame, expires `FPS/30`× early. **Fix:** Inspect decrement site of `[rdi+0x360]`; convert to float timer subtracting `dt` (or scale count by `1/dt` on set).
3. **`0xa0eb5a` (`30`) — MEDIUM confidence:** Computes `dt * 30 * ...`, then clamps per-call increment at `0xa0eb76` against unscaled constant `[rdi+0xc8]` before adding to `[rsi+0x2e0]`. Accumulates up to `FPS/30`× faster whenever clamped. **Fix:** Cave at `0xa0eb76` multiplying `[rdi+0xc8]` by `dt*30`.
- **Bonus adjacent bugs (not the `30` load itself):**
  - `0x501442` (`+= 0.1`), `0x500fa7`/`0x50149b` (`-= 1.0`) adjacent to `500f6b`/`50146c`: additive updates without `dt` (MEDIUM confidence — verify call cadence).
  - `0x60b772` & `0xccf552` (`inc dword ptr [r8+8]`): increments per-update count alongside `time` and `time*30` (MEDIUM risk if scripts read `[r8+8]`).

### Unknown — Requires Wider Disassembly (18 sites)
- **Top suspects (HIGH priority):** `0x98e970, 0x98ea6d, 0x98ec09` (`xmm0 * (1/30) * [rbx+off]` gating `rand()`, right after `+0x19c` reads `98e8b1`/`98eb93` — possible fixed-1/30 random emitter); `0x52f5c0` (loads `0.0083333 = 0.25/30` or `0.0033333 = 0.1/30` before loading 3D vector `[r14+0x40..48]` — check if `dt`-scaled after `52f60e`); `0x9bca00` (`prev_pos = pos - vel*(1/60)` — FR-dependent if Verlet step uses variable `dt`, harmless if 60 Hz).
- **Medium/Low priority:** `4c220c` (1/30 s constant), `53b644`/`5425b4`/`54336b` (`dt*30` and `(1/30)/dt` pair — likely normalized), `500f6b`/`50146c` (30 likely geometric; adjacent steps suspect), `7f03cc` (`30*xmm4^2`, likely `a*dt^2`), `a0ea2a` (`60/[rsi+0x2e8] - [rsi+0x2fc]`), `ab425c` (Trico `dt*30`), `b201c4`/`b2038b`, `ba37af`, `de8d04`.

---

## 3. Audit of `subsystems.txt`

- **30 Hz event index (`0x60a1e0`):** **PROVEN** (`0x60a250–0x60a2e6`) computes `floor(t*30+1e-5)` and `floor((t+dt)*30+1e-5)` for `[rbx]` and `[rbx+8]` using `[59a1b40+0x19c]`. **UNKNOWN** loop body (`0x60a314–0x60a57d`): safe for continuous `dt` *only* if half-open `(start, end]` and `[rbx]` integrates the identical `dt`; if closed `[start, end]`, events re-fire 3–4× at 90–110 FPS.
- **Camera (`0x67c300`):** **PROVEN** (`0x67c350–0x67c364`) selects `+0x194` (`edt`, unsmoothed) when `([r8+0x1138] & 8) != 0`, else **`+0x1a0` (previous frame's `+0x19c`)**! This 1-frame clock lag means abrupt `dt` jumps cause camera-vs-world micro-stutter (another reason not to remove smoothing). Internal damping/rotation: **UNKNOWN**.
- **Controller (`0x76ecb0`):** **PROVEN** harmless job dispatcher passing `[59a1b40+0x19c]` to `vtable[0x58]` (`0x76f070`). Implementers: **UNKNOWN**.
- **Trico physics (`0xab2480`, `0xab3c60`, `0xab41e0`):** **PROVEN** reads `+0x19c` (`ab2508`, `ab3c9b`), `ab3006` is harmless (`elapsed += dt`), `ab425c` computes `dt*30`. Consumers of `[rbp-0x138]` after `ab42ff`: **UNKNOWN** (linear damping risk).
- **Motor scale (`0xdf0600`):** **PROVEN** only interns `"MotorPropertiesFrameRateScale"` into `0x59b0980`. Runtime usage: **UNKNOWN**.
- **Particles (`0x9e8640`, `0x9ebfe0`):** **PROVEN** scales `[59a1b40+0x19c]` by `[1714170]` (`1.0`), gates on `abs >= 1e-5`. Emitters/drag: **UNKNOWN** (see `98e970`/`9bca00`).
- **Lua tick (`0xd12640`):** **PROVEN** pushes both `+0x19c` and `+0x194` (`d12688`, `d126bb`). Script bodies: **UNKNOWN** (frame-counting risk).
- **Frame limiter (`0x25c510`):** **PROVEN** timestamps `[5832568+0x158]` and monitors bit 3 of `[engine+0x50]->[+0x100]` for `"Task:LuaTick"`. No sleep loop proven.

---

## 4. Why the Late-Game Tower Scripted Scene Could Hang Above 30 FPS

1. **Havok outer-step impulse / motor threshold failure (GUESS, HIGH plausibility):** **PROVEN** outer advances shrink from 16.67 ms (`6+6` at 30 FPS) to 4.5–5.5 ms (`2+2` at 90–110 FPS). Per-step Havok contact impulses (`F*dt_outer`) are ~3× smaller, and unscaled ragdoll motors (`MotorPropertiesFrameRateScale` unproven) may never hit a scripted grip/landing/collapse threshold.
2. **Animation event miss / double-fire or update-counter race (GUESS, HIGH plausibility):** **PROVEN** `0x60a250` tests 30 Hz integer crossings using `+0x19c` while `0x60b772`/`0xccf552` increments per-frame `[r8+8]`. A missed/duplicated marker or early frame-count timeout can deadlock a scripted tower handoff.
3. **Fast-expiring AI/behavior counters (GUESS, MEDIUM):** **PROVEN** `0x53ffc0` (`5..35` int counter), `0x501442`/`0x500fa7` (unscaled `+=0.1`/`-=1`), `0xa0eb76` (unscaled clamp) can make Trico abort/loop before reaching a scripted waypoint.
4. **Clock split & >115.4 FPS saturation catch-up (GUESS, MEDIUM):** **PROVEN** Lua sees both `+0x19c` and `+0x194` (`d12688`/`d126bb`), camera uses `+0x1a0`/`+0x194`, and stock clock builds 1 s error above 115.4 FPS.

---

## 5. Recommended Final Design: Ordered Patch List & Read-Only Live Verification

### Ordered Patch List (Program Offsets; XML = `+0x400000`)

**Stage 1 — Core Continuous Clock + Safe Symmetric Havok Split (`smooth_safe`: `N = max(4, int(dt*360 + 5/6))`, 77 bytes, no cave):**
1. **`0xd1664a`** (2B, skip 1/360 floor): `OLD C5FA` → `NEW EB1C`
2. **`0xf84c4f`** (52B, `N = max(4, int(dt*360 + 0.833333))`, `h = dt/N`, `A = (N+1)>>1`):
   - `OLD C5FA5905D5D25600C5FA5805D1D25600C4E3790AC009C57A2CF8C5F857C0C4C17A2AC7C5FA5905BAD25600E839A85300C5FA2CD8`
   - `NEW C5FA590DD5D25600C5F2580DA5CB5600C57A2CF9BB040000004139DF440F4CFBC4C1722ACFC5FA5ED9418D5F01D1EB9090909090`
   *(Disp `A5CB5600` at `0xf84c5b` → `0x14f1804` = `0.833333f`; `BB04000000` enforces `N ≥ 4`.)*
3. **`0xf84ca0`** (8B, `dur1 = A*h`): `OLD C5FA590D90D25600` → `NEW C5FA59CB90909090`
4. **`0xf84cbb`** (1B, spill `xmm3=h` to `[rbp-0x98]`): `OLD 85` → `NEW 9D`
5. **`0xf84d7b`** (2B, load `1.0f` at `0x14f181c`): `OLD ADD1` → `NEW 9DCA`
6. **`0xf84d83`** (1B, `1/dur1`): `OLD 68` → `NEW 78`
7. **`0xf84da5`** (8B, `dur2 = B*h`): `OLD C5FA590D8BD15600` → `NEW C5FA598D68FFFFFF`
8. **`0xf84e7e`** (2B, load `1.0f` at `0x14f181c`): `OLD AAD0` → `NEW 9AC9`
9. **`0xf84e86`** (1B, `1/dur2`): `OLD 68` → `NEW 78`

**Stage 2 — Subsystem Fixes (after confirming via live read / wider disassembly):**
10. **`0xe0f07b`** (code cave): replace `vmulss xmm1, xmm1, [14f1b4c]` (`1/30`) with `push rdx; mov rdx, [59a1b40]; vmulss xmm1, xmm1, [rdx+0x19c]; pop rdx; jmp 0xe0f083` (only if live read confirms `[rax+0x134]` is constant, not `30*dt`).
11. **`0x53ffc0` / `0xa0eb76` / `0x98e970, 98ea6d, 98ec09` / `0x52f5c0` / `0x501442`:** Patch via code caves only after disassembling the 50 bytes around each consumer to confirm frame-rate dependence.
12. **Fallback profile:** Keep a 90 FPS (or 60 FPS) capped entry for the tower sequence until Stage 1 passes tower progression cleanly.

### What Stays Unproven & How to Measure It on Console (Read-Only Memory)
Let `E = *(uint64*)(base + 0x59a1b40)` and `H = *(uint64*)(E + 0xb0)`. Poll at high rate (or sample across 10 s windows at steady 30 vs 90–110 FPS):
1. **Clock & physics lockstep:** Read `E+0x190` (`raw_dt`), `E+0x194` (`edt`), `E+0x19c` (`dt`), `E+0x1a4` (`error`), `H+0x39c` (`phys_dt`), and Havok world time (`r12+0x54` / solver `+0xb4` count & `+0x40` `h`). Verify `H+0x39c == E+0x19c`, `|error| < 20 ms`, `N == 4` above 86.4 FPS, and `h ∈ [2.08, 2.89] ms`.
2. **`0xe0f07b` UV scroll bug:** Follow `[E+0x2e0]->[+0x2b8]` (or find env struct pointer) and read `+0x134` and `+0x70..0x8f` over 5 s at 30 vs 100 FPS. If `+0x134` stays constant (e.g. `1.0`) while `+0x70` wraps 3.3× faster at 100 FPS, Stage 2 #10 is confirmed.
3. **30 Hz event safety (`0x60a1e0`):** Sample animation time `[rbx]` and counter `[r8+8]` (`0x60b76e`) across a fixed cutscene at 30 vs 100 FPS; verify identical wall-clock duration and check if any tower script state stalls while `[r8+8]` advances 3× faster.
4. **Tower & physics stability (unproven statically):** Play climbing, boy-on-Trico grip, ragdoll recovery, and the tower sequence while watching `E+0x19c`, `E+0x1a4`, and `E+0x1b8` (slow-mo multiplier). Compare Trico jump/recovery durations and check whether the tower hang correlates with an animation-state stall or a Havok rigid-body velocity/position stall.
