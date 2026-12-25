# Round 4 — native fixes for 1.03

**Verdict: GO for separate experimental entries for height, input, soldiers and dome, alongside `safe.py`.** I found the native Condor slide and turn corrections, but their connection to the pillar failure remains unproven. I would retain a selectable 30 FPS fallback.

I assembled and executed the new machine code in memory against the supplied executable, with simulated objects and timing. No files were modified. All addresses below are program offsets. Add `0x400000` for XML.

## 1. Height pull — PROVEN

`77F1FF` saves the update's float dt at `[rsp+D0]`. It remains available at `781F82`. Both gain-selection branches converge there.

The replacement calculates:

- `s = 30*dt`
- `dt <= 0` → zero correction
- `s >= 1` → original gain
- `k >= 1` → `k*s`
- otherwise → `1-powf(1-k,s)`

`14BF558` is the verified `powf` import. The stub preserves live XMM0 and XMM4 across the call, maintains stack alignment and replays the displaced XMM2 load. The preceding call at `781F13` establishes that other volatile registers need no preservation here.

```text
781F82 C5FA109424B0000000 -> E85A6A730090909090
```

Use cave slots **0–12** below.

Native tests passed for gains −0.1, 0, 0.4, 1 and 1.5 across 20–120 FPS. At 60 FPS the 0.4 gain becomes 0.225403, at 120 it becomes 0.119888.

**GUESS:** This resolves the crouching obstruction without introducing another collision problem. Test s13 first.

## 2. Input — PROVEN arithmetic, experimental allocation change

The live button counters increment at `72EA0F`. The six stick ages increment at `73163E`. The snapshot is published under the sensor lock at `72EDB0`.

I recommend preserving all live counters and extending each sensor allocation from `5500` to `5680`. `736F48` passes the allocation size to verified operator new, and `76D5A8` registers the class size. I found one direct constructor call at `737069`.

The additional memory contains 23 independent 16-byte records starting at `sensor+5500`, each holding the previous raw count and a double-precision accumulated tick count. `+5670` holds the current dt.

```text
736F49 0055             -> 8056
76D5A9 0055             -> 8056
737069 E832000000       -> E8B31A7800
72D1A0 C5F97F8520FEFFFF -> E8ACB97800909090
72EDB0 E8F306D900       -> E8BC9D7800
```

Use slots **20–37 and 39–45**.

The constructor wrapper clears the extension. The publication hook calls the original memcpy, then adjusts `+38C8`, nonzero remapped counts at `+39F0`, and stick ages at `+2DC0+i*1F0`.

First press gives 1, subsequent advances accumulate `30*dt`, release resets, repeated raw counts do not advance. Conversion uses a `0.00001` tolerance.

Native tests passed across all 23 inputs at 30, 48, 60, 90, 120 and random FPS, including release, restart and repeated counts.

**Risk:** Other allocation or serialization paths could assume the original object size. Test checkpoint reload and stage transitions. The arithmetic assumes ordinary finite, nonnegative engine dt.

## 3. Soldier launch — PROVEN posting mechanism, GUESS gameplay equivalence

`7C6D16` enters the bone-processing section. `7C6ED9` posts each impulse. `4EE4F8` explicitly skips queue insertion when count is zero. `7C6FDA` increments the port's update counter.

I would improve on the PC implementation by retaining overshoot and sharing one decision across all bones of the impact.

Extend `SoldierAi2ComPortExt` from `A0` to `B0`, with double phase at `+A0` and posting decision at `+A8`.

```text
4EA059 A0               -> B0
5120A5 A0               -> B0
4EA1A5 E836000000       -> E827EB9C00
7C6D16 488B8D20FEFFFF   -> E8D61F6F009090
7C6ED2 C745C003000000   -> E8DA1E6F009090
```

Use slots **46–63**.

The first impact update posts immediately. Subsequent updates accumulate `30*E[19C]`, subtract whole ticks and retain the fraction. The original type-3 initialization at `7C6E64` remains.

Native posting tests passed over 1,800 updates per rate, including random 48–120 FPS.

**Risk:** This assumes bones participate together throughout an impact. An independently appearing bone can miss its first impulse. Below 30 FPS the routine still posts at most once per update.

## 4. Dome — PROVEN

Found the actual native implementation.

| Offset | Meaning |
|---|---|
| `8D2DA5` | Fast heal field `+144` |
| `8D2EFA` | Slow heal field `+148` |
| `8CEB05` | Damage field `+14C` |
| `8CEB9C–8CEBD5` | Select heal speed |
| `8CEBE3` | Add heal amount |
| `8CEBF5–8CEC14` | Additional magnitude clamp |
| `8CEC18` | Store dome value `+158` |

Scale both the selected increment and its fast-speed clamp. The update saves dt at `[rbp-514]` at `8CB145`.

```text
8CEBD7 C5FA1095CCFAFFFF -> E8E59E5E00909090
```

Use slots **14–18**.

Damage bypasses the hook. The separate state-3 path already multiplies by dt at `8CEAD1`.

Native tests passed at 20–120 FPS, including target saturation. Do not combine this with the PC-style Lua heal scaling.

## Exact cave bytes for tasks 1–4 and 7

**PROVEN static layout:** `EB89E0–EB912F` consists of 117 repetitions of `C3` followed by fifteen `90` bytes. I checked the original bytes, direct control-flow candidates and embedded pointers. No identified entry into the selected padding. All original RET instructions remain intact. No overlap with `safe.py` or the round-3 entries.

Each whitespace-separated hex token occupies one slot. The leading decimal number is the first slot of that row. A dash skips a slot.

```python
address = 0xEB89E1 + 16*slot
new = bytes.fromhex(token)
assert len(new) <= 15
assert rd(address,len(new)) == b'\x90'*len(new)
```

Write only the token length. The jumps already account for the intervening padding.

```text
0 C5FA109424D8000000C5E057DBEB01 C5F82ED3771AEB08 C5F057C9E997000000 C5EA59152F4A6300EB06
4 C5FA101D07636300C5F82ED3EB02 736EC5F82ECB7218EB06 C5F259CAEB5A 4883EC28C5F829442410EB04
8 C5F8292424C5E25CC1C5F828CAEB01 E8E26A6000C5FA101DB2626300EB01 C5E25CC8C5F8282424EB05 C5F8284424104883C428EB04
12 C5FA109424B8000000C3 - C5FA1095ECFAFFFFEB06 C5EA59156F496300C5F96EC9EB02
16 C5F259CAC5F97EC9C5F96EC8EB02 C5F259CAC5F97EC8EB06 C5FA1095CCFAFFFFC3 -
20 574881C70055000031C0EB04 B930000000F348AB5FEB05 E95AE587FF C4C17A118570560000EB05
24 C5F97F8520FEFFFFC3 50E83169600058EB07 C4C16A5A9570560000EB05 C5E25A1DAF486300C5EB59D3EB02
28 C5E25A1D87616300EB06 C5DA5A25CF606300EB06 498DB500550000B911000000EB02 498DBDC8380000EB07
32 E86B00000083BF2801000000EB02 740E898728010000EB06 4883C704FFC975D8EB06 498DBDC02D0000B906000000EB02
36 E82B0000004881C7F0010000EB02 FFC975ECC3 - 8B078B168906C5F957C0EB04
40 85C0743CC5F828C385D2EB04 742E39D0722AC5FB104608EB03 741EC5FB58C2EB08 EB0E
44 C5FB114608C5FB58C4EB05 C5FB2CC089074883C610C3 488B8D20FEFFFFC3 31C0488987A0000000EB05
48 E9FA1463FF 488B8568FDFFFF4885C074C4EB02 BA0100000083787C007515EB03 C5FA5A056F5F6300EB66
52 488B0D188EAE04EB07 C5FA5A819C010000EB06 C5F25A0DFF466300C5FB59C1EB02 C5FB5880A0000000EB06
56 C4E3790BC809C5E957D2EB04 C5FB5CC1C5F92ECA0F97C2EB03 C5FB1180A0000000EB06 8990A8000000EB08
60 488B8D20FEFFFFC3 488B8568FDFFFF4885C07414EB02 8B90A8000000EB08 C3
64 50E881616000488B0D7A979704EB01 4885C9746BEB09 81B9800100008988083D7554EB02 4889C1492B8EE0170000EB04
68 C4E1FA2AC1EB09 C4C17A5986F0170000EB05 C5F82E05B38963007316EB04 BFC8000000E8AD4A600058EB83
72 59C3
```

## 5. Slow motion — PROVEN clock and subdivision results

I reproduced your native clock results and extended them to 120 FPS, including simulated linear speed ramps.

| Speed | Original at 30 | Safe dt at 120 | Safe subdivision |
|---|---:|---:|---:|
| 0.10 | 0.083333 | 0.833 ms | 0.208 ms |
| 0.15 | 0.083333 | 1.250 ms | 0.313 ms |

No zero steps appeared with `safe.py`. I also executed its subdivision calculation for every integer FPS from 30 through 120. Both speeds produce four subdivisions.

The original zero comes from `D1664A–D16668`. The character update gates at `77780F` and `77F343`, and physics gate at `F84BD2`, use `0.00001` seconds. I found no independent character threshold of `1/360`.

**GUESS:** The boy can advance every picture. Actual movement and successful catches remain unverified.

For equal game-time windows, the new tail window lasts **55.6% of the original wall time**, bridge 83.3%. That difference could absolutely matter. Test the original script first, then selectively change the s06 call following `fb_110/action_1` to `MS.SetGameSpeed(0.08333333,0.25)` if needed. Preserve the s10 skip option. The PC team also reported a crash when releasing their cap before `pi_160_p04_A` finished.

## 6. Pillar and fans — significant new native leads

**PROVEN:** Height correction reaches `+1B94` at `782B74`, then `+BA4` directly or through `779F94`. `77C8DD–77C913` divides XYZ displacement by dt to obtain proxy velocity. This establishes the vertical mechanism.

I also found the separate Condor correction:

- `37B825`: `nearSlidePath`, field `+608`.
- `37C4E6`: `CondorAi2SlideController`, field `+6C0`.
- `3A506F`, `371B56`: `ANIMGRP_C_SLIDE_LOOP` dispatch.
- `371BE9–371C4B`: normalized animation progress and remaining-distance fraction.
- `371DFE–372025`: transformed XYZ correction multiplied by that fraction.
- `3721ED`: save previous progress.
- `3A5196`, `3723C4–3723F0`: turn animation uses the difference between successive curve samples.

`3680F1` compares vertical proxy separation against a default 6, and `36817C` checks horizontal separation against 4. The resulting unsafe flag is consumed at `371DFE`.

**GUESS:** Repeated terminal progress is suspicious because previous progress ≥1 selects full correction at `371C0D`. However, ordinary incremental progress already compensates for frame rate. Blindly multiplying this whole path by `30*dt` could create undershoot.

No proven connection to `RecoverProxyErr` or the fans disappearance. **NO-GO for a native correction here.**

## 7. Scene-only fallback — experimental

`SetMaxFps` is registered at `22F747`, but I could not establish an active limiter consuming its stored value. Add an explicit wait immediately before the real frame timestamp.

```text
DD45E5 E87EA96E00 -> E8F7470E00
```

Use slots **64–72**. It checks `[[5832568]+180]` for exactly float `1/30`, reads TSC, and sleeps in 200 µs increments until elapsed time reaches 1/30. `DD48F7` subsequently calls the normal clock. Native simulated timestamp tests passed with the cap enabled and disabled.

For a dedicated replacement of the existing QA Lua entry, change `437DEB` from `0F8486000000` to six NOPs. Replace the 661-byte Lua payload at `437FB3` after Lua Main Code, old CRC32 `5FE476BE`, with this ASCII padded with spaces to 661 bytes:

```lua
Load("game/scripts/states/main")
local m,h=false,0
RegisterTick(function()
if MS.PadGetHold(PadButton.L1) and MS.PadGetDown(PadButton.L3) then m=not m end
local c=Ai2 and Ai2.Condor
local t=c and c.StageScripts and c.StageScripts.CondorClash
if t and t.Exec and not t.f30 then
local f=t.Exec
t.f30=true
t.Exec=function(a,p,...)
local i=p and p.currentInfo
local s=i and i.selectSpAction
if type(s)=="table" and s.name=="Jump_column_to_stand" and p.isColumnMovementMode and i.isPlayingSlideAnim then h=61 end
return f(a,p,...) end end
if h>0 then h=h-1 end
SetMaxFps((m or h>0) and 30 or 0)
end)
```

Padded CRC32 `A7868407`. Tested with mocked Lua callbacks. This replaces QA-menu functionality and controls the limiter every tick. L1+L3 toggles manual limiting. Enable it **before** loading the fans checkpoint. Automatic pillar detection still requires console validation.

## Final recommendation

Test in this order: height, dome, input, soldiers, both slow-motion sequences, then the fallback cap. Stop on allocation crashes, delayed controls, missed catches, repeated warps or failure to restore unrestricted FPS.

**GO for isolated testing. NO-GO for declaring the entire game fixed.** The biggest unresolved risk is Condor's animation-driven positional correction during scripted transitions.