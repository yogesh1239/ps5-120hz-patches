# Round 2 — Continuous clock and variable Havok subdivisions

**GO for a separate experimental entry.** Your proposal is technically feasible without a code cave. I would retain the one-byte version as the conservative option.

There are two additional reciprocal calculations that must be corrected for your proposal to work.

## A. Exact patch

### PROVEN

The relevant calculations are:

| Address | Function |
|---|---|
| `f84c4f–f84c82` | Calculate N and A |
| `f84ca0` | First duration, A/360 |
| `f84d77–f84d86` | First inverse duration, 360/A |
| `f84da5` | Second duration, B/360 |
| `f84e7a–f84e89` | Second inverse duration, 360/B |

`0x61be0` already calculates everything needed for variable subdivision lengths.

| Solver field | Value |
|---|---|
| `+b4`, `+b8` | Count and reciprocal |
| `+bc`, `+c0` | Secondary count and reciprocal |
| `+c8`, `+20` | Advance duration |
| `+30` | Inverse duration |
| `+40` | Duration/count |
| `+50` | Count/duration |

No modification to `0x61be0` is needed.

### Proposed implementation

```python
N = max(2, int(dt*360 + 0.5))
A = (N+1)//2
B = N-A
h = dt/N
duration1 = A*h
duration2 = B*h
```

Replace the redundant floating-point round and imported `roundf` call with integer arithmetic. Preserve `h` in `xmm3`, then spill it into the existing `[rbp-0x98]` slot. Its original count value becomes unnecessary because the reciprocal calculations now use actual duration.

**Exact bytes, program offsets.**

```text
D1664A  (2 bytes)
OLD C5FA
NEW EB1C

F84C4F  (52 bytes)
OLD C5FA5905D5D25600C5FA5805D1D25600
    C4E3790AC009C57A2CF8C5F857C0
    C4C17A2AC7C5FA5905BAD25600
    E839A85300C5FA2CD8
NEW C5FA590DD5D25600C5F2580DD5D25600
    C57A2CF9BB020000004139DF440F4CFB
    C4C1722ACFC5FA5ED9418D5F01D1EB
    9090909090

F84CA0  (8 bytes)
OLD C5FA590D90D25600
NEW C5FA59CB90909090

F84CBB  (1 byte)
OLD 85
NEW 9D

F84D7B  (2 bytes)
OLD ADD1
NEW 9DCA

F84D83  (1 byte)
OLD 68
NEW 78

F84DA5  (8 bytes)
OLD C5FA590D8BD15600
NEW C5FA598D68FFFFFF

F84E7E  (2 bytes)
OLD AAD0
NEW 9AC9

F84E86  (1 byte)
OLD 68
NEW 78
```

**77 bytes across nine ranges.** Add `0x400000` for XML.

Both new reciprocal loads reference the existing `1.0f` at `0x14f181c`. The second duration consumes the saved `h` before `f84db0` overwrites that slot.

I verified original bytes, instruction lengths and replacement disassembly. I also executed the isolated replacement arithmetic natively with 100,000 random durations, integer FPS and count boundaries. Maximum duration-sum error was **3.73 nanoseconds**. Counts and reciprocals passed.

This excludes actual Havok execution. No files were modified.

The previous `D16656 BA→8E` becomes unreachable. Omit it from this entry.

## B. Solver stability

### PROVEN

Your subdivision variation is larger than “slightly” suggests.

| FPS | N | Subdivision | Difference |
|---:|---:|---:|---:|
| 48 | 8 | 2.604 ms | −6.3% |
| 65 | 6 | 2.564 ms | −7.7% |
| 85 | 4 | 2.941 ms | +5.9% |
| 100 | 4 | 2.500 ms | −10.0% |
| 105 | 3 | 3.175 ms | +14.3% |
| 120 | 3 | 2.778 ms | 0% |

Near **102.86 FPS**, crossing N=4→3 increases subdivision length by 33.3% almost instantaneously, even though elapsed time barely changes.

### GUESS

Havok's explicit duration-derived solver configuration supports your approach. However, constraint stabilization, motor strength, damping, warm-start impulses and contact persistence may respond differently.

The original preserves solver subdivision length while varying outer durations. Your proposal preserves total elapsed duration while introducing solver-length discontinuities. I expect better visual continuity, with greater constraint-stability risk.

## C. Other consumers

**PROVEN:** Additional physics `+39c` readers include `d11123`, `db0d2e`, `db52fe`, `db8ece`, `db90ee`, `db9271`, `db98f0` and `dbaaba`.

`60a25b–60a2e6` calculates 30 Hz indices before and after adding gameplay dt. Continuous time remains compatible with that boundary-crossing calculation.

`6d30e5` uses 1/360 for angular wrapping. Avoid changing it.

I found no further proven requirement for integer gameplay ticks outside the identified Havok path. That conclusion is not exhaustive.

## D. Smoothing

**PROVEN by simulation:** Removing floor alone leaves substantial temporal error.

| Scenario | One byte | Continuous |
|---|---:|---:|
| Random 48–60 | 9.2% | 6.5% RMS |
| Random 70–110 | 14.4% | 13.3% RMS |
| Wave 60–118 | 8.8% | 1.2% RMS |

The smoother strongly attenuates rapid timing changes. Continuous time should eliminate steady-rate quantization judder, but unpredictable VRR remains challenging.

The 30 FPS snap introduces approximately 1.67 ms input discontinuities at both boundaries (`d165e2–d1660c`). Filtering softens them. Leave it intact initially.

## E. Verdict

- **Entry 1 — GO:** existing one-byte correction.
- **Entry 2 — GO for experimental testing:** continuous clock plus all nine replacement ranges.
- **NO-GO for release** until repeatable physics comparisons pass.

Prioritize repeated crossings of 102.86 and 80 FPS, Trico hanging and climbing, ragdoll recovery, slow motion and tower progression.

**Biggest risk:** solver subdivision discontinuities changing constraint and motor behavior, especially during sustained physical contact between the boy and Trico.