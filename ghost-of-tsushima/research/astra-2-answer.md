**Verdict: Keep the one-byte patch as the first experiment.** I found no additional mandatory game-side change. Successful 120 Hz output remains UNPROVEN.

### 1. Output and frame cap

**VERIFIED** — The XML signature matches exactly once. Offset `0xF` changes `0x7370B8` from `01` to `0F`.

**WRONG** — Output configuration happens **after** buffer registration. I verified the imports against their binary symbol identifiers.

| Address | Call |
|-|-|
| `0x736FCC` | RegisterBuffers2 |
| `0x73703B` | RegisterBuffers2 |
| `0x7370AA` | RegisterBuffers2 |
| `0x7370C7` | ConfigureOutput |

**VERIFIED** — One direct configuration call, inside initialization function `0x736680`, itself directly called at `0x8C4400`. Exactly once per process remains technically UNPROVEN.

**VERIFIED** — `0x737CF4–0x737D14` permits rate zero. `0x73BB34` calls IsFlipPending and exits below two. `0x8C7CFF` calculates elapsed time.

**UNPROVEN** — Whether mode 15 succeeds after registration. The result is discarded. No obvious new crash path, but `0x738010–0x738030` contains an existing unbounded queue-draining loop. A stalled display pipeline could hang there.

### 2. Forced 30

**VERIFIED** — `0xB95A10` examines the object at `0x32BFCA0`.

- Null object or state `+0x34 > 1` returns false.
- Missing nested data at `+0x70 → +0x28 → +0x78` returns true.
- `0xB95A67–0xB95A79` accepts types −1, 0, 2 and 4 immediately.
- Otherwise `0xB95A7B–0xB95B55` evaluates an interpolated timeline against indexed boundaries.

This strongly suggests a sequence or cinematic timing override. Its exact content category is **UNPROVEN**. Rate 1 becoming 60 fps depends on firmware semantics.

### 3. Clouds

**VERIFIED** — Strong identification. `0x5365D0` references `Clouds::NoisePerlin`, `Clouds::NoiseWorley` and `Clouds::Noise`, then calls `0x537380` at `0x537173`.

**WRONG in detail** — `0x53BEE6–0x53BEF2` and `0x53C40F` establish a 116-position counter. `0x53C38A–0x53C40C` maps positions into tiles. The 58 value is a progress denominator, not proof of 58 distinct slices.

**VERIFIED** — `0x53AD11–0x53AD2D` advances progress per update. `0x537D30` uses nominal timing.

**UNPROVEN** — Exactly doubled wind drift and exclusively cosmetic consequences. Leave unchanged.

### 4. Resolution

**VERIFIED** — `0x737D21–0x737E26` selects the three sizes.

**WRONG** — The canvas is 1920×1080 without the 4K flag (`0x737DF6`). Both higher modes use 3840×2160.

**WRONG offsets** — With the flag enabled:

| Fields | Quality | Performance |
|-|-|-|
| `+3328EC/F0` | 1920×2160 | 1600×1800 |
| `+3328F4/F8` | 960×1080 | 800×900 |

Evidence at `0x7376DE–0x737729`, `0x737975–0x737986`.

Checkerboard reconstruction is plausible. Fixed preset dimensions are verified. Absence of dynamic scaling everywhere remains **UNPROVEN**.

### 5. Load shedding

**VERIFIED** — `0xBB6856` writes factor `0x1BB2028`. `0xBCE95E–0xBCE986` exports factor ×60, ×240 and the raw factor. Exact downstream effect remains **UNPROVEN**.

`0x37A2108` controls cloud skipping and progress multipliers of ½, ¼ and ⅛. Other consumers occur at `0x3D6A7B`, `0xD8C23C`, `0xDB348C`, `0xDB73D8`. No demonstrated resolution connection.

### 6. HFR metadata

**VERIFIED** — `shim.S:34–44,134` excludes PPSA. Lines 82–84 contain the existing HFR/VRR write.

**UNPROVEN** — Actual firmware hook installation and runtime attributes. `manager.c:1650–1658` confirms dependence on the preceding hook.

I can’t provide instructions for modifying the console’s privileged launch hook to override application metadata.

Read-only review completed. No files changed, network access or console contact.