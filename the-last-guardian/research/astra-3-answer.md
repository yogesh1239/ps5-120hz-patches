# Round 3 — The Last Guardian 1.03

**GO for `safe.py` as the primary experimental clock. NO-GO for claiming complete 48–120 FPS correctness yet.**

Gemini identified useful suspects, but several belong to different systems than suggested. I found additional frame-dependent behavior in helmet physics and bat movement, including damping. I developed and tested replacement arithmetic for both.

All addresses are program offsets. XML addresses require `+0x400000`. No files were modified.

## 1. Havok — review of Gemini's split

**PROVEN:** I independently reconstructed `safe.py` in memory. It matches `text3.bin` exactly. All nine original byte sequences match the executable. The replacements span 77 bytes, with 59 individual bytes changed.

`f84c57` correctly references `14f1804` (0.83333337). `f84c63` enforces four subdivisions minimum.

| FPS | N | Split | h (ms) |
|---:|---:|---:|---:|
| 30 | 12 | 6+6 | 2.778 |
| 48 | 8 | 4+4 | 2.604 |
| 60 | 6 | 3+3 | 2.778 |
| 75 | 5 | 3+2 | 2.667 |
| 85 | 5 | 3+2 | 2.353 |
| 90 | 4 | 2+2 | 2.778 |
| 100 | 4 | 2+2 | 2.500 |
| 120 | 4 | 2+2 | 2.083 |

**Important additional finding:** Each outer advance configures the solver **twice**.

```text
f84cf7 → 61be0
f84d22 → 50880 → 50480 → 4fe00 → 61be0
```

The inner setup at `502ae–502dd` reads count from world `+444`, exactly where the first configuration stored it (`+390 + b4`). It receives actual advance duration through `r14`. Consequently the proposed split survives reconfiguration.

`61cc2–61cec` additionally calculates duration-dependent solver coefficients. No second hardcoded 360 Hz requirement appeared here.

**Disagreement with Gemini:** The discontinuity has moved. At 86.4 FPS a 5→4 transition changes h from approximately 2.315 to 2.894 ms, **25% in one transition**. There are smaller discontinuities below that.

Also, the claimed exact relationship between motor stiffness and `1/h` is unproven. At 120 FPS the solver executes 480 subdivisions/second versus the original 360. Its computational and behavioral consequences require measurement.

**GUESS:** Gemini's split is preferable for stability because it limits maximum h and eliminates single-subdivision advances during normal high-FPS gameplay. Contact strength, warm starting, motor response and sleep behavior remain unverified. Slow motion deserves particular attention because minimum N remains four even for extremely small dt.

I found no independent fixed-360 world or proven incompatible cloth/proxy consumer. The four direct `61be0` callers are `48f32`, `502dd`, `f84cf7`, `f84dfa`.

## 2. Suspect verdicts

**PROVEN** describes the local arithmetic. Visible consequences are predictions unless separately verified.

| Address | Verdict | Evidence and likely consequence |
|---|---|---|
| `e0f07b` | STILL UNKNOWN | Environment shader phases. Actually **12** wrapped components, `e0f0ad–df`. Potential accelerated scrolling. `+134` provenance unresolved. |
| `53ffd2`, `540004`, `54009a` | FRAME-RATE BUG | Bat AI movement. Counter and movement advance together per update, `5400db–10b`. Faster trajectory changes. |
| `a0eb76` | FRAME-RATE BUG when saturated | Particle-like simulation integrates velocity and position using dt at `a0ea74–eae1`, then caps growth per call. Excessively rapid growth when capped. |
| `98e970`, `98ea6d`, `98ec09` | STILL UNKNOWN | Water disturbances, calling `bcc5b0`. `8e079a` uses spatial magnitude, `8e4495` scales an input. Excessive ripples possible. No proven dt normalization. |
| `52f5c0` | STILL UNKNOWN | Attachable movement classification. `52f87f` identifies the attachment component nearby. `52f612–63c` compares squared displacement. Previous-position update cadence unresolved. |
| `9bca00` | STILL UNKNOWN | Particle initialization, `9bca47–60`. Fixed historical-position extrapolation. Potential incorrect initial streak or velocity. |
| `501442`, `500fa7`, `50149b` | FRAME-RATE BUG | **JetHelmetTimer**, identified through `4ede3f→583f2b0→500ecd`. Faster helmet movement and correction. |
| `4c220c` | FINE locally | `4c2250–22c8` averages displacement over elapsed time. `4c22cc–22e2` projects a fixed prediction horizon. No repeated integration demonstrated. |
| `53b644`, `5425b4`, `54336b` | FINE locally | Bat movement normalization. `539e2b` establishes scaled dt, `541b34–52` applies dt×30. |
| `7f03cc` | FINE locally | Character controller. `80d357` stores timestep, `7effa6` loads it, `7f03ec` forms 30×dt². |
| `a0ea2a` | FINE | Velocity-dependent attenuation followed by dt integration. The 60 is a parameter conversion. |
| `ab425c` | FINE locally | Trico physics. Traced `ab3c9b→ab3ca3→ab4247→ab5660–568a`. Vector scaled by dt×30. |
| `b201c4`, `b2038b` | FINE | Lua `Ai2GenerateApproachData`, registered at `291c5d`. Approach scoring and destination selection, `b207a3–b208fb`. |
| `ba37af` | STILL UNKNOWN | Shared motion calculation. `ba37b9–bf` combines input with stored value and difference. Input units unresolved. |
| `de8d04` | STILL UNKNOWN | Ragdoll extension (`dec0d4`), conditional input×30. Motor compensation remains unresolved. |
| `60b772`, `ccf552` | STILL UNKNOWN | Animation update serials copied into evaluation contexts (`60b8b4`, `ccf694`). No proven timeout consumer. |

## 3. Exact additional experimental patches

I recommend separate switches for these. They are **test candidates**, not release-certified fixes.

For compactness, original bytes below are specified exactly by `rd(offset,length)` from your unmodified executable, together with CRC32 checks. Replacement hex is literal. This avoids manually transcribing the longest original blocks.

Use this read-only verifier:

```python
from img import *
import zlib

def verify(a, size, old_crc, new):
    o = rd(a, size)
    n = bytes.fromhex(new)
    assert len(o) == len(n) == size
    assert zlib.crc32(o) == int(old_crc, 16)
    print(hex(a), o.hex(), "->", n.hex())
```

### A. Particle growth cap

Move dt scaling after the minimum. This preserves the original calculation at 30 FPS.

```text
A0EB62 (28)
OLD C5FA59C1C5FA5987C4000000C5FA598624030000C5FA5D87C8000000
NEW C5F2598FC4000000C5F2598E24030000C5F25D8FC8000000C5FA59C1
```

### B. Jet helmet

**Additional proven defects:** `501336` adds 0.08 per update; `5013dd` subtracts 0.5; `500f13` and `500ffc` add 1. The same routine subtracts actual dt from its timer (`5013c0`, `50140b`).

Scale all six directional increments and the 0.08 accumulation by `30*dt`.

The following uses the bypassed quantizer at `d1664c` and executable alignment padding. **Requires `safe.py`'s `d1664a` bypass.**

I checked the six padding regions for preceding `ret`, consecutive NOPs, aligned following functions, direct branch targets and pointer references. No executable entry into the padding was identified. Indirect runtime entry cannot be excluded absolutely.

Format is `offset length original-CRC32 replacement`.

```text
D1664C 21 9247f337 C5FA1095F4FEFFFFC5EA5915EC6D7D00C5EA5ADAC3
4F4FD1 13 68dacf44 C5FA10254784FF00E9A33F0100
4F67C1 13 68dacf44 C5FA10258F6CFF00E9B3270100
4FFC31 13 68dacf44 C5FA1025F7D7FE00E943930000
501C71 13 68dacf44 C5FA1025CBB7FE00E903730000
508F81 14 53d4238f E8C6D68000C5DA59E2C5FA58C4C3
50C9C1 12 0816cc64 C4C16A5A442458C5FB58C3C3
500F13 8 95d29eed E8B940FFFF909090
500FA7 8 93ad5267 E81558FFFF909090
500FFC 8 b901eccf E8D03FFFFF909090
501442 8 12b1759a E82A080000909090
50149B 8 d1c63df1 E82153FFFF909090
5013DD 15 dcb770fb C4C17A10442434E848E8FFFF909090
50132B 23 2f241775 E81C538100C5E3591D10750301E884B60000C5FB5AC090
```

### C. Bat movement and damping

Changing the countdown alone would be wrong. `540057–54007b` divides displacement by the random count. Each decrement adds one resulting vector.

The proposed patch stores remaining movement in floating-point 30 Hz units, subtracts `min(remaining,30*dt)` and scales displacement accordingly.

I also found **`541134` multiplying movement magnitude by 0.98 each update**. Its state persists while a timer decreases by dt at `541178`. Replace with `powf(0.98,30*dt)`. I verified the `powf` import at `14bf558`.

```text
540050 65 393344fd
C5FA2AD8C5FA119F60030000C5DA5EDBC5E259C0C5F259CBC5EA59D3C5F814C1C5F816C2C4C37922C403C5F81187500300008B8FD8020000FFC1898FD802000090

54009A 121 f70e9496
C5FA10851CF6FFFFC5FA590536D7FA00C5FA108F60030000C5FA5DC1C5F25CC8C5FA118F60030000C5F8C6C000C5F8598750030000C5F8588720030000C5F8138720030000C4E37917872803000002488D9D10FEFFFF4989FF488DB550FEFFFF4C8D85B0FDFFFF31D2B2024531C94889D9C5F810055D03FD00

5410C2 174 a7295586
C5FA10056AC7FA00C5FA108D1CF6FFFFC5F2590D06C7FA00E879E4F7004889DF4C8B35AFF51B01C5F8108F20030000C4E37140E171C5FA52D4C5EA59EAC5EA591545C6FA00C5D259ECC5D2582D35C6FA00C5EA59D4C5D259EAC5E857D2C5DAC2E200C5D855E5C5F82EE27642C5FA103526C6FA00C5DA59E8C5CA5EE4C5D8C6E400C5D0C6ED00C5D859C9C5F059CDC5F8138F20030000C4E379178F28030000029090909090909090909090909090
```

**Verification:** Isolated native execution matched original arithmetic outputs in 1,000 randomized 30 FPS cases for each helmet and bat replacement. Separate 60/120 tests produced expected scaling. The bat countdown deliberately changes representation. External readers, complete control flow and console execution remain unverified.

### D. Conditional UV correction

Only enable if live measurements confirm constant `+134`. No cave needed. Replace the scalar vector assembly with a packed load.

```text
E0F051 70 facba838
488B88D0000000F6C1020F8588000000488B0DD82AB904C5FA108834010000C5F259899C010000C5F81080D40000009090909090909090909090909090909090909090909090
```

## 4. Additional findings beyond constants

- **Camera:** `67dbe8–67dbf2` writes a two-update countdown at `+e0`; `67d5a5` decrements it. Camera-entry removal therefore has frame-dependent latency. Its active elapsed time uses dt at `67d9bb`. Whether this is intentional deferred cleanup remains unknown.
- **Controller:** `7802cb`, `780340` decrement collection sizes after removal. Harmless.
- **Trico:** `ab2e38` halves a parameter for threshold calculation. No established temporal damping.
- **Lua:** `d125ca/d12750` form a balanced increment/decrement pair. No demonstrated frame timeout. Script bodies remain essential for completeness.

## 5. Animation events

**PROVEN:** The overlap test is closed and supports wrapping. More importantly, `60a369` extracts bit 2 and selects **either both original timestamps or both timestamps advanced by dt** (`60a37c`, `60a38e`).

It does not simply select one timestamp's `[t,t+dt]` interval.

`60a402–406` rejects existing identical pointers before insertion at `60a4ce`. Destination is manager `+368` (`609ff8`).

Repeated overlap therefore does not establish repeated firing. Cross-update list clearing and downstream dispatch remain unknown. `60a386–3a9` can reject out-of-range endpoints, making clip-end handling worth testing.

## 6. Final order

1. **GO:** `safe.py`, unchanged.
2. **GO for isolated testing:** particle cap.
3. **GO for isolated testing:** helmet corrections.
4. **GO for isolated testing:** bat movement and damping.
5. **HOLD:** UV until measured.
6. **HOLD:** water, attachments, animation counters and camera cleanup.

Read-only console measurements should compare identical scenes at 30, 60, 85, 90 and 115–120 FPS. Record solver `+444`, `+3d0`, world elapsed time, contact velocities, helmet offsets, bat displacement, UV wraps and animation-list membership. Repeat the tower sequence with each addition separately.

**Final verdict: GO for staged testing. NO-GO for declaring everything fixed.** The largest remaining risk is altered contact and motor response combined with unexamined script timing. Native arithmetic validation cannot establish either.